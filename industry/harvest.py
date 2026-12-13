"""The website's side of the harvest (spec chapter 4): cells generated from
the waves, their states computed from the findings, progress snapshots,
the next cells for the PC to work on, and the PC's heartbeat and token
samples. Nothing here costs tokens."""

from datetime import datetime, timedelta
from statistics import median

from django.db import transaction
from django.utils import timezone

from .models import (
    Cell,
    EconomyNode,
    Finding,
    HarvestBudget,
    HarvestRun,
    Heartbeat,
    Profession,
    ResearchTask,
    ReviewItem,
    StudyField,
    UsageSample,
    Wave,
    WaveSnapshot,
)

TOLERANCE = 0.15  # data model section 12: sources agree within 15 percent

# Avi 2026-12-11 (PM-137): the night (23:00-09:00, he sleeps) may use all the
# plan allows: no harvester cap of its own, Claude's 5-hour limit is the one
# that stops it (the harvester waits for the reset and goes on; a night is two
# 5-hour windows). The day runs beside him, moderately: one agent, a gate of
# 300k an hour, 3M a day. One weekly ceiling for the harvester as a whole.
DEFAULT_BUDGETS = [
    dict(window="night", start_hour=23, end_hour=9, cap_per_hour=50_000_000, cap_per_window=100_000_000,
         agents_at_once=2, weekly_share=0.6, quiet_minutes=0),
    dict(window="day", start_hour=9, end_hour=23, cap_per_hour=300_000, cap_per_window=3_000_000,
         agents_at_once=1, weekly_share=0.6, quiet_minutes=0),
]


def budgets():
    for b in DEFAULT_BUDGETS:
        HarvestBudget.objects.get_or_create(window=b["window"], defaults=b)
    return list(HarvestBudget.objects.order_by("-start_hour"))


def _high_exposure():
    """Professions whose newest accepted AI exposure is at or above the
    threshold: the subjects of the standing AI wave (IN-1.14)."""
    from .models import ComputeSettings
    bar = ComputeSettings.get().high_exposure
    newest = {}
    for pid, year, value in (Finding.objects.filter(metric__key="ai_exposure", status=Finding.ACCEPTED,
                                                    profession__isnull=False)
                             .values_list("profession_id", "year_from", "value")):
        if pid not in newest or (year or 0) >= newest[pid][0]:
            newest[pid] = (year or 0, value)
    return Profession.objects.filter(pk__in=[p for p, (_, v) in newest.items() if v >= bar])


def _subjects(wave):
    if wave.subject_filter == "high_ai_exposure":
        return [("profession", p) for p in _high_exposure()]
    if wave.subject_kind == "study_field":
        return [("study_field", s) for s in StudyField.objects.all()]
    model = Profession if wave.subject_kind == "profession" else EconomyNode
    if wave.subject_filter == "whole_and_parts":
        root = EconomyNode.objects.filter(code=wave.subject_root).first()
        if not root:
            return []
        parts = [n for n in EconomyNode.objects.filter(kind="sub_sector") if n.is_within(root)]
        return [("node", n) for n in [root] + sorted(parts, key=lambda n: n.code)]
    qs = model.objects.all()
    if wave.subject_depth is not None:
        qs = qs.filter(depth=wave.subject_depth)
    nodes = list(qs)
    if wave.subject_root:
        root = model.objects.filter(code=wave.subject_root).first()
        nodes = [n for n in nodes if root and n.is_within(root)]
    key = "profession" if model is Profession else "node"
    return [(key, n) for n in nodes]


@transaction.atomic
def generate_cells(wave):
    subjects = _subjects(wave)
    if not wave.standing:
        # A wave whose subjects were changed by hand (the education pilot, 2026-12-13: ISIC classes the
        # bureau does not publish) drops the cells it no longer asks; their tasks and findings stay.
        keep = {(k, s.pk) for k, s in subjects}
        metrics = set(wave.metrics.values_list("pk", flat=True))
        stale = [c.pk for c in Cell.objects.filter(wave=wave)
                 if c.metric_id not in metrics or not any(
                     (k, getattr(c, f"{k}_id")) in keep for k in ("profession", "node", "study_field"))]
        Cell.objects.filter(pk__in=stale).delete()
    have = set(Cell.objects.filter(wave=wave).values_list("metric_id", "profession_id", "node_id", "study_field_id"))
    new = []
    for metric in wave.metrics.all():
        for key, subj in subjects:
            ident = (metric.pk, subj.pk if key == "profession" else None, subj.pk if key == "node" else None,
                     subj.pk if key == "study_field" else None)
            if ident in have:
                continue
            new.append(Cell(wave=wave, metric=metric, year_from=wave.year_from, year_to=wave.year_to, **{key: subj}))
    Cell.objects.bulk_create(new, batch_size=500)
    return len(new)


