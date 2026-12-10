"""IN-1.9: demand, supply, AI, eligibility and the gap (data model sections 4 to 7 and 14).

The numbers here are invented for the tests: a rail sector, civil engineers
and a tunnelling speciality under them. Every result is one expected number
with its assumption; the machine activates a model when its checks pass;
the flags catch what is weak."""
import json

import pytest
from django.contrib.auth.models import User

from industry import compute
from industry.models import (AiEffect, ComputeRun, DemandModel, DemandModelSource, DemandResult, DriverSeries,
                             DriverValue, EconomyNode, EligibilityLimit, Finding, Flag, FlowRate, GapResult,
                             GroupEligibility, Member, MetricKind, MixShare, PopulationGroup, Profession,
                             ProgramMapping, Scenario, ScenarioOverride, Source, StaffingRule, StudyField,
                             SupplyResult, SupplyStock)

pytestmark = pytest.mark.django_db
TOKEN = "t-compute-0123456789"
J = "application/json"
Y0, Y1 = 2026, 2028


@pytest.fixture
def w(db, settings):
    settings.INDUSTRY_AGENT_TOKEN = TOKEN
    User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    src = Source.objects.create(kind="ministry", title="Plan", tier="B", url="https://example.org")
    people = MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    for key, unit in [("ai_exposure", "index"), ("graduates", "people"), ("field_to_occupation_share", "share"),
                      ("heads_per_person_year", "ratio")]:
        MetricKind.objects.create(key=key, name_he=key, unit=unit)
    fnd = Finding.objects.create(metric=people, value=1, source=src, year_from=2025, locator="p. 1",
                                 status=Finding.ACCEPTED)
    p2 = Profession.objects.create(code="2", origin="isco")
    p21 = Profession.objects.create(code="21", parent=p2, origin="isco")
    p214 = Profession.objects.create(code="214", parent=p21, origin="isco")
    civil = Profession.objects.create(code="2142", parent=p214, origin="isco", name_en="Civil engineers")
    tunnel = Profession.objects.create(code="2142.1", parent=civil, origin="ours", name_en="Tunnelling engineers")
    tech = Profession.objects.create(code="3112", parent=p2, origin="isco", name_en="Civil technicians")
    boss = Profession.objects.create(code="1323", parent=p2, origin="isco", name_en="Construction managers")
    sec = EconomyNode.objects.create(code="F", origin="isic", kind="section")
    other = EconomyNode.objects.create(code="C", origin="isic", kind="section")
    div = EconomyNode.objects.create(code="42", parent=sec, origin="isic", kind="division")
    rail = EconomyNode.objects.create(code="F42-rail", parent=div, origin="ours", kind="sub_sector")
    return dict(src=src, people=people, fnd=fnd, civil=civil, tunnel=tunnel, tech=tech, boss=boss, sec=sec,
                other=other, div=div, rail=rail, p214=p214)


def model(w, node=None, role=DemandModel.PRIMARY, status=DemandModel.ACTIVE, method="bottom_up", name="rail"):
    return DemandModel.objects.create(node=node or w["rail"], name=name, method=method, role=role,
                                      year_from=Y0, year_to=Y1, status=status)


def km(w, m, values=(10, 12, 14), key="km"):
    d = DriverSeries.objects.create(model=m, key=key, name="kilometres under construction", unit="km")
    for y, v in zip(range(Y0, Y1 + 1), values):
        DriverValue.objects.create(series=d, year=y, value=v, finding=w["fnd"])
    return d


def rule(w, m, d, prof, ppu, **kw):
    return StaffingRule.objects.create(model=m, driver=d, profession=prof, people_per_unit=ppu,
                                       finding=kw.pop("finding", w["fnd"]), **kw)


def stock(w, prof, heads, node=None, year=2025, **kw):
    return SupplyStock.objects.create(profession=prof, node=node, year=year, heads=heads,
                                      finding=kw.pop("finding", w["fnd"]), **kw)


def gap(run, prof, node=None, year=Y0):
    return GapResult.objects.get(run=run, profession=prof, node=node, year=year)


# --- the machine activates a model when its checks pass ----------------------------------------------------

def test_a_draft_whose_checks_pass_is_activated_by_the_machine(w):
    m = model(w, status=DemandModel.DRAFT)
    rule(w, m, km(w, m), w["civil"], 2)
    assert [x.pk for x in compute.activate_ready_models()] == [m.pk]
    m.refresh_from_db()
    assert m.status == DemandModel.ACTIVE and m.activated_by == "machine" and m.checks_passed


