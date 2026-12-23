"""Events and outputs (Epic K, data_model §13, approved 2026-12-09).

The forum's meetings, conferences and the program's other events, past and
coming, each with its outputs (recordings, presentations, summaries, links).
The program's lead asked for this as the site's first use (spec 7.2).

Who sees a row is set per row (`circle`), because the lead decides it per
event: everyone, the committee and the program leaders of every institution
(the default, "among the relevant people, not public"), or the committee
alone. A material is never seen wider than its event. A draft (unpublished)
event is the committee's until it is published.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q

from .models import COMMITTEE, INSTITUTION, PUBLIC, Row
from .models_program import Program, private_storage

CIRCLE_CHOICES = [
    (PUBLIC, "כל אחד"),
    (INSTITUTION, "הוועדה ומובילי התכנית בכל המוסדות"),
    (COMMITTEE, "הוועדה בלבד"),
]
OPEN_TO_LEADERS = [PUBLIC, INSTITUTION]


class ForumEvent(Row):
    """A meeting of the forum, a conference, a committee session or another
    event of the program."""

    CIRCLE = INSTITUTION
    PUBLIC_Q = Q(circle=PUBLIC, published=True)
    LEADER_Q = Q(circle__in=OPEN_TO_LEADERS, published=True)

    FORUM, CONFERENCE, COMMITTEE_SESSION, OTHER = "forum", "conference", "committee", "other"
    # Q.9: an online meeting of the program that is not one of the forum's
    # own meetings (the lead, 2026-12-20)
    ONLINE = "online"
    # Q.10: a milestone of the program (the lead, 2026-12-20)
    MILESTONE = "milestone"
    KINDS = [(FORUM, "מפגש פורום"), (ONLINE, "מפגש מקוון"), (CONFERENCE, "כנס"), (COMMITTEE_SESSION, "ישיבת ועדה"),
             (MILESTONE, "אבן דרך"), (OTHER, "אירוע")]

    program = models.ForeignKey(Program, null=True, blank=True, on_delete=models.SET_NULL, related_name="events")
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=KINDS, default=FORUM)
    starts_on = models.DateField()
    starts_time = models.TimeField(null=True, blank=True)
    # Q.4: a planned event whose day is not set yet is shown by its month only
    # (starts_on is then the first of that month)
    month_only = models.BooleanField(default=False)
    # Q.5: a planned event whose date is not known at all is shown as "not
    # set yet" and stays among the coming events, after the dated ones
    # (starts_on then only keeps the order among such events)
    date_unknown = models.BooleanField(default=False)
    ends_on = models.DateField(null=True, blank=True, help_text="Only when it runs over more than one day")
    place = models.CharField(max_length=200, blank=True)
    online_url = models.URLField(blank=True)
    description = models.TextField(blank=True, help_text="Markdown")
    circle = models.CharField(max_length=12, choices=CIRCLE_CHOICES, default=INSTITUTION)
    published = models.BooleanField(default=True)

    class Meta:
        ordering = ["-starts_on", "-starts_time", "-pk"]

    def __str__(self):
        return f"{self.starts_on:%d.%m.%Y} · {self.title}"

    @property
    def last_day(self):
        """The last day the event may still fall on: its end, or for a
        month-only event the end of that month; an event with no date yet
        is always still coming."""
        if self.date_unknown:
            from datetime import date

            return date.max
        if self.ends_on:
            return self.ends_on
        if self.month_only:
            import calendar

            return self.starts_on.replace(day=calendar.monthrange(self.starts_on.year, self.starts_on.month)[1])
        return self.starts_on


class FollowUpMember(Row):
    """A member of the program's follow-up committee as the CHE published it
    (Q.4, the program's lead, 2026-12-13): public facts shown on the program
    page, each with its source and date. Not a role and not an account: who
    may enter the committee's room is `Role`; this is the public roster."""

    CIRCLE = PUBLIC

    program = models.ForeignKey(Program, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="follow_up_members")
    name = models.CharField(max_length=160)
    title = models.CharField(max_length=40, blank=True, help_text="פרופ׳, ד״ר, מר, גב׳")
    affiliation = models.CharField(max_length=300, blank=True, help_text="As published, e.g. the role and institution")
    is_chair = models.BooleanField(default=False)
    # Q.11 (the lead, 2026-12-20): a short bio, public, on the committee page
    bio = models.TextField(max_length=600, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    source = models.CharField(max_length=200, blank=True)
    source_url = models.URLField(max_length=500, blank=True)
    as_of = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-is_chair", "order", "pk"]

    def __str__(self):
        return f"{self.title} {self.name}".strip()


def material_path(instance, filename):
    return f"events/{instance.event_id or 'new'}/{filename}"


class EventMaterial(Row):
    """An output attached to an event: a recording, a presentation, a
    summary, a link. A file lives in private storage, served through the app."""

    CIRCLE = INSTITUTION
    PUBLIC_Q = Q(circle=PUBLIC, event__circle=PUBLIC, event__published=True)
    LEADER_Q = Q(circle__in=OPEN_TO_LEADERS, event__circle__in=OPEN_TO_LEADERS, event__published=True)

    RECORDING, PRESENTATION, SUMMARY, LINK, OTHER = "recording", "presentation", "summary", "link", "other"
    KINDS = [(RECORDING, "הקלטה"), (PRESENTATION, "מצגת"), (SUMMARY, "סיכום"), (LINK, "קישור"), (OTHER, "חומר")]

    event = models.ForeignKey(ForumEvent, on_delete=models.CASCADE, related_name="materials")
    kind = models.CharField(max_length=20, choices=KINDS, default=PRESENTATION)
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=material_path, storage=private_storage, blank=True)
    original_name = models.CharField(max_length=300, blank=True)
    size = models.PositiveIntegerField(default=0)
    url = models.URLField(blank=True)
    note = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    circle = models.CharField(max_length=12, choices=CIRCLE_CHOICES, default=INSTITUTION)
    added_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="a360_materials_added")

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return f"{self.event} · {self.title}"

    @property
    def shown_name(self):
        """Q.9: the name the events list shows for this output (the lead
        asked for the file's or link's name, not its kind): the title, the
        file's own name, or for a bare link its site."""
        if self.title and self.title != self.url:
            return self.title
        if self.original_name:
            return self.original_name
        if self.url:
            from urllib.parse import urlsplit

            return urlsplit(self.url).netloc.removeprefix("www.") or self.url
        return self.get_kind_display()


