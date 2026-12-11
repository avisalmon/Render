"""The REST API (Rule 6, data model section 10), under /industry/api/.

Members may read; the admin (and the PC's agent, acting as the admin)
writes. Every write goes to the ChangeLog with who did it."""

from rest_framework import authentication, permissions, routers, serializers, viewsets
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from . import access, changelog, harvest, landing, models
from .agent_auth import AgentTokenAuthentication
from .models import (
    AccessRequest,
    Cell,
    ChangeLog,
    DomainScope,
    EconomyNode,
    Feed,
    Finding,
    HarvestBudget,
    HarvestRun,
    Heartbeat,
    Level,
    Member,
    MetricKind,
    PopulationGroup,
    Profession,
    ProfessionSkill,
    Region,
    ResearchBatch,
    ResearchTask,
    ReviewItem,
    Skill,
    Source,
    StudyField,
    UsageSample,
    Wave,
    WaveSnapshot,
)

AUTH = [AgentTokenAuthentication, authentication.SessionAuthentication]


class MembersRead(permissions.BasePermission):
    """Read: any approved member. Write: the admin."""

    def has_permission(self, request, view):
        if not access.is_member(request.user):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return access.can_write(request.user)


class LoggedViewSet(viewsets.ModelViewSet):
    authentication_classes = AUTH
    permission_classes = [MembersRead]

    def _kind(self):
        return changelog.actor_kind(self.request)

    def perform_create(self, serializer):
        obj = serializer.save()
        changelog.record(obj, "create", self.request.user, self._kind())

    def perform_update(self, serializer):
        before = changelog.snapshot(serializer.instance)
        obj = serializer.save()
        changelog.record(obj, "update", self.request.user, self._kind(), before=before)

    def perform_destroy(self, instance):
        before = changelog.snapshot(instance)
        changelog.record(instance, "delete", self.request.user, self._kind(), before=before)
        instance.delete()


class MemberSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Member
        fields = ["id", "user", "email", "level", "active", "since", "approved_by"]
        read_only_fields = ["since", "approved_by"]


class AccessRequestSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = AccessRequest
        fields = ["id", "user", "email", "reason", "asked_at", "status", "answered_by", "answered_at",
                  "level_granted", "mailed"]
        read_only_fields = ["asked_at", "answered_by", "answered_at", "mailed"]


class DomainScopeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DomainScope
        fields = ["id", "member", "node", "profession", "note", "granted_by", "since"]
        read_only_fields = ["granted_by", "since"]


class ChangeLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChangeLog
        fields = "__all__"


class MemberViewSet(LoggedViewSet):
    queryset = Member.objects.select_related("user").order_by("pk")
    serializer_class = MemberSerializer


class AccessRequestViewSet(LoggedViewSet):
    queryset = AccessRequest.objects.select_related("user")
    serializer_class = AccessRequestSerializer


class DomainScopeViewSet(LoggedViewSet):
    queryset = DomainScope.objects.order_by("pk")
    serializer_class = DomainScopeSerializer

    def perform_create(self, serializer):
        obj = serializer.save(granted_by=self.request.user)
        changelog.record(obj, "create", self.request.user, self._kind())


class ChangeLogViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = AUTH
    permission_classes = [MembersRead]
    queryset = ChangeLog.objects.all()
    serializer_class = ChangeLogSerializer


def _simple(model_cls):
    """A full CRUD viewset for a plain model: members read, the admin writes."""
    meta = type("Meta", (), {"model": model_cls, "fields": "__all__"})
    ser = type(f"{model_cls.__name__}Serializer", (serializers.ModelSerializer,), {"Meta": meta})
    return type(f"{model_cls.__name__}ViewSet", (LoggedViewSet,), {
        "queryset": model_cls.objects.all().order_by("pk"), "serializer_class": ser})


class TreeSerializerMixin:
    def validate(self, attrs):
        parent = attrs.get("parent")
        inst = getattr(self, "instance", None)
        if parent is not None and inst is not None and parent.is_within(inst):
            raise serializers.ValidationError({"parent": "a node cannot sit under itself"})
        return attrs


