"""industry's data (docs/industry/data_model.md). Section 1, access, and
the audit log; the other sections arrive sprint by sprint."""

from django.conf import settings
from django.db import models


class Member(models.Model):
    """An approved person (data model section 1). One-to-one with the
    site's shared User; the User itself is never changed (Rule 2)."""

    ADMIN = "admin"
    DOMAIN_EXPERT = "domain_expert"
    READER = "reader"
    LEVELS = [(ADMIN, "מנהל"), (DOMAIN_EXPERT, "מומחה תחום"), (READER, "קורא")]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="industry_member")
    level = models.CharField(max_length=20, choices=LEVELS, default=READER)
    active = models.BooleanField(default=True)
    since = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return f"{self.user} ({self.level})"


class AccessRequest(models.Model):
    """A person asking to come in, from the one page everyone else sees."""

    PENDING, APPROVED, DECLINED = "pending", "approved", "declined"
    STATUSES = [(PENDING, "ממתינה"), (APPROVED, "אושרה"), (DECLINED, "נדחתה")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="industry_requests")
    reason = models.TextField(blank=True)
    asked_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUSES, default=PENDING)
    answered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    answered_at = models.DateTimeField(null=True, blank=True)
    level_granted = models.CharField(max_length=20, choices=Member.LEVELS, blank=True)
    mailed = models.BooleanField(default=False)  # what the mail backend said (methodology 53)

    class Meta:
        ordering = ["-asked_at"]


class DomainScope(models.Model):
    """The field a domain expert may judge: a branch of the economy tree, a
    branch of the professions tree, or both (and everything below them)."""

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="scopes")
    node = models.ForeignKey("EconomyNode", null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    profession = models.ForeignKey("Profession", null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    note = models.CharField(max_length=200, blank=True)
    granted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="+")
    since = models.DateTimeField(auto_now_add=True)


class ChangeLog(models.Model):
    """Every write: who, what, from what to what (data model section 9)."""

    PERSON, AGENT, IMPORT, MACHINE = "person", "agent", "import", "machine"
    KINDS = [(PERSON, "אדם"), (AGENT, "סוכן"), (IMPORT, "ייבוא"), (MACHINE, "המכונה")]

    model = models.CharField(max_length=60)
    row = models.CharField(max_length=40)
    action = models.CharField(max_length=10)  # create / update / delete
    field = models.CharField(max_length=60, blank=True)
    old = models.TextField(blank=True)
    new = models.TextField(blank=True)
    by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    actor_kind = models.CharField(max_length=10, choices=KINDS, default=PERSON)
    batch = models.CharField(max_length=40, blank=True)
    at = models.DateTimeField(auto_now_add=True)
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-at", "-pk"]
        indexes = [models.Index(fields=["model", "row"])]


# ------------------------------------------------------------ taxonomy (s. 3)

class TreeNode(models.Model):
    """Shared shape of the two trees (professions, economy): a parent, a
    code, where the node came from, and its depth."""

    code = models.CharField(max_length=40)
    name_he = models.CharField(max_length=300, blank=True)
    name_en = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    depth = models.PositiveSmallIntegerField(default=0)

    class Meta:
        abstract = True
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} {self.name_he or self.name_en}"

    def save(self, *args, **kwargs):
        self.depth = (self.parent.depth + 1) if self.parent_id else 0
        super().save(*args, **kwargs)

    def ancestors(self):
        node, out = self.parent, []
        while node is not None:
            out.append(node)
            node = node.parent
        return out

    def is_within(self, other):
        """True when self is other or below it."""
        return other is not None and (self.pk == other.pk or any(a.pk == other.pk for a in self.ancestors()))


class Profession(TreeNode):
    """One tree: ISCO-08 on top (imported), ours below a unit group."""

    ISCO, OURS = "isco", "ours"
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    origin = models.CharField(max_length=6, choices=[(ISCO, "ISCO-08"), (OURS, "שלנו")], default=OURS)
    licensed = models.BooleanField(default=False)
    regulator = models.CharField(max_length=200, blank=True)

    class Meta(TreeNode.Meta):
        constraints = [models.UniqueConstraint(fields=["code"], name="industry_profession_code")]


