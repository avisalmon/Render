"""IN-2.1 the economy map and IN-3.1 the profession page (spec 5.3, 5.4), in
the atlas. Members see them; every number shows its source, a private
source only to the admin; what is not known yet says so."""
import pytest
from django.contrib.auth.models import User

from industry import pages
from industry.models import (
    AiEffect,
    Cell,
    ComputeRun,
    DemandModel,
    DemandResult,
    EconomyNode,
    Finding,
    GapResult,
    Member,
    MetricKind,
    Profession,
    Scenario,
    Source,
    SupplyResult,
    Wave,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    emp = MetricKind.objects.create(key="employed_count", name_he="מספר מועסקים", unit="people")
    expo = MetricKind.objects.create(key="ai_exposure", name_he="חשיפה", unit="index")
    f = EconomyNode.objects.create(code="F", name_he="בנייה", origin="isic", kind="section")
    civ = EconomyNode.objects.create(code="42", parent=f, name_he="הנדסה אזרחית", origin="isic", kind="division")
    rail = EconomyNode.objects.create(code="421", parent=civ, name_he="כבישים ומסילות", origin="isic", kind="group")
    q = EconomyNode.objects.create(code="Q", name_he="בריאות", origin="isic", kind="section")
    p2 = Profession.objects.create(code="2", name_he="בעלי מקצועות חופשיים", origin="isco")
    p21 = Profession.objects.create(code="21", parent=p2, name_he="מדע והנדסה", origin="isco")
    civeng = Profession.objects.create(code="2142", parent=p21, name_he="מהנדסי בניין", origin="isco")
    p3 = Profession.objects.create(code="3", name_he="טכנאים", origin="isco")
    cbs = Source.objects.create(kind="official_statistics", title="סקר כוח אדם", url="https://www.cbs.gov.il/x",
                                tier="A", visibility="members")
    secret = Source.objects.create(kind="consultant", title="דוח פנימי", tier="C", visibility="private")
    Finding.objects.create(metric=emp, profession=civeng, value=21400, source=cbs, year_from=2024,
                           status=Finding.ACCEPTED, locator="לוח 2.10", quote="2142 ... 21.4")
    Finding.objects.create(metric=expo, profession=civeng, value=0.31, source=secret, year_from=2024,
                           status=Finding.ACCEPTED, locator="p. 9")
    Finding.objects.create(metric=emp, node=rail, value=9000, source=cbs, year_from=2024, status=Finding.ACCEPTED,
                           locator="לוח 7")
    wave = Wave.objects.create(name="w", order=1, subject_kind="profession", status=Wave.RUNNING)
    Cell.objects.create(wave=wave, metric=emp, profession=civeng, state=Cell.CONFIRMED)
    Cell.objects.create(wave=wave, metric=expo, profession=civeng, state=Cell.EMPTY)
    Cell.objects.create(wave=wave, metric=emp, node=rail, state=Cell.ONE_SOURCE)
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    for y, d, s in [(2025, 23000, 21000), (2030, 27900, 21600), (2035, 30800, 22300)]:
        DemandResult.objects.create(run=run, node=rail, profession=civeng, scenario=scen, year=y, before_ai=d,
                                    person_years=d)
        SupplyResult.objects.create(run=run, profession=civeng, scenario=scen, year=y, heads=s, person_years=s)
        GapResult.objects.create(run=run, profession=civeng, scenario=scen, year=y, demand=d, supply=s, gap=d - s)
    DemandModel.objects.create(node=rail, name="מסילות לפי השקעה", method="top_down", year_from=2025, year_to=2040,
                               status=DemandModel.ACTIVE)
    return dict(avi=avi, reader=reader, f=f, civ=civ, rail=rail, q=q, p2=p2, civeng=civeng, p3=p3, run=run)


def test_parcels_roll_up_people_and_known_share(w):
    roots = {p["code"]: p for p in pages.parcels("profession")}
    assert roots["2"]["people"] == 21400 and roots["2"]["size"] == 21400
    assert roots["2"]["cells"] == 2 and roots["2"]["known"] == 0.5
    assert roots["3"]["people"] == 0 and roots["3"]["size"] == 1 and roots["3"]["cells"] == 0


def test_economy_parcels_go_down_one_level(w):
    (child,) = pages.parcels("node", w["f"])
    assert child["code"] == "42" and child["people"] == 9000 and child["known"] == 1.0


def test_node_page_rolls_demand_up_and_lists_professions(w):
    d = pages.node_page(w["f"], w["avi"], 2035)
    assert d["demand_total"] == 30800
    assert d["children"][0]["demand"] == 30800
    assert d["professions"][0]["profession__code"] == "2142"
    assert [m.name for m in d["models"]] == ["מסילות לפי השקעה"]
    assert d["known_pct"] == 100


def test_profession_page_series_and_gap(w):
    d = pages.profession_page(w["civeng"], w["avi"], 2035)
    assert [s["year"] for s in d["series"]] == [2025, 2030, 2035]
    assert d["at"] == {"year": 2035, "demand": 30800, "supply": 22300, "gap": 8500}
    assert d["sectors"][0]["node__code"] == "421"
    assert d["exposure"]["value"] == 0.31


def test_a_parent_profession_sums_what_is_under_it(w):
    d = pages.profession_page(w["p2"], w["avi"], 2030)
    assert d["at"]["gap"] == 27900 - 21600


def test_private_source_is_hidden_from_a_reader(w):
    mine = pages.profession_page(w["civeng"], w["avi"], 2030)["exposure"]["source"]
    theirs = pages.profession_page(w["civeng"], w["reader"], 2030)["exposure"]["source"]
    assert mine["title"] == "דוח פנימי" and theirs["title"] == "מקור פרטי"


# ------------------------------------------------------------------ pages

def test_pages_are_for_members(client, w):
    for url in ["/industry/economy/", "/industry/economy/F/", "/industry/professions/", "/industry/professions/2142/"]:
        assert client.get(url).status_code == 403, url
    client.force_login(w["reader"])
    for url in ["/industry/economy/", "/industry/economy/F/", "/industry/professions/", "/industry/professions/2142/"]:
        assert client.get(url).status_code == 200, url
    assert client.get("/industry/economy/ZZ/").status_code == 404


def test_profession_page_shows_numbers_with_their_source(client, w):
    client.force_login(w["reader"])
    html = client.get("/industry/professions/2142/?year=2035").content.decode()
    for part in ["מהנדסי בניין", "8,500", "30,800", "22,300", "סקר כוח אדם", "https://www.cbs.gov.il/x",
                 "לוח 2.10", "מקור פרטי", 'id="series"', "כבישים ומסילות"]:
        assert part in html, part
    assert "דוח פנימי" not in html


def test_ai_effect_shows_on_the_profession(client, w):
    AiEffect.objects.create(profession=w["civeng"], year=2035, effect=-4, mode="augments", judgement=True,
                            assumption="low exposure")
    client.force_login(w["avi"])
    html = client.get("/industry/professions/2142/").content.decode()
    assert "-4" in html and "low exposure" in html


def test_node_page_shows_the_trail_children_and_evidence(client, w):
    client.force_login(w["reader"])
    html = client.get("/industry/economy/42/").content.decode()
    for part in ["מפת המשק", "בנייה", "כבישים ומסילות", 'id="parcels"', "מסילות לפי השקעה"]:
        assert part in html, part
    html = client.get("/industry/economy/421/").content.decode()
    assert "לוח 7" in html and "9,000" in html


def test_unknown_says_so(client, w):
    client.force_login(w["reader"])
    html = client.get("/industry/economy/Q/").content.decode()
    assert "עוד לא מחושב" in html and "עוד אין ממצאים מאושרים" in html


def test_a_bad_year_falls_back(client, w):
    client.force_login(w["reader"])
    assert client.get("/industry/professions/2142/?year=abc").status_code == 200
    assert client.get("/industry/professions/2142/?year=1999").status_code == 200


def test_the_menu_leads_to_both(client, w):
    client.force_login(w["reader"])
    html = client.get("/industry/").content.decode()
    assert "/industry/economy/" in html and "/industry/professions/" in html
    assert "/industry/harvest/" not in html  # the board is the admin's


def test_people_come_from_the_level_that_has_them_without_double_count(w):
    emp = MetricKind.objects.get(key="employed_count")
    src = Source.objects.get(title="סקר כוח אדם")
    Finding.objects.create(metric=emp, profession=Profession.objects.get(code="21"),
                           value=50000, source=src, year_from=2024, status=Finding.ACCEPTED, locator="t")
    roots = {p["code"]: p for p in pages.parcels("profession")}
    assert roots["2"]["people"] == 50000  # 21 has its own count; its child 2142 is not added again


def test_the_parcels_note_is_not_printed(client, w):
    client.force_login(w["reader"])
    assert "The atlas map" not in client.get("/industry/professions/").content.decode()
