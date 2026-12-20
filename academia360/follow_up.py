"""The follow-up committee's tab, "הוועדה" (Q.4, Q.11, the program's lead).

Q.4 (2026-12-13): the members as the CHE published them. Q.11 (2026-12-20):
the roster moves to its own tab in the bar, open to everyone, each member
with a short bio; the committee's materials (the submissions, the letters
answering them, the first report, the letters answering it, the summaries
of the committee's meetings) are named on the same page and opened to
committee members only. The public sees that they exist and who may read
them, never a count, a name or a link into them.

Reading the roster is public (`FollowUpMember.CIRCLE`). Adding, editing and
removing a member is the admin's, here or through the API
(`followupmembers`); every change is logged. This is the public list only:
who may enter the committee's room is a `Role`, given on the people page.
"""

from datetime import date

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from . import access
from .api import _snapshot, log_change
from .models import FollowUpMember, ForumEvent, Program, ResponseLetter, Submission


def _back():
    return redirect(reverse("academia360:committee_page"))


def _program():
    return Program.objects.order_by("pk").first()


def _materials():
    """What the committee's materials hold, for a committee member's eyes
    only: the caller checks the role first."""
    subs = Submission.objects.exclude(status="draft")
    letters = ResponseLetter.objects.all()
    meetings = list(ForumEvent.objects.filter(kind=ForumEvent.COMMITTEE_SESSION)
                    .prefetch_related("materials").order_by("-starts_on", "-pk"))
    return {
        "proposals": subs.filter(kind="proposal").count(),
        "proposal_letters": letters.filter(submission__kind="proposal").count(),
        "proposal_letters_sent": letters.filter(submission__kind="proposal", sent_at__isnull=False).count(),
        "reports": subs.filter(kind="execution_report").count(),
        "report_letters": letters.filter(submission__kind="execution_report").count(),
        "report_letters_sent": letters.filter(submission__kind="execution_report", sent_at__isnull=False).count(),
        "meetings": meetings,
    }


def page(request):
    program = _program()
    members = list(FollowUpMember.objects.filter(Q(program=program) | Q(program__isnull=True)))
    committee = access.is_committee(request.user)
    return render(request, "academia360/committee_page.html", {
        "section": "committee_page", "members": members,
        "members_source": next((m for m in members if m.source_url), None),
        "may_edit_members": access.may_write(request.user, FollowUpMember),
        "committee": committee,
        "materials": _materials() if committee else None,
    })


def _fields(request):
    """The form's fields, cleaned; an error message instead when one is wrong."""
    name = (request.POST.get("name") or "").strip()[:160]
    if not name:
        return None, "יש להזין שם."
    raw_date = (request.POST.get("as_of") or "").strip()
    try:
        as_of = date.fromisoformat(raw_date) if raw_date else None
    except ValueError:
        return None, "התאריך אינו תקין."
    url = (request.POST.get("source_url") or "").strip()[:500]
    if url and not url.startswith(("https://", "http://")):
        return None, "קישור צריך להתחיל ב־https://"
    return {
        "name": name, "title": (request.POST.get("title") or "").strip()[:40],
        "affiliation": (request.POST.get("affiliation") or "").strip()[:300],
        "bio": (request.POST.get("bio") or "").strip()[:600],
        "is_chair": request.POST.get("is_chair") == "1",
        "source": (request.POST.get("source") or "").strip()[:200], "source_url": url, "as_of": as_of,
    }, None


@require_POST
def add(request):
    if not access.may_write(request.user, FollowUpMember):
        return access.no_access(request)
    fields, error = _fields(request)
    if error:
        messages.error(request, error)
        return _back()
    program = _program()
    row = FollowUpMember.objects.create(
        program=program, order=FollowUpMember.objects.filter(program=program).count(), **fields)
    log_change(request, row)
    messages.success(request, "החבר/ה נוספו לרשימה.")
    return _back()


@require_POST
def save(request, pk):
    row = get_object_or_404(FollowUpMember, pk=pk)
    if not access.may_write(request.user, FollowUpMember, row):
        return access.no_access(request)
    fields, error = _fields(request)
    if error:
        messages.error(request, error)
        return _back()
    before = _snapshot(row)
    for key, value in fields.items():
        setattr(row, key, value)
    row.save()
    log_change(request, row, before=before)
    messages.success(request, "הפרטים נשמרו.")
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
