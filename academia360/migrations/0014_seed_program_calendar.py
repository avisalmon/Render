"""Q.4 (2026-12-13): the program's calendar of events and milestones for
תשפ״ו and תשפ״ז, as the program's lead sent it ("לוח אירועים וציוני דרך").

One-time and idempotent: a row is added only when no event with the same
title and date exists, so a second run, or a row the committee already added
by hand under the same title, changes nothing. Shown to everyone (the
calendar is a public overview); the committee can narrow any row on its page.
Dates the calendar gives by month only are stored as the first of the month
with `month_only`. The meeting with the CBS sits under February in the
calendar while its box says 26.5.2026, the same as the next box; it is stored
as February 2026, month only, until the lead confirms the day.
"""

from datetime import date

from django.db import migrations

ONLINE = "מקוון"

ROWS = [
    # (title, kind, date, month_only, place, description)
    ("כנס אימפקט: אקדמיה, חברה וקהילה", "conference", date(2025, 11, 4), False, "", ""),
    ("מפגש 2 של פורום אקדמיה 360", "forum", date(2025, 11, 17), False, ONLINE,
     "הציגו: אוניברסיטת בן־גוריון בנגב ואפקה, המכללה האקדמית להנדסה בתל אביב."),
    ("יום עיון: מיהו המהנדס של היום?", "other", date(2026, 1, 5), False, "אינטל, חיפה", ""),
    ("יום עיון: מיהו המהנדס של היום?", "other", date(2026, 1, 13), False, "אינטל, קריית גת", ""),
    ("מפגש עם הלשכה המרכזית לסטטיסטיקה: איסוף נתונים", "forum", date(2026, 2, 1), True, ONLINE,
     "הציגו: האוניברסיטה העברית, אוניברסיטת בן־גוריון בנגב, תל־חי והמכללה האקדמית צפת."),
    ("פורום לחינוך מהנדסים: יישום אקדמיה 360 בתחום ההנדסה", "forum", date(2026, 5, 26), False, ONLINE,
     "הציגו: אוניברסיטת תל אביב, אוניברסיטת בן־גוריון בנגב, שנקר ובראודה."),
    ("עיר הנחלים: כנס אקדמיה, חברה וקהילה", "conference", date(2026, 6, 4), False, "תל־חי",
     "כנס אקדמיה, חברה וקהילה של אוניברסיטת תל־חי שבגליל."),
    ("הגשת הדוח הראשון לתכנית אקדמיה 360", "other", date(2026, 9, 10), False, "", ""),
    ("מפגש 3 של פורום אקדמיה 360", "forum", date(2026, 10, 18), False, ONLINE,
     "מציגים: אוניברסיטת חיפה, אוניברסיטת תל אביב, המכללה האקדמית צפת ושנקר."),
    ("מפגש 4 של פורום אקדמיה 360", "forum", date(2026, 11, 16), False, ONLINE,
     "מציגים: לוינסקי־וינגייט, בראודה, המכללה האקדמית כנרת ומכון טכנולוגי חולון."),
    ("תחילת סבב הביקורים של ועדת המעקב במוסדות", "committee", date(2027, 1, 1), True, "", ""),
    ("כנס תעשיות ביטחוניות", "conference", date(2027, 1, 1), True, "",
     "בשיתוף פעולה עם התעשייה האווירית."),
    ("מפגש 5 של פורום אקדמיה 360", "forum", date(2027, 2, 1), True, ONLINE, ""),
    ("מפגש 6 של פורום אקדמיה 360", "forum", date(2027, 4, 1), True, ONLINE, ""),
]


def seed(apps, schema_editor):
    ForumEvent = apps.get_model("academia360", "ForumEvent")
    Program = apps.get_model("academia360", "Program")
    program = Program.objects.order_by("pk").first()
    for title, kind, day, month_only, place, description in ROWS:
        if ForumEvent.objects.filter(title=title, starts_on=day).exists():
            continue
        ForumEvent.objects.create(program=program, title=title, kind=kind, starts_on=day, month_only=month_only,
                                  place=place, description=description, circle="public", published=True)


class Migration(migrations.Migration):
    dependencies = [("academia360", "0013_follow_up_members_month_only")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