def test_a_draft_with_holes_stays_a_draft_and_says_why(w):
    m = model(w, status=DemandModel.DRAFT)
    d = km(w, m, values=(10, 12))                     # 2028 is missing
    rule(w, m, d, None, 100)                          # split by a mix that adds up to 0.7
    MixShare.objects.create(model=m, profession=w["civil"], share=0.7, finding=w["fnd"])
    StaffingRule.objects.create(model=m, driver=d, profession=w["tech"], people_per_unit=1)  # rests on nothing
    assert compute.activate_ready_models() == []
    m.refresh_from_db()
    assert m.status == DemandModel.DRAFT and not m.checks_passed
    assert "2028" in m.checks_note and "0.70" in m.checks_note and "rests on nothing" in m.checks_note


# --- demand ---------------------------------------------------------------------------------------------------

def test_demand_from_a_driver_with_factors_and_the_ai_effect(w):
    m = model(w)
    rule(w, m, km(w, m), w["civil"], 2, cover_factor=1.2)
    AiEffect.objects.create(profession=w["civil"], year=2026, effect=-10, judgement=True,
                            assumption="design tools take a tenth of the drafting")
    run = compute.compute(Y0, Y1)
    r = DemandResult.objects.get(run=run, profession=w["civil"], year=2026)
    assert r.before_ai == pytest.approx(24) and r.person_years == pytest.approx(21.6) and r.ai_effect == -10
    assert "a tenth of the drafting" in r.assumption
    assert DemandResult.objects.get(run=run, profession=w["civil"], year=2028).person_years == pytest.approx(
        14 * 2 * 1.2 * 0.9)


def test_a_monthly_driver_gives_the_yearly_average_and_the_peak(w):
    m = model(w)
    d = DriverSeries.objects.create(model=m, key="workers_on_site", name="x", unit="sites")
    for month in range(1, 13):
        DriverValue.objects.create(series=d, year=2026, month=month, value=24 if month == 6 else 12,
                                   finding=w["fnd"])
    rule(w, m, d, w["civil"], 1)
    run = compute.compute(2026, 2026)
    r = DemandResult.objects.get(run=run, profession=w["civil"], year=2026)
    assert r.person_years == pytest.approx(13) and r.peak == pytest.approx(24)


def test_mix_split_and_span_of_control(w):
    m = model(w)
    rule(w, m, km(w, m), None, 100)
    MixShare.objects.create(model=m, profession=w["civil"], share=0.25, finding=w["fnd"])
    MixShare.objects.create(model=m, profession=w["tech"], share=0.75, finding=w["fnd"])
    StaffingRule.objects.create(model=m, driver_profession=w["tech"], profession=w["boss"], people_per_unit=1 / 8,
                                finding=w["fnd"])
    run = compute.compute(2026, 2026)
    got = {r.profession_id: r.person_years for r in DemandResult.objects.filter(run=run)}
    assert got[w["civil"].pk] == pytest.approx(250) and got[w["tech"].pk] == pytest.approx(750)
    assert got[w["boss"].pk] == pytest.approx(750 / 8)


def test_a_published_model_takes_its_findings_as_they_are(w):
    m = model(w, method="published")
    f = Finding.objects.create(metric=w["people"], profession=w["civil"], value=900, source=w["src"],
                               year_from=2026, year_to=2028, locator="table 2", status=Finding.ACCEPTED)
    DemandModelSource.objects.create(model=m, finding=f)
    run = compute.compute(Y0, Y1)
    assert DemandResult.objects.get(run=run, profession=w["civil"], year=2027).person_years == 900


def test_a_scenario_changes_only_its_own_numbers(w):
    m = model(w)
    d = km(w, m)
    rule(w, m, d, w["civil"], 2)
    fast = Scenario.objects.create(name="faster building")
    v = DriverValue.objects.get(series=d, year=2026)
    ScenarioOverride.objects.create(scenario=fast, target_kind="driver_value", target_id=v.pk, mode="multiply",
                                    value=1.5, judgement=True, assumption="a third line is approved")
    run = compute.compute(2026, 2026, [compute.baseline(), fast])
    got = {r.scenario_id: r.person_years for r in DemandResult.objects.filter(run=run, profession=w["civil"])}
    assert got[compute.baseline().pk] == pytest.approx(20) and got[fast.pk] == pytest.approx(30)


# --- supply ---------------------------------------------------------------------------------------------------

