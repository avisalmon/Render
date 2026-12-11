"""IN-14: the plan builder (spec 5.13, data model section 8): a plan is a set
of actions; its page shows the national gap with and without it.

An action adds people a year to a profession from its first year, after a
delay that depends on its kind (stated on the page, so a reader can check):
    a degree program (open or grow)     DEGREE_YEARS of study + the graduate lag
    a practical engineers' track        PRACTICAL_YEARS + the graduate lag
    an AI track, a conversion route     one year
    immigration, other                  at once
until its last year's people have entered. A dropped action counts for
nothing. The gap is the national one of the latest computation (the plan's
scenario, or the baseline), summed over levels; in the totals a surplus in
one profession never cancels a shortage in another.
"""
from __future__ import annotations

from collections import defaultdict

from django.db.models import Sum

from .models import GapResult, Profession
from .pages import YEARS, baseline, latest_run
from .programs import DEGREE_YEARS, _lag

PRACTICAL_YEARS = 2


def delay(kind):
    return {"open_program": DEGREE_YEARS + _lag(), "grow_program": DEGREE_YEARS + _lag(),
            "practical_engineer_track": PRACTICAL_YEARS + _lag(), "ai_track": 1,
            "conversion_route": 1}.get(kind, 0)


def action_adds(a, year):
    """People an action has added by the year."""
    if a.status == "dropped":
        return 0.0
    first = a.year_from + delay(a.kind)
    last = min(year, (a.year_to + delay(a.kind)) if a.year_to else year)
    return a.people_per_year * max(0, last - first + 1)


PLAN_YEARS = tuple(y for y in YEARS if y >= 2030)


def adds(plan, year) -> dict:
    """{profession: people the plan adds by the year}."""
    out = defaultdict(float)
    for a in plan.actions.all():
        out[a.profession_id] += action_adds(a, year)
    return out


def national_gaps(run, scen, year) -> dict:
    return dict(GapResult.objects.filter(run=run, scenario=scen, region=None, node=None, year=year)
                .values_list("profession_id").annotate(g=Sum("gap")))


def evaluate(plan, year=2035) -> dict:
    run, scen = latest_run(), plan.scenario or baseline()
    out = {"plan": plan, "year": year, "years": PLAN_YEARS, "rows": [], "totals": [], "run": run}
    if run is None:
        return out
    for y in PLAN_YEARS:
        gaps, add = national_gaps(run, scen, y), adds(plan, y)
        short = sum(g for g in gaps.values() if g > 0)
        after = sum(max(0.0, g - add.get(p, 0.0)) for p, g in gaps.items() if g > 0)
        out["totals"].append({"year": y, "shortage": round(short), "after": round(after),
                              "closed": round(short - after),
                              "pct": round(100 * (short - after) / short) if short else None})
    gaps, add = national_gaps(run, scen, year), adds(plan, year)
    names = {p.pk: p for p in Profession.objects.filter(pk__in=set(add) | set(gaps))}
    for pid, a in sorted(add.items(), key=lambda kv: -kv[1]):
        g = gaps.get(pid)
        out["rows"].append({"profession": names.get(pid), "gap": None if g is None else round(g),
                            "adds": round(a), "after": None if g is None else round(g - a),
                            "over": g is not None and a > g > 0})
    return out
