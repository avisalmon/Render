"""IN-14.1: the plan builder. A plan of programs and recommendations, and the
national gap with and without it (spec 5.13)."""
import pytest
from django.contrib.auth.models import User

from industry import plans as PL
from industry.models import (
    ComputeRun,
    GapResult,
    ManagedProgram,
    Member,
    Plan,
    Profession,
    Recommendation,
    Scenario,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    expert = User.objects.create_user("e@example.com", "e@example.com", "x")
    Member.objects.create(user=expert, level=Member.DOMAIN_EXPERT)
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    law = Profession.objects.create(code="2611", name_he="עורכי דין", origin="isco")
    nurse = Profession.objects.create(code="2221", name_he="אחיות", origin="isco")
    base = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    for y in (2030, 2035, 2040):
        GapResult.objects.create(run=run, profession=civ, scenario=base, year=y, demand=1, supply=0, gap=1000)
        GapResult.objects.create(run=run, profession=law, scenario=base, year=y, demand=1, supply=0, gap=-500)
        GapResult.objects.create(run=run, profession=nurse, scenario=base, year=y, demand=1, supply=0, gap=400)
    mp = ManagedProgram.objects.create(profession=civ, name="הנדסה אזרחית בצפון", target_per_year=100,
                                       year_from=2026, status="proposed")
    rec = Recommendation.objects.create(run=run, scenario=base, profession=nurse, year=2035, gap=400,
                                        people_per_year=50, start_year=2027)
    return dict(reader=reader, expert=expert, civ=civ, nurse=nurse, law=law, mp=mp, rec=rec)


def test_a_plan_closes_part_of_the_shortage_and_a_surplus_does_not_cancel_it(w):
    plan = Plan.objects.create(name="צפון")
    plan.programs.add(w["mp"])
    plan.recommendations.add(w["rec"])
    data = PL.evaluate(plan, 2035)
    t = {x["year"]: x for x in data["totals"]}
    # civil: cohorts enter 2030 (2026 + 3 + 1), 6 by 2035 = 600; nurses: from 2031, 5 by 2035 = 250
    assert t[2035]["shortage"] == 1400 and t[2035]["after"] == 400 + 150 and t[2035]["closed"] == 850
    assert t[2030]["closed"] == 100                                  # one cohort of civil engineers
    rows = {r["profession"].code: r for r in data["rows"]}
    assert rows["2142"]["adds"] == 600 and rows["2142"]["after"] == 400
    assert rows["2221"]["adds"] == 250 and "2611" not in rows
    t40 = t[2040]
    assert t40["after"] == 0 and t40["closed"] == 1400               # more than the gap closes it, no further


def test_an_expert_builds_a_plan_and_a_reader_reads_it(client, w):
    client.force_login(w["reader"])
    assert "להרכיב תוכנית" in client.get("/industry/plans/").content.decode()
    r = client.post("/industry/plans/", {"name": "x", "programs": [w["mp"].pk]})
    assert r.status_code == 403 and not Plan.objects.exists()
    client.force_login(w["expert"])
    r = client.post("/industry/plans/", {"name": "תשתיות", "programs": [w["mp"].pk], "recs": [w["rec"].pk]})
    plan = Plan.objects.get()
    assert r.status_code == 302 and plan.made_by == w["expert"] and plan.recommendations.count() == 1
    page = client.get(f"/industry/plans/{plan.pk}/").content.decode()
    assert "תשתיות" in page and "עם התוכנית" in page and "850" in page
    client.post(f"/industry/plans/{plan.pk}/", {"name": "תשתיות", "programs": [w["mp"].pk]})
    assert plan.recommendations.count() == 0
    client.force_login(w["reader"])
    assert "תשתיות" in client.get("/industry/plans/").content.decode()
    assert "/industry/plans/" in client.get("/industry/programs/").content.decode()
