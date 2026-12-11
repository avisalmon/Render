"""IN-14.1: the plan builder (data model section 8). A plan of actions, and
the national gap with and without it (spec 5.13)."""
import pytest
from django.contrib.auth.models import User

from industry import plans as PL
from industry.models import (
    ComputeRun,
    GapResult,
    ManagedProgram,
    Member,
    Plan,
    PlanAction,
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
    PlanAction.objects.create(plan=plan, kind="open_program", profession=w["civ"], people_per_year=100,
                              year_from=2026)
    PlanAction.objects.create(plan=plan, kind="open_program", profession=w["nurse"], people_per_year=50,
                              year_from=2027)
    PlanAction.objects.create(plan=plan, kind="immigration", profession=w["law"], people_per_year=999,
                              year_from=2026, status="dropped")
    data = PL.evaluate(plan, 2035)
    t = {x["year"]: x for x in data["totals"]}
    # civil: cohorts enter 2030 (2026 + 3 + 1), 6 by 2035 = 600; nurses: from 2031, 5 by 2035 = 250
    assert t[2035]["shortage"] == 1400 and t[2035]["after"] == 400 + 150 and t[2035]["closed"] == 850
    assert t[2030]["closed"] == 100                                  # one cohort of civil engineers
    rows = {r["profession"].code: r for r in data["rows"]}
    assert rows["2142"]["adds"] == 600 and rows["2142"]["after"] == 400
    assert rows["2221"]["adds"] == 250 and rows["2611"]["adds"] == 0   # dropped counts for nothing
    assert t[2040]["after"] == 0 and t[2040]["closed"] == 1400          # more than the gap closes it, no further


def test_each_kind_starts_to_count_after_its_own_delay(w):
    plan = Plan.objects.create(name="x")
    def a(kind, **kw):
        return PlanAction.objects.create(plan=plan, kind=kind, profession=w["civ"], people_per_year=10,
                                         year_from=2030, **kw)
    assert PL.action_adds(a("immigration"), 2030) == 10
    assert PL.action_adds(a("conversion_route"), 2030) == 0 and PL.action_adds(a("ai_track"), 2031) == 10
    assert PL.action_adds(a("practical_engineer_track"), 2033) == 10   # 2 years + the lag
    assert PL.action_adds(a("open_program", year_to=2031), 2040) == 20  # two intakes only


def test_an_expert_builds_a_plan_and_a_reader_reads_it(client, w):
    client.force_login(w["reader"])
    assert "להרכיב תוכנית" in client.get("/industry/plans/").content.decode()
    assert client.post("/industry/plans/", {"name": "x"}).status_code == 403 and not Plan.objects.exists()
    client.force_login(w["expert"])
    r = client.post("/industry/plans/", {"name": "תשתיות", "description": "צפון"})
    plan = Plan.objects.get()
    assert r.status_code == 302 and plan.owner == w["expert"] and plan.status == "draft"
    url = f"/industry/plans/{plan.pk}/"
    client.post(url, {"act": "from_program", "program": w["mp"].pk})
    client.post(url, {"act": "from_rec", "rec": w["rec"].pk})
    acts = {a.profession.code: a for a in plan.actions.all()}
    assert acts["2142"].managed_program == w["mp"] and acts["2142"].people_per_year == 100
    assert acts["2221"].recommendation == w["rec"] and acts["2221"].year_from == 2027
    page = client.get(url).content.decode()
    assert "תשתיות" in page and "עם התוכנית" in page and "850" in page
    bad = client.post(url, {"act": "add", "kind": "immigration", "profession": "9999", "people_per_year": "5",
                            "year_from": "2027"})
    assert bad.status_code == 200 and "מקצוע קיים" in bad.content.decode()
    client.post(url, {"act": "add", "kind": "immigration", "profession": "2611", "people_per_year": "5",
                      "year_from": "2027", "cost": "1000000", "note": "עלייה"})
    assert plan.actions.get(profession__code="2611").cost == 1_000_000
    client.post(url, {"act": "remove", "action": acts["2221"].pk})
    client.post(url, {"act": "status", "status": "proposed"})
    plan.refresh_from_db()
    assert plan.actions.count() == 2 and plan.status == "proposed"
    client.force_login(w["reader"])
    assert client.post(url, {"act": "status", "status": "agreed"}).status_code == 403
    assert "תשתיות" in client.get("/industry/plans/").content.decode()
    assert "/industry/plans/" in client.get("/industry/programs/").content.decode()