def test_supply_is_carried_forward_with_its_flows(w):
    stock(w, w["civil"], 1000)
    FlowRate.objects.create(profession=w["civil"], direction="in", kind="immigration", value=50, year_from=2026,
                            finding=w["fnd"])
    FlowRate.objects.create(profession=w["civil"], direction="out", kind="retirement", value=0.02,
                            unit="share_of_stock", year_from=2026, finding=w["fnd"])
    run = compute.compute(2026, 2027)
    s26 = SupplyResult.objects.get(run=run, profession=w["civil"], node=None, year=2026)
    assert s26.heads == pytest.approx(1030) and s26.inflow == 50 and s26.outflow == pytest.approx(20)
    assert s26.breakdown == {"in:immigration": 50, "out:retirement": pytest.approx(20)}
    s27 = SupplyResult.objects.get(run=run, profession=w["civil"], node=None, year=2027)
    assert s27.heads == pytest.approx(1030 + 50 - 0.02 * 1030)


def test_person_years_from_the_ratio(w):
    stock(w, w["civil"], 1200, year=2026)
    Finding.objects.create(metric=MetricKind.objects.get(key="heads_per_person_year"), profession=w["civil"],
                           value=1.2, source=w["src"], year_from=2025, locator="p. 3", status=Finding.ACCEPTED)
    run = compute.compute(2026, 2026)
    assert SupplyResult.objects.get(run=run, profession=w["civil"]).person_years == pytest.approx(1000)


def test_graduates_come_through_the_program_mapping_after_the_lag(w):
    stock(w, w["civil"], 1000)
    field = StudyField.objects.create(code="eng", name_he="הנדסה")
    Finding.objects.create(metric=MetricKind.objects.get(key="graduates"), a360_program="P17", value=100,
                           source=w["src"], year_from=2025, locator="row 17", status=Finding.ACCEPTED)
    ProgramMapping.objects.create(a360_program="P17", study_field=field, profession=w["civil"], share_entering=0.5,
                                  basis="program_outcome", finding=w["fnd"])
    run = compute.compute(2026, 2026)
    s = SupplyResult.objects.get(run=run, profession=w["civil"], node=None, year=2026)
    assert s.heads == pytest.approx(1050) and s.breakdown == {"in:graduates_mapped": 50}


def test_eligibility_limits_the_supply_of_a_node(w):
    haredi = PopulationGroup.objects.create(key="haredi_men", name_he="גברים חרדים")
    general = PopulationGroup.objects.create(key="general", name_he="כלל")
    lim = EligibilityLimit.objects.create(node=w["div"], kind="security_clearance", finding=w["fnd"])
    GroupEligibility.objects.create(limit=lim, population_group=haredi, share=0.1, judgement=True,
                                    assumption="few serve in the army")
    stock(w, w["civil"], 100, node=w["rail"], year=2026, population_group=haredi)
    stock(w, w["civil"], 200, node=w["rail"], year=2026, population_group=general)
    run = compute.compute(2026, 2026)
    s = SupplyResult.objects.get(run=run, profession=w["civil"], node=w["rail"])
    assert s.heads == pytest.approx(210) and "eligible share 0.10" in s.assumption


# --- the gap --------------------------------------------------------------------------------------------------

def test_the_gap_at_the_lowest_profession_with_both_sides_and_its_coverage(w):
    m = model(w)
    rule(w, m, km(w, m), w["tunnel"], 30)                    # demand for tunnelling engineers: 300 in 2026
    stock(w, w["civil"], 250, node=w["rail"], year=2026)      # supply is only counted for civil engineers
    stock(w, w["civil"], 1000, year=2026)                     # national
    stock(w, w["civil"], 750, node=w["other"], year=2026)     # three quarters work outside the modelled sector
    run = compute.compute(2026, 2026)
    sector = gap(run, w["civil"], node=w["rail"])
    assert (sector.demand, sector.supply, sector.gap) == (pytest.approx(300), pytest.approx(250), pytest.approx(50))
    national = gap(run, w["civil"])
    assert national.gap == pytest.approx(300 - 1000) and national.coverage == pytest.approx(0.25)
    assert Flag.objects.filter(run=run, kind="partial_coverage", profession=w["civil"]).exists()


