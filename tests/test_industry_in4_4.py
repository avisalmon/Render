"""IN-4.4 and IN-3.3: gaps by region and the profession page by level and region.

Demand sits in a region when its model's node (or a node above it) names
one; supply sits there when a stock is counted there. A regional gap is
indicative only (people move and commute) and is flagged so. National
views are unchanged: the regional rows are extra rows, read only when a
region is asked for."""
# ruff: noqa: F811
import pytest
from django.contrib.auth.models import User

from industry import compute, pages
from industry.models import (
    ComputeRun,
    DemandResult,
    Flag,
    GapResult,
    Level,
    Member,
    Profession,
    Region,
    Scenario,
    SupplyResult,
)
from tests.test_industry_in1_9 import km, model, rule, stock, w  # noqa: F401

pytestmark = pytest.mark.django_db


@pytest.fixture
def north(db):
    return Region.objects.create(code="2", name_he="מחוז הצפון", name_en="Northern")


def test_a_model_placed_in_a_region_gives_a_regional_gap_and_national_views_do_not_change(w, north):
    w["div"].region = north          # the rail sub-sector sits under a northern division
    w["div"].save()
    m = model(w)
    rule(w, m, km(w, m), w["civil"], 2)          # 20, 24, 28 person-years
    stock(w, w["civil"], 1000, year=2026)
    stock(w, w["civil"], 30, year=2026, region=north)
    run = compute.compute(2026, 2028)

    national = DemandResult.objects.filter(run=run, region=None, profession=w["civil"], year=2026)
    assert sum(r.person_years for r in national) == pytest.approx(20)       # counted once nationally
    copy = DemandResult.objects.get(run=run, region=north, profession=w["civil"], year=2026)
    assert copy.person_years == pytest.approx(20)

    g = GapResult.objects.get(run=run, region=north, profession=w["civil"], year=2026)
    assert g.demand == pytest.approx(20) and g.node_id is None and "indicative" in g.assumption
    assert g.supply == pytest.approx(SupplyResult.objects.get(run=run, region=north, profession=w["civil"],
                                                              year=2026, node=None).person_years)
    nat = GapResult.objects.get(run=run, region=None, node=None, profession=w["civil"], year=2026)
    assert nat.demand == pytest.approx(20)
    assert Flag.objects.filter(run=run, kind="regional_mobility", profession=w["civil"]).count() == 1


def test_no_region_on_the_node_means_no_regional_rows(w, north):
    m = model(w)
    rule(w, m, km(w, m), w["civil"], 2)
    stock(w, w["civil"], 1000, year=2026)
    stock(w, w["civil"], 30, year=2026, region=north)
    run = compute.compute(2026, 2028)
    assert not DemandResult.objects.filter(run=run).exclude(region=None).exists()
    assert not GapResult.objects.filter(run=run).exclude(region=None).exists()
    assert not Flag.objects.filter(run=run, kind="regional_mobility").exists()


@pytest.fixture
def page(db, north):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    pe = Level.objects.create(key="practical_engineer", name_he="הנדסאי", order=3)
    ba = Level.objects.create(key="bachelor", name_he="תואר ראשון", order=4)
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    for lv, d, s in [(pe, 5000, 3000), (ba, 8000, 8500)]:
        GapResult.objects.create(run=run, profession=civ, level=lv, scenario=scen, year=2030, demand=d, supply=s,
                                 gap=d - s)
    GapResult.objects.create(run=run, profession=civ, region=north, scenario=scen, year=2030, demand=900,
                             supply=600, gap=300, assumption="indicative")
    return dict(reader=reader, civ=civ, north=north)


def test_the_gap_map_by_region(client, page):
    client.force_login(page["reader"])
    html = client.get("/industry/gaps/?year=2030").content.decode()
    assert 'name="region"' in html and "מחוז הצפון" in html and "1,500" in html     # national: levels only
    html = client.get("/industry/gaps/?year=2030&region=2").content.decode()
    assert "data-indicative" in html and "300" in html and "1,500" not in html
    d = pages.gap_map(page["reader"], 2030, region=page["north"])
    assert [s["gap"] for s in d["shortages"]] == [300]


def test_the_profession_page_by_level_and_region(client, page):
    client.force_login(page["reader"])
    html = client.get("/industry/professions/2142/?year=2030").content.decode()
    assert "data-by-level" in html and "הנדסאי" in html and "2,000" in html and "-500" in html
    assert "data-by-region" in html and "?region=2" in html and "300" in html
