"""IN-3.2: the chain under every number of a profession page (spec 1.5):
demand per model with its AI part, sources and assumptions; supply with
its stock, flows and theirs; a private source stays the admin's."""
import pytest
from django.contrib.auth.models import User

from industry import pages
from industry.models import (
    ComputeRun,
    DemandModel,
    DemandModelSource,
    DemandResult,
    EconomyNode,
    Finding,
    FlowRate,
    GapResult,
    Member,
    MetricKind,
    Profession,
    Scenario,
    Source,
    SupplyResult,
    SupplyStock,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    admin = User.objects.create_superuser("a@example.com", "a@example.com", "x")
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    node = EconomyNode.objects.create(code="F", origin="isic", kind="section", name_he="בינוי")
    emp = MetricKind.objects.create(key="employed_count", name_he="מספר מועסקים", unit="people")
    key = MetricKind.objects.create(key="labour_key_per_billion", name_he="מפתח עבודה", unit="x")
    open_ = Source.objects.create(kind="official_statistics", title="סקר כוח אדם", tier="A", visibility="members")
    secret = Source.objects.create(kind="consultant", title="דוח יועצים סודי", tier="C", visibility="private")
    f_stock = Finding.objects.create(metric=emp, profession=civ, value=12000, source=open_, locator="לוח 4",
                                     status=Finding.ACCEPTED)
    f_key = Finding.objects.create(metric=key, node=node, value=3.1, source=secret, status=Finding.ACCEPTED)
    model = DemandModel.objects.create(node=node, name="תשתיות תחבורה", method="bottom_up", year_from=2025,
                                       year_to=2040, status="active")
    DemandModelSource.objects.create(model=model, finding=f_key)
    SupplyStock.objects.create(profession=civ, year=2024, heads=12000, finding=f_stock)
    FlowRate.objects.create(profession=civ, direction="out", kind="retirement", value=0.03, unit="share_of_stock",
                            year_from=2025, judgement=True, assumption="שיעור הפרישה של מהנדסים בכלל")
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    DemandResult.objects.create(run=run, model=model, node=node, profession=civ, scenario=scen, year=2030,
                                before_ai=14000, person_years=13300, assumption="היקף העבודות: לפי תוכנית החומש")
    SupplyResult.objects.create(run=run, profession=civ, scenario=scen, year=2030, heads=11000, person_years=11000,
                                inflow=600, outflow=360, breakdown={"in:graduates": 600, "out:retirement": 360},
                                assumption="flow retirement: שיעור הפרישה של מהנדסים בכלל")
    GapResult.objects.create(run=run, profession=civ, scenario=scen, year=2030, demand=13300, supply=11000, gap=2300)
    return dict(reader=reader, admin=admin, civ=civ)


def test_the_chain(w):
    c = pages.chain(w["civ"], w["reader"], 2030)
    d = c["demand"][0]
    assert (d["name"], d["method"], d["active"], d["before"], d["after"], d["ai"]) == (
        "תשתיות תחבורה", "מלמטה למעלה", True, 14000, 13300, -700)
    assert d["sources"] == ["מפתח עבודה: מקור פרטי"] and d["notes"] == ["היקף העבודות: לפי תוכנית החומש"]
    s = c["supply"]
    assert (s["heads"], s["inflow"], s["outflow"]) == (11000, 600, 360)
    assert {p["name"]: p["people"] for p in s["parts"]} == {"בוגרים": 600, "פרישה": 360}
    assert c["stocks"][0]["from"] == "סקר כוח אדם, לוח 4"
    assert c["flows"][0]["value"] == "3.0% מהמלאי בשנה" and c["flows"][0]["from"].startswith("הערכה:")
    assert pages.chain(w["civ"], w["admin"], 2030)["demand"][0]["sources"] == ["מפתח עבודה: דוח יועצים סודי"]


def test_the_page_shows_it(client, w):
    client.force_login(w["reader"])
    page = client.get("/industry/professions/2142/?year=2030").content.decode()
    for s in ["איך המספרים של 2030 נבנו", "תשתיות תחבורה", "השפעת AI -700", "סקר כוח אדם, לוח 4", "−360 פרישה",
              "שיעור הפרישה של מהנדסים בכלל"]:
        assert s in page, s
    assert "דוח יועצים סודי" not in page