def test_drafts_and_checks_are_not_added_up_and_a_check_that_disagrees_is_flagged(w):
    prim = model(w)
    rule(w, prim, km(w, prim), w["civil"], 2)
    chk = model(w, role=DemandModel.CHECK, name="ratio check")
    rule(w, chk, km(w, chk, key="km2"), w["civil"], 3)        # half as much again
    draft = model(w, status=DemandModel.DRAFT, name="draft")
    StaffingRule.objects.create(model=draft, driver=km(w, draft, key="km3"), profession=w["civil"],
                                people_per_unit=5)              # rests on nothing: stays a draft
    stock(w, w["civil"], 15, node=w["rail"], year=2026)
    run = compute.compute(2026, 2026)
    assert gap(run, w["civil"], node=w["rail"]).demand == pytest.approx(20)
    assert Flag.objects.filter(run=run, kind="check_disagrees").count() == 1


# --- flags ----------------------------------------------------------------------------------------------------

def test_the_flags(w):
    exposure = MetricKind.objects.get(key="ai_exposure")
    a = model(w, node=w["div"], name="division")
    rule(w, a, km(w, a), w["civil"], 1)
    b = model(w, name="rail line")
    rule(w, b, km(w, b), w["civil"], 1, finding=None, judgement=True, assumption="one per km, a guess")
    Finding.objects.create(metric=exposure, profession=w["civil"], value=0.7, source=w["src"], year_from=2025,
                           locator="annex", status=Finding.ACCEPTED)
    FlowRate.objects.create(profession=w["civil"], direction="in", kind="licences", value=10, year_from=2026,
                            finding=w["fnd"])
    FlowRate.objects.create(profession=w["civil"], direction="in", kind="graduates", value=10, year_from=2026,
                            finding=w["fnd"])
    share = MetricKind.objects.get(key="field_to_occupation_share")
    field = StudyField.objects.create(code="eng", name_he="הנדסה")
    for p, v in [(w["civil"], 0.7), (w["tech"], 0.5)]:
        Finding.objects.create(metric=share, study_field=field, profession=p, value=v, source=w["src"],
                               year_from=2024, locator="t1", status=Finding.ACCEPTED)
    old = Finding.objects.create(metric=w["people"], value=5, source=w["src"], year_from=2015, locator="p",
                                 status=Finding.ACCEPTED)
    stock(w, w["tech"], 10, finding=old)
    run = compute.compute(2026, 2026)
    kinds = set(Flag.objects.filter(run=run).values_list("kind", flat=True))
    assert {"double_count", "judgement_without_source", "high_exposure_no_ai_effect", "double_inflow",
            "shares_exceed_one", "stale_source", "unmapped_supply", "empty_coverage"} <= kinds
    assert Flag.objects.get(run=run, kind="empty_coverage").node == w["other"]   # F has a model under it, C not


def test_a_run_is_reproducible_by_its_fingerprint(w):
    m = model(w)
    rule(w, m, km(w, m), w["civil"], 2)
    one, two = compute.compute(2026, 2026), compute.compute(2026, 2026)
    assert one.fingerprint == two.fingerprint and one.status == ComputeRun.DONE
    StaffingRule.objects.update(people_per_unit=3)
    assert compute.compute(2026, 2026).fingerprint != one.fingerprint


# --- the API --------------------------------------------------------------------------------------------------

def test_compute_through_the_api_and_results_are_read_only(w, client):
    m = model(w)
    rule(w, m, km(w, m), w["civil"], 2)
    h = {"HTTP_AUTHORIZATION": f"Bearer {TOKEN}"}
    r = client.post("/industry/api/compute/", json.dumps({"year_from": 2026, "year_to": 2027}), content_type=J, **h)
    assert r.status_code == 201 and r.json()["status"] == "done"
    assert client.post("/industry/api/compute/", json.dumps({"year_from": 2030, "year_to": 2026}),
                       content_type=J, **h).status_code == 400
    rows = client.get("/industry/api/demand-results/", **h).json()
    assert len(rows if isinstance(rows, list) else rows["results"]) == 2
    assert client.post("/industry/api/gap-results/", json.dumps({}), content_type=J, **h).status_code == 405
    assert client.post("/industry/api/staffing-rules/", json.dumps(
        {"model": m.pk, "profession": w["tech"].pk, "people_per_unit": 1, "judgement": True, "assumption": "x"}),
        content_type=J, **h).status_code == 201


def test_a_reader_cannot_compute(w, client):
    u = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=u, level="reader")
    client.force_login(u)
    assert client.post("/industry/api/compute/", "{}", content_type=J).status_code == 403
    assert client.get("/industry/api/gap-results/").status_code == 200
