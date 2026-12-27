"""מגמות: the staff's view of the programme over time (SPR-M.99).

Read-only, like the other two reports in `overview_views`, and behind the same
door: `is_program_manager`, which is true for root too. The numbers come from
`analytics.report`, read through the scope functions; the page only chooses
the period and draws.
"""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from . import analytics
from .overview_views import _staff_or_403
from .views import shell

LOGIN_URL = "/matazim/login/"


@login_required(login_url=LOGIN_URL)
def staff_analytics(request):
    """REQ-M.239. Avi, 2026-12-20: כמה עשו איזה [הדרכה], מתי, לפי לוחות זמנים."""
    _staff_or_403(request)
    chosen = analytics.filters_from(request.GET)
    data = analytics.report(request.user, **chosen)
    periods = [
        {"days": d, "label": analytics.PERIOD_LABELS[d], "on": d == chosen["days"]}
        for d in analytics.PERIODS
    ]
    buckets = [
        {"key": b, "label": analytics.BUCKET_LABELS[b], "on": b == chosen["bucket"]}
        for b in analytics.BUCKETS
    ]
    return render(
        request,
        "matazim/staff_analytics.html",
        shell(request, "staff", data=data, periods=periods, buckets=buckets, chosen=chosen),
    )


@login_required(login_url=LOGIN_URL)
def staff_snapshot(request):
    """REQ-M.240. Lital, 2026-12-20: כמה תלמידים רשומים, כמה סיימו 2, כמה סיימו 1,
    חלוקה לפי בתי ספר."""
    from .snapshot import snapshot

    _staff_or_403(request)
    # REQ-M.246. Lital, 2026-12-27: "אני יכולה שתמונת מצב תפולטר לפי בתי ספר?"
    data = snapshot(request.user, school=request.GET.get("school") or None)
    return render(request, "matazim/staff_snapshot.html", shell(request, "staff", data=data))