class MaterialPasscode(Row):
    """Q.12 (the program's lead, 2026-12-23): the events board stays open to
    everyone, but opening or downloading an output takes one shared password
    that she gives to whom it concerns. One row; only its hash is kept. The
    admin sets and changes it on the events page; a plain value written
    through the API is hashed on save. The committee, the admins and the
    institutions' program leaders, signed in, never need it."""

    CIRCLE = "private"  # access.PRIVATE: the admin's alone
    API_WRITE_ONLY = ("password_hash",)

    password_hash = models.CharField(max_length=200)
    set_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="a360_passcodes_set")

    def __str__(self):
        return f"material passcode, set {self.updated_at:%d.%m.%Y}" if self.updated_at else "material passcode"

    def save(self, *args, **kwargs):
        from django.contrib.auth.hashers import identify_hasher, make_password
        try:
            identify_hasher(self.password_hash)
        except ValueError:
            self.password_hash = make_password(self.password_hash)
        super().save(*args, **kwargs)

    def matches(self, raw):
        from django.contrib.auth.hashers import check_password
        return bool(raw) and check_password(raw, self.password_hash)

    @property
    def stamp(self):
        """What a visitor's session keeps once the password was right: a
        fingerprint of the current hash, so a new password closes every
        session opened with the old one."""
        import hashlib
        return hashlib.sha256(self.password_hash.encode()).hexdigest()[:24]

    @classmethod
    def current(cls):
        return cls.objects.order_by("-updated_at", "-pk").first()
