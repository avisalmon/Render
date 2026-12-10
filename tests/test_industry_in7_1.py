"""IN-7.1 the AI dashboard (spec 5.8): professions by exposure and size with
their AI effect, who shrinks and who grows because of AI in the latest
computation, how many people need each AI skill level, and the highly
exposed professions whose forecast still has no AI effect."""
import pytest
from django.contrib.auth.models import User

from industry import pages
from industry.models import (
    AiEffect,
    AiSkillNeed,
    ComputeRun,
    ComputeSettings,
    DemandResult,
    EconomyNode,
    Finding,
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
    expo = MetricKind.objects.create(key="ai_exposure", name_he="חשיפה", unit="index")
    emp = MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    src = Source.objects.create(kind="international_index", title="ILO", tier="B")
    clerk = Profession.objects.create(code="4110", name_he="פקידים", origin="isco")
    nurse = Profession.objects.create(code="2221", name_he="אחיות", origin="isco")
    dev = Profession.objects.create(code="2512", name_he="מפתחי תוכנה", origin="isco")
    for p, x, n in [(clerk, 0.8, 90000), (nurse, 0.2, 70000), (dev, 0.7, 120000)]:
        Finding.objects.create(metric=expo, profession=p, value=x, source=src, year_from=2024,
                               status=Finding.ACCEPTED, locator="t")
        Finding.objects.create(metric=emp, profession=p, value=n, source=src, year_from=2024,
                               status=Finding.ACCEPTED, locator="t")
    AiEffect.objects.create(profession=clerk, year=2030, effect=-15, mode="automates", judgement=True,
                            assumption="a")
    ComputeSettings.get()
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    node = EconomyNode.objects.create(code="N", origin="isic", kind="section")
    DemandResult.objects.create(run=run, node=node, profession=clerk, scenario=scen, year=2030, before_ai=90000,
                                person_years=76500, ai_effect=-15)
    DemandResult.objects.create(run=run, node=node, profession=nurse, scenario=scen, year=2030, before_ai=70000,
                                person_years=70000)
    SupplyResult.objects.create(run=run, profession=dev, scenario=scen, year=2030, heads=120000,
                                person_years=120000)
    AiSkillNeed.objects.create(profession=dev, ai_level=3, year=2028, share=0.25, judgement=True, assumption="a")
    return dict(reader=reader, clerk=clerk, nurse=nurse, dev=dev)


def test_points_rank_by_exposure_with_people_and_effect(w):
    d = pages.ai_page(w["reader"], 2030)
    assert [p["code"] for p in d["points"]] == ["4110", "2512", "2221"]
    clerk = d["points"][0]
    assert clerk["people"] == 90000 and clerk["effect"] == -15 and clerk["high"]


def test_high_exposure_without_an_effect_is_listed(w):
    d = pages.ai_page(w["reader"], 2030)
    assert [p["code"] for p in d["missing"]] == ["2512"]


def test_shrinkers_come_from_the_computation(w):
    d = pages.ai_page(w["reader"], 2030)
    assert d["shrink"] == [{"code": "4110", "name": "פקידים", "before": 90000, "after": 76500, "change": -13500}]
    assert d["grow"] == []


def test_skill_levels_count_people(w):
    d = pages.ai_page(w["reader"], 2030)
    assert {s["level"]: s["people"] for s in d["skills"]} == {1: 0, 2: 0, 3: 30000}


def test_page_for_members(client, w):
    assert client.get("/industry/ai/").status_code == 403
    client.force_login(w["reader"])
    html = client.get("/industry/ai/?year=2030").content.decode()
    for part in ['id="scatter"', "פקידים", "-13,500", "30,000", "מפתחי תוכנה", "/industry/ai/"]:
        assert part in html, part
