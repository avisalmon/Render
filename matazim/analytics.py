"""מגמות: the programme over time, read for the staff (SPR-M.99).

Avi, 2026-12-20: "אני רוצה יכולת אנליטיקה מצוינת, לראות כמה עשו איזה [הדרכה],
מתי, לפי לוחות זמנים. אני רוצה לראות ממש טרנדים ומגמות... לראות תמונה כללית."

**Everything here is a count over rows that already carry a time**, read in a
fixed number of queries for the whole period. Lessons completed come from
babook's `UserVideoProgress.completed_at` (RULE-3: the engine's rows, never a
copy); projects from `LessonModelSubmission.created_at`; הדרכות started and
finished from `Enrollment` and `CourseCertificate`; the funnel from the dates
`MemberProfile`, `EntranceAttempt` and `Student` already keep. The one thing
nothing kept, the opening of a lesson, is this app's own `ActivityEvent`
(REQ-M.239), written by the lesson views from the day it shipped.

**Scope is the data.** The population is `access.visible_members` minus the
adults in it (leaders, program managers, root), so a program manager reads her
own world and root reads everybody, exactly as on every other staff screen
(REQ-M.88, REQ-M.97). Nothing here names a child: every number is a count.

**Time is Israel's.** The site runs in UTC; a day here is a day in
`Asia/Jerusalem`, a week starts on Sunday, and the hours of the heatmap are the
hours the children actually sat down.
"""

from collections import Counter, defaultdict
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.db.models import Q
from django.utils import timezone

from .access import visible_members
from .content import REQUIRED_COURSE_SLUGS

TZ = ZoneInfo("Asia/Jerusalem")
PERIODS = (7, 30, 90, 365)
DEFAULT_DAYS = 30
BUCKETS = ("day", "week", "month")
DEFAULT_BUCKET = {7: "day", 30: "day", 90: "week", 365: "month"}
PERIOD_LABELS = {7: "7 ימים", 30: "30 יום", 90: "90 יום", 365: "שנה"}
BUCKET_LABELS = {"day": "לפי יום", "week": "לפי שבוע", "month": "לפי חודש"}
SERIES_CAP = 3  # named הדרכות on the stacked chart; the rest fold into "אחר"
OTHER = "אחר"
NO_SCHOOL = "לא צוין בית ספר"
MONTHS = ["ינו׳", "פבר׳", "מרץ", "אפר׳", "מאי", "יוני", "יולי", "אוג׳", "ספט׳", "אוק׳", "נוב׳", "דצמ׳"]
WEEKDAYS = ["א", "ב", "ג", "ד", "ה", "ו", "ש"]  # Sunday first
VIEW_GAP = timedelta(minutes=10)  # a reload inside this window is the same sitting


# ------------------------------------------------------------------ writing


def record(user, kind, course_slug="", lesson_order=None):
    """Keep one moment. Never raises: a failed count must not fail a lesson.

    A lesson opened twice in ten minutes is one sitting, not two, so the second
    opening of the same lesson by the same person inside `VIEW_GAP` is dropped.
    """
    from .models import ActivityEvent

    try:
        if not getattr(user, "is_authenticated", False):
            return None
        now = timezone.now()
        if kind in (ActivityEvent.LESSON_VIEW, ActivityEvent.TEST_LESSON_VIEW):
            recent = ActivityEvent.objects.filter(
                user=user, kind=kind, course_slug=course_slug,
                lesson_order=lesson_order, at__gte=now - VIEW_GAP,
            ).exists()
            if recent:
                return None
        return ActivityEvent.objects.create(
            user=user, kind=kind, course_slug=course_slug or "",
            lesson_order=lesson_order, at=now,
        )
    except Exception:  # pragma: no cover - the page matters more than the count
        return None


# ------------------------------------------------------------------ filters


def filters_from(params):
    """The page's four choices, read from the query string, every bad value
    replaced by the default rather than refused."""
    try:
        days = int(params.get("days", DEFAULT_DAYS))
    except (TypeError, ValueError):
        days = DEFAULT_DAYS
    if days not in PERIODS:
        days = DEFAULT_DAYS
    bucket = params.get("bucket") or DEFAULT_BUCKET[days]
    if bucket not in BUCKETS:
        bucket = DEFAULT_BUCKET[days]
    return {
        "days": days,
        "bucket": bucket,
        "course": (params.get("course") or "").strip()[:80],
        "school": (params.get("school") or "").strip()[:150],
    }


# ------------------------------------------------------------------ the scope


