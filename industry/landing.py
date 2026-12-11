"""The landing gate (spec 3.2 to 3.4): one batch format for every channel.

A batch is JSON: the task it answers, a note, the sources it cites (each
with a local `ref`), its findings, and the second reading's result. Each
row is checked; a row that fails does not land and comes back with its
reason; a second reading below the bar sends the whole batch back. What
lands is accepted, under the agent's name, and logged with the batch id so
`undo` can reverse exactly what it wrote."""

from statistics import median

from django.db import transaction
from django.utils import timezone

from . import changelog
from .models import (
    AiEffect,
    ChangeLog,
    EconomyNode,
    Finding,
    Level,
    MetricKind,
    PopulationGroup,
    Profession,
    Region,
    ResearchBatch,
    ResearchTask,
    ReviewItem,
    Source,
    StudyField,
)

SECOND_READING_BAR = 0.9   # spec 3.3: a batch whose sample fails goes back whole
OUTLIER_FACTOR = 3.0       # a value 3 times above or below what is known is a wild outlier
JUMP_PER_YEAR = 0.30       # a count or wage that moves more than this a year is checked by a person (PM-137)
JUMP_UNITS = {"people", "person-years", "positions", "ILS"}  # counts and wages, not shares or indices
SUBJECTS = {
    "profession": (Profession, "code"), "node": (EconomyNode, "code"), "level": (Level, "key"),
    "region": (Region, "code"), "study_field": (StudyField, "code"), "population_group": (PopulationGroup, "key"),
}
SUBJECT_KEYS = ["node", "profession", "level", "region", "study_field", "population_group"]


class Rejected(Exception):
    pass


def _source(spec, by, kind, batch_id, created):
    """Reuse a source with the same title and publisher; otherwise make it."""
    title = (spec.get("title") or "").strip()
    if not title:
        raise Rejected("source has no title")
    if not (spec.get("url") or spec.get("private_file")):
        raise Rejected("source has no link or file")
    found = Source.objects.filter(title=title, publisher=spec.get("publisher", "")).first()
    if found:
        return found
    src = Source.objects.create(
        kind=spec.get("kind") or "our_research", title=title, publisher=spec.get("publisher", ""),
        url=spec.get("url", ""), private_file=spec.get("private_file", ""), language=spec.get("language", ""),
        tier=spec.get("tier") or "C", published_on=spec.get("published_on") or None, notes=spec.get("notes", ""))
    changelog.record(src, "create", by, kind, batch=str(batch_id))
    created.append(src)
    return src


def _subject(spec):
    out = {}
    for key, (model, field) in SUBJECTS.items():
        code = spec.get(key)
        if code in (None, ""):
            continue
        obj = model.objects.filter(**{field: code}).first()
        if obj is None:
            raise Rejected(f"subject: no {key} with code {code}")
        out[key] = obj
    for key in ("a360_institution", "a360_program"):
        if spec.get(key):
            out[key] = str(spec[key])
    if not out:
        raise Rejected("subject: a finding must be about something")
    return out


OUR_KINDS = {"sub_sector", "program", "project", "phase", "activity"}   # below ISIC (IN-2.2)


