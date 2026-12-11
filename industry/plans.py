"""IN-14: the plan builder (spec 5.13): assemble programs and recommendations,
and see the national gap with and without them.

A plan adds people to a profession the way a program does (programs.py):
cohorts entering from the first intake plus DEGREE_YEARS plus the graduate
lag. A managed program counts with its target; an open recommendation with
the people a year it calls for, from its first intake. The gap is the
national one of the latest computation (baseline), summed over levels; a
plan never makes a gap go below zero in the totals (a surplus elsewhere does
not cancel a shortage).
"""
from __future__ import annotations

from collections import defaultdict

from django.db.models import Sum

from .models import GapResult, Profession
from .pages import YEARS, baseline, latest_run
from .programs import DEGREE_YEARS, _lag, contribution

PLAN_YEARS = tuple(y for y in YEARS if y >= 2030)


def rec_contribution(rec, year):
    first = rec.start_year + DEGREE_YEARS + _lag()
    return rec.people_per_year * max(0, year - first + 1)


def adds(plan, year) -> dict:
    """{profession: people the plan adds by the year}."""
    out = defaultdict(float)
    for mp in plan.programs.all():
        out[mp.profession_id] += contribution(mp, year)
    for rec in plan.recommendations.all():
        out[rec.profession_id] += rec_contribution(rec, year)
    return out


def national_gaps(run, scen, year) -> dict:
    return dict(GapResult.objects.filter(run=run, scenario=scen, region=None, node=None, year=year)
                .values_list("profession_id").annotate(g=Sum("gap")))


def evaluate(plan, year=2035) -> dict:
    run, scen = latest_run(), baseline()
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
