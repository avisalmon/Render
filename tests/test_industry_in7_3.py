"""IN-7.3: the AI dashboard by education level. A skill need or an AI effect
researched for the level wins over the profession-wide one; the workforce,
the entrants and the movers narrow to the level."""
import pytest

from industry import pages
from industry.models import AiEffect, AiSkillNeed, ComputeRun, Level, Scenario, SupplyResult
from tests.test_industry_in7_1 import w  # noqa: F401

pytestmark = pytest.mark.django_db


@pytest.fixture
def lv(w):  # noqa: F811
    pe = Level.objects.create(key="practical_engineer", name_he="הנדסאי", order=3)
    ba = Level.objects.create(key="bachelor", name_he="תואר ראשון", order=4)
    run, scen = ComputeRun.objects.get(), Scenario.objects.get()
    SupplyResult.objects.filter(profession=w["dev"]).delete()
    SupplyResult.objects.create(run=run, profession=w["dev"], level=pe, scenario=scen, year=2030, heads=20000,
                                person_years=20000, inflow=1000)
    SupplyResult.objects.create(run=run, profession=w["dev"], level=ba, scenario=scen, year=2030, heads=100000,
                                person_years=100000, inflow=6000)
    return dict(pe=pe, ba=ba)


def test_a_need_for_the_level_wins_and_the_workforce_narrows(w, lv):  # noqa: F811
    AiSkillNeed.objects.create(profession=w["dev"], level=lv["pe"], ai_level=3, year=2030, share=0.1,
                               judgement=True, assumption="few practical engineers build models")
    by = {s["level"]: s for s in pages.ai_page(w["reader"], 2030, level=lv["pe"])["skills"]}
    assert by[3]["people"] == 2000 and by[3]["entrants"] == 100          # 0.1 of 20,000 and of 1,000
    by = {s["level"]: s for s in pages.ai_page(w["reader"], 2030, level=lv["ba"])["skills"]}
    assert by[3]["people"] == 25000                                       # the profession-wide 0.25
    whole = {s["level"]: s for s in pages.ai_page(w["reader"], 2030)["skills"]}
    assert whole[3]["people"] == 30000          # no level: the level-specific need is not mixed in


def test_an_effect_for_the_level_replaces_the_general_one(w, lv):  # noqa: F811
    AiEffect.objects.create(profession=w["clerk"], level=lv["pe"], year=2030, effect=-40, judgement=True,
                            assumption="b")
    pts = {p["code"]: p for p in pages.ai_page(w["reader"], 2030, level=lv["pe"])["points"]}
    assert pts["4110"]["effect"] == -40
    pts = {p["code"]: p for p in pages.ai_page(w["reader"], 2030)["points"]}
    assert pts["4110"]["effect"] == -15


def test_the_level_selector(client, w, lv):  # noqa: F811
    client.force_login(w["reader"])
    page = client.get("/industry/ai/?year=2030").content.decode()
    assert "data-ai-level" in page and "הנדסאי" in page
    assert client.get("/industry/ai/?year=2030&level=practical_engineer").status_code == 200
