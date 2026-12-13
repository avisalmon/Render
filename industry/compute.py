"""The computation (data model sections 4 to 7 and 14, sprint IN-1.9).

One run reads every input, computes demand, supply and the gap for each
scenario and year, raises the flags, and writes results only it writes.
Every number is one expected number; where an input was a judgement or a
range, the assumption travels with the result. Nothing here costs tokens.

Demand: each demand model that is not retired is computed; only active
primary models are added up into gaps. A rule multiplies a driver's yearly
value (the average of its months, the peak kept) by people per unit, shift
and cover factors; a rule with no profession is split by the model's mix;
a span-of-control rule takes another profession's demand as its driver;
plan and published models take their findings as they are. The AI effect
is applied on top, and both numbers are kept.

Supply: each stock is carried forward year by year with its flows (people
per year, or a share of the stock); graduates come from Academia360 by the
program mappings, after the lag. A node with eligibility limits counts each
population group's stock times the share of it that can meet them.

Gap: demand minus supply in person-years, for each sector with a demand
model and for the country, at the lowest profession where both sides have
numbers; the national gap carries its coverage.
"""
from __future__ import annotations

import hashlib
from collections import defaultdict

from django.db import transaction
from django.utils import timezone

from .models import (
    AiEffect,
    Cell,
    ChangeLog,
    ComputeRun,
    ComputeSettings,
    DemandModel,
    DemandResult,
    DriverValue,
    EconomyNode,
    EligibilityLimit,
    Finding,
    Flag,
    FlowRate,
    GapResult,
    GroupEligibility,
    MixShare,
    Profession,
    ProgramMapping,
    Scenario,
    ScenarioOverride,
    StaffingRule,
    SupplyResult,
    SupplyStock,
)

BASELINE_NAME = "בסיס"


# --- small helpers ------------------------------------------------------------------------------------------

class Tree:
    """A tree held in memory: id to parent id, for walking up cheaply."""

    def __init__(self, model):
        self.parent = dict(model.objects.values_list("pk", "parent_id"))
        self.code = dict(model.objects.values_list("pk", "code"))

    def up(self, pk):
        """pk itself and every ancestor, nearest first."""
        out = []
        while pk is not None and pk not in out:
            out.append(pk)
            pk = self.parent.get(pk)
        return out

    def within(self, pk, other):
        return other in self.up(pk)


def baseline():
    sc = Scenario.objects.filter(baseline=True).order_by("pk").first()
    return sc or Scenario.objects.create(name=BASELINE_NAME, baseline=True,
                                         description="the expected course, with no change to the inputs")


class Overrides:
    def __init__(self, scenario):
        self.map = {(o.target_kind, o.target_id): o for o in ScenarioOverride.objects.filter(scenario=scenario)}
        self.used = []

    def apply(self, kind, pk, value):
        o = self.map.get((kind, pk))
        if o is None:
            return value
        self.used.append(o)
        return o.value if o.mode == "replace" else value * o.value


class Notes:
    """The assumptions and judgement inputs a result rests on."""

    def __init__(self):
        self.items = []

    def add(self, obj, what):
        if getattr(obj, "judgement", False):
            text = f"{what}: {obj.assumption.strip() or 'judgement'}"
            if text not in self.items:
                self.items.append(text)

    def text(self):
        return "; ".join(self.items)


# --- the machine activates a model when its checks pass (spec 3.3) -------------------------------------------

def check_model(model, tolerance):
    """What keeps a demand model from being added up; empty when it passes."""
    problems = []
    inputs = list(model.rules.all()) + list(model.mix.all()) + [
        v for d in model.drivers.all() for v in d.values.all()]
    for obj in inputs:
        if obj.finding_id is None and not (obj.judgement and obj.assumption.strip()):
            problems.append(f"{type(obj).__name__} {obj.pk} rests on nothing")
    if model.method in ("plan", "published"):
        if not model.taken.exists():
            problems.append("a plan or published model takes no finding")
        return problems
    if not model.rules.exists():
        problems.append("no staffing rule")
    if model.rules.filter(profession__isnull=True, driver_profession__isnull=True).exists():
        total = sum(m.share for m in model.mix.all())
        if abs(total - 1) > tolerance:
            problems.append(f"the mix adds up to {total:.2f}, not 1")
    for d in model.drivers.all():
        years = set(d.values.values_list("year", flat=True))
        missing = [y for y in range(model.year_from, model.year_to + 1) if y not in years]
        if missing and d.rules.exists():
            problems.append(f"driver {d.key} has no value for {missing[0]}" + (" and more" if len(missing) > 1 else ""))
    return problems