def _node(spec, sources, by, kind, batch_id):
    """A node the harvest found below ISIC: a sub-sector, a national program,
    a project or its phase. Its parent must exist (ISIC or ours, or a node
    earlier in the same batch); it carries its source in its description.
    A code that exists already is left as it is (prod edits win)."""
    code = (spec.get("code") or "").strip()
    if not code:
        raise Rejected("node: no code")
    if EconomyNode.objects.filter(code=code).exists():
        return None
    if spec.get("kind") not in OUR_KINDS:
        raise Rejected(f"node {code}: kind must be one of {sorted(OUR_KINDS)}")
    parent = EconomyNode.objects.filter(code=spec.get("parent") or "").first()
    if parent is None:
        raise Rejected(f"node {code}: no parent with code {spec.get('parent')!r}")
    if not (spec.get("name_he") or spec.get("name_en")):
        raise Rejected(f"node {code}: no name")
    src = sources.get(spec.get("source"))
    if src is None:
        raise Rejected(f"node {code}: its source {spec.get('source')!r} is not in the batch")
    if not (spec.get("locator") or "").strip():
        raise Rejected(f"node {code}: say where in the source it is named")
    region = None
    if spec.get("region"):
        region = Region.objects.filter(code=spec["region"]).first()
        if region is None:
            raise Rejected(f"node {code}: no region with code {spec['region']}")
    years = []
    for k in ("start_year", "end_year"):
        v = spec.get(k)
        try:
            years.append(int(v) if v not in (None, "") else None)
        except (TypeError, ValueError):
            raise Rejected(f"node {code}: {k} is not a year")
    desc = (spec.get("description") or "").strip()
    line = f"מקור: {src.title}, {spec['locator'].strip()}"
    n = EconomyNode.objects.create(code=code[:40], parent=parent, origin=EconomyNode.OURS, kind=spec["kind"],
                                   name_he=(spec.get("name_he") or "")[:300], name_en=(spec.get("name_en") or "")[:300],
                                   description=f"{desc}\n{line}".strip(), region=region,
                                   start_year=years[0], end_year=years[1])
    changelog.record(n, "create", by, kind, reason=line[:300], batch=str(batch_id))
    return n


def _name(spec, sources, by, kind, batch_id):
    """A Hebrew name a source gives for a profession or a node (IN-1.13).
    Fills an empty name only: a name a person wrote is never replaced."""
    model = {"profession": Profession, "node": EconomyNode}.get(spec.get("tree"))
    if model is None:
        raise Rejected("name: tree must be profession or node")
    obj = model.objects.filter(code=spec.get("code") or "").first()
    if obj is None:
        raise Rejected(f"name: no {spec.get('tree')} with code {spec.get('code')!r}")
    he = (spec.get("name_he") or "").strip()
    if not he:
        raise Rejected(f"name {obj.code}: empty")
    if sources.get(spec.get("source")) is None or not (spec.get("locator") or "").strip():
        raise Rejected(f"name {obj.code}: needs its source in the batch and where in it")
    if obj.name_he:
        return False
    before = changelog.snapshot(obj)
    obj.name_he = he[:300]
    obj.save(update_fields=["name_he"])
    changelog.record(obj, "update", by, kind, before=before, batch=str(batch_id),
                     reason=f"{sources[spec['source']].title}, {spec['locator'].strip()}"[:300])
    return True


def _evidence(spec, by_index, what):
    """The finding (by its index in this batch's findings) or the judgement an input rests on."""
    if spec.get("finding") is not None:
        f = by_index.get(spec["finding"]) if isinstance(spec["finding"], int) else None
        if f is None:
            raise Rejected(f"{what}: finding {spec['finding']!r} did not land in this batch")
        return {"finding": f, "judgement": False, "assumption": (spec.get("assumption") or "")}
    if spec.get("judgement") and (spec.get("assumption") or "").strip():
        return {"finding": None, "judgement": True, "assumption": spec["assumption"].strip()}
    raise Rejected(f"{what}: rests on nothing (a finding of this batch, or a judgement with its assumption)")


