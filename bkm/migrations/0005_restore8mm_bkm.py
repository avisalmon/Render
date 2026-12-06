"""Restore8mmBKM on the wall, 2026-12-05 (Avi: "add it to the bkm app").

Added once, the way the others were; `seed_bkm` attaches
bkm/seed_assets/restore-8mm.jpg (a dinner table of a real reel, before and after)
on the same deploy. If he has already added it through the form, nothing
happens.
"""

from django.db import migrations
from django.db.models import Max


def add(apps, schema_editor):
    Bkm = apps.get_model("bkm", "Bkm")
    if Bkm.objects.filter(repo_url__icontains="Restore8mmBKM").exists():
        return
    top = Bkm.objects.aggregate(m=Max("position"))["m"] or 0
    Bkm.objects.get_or_create(slug="restore-8mm", defaults={
        "name": "Restore8mmBKM",
        "tagline": "Restore your scanned 8mm family films with AI on your own NVIDIA PC: steady, clean, natural color, smooth motion.",
        "repo_url": "https://github.com/avisalmon/Restore8mmBKM",
        "page_url": "https://avisalmon.github.io/Restore8mmBKM/",
        "position": top + 10,
    })


class Migration(migrations.Migration):
    dependencies = [("bkm", "0004_fusion360_bkm")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
