"""SPR-M.108, REQ-M.249 and REQ-M.250 - two of Lital's requests of 2026-12-28, once.

1. "תגדיר הדרכות טינקרקאד מחודש ינואר פברואר לא מדצמבר - פברואר": the schedule row
   of the Tinkercad הדרכות (seeded by 0040 as "דצמבר-פברואר" from 18.12.2026) now
   reads "ינואר-פברואר 2027" from 1.1.2027. Only a row that still has exactly the
   seeded wording and date is changed: a row a program manager edited is never
   touched (the rule of 0048).
2. "תוכל לעלות בבקשה לכיתה י את המערך הדרכה, הנחיות למטץ": the two documents she
   sent (static files, `static/matazim/docs/`) go on the graduates' shelf
   "איך מעבירים שיעור", for everybody. Added only if no row has the title; the
   team edits or removes them on `/matazim/staff/graduates/` like any other row.
"""

import datetime

from django.db import migrations

OLD_WHEN, OLD_START = "דצמבר-פברואר", datetime.date(2026, 12, 18)
NEW_WHEN, NEW_START = "ינואר-פברואר 2027", datetime.date(2027, 1, 1)

DOCS = [
    ("הנחיות למטצ: ממטצ למדריך מוביל",
     "הדף המלווה לתלמידי כיתה י׳: בניית התכנית השנתית, צוותי הדרכה, הצגת התכנית, "
     "פגישה עם הנהלת בית הספר, הכנת מערכי הדרכה ותיעוד.",
     "/static/matazim/docs/grade10-guide.pdf"),
    ("תבנית מערך הדרכה",
     "תבנית להכנת מערך הדרכה של 45 דקות: מטרות, עזרים, מהלך ההדרכה, התוצר המצופה "
     "וחלוקת תפקידים.",
     "/static/matazim/docs/lesson-plan-template.pdf"),
]


def forwards(apps, schema_editor):
    ProgramMilestone = apps.get_model("matazim", "ProgramMilestone")
    GraduateResource = apps.get_model("matazim", "GraduateResource")

    ProgramMilestone.objects.filter(when_text=OLD_WHEN, starts_on=OLD_START).update(
        when_text=NEW_WHEN, starts_on=NEW_START,
    )
    for title, about, link in DOCS:
        if not GraduateResource.objects.filter(title=title).exists():
            GraduateResource.objects.create(
                institution=None, section="teaching", title=title, about=about, link=link,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("matazim", "0062_submission_task_key"),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
