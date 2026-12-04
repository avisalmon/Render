# B.6.7 (Avi, 2026-12-03): how long an answer took, so "responsive" is a number.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("breakout", "0007_figure"),
    ]

    operations = [
        migrations.AddField(
            model_name="ideamessage",
            name="took_ms",
            field=models.PositiveIntegerField(
                default=0, help_text="an answer: from the question to the answer, milliseconds (B.6.7)"
            ),
        ),
    ]