def _findings_for(cell):
    q = Finding.objects.filter(metric=cell.metric, status=Finding.ACCEPTED,
                               profession=cell.profession, node=cell.node, study_field=cell.study_field)
    if cell.year_from:
        q = q.filter(year_from__gte=cell.year_from)
    if cell.year_to:
        q = q.filter(year_from__lte=cell.year_to)
    return list(q.select_related("source"))


def _model_state(cell):
    """A demand-model cell (IN-1.20): confirmed once the node has an active
    model, one source while it has a draft, else empty or not found."""
    from .models import DemandModel
    ms = list(DemandModel.objects.filter(node=cell.node).exclude(status=DemandModel.RETIRED))
    if any(m.status == DemandModel.ACTIVE for m in ms):
        return Cell.CONFIRMED, cell.year_to, ""
    if ms:
        return Cell.ONE_SOURCE, cell.year_to, ""
    nf = cell.tasks.filter(status=ResearchTask.NOT_FOUND).exists() if cell.pk else False
    return (Cell.NOT_FOUND if nf else Cell.EMPTY), None, ""


def state_of(cell):
    if cell.metric.key == "demand_model":
        return _model_state(cell)
    fs = _findings_for(cell)
    if not fs:
        nf = cell.tasks.filter(status=ResearchTask.NOT_FOUND).exists() if cell.pk else False
        return (Cell.NOT_FOUND if nf else Cell.EMPTY), None, ""
    newest = max((f.year_from or 0) for f in fs) or None
    sourced = [f for f in fs if not f.judgement and f.source_id]
    tiers = sorted({f.source.tier for f in sourced})
    best = tiers[0] if tiers else ""
    if not sourced:
        return Cell.JUDGEMENT, newest, best
    latest = [f for f in sourced if (f.year_from or 0) == newest] or sourced
    values = [f.value for f in latest]
    lo, hi = min(values), max(values)
    agree = hi == 0 or (hi - lo) / max(abs(hi), 1e-9) <= TOLERANCE
    if not agree and not any(f.preferred for f in latest):
        return Cell.DISPUTED, newest, best
    if best == "A" or len({f.source_id for f in latest}) >= 2 and agree:
        return Cell.CONFIRMED, newest, best
    return Cell.ONE_SOURCE, newest, best


def refresh(waves=None, today=None):
    """Recompute every cell's state, snapshot each wave for today, close a
    wave whose exit criterion is met and start the next planned one."""
    now = timezone.now()
    today = today or timezone.localdate()
    waves = list(waves or Wave.objects.exclude(status=Wave.PLANNED))
    for wave in waves:
        generate_cells(wave)
        counts = {s: 0 for s, _ in Cell.STATES}
        changed = []
        for cell in wave.cells.all():
            st, newest, best = state_of(cell)
            counts[st] += 1
            if (cell.state, cell.newest_year, cell.best_tier) != (st, newest, best):
                cell.state, cell.newest_year, cell.best_tier, cell.refreshed_at = st, newest, best, now
                changed.append(cell)
        Cell.objects.bulk_update(changed, ["state", "newest_year", "best_tier", "refreshed_at"], batch_size=500)
        total = sum(counts.values()) or 1
        met = (counts[Cell.ONE_SOURCE] + counts[Cell.CONFIRMED]) / total >= wave.exit_share
        WaveSnapshot.objects.update_or_create(wave=wave, date=today, defaults={**counts, "exit_met": met})
        if met and wave.status == Wave.RUNNING and not wave.standing:
            wave.status, wave.completed_at = Wave.COMPLETE, now
            wave.save(update_fields=["status", "completed_at"])
            nxt = Wave.objects.filter(status=Wave.PLANNED, order__gt=wave.order).order_by("order").first()
            if nxt:
                nxt.status = Wave.RUNNING
                nxt.save(update_fields=["status"])
                generate_cells(nxt)


def refresh_cells(cells):
    """Recompute the state of these cells only: what a landing touched, so the
    next pick does not take a cell that was just answered."""
    now, changed = timezone.now(), []
    for cell in cells:
        st, newest, best = state_of(cell)
        if (cell.state, cell.newest_year, cell.best_tier) != (st, newest, best):
            cell.state, cell.newest_year, cell.best_tier, cell.refreshed_at = st, newest, best, now
            changed.append(cell)
    Cell.objects.bulk_update(changed, ["state", "newest_year", "best_tier", "refreshed_at"])
    return len(changed)


