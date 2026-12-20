"""Q.10 (2026-12-20), the program's lead by mail: a new event kind,
"אבן דרך" (a milestone of the program). Only the choices change; no row moves.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("academia360", "0017_online_meeting_first_forum")]

    operations = [
        migrations.AlterField(
            model_name="forumevent",
            name="kind",
            field=models.CharField(
                choices=[("forum", "מפגש פורום"), ("online", "מפגש מקוון"), ("conference", "כנס"),
                         ("committee", "ישיבת ועדה"), ("milestone", "אבן דרך"), ("other", "אירוע")],
                default="forum", max_length=20),
        ),
    ]
