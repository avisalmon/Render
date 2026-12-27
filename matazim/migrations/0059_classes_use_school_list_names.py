"""SPR-M.106, REQ-M.247: a class's school written with the list's name, once.

Lital, 2026-12-27: "יש כפילות לבתי ספר". The classes written before
`StudyClass.save` matched names to the school list keep the name the leader
typed; this rewrites each one that matches exactly one school on the list. A
name that matches nothing, or more than one school, is left as it is. Only
`school_name` changes; no row is added or removed.
"""

from django.db import migrations


def forwards(apps, schema_editor):
    from matazim.school_match import canonical

    School = apps.get_model("matazim", "School")
    StudyClass = apps.get_model("matazim", "StudyClass")
    schools = list(School.objects.values_list("name", flat=True))
    for klass in StudyClass.objects.exclude(school_name=""):
        name = canonical(klass.school_name, schools)
        if name != klass.school_name:
            StudyClass.objects.filter(pk=klass.pk).update(school_name=name)


class Migration(migrations.Migration):

    dependencies = [
        ("matazim", "0058_activity_event"),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
