"""Q.9 (2026-12-20), the program's lead by mail:

- a new event kind, "מפגש מקוון" (an online meeting of the program that is
  not one of the forum's own meetings);
- the meeting with the CBS and the meeting of the engineering-education
  forum (both seeded in 0014 as forum meetings) are online meetings, not
  meetings of the Academia 360 forum; they change kind only while they are
  still marked as forum meetings, so a kind the committee set by hand stays;
- the forum's first meeting, 5.5.2025, is added to the calendar, public,
  unless a forum event already sits on that day.

One-time and idempotent.
"""

from datetime import date

from django.db import migrations, models

NOT_FORUM = [
    ("מפגש עם הלשכה המרכזית לסטטיסטיקה: איסוף נתונים", date(2026, 2, 1)),
    ("פורום לחינוך מהנדסים: יישום אקדמיה 360 בתחום ההנדסה", date(2026, 5, 26)),
]
FIRST = "מפגש 1 של פורום אקדמיה 360"
FIRST_ON = date(2025, 5, 5)


def seed(apps, schema_editor):
    ForumEvent = apps.get_model("academia360", "ForumEvent")
    Program = apps.get_model("academia360", "Program")
    for title, day in NOT_FORUM:
        ForumEvent.objects.filter(title=title, starts_on=day, kind="forum").update(kind="online")
    taken = ForumEvent.objects.filter(starts_on=FIRST_ON).filter(
        models.Q(title=FIRST) | models.Q(kind="forum", title__contains="פורום")).exists()
    if not taken:
        ForumEvent.objects.create(
            program=Program.objects.order_by("pk").first(), title=FIRST, kind="forum",
            starts_on=FIRST_ON, circle="public", published=True)


class Migration(migrations.Migration):
    dependencies = [("academia360", "0016_launch_conference_intel_days")]

    operations = [
        migrations.AlterField(
            model_name="forumevent",
            name="kind",
            field=models.CharField(
                choices=[("forum", "מפגש פורום"), ("online", "מפגש מקוון"), ("conference", "כנס"),
                         ("committee", "ישיבת ועדה"), ("other", "אירוע")],
                default="forum", max_length=20),
        ),
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
