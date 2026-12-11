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
    from .models import HarvestReview
    return render(request, "industry/harvest.html", {**data, "chart": chart, "state_he": board.STATE_HE,
                                                     "last_review": HarvestReview.objects.first(),
                                                     "known": board.results()})


@admin_only
def harvest_reviews(request):
    """The daily post-mortems of the harvest, newest first."""
    from .models import HarvestReview
    return render(request, "industry/harvest_reviews.html", {"reviews": HarvestReview.objects.all()[:60]})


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
    data["chain"] = pages.chain(prof, request.user, data["year"])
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
def whatif(request, code):
    """IN-13: change one assumption about a profession and see its gap move."""
    from . import pages
    from . import whatif as W
    from .models import AiEffect, FlowRate, Profession
    prof = get_object_or_404(Profession, code=code)
    under = pages.Tree(Profession).below(prof.pk)
    changes = W.parse(request.GET)
    res = W.run(prof, under, changes)
    ai_now = AiEffect.objects.filter(profession_id__in=under, scenario=None).order_by("-year").first()
    return render(request, "industry/whatif.html", {
        "prof": prof, "changes": changes, "rows": W.table(res), "asked": bool(changes),
        "computed": res["what_if"] is not None, "ai_now": ai_now,
        "outflows": FlowRate.objects.filter(profession_id__in=under, direction="out").count(),
        "form": {k: request.GET.get(k, "") for k in W.LIMITS}})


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
    from .models import Level
    level = Level.objects.filter(key=request.GET.get("level") or "").first()
    from .models import Region
    region = Region.objects.filter(code=request.GET.get("region") or "\0").first()
    data = pages.gap_map(request.user, _year(request), scope=scope, scenario=scen, level=level, region=region,
                         limit=10_000 if request.GET.get("format") == "csv" else 25)
    if request.GET.get("format") == "csv":
        from . import exports
        return exports.gaps(data)
    data["chart"] = {"shortages": data["shortages"][:25], "surpluses": data["surpluses"][:25]}
    return render(request, "industry/gaps.html", data)