def activate_ready_models():
    """Drafts whose checks pass become active, by the machine; the result of
    every check is kept on the model."""
    tol = ComputeSettings.get().tolerance
    activated = []
    for m in DemandModel.objects.filter(status=DemandModel.DRAFT):
        problems = check_model(m, tol)
        m.checks_passed, m.checks_note = not problems, "\n".join(problems)
        if not problems:
            m.status, m.activated_by = DemandModel.ACTIVE, ChangeLog.MACHINE
            activated.append(m)
        m.save(update_fields=["checks_passed", "checks_note", "status", "activated_by"])
    return activated


# --- demand ---------------------------------------------------------------------------------------------------

def _driver_year(series, year, ov, notes):
    vals = [v for v in series.values.all() if v.year == year]
    if not vals:
        return None, None
    nums = []
    for v in vals:
        notes.add(v, f"driver {series.key} {year}")
        nums.append(ov.apply("driver_value", v.pk, v.value))
    months = [n for v, n in zip(vals, nums) if v.month]
    if months:
        return sum(months) / 12.0, max(months)   # the yearly average over twelve months, and the peak month
    return sum(nums) / len(nums), None


def _ai_effect(profession_id, level_id, year, scenario, ov, notes, cache):
    key = (profession_id, level_id, year, scenario.pk)
    if key in cache:
        return cache[key]
    qs = [e for e in cache.setdefault("_all", list(AiEffect.objects.all()))
          if e.profession_id == profession_id and e.year <= year and e.level_id in (None, level_id)
          and e.scenario_id in (None, scenario.pk)]
    eff = 0.0
    if qs:
        # the scenario's own effect beats the general one; the level's beats the profession's; the latest year wins
        best = max(qs, key=lambda e: (e.scenario_id is not None, e.level_id is not None, e.year))
        notes.add(best, "AI effect")
        eff = ov.apply("ai_effect", best.pk, best.effect)
    cache[key] = eff
    return eff


def demand_of(model, year, scenario, ov, ai_cache):
    """{(profession, level): (before_ai, after_ai, peak, notes)} for one model and year."""
    notes = Notes()
    out = defaultdict(lambda: [0.0, None])
    if model.method in ("plan", "published"):
        for t in model.taken.select_related("finding"):
            f = t.finding
            if f.profession_id and (f.year_from or 0) <= year <= (f.year_to or f.year_from or 0):
                out[(f.profession_id, f.level_id)][0] += f.value
                if f.judgement:
                    notes.items.append(f"taken as published: {f.assumption}")
    else:
        mix = list(model.mix.all())
        rules = list(model.rules.select_related("driver"))
        for r in [r for r in rules if r.driver_id]:
            notes.add(r, "staffing rule")
            yearly, peak = _driver_year(r.driver, year, ov, notes)
            if yearly is None:
                continue
            ppu = ov.apply("staffing_rule", r.pk, r.people_per_unit)
            need = yearly * ppu * r.shift_factor * r.cover_factor
            need_peak = peak * ppu * r.shift_factor * r.cover_factor if peak is not None else None
            targets = [(r.profession_id, r.level_id, 1.0)] if r.profession_id else [
                (m.profession_id, m.level_id, ov.apply("mix_share", m.pk, m.share)) for m in mix]
            for m in ([] if r.profession_id else mix):
                notes.add(m, "mix share")
            for prof, lvl, share in targets:
                cell = out[(prof, lvl)]
                cell[0] += need * share
                if need_peak is not None:
                    cell[1] = (cell[1] or 0) + need_peak * share
        for r in [r for r in rules if r.driver_profession_id and not r.driver_id]:  # span of control
            notes.add(r, "span of control")
            base = sum(v[0] for (p, _l), v in out.items() if p == r.driver_profession_id)
            ppu = ov.apply("staffing_rule", r.pk, r.people_per_unit)
            out[(r.profession_id, r.level_id)][0] += base * ppu * r.shift_factor * r.cover_factor
    result = {}
    for (prof, lvl), (before, peak) in out.items():
        if prof is None:
            continue
        local = Notes()
        local.items = list(notes.items)
        eff = _ai_effect(prof, lvl, year, scenario, ov, local, ai_cache)
        result[(prof, lvl)] = (before, before * (1 + eff / 100.0), eff, peak, local.text())
    return result


