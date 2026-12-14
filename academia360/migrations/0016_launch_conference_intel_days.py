"""Q.7 (2026-12-14), the program's lead by mail, with the invitations:

- the program's launch conference for the institutions ("כנס מתעניינים"),
  8.10.2024, at the Wix campus by Glilot junction, is added to the calendar,
  public, with its programme in short (no speakers' names);
- the two Intel study days of January 2026 get a short public description
  from their invitations (the fields of study and who sat on the panel),
  only where the description is still empty, so nothing the committee wrote
  by hand is overwritten.

One-time and idempotent: the conference is added only when no event with its
title and date exists; a description is written only into an empty one.
The invitations themselves are files, and stay out of the repo.
"""

from datetime import date

from django.db import migrations

LAUNCH = "כנס מתעניינים: השקת תכנית אקדמיה 360"
LAUNCH_ON = date(2024, 10, 8)
LAUNCH_PLACE = "קמפוס Wix, צומת גלילות"
LAUNCH_TEXT = (
    "כנס ההשקה של התכנית למוסדות, בשיתוף פורום חברות הצמיחה.\n\n"
    "בתכנית: דברי פתיחה של יו״ר ועדת המעקב; שותפות אקדמיה ותעשייה: אשכול אקדמי בניהול מוצר; "
    "התנעת תכנית LEAD באוניברסיטת תל אביב; תכניות הכשרת הון אנושי מותאמות לתעשייה (רשות החדשנות); "
    "סדנה לבניית תו תקן; שאלות ותשובות."
)

INTEL_DAY = "יום עיון: מיהו המהנדס של היום?"
INTEL_TEXTS = {
    date(2026, 1, 5): (
        "האקדמיה פוגשת את המעסיקים של בוגריה: מפגש בין ראשי תכניות לימוד ובכירים מהתעשייה. "
        "תחומים: הנדסת חשמל, הנדסת מחשבים, מדעי המחשב ומדעי הנתונים. "
        "בפאנל: Google, GE HealthCare ואינטל."
    ),
    date(2026, 1, 13): (
        "האקדמיה פוגשת את המעסיקים של בוגריה: מפגש בין ראשי תכניות לימוד ובכירים מהתעשייה. "
        "תחומים: הנדסת חומרים, הנדסה מכנית, הנדסה כימית, הנדסת תעשייה וניהול ומדעים מדויקים. "
        "בפאנל: KLA, Applied Materials ואינטל, ולאחריו סיור במעבדת ניתוח הכשלים ותצפית לחדר הנקי."
    ),
}


def seed(apps, schema_editor):
    ForumEvent = apps.get_model("academia360", "ForumEvent")
    Program = apps.get_model("academia360", "Program")
    if not ForumEvent.objects.filter(title=LAUNCH, starts_on=LAUNCH_ON).exists():
        ForumEvent.objects.create(
            program=Program.objects.order_by("pk").first(), title=LAUNCH, kind="conference",
            starts_on=LAUNCH_ON, place=LAUNCH_PLACE, description=LAUNCH_TEXT,
            circle="public", published=True)
    for day, text in INTEL_TEXTS.items():
        ForumEvent.objects.filter(title=INTEL_DAY, starts_on=day, description="").update(description=text)


class Migration(migrations.Migration):
    dependencies = [("academia360", "0015_event_date_unknown_study_day")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
