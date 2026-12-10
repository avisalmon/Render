"""IN-4.1 the gap map (spec 5.5): the largest shortages and surpluses of the
latest computation, ranked, for a year, a scope (national or a sector) and
a scenario; each with its trend, what drives it (demand growth, retirement,
AI), how sure it is (coverage, flags) and what trains for it."""
import pytest
from django.contrib.auth.models import User

from industry import pages
from industry.models import (
    ComputeRun,
    DemandResult,
    EconomyNode,
    GapResult,
    Member,
    Profession,
    ProgramMapping,
    Scenario,
    StudyField,
    SupplyResult,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    rail = EconomyNode.objects.create(code="421", name_he="מסילות", origin="isic", kind="group")
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    law = Profession.objects.create(code="2611", name_he="עורכי דין", origin="isco")
    base = Scenario.objects.create(name="בסיס", baseline=True)
    hidden = Scenario.objects.create(name="פנימי", visibility="private")
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    for y, d, s, b in [(2025, 23000, 21000, 23000), (2030, 27900, 21600, 29000)]:
        DemandResult.objects.create(run=run, node=rail, profession=civ, scenario=base, year=y, before_ai=b,
                                    person_years=d)
        SupplyResult.objects.create(run=run, profession=civ, scenario=base, year=y, heads=s, person_years=s,
                                    breakdown={"out:retirement": 400})
        GapResult.objects.create(run=run, profession=civ, scenario=base, year=y, demand=d, supply=s, gap=d - s,
                                 coverage=0.6)
        GapResult.objects.create(run=run, profession=civ, node=rail, scenario=base, year=y, demand=d, supply=s,
                                 gap=d - s, coverage=1.0)
        GapResult.objects.create(run=run, profession=law, scenario=base, year=y, demand=60000, supply=64000,
                                 gap=-4000)
    sf = StudyField.objects.create(code="engineering", name_he="הנדסה ואדריכלות")
    ProgramMapping.objects.create(a360_program="p1", study_field=sf, profession=civ, judgement=True,
                                  assumption="field matrix")
    return dict(avi=avi, reader=reader, rail=rail, civ=civ, law=law, base=base, hidden=hidden, run=run)


def test_shortages_and_surpluses_are_ranked_with_their_drivers(w):
    d = pages.gap_map(w["avi"], 2030)
    (short,) = d["shortages"]
    assert short["code"] == "2142" and short["gap"] == 6300
    assert short["growth"] == 27900 - 23000
    assert short["retirement"] == 800          # two years of 400 up to 2030
    assert short["ai"] == 1100                 # demand before AI minus after
    assert short["coverage"] == 60 and short["fields"] == ["הנדסה ואדריכלות"]
    assert [t["year"] for t in short["trend"]] == [2025, 2030]
    (plus,) = d["surpluses"]
    assert plus["code"] == "2611" and plus["gap"] == -4000
    assert d["total"] == {"shortage": 6300, "surplus": 4000, "professions": 2}


def test_a_sector_scope_shows_only_its_gap(w):
    d = pages.gap_map(w["avi"], 2030, scope=w["rail"])
    assert [g["code"] for g in d["shortages"]] == ["2142"] and d["surpluses"] == []
    assert d["shortages"][0]["coverage"] == 100
    assert [n.code for n in d["scopes"]] == ["421"]


def test_a_private_scenario_is_the_admins(w):
    assert w["hidden"] in pages.gap_map(w["avi"], 2030)["scenarios"]
    assert w["hidden"] not in pages.gap_map(w["reader"], 2030)["scenarios"]


def test_no_run_yet_says_so(client, w):
    ComputeRun.objects.all().delete()
    client.force_login(w["reader"])
    html = client.get("/industry/gaps/").content.decode()
    assert "עוד אין פערים מחושבים" in html


def test_page_for_members(client, w):
    assert client.get("/industry/gaps/").status_code == 403
    client.force_login(w["reader"])
    r = client.get("/industry/gaps/?year=2030&scope=421")
    html = r.content.decode()
    assert r.status_code == 200
    for part in ["מהנדסי בניין", "6,300", 'id="bars"', "גידול בביקוש 4,900", "הנדסה ואדריכלות"]:
        assert part in html, part
    assert "/industry/gaps/" in client.get("/industry/").content.decode()


def test_reader_cannot_pick_a_private_scenario_by_id(client, w):
    client.force_login(w["reader"])
    r = client.get(f"/industry/gaps/?scenario={w['hidden'].pk}")
    assert r.status_code == 200 and "6,300" in r.content.decode()  # falls back to the baseline
