"""Events and outputs (Epic K, spec 7.2 #2-3): the forum's calendar, past and
coming, and the outputs of each event.

Reading follows `access.visible` (each row says who sees it, a material never
wider than its event). Writing is the committee's and the admin's
(`access.may_write`), through these pages or the API; every change is logged.
Files go to private storage and are served here, with an access log row.
"""

import os

from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import access
from .api import _snapshot, log_change
from .models import INSTITUTION, AccessLog, EventMaterial, ForumEvent, Program
from .models_forum import CIRCLE_CHOICES
from .views import _serve

MAX_FILE_MB = 100
ALLOWED = {".pdf", ".ppt", ".pptx", ".doc", ".docx", ".xls", ".xlsx", ".odt", ".odp", ".txt", ".md",
           ".mp3", ".m4a", ".wav", ".mp4", ".mov", ".webm", ".png", ".jpg", ".jpeg", ".zip"}
CIRCLES = dict(CIRCLE_CHOICES)


def _may_edit(user):
    return access.may_write(user, ForumEvent)


def _door(user):
    """Q.8: who cannot add events or outputs is told why, and the next step,
    instead of seeing no button at all. "anon" (sign in), "waiting" (a request
    to be a committee member waits for an admin), or "ask" (no request yet).
    None for whoever may add."""
    if _may_edit(user):
        return None
    if not user.is_authenticated:
        return "anon"
    from .models import Role, RoleRequest
    waiting = RoleRequest.objects.filter(user=user, status="open", role_kind=Role.COMMITTEE_MEMBER).exists()
    return "waiting" if waiting else "ask"


def _visible_materials(event, user):
    return list(access.visible(EventMaterial.objects.filter(event=event), user))


def events_page(request):
    rows = list(access.visible(ForumEvent.objects.all(), request.user).prefetch_related("materials"))
    today = timezone.localdate()
    coming = sorted([e for e in rows if e.last_day >= today],
                    key=lambda e: (e.date_unknown, e.starts_on,e.starts_time or timezone.datetime.min.time(), e.pk))
    past = [e for e in rows if e.last_day < today]
    seen = {m.pk for m in access.visible(EventMaterial.objects.filter(event__in=rows), request.user)}
    for e in rows:
        e.shown_materials = [m for m in e.materials.all() if m.pk in seen]
    return render(request, "academia360/events.html", {
        "section": "events", "coming": coming, "past": past, "may_edit": _may_edit(request.user),
        "kinds": ForumEvent.KINDS, "circles": CIRCLE_CHOICES, "default_circle": INSTITUTION,
        "signed_in": request.user.is_authenticated, "door": _door(request.user),
    })


def events_howto(request):
    """Q.7: how a committee member adds an event or an output, from no
    account at all to the file on the event's page, in numbered steps."""
    return render(request, "academia360/events_howto.html", {
        "section": "events", "may_edit": _may_edit(request.user),
        "signed_in": request.user.is_authenticated, "circles": CIRCLE_CHOICES, "max_mb": MAX_FILE_MB,
    })


def event_page(request, pk):
    event = ForumEvent.objects.filter(pk=pk).first()
    if event is None:
        raise Http404
    if not access.can_see(request.user, event):
        if not request.user.is_authenticated:
            return redirect(f"{_login()}?next={request.get_full_path()}")
        return access.no_access(request)
    return render(request, "academia360/event.html", {
        "section": "events", "event": event, "materials": _visible_materials(event, request.user),
        "may_edit": _may_edit(request.user), "kinds": ForumEvent.KINDS, "material_kinds": EventMaterial.KINDS,
        "circles": CIRCLE_CHOICES, "circle_word": CIRCLES.get(event.circle, ""), "max_mb": MAX_FILE_MB,
        "door": _door(request.user),
    })


def _login():
    from django.urls import reverse
    return reverse("academia360:login")


def _clean_event(post, event):
    """Fill an event from a form; the errors, in Hebrew, or none."""
    errors = []
    event.title = (post.get("title") or "").strip()[:200]
    if not event.title:
        errors.append("צריך כותרת.")
    kind = post.get("kind") or ForumEvent.FORUM
    event.kind = kind if kind in dict(ForumEvent.KINDS) else ForumEvent.FORUM
    from datetime import date, time
    # Q.5: how much of the date is known: the day, the month only, or nothing
    # yet ("month_only=1" still means the month, as before the choice existed)
    when = post.get("when") or ("month" if post.get("month_only") == "1" else "day")
    event.date_unknown = when == "unknown"
    event.month_only = when == "month"
    try:
        event.starts_on = date.fromisoformat(post.get("starts_on") or "")
    except ValueError:
        if event.date_unknown:
            event.starts_on = getattr(event, "starts_on", None) or timezone.localdate().replace(day=1)
        else:
            errors.append("צריך תאריך, או לבחור שהמועד טרם נקבע.")
    if event.month_only and getattr(event, "starts_on", None):
        event.starts_on = event.starts_on.replace(day=1)
    raw_time = (post.get("starts_time") or "").strip()
    try:
        event.starts_time = time.fromisoformat(raw_time) if raw_time else None
    except ValueError:
        errors.append("השעה לא ברורה.")
    raw_end = (post.get("ends_on") or "").strip()
    try:
        event.ends_on = date.fromisoformat(raw_end) if raw_end else None
    except ValueError:
        errors.append("תאריך הסיום לא ברור.")
    if event.ends_on and getattr(event, "starts_on", None) and event.ends_on < event.starts_on:
        errors.append("תאריך הסיום לפני תאריך ההתחלה.")
    event.place = (post.get("place") or "").strip()[:200]
    url = (post.get("online_url") or "").strip()
    if url and not url.startswith(("https://", "http://")):
        errors.append("קישור צריך להתחיל ב־https://")
    event.online_url = url[:200]
    event.description = (post.get("description") or "").strip()
    circle = post.get("circle") or INSTITUTION
    event.circle = circle if circle in CIRCLES else INSTITUTION
    event.published = post.get("published", "1") == "1"
    return errors