class EconomyNode(TreeNode):
    """One tree for the whole economy: ISIC Rev. 4 on top, ours below."""

    ISIC, OURS = "isic", "ours"
    KINDS = [(k, k) for k in ["section", "division", "group", "class", "sub_sector", "program", "project", "phase", "activity"]]
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    origin = models.CharField(max_length=6, choices=[(ISIC, "ISIC Rev. 4"), (OURS, "שלנו")], default=OURS)
    kind = models.CharField(max_length=12, choices=KINDS, default="sub_sector")
    region = models.ForeignKey("Region", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta(TreeNode.Meta):
        constraints = [models.UniqueConstraint(fields=["code"], name="industry_economynode_code")]


class Level(models.Model):
    key = models.SlugField(max_length=30, unique=True)
    name_he = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.name_he


class Region(models.Model):
    code = models.CharField(max_length=20, unique=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    name_he = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return self.name_he


class StudyField(models.Model):
    code = models.CharField(max_length=20, unique=True)
    isced_f = models.CharField(max_length=10, blank=True)
    name_he = models.CharField(max_length=200)
    name_en = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return self.name_he


class Skill(models.Model):
    AI, TECHNICAL, PROFESSIONAL, GENERAL = "ai", "technical", "professional", "general"
    KINDS = [(AI, "בינה מלאכותית"), (TECHNICAL, "טכני"), (PROFESSIONAL, "מקצועי"), (GENERAL, "כללי")]
    name_he = models.CharField(max_length=200)
    name_en = models.CharField(max_length=200, blank=True)
    kind = models.CharField(max_length=14, choices=KINDS, default=PROFESSIONAL)
    ai_level = models.PositiveSmallIntegerField(null=True, blank=True)  # 1 to 3 when kind is ai

    def __str__(self):
        return self.name_he


class PopulationGroup(models.Model):
    """Data model section 14."""
    key = models.SlugField(max_length=40, unique=True)
    name_he = models.CharField(max_length=200)
    name_en = models.CharField(max_length=200, blank=True)
    definition = models.TextField(blank=True)

    def __str__(self):
        return self.name_he


# ------------------------------------------------------------ evidence (s. 2)

class Source(models.Model):
    KINDS = [(k, k) for k in ["official_statistics", "ministry", "regulator", "consultant", "academic",
                              "international_index", "company", "interview", "academia360", "our_research"]]
    TIERS = [("A", "A"), ("B", "B"), ("C", "C"), ("D", "D")]
    VIS = [("private", "פרטי"), ("members", "חברים"), ("public", "ציבורי")]
    kind = models.CharField(max_length=20, choices=KINDS)
    title = models.CharField(max_length=500)
    publisher = models.CharField(max_length=300, blank=True)
    published_on = models.DateField(null=True, blank=True)
    url = models.URLField(max_length=1000, blank=True)
    private_file = models.CharField(max_length=500, blank=True)
    language = models.CharField(max_length=10, blank=True)
    tier = models.CharField(max_length=1, choices=TIERS, default="C")
    visibility = models.CharField(max_length=8, choices=VIS, default="private")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class MetricKind(models.Model):
    key = models.SlugField(max_length=60, unique=True)
    name_he = models.CharField(max_length=200)
    name_en = models.CharField(max_length=200, blank=True)
    unit = models.CharField(max_length=60)
    applies_to = models.CharField(max_length=60, blank=True)  # profession / node / program / institution

    def __str__(self):
        return self.key


class ResearchTask(models.Model):
    OPEN, RUNNING, RETURNED, CLOSED, NOT_FOUND = "open", "running", "returned", "closed", "not_found"
    STATUSES = [(s, s) for s in [OPEN, RUNNING, RETURNED, CLOSED, NOT_FOUND]]
    CHANNELS = [(c, c) for c in ["feed", "agent", "expert"]]
    question = models.TextField()
    channel = models.CharField(max_length=8, choices=CHANNELS, default="agent")
    node = models.ForeignKey(EconomyNode, null=True, blank=True, on_delete=models.SET_NULL, related_name="tasks")
    profession = models.ForeignKey(Profession, null=True, blank=True, on_delete=models.SET_NULL, related_name="tasks")
    status = models.CharField(max_length=10, choices=STATUSES, default=OPEN)
    assigned_to = models.CharField(max_length=100, blank=True)
    opened_at = models.DateTimeField(auto_now_add=True)
    due = models.DateTimeField(null=True, blank=True)
    note = models.TextField(blank=True)  # what was looked for, not found, where to look next
    wave = models.ForeignKey("Wave", null=True, blank=True, on_delete=models.SET_NULL, related_name="tasks")
    cells = models.ManyToManyField("Cell", blank=True, related_name="tasks")


class ResearchBatch(models.Model):
    RECEIVED, CHECKED, FAILED, LANDED, UNDONE = "received", "checked", "failed", "landed", "undone"
    STATUSES = [(s, s) for s in [RECEIVED, CHECKED, FAILED, LANDED, UNDONE]]
    task = models.ForeignKey(ResearchTask, null=True, blank=True, on_delete=models.SET_NULL, related_name="batches")
    file = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default=RECEIVED)
    findings_count = models.PositiveIntegerField(default=0)
    sources_count = models.PositiveIntegerField(default=0)
    check_results = models.TextField(blank=True)
    second_reading_pass = models.FloatField(null=True, blank=True)
    note = models.TextField(blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    landed_at = models.DateTimeField(null=True, blank=True)


class Finding(models.Model):
    """One claim from one source (data model section 2)."""

    PROPOSED, ACCEPTED, REJECTED, SUPERSEDED = "proposed", "accepted", "rejected", "superseded"
    STATUSES = [(s, s) for s in [PROPOSED, ACCEPTED, REJECTED, SUPERSEDED]]
    source = models.ForeignKey(Source, null=True, blank=True, on_delete=models.PROTECT, related_name="findings")
    metric = models.ForeignKey(MetricKind, on_delete=models.PROTECT, related_name="findings")
    # the subject: any of these
    node = models.ForeignKey(EconomyNode, null=True, blank=True, on_delete=models.PROTECT, related_name="findings")
    profession = models.ForeignKey(Profession, null=True, blank=True, on_delete=models.PROTECT, related_name="findings")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    skill = models.ForeignKey(Skill, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    region = models.ForeignKey(Region, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    study_field = models.ForeignKey(StudyField, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    population_group = models.ForeignKey(PopulationGroup, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    a360_institution = models.CharField(max_length=40, blank=True)
    a360_program = models.CharField(max_length=40, blank=True)
    # the claim
    value = models.FloatField()
    low = models.FloatField(null=True, blank=True)
    high = models.FloatField(null=True, blank=True)
    year_from = models.PositiveSmallIntegerField(null=True, blank=True)
    year_to = models.PositiveSmallIntegerField(null=True, blank=True)
    scenario_label = models.CharField(max_length=200, blank=True)
    locator = models.CharField(max_length=300, blank=True)
    quote = models.TextField(blank=True)
    judgement = models.BooleanField(default=False)
    assumption = models.TextField(blank=True)  # why this value, when judged or chosen from a range
    # its life
    status = models.CharField(max_length=10, choices=STATUSES, default=PROPOSED)
    superseded_by = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    preferred = models.BooleanField(default=False)
    preferred_reason = models.TextField(blank=True)
    batch = models.ForeignKey(ResearchBatch, null=True, blank=True, on_delete=models.SET_NULL, related_name="findings")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    actor_kind = models.CharField(max_length=10, choices=ChangeLog.KINDS, default=ChangeLog.PERSON)
    confidence = models.FloatField(null=True, blank=True)  # computed, never typed
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["metric", "profession"]), models.Index(fields=["metric", "node"])]

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.source_id is None and not self.judgement:
            raise ValidationError("A finding needs a source, or is marked judgement with its assumption.")
        if self.judgement and not self.assumption.strip():
            raise ValidationError("A judgement says why: the assumption is required.")


class ProfessionSkill(models.Model):
    profession = models.ForeignKey(Profession, on_delete=models.CASCADE, related_name="skills")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT, related_name="professions")
    importance = models.CharField(max_length=8, choices=[("core", "ליבה"), ("useful", "מועיל")], default="core")
    from_year = models.PositiveSmallIntegerField(null=True, blank=True)
    finding = models.ForeignKey(Finding, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")


# ------------------------------------------------------------ harvest (s. 13)

class Wave(models.Model):
    """One stage of the harvest plan (spec 3.4). Its cells are every subject of
    the given kind times every metric listed, for the given years."""

    PLANNED, RUNNING, COMPLETE = "planned", "running", "complete"
    SUBJECT_KINDS = [("profession", "מקצוע"), ("node", "ענף"), ("study_field", "תחום לימוד")]
    name = models.CharField(max_length=200)
    goal = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    subject_kind = models.CharField(max_length=12, choices=SUBJECT_KINDS, default="profession")
    subject_depth = models.PositiveSmallIntegerField(null=True, blank=True)  # tree depth, e.g. 3 = ISCO unit groups
    subject_root = models.CharField(max_length=40, blank=True)  # only under this code (a deep wave)
    metrics = models.ManyToManyField(MetricKind, related_name="waves")
    year_from = models.PositiveSmallIntegerField(null=True, blank=True)
    year_to = models.PositiveSmallIntegerField(null=True, blank=True)
    exit_share = models.FloatField(default=0.9)  # share of cells at one source or better
    # A standing wave runs alongside the plan and never closes or moves it on (the AI effects, IN-1.14).
    standing = models.BooleanField(default=False)
    # Subjects chosen by what is known, not only by the tree: "high_ai_exposure" = professions whose
    # accepted AI exposure is at or above ComputeSettings.high_exposure. "whole_and_parts" = the root
    # node itself and every published part (sub_sector) under it, so a missing part is a cell (IN-1.23).
    subject_filter = models.CharField(max_length=20, blank=True,
                                      choices=[("", "all"), ("high_ai_exposure", "high AI exposure"),
                                               ("whole_and_parts", "the whole and its parts")])
    status = models.CharField(max_length=10, choices=[(s, s) for s in [PLANNED, RUNNING, COMPLETE]], default=PLANNED)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.name


class Cell(models.Model):
    """One thing the analysis needs. Generated, never typed; its state is a
    cache only the computation writes (spec 4)."""

    EMPTY, NOT_FOUND, JUDGEMENT, ONE_SOURCE, CONFIRMED, DISPUTED = (
        "empty", "not_found", "judgement", "one_source", "confirmed", "disputed")
    STATES = [(s, s) for s in [EMPTY, NOT_FOUND, JUDGEMENT, ONE_SOURCE, CONFIRMED, DISPUTED]]
    FILLED = (ONE_SOURCE, CONFIRMED)
    wave = models.ForeignKey(Wave, null=True, blank=True, on_delete=models.CASCADE, related_name="cells")
    metric = models.ForeignKey(MetricKind, on_delete=models.CASCADE, related_name="cells")
    profession = models.ForeignKey(Profession, null=True, blank=True, on_delete=models.CASCADE, related_name="cells")
    node = models.ForeignKey(EconomyNode, null=True, blank=True, on_delete=models.CASCADE, related_name="cells")
    study_field = models.ForeignKey(StudyField, null=True, blank=True, on_delete=models.CASCADE, related_name="cells")
    year_from = models.PositiveSmallIntegerField(null=True, blank=True)
    year_to = models.PositiveSmallIntegerField(null=True, blank=True)
    state = models.CharField(max_length=10, choices=STATES, default=EMPTY)
    newest_year = models.PositiveSmallIntegerField(null=True, blank=True)
    best_tier = models.CharField(max_length=1, blank=True)
    refreshed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["wave", "state"])]
        constraints = [models.UniqueConstraint(fields=["wave", "metric", "profession", "node", "study_field"],
                                               name="industry_cell_unique")]


class Feed(models.Model):
    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name="feeds")
    script = models.CharField(max_length=200)  # the PC script that pulls it
    fills = models.ManyToManyField(MetricKind, related_name="feeds", blank=True)
    cadence_days = models.PositiveSmallIntegerField(default=365)
    last_pulled = models.DateTimeField(null=True, blank=True)
    next_due = models.DateTimeField(null=True, blank=True)
    last_result = models.TextField(blank=True)


class HarvestBudget(models.Model):
    """The token supervisor's settings, one row per window (spec 3.5). The PC
    reads them before every task; Avi changes them from the dashboard."""

    window = models.CharField(max_length=10, unique=True)  # night / day
    start_hour = models.PositiveSmallIntegerField()
    end_hour = models.PositiveSmallIntegerField()
    cap_per_hour = models.PositiveIntegerField()        # weighted tokens
    cap_per_window = models.PositiveIntegerField()
    agents_at_once = models.PositiveSmallIntegerField(default=1)
    weekly_share = models.FloatField(default=0.35)      # the harvester's share of the week
    quiet_minutes = models.PositiveSmallIntegerField(default=20)  # wait after Avi's own use (day)
    paused = models.BooleanField(default=False)


class HarvestRun(models.Model):
    started = models.DateTimeField()
    finished = models.DateTimeField(null=True, blank=True)
    window = models.CharField(max_length=10)
    task = models.ForeignKey(ResearchTask, null=True, blank=True, on_delete=models.SET_NULL, related_name="runs")
    batches = models.PositiveSmallIntegerField(default=0)
    landed = models.PositiveIntegerField(default=0)
    tokens_harvester = models.PositiveBigIntegerField(default=0)
    tokens_all = models.PositiveBigIntegerField(default=0)
    stop_reason = models.CharField(max_length=40, blank=True)  # cap / usage_limit / time_limit / paused / failure_rate / done
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["-started"]


class Heartbeat(models.Model):
    STATES = [(s, s) for s in ["running", "waiting_for_avi", "waiting_for_window", "paused", "stopped"]]
    at = models.DateTimeField(auto_now_add=True)
    state = models.CharField(max_length=20, choices=STATES)
    reason = models.CharField(max_length=300, blank=True)
    task = models.ForeignKey(ResearchTask, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    run = models.ForeignKey(HarvestRun, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    window = models.CharField(max_length=10, blank=True)
    plan = models.JSONField(null=True, blank=True)  # the plan's week as the PC sees it (PM-137)

    class Meta:
        ordering = ["-at"]


class HarvestReview(models.Model):
    """The daily post-mortem of the harvest (Avi 2026-12-11): each morning an
    agent on the PC reviews the last day's work against the app's purpose,
    spot-checks findings against their sources, and proposes tweaks."""
    GOOD, MIXED, BAD = "good", "mixed", "bad"
    VERDICTS = [(v, v) for v in [GOOD, MIXED, BAD]]
    date = models.DateField(unique=True)
    verdict = models.CharField(max_length=8, choices=VERDICTS)
    summary = models.CharField(max_length=500)
    report = models.TextField()
    proposals = models.JSONField(default=list, blank=True)
    numbers = models.JSONField(default=dict, blank=True)
    made_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.date} {self.verdict}"


class UsageSample(models.Model):
    start = models.DateTimeField()
    end = models.DateTimeField()
    window = models.CharField(max_length=10)
    harvester = models.PositiveBigIntegerField(default=0)
    all_tokens = models.PositiveBigIntegerField(default=0)

    class Meta:
        ordering = ["start"]
        constraints = [models.UniqueConstraint(fields=["start"], name="industry_usage_start")]


class WaveSnapshot(models.Model):
    wave = models.ForeignKey(Wave, on_delete=models.CASCADE, related_name="snapshots")
    date = models.DateField()
    empty = models.PositiveIntegerField(default=0)
    not_found = models.PositiveIntegerField(default=0)
    judgement = models.PositiveIntegerField(default=0)
    one_source = models.PositiveIntegerField(default=0)
    confirmed = models.PositiveIntegerField(default=0)
    disputed = models.PositiveIntegerField(default=0)
    exit_met = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["wave", "date"], name="industry_wave_snapshot_day")]