def cells_named(findings):
    """The cells of running waves that a batch's rows speak about (metric and
    subject: profession, node or study field), beyond its own task: one table
    answers many cells. Node and study-field subjects too since IN-1.23."""
    keys = ("profession", "node", "study_field")
    rows = set()
    for r in findings or []:
        subj = (r.get("subject") or {}) if isinstance(r, dict) else {}
        named = tuple(subj.get(k) or None for k in keys)
        if any(named):
            rows.add((r.get("metric"),) + named)
    if not rows:
        return []
    qs = (Cell.objects.filter(wave__status=Wave.RUNNING, metric__key__in={r[0] for r in rows})
          .select_related("metric", "profession", "node", "study_field"))
    return [c for c in qs if (c.metric.key,) + tuple(getattr(c, k).code if getattr(c, k) else None for k in keys) in rows]


ORDER = [Cell.EMPTY, Cell.JUDGEMENT, Cell.DISPUTED]


PC = "pc"            # assigned_to of a task the PC holds
PARKED = "parked"    # assigned_to of a task parked after its failures
MAX_FAILURES = 3     # spec 3.5: a task that fails three times is parked, not retried
FAILED_STOPS = {"time_limit", "turn_limit", "failure", "bad_batch", "no_batch"}
RELEASE_STOPS = {"usage_limit", "paused"}  # not the task's fault: the cells are freed, no failure counted


def _busy_tasks(now=None):
    """Tasks that hold their cells: open or running, unless the PC's hold has
    run past its due time (a run that died must not hold cells for ever)."""
    now = now or timezone.now()
    held = ResearchTask.objects.filter(status__in=[ResearchTask.OPEN, ResearchTask.RUNNING])
    stale = held.filter(assigned_to=PC, due__lt=now)
    return held.exclude(pk__in=stale.values("pk"))


def next_cells(limit=20):
    """The weakest cells of the running waves; a cell a task is already
    working on is left alone (spec 3.3). The waves take turns (IN-1.20): the
    one whose last task is oldest goes first, so the plan's supply, the AI
    effects and the demand models all move; before any task, the plan's
    wave first."""
    from django.db.models import Max, Q
    # a task with no cells gives a NULL, and NOT IN with a NULL matches nothing: it froze every cell
    busy = _busy_tasks().exclude(cells=None).values("cells")
    out = []
    waves = list(Wave.objects.filter(status=Wave.RUNNING))
    last = {w.pk: ResearchTask.objects.filter(Q(wave=w) | Q(cells__wave=w)).aggregate(t=Max("opened_at"))["t"]
            for w in waves}
    waves.sort(key=lambda w: (last[w.pk] is not None, last[w.pk] or 0, w.standing, w.order))
    for wave in waves:
        for st in ORDER:
            qs = (wave.cells.filter(state=st).exclude(pk__in=busy)
                  .select_related("metric", "profession", "node", "study_field").order_by("pk"))
            out.extend(qs[: limit - len(out)])
            if len(out) >= limit:
                return out
    return out


def describe(cell):
    subj = cell.profession or cell.node or cell.study_field
    return {"id": cell.pk, "wave": cell.wave_id, "state": cell.state, "metric": cell.metric.key,
            "unit": cell.metric.unit,
            "subject": {"profession": cell.profession.code if cell.profession else None,
                        "node": cell.node.code if cell.node else None,
                        "study_field": cell.study_field.code if cell.study_field else None},
            "name": getattr(subj, "name_he", "") or getattr(subj, "name_en", ""),
            "years": [cell.year_from, cell.year_to]}


def _dt(s):
    d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return d if timezone.is_aware(d) else timezone.make_aware(d)


@transaction.atomic
def heartbeat(payload):
    task = ResearchTask.objects.filter(pk=payload.get("task")).first() if payload.get("task") else None
    hb = Heartbeat.objects.create(state=payload.get("state") or "running", reason=(payload.get("reason") or "")[:300],
                                  task=task, window=payload.get("window") or "",
                                  plan=payload.get("plan") if isinstance(payload.get("plan"), dict) else None)
    n = 0
    for u in payload.get("usage") or []:
        UsageSample.objects.update_or_create(start=_dt(u["start"]), defaults={
            "end": _dt(u["end"]), "window": u.get("window", ""),
            "harvester": int(u.get("harvester") or 0), "all_tokens": int(u.get("all") or 0)})
        n += 1
    paused = HarvestBudget.objects.filter(paused=True).exists()
    return {"heartbeat": hb.pk, "samples": n, "paused": paused}


