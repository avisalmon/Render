"""תמונת מצב: how many students there are, and how far they are on the path's
הדרכות, by school (SPR-M.100 REQ-M.240, rebuilt in SPR-M.101 REQ-M.241).

Lital, 2026-12-20: "אני רוצה שתתן לי תמונת מצב על כלל התלמידים. כמה תלמידים
רשומים לנו, כמה סיימו כבר 2 [הדרכות], כמה סיימו [הדרכה] 1, חלוקה לפי בתי ספר."
Lital, 2026-12-21, on the first version: "הנתונים לא נכונים. לא מבחינת מספר
תלמידים בבתי ספר ולא מבחינת ביצוע. אני רוצה לקבל תמונת מצב לגבי ההתקדמות שלהם
עד עכשיו."

**Who is a student here** is who the כל בתי הספר page and the roster count:
`access.visible_students` minus the rejected and the taken out, each in the
school `schools._school_of` gives. The first version read every signed-up
profile in reach (`analytics.population`), which for root is every account that
ever opened מטצים, so the two pages disagreed.

**What "finished" means** is the path's, not a certificate's. The two
הדרכות of the path so far are Scratch's two (`track.PATH_COURSE_SCRATCH`,
November to December); a student finished one when every lesson is done by
babook's own rule (`progress.cohort_progress`) or the certificate is held. A
certificate waits for the product to be handed to the leader (REQ-M.179), so
counting certificates alone read almost nobody as done. Certificates are still
shown, as their own column.

**By month** (SPR-M.104 REQ-M.245): `by_month` gives all the students and each
school one row per month, so the progress shows over time (Lital, 2026-12-27).

Every number is a count; nothing here names a child. A fixed number of queries.
"""

from collections import Counter, defaultdict

from .access import visible_students
from .schools import NO_SCHOOL, _not_started_by_school, _school_of
from .track import PATH_COURSE_SCRATCH, PATH_COURSE_TINKERCAD

PATH_COURSES = tuple(PATH_COURSE_SCRATCH) + tuple(PATH_COURSE_TINKERCAD)

BANDS = ("two", "one", "doing", "none")
BAND_LABELS = {
    "two": "סיימו את 2 הדרכות הסקראץ'",
    "one": "סיימו הדרכת סקראץ' אחת",
    "doing": "התחילו ועוד לא סיימו",
    "none": "עוד לא התחילו",
}


def _pct(n, of):
    return round(n * 100 / of) if of else 0


def _students(user):
    from .models import Student

    # SPR-M.109, REQ-M.251: grade 10 is counted apart (`grade10`), never here.
    return list(
        visible_students(user)
        .exclude(status__in=(Student.REJECTED, Student.REVOKED))
        .exclude(user__matazim_graduate__isnull=False)
        .select_related("user", "user__matazim_profile__school", "leader")
        .prefetch_related("classes", "leader__classes")
    )


def school_choices(students, extra=()):
    """The schools of these students (and of grade 10, `extra`), most students
    first, no school last."""
    count = Counter(_school_of(s) for s in students)
    for name in extra:
        count[name] += 0
    return sorted(count, key=lambda name: (name == NO_SCHOOL, -count[name], name))


# ------------------------------------------------------------------ grade 10

def _graduate_school(graduate):
    return graduate.school.name if graduate.school_id else NO_SCHOOL


def _graduates(user):
    from .access import visible_graduates

    return list(visible_graduates(user).select_related("school"))


def grade10(graduates):
    """REQ-M.251. Lital, 2026-12-28: "תלמידי כיתה י לא נספרים בכמות התלמידים
    אלא הם בנפרד לכן בתמונת מצב תתן תמונה של תלמידי כיתה ט ואת תלמידי כיתה י".

    Grade 10 are the programme's graduates (`Graduate`, REQ-M.216): how many,
    how many still wait for their leader's approval, and their practicum hours
    the leader approved towards the year's target. Counts only, two queries.
    """
    from decimal import Decimal

    from django.db.models import Sum

    from .graduate_views import TARGET_HOURS
    from .models import PracticumReport

    hours = {
        row["graduate_id"]: row["h"] or Decimal("0")
        for row in PracticumReport.objects.filter(
            graduate__in=[g.pk for g in graduates], status=PracticumReport.APPROVED
        ).values("graduate_id").annotate(h=Sum("hours"))
    }
    by_school = defaultdict(Counter)
    hours_of = defaultdict(Decimal)
    for g in graduates:
        where = _graduate_school(g)
        h = hours.get(g.pk, Decimal("0"))
        c = by_school[where]
        c["total"] += 1
        c["approved" if g.approved_at else "waiting"] += 1
        c["reached"] += h >= TARGET_HOURS
        hours_of[where] += h

    def num(d):
        return int(d) if d == int(d) else float(d)

    rows = [
        {"school": where, "is_none": where == NO_SCHOOL, "total": c["total"],
         "approved": c["approved"], "waiting": c["waiting"],
         "hours": num(hours_of[where]), "reached": c["reached"]}
        for where, c in by_school.items()
    ]
    rows.sort(key=lambda r: (r["is_none"], -r["total"], r["school"]))
    return {
        "total": len(graduates),
        "approved": sum(r["approved"] for r in rows),
        "waiting": sum(r["waiting"] for r in rows),
        "hours": num(sum(hours.values(), Decimal("0"))),
        "reached": sum(r["reached"] for r in rows),
        "target": TARGET_HOURS,
        "schools": rows,
    }