@members_only
def ai(request):
    from . import pages
    from .models import EconomyNode
    scope = EconomyNode.objects.filter(code=request.GET.get("scope") or "").first()
    from .models import Level
    level = Level.objects.filter(key=request.GET.get("level") or "\0").first()
    data = pages.ai_page(request.user, _year(request), scope=scope, level=level)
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
    data = pages.institution_page(inst, request.user, _year(request))
    if request.GET.get("format") == "pdf":
        from django.http import HttpResponse

        from . import report_pdf
        resp = HttpResponse(report_pdf.institution(data), content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="industry-institution-{inst.a360_id}-{data["year"]}.pdf"'
        return resp
    return render(request, "industry/institution.html", data)


# ---------------------------------------------------------------- IN-6

PROGRAM_FIELDS = ("name", "owner", "note", "a360_institution", "a360_program")


def _program_from_post(request, mp):
    """Fill a managed program from a form; returns an error or None."""
    for f in PROGRAM_FIELDS:
        setattr(mp, f, (request.POST.get(f) or "").strip()[:300])
    try:
        mp.target_per_year = float(request.POST.get("target_per_year", ""))
        mp.year_from = int(request.POST.get("year_from", ""))
        mp.year_to = int(request.POST["year_to"]) if request.POST.get("year_to") else None
    except ValueError:
        return "יעד לשנה ושנת התחלה הם מספרים."
    if mp.target_per_year <= 0 or not 2000 <= mp.year_from <= 2100 or (mp.year_to and mp.year_to < mp.year_from):
        return "יעד חיובי, ושנות התוכנית בסדר הנכון."
    if request.POST.get("status") in dict(mp.STATUSES):
        mp.status = request.POST["status"]
    if not mp.name:
        return "לתוכנית צריך שם."
    return None


@members_only
def programs(request):
    """IN-6.1: recommendations against the national gaps, and the programs
    taken up (spec 5.7)."""
    from . import pages
    from . import programs as P
    from .models import ManagedProgram, Recommendation
    run, scen = pages.latest_run(), pages.baseline()
    if run and scen and not Recommendation.objects.filter(run=run, scenario=scen, year=P.TARGET_YEAR).exists():
        P.refresh(run, scen)
    rows = P.national(scen) if scen else []
    start, first_entry, cohorts = P.timing(P.TARGET_YEAR)
    show_all = request.GET.get("all") == "1"
    return render(request, "industry/programs.html", {
        "rows": rows if show_all else rows[:25], "total": len(rows), "show_all": show_all,
        "can_propose": access.can_propose(request.user), "target": P.TARGET_YEAR, "start": start, "first_entry": first_entry, "cohorts": cohorts,
        "degree_years": P.DEGREE_YEARS, "run": run, "is_admin": access.is_admin(request.user),
        "nobody": sum(1 for r in rows if r["state"] == "nobody"),
        "managed": [(m, P.standing(m)) for m in
                    ManagedProgram.objects.select_related("profession").order_by("status", "-updated_at")]})


def _plan_choices():
    from . import pages
    from .models import Level, ManagedProgram, PlanAction, Recommendation, Region
    run, scen = pages.latest_run(), pages.baseline()
    recs = (Recommendation.objects.filter(run=run, scenario=scen, status=Recommendation.OPEN)
            .select_related("profession").order_by("-gap")[:40]) if run and scen else []
    return {"all_programs": ManagedProgram.objects.exclude(status="dropped").select_related("profession"),
            "all_recs": recs, "kinds": PlanAction.KINDS, "action_statuses": PlanAction.STATUSES,
            "levels": Level.objects.order_by("order"), "regions": Region.objects.order_by("name_he")}


def _num(v, cast=float):
    try:
        return cast(v)
    except (TypeError, ValueError):
        return None


def _plan_act(request, plan):
    """One change to a plan's actions or status, from the plan page's forms."""
    from .models import Level, ManagedProgram, PlanAction, Profession, Recommendation, Region
    act = request.POST.get("act")
    if act == "status" and request.POST.get("status") in dict(plan.STATUSES):
        plan.status = request.POST["status"]
        plan.save(update_fields=["status", "updated_at"])
    elif act == "remove":
        PlanAction.objects.filter(plan=plan, pk=_num(request.POST.get("action"), int)).delete()
    elif act == "from_program":
        mp = ManagedProgram.objects.filter(pk=_num(request.POST.get("program"), int)).first()
        if mp:
            PlanAction.objects.create(plan=plan, kind="grow_program" if mp.a360_program else "open_program",
                                      profession=mp.profession, a360_institution=mp.a360_institution,
                                      a360_program=mp.a360_program, people_per_year=mp.target_per_year,
                                      year_from=mp.year_from, year_to=mp.year_to, managed_program=mp,
                                      status={"agreed": "agreed", "funded": "agreed", "running": "in_progress",
                                              "done": "done"}.get(mp.status, "proposed"), note=mp.name)
    elif act == "from_rec":
        rec = Recommendation.objects.filter(pk=_num(request.POST.get("rec"), int)).first()
        if rec:
            PlanAction.objects.create(plan=plan, kind="open_program", profession=rec.profession,
                                      people_per_year=rec.people_per_year, year_from=rec.start_year,
                                      recommendation=rec, status="idea",
                                      note=f"המלצה: מחסור {rec.gap:,.0f} ב־{rec.year}")
    elif act == "add":
        prof = Profession.objects.filter(code=(request.POST.get("profession") or "").strip()).first()
        ppy, y0 = _num(request.POST.get("people_per_year")), _num(request.POST.get("year_from"), int)
        kind = request.POST.get("kind")
        if prof and ppy and ppy > 0 and y0 and 2000 <= y0 <= 2100 and kind in dict(PlanAction.KINDS):
            PlanAction.objects.create(
                plan=plan, kind=kind, profession=prof, people_per_year=ppy, year_from=y0,
                year_to=_num(request.POST.get("year_to"), int),
                level=Level.objects.filter(pk=_num(request.POST.get("level"), int)).first(),
                region=Region.objects.filter(pk=_num(request.POST.get("region"), int)).first(),
                status=request.POST.get("status") if request.POST.get("status") in dict(PlanAction.STATUSES)
                else "idea",
                cost=_num(request.POST.get("cost")), note=(request.POST.get("note") or "").strip()[:2000])
        else:
            return "פעולה צריכה מקצוע קיים (קוד ISCO), אנשים בשנה ושנת התחלה."
    changelog.record(plan, "update", request.user)
    return None


@members_only
def plans(request):
    """IN-14: plans of actions against the gaps (data model section 8)."""
    from . import plans as PL
    from .models import Plan
    can = access.can_propose(request.user)
    if request.method == "POST":
        if not can:
            return render(request, "industry/error.html", {"status": 403, "title": "אין הרשאה",
                                                            "text": "מומחה תחום או מנהל יכולים להרכיב תוכנית."},
                          status=403)
        plan = Plan.objects.create(name=(request.POST.get("name") or "").strip()[:200] or "תוכנית",
                                   description=(request.POST.get("description") or "").strip(), owner=request.user)
        changelog.record(plan, "create", request.user)
        return redirect("industry:plan", pk=plan.pk)
    items = [(p, PL.evaluate(p, 2035)["totals"]) for p in Plan.objects.all()[:50]]
    return render(request, "industry/plans.html", {"items": items, "can": can})


@members_only
def plan_page(request, pk):
    from . import plans as PL
    from .models import Plan
    plan = get_object_or_404(Plan, pk=pk)
    can = access.can_propose(request.user)
    error = None
    if request.method == "POST":
        if not can:
            return render(request, "industry/error.html", {"status": 403, "title": "אין הרשאה",
                                                            "text": "מומחה תחום או מנהל יכולים לשנות תוכנית."},
                          status=403)
        error = _plan_act(request, plan)
        if error is None:
            return redirect("industry:plan", pk=plan.pk)
    year = _num(request.GET.get("year"), int) or 2035
    if year not in PL.PLAN_YEARS:
        year = 2035
    data = PL.evaluate(plan, year)
    actions = [(a, round(PL.action_adds(a, year)), PL.delay(a.kind)) for a in
               plan.actions.select_related("profession", "level", "region")]
    return render(request, "industry/plan.html", {**data, "can": can, "error": error, "actions": actions,
                                                  "degree_years": PL.DEGREE_YEARS,
                                                  "practical_years": PL.PRACTICAL_YEARS, **_plan_choices()})


@members_only
def program_new(request):
    from .models import ManagedProgram, Profession, Recommendation
    if not access.can_propose(request.user):
        return render(request, "industry/error.html", {"status": 403, "title": "אין הרשאה",
                                                        "text": "מומחה תחום או מנהל יכולים להציע תוכנית."}, status=403)
    admin = access.is_admin(request.user)
    rec = Recommendation.objects.filter(pk=request.GET.get("rec") or request.POST.get("rec") or 0).first()
    prof = rec.profession if rec else Profession.objects.filter(code=request.GET.get("profession", "")).first()
    if prof is None:
        return redirect("industry:programs")
    mp = ManagedProgram(profession=prof, recommendation=rec, created_by=request.user,
                        target_per_year=round(rec.people_per_year) if rec else 0,
                        year_from=rec.start_year if rec else timezone.localdate().year + 1)
    error = None
    if request.method == "POST":
        error = _program_from_post(request, mp)
        if not admin:
            mp.status = "proposed"  # an expert proposes; the admin decides
        if not error:
            mp.save()
            changelog.record(mp, "create", request.user)
            if not admin:
                _tell_admins(request, mp)
            if admin and rec and rec.status == Recommendation.OPEN:
                rec.status = Recommendation.TAKEN
                rec.save(update_fields=["status"])
            return redirect("industry:program", pk=mp.pk)
    from .models import A360Institution
    return render(request, "industry/program.html", {"mp": mp, "rec": rec, "new": True, "error": error,
                                                     "is_admin": True, "proposer": not admin,
                                                     "statuses": ManagedProgram.STATUSES,
                                                     "institutions": A360Institution.objects.all()})


def _tell_admins(request, mp):
    """A program proposed by a domain expert waits for the admin: one mail."""
    from django.contrib.auth import get_user_model

    from .models import Member
    emails = set(get_user_model().objects.filter(is_superuser=True).values_list("email", flat=True))
    emails |= set(Member.objects.filter(level=Member.ADMIN, active=True).values_list("user__email", flat=True))
    link = request.build_absolute_uri(reverse("industry:program", args=[mp.pk]))
    send_mail("מפת הצרכים של המשק: הוצעה תוכנית", f"{request.user.email} הציע/ה: {mp.name} "
              f"({mp.profession.name_he or mp.profession.name_en}, {round(mp.target_per_year)} בשנה).\n\n{link}",
              settings.DEFAULT_FROM_EMAIL, sorted(e for e in emails if e), fail_silently=True)


@members_only
def program_page(request, pk):
    from . import programs as P
    from .models import A360Institution, ManagedProgram
    mp = get_object_or_404(ManagedProgram.objects.select_related("profession", "recommendation"), pk=pk)
    error = None
    if request.method == "POST":
        if not access.is_admin(request.user):
            return render(request, "industry/error.html", {"status": 403, "title": "אין הרשאה",
                                                            "text": "רק מנהל המערכת יכול לעשות את זה."}, status=403)
        before = changelog.snapshot(mp)
        error = _program_from_post(request, mp)
        if not error:
            mp.save()
            changelog.record(mp, "update", request.user, before=before)
            return redirect("industry:program", pk=mp.pk)
    acts = [{"year": y, "graduates": round(v), "pct": round(100 * v / mp.target_per_year),
             "behind": v < P.BEHIND * mp.target_per_year} for y, v in P.actuals(mp)]
    return render(request, "industry/program.html", {
        "mp": mp, "rec": mp.recommendation, "actuals": acts, "error": error, "standing": P.standing(mp), "statuses": ManagedProgram.STATUSES,
        "is_admin": access.is_admin(request.user), "institutions": A360Institution.objects.all(),
        "inst": A360Institution.objects.filter(a360_id=mp.a360_institution).first() if mp.a360_institution else None})


@admin_only
@require_POST
def recommendation_status(request, pk):
    from .models import Recommendation
    rec = get_object_or_404(Recommendation, pk=pk)
    if request.POST.get("status") in (Recommendation.OPEN, Recommendation.DISMISSED):
        rec.status = request.POST["status"]
        rec.note = (request.POST.get("note") or rec.note)[:1000]
        rec.save(update_fields=["status", "note"])
    return redirect("industry:programs")


# ---------------------------------------------------------------- IN-10

@members_only
def editions(request):
    from . import pages
    from .models import Edition
    run = pages.latest_run()
    return render(request, "industry/editions.html", {
        "editions": Edition.objects.select_related("run", "made_by"), "run": run,
        "can_freeze": access.is_admin(request.user) and run is not None and not Edition.objects.filter(run=run).exists(),
        "is_admin": access.is_admin(request.user)})


@admin_only
@require_POST
def edition_freeze(request):
    from . import editions as E
    from . import pages
    from .models import Edition
    run = pages.latest_run()
    name = (request.POST.get("name") or "").strip()[:120]
    if run is None or not name or Edition.objects.filter(run=run).exists():
        return redirect("industry:editions")
    ed = Edition.objects.create(run=run, name=name, note=(request.POST.get("note") or "")[:2000],
                                made_by=request.user)
    changelog.record(ed, "create", request.user)
    scen = pages.baseline()
    if scen:
        E.notify(ed, scen, 2030, request.build_absolute_uri(reverse("industry:edition", args=[ed.pk])))
    return redirect("industry:edition", pk=ed.pk)


@members_only
def edition_page(request, pk):
    from . import editions as E
    from . import pages
    from .models import Edition
    ed = get_object_or_404(Edition.objects.select_related("run"), pk=pk)
    prev, scen, year = E.previous(ed), pages.baseline(), _year(request)
    moves = E.compare(prev.run, ed.run, scen, year) if prev and scen else []
    acc = E.accuracy(ed, scen) if scen else {"rows": [], "mean_error": None}
    dacc = E.demand_accuracy(ed, scen) if scen else {"rows": [], "mean_error": None, "wages": {"rows": []}}
    return render(request, "industry/edition.html", {"ed": ed, "prev": prev, "moves": moves, "year": year,
                                                     "years": pages.YEARS, "accuracy": acc, "demand": dacc})


@members_only
@require_POST
def follow(request):
    """Follow or stop following a profession, a sector or an institution."""
    from .models import A360Institution, EconomyNode, Follow, Profession
    kind, code = request.POST.get("kind"), request.POST.get("code", "")
    subject = {}
    if kind == "profession":
        subject["profession"] = get_object_or_404(Profession, code=code)
    elif kind == "node":
        subject["node"] = get_object_or_404(EconomyNode, code=code)
    elif kind == "institution":
        subject["a360_institution"] = get_object_or_404(A360Institution, a360_id=code).a360_id
    else:
        return redirect("industry:home")
    existing = Follow.objects.filter(user=request.user, **subject)
    if existing.exists():
        existing.delete()
    else:
        Follow.objects.create(user=request.user, **subject)
    nxt = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}) or not nxt.startswith("/industry/"):
        nxt = reverse("industry:home")
    return redirect(nxt)