def _question(cells):
    """One question for the task: every subject is named, since a task holds
    one metric across several subjects (one table usually answers them all)."""
    c = cells[0]
    names = []
    for x in cells:
        subj = x.profession or x.node or x.study_field
        code = getattr(subj, "code", "")
        name = getattr(subj, "name_he", "") or getattr(subj, "name_en", "") or code
        label = f"{name} ({code})"
        if label not in names:
            names.append(label)
    metrics = ", ".join(sorted({x.metric.key for x in cells}))
    years = f"{c.year_from or ''}-{c.year_to or ''}".strip("-")
    return f"Israel: {metrics} for {'; '.join(names)}, years {years or 'latest'}."


@transaction.atomic
def claim(cell_ids, minutes=60, now=None):
    """The PC takes cells to work on as one task. A stale task of the PC's
    that holds the first cell is taken again, so its failures add up."""
    now = now or timezone.now()
    cells = list(Cell.objects.filter(pk__in=cell_ids).select_related("metric", "profession", "node", "study_field")
                 .order_by("pk"))
    if not cells:
        return None
    busy = set(_busy_tasks(now).values_list("cells", flat=True))
    cells = [c for c in cells if c.pk not in busy]
    if not cells:
        return None
    task = (ResearchTask.objects.filter(assigned_to=PC, cells=cells[0], status__in=[ResearchTask.OPEN,
                                                                                   ResearchTask.RUNNING])
            .order_by("-pk").first())
    if task is None:
        c = cells[0]
        task = ResearchTask.objects.create(question=_question(cells), channel="agent", wave=c.wave,
                                           profession=c.profession, node=c.node, assigned_to=PC)
    task.status, task.due = ResearchTask.RUNNING, now + timedelta(minutes=minutes)
    task.save(update_fields=["status", "due"])
    task.cells.add(*cells)
    return task


def failures(task):
    return task.runs.filter(stop_reason__in=FAILED_STOPS).count()


@transaction.atomic
def finish(payload, now=None):
    """A run's end, from the PC: the run is recorded with its tokens; a failed
    run frees the cells for another try, and the third failure parks the task
    in the review queue at low priority while the harvest carries on."""
    now = now or timezone.now()
    task = ResearchTask.objects.filter(pk=payload.get("task")).first() if payload.get("task") else None
    run = HarvestRun.objects.create(
        started=_dt(payload["started"]) if payload.get("started") else now,
        finished=_dt(payload["finished"]) if payload.get("finished") else now,
        window=payload.get("window") or "", task=task, batches=int(payload.get("batches") or 0),
        landed=int(payload.get("landed") or 0), tokens_harvester=int(payload.get("tokens_harvester") or 0),
        tokens_all=int(payload.get("tokens_all") or 0), stop_reason=(payload.get("stop_reason") or "done")[:40],
        note=(payload.get("note") or "")[:2000])
    parked = False
    if task is not None and run.stop_reason in FAILED_STOPS:
        if failures(task) >= MAX_FAILURES:
            task.status, task.assigned_to, task.due = ResearchTask.OPEN, PARKED, None
            task.note = (task.note + f"\nparked after {MAX_FAILURES} failures, last: {run.stop_reason}").strip()
            ReviewItem.objects.create(kind="hole", subject=task.question[:300],
                                      note=f"task {task.pk} failed {MAX_FAILURES} times ({run.stop_reason}); "
                                           "its cells stay as they are, the harvest goes on with the rest")
            parked = True
        else:
            task.status, task.due = ResearchTask.OPEN, now  # stale at once: the cells are free again
        task.save(update_fields=["status", "assigned_to", "due", "note"])
    elif task is not None and run.stop_reason in RELEASE_STOPS and task.status == ResearchTask.RUNNING:
        task.status, task.due = ResearchTask.OPEN, now
        task.save(update_fields=["status", "due"])
    elif task is not None and task.status == ResearchTask.RUNNING:
        task.status = ResearchTask.RETURNED
        task.save(update_fields=["status"])
    return {"run": run.pk, "parked": parked, "failures": failures(task) if task else 0}


def estimate(default=200_000, last=5):
    """Tokens a task is expected to take: the median of the latest finished
    runs, so one costly run does not stop a night (review of 2026-12-11)."""
    used = sorted(HarvestRun.objects.filter(stop_reason="done", tokens_harvester__gt=0)
                  .order_by("-started").values_list("tokens_harvester", flat=True)[:last])
    return int(median(used)) if used else default