def _adults():
    """User ids that are staff in some sense: never counted as learners."""
    from django.contrib.auth.models import User

    from .models import Institution, Leader

    managers = Institution.objects.filter(managers__isnull=False).values("managers")
    return set(
        User.objects.filter(
            Q(pk__in=Leader.objects.values("user"))
            | Q(pk__in=managers)
            | Q(is_superuser=True)
        ).values_list("pk", flat=True)
    )


def population(user):
    """`{user_id: school name}` for everybody this reader may count.

    School as the schools report decides it (`schools._school_of`): the class
    they sit in, then the school they chose, then their leader's school.
    """
    from .models import Student
    from .schools import _school_of

    profiles = (
        visible_members(user)
        .exclude(user__in=_adults())
        .select_related("school")
        .values_list("user_id", "school__name")
    )
    out = {uid: (school or NO_SCHOOL) for uid, school in profiles}
    students = (
        Student.objects.filter(user_id__in=list(out))
        .select_related("user", "leader")
        .prefetch_related("classes", "leader__classes", "user__matazim_profile__school")
    )
    for student in students:
        out[student.user_id] = _school_of(student)
    return out


# ------------------------------------------------------------------ time


def _local(dt):
    return dt.astimezone(TZ)


def bucket_key(dt, bucket):
    """The local date a moment is counted under."""
    day = _local(dt).date()
    if bucket == "week":
        return day - timedelta(days=(day.weekday() + 1) % 7)  # back to Sunday
    if bucket == "month":
        return day.replace(day=1)
    return day


def _next_key(day, bucket):
    if bucket == "week":
        return day + timedelta(days=7)
    if bucket == "month":
        return (day.replace(day=28) + timedelta(days=4)).replace(day=1)
    return day + timedelta(days=1)


def bucket_label(day, bucket):
    if bucket == "month":
        return MONTHS[day.month - 1]
    return f"{day.day}.{day.month}"


def bucket_keys(start, end, bucket):
    keys = []
    key = bucket_key(start, bucket)
    last = bucket_key(end, bucket)
    while key <= last:
        keys.append(key)
        key = _next_key(key, bucket)
    return keys


# ------------------------------------------------------------------ reading


class Moment:
    __slots__ = ("at", "kind", "user_id", "slug")

    def __init__(self, at, kind, user_id, slug=""):
        self.at = at
        self.kind = kind
        self.user_id = user_id
        self.slug = slug or ""


LEARNING = ("completed", "view", "project", "enrolled", "finished")
ACTIVE = ("completed", "view", "project", "enrolled")


def moments(people, since, course=""):
    """Every dated thing the population did since `since`, as one list.

    Eight queries however many children there are. `course` narrows the
    learning kinds; the entrance and joining kinds carry no הדרכה.
    """
    from app.models import CourseCertificate, Enrollment, LessonModelSubmission, UserVideoProgress

    from .models import ActivityEvent, EntranceAttempt, MemberProfile, Student

    ids = list(people)
    out = []
    by_course = Q(video__course__slug=course) if course else Q()
    for at, uid, slug in UserVideoProgress.objects.filter(
        by_course, user_id__in=ids, completed_at__gte=since
    ).values_list("completed_at", "user_id", "video__course__slug"):
        out.append(Moment(at, "completed", uid, slug))
    for at, uid, slug in LessonModelSubmission.objects.filter(
        by_course, user_id__in=ids, created_at__gte=since
    ).values_list("created_at", "user_id", "video__course__slug"):
        out.append(Moment(at, "project", uid, slug))
    on_course = Q(course__slug=course) if course else Q()
    for at, uid, slug in Enrollment.objects.filter(
        on_course, user_id__in=ids, enrolled_at__gte=since
    ).values_list("enrolled_at", "user_id", "course__slug"):
        out.append(Moment(at, "enrolled", uid, slug))
    for at, uid, slug in CourseCertificate.objects.filter(
        on_course, user_id__in=ids, issued_at__gte=since
    ).values_list("issued_at", "user_id", "course__slug"):
        out.append(Moment(at, "finished", uid, slug))
    events = ActivityEvent.objects.filter(
        user_id__in=ids, at__gte=since,
        kind__in=(ActivityEvent.LESSON_VIEW, ActivityEvent.TEST_LESSON_VIEW),
    )
    if course:
        events = events.filter(course_slug=course)
    for at, uid, slug in events.values_list("at", "user_id", "course_slug"):
        out.append(Moment(at, "view", uid, slug))
    for at, uid in MemberProfile.objects.filter(
        user_id__in=ids, first_seen_at__gte=since
    ).values_list("first_seen_at", "user_id"):
        out.append(Moment(at, "entered", uid))
    for at, uid in EntranceAttempt.objects.filter(
        member__user_id__in=ids, submitted_at__gte=since
    ).values_list("submitted_at", "member__user_id"):
        out.append(Moment(at, "test_submitted", uid))
    for at, uid in Student.objects.filter(
        user_id__in=ids, leader__isnull=False, joined_at__gte=since
    ).values_list("joined_at", "user_id"):
        out.append(Moment(at, "joined", uid))
    for at, uid in Student.objects.filter(
        user_id__in=ids, certified_at__isnull=False, certified_at__gte=since
    ).values_list("certified_at", "user_id"):
        out.append(Moment(at, "certified", uid))
    return out