def _model(spec, by_index, by, kind, batch_id):
    """A demand model the harvest drafted (IN-1.20): drivers by year and
    staffing rules or an occupation mix, every number resting on a finding
    of this batch or a judgement. It lands as a draft; the machine activates
    it at the next computation when its checks pass."""
    from .models import (
        DemandModel,
        DemandModelSource,
        DriverSeries,
        DriverValue,
        MixShare,
        StaffingRule,
    )
    node = EconomyNode.objects.filter(code=spec.get("node") or "").first()
    if node is None:
        raise Rejected(f"model: no node with code {spec.get('node')!r}")
    name = (spec.get("name") or "").strip()
    if not name:
        raise Rejected(f"model on {node.code}: no name")
    if DemandModel.objects.filter(node=node, name=name).exclude(status=DemandModel.RETIRED).exists():
        raise Rejected(f"model on {node.code}: {name!r} exists; a person decides whether to replace it")
    if spec.get("method") not in dict(DemandModel.METHODS):
        raise Rejected(f"model on {node.code}: method must be one of {sorted(dict(DemandModel.METHODS))}")
    role = spec.get("role") or DemandModel.PRIMARY
    if role not in dict(DemandModel.ROLES):
        raise Rejected(f"model on {node.code}: role must be primary, alternative or check")
    try:
        y0, y1 = int(spec["year_from"]), int(spec["year_to"])
    except (KeyError, TypeError, ValueError):
        raise Rejected(f"model on {node.code}: year_from and year_to are needed")
    if role == DemandModel.PRIMARY and DemandModel.objects.filter(
            role=DemandModel.PRIMARY, status=DemandModel.ACTIVE, node=node).exists():
        role = DemandModel.CHECK      # the node has its primary already: this one checks it
    m = DemandModel.objects.create(node=node, name=name[:200], method=spec["method"], role=role, year_from=y0,
                                   year_to=y1, drafted_by=kind, description=(spec.get("description") or "").strip())
    drivers = {}
    for d in spec.get("drivers") or []:
        key = (d.get("key") or "").strip()
        if not key or key in drivers:
            raise Rejected(f"model on {node.code}: a driver needs a key of its own")
        ds = DriverSeries.objects.create(model=m, key=key[:60], name=(d.get("name") or key)[:200],
                                         unit=(d.get("unit") or "")[:60])
        drivers[key] = ds
        for v in d.get("values") or []:
            try:
                year, value = int(v["year"]), float(v["value"])
            except (KeyError, TypeError, ValueError):
                raise Rejected(f"model on {node.code}: driver {key} has a value without a year or a number")
            DriverValue.objects.create(series=ds, year=year, month=v.get("month"), value=value,
                                       **_evidence(v, by_index, f"driver {key} {year}"))
    profs = {}

    def prof(code, what):
        if code in (None, ""):
            return None
        if code not in profs:
            profs[code] = Profession.objects.filter(code=code).first()
        if profs[code] is None:
            raise Rejected(f"model on {node.code}: {what}: no profession {code}")
        return profs[code]
    for r in spec.get("rules") or []:
        if r.get("driver") and r["driver"] not in drivers:
            raise Rejected(f"model on {node.code}: a rule names driver {r['driver']!r} that the model has not")
        try:
            ppu = float(r["people_per_unit"])
        except (KeyError, TypeError, ValueError):
            raise Rejected(f"model on {node.code}: a rule without people_per_unit")
        StaffingRule.objects.create(model=m, driver=drivers.get(r.get("driver")),
                                    driver_profession=prof(r.get("driver_profession"), "rule"),
                                    profession=prof(r.get("profession"), "rule"),
                                    level=Level.objects.filter(key=r.get("level") or "").first(),
                                    people_per_unit=ppu, shift_factor=float(r.get("shift_factor") or 1),
                                    cover_factor=float(r.get("cover_factor") or 1),
                                    **_evidence(r, by_index, f"rule {r.get('profession') or 'all'}"))
    for x in spec.get("mix") or []:
        try:
            share = float(x["share"])
        except (KeyError, TypeError, ValueError):
            raise Rejected(f"model on {node.code}: a mix share without a number")
        MixShare.objects.create(model=m, profession=prof(x.get("profession"), "mix"),
                                level=Level.objects.filter(key=x.get("level") or "").first(), share=share,
                                **_evidence(x, by_index, f"mix {x.get('profession')}"))
    for i in spec.get("takes") or []:
        f = by_index.get(i) if isinstance(i, int) else None
        if f is None:
            raise Rejected(f"model on {node.code}: takes finding {i!r} that did not land")
        DemandModelSource.objects.create(model=m, finding=f)
    changelog.record(m, "create", by, kind, batch=str(batch_id), reason="drafted by the harvest")
    return m