def snapshot(user, school=None):
    """`{"total", "bands", "schools", "courses", ...}` for this reader's world,
    or for one school of it (REQ-M.246)."""
    from app.models import CourseCertificate, Enrollment

    from .progress import cohort_progress

    students = _students(user)
    graduates = _graduates(user)
    choices = school_choices(students, extra={_graduate_school(g) for g in graduates})
    if school not in choices:
        school = None
    if school is not None:
        students = [s for s in students if _school_of(s) == school]
        graduates = [g for g in graduates if _graduate_school(g) == school]
    ids = [s.user_id for s in students]
    progress = cohort_progress(students, PATH_COURSES) if ids else {}
    cert_at = {
        (uid, slug): at
        for uid, slug, at in CourseCertificate.objects.filter(
            user_id__in=ids, course__slug__in=PATH_COURSES
        ).values_list("user_id", "course__slug", "issued_at")
    }
    certs = set(cert_at)
    enrolled = set(
        Enrollment.objects.filter(user_id__in=ids, course__slug__in=PATH_COURSES)
        .values_list("user_id", "course__slug")
    )

    def row_of(uid, slug):
        return (progress.get(uid) or {}).get(slug) or {}

    def finished(uid, slug):
        r = row_of(uid, slug)
        return (uid, slug) in certs or bool(r.get("total")) and r.get("done", 0) >= r["total"]

    def started(uid, slug):
        return finished(uid, slug) or bool(row_of(uid, slug).get("done")) or (uid, slug) in enrolled

    totals = Counter()
    by_school = defaultdict(Counter)
    school_by_uid = {}
    for student in students:
        uid = student.user_id
        n = sum(1 for slug in PATH_COURSE_SCRATCH if finished(uid, slug))
        if n >= 2:
            band = "two"
        elif n == 1:
            band = "one"
        elif any(started(uid, slug) for slug in PATH_COURSE_SCRATCH):
            band = "doing"
        else:
            band = "none"
        where = _school_of(student)
        school_by_uid[uid] = where
        totals[band] += 1
        by_school[where][band] += 1
        by_school[where]["total"] += 1

    total = len(students)
    rows = [
        {
            "school": where,
            "is_none": where == NO_SCHOOL,
            "total": c["total"],
            "two": c["two"],
            "one": c["one"],
            "not_yet": c["doing"] + c["none"],
            "done_pct": _pct(c["two"] + c["one"], c["total"]),
        }
        for where, c in by_school.items()
    ]
    # Most students first; the students with no school last, whatever their number.
    rows.sort(key=lambda r: (r["school"] == NO_SCHOOL, -r["total"], r["school"]))

    courses = []
    for slug in PATH_COURSES:
        title = ""
        done = lessons = 0
        for uid in ids:
            r = row_of(uid, slug)
            title = title or r.get("title", "")
            done += r.get("done", 0)
            lessons += r.get("total", 0)
        if not title:
            continue  # a path course that does not exist on this site yet
        courses.append({
            "slug": slug,
            "title": title,
            "started": sum(1 for uid in ids if started(uid, slug)),
            "finished": sum(1 for uid in ids if finished(uid, slug)),
            "certified": sum(1 for uid in ids if (uid, slug) in certs),
            "avg_pct": _pct(done, lessons),
        })

    return {
        "total": total,
        "done_pct": _pct(totals["two"] + totals["one"], total),
        "bands": [
            {"key": b, "label": BAND_LABELS[b], "value": totals[b], "pct": _pct(totals[b], total)}
            for b in BANDS
        ],
        "foot": {"two": totals["two"], "one": totals["one"],
                 "not_yet": totals["doing"] + totals["none"]},
        "schools": rows,
        "courses": courses,
        "months": by_month(ids, school_by_uid, cert_at,
                           [] if school else [r["school"] for r in rows],
                           all_name=school or ALL_SCHOOLS),
        "not_joined": (_not_started_by_school().get(school, 0) if school
                       else sum(_not_started_by_school().values())),
        "school": school or "",
        "school_choices": choices,
        "grade10": grade10(graduates),
    }


# ------------------------------------------------------------------ by month

MONTH_NAMES = ["ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני", "יולי", "אוגוסט",
               "ספטמבר", "אוקטובר", "נובמבר", "דצמבר"]