# --- supply ---------------------------------------------------------------------------------------------------

def _eligible_share(node_id, profession_id, group_id, nodes, limits, groups):
    """The product of the group's eligible shares over the limits on the node
    (or its ancestors) and on the profession."""
    share = 1.0
    if group_id is None:
        return share
    up = set(nodes.up(node_id)) if node_id else set()
    for lim in limits:
        if (lim.node_id and lim.node_id in up) or (lim.profession_id and lim.profession_id == profession_id):
            g = groups.get((lim.pk, group_id))
            share *= g.share if g is not None else 1.0
    return share


def _person_years_ratio(profession_id, ratios):
    return ratios.get(profession_id) or 1.0


def supply_series(year_from, year_to, scenario, ov, settings_, flags_out):
    """{(profession, level, node, region): {year: (heads, person_years, inflow, outflow, breakdown, notes)}}"""
    nodes = Tree(EconomyNode)
    limits = list(EligibilityLimit.objects.all())
    groups = {(g.limit_id, g.population_group_id): g for g in GroupEligibility.objects.all()}
    ratios = {f.profession_id: f.value for f in Finding.objects.filter(
        metric__key="heads_per_person_year", status=Finding.ACCEPTED, profession__isnull=False).order_by("year_from")}
    flows = list(FlowRate.objects.all())
    graduates = _graduate_inflows(settings_)

    # the latest stock at or before the first year, per key and group
    stocks = {}
    for s in SupplyStock.objects.order_by("year", "pk"):
        if s.year > year_from and (s.profession_id, s.level_id, s.node_id, s.region_id, s.population_group_id) in stocks:
            continue
        stocks[(s.profession_id, s.level_id, s.node_id, s.region_id, s.population_group_id)] = s

    out = defaultdict(dict)
    for (prof, lvl, node, region, group), s in stocks.items():
        notes = Notes()
        notes.add(s, "stock")
        heads = s.heads
        elig = _eligible_share(node, prof, group, nodes, limits, groups)
        if elig < 1.0:
            notes.items.append(f"eligible share {elig:.2f} of the group")
        for y in range(min(s.year, year_from), year_to + 1):
            inflow = outflow = 0.0
            breakdown = defaultdict(float)
            if y > s.year:
                for f in flows:
                    if (f.profession_id, f.level_id, f.node_id, f.region_id, f.population_group_id) != (
                            prof, lvl, node, region, group):
                        continue
                    if not (f.year_from <= y <= (f.year_to or 9999)):
                        continue
                    notes.add(f, f"flow {f.kind}")
                    v = ov.apply("flow_rate", f.pk, f.value)
                    amount = v * heads if f.unit != "people_per_year" else v
                    breakdown[f"{f.direction}:{f.kind}"] += amount
                    if f.direction == "in":
                        inflow += amount
                    else:
                        outflow += amount
                if node is None and region is None and group is None:
                    g = graduates.get((prof, lvl, y), 0.0)
                    if g:
                        inflow += g
                        breakdown["in:graduates_mapped"] += g
                heads = max(0.0, heads + inflow - outflow)
            if y >= year_from:
                eff_heads = heads * elig
                if s.person_years is not None and y <= s.year:
                    py = s.person_years * elig      # measured in the base year
                else:
                    py = eff_heads / _person_years_ratio(prof, ratios)
                cur = out[(prof, lvl, node, region)].get(y)
                row = (eff_heads, py, inflow, outflow, dict(breakdown), notes.text())
                if cur:
                    row = (cur[0] + row[0], cur[1] + row[1], cur[2] + row[2], cur[3] + row[3],
                           {**cur[4], **row[4]}, "; ".join(x for x in (cur[5], row[5]) if x))
                out[(prof, lvl, node, region)][y] = row
    return out