def _check_row(row, sources):
    metric = MetricKind.objects.filter(key=row.get("metric")).first()
    if metric is None:
        raise Rejected(f"metric: unknown kind {row.get('metric')!r}")
    if row.get("unit") and row["unit"] != metric.unit:
        raise Rejected(f"unit: {row['unit']!r} is not {metric.unit!r}")
    if row.get("year_from") in (None, ""):
        raise Rejected("year: every finding has a year")
    try:
        value = float(row["value"])
    except (KeyError, TypeError, ValueError):
        raise Rejected("value: not a number")
    judgement = bool(row.get("judgement"))
    src = None
    if judgement:
        if not (row.get("assumption") or "").strip():
            raise Rejected("judgement without its assumption")
    else:
        ref = row.get("source")
        src = sources.get(ref) if isinstance(ref, str) else Source.objects.filter(pk=ref).first() if ref else None
        if src is None:
            raise Rejected(f"source: {ref!r} is not in the batch")
        if not (row.get("locator") or "").strip():
            raise Rejected("page: say where in the source (page, table, slide)")
    return metric, value, src, judgement


def _is_duplicate(metric, value, src, subj, row):
    q = Finding.objects.filter(metric=metric, source=src, value=value, year_from=row.get("year_from"))
    for k in SUBJECT_KEYS:
        q = q.filter(**{k: subj.get(k)})
    return q.exclude(status=Finding.REJECTED).exists()


def _is_outlier(metric, value, subj, row):
    q = Finding.objects.filter(metric=metric, status=Finding.ACCEPTED, year_from=row.get("year_from"))
    for k in SUBJECT_KEYS:
        q = q.filter(**{k: subj.get(k)})
    known = [f.value for f in q[:50]]
    if len(known) < 1:
        return False
    m = median(known)
    if m == 0:
        return False
    ratio = value / m
    return ratio > OUTLIER_FACTOR or ratio < 1 / OUTLIER_FACTOR


def _jump(f, subj, earlier_only=False):
    """The year-over-year move against the nearest accepted year of the same
    subject and metric, per year; None when there is nothing to compare."""
    if f.judgement or f.metric.unit not in JUMP_UNITS or not f.year_from or not f.value:
        return None
    q = Finding.objects.filter(metric=f.metric, status=Finding.ACCEPTED).exclude(pk=f.pk).exclude(
        year_from=f.year_from).exclude(year_from__isnull=True).exclude(value=0)
    for k in SUBJECT_KEYS:
        q = q.filter(**{k: subj.get(k)})
    if earlier_only:
        q = q.filter(year_from__lt=f.year_from)
    other = min(q[:50], key=lambda o: abs(o.year_from - f.year_from), default=None)
    if other is None:
        return None
    years = abs(f.year_from - other.year_from)
    later, earlier = (f, other) if f.year_from > other.year_from else (other, f)
    if earlier.value <= 0 or later.value <= 0:
        return None
    per_year = (later.value / earlier.value) ** (1 / years) - 1
    return per_year, other


def _flag_jump(f, subj, batch, earlier_only=False):
    j = _jump(f, subj, earlier_only)
    if j is None or abs(j[0]) <= JUMP_PER_YEAR:
        return None
    per_year, other = j
    who = ", ".join(str(subj[k]) for k in SUBJECT_KEYS if subj.get(k))
    return ReviewItem.objects.create(
        kind="jump", finding=f, batch=batch, subject=f"{f.metric.key} {who}"[:300],
        note=(f"{f.value:,.0f} in {f.year_from} against {other.value:,.0f} in {other.year_from} "
              f"(source {other.source_id}): {per_year:+.0%} a year. The number is in use meanwhile; "
              f"check both sources (a reclassification, a sample too small, or a misread row)."))


def flag_old_jumps():
    """Check the accepted findings that came before the jump rule, once each."""
    seen = set(ReviewItem.objects.filter(kind="jump").values_list("finding_id", flat=True))
    n = 0
    for f in Finding.objects.filter(status=Finding.ACCEPTED, judgement=False).exclude(pk__in=seen).select_related(
            "metric").order_by("year_from"):
        subj = {k: getattr(f, k) for k in SUBJECT_KEYS if getattr(f, k + "_id", None)}
        if _flag_jump(f, subj, f.batch, earlier_only=True):  # each pair once, on its later year
            n += 1
    return n


def _check_ai(value, subj, row):
    """An AI effect (IN-1.14) becomes an input of the computation, so it is
    checked as one: about a profession, a percent of demand, a known mode."""
    if "profession" not in subj:
        raise Rejected("ai_effect: is about a profession")
    if not -100 <= value <= 200:
        raise Rejected("ai_effect: a percent change of demand, between -100 and 200")
    if (row.get("mode") or "mixed") not in {"augments", "automates", "mixed"}:
        raise Rejected("ai_effect: mode is augments, automates or mixed")