class ReviewItem(models.Model):
    """A last resort, at low priority (spec 3.3): the machine carries on with
    its best assumption meanwhile."""

    KINDS = [(k, k) for k in ["contradiction", "hole", "failed_batch", "expert_mark", "jump"]]
    kind = models.CharField(max_length=20, choices=KINDS)
    subject = models.CharField(max_length=300)
    finding = models.ForeignKey(Finding, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    batch = models.ForeignKey(ResearchBatch, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    note = models.TextField(blank=True)  # what the machine assumed meanwhile
    opened_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=[("open", "open"), ("answered", "answered"), ("dropped", "dropped")], default="open")
    resolution = models.TextField(blank=True)


# --- Sections 4 to 7 and 14: demand, supply, AI, eligibility, results (IN-1.9) ------------------------------

class Evidenced(models.Model):
    """An input of the computation: it rests on an accepted finding, or it is
    a judgement with its assumption (spec 2: one expected number, and where
    the inputs gave a range, the assumption that chose it)."""

    finding = models.ForeignKey(Finding, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    judgement = models.BooleanField(default=False)
    assumption = models.TextField(blank=True)

    class Meta:
        abstract = True

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.finding_id is None and not (self.judgement and self.assumption.strip()):
            raise ValidationError("an input rests on a finding, or is a judgement with its assumption")


class DemandModel(models.Model):
    METHODS = [(m, m) for m in ["bottom_up", "top_down", "ratio", "plan", "published"]]
    PRIMARY, ALTERNATIVE, CHECK = "primary", "alternative", "check"
    ROLES = [(r, r) for r in [PRIMARY, ALTERNATIVE, CHECK]]
    DRAFT, ACTIVE, RETIRED = "draft", "active", "retired"
    STATUSES = [(s, s) for s in [DRAFT, ACTIVE, RETIRED]]
    node = models.ForeignKey(EconomyNode, on_delete=models.PROTECT, related_name="demand_models")
    name = models.CharField(max_length=200)
    method = models.CharField(max_length=10, choices=METHODS)
    role = models.CharField(max_length=12, choices=ROLES, default=PRIMARY)
    year_from = models.PositiveSmallIntegerField()
    year_to = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=8, choices=STATUSES, default=DRAFT)
    drafted_by = models.CharField(max_length=10, choices=ChangeLog.KINDS, default=ChangeLog.MACHINE)
    activated_by = models.CharField(max_length=10, choices=ChangeLog.KINDS, blank=True)
    checks_passed = models.BooleanField(default=False)
    checks_note = models.TextField(blank=True)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(Member, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class DriverSeries(models.Model):
    model = models.ForeignKey(DemandModel, on_delete=models.CASCADE, related_name="drivers")
    key = models.SlugField(max_length=60)
    name = models.CharField(max_length=200)
    unit = models.CharField(max_length=60)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["model", "key"], name="industry_driver_key")]