def _graduate_inflows(settings_):
    """{(profession, level, year): people} from Academia360 graduates (findings
    with metric graduates and an a360 program) times the mapped share."""
    out = defaultdict(float)
    maps = list(ProgramMapping.objects.all())
    if not maps:
        return out
    grads = defaultdict(list)
    for f in Finding.objects.filter(metric__key="graduates", status=Finding.ACCEPTED).exclude(a360_program=""):
        grads[f.a360_program].append(f)
    shares = {(f.study_field_id, f.level_id, f.profession_id): f.value for f in Finding.objects.filter(
        metric__key="field_to_occupation_share", status=Finding.ACCEPTED)}
    own = {(m.a360_program, m.profession_id) for m in maps if m.profession_id}
    lag = settings_.graduate_lag_years
    for m in maps:
        if m.profession_id is None:
            # IN-11.1: a program mapped only to its field spreads over the field's matrix, at its level or,
            # where the matrix has no level, at any; a profession the program is mapped to itself wins
            for (field, lvl, prof), share in shares.items():
                if field != m.study_field_id or prof is None or (m.a360_program, prof) in own:
                    continue
                if lvl is not None and lvl != m.level_id:
                    continue
                if lvl is None and (field, m.level_id, prof) in shares:
                    continue
                for f in grads.get(m.a360_program, []):
                    out[(prof, m.level_id, (f.year_from or 0) + lag)] += f.value * share
            continue
        share = m.share_entering
        if share is None:
            share = shares.get((m.study_field_id, m.level_id, m.profession_id))
        if share is None:
            continue
        for f in grads.get(m.a360_program, []):
            out[(m.profession_id, m.level_id, (f.year_from or 0) + lag)] += f.value * share
    return out


# --- the run --------------------------------------------------------------------------------------------------

def _fingerprint():
    h = hashlib.sha256()
    for model in (DemandModel, DriverValue, StaffingRule, MixShare, ScenarioOverride, SupplyStock, FlowRate,
                  ProgramMapping, AiEffect, EligibilityLimit, GroupEligibility):
        for row in model.objects.order_by("pk").values():
            h.update(repr(sorted(row.items(), key=lambda kv: kv[0])).encode("utf-8"))
    return h.hexdigest()


def _flag(run, kind, subject, message, profession=None, node=None):
    return Flag(run=run, kind=kind, subject=subject[:300], message=message, profession_id=profession, node_id=node)


