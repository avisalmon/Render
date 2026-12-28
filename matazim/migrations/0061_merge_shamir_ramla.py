"""SPR-M.107, REQ-M.248: "עתיד שמיר רמלה" is one school, once.

Lital, 2026-12-28: "שמיר רמלה ויצחק שמיר זה אותו בית ספר מבקשות שתכניס אותם
לקטגוריה אחת של עתיד שמיר רמלה. תכניס את כולם אנחנו רוצות לאחד."

The list had "עתיד יצחק שמיר" and classes were typed "שמיר רמלה", which share
only one word, so SPR-M.106 could not join them. This, once:

1. the school on the list whose name has שמיר becomes "עתיד שמיר רמלה" (if
   that name is already on the list, everybody who chose one of the other שמיר
   schools is moved to it, and the other rows leave the list);
2. each old name is kept as a `SchoolAlias`, so a class typed with it later is
   written with the new name;
3. every class whose school matches it is rewritten to the new name.

People and classes are moved, never removed. Running it twice changes nothing.
"""

from django.db import migrations

TARGET = "עתיד שמיר רמלה"
KEY = "שמיר"


def forwards(apps, schema_editor):
    from matazim.school_match import canonical, tidy, words

    School = apps.get_model("matazim", "School")
    SchoolAlias = apps.get_model("matazim", "SchoolAlias")
    MemberProfile = apps.get_model("matazim", "MemberProfile")
    Graduate = apps.get_model("matazim", "Graduate")
    StudyClass = apps.get_model("matazim", "StudyClass")

    old = [s for s in School.objects.order_by("created_at", "pk")
           if KEY in words(s.name) and tidy(s.name) != TARGET]
    target = School.objects.filter(name=TARGET).first()
    old_names = [s.name for s in old]
    if target is None:
        if not old:
            return
        target = old.pop(0)
        target.name = TARGET
        target.is_active = True
        target.save(update_fields=["name", "is_active"])
    for school in old:
        MemberProfile.objects.filter(school=school).update(school=target)
        Graduate.objects.filter(school=school).update(school=target)
        school.delete()
    for name in old_names + ["יצחק שמיר", "שמיר רמלה"]:
        if tidy(name) != TARGET:
            SchoolAlias.objects.get_or_create(name=tidy(name), defaults={"school": target})

    schools = list(School.objects.values_list("name", flat=True))
    aliases = dict(SchoolAlias.objects.values_list("name", "school__name"))
    for klass in StudyClass.objects.exclude(school_name=""):
        name = canonical(klass.school_name, schools, aliases)
        if name != klass.school_name:
            StudyClass.objects.filter(pk=klass.pk).update(school_name=name)


class Migration(migrations.Migration):

    dependencies = [
        ("matazim", "0060_school_alias"),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
