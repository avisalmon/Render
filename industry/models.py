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
