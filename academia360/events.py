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
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import access
from .api import _snapshot, log_change
from .models import INSTITUTION, AccessLog, EventMaterial, ForumEvent, MaterialPasscode, Program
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


# ------------------------------------------------ Q.12: the outputs' password

SESSION_KEY = "a360_materials_pass"
TRIES_PER_WINDOW = 8          # wrong passwords per visitor
TRY_WINDOW_SECONDS = 15 * 60  # in this many seconds
# Security sweep 2026-12-24: the visitor's address comes from X-Forwarded-For,
# whose first entry the visitor writes, so the per-visitor cap alone could be
# walked around with a made-up address per try. Every wrong guess also counts
# toward one cap for the whole site, which no header changes.
TRIES_ALL_PER_WINDOW = 30
ALL_KEY = "a360-mat-pass-all"  # not under the per-visitor prefix, so no header can name it
MIN_PASSCODE = 8


def needs_passcode(user):
    """Q.12: who must type the shared password to open an output: the public,
    signed in or not. The committee, the admins and the institutions'
    program leaders open what their circle shows them, as before."""
    from .models import Role
    held = access.roles(user)
    return not (access.is_committee(user) or Role.LEADER in held)


def materials_locked(request):
    """True while this visitor must still type the password (or none is set
    yet, so nothing opens to them)."""
    if not needs_passcode(request.user):
        return False
    code = MaterialPasscode.current()
    session = getattr(request, "session", None)
    return code is None or session is None or session.get(SESSION_KEY) != code.stamp


def _visitor(request):
    from .accounts import _visitor as visitor
    return visitor(request)


def _safe_next(request, raw):
    from django.urls import reverse
    from django.utils.http import url_has_allowed_host_and_scheme
    if raw and url_has_allowed_host_and_scheme(raw, allowed_hosts={request.get_host()},
                                               require_https=request.is_secure()):
        return raw
    return reverse("academia360:events")


def unlock(request):
    """Q.12: the page that asks for the outputs' password, and checks it."""
    from django.core.cache import cache
    nxt = _safe_next(request, request.POST.get("next") or request.GET.get("next"))
    if not materials_locked(request):
        return redirect(nxt)
    code = MaterialPasscode.current()
    problem = None
    if request.method == "POST":
        key = f"a360-mat-pass:{_visitor(request)}"
        tries = cache.get(key) or 0
        if tries >= TRIES_PER_WINDOW or (cache.get(ALL_KEY) or 0) >= TRIES_ALL_PER_WINDOW:
            problem = "היו יותר מדי ניסיונות. אפשר לנסות שוב בעוד רבע שעה."
        elif code is not None and code.matches(request.POST.get("passcode") or ""):
            request.session[SESSION_KEY] = code.stamp
            cache.delete(key)
            AccessLog.objects.create(user=request.user if request.user.is_authenticated else None,
                                     target_model="academia360.MaterialPasscode", target_id=str(code.pk),
                                     action="unlock")
            return redirect(nxt)
        else:
            for counter in (key, ALL_KEY):
                try:
                    cache.incr(counter)
                except ValueError:
                    cache.set(counter, 1, TRY_WINDOW_SECONDS)
            problem = "הסיסמה אינה נכונה."
    return render(request, "academia360/events_unlock.html", {
        "section": "events", "next": nxt, "problem": problem, "has_code": code is not None,
        "signed_in": request.user.is_authenticated,
    }, status=200)


@require_POST
def set_passcode(request):
    """Q.12: the admin sets or changes the outputs' password. Only its hash
    is kept; a new one closes every session opened with the old one."""
    if not access.is_admin(request.user):
        return access.no_access(request)
    raw = request.POST.get("passcode") or ""
    if len(raw) < MIN_PASSCODE:
        messages.error(request, f"הסיסמה צריכה לכלול לפחות {MIN_PASSCODE} תווים.")
        return redirect(f"{_events_url()}#passcode")
    if raw != (request.POST.get("passcode2") or ""):
        messages.error(request, "שתי הסיסמאות שהוקלדו אינן זהות.")
        return redirect(f"{_events_url()}#passcode")
    code = MaterialPasscode.current()
    before = _snapshot(code) if code else None
    if code is None:
        code = MaterialPasscode()
    code.password_hash = raw  # hashed by save()
    code.set_by = request.user
    code.save()
    MaterialPasscode.objects.exclude(pk=code.pk).delete()
    log_change(request, code, before=before)
    messages.success(request, "הסיסמה לתוצרים נשמרה. מעכשיו היא הסיסמה שצריך להזין כדי לפתוח תוצר.")
    return redirect(f"{_events_url()}#passcode")


def _events_url():
    from django.urls import reverse
    return reverse("academia360:events")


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
        "locked": materials_locked(request), "is_admin": access.is_admin(request.user),
        "passcode": MaterialPasscode.current() if access.is_admin(request.user) else None,
        "min_passcode": MIN_PASSCODE,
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
        "door": _door(request.user), "locked": materials_locked(request),
        "unlock_next": request.get_full_path(), "has_code": MaterialPasscode.current() is not None,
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
    if materials_locked(request):  # Q.12: the shared password first
        from django.utils.http import urlencode
        return redirect(f"{reverse('academia360:events_unlock')}?{urlencode({'next': request.get_full_path()})}")
    download = bool(request.GET.get("download"))
    AccessLog.objects.create(user=request.user if request.user.is_authenticated else None,
                             target_model="academia360.EventMaterial", target_id=str(row.pk),
                             action="download" if download else "view")
    return _serve(request, row, row.original_name or row.file.name.rsplit("/", 1)[-1], download)