@transaction.atomic
def land(payload, by, kind=ChangeLog.AGENT):
    task = ResearchTask.objects.filter(pk=payload.get("task")).first() if payload.get("task") else None
    batch = ResearchBatch.objects.create(task=task, note=(payload.get("note") or "")[:5000],
                                         file=(payload.get("file") or "")[:500])
    result = {"batch": batch.pk, "landed": 0, "duplicates": 0, "rejected": [], "status": ""}

    rows = payload.get("findings") or []
    missing = [r for r in rows if isinstance(r, dict) and r.get("not_found")]
    if rows and len(missing) == len(rows) and not payload.get("not_found"):
        payload = dict(payload, not_found=True)  # every row says "not found": the batch says it
    if payload.get("not_found"):
        batch.status = ResearchBatch.LANDED
        batch.save()
        if task:
            task.status, task.note = ResearchTask.NOT_FOUND, batch.note
            task.save(update_fields=["status", "note"])
        result["status"] = "not_found"
        return result

    sr = payload.get("second_reading") or {}
    checked, passed = int(sr.get("checked") or 0), int(sr.get("passed") or 0)
    batch.second_reading_pass = (passed / checked) if checked else None
    if checked and passed / checked < SECOND_READING_BAR:
        batch.status = ResearchBatch.FAILED
        batch.check_results = f"second reading passed {passed} of {checked}"
        batch.save()
        result["status"] = "failed"
        return result

    created, sources = [], {}
    for spec in payload.get("sources") or []:
        try:
            sources[spec.get("ref")] = _source(spec, by, kind, batch.pk, created)
        except Rejected as exc:
            result["rejected"].append({"source": spec.get("ref"), "reason": str(exc)})

    for spec in payload.get("nodes") or []:
        try:
            if _node(spec if isinstance(spec, dict) else {}, sources, by, kind, batch.pk) is not None:
                result["nodes"] = result.get("nodes", 0) + 1
        except Rejected as exc:
            result["rejected"].append({"node": (spec or {}).get("code") if isinstance(spec, dict) else None,
                                       "reason": str(exc)})

    for spec in payload.get("names") or []:
        try:
            if _name(spec if isinstance(spec, dict) else {}, sources, by, kind, batch.pk):
                result["names"] = result.get("names", 0) + 1
        except Rejected as exc:
            result["rejected"].append({"node": (spec or {}).get("code") if isinstance(spec, dict) else None,
                                       "reason": str(exc)})

    by_index = {}
    for i, row in enumerate(payload.get("findings") or []):
        if isinstance(row, dict) and row.get("not_found"):
            result["not_found_rows"] = result.get("not_found_rows", 0) + 1  # an honest gap, not a bad row
            continue
        try:
            subj = _subject(row.get("subject") or {})
            metric, value, src, judgement = _check_row(row, sources)
            if _is_duplicate(metric, value, src, subj, row):
                result["duplicates"] += 1
                q = Finding.objects.filter(metric=metric, source=src, value=value, year_from=row.get("year_from"))
                for k in SUBJECT_KEYS:
                    q = q.filter(**{k: subj.get(k)})
                by_index[i] = q.exclude(status=Finding.REJECTED).first()
                continue
            if _is_outlier(metric, value, subj, row):
                raise Rejected("outlier: far from what accepted sources say; check it")
            if metric.key == "ai_effect":
                _check_ai(value, subj, row)
        except Rejected as exc:
            result["rejected"].append({"index": i, "reason": str(exc)})
            continue
        f = Finding.objects.create(
            source=src, metric=metric, value=value, low=row.get("low"), high=row.get("high"),
            year_from=row.get("year_from"), year_to=row.get("year_to"),
            scenario_label=(row.get("scenario") or "")[:200], locator=(row.get("locator") or "")[:300],
            quote=row.get("quote") or "", judgement=judgement, assumption=row.get("assumption") or "",
            status=Finding.ACCEPTED, batch=batch, recorded_by=by, actor_kind=kind, **subj)
        changelog.record(f, "create", by, kind, batch=str(batch.pk))
        by_index[i] = f
        if _flag_jump(f, subj, batch):
            result["jumps"] = result.get("jumps", 0) + 1
        if metric.key == "ai_effect":
            eff = AiEffect.objects.create(profession=subj["profession"], level=subj.get("level"), finding=f,
                                          year=row.get("year_to") or row["year_from"], effect=value,
                                          mode=row.get("mode") or "mixed", judgement=judgement,
                                          assumption=row.get("assumption") or "")
            changelog.record(eff, "create", by, kind, batch=str(batch.pk))
        result["landed"] += 1

    for spec in payload.get("models") or []:
        try:
            with transaction.atomic():
                m = _model(spec if isinstance(spec, dict) else {}, by_index, by, kind, batch.pk)
            result["models"] = result.get("models", 0) + 1
            result.setdefault("model_ids", []).append(m.pk)
        except Rejected as exc:
            result["rejected"].append({"node": (spec or {}).get("node") if isinstance(spec, dict) else None,
                                       "reason": str(exc)})

    batch.findings_count, batch.sources_count = result["landed"], len(created)
    batch.check_results = "; ".join(f"{r.get('index', r.get('source', r.get('node')))}: {r['reason']}" for r in result["rejected"])[:5000]
    batch.status = (ResearchBatch.LANDED if result["landed"] or result.get("nodes") or result.get("names") or result.get("models")
                    or not result["rejected"]
                    else ResearchBatch.FAILED)
    batch.landed_at = timezone.now() if batch.status == ResearchBatch.LANDED else None
    batch.save()
    if task and task.status in (ResearchTask.OPEN, ResearchTask.RUNNING):
        task.status = ResearchTask.RETURNED
        task.save(update_fields=["status"])
    if task:
        _close_not_found(task, [r for r in rows if isinstance(r, dict) and r.get("not_found")])
    result["status"] = batch.status
    return result


