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
    KINDS = [(FORUM, "מפגש פורום"), (CONFERENCE, "כנס"), (COMMITTEE_SESSION, "ישיבת ועדה"), (OTHER, "אירוע")]

    program = models.ForeignKey(Program, null=True, blank=True, on_delete=models.SET_NULL, related_name="events")
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=KINDS, default=FORUM)
    starts_on = models.DateField()
    starts_time = models.TimeField(null=True, blank=True)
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