def _course_titles(slugs):
    from app.models import Course

    titles = dict(Course.objects.filter(slug__in=slugs).values_list("slug", "title"))
    return {slug: titles.get(slug) or slug for slug in slugs}


def _delta(now, before):
    diff = now - before
    if diff > 0:
        return {"sign": "up", "text": f"+{diff}"}
    if diff < 0:
        return {"sign": "down", "text": f"{diff}"}
    return {"sign": "same", "text": "ללא שינוי"}


def _kpi(label, now, before, hint=""):
    return {"label": label, "value": now, "before": before, "delta": _delta(now, before), "hint": hint}


def _columns(keys, counts, bucket):
    """A column chart as data: each column's height as a share of the tallest.

    Labels only on every n-th column, so thirty days do not print thirty
    collided dates; the table twin below the chart carries every value.
    """
    top = max(counts.values(), default=0)
    step = max(1, -(-len(keys) // 8))
    cols = []
    for i, key in enumerate(keys):
        value = counts.get(key, 0)
        cols.append({
            "key": key.isoformat(),
            "label": bucket_label(key, bucket),
            "value": value,
            "pct": round(value * 100 / top) if top else 0,
            "labelled": i % step == 0 or i == len(keys) - 1,
        })
    return {"max": top, "total": sum(counts.values()), "cols": cols}


def report(user, days=DEFAULT_DAYS, bucket=None, course="", school=""):
    """Everything the מגמות page shows, as plain dicts and lists."""
    from app.models import CourseCertificate, Enrollment

    bucket = bucket if bucket in BUCKETS else DEFAULT_BUCKET[days]
    now = timezone.now()
    start = now - timedelta(days=days)
    prev_start = start - timedelta(days=days)

    everybody = population(user)
    schools = sorted(set(everybody.values()))
    people = {uid: s for uid, s in everybody.items() if s == school} if school else everybody
    all_moments = moments(people, prev_start, course=course)
    now_m = [m for m in all_moments if m.at >= start]
    before_m = [m for m in all_moments if m.at < start]

    def count(ms, kind):
        return sum(1 for m in ms if m.kind == kind)

    def actives(ms):
        return len({m.user_id for m in ms if m.kind in ACTIVE})

    kpis = [
        _kpi("לומדים פעילים", actives(now_m), actives(before_m), "מי שפתח שיעור, השלים שיעור או שמר פרויקט"),
        _kpi("שיעורים שהושלמו", count(now_m, "completed"), count(before_m, "completed")),
        _kpi("פרויקטים שנשמרו", count(now_m, "project"), count(before_m, "project")),
        _kpi("הדרכות שהסתיימו", count(now_m, "finished"), count(before_m, "finished"), "תעודת סיום של הדרכה"),
        _kpi("נכנסו לראשונה", count(now_m, "entered"), count(before_m, "entered")),
        _kpi("הצטרפו למוביל/ה", count(now_m, "joined"), count(before_m, "joined")),
        _kpi("הוסמכו כמטצים", count(now_m, "certified"), count(before_m, "certified")),
    ]

    keys = bucket_keys(start, now, bucket)
    per_bucket = defaultdict(Counter)
    active_users = defaultdict(set)
    for m in now_m:
        key = bucket_key(m.at, bucket)
        per_bucket[m.kind][key] += 1
        if m.kind in ACTIVE:
            active_users[key].add(m.user_id)
    timeline = {
        "completed": _columns(keys, per_bucket["completed"], bucket),
        "active": _columns(keys, Counter({k: len(v) for k, v in active_users.items()}), bucket),
        "projects": _columns(keys, per_bucket["project"], bucket),
        "entered": _columns(keys, per_bucket["entered"], bucket),
    }

    # Per הדרכה, stacked by bucket. Series in a fixed order: the required
    # track first, then by how much happened, the tail folded into אחר.
    # The order never changes with the period, so a הדרכה keeps its colour.
    completed_by_slug = Counter(m.slug for m in now_m if m.kind == "completed" and m.slug)
    ordered = [s for s in REQUIRED_COURSE_SLUGS if s in completed_by_slug or not course]
    ordered += [s for s, _ in completed_by_slug.most_common() if s not in ordered]
    if course:
        ordered = [course]
    named = ordered[:SERIES_CAP]
    folded = set(ordered[SERIES_CAP:])
    titles = _course_titles(set(ordered) | set(REQUIRED_COURSE_SLUGS))
    series = [{"slot": i + 1, "slug": s, "title": titles.get(s, s), "total": completed_by_slug.get(s, 0)}
              for i, s in enumerate(named)]
    if folded:
        series.append({"slot": len(named) + 1, "slug": OTHER, "title": OTHER,
                       "total": sum(completed_by_slug[s] for s in folded)})
    stack_counts = defaultdict(Counter)
    for m in now_m:
        if m.kind == "completed" and m.slug:
            label = OTHER if m.slug in folded else m.slug
            stack_counts[bucket_key(m.at, bucket)][label] += 1
    stack_top = max((sum(c.values()) for c in stack_counts.values()), default=0)
    step = max(1, -(-len(keys) // 8))
    stacked = []
    for i, key in enumerate(keys):
        segs = []
        for s in series:
            value = stack_counts[key].get(s["slug"], 0)
            if value:
                segs.append({"slot": s["slot"], "title": s["title"], "value": value,
                             "pct": round(value * 100 / stack_top) if stack_top else 0})
        stacked.append({"key": key.isoformat(), "label": bucket_label(key, bucket),
                        "total": sum(stack_counts[key].values()), "segments": segs,
                        "labelled": i % step == 0 or i == len(keys) - 1})
    by_course_chart = {"series": series, "cols": stacked, "max": stack_top,
                       "total": sum(completed_by_slug.values())}

    # The הדרכות table: everything our people ever started, with the period's
    # numbers beside the all-time ones.
    started_all = Counter()
    for slug in Enrollment.objects.filter(user_id__in=list(people)).values_list("course__slug", flat=True):
        started_all[slug] += 1
    slugs = set(started_all) | set(completed_by_slug)
    if course:
        slugs = {course}
    titles.update(_course_titles(slugs - set(titles)))
    finished_all = Counter(
        CourseCertificate.objects.filter(user_id__in=list(people)).values_list("course__slug", flat=True)
    )
    period = defaultdict(Counter)
    learners_by_slug = defaultdict(set)
    for m in now_m:
        if m.slug:
            period[m.slug][m.kind] += 1
            if m.kind in ACTIVE:
                learners_by_slug[m.slug].add(m.user_id)
    course_rows = []
    for slug in slugs:
        course_rows.append({
            "slug": slug,
            "title": titles.get(slug, slug),
            "required": slug in REQUIRED_COURSE_SLUGS,
            "learners": len(learners_by_slug[slug]),
            "started": period[slug]["enrolled"],
            "completed": period[slug]["completed"],
            "views": period[slug]["view"],
            "projects": period[slug]["project"],
            "finished": period[slug]["finished"],
            "started_all": started_all.get(slug, 0),
            "finished_all": finished_all.get(slug, 0),
        })
    course_rows.sort(key=lambda r: (-r["completed"], -r["learners"], -r["started_all"], r["title"]))

    funnel = _funnel(people, now_m)
    school_rows = _schools(people, now_m)
    heat = _heatmap(now_m)

    return {
        "days": days,
        "bucket": bucket,
        "course": course,
        "school": school,
        "start": _local(start),
        "end": _local(now),
        "people": len(people),
        "kpis": kpis,
        "timeline": timeline,
        "by_course": by_course_chart,
        "courses": course_rows,
        "course_choices": sorted(
            ({"slug": s, "title": titles.get(s, s)} for s in set(started_all) | set(REQUIRED_COURSE_SLUGS)),
            key=lambda c: (c["slug"] not in REQUIRED_COURSE_SLUGS, c["title"]),
        ),
        "schools": school_rows,
        "school_choices": schools,
        "funnel": funnel,
        "heat": heat,
        "summary": _summary(days, kpis, course_rows, titles),
    }


def _funnel(people, now_m):
    """The whole programme as seven steps, all time, with the period's count
    beside each. Always the whole scope: a הדרכה filter does not apply to the
    entrance test."""
    from app.models import CourseCertificate, Enrollment

    from .models import EntranceAttempt, MemberProfile, Student

    ids = list(people)
    profiles = MemberProfile.objects.filter(user_id__in=ids)
    students = Student.objects.filter(user_id__in=ids)
    in_period = Counter(m.kind for m in now_m)
    steps = [
        ("נכנסו לאתר", profiles.count(), in_period["entered"]),
        ("הגישו את מבחן הכניסה",
         EntranceAttempt.objects.filter(member__user_id__in=ids, submitted_at__isnull=False)
         .values("member_id").distinct().count(),
         in_period["test_submitted"]),
        ("עברו את המבחן או קיבלו פטור",
         profiles.filter(Q(entrance_test_passed_at__isnull=False) | Q(entrance_waived_at__isnull=False)).count(),
         None),
        ("הצטרפו למוביל/ה", students.filter(leader__isnull=False).count(), in_period["joined"]),
        ("התחילו הדרכה",
         Enrollment.objects.filter(user_id__in=ids).values("user_id").distinct().count(),
         len({m.user_id for m in now_m if m.kind == "enrolled"})),
        ("סיימו הדרכה",
         CourseCertificate.objects.filter(user_id__in=ids).values("user_id").distinct().count(),
         len({m.user_id for m in now_m if m.kind == "finished"})),
        ("הוסמכו כמטצים", students.filter(status=Student.CERTIFIED).count(), in_period["certified"]),
    ]
    top = max((n for _, n, _ in steps), default=0)
    return [
        {"label": label, "value": n, "recent": recent, "pct": round(n * 100 / top) if top else 0}
        for label, n, recent in steps
    ]


def _schools(people, now_m):
    by_school = defaultdict(lambda: {"learners": 0, "active": set(), "completed": 0, "projects": 0})
    for uid, school in people.items():
        by_school[school]["learners"] += 1
    for m in now_m:
        school = people.get(m.user_id)
        if school is None:
            continue
        if m.kind in ACTIVE:
            by_school[school]["active"].add(m.user_id)
        if m.kind == "completed":
            by_school[school]["completed"] += 1
        elif m.kind == "project":
            by_school[school]["projects"] += 1
    rows = [
        {"school": s, "learners": d["learners"], "active": len(d["active"]),
         "completed": d["completed"], "projects": d["projects"]}
        for s, d in by_school.items()
    ]
    rows.sort(key=lambda r: (-r["active"], -r["completed"], -r["learners"], r["school"]))
    return rows


def _heatmap(now_m):
    """When they learn: Israeli weekday by hour, for the learning kinds."""
    cells = Counter()
    for m in now_m:
        if m.kind in ("completed", "view", "project"):
            local = _local(m.at)
            cells[((local.weekday() + 1) % 7, local.hour)] += 1
    top = max(cells.values(), default=0)
    rows = []
    for d in range(7):
        hours = []
        for h in range(24):
            n = cells.get((d, h), 0)
            level = 0 if not n else min(5, 1 + round(4 * n / top)) if top else 0
            hours.append({"hour": h, "value": n, "level": level})
        rows.append({"day": WEEKDAYS[d], "hours": hours})
    peak_day = peak_hours = ""
    if cells:
        by_day = Counter()
        by_hour = Counter()
        for (d, h), n in cells.items():
            by_day[d] += n
            by_hour[h] += n
        peak_day = "יום " + WEEKDAYS[by_day.most_common(1)[0][0]] + "׳"
        hour = by_hour.most_common(1)[0][0]
        peak_hours = f"{hour:02d}:00 עד {(hour + 1) % 24:02d}:00"
    return {"rows": rows, "max": top, "total": sum(cells.values()),
            "peak_day": peak_day, "peak_hours": peak_hours}


def _summary(days, kpis, course_rows, titles):
    """One sentence for the top of the page."""
    by = {k["label"]: k["value"] for k in kpis}
    period = PERIOD_LABELS[days]
    if not by["לומדים פעילים"]:
        return f"ב{period} האחרונים אף אחד לא פתח שיעור ולא השלים אחד."
    busiest = course_rows[0]["title"] if course_rows and course_rows[0]["completed"] else ""
    text = (f"ב{period} האחרונים {by['לומדים פעילים']} לומדים היו פעילים, "
            f"השלימו {by['שיעורים שהושלמו']} שיעורים ושמרו {by['פרויקטים שנשמרו']} פרויקטים.")
    if busiest:
        text += f" ההדרכה הפעילה ביותר: {busiest}."
    return text