def _close_not_found(task, missing):
    """A row that says "not found" closes its own cell, even in a batch that
    found other things, so the cell is not researched again (PM-137). It is
    recorded as a not-found task of its own, the way a whole batch is."""
    keys = {(r.get("metric"), (r.get("subject") or {}).get("profession"), (r.get("subject") or {}).get("node"),
             (r.get("subject") or {}).get("study_field")) for r in missing}
    cells = [c for c in task.cells.select_related("metric", "profession", "node", "study_field")
             if (c.metric.key, getattr(c.profession, "code", None), getattr(c.node, "code", None),
                 getattr(c.study_field, "code", None)) in keys]
    if not cells:
        return None
    notes = "; ".join(sorted({(r.get("note") or "")[:300] for r in missing if r.get("note")}))[:5000]
    nf = ResearchTask.objects.create(question=f"not found, from task {task.pk}", status=ResearchTask.NOT_FOUND,
                                     channel=task.channel, wave=task.wave, note=notes)
    nf.cells.set(cells)
    return nf


@transaction.atomic
def undo(batch, by, kind=ChangeLog.AGENT):
    """Reverse exactly what the batch wrote: its findings, and the sources it
    made that nothing else now cites."""
    n = 0
    for eff in AiEffect.objects.filter(finding__batch=batch):
        changelog.record(eff, "delete", by, kind, before=changelog.snapshot(eff), batch=str(batch.pk), reason="undo")
        eff.delete()
    for f in list(batch.findings.all()):
        before = changelog.snapshot(f)
        changelog.record(f, "delete", by, kind, before=before, batch=str(batch.pk), reason="undo")
        f.delete()
        n += 1
    made = ChangeLog.objects.filter(model="Source", action="create", batch=str(batch.pk)).values_list("row", flat=True)
    for src in Source.objects.filter(pk__in=[int(x) for x in made]):
        if not src.findings.exists():
            changelog.record(src, "delete", by, kind, before=changelog.snapshot(src), batch=str(batch.pk), reason="undo")
            src.delete()
    batch.status = ResearchBatch.UNDONE
    batch.save(update_fields=["status"])
    return n
