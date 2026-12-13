"""The follow-up committee's public roster (Q.4, the program's lead,
2026-12-13): the members as the CHE published them, on the program page.

Reading is public (`FollowUpMember.CIRCLE`). Adding and removing a member is
the admin's, from the program page or the API (`followupmembers`); every
change is logged. This is the public list only: who may enter the
committee's room is a `Role`, given on the people page.
"""

from datetime import date

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from . import access
from .api import _snapshot, log_change
from .models import FollowUpMember, Program

ANCHOR = "#committee"


def _back():
    from django.urls import reverse

    return redirect(reverse("academia360:program") + ANCHOR)


@require_POST
def add(request):
    if not access.may_write(request.user, FollowUpMember):
        return access.no_access(request)
    name = (request.POST.get("name") or "").strip()[:160]
    if not name:
        messages.error(request, "יש להזין שם.")
        return _back()
    raw_date = (request.POST.get("as_of") or "").strip()
    try:
        as_of = date.fromisoformat(raw_date) if raw_date else None
    except ValueError:
        messages.error(request, "התאריך אינו תקין.")
        return _back()
    url = (request.POST.get("source_url") or "").strip()[:500]
    if url and not url.startswith(("https://", "http://")):
        messages.error(request, "קישור צריך להתחיל ב־https://")
        return _back()
    program = Program.objects.order_by("pk").first()
    row = FollowUpMember.objects.create(
        program=program, name=name, title=(request.POST.get("title") or "").strip()[:40],
        affiliation=(request.POST.get("affiliation") or "").strip()[:300],
        is_chair=request.POST.get("is_chair") == "1",
        order=FollowUpMember.objects.filter(program=program).count(),
        source=(request.POST.get("source") or "").strip()[:200], source_url=url, as_of=as_of,
    )
    log_change(request, row)
    messages.success(request, "החבר/ה נוספו לרשימה.")
    return _back()


@require_POST
def delete(request, pk):
    row = get_object_or_404(FollowUpMember, pk=pk)
    if not access.may_write(request.user, FollowUpMember, row):
        return access.no_access(request)
    log_change(request, row, before=_snapshot(row), deleted=True)
    row.delete()
    messages.success(request, "הוסר/ה מהרשימה.")
    return _back()
