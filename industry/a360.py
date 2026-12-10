"""IN-11.1: Academia360 as a source, read through its API (data model rule
6). The PC's harvester reads Academia360's public routes once a day and
posts what it read here; this module lands it:

- each institution as an A360Institution (a copy for names and region);
- each study program as a ProgramMapping to its study field, keyed by the
  program's id (a mapping straight to a profession is industry's own and
  is never touched by a pull);
- each program's graduates in a year as an accepted finding of metric
  `graduates`, from one source of kind `academia360`, so the computation
  (compute._graduate_inflows) takes them like any other evidence.

A pull is idempotent: the same payload twice changes nothing.
"""

from django.db import transaction
from django.utils import timezone

from .models import (
    A360Institution,
    Finding,
    Level,
    MetricKind,
    ProgramMapping,
    Region,
    Source,
    StudyField,
)

REGIONS = {"jerusalem": "JER", "north": "NORTH", "haifa": "HAIFA", "center": "CENTER", "tel_aviv": "TA",
           "south": "SOUTH", "judea_samaria": "JS"}
LEVELS = {"undergrad": "bachelor", "masters": "master", "phd": "doctorate"}
ROUTES = ("institutions", "studyprograms", "studyprogramcounts", "academicyears")
SOURCE_TITLE = "Academia360: תוכניות לימוד ובוגרים"


def source():
    s, _ = Source.objects.get_or_create(
        kind="academia360", title=SOURCE_TITLE,
        defaults={"publisher": "Academia360", "tier": "B", "visibility": "members", "url": "/academia360/api/"})
    return s


def _by(model, key="code"):
    return {getattr(o, key): o for o in model.objects.all()}


@transaction.atomic
def land(payload, now=None):
    now = now or timezone.now()
    regions, levels, fields = _by(Region), _by(Level, "key"), _by(StudyField)
    out = {"institutions": 0, "programs": 0, "graduates": 0, "unchanged": 0, "skipped": 0}

    for i in payload.get("institutions") or []:
        A360Institution.objects.update_or_create(a360_id=str(i["id"]), defaults=dict(
            slug=i.get("slug") or "", name_he=i.get("name_he") or "", short_name_he=i.get("short_name_he") or "",
            name_en=i.get("name_en") or "", kind=i.get("kind") or "", city=i.get("city") or "",
            region=regions.get(REGIONS.get(i.get("region") or "")), active=bool(i.get("active", True)),
            pulled_at=now))
        out["institutions"] += 1

    programs = {}
    for p in payload.get("studyprograms") or []:
        field = fields.get(p.get("field") or "")
        programs[str(p["id"])] = (p, field)
        if field is None:
            out["skipped"] += 1
            continue
        ProgramMapping.objects.update_or_create(
            a360_program=str(p["id"]), profession=None,
            defaults=dict(a360_institution=str(p.get("institution") or ""), program_name=p.get("name") or "",
                          study_field=field, level=levels.get(LEVELS.get(p.get("level") or "")),
                          basis="field_matrix"))
        out["programs"] += 1

    years = {str(y["id"]): y.get("gregorian_to") for y in payload.get("academicyears") or []}
    metric = MetricKind.objects.get(key="graduates")
    src = source()
    for c in payload.get("studyprogramcounts") or []:
        grads, year = c.get("graduates"), years.get(str(c.get("academic_year")))
        prog = programs.get(str(c.get("study_program")))
        if grads is None or year is None or prog is None:
            out["skipped"] += 1
            continue
        p, field = prog
        keys = dict(metric=metric, source=src, a360_program=str(p["id"]), year_from=year)
        f = Finding.objects.filter(status=Finding.ACCEPTED, **keys).first()
        if f and f.value == grads:
            out["unchanged"] += 1
            continue
        if f:
            f.value = grads
            f.save(update_fields=["value"])
        else:
            Finding.objects.create(
                **keys, value=grads, year_to=year, study_field=field, a360_institution=str(p.get("institution") or ""),
                level=levels.get(LEVELS.get(p.get("level") or "")), status=Finding.ACCEPTED, actor_kind="import",
                locator=f"studyprogramcounts {c.get('id', '')}".strip(), preferred=True)
        out["graduates"] += 1
    return out
