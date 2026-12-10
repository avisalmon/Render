"""The pages. Until the visual style is chosen (spec chapter 6) they are
plain; what they do is final."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth import views as auth
from django.contrib.auth.forms import AuthenticationForm
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import access, changelog
from .models import AccessRequest, ChangeLog, Member

PREFIX = "/industry/"


def _plain(text, cap):
    import nh3
    return nh3.clean(text or "", tags=set()).strip()[:cap]


def door(request, status=200):
    """The one page everyone who is not approved sees."""
    mine = None
    if request.user.is_authenticated:
        mine = AccessRequest.objects.filter(user=request.user).first()
    nxt = request.path if request.path.startswith(PREFIX) else PREFIX
    return render(request, "industry/door.html", {
        "mine": mine,
        "google_url": "/accounts/google/login/?process=login&next=" + nxt,
        "login_url": f"{reverse('industry:login')}?next={nxt}",
    }, status=status)


def members_only(view):
    def wrapped(request, *args, **kwargs):
        if not access.is_member(request.user):
            return door(request, status=403)
        return view(request, *args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


def admin_only(view):
    def wrapped(request, *args, **kwargs):
        if not access.is_member(request.user):
            return door(request, status=403)
        if not access.is_admin(request.user):
            return render(request, "industry/error.html", {"status": 403, "title": "אין הרשאה",
                                                            "text": "רק מנהל המערכת יכול לעשות את זה."}, status=403)
        return view(request, *args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


def home(request):
    if not access.is_member(request.user):
        return door(request)
    from . import board, pages
    from .models import Question
    pending = AccessRequest.objects.filter(status=AccessRequest.PENDING).count() if access.is_admin(request.user) else 0
    waves = board.waves()
    gaps = pages.gap_map(request.user, 2030, limit=3)
    ai = pages.ai_page(request.user, 2030)
    return render(request, "industry/home.html", {
        "pending": pending, "is_admin": access.is_admin(request.user), "headline": board.headline(waves),
        "waves": waves, "parcels": pages.parcels("profession"), "gaps": gaps,
        "ai_points": len(ai["points"]), "ai_high": len(ai["high"]), "ai_missing": len(ai["missing"]),
        "questions": Question.objects.filter(asker=request.user).count(),
        "now": board.now_state() if access.is_admin(request.user) else None})


def _admin_emails():
    User = get_user_model()
    emails = set(User.objects.filter(is_superuser=True, is_active=True).exclude(email="").values_list("email", flat=True))
    emails |= set(Member.objects.filter(level=Member.ADMIN, active=True).exclude(user__email="")
                  .values_list("user__email", flat=True))
    return sorted(emails)


@require_POST
def ask(request):
    if not request.user.is_authenticated:
        return redirect(f"{reverse('industry:login')}?next={PREFIX}")
    if access.is_member(request.user):
        return redirect("industry:home")
    if AccessRequest.objects.filter(user=request.user, status=AccessRequest.PENDING).exists():
        return redirect("industry:home")
    req = AccessRequest.objects.create(user=request.user, reason=_plain(request.POST.get("reason"), 2000))
    changelog.record(req, "create", request.user)
    to = _admin_emails()
    if to:
        link = request.build_absolute_uri(reverse("industry:requests"))
        sent = send_mail("industry: בקשת גישה חדשה",
                         f"{request.user.email} מבקש/ת גישה.\n\n{req.reason}\n\n{link}",
                         settings.DEFAULT_FROM_EMAIL, to, fail_silently=True)
        if sent:
            req.mailed = True
            req.save(update_fields=["mailed"])
    return redirect("industry:home")


@admin_only
def requests_list(request):
    rows = AccessRequest.objects.select_related("user", "answered_by")
    return render(request, "industry/requests.html", {"rows": rows, "levels": Member.LEVELS})


@require_POST
@admin_only
def answer(request, pk):
    req = get_object_or_404(AccessRequest, pk=pk)
    if req.status != AccessRequest.PENDING:
        return redirect("industry:requests")
    before = changelog.snapshot(req)
    if request.POST.get("answer") == "approve":
        level = request.POST.get("level") or Member.READER
        if level not in dict(Member.LEVELS):
            level = Member.READER
        member, created = Member.objects.update_or_create(
            user=req.user, defaults={"level": level, "active": True, "approved_by": request.user})
        changelog.record(member, "create" if created else "update", request.user)
        req.status, req.level_granted = AccessRequest.APPROVED, level
    else:
        req.status = AccessRequest.DECLINED
    req.answered_by, req.answered_at = request.user, timezone.now()
    req.save()
    changelog.record(req, "update", request.user, ChangeLog.PERSON, before=before)
    return redirect("industry:requests")


class LoginForm(AuthenticationForm):
    def clean(self):
        typed = (self.cleaned_data.get("username") or "").strip()
        if "@" in typed:
            User = get_user_model()
            match = User.objects.filter(email__iexact=typed).order_by("pk").first()
            if match:
                self.cleaned_data["username"] = match.get_username()
        return super().clean()


def _safe_next(request):
    nxt = request.POST.get("next") or request.GET.get("next") or ""
    if nxt.startswith(PREFIX) and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return PREFIX


class LoginView(auth.LoginView):
    template_name = "industry/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return _safe_next(self.request)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        nxt = _safe_next(self.request)
        ctx["google_url"] = "/accounts/google/login/?process=login&next=" + nxt
        ctx["next"] = nxt
        return ctx


class LogoutView(auth.LogoutView):
    next_page = reverse_lazy("industry:home")


# ------------------------------------------------------------ the harvest board (spec 4.1)

@admin_only
def harvest_board(request):
    from . import board
    data = board.everything()
    chart = {k: data[k] for k in ("coverage", "hours", "days", "waves", "pipeline")}
    chart["now"] = data["now"]
    return render(request, "industry/harvest.html", {**data, "chart": chart,
                                                     "state_he": board.STATE_HE})


@admin_only
@require_POST
def harvest_pause(request):
    from . import harvest
    from .models import HarvestBudget
    harvest.budgets()
    paused = request.POST.get("paused") == "1"
    for b in HarvestBudget.objects.all():
        if b.paused != paused:
            before = changelog.snapshot(b)
            b.paused = paused
            b.save(update_fields=["paused"])
            changelog.record(b, "update", request.user, before=before)
    return redirect("industry:harvest")


BUDGET_FIELDS = {"cap_per_hour": (1, 50_000_000), "cap_per_window": (1, 500_000_000), "agents_at_once": (1, 6),
                 "weekly_share": (1, 100), "quiet_minutes": (0, 240)}


@admin_only
@require_POST
def harvest_budget(request):
    from . import harvest
    from .models import HarvestBudget
    harvest.budgets()
    b = get_object_or_404(HarvestBudget, window=request.POST.get("window", ""))
    values = {}
    for name, (lo, hi) in BUDGET_FIELDS.items():
        try:
            v = int(request.POST.get(name, ""))
        except ValueError:
            v = None
        if v is None or not lo <= v <= hi:
            return render(request, "industry/error.html", {"status": 400, "title": "ערך לא תקין",
                                                            "text": f"{name}: מספר בין {lo} ל־{hi}."}, status=400)
        values[name] = v / 100 if name == "weekly_share" else v
    before = changelog.snapshot(b)
    for k, v in values.items():
        setattr(b, k, v)
    b.save()
    changelog.record(b, "update", request.user, before=before)
    return redirect("industry:harvest")


@admin_only
def harvest_branch(request, kind, code):
    from django.http import Http404

    from . import board
    if kind not in ("profession", "node"):
        raise Http404
    root, cells = board.branch(kind, code)
    if root is None:
        raise Http404
    return render(request, "industry/branch.html", {"root": root, "kind": kind, "cells": cells,
                                                    "state_he": board.STATE_HE})


# ------------------------------------------------------------ IN-2 economy map, IN-3 profession page

def _year(request):
    from . import pages
    try:
        y = int(request.GET.get("year", 2030))
    except ValueError:
        y = 2030
    return y if y in pages.YEARS else 2030


@members_only
def economy(request, code=None):
    from . import pages
    from .models import EconomyNode
    if code is None:
        return render(request, "industry/tree.html", {
            "kind": "node", "title": "מפת המשק", "parcels": pages.parcels("node"),
            "lead": "המשק כעץ. כל חלקה היא ענף, בגודל מספר העובדים בו כשהוא ידוע. צבוע: מה שכבר ידוע עליו."})
    node = get_object_or_404(EconomyNode, code=code)
    data = pages.node_page(node, request.user, _year(request))
    if request.GET.get("format") == "pdf":
        from django.http import HttpResponse

        from . import report_pdf
        gaps = pages.gap_map(request.user, data["year"], scope=node, limit=12)
        resp = HttpResponse(report_pdf.sector(data, gaps), content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="industry-{node.code}-{data["year"]}.pdf"'
        return resp
    return render(request, "industry/node.html", data)


@members_only
def professions(request, code=None):
    from . import pages
    from .models import Profession
    if code is None:
        return render(request, "industry/tree.html", {
            "kind": "profession", "title": "המקצועות", "parcels": pages.parcels("profession"),
            "lead": "כל המקצועות לפי הסיווג הבינלאומי (ISCO-08). כל חלקה בגודל מספר העובדים בה כשהוא ידוע. "
                    "צבוע: מה שכבר ידוע."})
    prof = get_object_or_404(Profession, code=code)
    data = pages.profession_page(prof, request.user, _year(request))
    if request.GET.get("format") == "csv":
        from . import exports
        return exports.profession(data)
    if request.GET.get("format") == "pdf":
        from django.http import HttpResponse

        from . import report_pdf
        resp = HttpResponse(report_pdf.profession(data), content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="industry-{prof.code}-{data["year"]}.pdf"'
        return resp
    return render(request, "industry/profession.html", data)


@members_only
def gaps(request):
    from . import pages
    from .models import EconomyNode
    scope = None
    if request.GET.get("scope"):
        scope = EconomyNode.objects.filter(code=request.GET["scope"]).first()
    scen = None
    if request.GET.get("scenario", "").isdigit():
        scen = pages.scenarios_for(request.user).filter(pk=int(request.GET["scenario"])).first()
    data = pages.gap_map(request.user, _year(request), scope=scope, scenario=scen,
                         limit=10_000 if request.GET.get("format") == "csv" else 25)
    if request.GET.get("format") == "csv":
        from . import exports
        return exports.gaps(data)
    data["chart"] = {"shortages": data["shortages"][:25], "surpluses": data["surpluses"][:25]}
    return render(request, "industry/gaps.html", data)


@members_only
def ai(request):
    from . import pages
    data = pages.ai_page(request.user, _year(request))
    if request.GET.get("format") == "csv":
        from . import exports
        return exports.ai(data)
    data["chart"] = {"points": data["points"], "bar": data["bar"]}
    return render(request, "industry/ai.html", data)


# ------------------------------------------------------------ IN-8 asking the data

@members_only
def questions_page(request):
    from . import questions
    from .models import Question
    error = ""
    if request.method == "POST":
        text = _plain(request.POST.get("text"), 2000)
        if len(text) < 5:
            error = "כתבו שאלה."
        elif questions.open_count(request.user) >= questions.MAX_OPEN:
            error = f"יש לך כבר {questions.MAX_OPEN} שאלות שמחכות לתשובה."
        else:
            q = Question.objects.create(asker=request.user, text=text)
            q.link = request.build_absolute_uri(reverse("industry:question", args=[q.pk]))
            q.save(update_fields=["link"])
            changelog.record(q, "create", request.user)
            return redirect("industry:question", pk=q.pk)
    mine = Question.objects.all() if access.is_admin(request.user) else Question.objects.filter(asker=request.user)
    return render(request, "industry/questions.html", {"rows": mine.select_related("asker")[:100], "error": error,
                                                       "is_admin": access.is_admin(request.user)})


@members_only
def question_page(request, pk):
    from .models import Question
    q = get_object_or_404(Question.objects.select_related("asker"), pk=pk)
    if q.asker_id != request.user.pk and not access.is_admin(request.user):
        return render(request, "industry/error.html", {"status": 404, "title": "לא נמצא",
                                                        "text": "אין כאן שאלה כזאת."}, status=404)
    return render(request, "industry/question.html", {"q": q})


@members_only
def institutions(request, a360_id=None):
    """IN-5: the economy seen from a university or college (spec 5.6)."""
    from . import pages
    from .models import A360Institution
    if a360_id is None:
        return render(request, "industry/institutions.html", {"groups": pages.institutions()})
    inst = get_object_or_404(A360Institution, a360_id=a360_id)
    return render(request, "industry/institution.html", pages.institution_page(inst, request.user, _year(request)))
