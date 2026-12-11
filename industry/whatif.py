"""IN-13: what if. Change one assumption about a profession and see its gap
move at once (spec 5.13).

The what-if runs the real computation, on a scenario made for the question,
inside a transaction that is rolled back: nothing it makes is kept, the
site's latest computation stays the latest, and the answer follows exactly
the site's own logic. The assumptions it can change, for the profession and
those under it:

- the AI effect on demand by 2035 (percent; half of it by 2030);
- demand, up or down by a percent (its staffing rules and mix shares);
- the people leaving each year (retirement, emigration, leaving), by a percent;
- extra entrants a year (graduates or retraining), from next year on.
"""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from . import compute
from .models import (
    AiEffect,
    FlowRate,
    MixShare,
    Scenario,
    ScenarioOverride,
    StaffingRule,
    SupplyStock,
)
from .pages import YEARS, baseline, latest_run, profession_series

WHAT_IF = "what-if (not kept)"
LIMITS = {"ai_effect": (-90.0, 100.0), "demand_pct": (-90.0, 200.0), "out_pct": (-90.0, 300.0),
          "entrants": (0.0, 100_000.0)}


class Rollback(Exception):
    pass


def parse(data) -> dict:
    """The changes asked, each within its bounds; empty fields are no change."""
    out = {}
    for key, (lo, hi) in LIMITS.items():
        raw = (data.get(key) or "").strip() if isinstance(data.get(key), str) else data.get(key)
        if raw in (None, ""):
            continue
        try:
            v = float(raw)
        except (TypeError, ValueError):
            continue
        out[key] = min(max(v, lo), hi)
    return out


def _override(scen, kind, pk, factor):
    ScenarioOverride.objects.create(scenario=scen, target_kind=kind, target_id=pk, mode="multiply", value=factor,
                                    judgement=True, assumption="what-if", reason="what-if")


def _apply(scen, under, changes, this_year):
    ai = changes.get("ai_effect")
    if ai is not None:
        for pid in under:
            for year, part in ((2030, 0.5), (2035, 1.0)):
                AiEffect.objects.create(profession_id=pid, scenario=scen, year=year, effect=ai * part,
                                        judgement=True, assumption="what-if")
    if changes.get("demand_pct"):
        f = 1 + changes["demand_pct"] / 100
        for r in StaffingRule.objects.filter(profession_id__in=under):
            _override(scen, "staffing_rule", r.pk, f)
        for m in MixShare.objects.filter(profession_id__in=under):
            _override(scen, "mix_share", m.pk, f)
    if changes.get("out_pct"):
        f = 1 + changes["out_pct"] / 100
        for fl in FlowRate.objects.filter(profession_id__in=under, direction="out"):
            _override(scen, "flow_rate", fl.pk, f)
    if changes.get("entrants"):
        stock = SupplyStock.objects.filter(profession_id__in=under).order_by("-heads").first()
        if stock is not None:  # the entrants join the profession's largest stock
            FlowRate.objects.create(profession_id=stock.profession_id, level=stock.level, node=stock.node,
                                    region=stock.region, population_group=stock.population_group,
                                    direction="in", kind="graduates", unit="people_per_year",
                                    value=changes["entrants"], year_from=this_year + 1,
                                    judgement=True, assumption="what-if")


def run(prof, under, changes: dict, this_year: int | None = None) -> dict:
    """{"base": series, "what_if": series, "changes": changes}; series by year."""
    this_year = this_year or timezone.localdate().year
    base_run, scen0 = latest_run(), baseline()
    base = profession_series(base_run, scen0, under) if base_run else []
    if not changes or base_run is None:
        return {"base": base, "what_if": None, "changes": changes}
    result = {}
    try:
        with transaction.atomic():
            scen = Scenario.objects.create(name=WHAT_IF, visibility="private")
            _apply(scen, under, changes, this_year)
            r = compute.compute(base_run.year_from, base_run.year_to, [scen])
            result["what_if"] = profession_series(r, scen, under)
            raise Rollback
    except Rollback:
        pass
    return {"base": base, "what_if": result.get("what_if"), "changes": changes}


def table(res) -> list[dict]:
    """The years the pages show, base and what-if side by side, with the move."""
    base = {s["year"]: s for s in res["base"]}
    wif = {s["year"]: s for s in (res["what_if"] or [])}
    rows = []
    present = set(base) | set(wif)
    for y in [y for y in YEARS if y in present] or sorted(present):
        b, w = base.get(y), wif.get(y)
        if b is None and w is None:
            continue
        row = {"year": y, "base": b, "what_if": w}
        if b and w and b["gap"] is not None and w["gap"] is not None:
            row["moved"] = w["gap"] - b["gap"]
        rows.append(row)
    return rows
