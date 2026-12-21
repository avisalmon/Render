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

    return list(
        visible_students(user)
        .exclude(status__in=(Student.REJECTED, Student.REVOKED))
        .select_related("user", "user__matazim_profile__school", "leader")
        .prefetch_related("classes", "leader__classes")
    )


def snapshot(user):
    """`{"total", "bands", "schools", "courses", ...}` for this reader's world."""
    from app.models import CourseCertificate, Enrollment

    from .progress import cohort_progress

    students = _students(user)
    ids = [s.user_id for s in students]
    progress = cohort_progress(students, PATH_COURSES) if ids else {}
    certs = set(
        CourseCertificate.objects.filter(user_id__in=ids, course__slug__in=PATH_COURSES)
        .values_list("user_id", "course__slug")
    )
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
        school = _school_of(student)
        totals[band] += 1
        by_school[school][band] += 1
        by_school[school]["total"] += 1

    total = len(students)
    rows = [
        {
            "school": school,
            "total": c["total"],
            "two": c["two"],
            "one": c["one"],
            "not_yet": c["doing"] + c["none"],
            "done_pct": _pct(c["two"] + c["one"], c["total"]),
        }
        for school, c in by_school.items()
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
        "not_joined": sum(_not_started_by_school().values()),
    }
