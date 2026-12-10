"""Wave 0: import the catalogues once (spec 3.4, data model section 11).

Creates only what is missing, by code or key. A row that exists is left
alone, whatever its fields say now, so an edit made in the app survives
every later run."""

import csv
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from industry import catalogues as C
from industry import harvest
from industry.models import (
    ChangeLog,
    EconomyNode,
    Level,
    MetricKind,
    PopulationGroup,
    Profession,
    Region,
    StudyField,
    Wave,
)

DATA = Path(__file__).resolve().parents[2] / "seed_data"


def _isco_rows():
    with open(DATA / "isco08.csv", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def _isic_rows():
    """Sections are letters; divisions two digits under the last section;
    groups and classes under their code's prefix."""
    with open(DATA / "isic_rev4.csv", encoding="utf-8") as f:
        section = None
        for r in csv.DictReader(f):
            code, name = r["Code"].strip(), r["Description"].strip()
            if code.isalpha():
                section = code
                yield code, name, None, "section"
            elif len(code) == 2:
                yield code, name, section, "division"
            elif len(code) == 3:
                yield code, name, code[:2], "group"
            else:
                yield code, name, code[:3], "class"


class Command(BaseCommand):
    help = "Import the wave 0 catalogues once; never touches a row that exists."

    def handle(self, *args, **opts):
        made = {}
        with transaction.atomic():
            made["levels"] = self._simple(Level, "key", [dict(key=k, name_he=h, name_en=e, order=o) for k, h, e, o in C.LEVELS])
            made["regions"] = self._simple(Region, "code", [dict(code=c, name_he=h, name_en=e) for c, h, e in C.REGIONS])
            made["study fields"] = self._simple(StudyField, "code", [dict(code=c, name_he=h, name_en=e) for c, h, e in C.STUDY_FIELDS])
            made["metric kinds"] = self._simple(MetricKind, "key", [dict(key=k, name_he=h, name_en=e, unit=u, applies_to=a) for k, h, e, u, a in C.METRIC_KINDS])
            made["population groups"] = self._simple(PopulationGroup, "key", [dict(key=k, name_he=h, name_en=e) for k, h, e in C.POPULATION_GROUPS])
            made["professions"] = self._tree(Profession, (
                (r["code"], r["title_en"], r["code"][:-1] or None, {"description": r["definition"], "origin": Profession.ISCO})
                for r in _isco_rows()))
            made["economy nodes"] = self._tree(EconomyNode, (
                (code, name, parent, {"kind": kind, "origin": EconomyNode.ISIC}) for code, name, parent, kind in _isic_rows()))
            made["waves"] = self._waves()
            made["cells"] = sum(harvest.generate_cells(w) for w in Wave.objects.filter(status=Wave.RUNNING))
        for k, v in made.items():
            self.stdout.write(f"{k}: {v} new")

    def _waves(self):
        """The harvest plan, once by its order (a wave renamed in the app is not
        made again); the first wave starts running only when no wave has
        started yet, and nothing existing is touched."""
        have = set(Wave.objects.values_list("order", flat=True))
        first = not Wave.objects.exclude(status=Wave.PLANNED).filter(standing=False).exists()
        plan_start = min(w["order"] for w in C.WAVES if not w.get("standing"))
        n = 0
        for spec in C.WAVES:
            if spec["order"] in have:
                continue
            spec = dict(spec)
            metrics = MetricKind.objects.filter(key__in=spec.pop("metrics"))
            status = (Wave.RUNNING if spec.get("standing") or (first and spec["order"] == plan_start)
                      else Wave.PLANNED)
            w = Wave.objects.create(status=status, **spec)
            w.metrics.set(metrics)
            n += 1
        return n

    def _simple(self, model, key, rows):
        have = set(model.objects.values_list(key, flat=True))
        new = [model(**r) for r in rows if r[key] not in have]
        model.objects.bulk_create(new)
        return len(new)

    def _tree(self, model, rows):
        by_code = {n.code: n for n in model.objects.all()}
        n = 0
        for code, name_en, parent_code, extra in rows:
            if code in by_code:
                continue
            parent = by_code.get(parent_code) if parent_code else None
            node = model(code=code, name_en=name_en, parent=parent, **extra)
            node.save()
            by_code[code] = node
            n += 1
        if n:
            ChangeLog.objects.create(model=model.__name__, row="*", action="create", actor_kind=ChangeLog.IMPORT,
                                     new=f"{n} rows from the wave 0 import")
        return n
