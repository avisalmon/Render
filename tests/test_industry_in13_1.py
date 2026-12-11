"""IN-13.1: what if. Change an assumption about a profession and see its gap
move, by the site's own computation, with nothing kept (spec 5.13)."""
# ruff: noqa: F811  (pytest passes the imported fixture `w` by its name)
import pytest
from django.contrib.auth.models import User

from industry import compute, pages
from industry import whatif as W
from industry.models import (
    AiEffect,
    ComputeRun,
    DriverSeries,
    DriverValue,
    FlowRate,
    Member,
    Scenario,
    ScenarioOverride,
)
from tests.test_industry_in1_9 import (
    km,
    model,
    rule,
    stock,
    w,  # noqa: F401  (the computation's fixture, used by name)
)

pytestmark = pytest.mark.django_db


def under(prof):
    return pages.Tree(type(prof)).below(prof.pk)


def by_year(series):
    return {s["year"]: s for s in series}


def setup(w):
    m = model(w)
    rule(w, m, km(w, m), w["civil"], 10)          # demand 100, 120, 140 in 2026-2028
    stock(w, w["civil"], 100)
    FlowRate.objects.create(profession=w["civil"], direction="out", kind="retirement", value=0.10,
                            unit="share_of_stock", year_from=2026, finding=w["fnd"])
    return compute.compute(2026, 2028)


def test_demand_up_moves_the_gap_and_nothing_is_kept(w):
    base_run = setup(w)
    runs, scens, overrides = ComputeRun.objects.count(), Scenario.objects.count(), ScenarioOverride.objects.count()
    res = W.run(w["civil"], under(w["civil"]), {"demand_pct": 50}, this_year=2025)
    b, x = by_year(res["base"]), by_year(res["what_if"])
    assert x[2027]["demand"] == round(b[2027]["demand"] * 1.5) and x[2027]["supply"] == b[2027]["supply"]
    assert x[2027]["gap"] > b[2027]["gap"]
    assert (ComputeRun.objects.count(), Scenario.objects.count(), ScenarioOverride.objects.count()) == (
        runs, scens, overrides)
    assert pages.latest_run().pk == base_run.pk


def test_fewer_leaving_and_more_entrants_raise_supply(w):
    setup(w)
    base = by_year(W.run(w["civil"], under(w["civil"]), {})["base"])
    out = by_year(W.run(w["civil"], under(w["civil"]), {"out_pct": -50}, this_year=2025)["what_if"])
    more = by_year(W.run(w["civil"], under(w["civil"]), {"entrants": 40}, this_year=2025)["what_if"])
    assert out[2028]["supply"] > base[2028]["supply"]
    assert more[2026]["supply"] == base[2026]["supply"] + 40 and more[2028]["gap"] < base[2028]["gap"]
    assert FlowRate.objects.filter(direction="in").count() == 0          # the entrants were not kept


def test_the_ai_effect_of_the_question_beats_the_researched_one(w):
    m = model(w)
    m.year_from, m.year_to = 2030, 2035
    m.save()
    d = DriverSeries.objects.create(model=m, key="km", name="km", unit="km")
    for y in (2030, 2035):
        DriverValue.objects.create(series=d, year=y, value=10, finding=w["fnd"])
    rule(w, m, d, w["civil"], 10)
    stock(w, w["civil"], 100)
    AiEffect.objects.create(profession=w["civil"], year=2030, effect=-10, finding=w["fnd"])
    compute.compute(2030, 2035)
    res = W.run(w["civil"], under(w["civil"]), {"ai_effect": 20}, this_year=2025)
    b, x = by_year(res["base"]), by_year(res["what_if"])
    assert b[2035]["demand"] == 90 and x[2030]["demand"] == 110 and x[2035]["demand"] == 120
    rows = W.table(res)
    assert [r["year"] for r in rows] == [2030, 2035] and rows[1]["moved"] == 30


def test_bounds_and_empty_fields():
    assert W.parse({"ai_effect": "-500", "demand_pct": "", "out_pct": "x", "entrants": "250"}) == {
        "ai_effect": -90.0, "entrants": 250.0}


def test_the_page_for_members(client, w):
    setup(w)
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    url = f"/industry/professions/{w['civil'].code}/whatif/"
    assert client.get(url).status_code in (302, 403, 404)
    client.force_login(reader)
    page = client.get(url + "?demand_pct=50").content.decode()
    assert "מה אם?" in page and "פער אם" in page and "השינוי בפער" in page
    assert "whatif/" in client.get(f"/industry/professions/{w['civil'].code}/").content.decode()
