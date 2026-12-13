"""Q.5 (2026-12-13), the program's lead by mail:

- the defense industries conference has no date yet, not even a month: it
  is marked `date_unknown` (shown as "not set yet", kept among the coming
  events, after the dated ones);
- a study day for the program's coordinators in the institutions, in person
  in Jerusalem, on 9 February. The mail says 2026, but it speaks of it as
  coming and 9.2.2026 has passed, so it is stored as 9.2.2027 until the lead
  confirms the year.

One-time and idempotent: the conference is found by its title and only
marked; the study day is added only when no event with its title and date
exists.
"""

from datetime import date

from django.db import migrations, models

CONFERENCE = "כנס תעשיות ביטחוניות"
STUDY_DAY = "יום עיון לממוני אקדמיה 360 במוסדות"
STUDY_DAY_ON = date(2027, 2, 9)


def seed(apps, schema_editor):
    ForumEvent = apps.get_model("academia360", "ForumEvent")
    Program = apps.get_model("academia360", "Program")
    ForumEvent.objects.filter(title=CONFERENCE).update(date_unknown=True, month_only=False)
    if not ForumEvent.objects.filter(title=STUDY_DAY, starts_on=STUDY_DAY_ON).exists():
        ForumEvent.objects.create(
            program=Program.objects.order_by("pk").first(), title=STUDY_DAY, kind="other",
            starts_on=STUDY_DAY_ON, place="ירושלים",
            description="יום עיון פרונטלי לממוני תכנית אקדמיה 360 במוסדות.",
            circle="public", published=True)


class Migration(migrations.Migration):

    dependencies = [
        ('academia360', '0014_seed_program_calendar'),
    ]

    operations = [
        migrations.AddField(
            model_name='forumevent',
            name='date_unknown',
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