@transaction.atomic
def compute(year_from, year_to, scenarios=None, by=None, actor_kind=ChangeLog.MACHINE):
    settings_ = ComputeSettings.get()
    tol = settings_.tolerance
    activate_ready_models()
    scenarios = list(scenarios or [baseline()])
    run = ComputeRun.objects.create(by=by, actor_kind=actor_kind, year_from=year_from, year_to=year_to,
                                    fingerprint=_fingerprint())
    run.scenarios.set(scenarios)
    profs = Tree(Profession)
    nodes = Tree(EconomyNode)
    node_region = {pk: r for pk, r in EconomyNode.objects.exclude(region=None).values_list("pk", "region_id")}

    def region_of(node):
        """Where a model's demand sits: the nearest node up the tree that names a region (IN-4.4)."""
        for n in nodes.up(node):
            if n in node_region:
                return node_region[n]
        return None

    models_ = list(DemandModel.objects.exclude(status=DemandModel.RETIRED)
                   .prefetch_related("rules", "mix", "drivers__values", "taken"))
    flags = []
    demand_rows, supply_rows, gap_rows = [], [], []

    for sc in scenarios:
        ov = Overrides(sc)
        ai_cache = {}
        # demand: per model, profession, level, year
        added = defaultdict(float)          # (prof, lvl, node, year) -> person-years, active primary only
        placed = defaultdict(float)         # (prof, lvl, region, year) -> the same, for models placed in a region
        totals = defaultdict(float)         # (model, year) -> person-years, for checks
        for m in models_:
            for y in range(max(year_from, m.year_from), min(year_to, m.year_to) + 1):
                for (prof, lvl), (before, after, eff, peak, note) in demand_of(m, y, sc, ov, ai_cache).items():
                    demand_rows.append(DemandResult(run=run, model=m, node_id=m.node_id, region_id=None,
                                                    profession_id=prof, level_id=lvl, scenario=sc, year=y,
                                                    before_ai=before, ai_effect=eff, person_years=after,
                                                    assumption=note, peak=peak))
                    totals[(m.pk, y)] += after
                    region = region_of(m.node_id)
                    if region is not None:
                        # a regional copy: national views read region=None and are unchanged
                        demand_rows.append(DemandResult(run=run, model=m, node_id=m.node_id, region_id=region,
                                                        profession_id=prof, level_id=lvl, scenario=sc, year=y,
                                                        before_ai=before, ai_effect=eff, person_years=after,
                                                        assumption=note, peak=peak))
                    if m.status == DemandModel.ACTIVE and m.role == DemandModel.PRIMARY:
                        added[(prof, lvl, m.node_id, y)] += after
                        if region is not None:
                            placed[(prof, lvl, region, y)] += after

        # supply
        series = supply_series(year_from, year_to, sc, ov, settings_, flags)
        for (prof, lvl, node, region), years in series.items():
            for y, (heads, py, inflow, outflow, breakdown, note) in years.items():
                supply_rows.append(SupplyResult(run=run, profession_id=prof, level_id=lvl, node_id=node,
                                                region_id=region, scenario=sc, year=y, heads=heads, person_years=py,
                                                inflow=inflow, outflow=outflow, breakdown=breakdown, assumption=note))

        # the gap: sectors with demand, then the country
        sup = {(p, lv, n, y): v[1] for (p, lv, n, r), ys in series.items() if r is None for y, v in ys.items()}
        sup_profs_by_scope = defaultdict(set)
        for (p, lv, n, y) in sup:
            sup_profs_by_scope[n].add((p, lv))

        def gap_at(prof, lvl, scope_nodes):
            """The nearest profession up the tree where supply has a number in this scope."""
            for p in profs.up(prof):
                if any((p, lvl) in sup_profs_by_scope[n] for n in scope_nodes):
                    return p
            return None

        sector = defaultdict(float)     # (prof, lvl, node, year) -> demand at the gap's profession
        national = defaultdict(float)
        unmapped = set()
        for (prof, lvl, node, y), v in added.items():
            # supply counted in the model's node or any node under it
            under = [n for n in sup_profs_by_scope if n is not None and nodes.within(n, node)]
            p = gap_at(prof, lvl, under)
            if p is not None:
                sector[(p, lvl, node, y)] += v
            pn = gap_at(prof, lvl, [None])
            if pn is not None:
                national[(pn, lvl, y)] += v
            else:
                unmapped.add(prof)
        for (p, lvl, node, y), dem in sector.items():
            s = sum(v for (pp, ll, n, yy), v in sup.items()
                    if pp == p and ll == lvl and yy == y and n is not None and nodes.within(n, node))
            gap_rows.append(GapResult(run=run, profession_id=p, level_id=lvl, node_id=node, region_id=None,
                                      scenario=sc, year=y, demand=dem, supply=s, gap=dem - s, coverage=1.0))
        # coverage: the share of the profession's workers who sit in nodes with an active primary model
        modelled = {m.node_id for m in models_ if m.status == DemandModel.ACTIVE and m.role == DemandModel.PRIMARY}
        for (p, lvl, y), dem in national.items():
            s = sup.get((p, lvl, None, y), 0.0)
            covered = sum(v for (pp, ll, n, yy), v in sup.items()
                          if pp == p and ll == lvl and yy == y and n is not None
                          and any(nodes.within(n, mn) for mn in modelled))
            coverage = min(1.0, covered / s) if s else None
            gap_rows.append(GapResult(run=run, profession_id=p, level_id=lvl, node_id=None, region_id=None,
                                      scenario=sc, year=y, demand=dem, supply=s, gap=dem - s, coverage=coverage))
            if coverage is not None and coverage < 1.0 and y == year_from:
                flags.append(_flag(run, "partial_coverage", profs.code.get(p, str(p)),
                                   f"demand models cover {coverage:.0%} of where this profession works; "
                                   "the national gap counts only that part of the demand", profession=p))
        # regional gaps (IN-4.4): demand placed in a region against the region's own stock.
        # People move and commute, so every regional gap is indicative and flagged so.
        reg_sup = {(p, lv, r, y): v[1] for (p, lv, n, r), ys in series.items()
                   if r is not None and n is None for y, v in ys.items()}
        reg_profs = defaultdict(set)
        for (p, lv, r, y) in reg_sup:
            reg_profs[r].add((p, lv))
        regional = defaultdict(float)
        for (prof, lvl, region, y), v in placed.items():
            p = next((q for q in profs.up(prof) if (q, lvl) in reg_profs[region]), None)
            if p is not None:
                regional[(p, lvl, region, y)] += v
        mobility = set()
        for (p, lvl, region, y), dem in regional.items():
            s = reg_sup.get((p, lvl, region, y), 0.0)
            gap_rows.append(GapResult(run=run, profession_id=p, level_id=lvl, node_id=None, region_id=region,
                                      scenario=sc, year=y, demand=dem, supply=s, gap=dem - s, coverage=None,
                                      assumption="indicative: demand of the models placed in this region "
                                                 "against the people counted here; people move and commute"))
            mobility.add((p, region))
        for p, region in sorted(mobility, key=lambda x: (x[0], x[1])):
            flags.append(_flag(run, "regional_mobility", profs.code.get(p, str(p)),
                               f"a regional gap (region {region}) is indicative only: "
                               "people can move or commute to work there", profession=p))
        for prof in unmapped:
            flags.append(_flag(run, "unmapped_supply", profs.code.get(prof, str(prof)),
                               "a profession with demand and no national supply stock", profession=prof))

        # checks against primaries
        for m in models_:
            if m.role != DemandModel.CHECK:
                continue
            primaries = [p for p in models_ if p.node_id == m.node_id and p.role == DemandModel.PRIMARY]
            for y in range(max(year_from, m.year_from), min(year_to, m.year_to) + 1):
                prim = sum(totals.get((p.pk, y), 0) for p in primaries)
                chk = totals.get((m.pk, y), 0)
                if prim and abs(chk - prim) / prim > tol:
                    flags.append(_flag(run, "check_disagrees", m.name,
                                       f"{y}: the check gives {chk:,.0f} person-years, the primary {prim:,.0f}",
                                       node=m.node_id))
                    break

    flags.extend(_input_flags(run, models_, nodes, profs, settings_, year_from))
    DemandResult.objects.bulk_create(demand_rows, batch_size=500)
    SupplyResult.objects.bulk_create(supply_rows, batch_size=500)
    GapResult.objects.bulk_create(gap_rows, batch_size=500)
    Flag.objects.bulk_create(flags, batch_size=500)
    run.status, run.finished_at = ComputeRun.DONE, timezone.now()
    run.notes = f"{len(demand_rows)} demand, {len(supply_rows)} supply, {len(gap_rows)} gap rows, {len(flags)} flags"
    run.save(update_fields=["status", "finished_at", "notes"])
    return run


