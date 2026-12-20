"""תמונת מצב: how many students there are, and how many finished one or two
הדרכות, by school (SPR-M.100, REQ-M.240).

Lital, 2026-12-20: "אני רוצה שתתן לי תמונת מצב על כלל התלמידים. כמה תלמידים
רשומים לנו, כמה סיימו כבר 2 [הדרכות], כמה סיימו [הדרכה] 1, חלוקה לפי בתי ספר."

The population and the school of each student are the ones מגמות reads
(`analytics.population`): `visible_members` minus the adults, so a program
manager counts her own world and root counts everybody (REQ-M.88, REQ-M.97).
A finished הדרכה is a `CourseCertificate`, babook's own row (RULE-3), the same
row the funnel on מגמות counts. Three queries in all, whatever the size.
Every number is a count; nothing here names a child.
"""

from collections import Counter, defaultdict

from .analytics import NO_SCHOOL, population

BANDS = ("two", "one", "none")
BAND_LABELS = {
    "two": "סיימו 2 הדרכות או יותר",
    "one": "סיימו הדרכה אחת",
    "none": "עוד לא סיימו הדרכה",
}


def _band(finished):
    if finished >= 2:
        return "two"
    if finished == 1:
        return "one"
    return "none"


def _pct(n, of):
    return round(n * 100 / of) if of else 0


def snapshot(user):
    """`{"total", "bands": [...], "schools": [...]}` for this reader's world."""
    from app.models import CourseCertificate

    people = population(user)
    finished = Counter(
        CourseCertificate.objects.filter(user_id__in=list(people)).values_list("user_id", flat=True)
    )
    totals = Counter()
    by_school = defaultdict(Counter)
    for uid, school in people.items():
        band = _band(finished.get(uid, 0))
        totals[band] += 1
        by_school[school][band] += 1
        by_school[school]["total"] += 1

    total = len(people)
    rows = [
        {
            "school": school,
            "total": c["total"],
            "two": c["two"],
            "one": c["one"],
            "none": c["none"],
            "done_pct": _pct(c["two"] + c["one"], c["total"]),
        }
        for school, c in by_school.items()
    ]
    # Most students first; the students with no school last, whatever their number.
    rows.sort(key=lambda r: (r["school"] == NO_SCHOOL, -r["total"], r["school"]))
    return {
        "total": total,
        "done_pct": _pct(totals["two"] + totals["one"], total),
        "bands": [
            {"key": b, "label": BAND_LABELS[b], "value": totals[b], "pct": _pct(totals[b], total)}
            for b in BANDS
        ],
        "schools": rows,
    }