class ProfessionSerializer(TreeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = Profession
        fields = "__all__"
        read_only_fields = ["depth"]


class EconomyNodeSerializer(TreeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = EconomyNode
        fields = "__all__"
        read_only_fields = ["depth"]


class ProfessionViewSet(LoggedViewSet):
    queryset = Profession.objects.all().order_by("code")
    serializer_class = ProfessionSerializer
    filterset_fields = None

    def get_queryset(self):
        qs = super().get_queryset()
        parent = self.request.query_params.get("parent")
        code = self.request.query_params.get("code")
        if parent == "root":
            qs = qs.filter(parent__isnull=True)
        elif parent:
            qs = qs.filter(parent_id=parent)
        if code:
            qs = qs.filter(code=code)
        return qs


class EconomyNodeViewSet(ProfessionViewSet):
    queryset = EconomyNode.objects.all().order_by("code")
    serializer_class = EconomyNodeSerializer


# what a judge may change on an accepted finding; its claim itself is fixed
JUDGE_FIELDS = {"status", "preferred", "preferred_reason", "superseded_by"}


class FindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Finding
        fields = "__all__"
        read_only_fields = ["confidence", "recorded_by", "actor_kind", "created_at"]

    def validate(self, attrs):
        inst = self.instance
        if inst is not None and inst.status != Finding.PROPOSED:
            changed = {k for k, v in attrs.items() if getattr(inst, k) != v}
            if changed - JUDGE_FIELDS:
                raise serializers.ValidationError(
                    "an accepted finding is never edited; supersede it with a new one")
        merged = {f: attrs.get(f, getattr(inst, f, None) if inst else None) for f in ["source", "judgement", "assumption"]}
        if merged["source"] is None and not merged["judgement"]:
            raise serializers.ValidationError("a finding needs a source, or is marked judgement with its assumption")
        if merged["judgement"] and not (merged["assumption"] or "").strip():
            raise serializers.ValidationError("a judgement says why: the assumption is required")
        return attrs


class JudgePermission(permissions.BasePermission):
    """Members read; the admin writes anything; a domain expert writes findings
    inside their scope."""

    def has_permission(self, request, view):
        if not access.is_member(request.user):
            return False
        if request.method in permissions.SAFE_METHODS or access.is_admin(request.user):
            return True
        return bool(access.scopes_of(request.user))

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return access.can_judge(request.user, node=obj.node, profession=obj.profession)


class FindingViewSet(LoggedViewSet):
    queryset = Finding.objects.all().order_by("pk")
    serializer_class = FindingSerializer
    permission_classes = [JudgePermission]

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        for key in ["metric", "profession", "node", "status", "batch", "source"]:
            if p.get(key):
                qs = qs.filter(**{f"{key}_id" if key not in ("status",) else key: p[key]})
        return qs

    def _check_scope(self, serializer):
        node, prof = serializer.validated_data.get("node"), serializer.validated_data.get("profession")
        if serializer.instance is not None:
            node = node or serializer.instance.node
            prof = prof or serializer.instance.profession
        if not access.can_judge(self.request.user, node=node, profession=prof):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("outside your field")

    def _one_preferred(self, obj):
        if obj.preferred:
            Finding.objects.filter(metric=obj.metric, node=obj.node, profession=obj.profession, level=obj.level,
                                   region=obj.region, study_field=obj.study_field,
                                   population_group=obj.population_group, year_from=obj.year_from,
                                   preferred=True).exclude(pk=obj.pk).update(preferred=False)

    def perform_create(self, serializer):
        self._check_scope(serializer)
        obj = serializer.save(recorded_by=self.request.user, actor_kind=self._kind())
        self._one_preferred(obj)
        changelog.record(obj, "create", self.request.user, self._kind())

    def perform_update(self, serializer):
        self._check_scope(serializer)
        before = changelog.snapshot(serializer.instance)
        obj = serializer.save()
        self._one_preferred(obj)
        changelog.record(obj, "update", self.request.user, self._kind(), before=before)

    def perform_destroy(self, instance):
        if instance.status != Finding.PROPOSED and not access.is_admin(self.request.user):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("only the admin removes an accepted finding")
        super().perform_destroy(instance)


class AdminOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        return access.is_admin(request.user)


class BatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResearchBatch
        fields = "__all__"


class BatchViewSet(LoggedViewSet):
    queryset = ResearchBatch.objects.all().order_by("-pk")
    serializer_class = BatchSerializer

    @action(detail=True, methods=["post"], permission_classes=[AdminOnly])
    def undo(self, request, pk=None):
        batch = self.get_object()
        n = landing.undo(batch, request.user, changelog.actor_kind(request))
        return Response({"undone": n, "status": batch.status})


@api_view(["POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def land(request):
    """The one door for a batch of findings (spec 3.2)."""
    if not isinstance(request.data, dict):
        return Response({"error": "a batch is a JSON object"}, status=400)
    result = landing.land(request.data, request.user, changelog.actor_kind(request))
    task = ResearchTask.objects.filter(pk=request.data.get("task")).first() if request.data.get("task") else None
    if task is not None:  # the answered cells leave the queue at once (PM-136)
        harvest.refresh_cells(task.cells.select_related("metric", "profession", "node", "study_field"))
    harvest.refresh_cells(harvest.cells_named(request.data.get("findings")))  # a whole table answers more (PM-137)
    return Response(result, status=201)


def _readonly(model_cls, order="-pk"):
    meta = type("Meta", (), {"model": model_cls, "fields": "__all__"})
    ser = type(f"{model_cls.__name__}Serializer", (serializers.ModelSerializer,), {"Meta": meta})
    return type(f"{model_cls.__name__}ReadViewSet", (viewsets.ReadOnlyModelViewSet,), {
        "authentication_classes": AUTH, "permission_classes": [MembersRead],
        "queryset": model_cls.objects.all().order_by(order), "serializer_class": ser})


class WaveViewSet(_simple(Wave)):
    @action(detail=True, methods=["post"], permission_classes=[AdminOnly])
    def generate(self, request, pk=None):
        return Response({"new_cells": harvest.generate_cells(self.get_object())})


@api_view(["GET"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def harvest_next(request):
    """The weakest cells of the running waves, for the PC to turn into tasks."""
    limit = max(1, min(int(request.query_params.get("limit", 20)), 200))
    return Response([harvest.describe(c) for c in harvest.next_cells(limit)])


@api_view(["POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def harvest_heartbeat(request):
    return Response(harvest.heartbeat(request.data), status=201)


@api_view(["POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def harvest_claim(request):
    """The PC takes cells as one task; answers with the task and its question."""
    ids = request.data.get("cells") if isinstance(request.data, dict) else None
    if not isinstance(ids, list) or not ids:
        return Response({"error": "cells: a list of cell ids"}, status=400)
    minutes = max(5, min(int(request.data.get("minutes") or 60), 600))
    task = harvest.claim(ids, minutes=minutes)
    if task is None:
        return Response({"error": "no free cell"}, status=409)
    return Response({"task": task.pk, "question": task.question, "due": task.due,
                     "cells": [harvest.describe(c) for c in task.cells.select_related(
                         "metric", "profession", "node", "study_field")],
                     "failures": harvest.failures(task), "estimate": harvest.estimate()}, status=201)


@api_view(["POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def harvest_finish(request):
    if not isinstance(request.data, dict):
        return Response({"error": "a run is a JSON object"}, status=400)
    return Response(harvest.finish(request.data), status=201)


@api_view(["POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def compute_now(request):
    """One computation run (data model section 7): years and, optionally, scenario ids."""
    from . import compute as compute_mod
    data = request.data if isinstance(request.data, dict) else {}
    try:
        y0, y1 = int(data.get("year_from") or 2025), int(data.get("year_to") or 2040)
    except (TypeError, ValueError):
        return Response({"error": "years are numbers"}, status=400)
    if not (2000 <= y0 <= y1 <= 2100):
        return Response({"error": "year_from <= year_to, between 2000 and 2100"}, status=400)
    scenarios = list(models.Scenario.objects.filter(pk__in=data.get("scenarios") or []))
    run = compute_mod.compute(y0, y1, scenarios or None, by=request.user if request.user.is_authenticated else None,
                              actor_kind=changelog.actor_kind(request))
    return Response({"run": run.pk, "status": run.status, "notes": run.notes, "fingerprint": run.fingerprint},
                    status=201)


@api_view(["POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def harvest_close(request):
    """The day's close (called by the PC before the daily review): the
    harvest's findings become the computation's inputs, then one
    computation runs, so the pages show what the harvest knows."""
    from . import compute as compute_mod
    from . import inputs
    stocks = inputs.sync_stocks()
    run = compute_mod.compute(2025, 2040, by=request.user if request.user.is_authenticated else None,
                              actor_kind=changelog.actor_kind(request))
    return Response({"stocks": stocks, "run": run.pk, "notes": run.notes}, status=201)


@api_view(["GET"])
@authentication_classes(AUTH)
@permission_classes([MembersRead])
def harvest_budget(request):
    rows = harvest.budgets()
    return Response([{k: getattr(b, k) for k in ["id", "window", "start_hour", "end_hour", "cap_per_hour",
                                                 "cap_per_window", "agents_at_once", "weekly_share",
                                                 "quiet_minutes", "paused"]} for b in rows])


@api_view(["POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def harvest_review(request):
    """The PC posts the day's review (the daily post-mortem); one per date."""
    from .models import HarvestReview
    d = request.data if isinstance(request.data, dict) else {}
    verdict = d.get("verdict")
    if verdict not in dict(HarvestReview.VERDICTS) or not d.get("date") or not (d.get("report") or "").strip():
        return Response({"error": "date, verdict (good/mixed/bad) and report are needed"}, status=400)
    r, _ = HarvestReview.objects.update_or_create(date=d["date"], defaults={
        "verdict": verdict, "summary": (d.get("summary") or "")[:500], "report": d["report"],
        "proposals": d.get("proposals") if isinstance(d.get("proposals"), list) else [],
        "numbers": d.get("numbers") if isinstance(d.get("numbers"), dict) else {}})
    return Response({"review": r.pk}, status=201)


@api_view(["POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def harvest_refresh(request):
    harvest.refresh()
    return Response({"ok": True, "jumps": landing.flag_old_jumps()})


@api_view(["GET"])
@authentication_classes([])
@permission_classes([])
def a360_gaps(request, a360_id):
    """IN-11.2: what Academia360 shows on an institution's page, read from
    here: the shortages its fields feed, where its graduates go with the gap
    in each, and where it is strong. Closed (404) unless a token is set and
    presented: INDUSTRY_A360_TOKEN for Academia360, or the agent's. Opening
    it to the public is the leads' decision, not this code's."""
    from django.conf import settings
    from django.contrib.auth.models import AnonymousUser
    from django.utils.crypto import constant_time_compare

    from . import pages
    from .agent_auth import presented_token
    from .models import A360Institution
    given = presented_token(request)
    import os
    a360 = getattr(settings, "INDUSTRY_A360_TOKEN", "") or os.environ.get("INDUSTRY_A360_TOKEN", "")
    keys = [k for k in (a360, getattr(settings, "INDUSTRY_AGENT_TOKEN", "")) if k]
    if not given or not any(constant_time_compare(given, k) for k in keys):
        return Response({"error": "not found"}, status=404)
    inst = A360Institution.objects.filter(a360_id=a360_id).first()
    if inst is None:
        return Response({"error": "not found"}, status=404)
    try:
        year = int(request.GET.get("year") or pages.YEARS[1])
    except ValueError:
        return Response({"error": "year must be a number"}, status=400)
    d = pages.institution_page(inst, AnonymousUser(), year)
    run = d["run"]
    return Response({
        "institution": inst.a360_id, "year": year,
        "computed_at": run.finished_at.isoformat() if run and run.finished_at else None,
        "scenario": pages.baseline().name if run else None,
        "unit": "person-years; gap = demand minus supply, positive is a shortage",
        "shortages": [{"code": p["code"], "name": p["name"], "gap": p["gap"], "graduates_to_it": p["people"],
                       "fields": p["fields"]} for p in d["shortages"]],
        "professions": [{"code": p["code"], "name": p["name"], "gap": p["gap"], "graduates_to_it": p["people"],
                         "share": p["share"], "fields": p["fields"]} for p in d["professions"]],
        "strength": [{"field": r["field"].code, "name": r["field"].name_he, "graduates": r["graduates"],
                      "national": r["national"], "share_pct": r["share"], "ratio": r["ratio"]}
                     for r in d["strength"]["rows"]],
        "page": f"/industry/institutions/{inst.a360_id}/",
    })


router = routers.DefaultRouter()
router.register("members", MemberViewSet)
router.register("requests", AccessRequestViewSet)
router.register("scopes", DomainScopeViewSet)
router.register("changes", ChangeLogViewSet)
router.register("professions", ProfessionViewSet)
router.register("nodes", EconomyNodeViewSet)
router.register("findings", FindingViewSet)
router.register("batches", BatchViewSet)
router.register("waves", WaveViewSet, basename="waves")
router.register("cells", _readonly(Cell, "pk"), basename="cells")
router.register("heartbeats", _readonly(Heartbeat), basename="heartbeats")
router.register("usage", _readonly(UsageSample, "start"), basename="usage")
router.register("wave-snapshots", _readonly(WaveSnapshot), basename="wave-snapshots")
# IN-1.9: the computation's inputs (full CRUD, the admin writes) and its results (read only: only a run writes them)
for _m, _name in [(models.DemandModel, "demand-models"), (models.DriverSeries, "drivers"),
                  (models.DriverValue, "driver-values"), (models.StaffingRule, "staffing-rules"),
                  (models.MixShare, "mix-shares"), (models.DemandModelSource, "demand-model-sources"),
                  (models.Scenario, "scenarios"), (models.ScenarioOverride, "scenario-overrides"),
                  (models.SupplyStock, "supply-stocks"), (models.FlowRate, "flows"),
                  (models.ProgramMapping, "program-mappings"), (models.AiEffect, "ai-effects"),
                  (models.AiSkillNeed, "ai-skill-needs"), (models.EligibilityLimit, "eligibility-limits"),
                  (models.GroupEligibility, "group-eligibility"), (models.ComputeSettings, "compute-settings"),
                  (models.Flag, "flags")]:
    router.register(_name, _simple(_m), basename=_name)
for _m, _name in [(models.ComputeRun, "compute-runs"), (models.DemandResult, "demand-results"),
                  (models.SupplyResult, "supply-results"), (models.GapResult, "gap-results")]:
    router.register(_name, _readonly(_m, "pk"), basename=_name)
for _m, _name in [(Level, "levels"), (Region, "regions"), (StudyField, "study-fields"), (Skill, "skills"),
                  (PopulationGroup, "population-groups"), (Source, "sources"), (MetricKind, "metric-kinds"),
                  (ResearchTask, "tasks"), (ProfessionSkill, "profession-skills"),
                  (Feed, "feeds"), (HarvestBudget, "budgets"), (HarvestRun, "runs"), (ReviewItem, "review"),
                  (models.HarvestReview, "harvest-reviews"), (models.Plan, "plans"),
                  (models.PlanAction, "plan-actions")]:
    router.register(_name, _simple(_m), basename=_name)


@api_view(["GET"])
@authentication_classes(AUTH)
@permission_classes([MembersRead])
def ping(request):
    """The PC's first call: is the door open, and as whom."""
    return Response({"ok": True, "agent": bool(getattr(request, "industry_agent", False)),
                     "admin": access.is_admin(request.user)})


@api_view(["GET"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def question_next(request):
    """IN-8: the oldest waiting question with its context, for Claude Code on the PC."""
    from . import questions
    task = questions.take()
    if task is None:
        return Response(status=204)
    return Response(task)


@api_view(["POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def question_answer(request, pk):
    from . import questions
    if not isinstance(request.data, dict):
        return Response({"error": "an answer is a JSON object"}, status=400)
    q = questions.land(pk, request.data)
    if q is None:
        return Response({"error": "no such open question"}, status=409)
    return Response({"question": q.pk, "status": q.status}, status=201)


@api_view(["GET", "POST"])
@authentication_classes(AUTH)
@permission_classes([AdminOnly])
def a360_pull(request):
    """IN-11.1: GET says which Academia360 routes to read and when the last
    pull landed; POST lands what the PC read ({route: rows})."""
    from . import a360
    if request.method == "GET":
        last = models.A360Institution.objects.order_by("-pulled_at").values_list("pulled_at", flat=True).first()
        return Response({"routes": list(a360.ROUTES), "last": last})
    if not isinstance(request.data, dict):
        return Response({"error": "a pull is a JSON object of routes"}, status=400)
    return Response(a360.land(request.data), status=201)


router.register("a360-institutions", _readonly(models.A360Institution, "name_he"), basename="a360-institutions")
router.register("recommendations", _simple(models.Recommendation), basename="recommendations")
router.register("managed-programs", _simple(models.ManagedProgram), basename="managed-programs")
router.register("editions", _simple(models.Edition), basename="editions")
router.register("follows", _simple(models.Follow), basename="follows")