def _input_flags(run, models_, nodes, profs, settings_, year_from):
    out = []
    active_primary = [m for m in models_ if m.status == DemandModel.ACTIVE and m.role == DemandModel.PRIMARY]

    # judgement inputs, and inputs whose finding is old
    for model in (DriverValue, StaffingRule, MixShare, SupplyStock, FlowRate, AiEffect, GroupEligibility,
                  ProgramMapping):
        for obj in model.objects.select_related("finding"):
            name = f"{model.__name__} {obj.pk}"
            if obj.judgement:
                out.append(_flag(run, "judgement_without_source", name, obj.assumption or "a judgement"))
            elif obj.finding_id and obj.finding.year_from and obj.finding.year_from < year_from - settings_.stale_years:
                out.append(_flag(run, "stale_source", name, f"its finding is from {obj.finding.year_from}"))

    # disputed cells
    for c in Cell.objects.filter(state=Cell.DISPUTED).select_related("metric", "profession", "node"):
        subj = c.profession or c.node
        out.append(_flag(run, "sources_disagree", f"{c.metric.key} {getattr(subj, 'code', '')}",
                         "accepted findings differ beyond the tolerance and none is preferred",
                         profession=c.profession_id, node=c.node_id))

    # two primary models over the same profession, one node under the other
    covers = {m.pk: {r.profession_id for r in m.rules.all() if r.profession_id}
              | {x.profession_id for x in m.mix.all()} for m in active_primary}
    def overlap(x, y):
        """Professions of x that are, are under, or are over one of y's: a broad
        group ("professionals") and a detailed one ("primary teachers") count the
        same people (the education pilot, 2026-12-13)."""
        return {p for p in x if any(profs.within(p, q) or profs.within(q, p) for q in y)}

    for i, a in enumerate(active_primary):
        for b in active_primary[i + 1:]:
            if nodes.within(a.node_id, b.node_id) or nodes.within(b.node_id, a.node_id):
                both = overlap(covers[a.pk], covers[b.pk])
                if both:
                    out.append(_flag(run, "double_count", f"{a.name} / {b.name}",
                                     f"both count {len(both)} profession(s) in overlapping parts of the economy",
                                     node=a.node_id))

    # high AI exposure with no effect assumed
    exposed = {f.profession_id for f in Finding.objects.filter(
        metric__key="ai_exposure", status=Finding.ACCEPTED, profession__isnull=False, value__gte=settings_.high_exposure)}
    with_effect = set(AiEffect.objects.values_list("profession_id", flat=True))
    demanded = {r.profession_id for m in models_ for r in m.rules.all() if r.profession_id} | {
        x.profession_id for m in models_ for x in m.mix.all()}
    for p in sorted((exposed & demanded) - with_effect):
        out.append(_flag(run, "high_exposure_no_ai_effect", profs.code.get(p, str(p)),
                         "high AI exposure, and the demand assumes no AI effect", profession=p))

    # a study field's shares across professions above one
    totals = defaultdict(float)
    for f in Finding.objects.filter(metric__key="field_to_occupation_share", status=Finding.ACCEPTED):
        totals[(f.study_field_id, f.level_id)] += f.value
    for (field, lvl), t in totals.items():
        if t > 1 + 1e-9:
            out.append(_flag(run, "shares_exceed_one", f"study field {field}",
                             f"its shares across professions add up to {t:.2f}"))

    # a licensed profession counted by licences and by graduates
    lic = set(FlowRate.objects.filter(kind="licences").values_list("profession_id", flat=True))
    grad = set(FlowRate.objects.filter(kind="graduates").values_list("profession_id", flat=True)) | set(
        ProgramMapping.objects.filter(profession__isnull=False).values_list("profession_id", flat=True))
    for p in sorted(lic & grad):
        out.append(_flag(run, "double_inflow", profs.code.get(p, str(p)),
                         "counted both by licences issued and by graduates", profession=p))

    # sections of the economy with no primary model under them
    modelled = {m.node_id for m in active_primary}
    for n in EconomyNode.objects.filter(parent__isnull=True):
        if not any(nodes.within(mn, n.pk) for mn in modelled):
            out.append(_flag(run, "empty_coverage", n.code, "no active demand model in this part of the economy",
                             node=n.pk))
    return out