class DriverValue(Evidenced):
    series = models.ForeignKey(DriverSeries, on_delete=models.CASCADE, related_name="values")
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField(null=True, blank=True)
    value = models.FloatField()


class StaffingRule(Evidenced):
    """People needed per unit of a driver, or per worker of another
    profession (span of control)."""

    model = models.ForeignKey(DemandModel, on_delete=models.CASCADE, related_name="rules")
    driver = models.ForeignKey(DriverSeries, null=True, blank=True, on_delete=models.CASCADE, related_name="rules")
    driver_profession = models.ForeignKey(Profession, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    profession = models.ForeignKey(Profession, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    people_per_unit = models.FloatField()
    shift_factor = models.FloatField(default=1.0)
    cover_factor = models.FloatField(default=1.0)


class MixShare(Evidenced):
    model = models.ForeignKey(DemandModel, on_delete=models.CASCADE, related_name="mix")
    profession = models.ForeignKey(Profession, on_delete=models.PROTECT, related_name="+")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    share = models.FloatField()


class DemandModelSource(models.Model):
    """For `plan` and `published` models: accepted findings taken as they are."""

    model = models.ForeignKey(DemandModel, on_delete=models.CASCADE, related_name="taken")
    finding = models.ForeignKey(Finding, on_delete=models.PROTECT, related_name="+")


class Scenario(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    baseline = models.BooleanField(default=False)
    visibility = models.CharField(max_length=8, choices=Source.VIS, default="members")

    def __str__(self):
        return self.name


class ScenarioOverride(Evidenced):
    TARGETS = [(t, t) for t in ["driver_value", "staffing_rule", "mix_share", "ai_effect", "flow_rate"]]
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, related_name="overrides")
    target_kind = models.CharField(max_length=14, choices=TARGETS)
    target_id = models.PositiveIntegerField()
    mode = models.CharField(max_length=8, choices=[("replace", "replace"), ("multiply", "multiply")])
    value = models.FloatField()
    reason = models.TextField(blank=True)


class SupplyStock(Evidenced):
    profession = models.ForeignKey(Profession, on_delete=models.PROTECT, related_name="stocks")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    node = models.ForeignKey(EconomyNode, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    region = models.ForeignKey(Region, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    population_group = models.ForeignKey(PopulationGroup, null=True, blank=True, on_delete=models.PROTECT,
                                         related_name="+")
    year = models.PositiveSmallIntegerField()
    heads = models.FloatField()
    person_years = models.FloatField(null=True, blank=True)  # empty: heads times the profession's ratio


class FlowRate(Evidenced):
    KINDS = [(k, k) for k in ["graduates", "licences", "conversion", "immigration", "returners", "retirement",
                              "leaving_profession", "emigration"]]
    UNITS = [(u, u) for u in ["people_per_year", "share_of_stock", "share_from_other_sectors"]]
    profession = models.ForeignKey(Profession, on_delete=models.PROTECT, related_name="flows")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    node = models.ForeignKey(EconomyNode, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    region = models.ForeignKey(Region, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    population_group = models.ForeignKey(PopulationGroup, null=True, blank=True, on_delete=models.PROTECT,
                                         related_name="+")
    direction = models.CharField(max_length=3, choices=[("in", "in"), ("out", "out")])
    kind = models.CharField(max_length=20, choices=KINDS)
    value = models.FloatField()
    unit = models.CharField(max_length=26, choices=UNITS, default="people_per_year")
    year_from = models.PositiveSmallIntegerField()
    year_to = models.PositiveSmallIntegerField(null=True, blank=True)


class ProgramMapping(Evidenced):
    BASES = [(b, b) for b in ["field_matrix", "program_outcome", "judgement"]]
    a360_program = models.CharField(max_length=40)
    a360_institution = models.CharField(max_length=40, blank=True)
    program_name = models.CharField(max_length=300, blank=True)  # as read, for display only
    study_field = models.ForeignKey(StudyField, on_delete=models.PROTECT, related_name="+")
    profession = models.ForeignKey(Profession, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    share_entering = models.FloatField(null=True, blank=True)
    basis = models.CharField(max_length=16, choices=BASES, default="field_matrix")
    note = models.TextField(blank=True)


class AiEffect(Evidenced):
    MODES = [(m, m) for m in ["augments", "automates", "mixed"]]
    profession = models.ForeignKey(Profession, on_delete=models.PROTECT, related_name="ai_effects")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    scenario = models.ForeignKey(Scenario, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    year = models.PositiveSmallIntegerField()
    effect = models.FloatField()  # percent change of demand: -12 means twelve percent fewer
    mode = models.CharField(max_length=10, choices=MODES, default="mixed")


class AiSkillNeed(Evidenced):
    profession = models.ForeignKey(Profession, on_delete=models.PROTECT, related_name="ai_skill_needs")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    ai_level = models.PositiveSmallIntegerField(choices=[(1, "literacy"), (2, "AI in the profession"),
                                                         (3, "building AI")])
    year = models.PositiveSmallIntegerField()
    share = models.FloatField()


class EligibilityLimit(Evidenced):
    KINDS = [(k, k) for k in ["security_clearance", "army_service", "sabbath_work", "citizenship", "language",
                              "other"]]
    node = models.ForeignKey(EconomyNode, null=True, blank=True, on_delete=models.PROTECT, related_name="limits")
    profession = models.ForeignKey(Profession, null=True, blank=True, on_delete=models.PROTECT, related_name="limits")
    kind = models.CharField(max_length=20, choices=KINDS)
    description = models.TextField(blank=True)


class GroupEligibility(Evidenced):
    limit = models.ForeignKey(EligibilityLimit, on_delete=models.CASCADE, related_name="groups")
    population_group = models.ForeignKey(PopulationGroup, on_delete=models.PROTECT, related_name="+")
    share = models.FloatField()  # 0 to 1: the share of the group that can in practice meet the limit

    class Meta:
        constraints = [models.UniqueConstraint(fields=["limit", "population_group"], name="industry_group_limit")]


class ComputeSettings(models.Model):
    """The admin's settings for the computation (data model section 7). One row."""

    tolerance = models.FloatField(default=0.15)
    stale_years = models.PositiveSmallIntegerField(default=5)
    high_exposure = models.FloatField(default=0.5)   # an ai_exposure at or above this is high
    graduate_lag_years = models.PositiveSmallIntegerField(default=1)

    @classmethod
    def get(cls):
        return cls.objects.order_by("pk").first() or cls.objects.create()


class ComputeRun(models.Model):
    RUNNING, DONE, FAILED = "running", "done", "failed"
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    actor_kind = models.CharField(max_length=10, choices=ChangeLog.KINDS, default=ChangeLog.MACHINE)
    scenarios = models.ManyToManyField(Scenario, blank=True, related_name="+")
    year_from = models.PositiveSmallIntegerField()
    year_to = models.PositiveSmallIntegerField()
    fingerprint = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=8, choices=[(s, s) for s in [RUNNING, DONE, FAILED]], default=RUNNING)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]


class DemandResult(models.Model):
    run = models.ForeignKey(ComputeRun, on_delete=models.CASCADE, related_name="demand")
    model = models.ForeignKey(DemandModel, null=True, on_delete=models.SET_NULL, related_name="+")
    node = models.ForeignKey(EconomyNode, on_delete=models.CASCADE, related_name="+")
    region = models.ForeignKey(Region, null=True, on_delete=models.CASCADE, related_name="+")
    profession = models.ForeignKey(Profession, on_delete=models.CASCADE, related_name="+")
    level = models.ForeignKey(Level, null=True, on_delete=models.CASCADE, related_name="+")
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, related_name="+")
    year = models.PositiveSmallIntegerField()
    before_ai = models.FloatField()
    ai_effect = models.FloatField(default=0)
    person_years = models.FloatField()
    assumption = models.TextField(blank=True)
    peak = models.FloatField(null=True)


class SupplyResult(models.Model):
    run = models.ForeignKey(ComputeRun, on_delete=models.CASCADE, related_name="supply")
    profession = models.ForeignKey(Profession, on_delete=models.CASCADE, related_name="+")
    level = models.ForeignKey(Level, null=True, on_delete=models.CASCADE, related_name="+")
    node = models.ForeignKey(EconomyNode, null=True, on_delete=models.CASCADE, related_name="+")
    region = models.ForeignKey(Region, null=True, on_delete=models.CASCADE, related_name="+")
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, related_name="+")
    year = models.PositiveSmallIntegerField()
    heads = models.FloatField()
    person_years = models.FloatField()
    inflow = models.FloatField(default=0)
    outflow = models.FloatField(default=0)
    breakdown = models.JSONField(default=dict, blank=True)  # inflow and outflow by kind, computed
    assumption = models.TextField(blank=True)


class GapResult(models.Model):
    run = models.ForeignKey(ComputeRun, on_delete=models.CASCADE, related_name="gaps")
    profession = models.ForeignKey(Profession, on_delete=models.CASCADE, related_name="+")
    level = models.ForeignKey(Level, null=True, on_delete=models.CASCADE, related_name="+")
    node = models.ForeignKey(EconomyNode, null=True, on_delete=models.CASCADE, related_name="+")
    region = models.ForeignKey(Region, null=True, on_delete=models.CASCADE, related_name="+")
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, related_name="+")
    year = models.PositiveSmallIntegerField()
    demand = models.FloatField()
    supply = models.FloatField()
    gap = models.FloatField()  # demand minus supply, person-years: positive is a shortage
    assumption = models.TextField(blank=True)
    with_plan = models.FloatField(null=True)
    coverage = models.FloatField(null=True)


class Flag(models.Model):
    KINDS = [(k, k) for k in ["high_exposure_no_ai_effect", "judgement_without_source", "stale_source",
                              "sources_disagree", "double_count", "check_disagrees", "shares_exceed_one",
                              "double_inflow", "unmapped_supply", "empty_coverage", "partial_coverage",
                              "market_contradicts", "regional_mobility"]]
    run = models.ForeignKey(ComputeRun, on_delete=models.CASCADE, related_name="flags")
    kind = models.CharField(max_length=30, choices=KINDS)
    subject = models.CharField(max_length=300)
    profession = models.ForeignKey(Profession, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    node = models.ForeignKey(EconomyNode, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    message = models.TextField()
    status = models.CharField(max_length=14, choices=[(s, s) for s in ["open", "accepted_risk", "resolved"]],
                              default="open")
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+")
    note = models.TextField(blank=True)


# --- IN-8: asking the data. The site calls no model: a question waits here and Claude Code on the PC answers it.

class Question(models.Model):
    QUEUED, ANSWERING, ANSWERED, FAILED = "queued", "answering", "answered", "failed"
    STATUSES = [(QUEUED, "בתור"), (ANSWERING, "בתשובה"), (ANSWERED, "נענתה"), (FAILED, "לא נענתה")]
    asker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="industry_questions")
    text = models.TextField()
    status = models.CharField(max_length=10, choices=STATUSES, default=QUEUED)
    asked_at = models.DateTimeField(auto_now_add=True)
    taken_at = models.DateTimeField(null=True, blank=True)       # the PC took it; a stale take is retried
    answered_at = models.DateTimeField(null=True, blank=True)
    answer = models.TextField(blank=True)
    refs = models.JSONField(default=list, blank=True)            # [{"kind": "profession", "code": "2142", "label": ...}]
    sureness = models.CharField(max_length=10, blank=True, choices=[("high", "גבוהה"), ("medium", "בינונית"),
                                                                     ("low", "נמוכה")])
    uncovered = models.BooleanField(default=False)               # the data does not cover it: offered as research
    task = models.ForeignKey(ResearchTask, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    link = models.CharField(max_length=300, blank=True)          # the page, for the mail
    tries = models.PositiveSmallIntegerField(default=0)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["-asked_at"]


class A360Institution(models.Model):
    """IN-11.1: what industry keeps of an Academia360 institution, read
    through Academia360's public API (rule 2: never its tables). A copy for
    names and the region; Academia360 stays the owner, and each pull
    overwrites it."""

    a360_id = models.CharField(max_length=40, unique=True)
    slug = models.CharField(max_length=200, blank=True)
    name_he = models.CharField(max_length=200)
    short_name_he = models.CharField(max_length=80, blank=True)
    name_en = models.CharField(max_length=200, blank=True)
    kind = models.CharField(max_length=20, blank=True)
    city = models.CharField(max_length=80, blank=True)
    region = models.ForeignKey(Region, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    active = models.BooleanField(default=True)
    pulled_at = models.DateTimeField()

    class Meta:
        ordering = ["name_he"]

    def __str__(self):
        return self.short_name_he or self.name_he

    @property
    def name(self):
        return self.short_name_he or self.name_he


class Recommendation(models.Model):
    """IN-6.1: a training answer the analysis supports for a shortage,
    computed from the latest run without a model (industry/programs.py).
    A rerun updates the numbers and keeps the status a person gave it."""

    OPEN, TAKEN, DISMISSED = "open", "taken", "dismissed"
    STATUSES = [(OPEN, "פתוחה"), (TAKEN, "נלקחה"), (DISMISSED, "נדחתה")]
    run = models.ForeignKey(ComputeRun, null=True, on_delete=models.SET_NULL, related_name="+")
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, related_name="+")
    profession = models.ForeignKey(Profession, on_delete=models.CASCADE, related_name="recommendations")
    year = models.PositiveSmallIntegerField()          # the year the gap should close by
    gap = models.FloatField()                           # person-years short in that year
    people_per_year = models.FloatField()               # graduates a year that would close it
    start_year = models.PositiveSmallIntegerField()     # the first intake that can still help
    study_field = models.ForeignKey(StudyField, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    candidates = models.JSONField(default=list, blank=True)  # [{a360_id, name, graduates}] teaching the field
    reasoning = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default=OPEN)
    note = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-gap"]
        constraints = [models.UniqueConstraint(fields=["scenario", "profession", "year"], name="one_rec_per_gap")]


class ManagedProgram(models.Model):
    """IN-6.1: a real program taken up against a gap, with its target, owner
    and status; its actual graduates come from the Academia360 pull."""

    STATUSES = [(s, h) for s, h in [("proposed", "הוצעה"), ("agreed", "סוכמה"), ("funded", "מומנה"),
                                    ("running", "פועלת"), ("done", "הסתיימה"), ("dropped", "בוטלה")]]
    ACTIVE = ("agreed", "funded", "running")
    recommendation = models.ForeignKey(Recommendation, null=True, blank=True, on_delete=models.SET_NULL,
                                       related_name="programs")
    profession = models.ForeignKey(Profession, on_delete=models.PROTECT, related_name="managed_programs")
    name = models.CharField(max_length=300)
    a360_institution = models.CharField(max_length=40, blank=True)
    a360_program = models.CharField(max_length=40, blank=True)
    target_per_year = models.FloatField()
    year_from = models.PositiveSmallIntegerField()
    year_to = models.PositiveSmallIntegerField(null=True, blank=True)
    owner = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default="proposed")
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.name


class Edition(models.Model):
    """IN-10.1: a computation frozen at a chosen moment, to compare with the
    next one and to cite in reports."""

    run = models.OneToOneField(ComputeRun, on_delete=models.PROTECT, related_name="edition")
    name = models.CharField(max_length=120)
    note = models.TextField(blank=True)
    made_at = models.DateTimeField(auto_now_add=True)
    made_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return self.name


class Follow(models.Model):
    """IN-10.1: a member follows a profession, a sector or an institution and
    is mailed when a new edition moves it."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="industry_follows")
    profession = models.ForeignKey(Profession, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    node = models.ForeignKey(EconomyNode, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    a360_institution = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "profession", "node", "a360_institution"],
                                               name="one_follow_per_subject")]


class Plan(models.Model):
    """Data model section 8 (IN-14): a set of actions meant to close gaps;
    its page shows the national gap with and without it."""

    STATUSES = [(s, h) for s, h in [("draft", "טיוטה"), ("proposed", "הוצעה"), ("agreed", "סוכמה")]]
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    scenario = models.ForeignKey(Scenario, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    status = models.CharField(max_length=10, choices=STATUSES, default="draft")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")
    made_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.name


class PlanAction(models.Model):
    """Data model section 8: one action of a plan. People a year are heads;
    when they start to count depends on the kind (industry/plans.py)."""

    KINDS = [(k, h) for k, h in [("open_program", "תוכנית לימודים חדשה"), ("grow_program", "הגדלת תוכנית"),
                                 ("ai_track", "מסלול AI"), ("conversion_route", "מסלול הסבה"),
                                 ("practical_engineer_track", "מסלול הנדסאים"), ("immigration", "עלייה והגירה"),
                                 ("other", "אחר")]]
    STATUSES = [(s, h) for s, h in [("idea", "רעיון"), ("proposed", "הוצעה"), ("agreed", "סוכמה"),
                                    ("in_progress", "בביצוע"), ("done", "הסתיימה"), ("dropped", "בוטלה")]]
    plan = models.ForeignKey(Plan, on_delete=models.CASCADE, related_name="actions")
    kind = models.CharField(max_length=26, choices=KINDS)
    profession = models.ForeignKey(Profession, on_delete=models.PROTECT, related_name="+")
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    a360_institution = models.CharField(max_length=40, blank=True)
    a360_program = models.CharField(max_length=40, blank=True)
    region = models.ForeignKey(Region, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    people_per_year = models.FloatField()
    year_from = models.PositiveSmallIntegerField()
    year_to = models.PositiveSmallIntegerField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=STATUSES, default="idea")
    cost = models.FloatField(null=True, blank=True)  # ILS, optional
    note = models.TextField(blank=True)
    # where it came from, when it came from the site (not in section 8's list; a trace, not a source of truth)
    managed_program = models.ForeignKey(ManagedProgram, null=True, blank=True, on_delete=models.SET_NULL,
                                        related_name="+")
    recommendation = models.ForeignKey(Recommendation, null=True, blank=True, on_delete=models.SET_NULL,
                                       related_name="+")

    class Meta:
        ordering = ["pk"]