@require_POST
def save_event(request, pk=None):
    if not _may_edit(request.user):
        return access.no_access(request)
    event = get_object_or_404(ForumEvent, pk=pk) if pk else ForumEvent(program=Program.objects.order_by("pk").first())
    before = _snapshot(event) if pk else None
    errors = _clean_event(request.POST, event)
    if errors:
        for e in errors:
            messages.error(request, e)
        return redirect("academia360:event", pk=pk) if pk else redirect("academia360:events")
    event.save()
    log_change(request, event, before=before)
    messages.success(request, "האירוע נשמר.")
    return redirect("academia360:event", pk=event.pk)


@require_POST
def delete_event(request, pk):
    event = get_object_or_404(ForumEvent, pk=pk)
    if not _may_edit(request.user):
        return access.no_access(request)
    if request.POST.get("confirm") != "1":
        messages.error(request, "כדי למחוק צריך לסמן את התיבה.")
        return redirect("academia360:event", pk=pk)
    for m in event.materials.all():
        _drop_material(request, m)
    log_change(request, event, before=_snapshot(event), deleted=True)
    event.delete()
    messages.success(request, "האירוע נמחק, עם החומרים שלו.")
    return redirect("academia360:events")


@require_POST
def add_material(request, pk):
    event = get_object_or_404(ForumEvent, pk=pk)
    if not access.may_write(request.user, EventMaterial):
        return access.no_access(request)
    upload = request.FILES.get("file")
    url = (request.POST.get("url") or "").strip()
    title = (request.POST.get("title") or "").strip()[:200]
    kind = request.POST.get("kind") or EventMaterial.PRESENTATION
    circle = request.POST.get("circle") or event.circle
    problem = None
    if not upload and not url:
        problem = "צריך קובץ או קישור."
    elif url and not url.startswith(("https://", "http://")):
        problem = "קישור צריך להתחיל ב־https://"
    elif upload and os.path.splitext(upload.name)[1].lower() not in ALLOWED:
        problem = "סוג הקובץ הזה לא נתמך. אפשר PDF, מצגת, מסמך, גיליון, תמונה, הקלטה או וידאו."
    elif upload and upload.size > MAX_FILE_MB * 1024 * 1024:
        problem = f"הקובץ גדול מ־{MAX_FILE_MB} MB. להקלטה ארוכה עדיף קישור (YouTube, Drive)."
    if problem:
        messages.error(request, problem)
        return redirect("academia360:event", pk=pk)
    row = EventMaterial(event=event, kind=kind if kind in dict(EventMaterial.KINDS) else EventMaterial.OTHER,
                        title=title or (upload.name if upload else url)[:200], url=url[:200],
                        note=(request.POST.get("note") or "").strip(),
                        circle=circle if circle in CIRCLES else event.circle,
                        order=event.materials.count(), added_by=request.user)
    if upload:
        row.original_name = os.path.basename(upload.name)[:300]
        row.size = upload.size
        row.file.save(row.original_name, upload, save=False)
    row.save()
    log_change(request, row)
    messages.success(request, "החומר נוסף.")
    return redirect("academia360:event", pk=pk)


def _drop_material(request, row):
    log_change(request, row, before=_snapshot(row), deleted=True)
    if row.file:
        row.file.storage.delete(row.file.name)


@require_POST
def delete_material(request, pk):
    row = get_object_or_404(EventMaterial, pk=pk)
    if not access.may_write(request.user, EventMaterial, row):
        return access.no_access(request)
    event_pk = row.event_id
    _drop_material(request, row)
    row.delete()
    messages.success(request, "החומר הוסר.")
    return redirect("academia360:event", pk=event_pk)


def material_file(request, pk):
    """A material's file, for whoever may see the material, with an access
    log row. A public material opens to anyone; never a storage URL."""
    row = EventMaterial.objects.filter(pk=pk).select_related("event").first()
    if row is None or not row.file:
        raise Http404
    if not access.can_see(request.user, row):
        if not request.user.is_authenticated:
            return redirect(f"{_login()}?next={request.get_full_path()}")
        return access.no_access(request)
    download = bool(request.GET.get("download"))
    AccessLog.objects.create(user=request.user if request.user.is_authenticated else None,
                             target_model="academia360.EventMaterial", target_id=str(row.pk),
                             action="download" if download else "view")
    return _serve(request, row, row.original_name or row.file.name.rsplit("/", 1)[-1], download)
