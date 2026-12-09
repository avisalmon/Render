"""Every active institution that ות״ת budgets takes part in Academia 360.

The program's lead said so at the meeting of 2026-12-08, and Avi ruled that
her word wins over our data (spec 7.3). The round-one import had marked six
budgeted institutions as not applied; they become taking part, with no
package yet. Institutions outside the budget, and inactive ones, are not
touched. Each change is logged. Idempotent: a second run changes nothing.
"""

from django.db import migrations

REASON = "The program's lead, meeting of 2026-12-08: every budgeted institution takes part (spec 7.3)"


def forward(apps, schema_editor):
    Program = apps.get_model("academia360", "Program")
    Institution = apps.get_model("academia360", "Institution")
    Participation = apps.get_model("academia360", "Participation")
    ChangeLog = apps.get_model("academia360", "ChangeLog")
    program = Program.objects.filter(slug="academia-360").first()
    if program is None:
        return
    for inst in Institution.objects.filter(active=True, budgeted_by_vatat=True):
        part = Participation.objects.filter(program=program, institution=inst).first()
        if part is None:
            part = Participation.objects.create(program=program, institution=inst, applied=True, status="invited")
            ChangeLog.objects.create(model="academia360.Participation", row_id=str(part.pk), field="",
                                     new="applied=True status=invited", actor_kind="import", reason=REASON)
            continue
        if part.applied:
            continue
        old = f"applied={part.applied} status={part.status}"
        part.applied = True
        if part.status == "did_not_apply":
            part.status = "invited"
        part.save(update_fields=["applied", "status"])
        ChangeLog.objects.create(model="academia360.Participation", row_id=str(part.pk), field="applied,status",
                                 old=old, new=f"applied=True status={part.status}", actor_kind="import", reason=REASON)


class Migration(migrations.Migration):

    dependencies = [("academia360", "0010_researcher_affiliation")]

    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
