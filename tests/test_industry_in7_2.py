"""IN-7.2: the AI dashboard by sector, and skill needs as training numbers
(retraining the workforce against new entrants a year); a need researched
for several years counts once."""
import pytest

from industry import pages
from industry.models import AiSkillNeed, ComputeRun, EconomyNode, Scenario, SupplyResult
from tests.test_industry_in7_1 import w  # noqa: F401

pytestmark = pytest.mark.django_db


def test_a_need_counts_once_whatever_its_years(w):  # noqa: F811
    AiSkillNeed.objects.create(profession=w["dev"], ai_level=3, year=2030, share=0.5, judgement=True, assumption="b")
    AiSkillNeed.objects.create(profession=w["dev"], ai_level=3, year=2035, share=0.9, judgement=True, assumption="c")
    skills = {s["level"]: s["people"] for s in pages.ai_page(w["reader"], 2030)["skills"]}
    assert skills[3] == 60000  # the 2030 need, not 2028 + 2030


def test_training_numbers(w):  # noqa: F811
    SupplyResult.objects.filter(profession=w["dev"]).update(inflow=8000)
    s3 = next(s for s in pages.ai_page(w["reader"], 2030)["skills"] if s["level"] == 3)
    assert (s3["people"], s3["entrants"], s3["retrain"]) == (30000, 2000, 28000)


def test_by_sector(client, w):  # noqa: F811
    run, scen = ComputeRun.objects.get(), Scenario.objects.get()
    from industry.models import DemandResult, GapResult
    other = EconomyNode.objects.create(code="J", origin="isic", kind="section", name_he="מידע ותקשורת")
    DemandResult.objects.create(run=run, node=other, profession=w["dev"], scenario=scen, year=2030,
                                before_ai=40000, person_years=40000)
    GapResult.objects.create(run=run, profession=w["dev"], node=other, scenario=scen, year=2030, demand=1, supply=0,
                             gap=1)
    d = pages.ai_page(w["reader"], 2030, scope=other)
    assert [p["code"] for p in d["points"]] == ["2512"] and d["shrink"] == []
    assert next(s for s in d["skills"] if s["level"] == 3)["people"] == 10000  # 0.25 of the sector's 40,000
    client.force_login(w["reader"])
    page = client.get("/industry/ai/?year=2030&scope=J").content.decode()
    assert 'name="scope"' in page and "מידע ותקשורת" in page and "פקידים" not in page
