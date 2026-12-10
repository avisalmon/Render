"""IN-9.2: a profession on paper (spec 5.10): an A4 PDF with the year's
numbers, the years as a chart and a table, the AI picture, the evidence
with its sources, and a private source still the admin's only."""
import pymupdf
import pytest
from bidi.algorithm import get_display
from django.contrib.auth.models import User

from industry.models import (
    AiEffect,
    ComputeRun,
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
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    admin = User.objects.create_superuser("a@example.com", "a@example.com", "x")
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    expo = MetricKind.objects.create(key="ai_exposure", name_he="חשיפה", unit="index")
    emp = MetricKind.objects.create(key="employment", name_he="מועסקים", unit="people")
    secret = Source.objects.create(kind="consultant", title="דוח סודי", tier="C", visibility="private")
    open_ = Source.objects.create(kind="official", title="סקר כוח אדם", tier="A", visibility="members")
    Finding.objects.create(metric=expo, profession=civ, value=0.3, source=secret, year_from=2024,
                           status=Finding.ACCEPTED)
    f = Finding.objects.create(metric=emp, profession=civ, value=12000, source=open_, year_from=2024,
                               status=Finding.ACCEPTED)
    AiEffect.objects.create(profession=civ, year=2030, effect=-8, mode="augments", finding=f)
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    node = EconomyNode.objects.create(code="F", origin="isic", kind="section")
    for y in range(2025, 2041):
        d = 12000 + 300 * (y - 2025)
        DemandResult.objects.create(run=run, scenario=scen, profession=civ, node=node, year=y, before_ai=d,
                                    person_years=d)
        SupplyResult.objects.create(run=run, scenario=scen, profession=civ, year=y, heads=12000, person_years=12000)
        GapResult.objects.create(run=run, scenario=scen, profession=civ, year=y, demand=12000 + 300 * (y - 2025),
                                 supply=12000, gap=300 * (y - 2025))
    return dict(reader=reader, admin=admin)


def text_of(resp):
    assert resp["Content-Type"] == "application/pdf"
    doc = pymupdf.open(stream=resp.content, filetype="pdf")
    return " ".join(p.get_text() for p in doc)


def has(text, s):
    """Mixed Hebrew and numbers come back in the reader's own order, so a
    phrase is there when each of its words is."""
    return all(w in text or get_display(w, base_dir="R") in text for w in s.split())


def test_the_report_carries_the_profession(client, w):
    client.force_login(w["reader"])
    resp = client.get("/industry/professions/2142/?year=2030&format=pdf")
    assert resp.status_code == 200 and "2142-2030.pdf" in resp["Content-Disposition"]
    t = text_of(resp)
    for s in ["מהנדסי בניין", "בשנת 2030", "13,500", "1,500", "מחסור", "סקר כוח אדם", "מסייע", "ירידה של 8%"]:
        assert has(t, s), s


def test_a_private_source_stays_private(client, w):
    client.force_login(w["reader"])
    t = text_of(client.get("/industry/professions/2142/?format=pdf"))
    assert has(t, "מקור פרטי") and not has(t, "דוח סודי")
    client.force_login(w["admin"])
    assert has(text_of(client.get("/industry/professions/2142/?format=pdf")), "דוח סודי")


def test_a_profession_with_nothing_yet(client, w):
    Profession.objects.create(code="2611", name_he="עורכי דין", origin="isco")
    client.force_login(w["reader"])
    t = text_of(client.get("/industry/professions/2611/?format=pdf"))
    assert has(t, "עוד לא נחקר")


def test_the_page_links_it_and_members_only(client, w):
    assert client.get("/industry/professions/2142/?format=pdf").status_code == 403
    client.force_login(w["reader"])
    assert "format=pdf" in client.get("/industry/professions/2142/").content.decode()


def test_the_sector_report(client, w):
    """IN-9.3: the same paper for a sector, its shortages from the gap map."""
    node = EconomyNode.objects.get(code="F")
    node.name_he = "בינוי"
    node.save()
    GapResult.objects.filter(year=2030).update(node=node)
    client.force_login(w["reader"])
    resp = client.get("/industry/economy/F/?year=2030&format=pdf")
    assert resp.status_code == 200 and "F-2030.pdf" in resp["Content-Disposition"]
    t = text_of(resp)
    for s in ["בינוי", "דוח ענף", "המחסור הגדול בענף", "מהנדסי בניין", "1,500"]:
        assert has(t, s), s
    assert "format=pdf" in client.get("/industry/economy/F/").content.decode()
