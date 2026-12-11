"""From findings to the computation's inputs (the bridge the harvest needs).

The harvest lands findings; the computation reads stocks, flows and demand
models. This module turns accepted findings into those inputs, by the
machine, every time it runs, so the numbers follow the harvest:

- `sync_stocks`: every accepted `employed_count` of a profession becomes a
  `SupplyStock` for its year (and its level, sector, region or group when
  the finding names one). One finding per stock: a preferred one, else a
  sourced one before a judgement, else the better tier, else the newest.
  Only the deepest profession with a number gets a stock, so a minor group
  and its major group are never counted twice. A stock a person typed (no
  finding, or a finding of another metric) is never touched.
"""
from collections import defaultdict

from django.db import transaction

from . import changelog
from .compute import Tree
from .models import ChangeLog, Finding, Profession, SupplyStock

METRIC = "employed_count"
TIER_RANK = {"A": 0, "B": 1, "C": 2}


def _rank(f):
    tier = TIER_RANK.get(f.source.tier, 3) if f.source_id else 4
    return (not f.preferred, f.judgement or not f.source_id, tier, -f.created_at.timestamp(), -f.pk)


def _key(o, year):
    return (o.profession_id, o.level_id, o.node_id, o.region_id, o.population_group_id, year)


def chosen_findings():
    """{key: finding}: the one finding each stock rests on."""
    best = {}
    for f in (Finding.objects.filter(metric__key=METRIC, status=Finding.ACCEPTED, profession__isnull=False,
                                     year_from__isnull=False, study_field__isnull=True, a360_program="",
                                     a360_institution="")
              .select_related("source")):
        k = _key(f, f.year_from)
        if k not in best or _rank(f) < _rank(best[k]):
            best[k] = f
    # the deepest profession only: drop a key when a profession under it has the same scope and year
    tree = Tree(Profession)
    below = defaultdict(set)    # (scope..., year) -> professions with a number
    for (p, lv, n, r, g, y) in best:
        below[(lv, n, r, g, y)].add(p)
    out = {}
    for k, f in best.items():
        p, rest = k[0], k[1:]
        if any(q != p and tree.within(q, p) for q in below[rest]):
            continue
        out[k] = f
    return out


@transaction.atomic
def sync_stocks():
    """Make the stocks match the chosen findings; returns what changed."""
    want = chosen_findings()
    have = {}
    for s in SupplyStock.objects.select_related("finding__metric"):
        have.setdefault(_key(s, s.year), []).append(s)
    made = updated = kept = removed = 0
    for k, f in want.items():
        rows = have.pop(k, [])
        ours = [s for s in rows if s.finding_id and s.finding.metric.key == METRIC]
        if rows and not ours:
            kept += 1                     # a person's stock: theirs
            continue
        heads = f.value
        if ours:
            s, extra = ours[0], ours[1:]
            for x in extra:
                changelog.record(x, "delete", None, ChangeLog.MACHINE, before=changelog.snapshot(x))
                x.delete()
                removed += 1
            if (s.finding_id, s.heads, s.judgement) != (f.pk, heads, f.judgement):
                before = changelog.snapshot(s)
                s.finding, s.heads, s.judgement, s.assumption = f, heads, f.judgement, f.assumption
                s.save(update_fields=["finding", "heads", "judgement", "assumption"])
                changelog.record(s, "update", None, ChangeLog.MACHINE, before=before,
                                 reason="the chosen employed count changed")
                updated += 1
            continue
        s = SupplyStock.objects.create(profession_id=k[0], level_id=k[1], node_id=k[2], region_id=k[3],
                                       population_group_id=k[4], year=k[5], heads=heads, finding=f,
                                       judgement=f.judgement, assumption=f.assumption)
        changelog.record(s, "create", None, ChangeLog.MACHINE, reason="from an accepted employed count")
        made += 1
    # machine stocks whose finding is no longer chosen (rejected, superseded, or a deeper one came)
    for rows in have.values():
        for s in rows:
            if s.finding_id and s.finding.metric.key == METRIC:
                changelog.record(s, "delete", None, ChangeLog.MACHINE, before=changelog.snapshot(s))
                s.delete()
                removed += 1
    return {"made": made, "updated": updated, "removed": removed, "kept_by_hand": kept, "stocks": len(want)}