@members_only
def scenarios(request):
    """IN-12.1: the same gaps under every scenario, side by side."""
    from . import pages
    return render(request, "industry/scenarios.html", pages.scenarios_side_by_side(request.user, _year(request)))


@members_only
def bundle(request):
    """IN-9.4: collect reports while reading, and download them as one PDF for a meeting."""
    from . import bundle as B
    from . import pages
    if request.method == "POST":
        action, kind, code = request.POST.get("action"), request.POST.get("kind", ""), request.POST.get("code", "")
        if action == "add":
            B.add(request.session, kind, code)
        elif action == "remove":
            B.remove(request.session, kind, code)
        elif action == "clear":
            request.session[B.KEY] = []
        elif action == "pdf":
            from django.http import HttpResponse
            year = int(request.POST.get("year") or 2030)
            year = year if year in pages.YEARS else 2030
            title = (request.POST.get("title") or "").strip()[:120]
            resp = HttpResponse(B.pdf(title, year, B.items(request.session), request.user),
                                content_type="application/pdf")
            resp["Content-Disposition"] = f'attachment; filename="industry-meeting-{year}.pdf"'
            return resp
        nxt = request.POST.get("next", "")
        if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}) and \
                nxt.startswith("/industry/"):
            return redirect(nxt)
        return redirect("industry:bundle")
    return render(request, "industry/bundle.html", {"entries": B.resolve(B.items(request.session)),
                                                    "years": pages.YEARS, "max": B.MAX})