ALL_SCHOOLS = "כל בתי הספר"
MAX_MONTHS = 12  # a school year and a little; older finishes still count in "so far"


def _month_of(dt):
    from .analytics import TZ

    day = dt.astimezone(TZ).date()
    return (day.year, day.month)


def _months_from(first, last):
    out = []
    y, m = first
    while (y, m) <= last:
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out[-MAX_MONTHS:]


def by_month(ids, school_by_uid, cert_at, school_order, all_name=ALL_SCHOOLS):
    """REQ-M.245. Lital, 2026-12-27: "תמונת מצב לפי כל בית ספר ולפי כל התקדמות
    לפי חודשים".

    For all the students and for each school, one row per month (Israel time),
    from the first month anything was done, up to this month:

    - `active`: students who completed at least one lesson of the path that month;
    - `lessons`: lessons of the path completed that month;
    - `one`, `two`: students who had finished at least one, and both, of the
      Scratch pair by the end of that month (so the last row is the snapshot's).

    A lesson counts by `progress.cohort_progress`'s rule (a required answer needs
    `quiz_passed`), dated `completed_at`, or `updated_at` for an old row with no
    date. A הדרכה is finished on the day its last lesson was done, or the day of
    its certificate if that came first. Counts only, a fixed number of queries.
    """
    from django.db.models import Count
    from django.utils import timezone

    from app.models import Course, UserVideoProgress, Video

    from .progress import _required_video_ids

    def empty(name):
        return {"school": name, "students": 0, "rows": [], "one": 0, "two": 0}

    if not ids:
        return {"all": empty(""), "schools": []}

    courses = {c.id: c for c in Course.objects.filter(slug__in=PATH_COURSES)}
    totals = {
        r["course_id"]: r["n"]
        for r in Video.objects.filter(course_id__in=list(courses)).values("course_id").annotate(n=Count("id"))
    }
    required = _required_video_ids(list(courses), courses) if courses else set()
    slug_of = {cid: c.slug for cid, c in courses.items()}

    lessons = defaultdict(Counter)  # month -> school -> lessons
    active = defaultdict(lambda: defaultdict(set))  # month -> school -> uids
    done_dates = defaultdict(list)  # (uid, slug) -> dates of counted lessons
    rows = UserVideoProgress.objects.filter(
        user_id__in=ids, video__course_id__in=list(courses)
    ).values_list("user_id", "video_id", "video__course_id", "quiz_passed", "completed_at", "updated_at")
    for uid, vid, cid, passed, completed, updated in rows:
        if vid in required and not passed:
            continue
        at = completed or updated
        if at is None:
            continue
        month = _month_of(at)
        school = school_by_uid.get(uid, NO_SCHOOL)
        lessons[month][school] += 1
        active[month][school].add(uid)
        done_dates[(uid, slug_of[cid])].append(at)

    # When each student finished each Scratch הדרכה, if they did.
    total_of = {c.slug: totals.get(cid, 0) for cid, c in courses.items()}
    finish_months = defaultdict(list)  # uid -> months a Scratch הדרכה was finished
    for uid in ids:
        for slug in PATH_COURSE_SCRATCH:
            when = []
            dates = done_dates.get((uid, slug)) or []
            if total_of.get(slug) and len(dates) >= total_of[slug]:
                when.append(max(dates))
            if (uid, slug) in cert_at and cert_at[(uid, slug)]:
                when.append(cert_at[(uid, slug)])
            if when:
                finish_months[uid].append(_month_of(min(when)))
    for uid in finish_months:
        finish_months[uid].sort()

    now = _month_of(timezone.now())
    seen = [m for m in lessons] + [m for ms in finish_months.values() for m in ms]
    months = _months_from(min(seen) if seen else now, max(now, max(seen) if seen else now))

    def block(name, uids, school=None):
        uids = list(uids)
        out = empty(name)
        out["students"] = len(uids)
        for (y, m) in months:
            if school is None:
                n_lessons = sum(lessons[(y, m)].values())
                n_active = sum(len(s) for s in active[(y, m)].values())
            else:
                n_lessons = lessons[(y, m)][school]
                n_active = len(active[(y, m)][school])
            reached = [sum(1 for fm in finish_months.get(uid, ()) if fm <= (y, m)) for uid in uids]
            out["rows"].append({
                "key": f"{y}-{m:02d}",
                "label": f"{MONTH_NAMES[m - 1]} {y}",
                "active": n_active,
                "lessons": n_lessons,
                "one": sum(1 for n in reached if n >= 1),
                "two": sum(1 for n in reached if n >= 2),
            })
        if out["rows"]:
            out["one"] = out["rows"][-1]["one"]
            out["two"] = out["rows"][-1]["two"]
        return out

    members = defaultdict(list)
    for uid in ids:
        members[school_by_uid.get(uid, NO_SCHOOL)].append(uid)
    return {
        "all": block(all_name, ids),
        "schools": [block(name, members[name], school=name) for name in school_order],
    }
