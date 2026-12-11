"""IN-1.20: demand models from the harvest. A batch drafts a model whose
every number rests on a finding of the same batch or a judgement; it lands
as a draft, the machine activates it when its checks pass, and with the
stocks the first gap appears. A standing wave asks for one per section."""
import pytest
from django.contrib.auth.models import User

from industry import compute, harvest, inputs, landing
from industry.harvester.loop import pick
from industry.models import (
    Cell,
    DemandModel,
    EconomyNode,
    GapResult,
    MetricKind,
    Profession,
    Wave,
)

pytestmark = pytest.mark.django_db
SRC = {"ref": "s1", "title": "LFS", "kind": "official_statistics", "tier": "A", "url": "https://example.org/lfs"}


@pytest.fixture
def w(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    dm = MetricKind.objects.create(key="demand_model", name_he="מודל ביקוש", unit="model")
    f = EconomyNode.objects.create(code="F", origin="isic", kind="section", name_he="בינוי")
    p2 = Profession.objects.create(code="2", origin="isco")
    p7 = Profession.objects.create(code="7", origin="isco")
    Profession.objects.create(code="214", parent=p2, origin="isco", name_he="מהנדסים")
    Profession.objects.create(code="711", parent=p7, origin="isco", name_he="בנאים")
    wave = Wave.objects.create(name="מודלי ביקוש", subject_kind="node", subject_depth=0, standing=True,
                               status=Wave.RUNNING, year_from=2025, year_to=2026)
    wave.metrics.set([dm])
    harvest.generate_cells(wave)
    return dict(avi=avi, f=f, wave=wave)


def batch(mix=((("214", 0.2, 1)), ("711", 0.8, 2)), driver_finding=0, name="בינוי: מלמעלה למטה"):
    return {
        "sources": [SRC],
        "findings": [
            {"metric": "employed_count", "subject": {"node": "F"}, "value": 1000, "year_from": 2025,
             "source": "s1", "locator": "table 2.10"},
            {"metric": "employed_count", "subject": {"node": "F", "profession": "214"}, "value": 200,
             "year_from": 2025, "source": "s1", "locator": "table 2.20"},
            {"metric": "employed_count", "subject": {"node": "F", "profession": "711"}, "value": 800,
             "year_from": 2025, "source": "s1", "locator": "table 2.20"},
            {"metric": "employed_count", "subject": {"profession": "214"}, "value": 150, "year_from": 2025,
             "source": "s1", "locator": "table 2.18"},
        ],
        "models": [{
            "node": "F", "name": name, "method": "top_down", "year_from": 2025, "year_to": 2026,
            "drivers": [{"key": "employment", "name": "employed", "unit": "people", "values": [
                {"year": 2025, "value": 1000, "finding": driver_finding},
                {"year": 2026, "value": 1100, "judgement": True, "assumption": "the trend, 10% a year"}]}],
            "rules": [{"driver": "employment", "people_per_unit": 1, "finding": 0}],
            "mix": [{"profession": p, "share": sh, "finding": i} for p, sh, i in mix],
        }],
    }


def test_a_model_from_the_harvest_becomes_the_first_gap(w):
    res = landing.land(batch(), w["avi"])
    assert res["models"] == 1 and res["landed"] == 4 and not res["rejected"]
    m = DemandModel.objects.get()
    assert m.status == DemandModel.DRAFT and m.drafted_by == "agent" and m.role == DemandModel.PRIMARY
    cell = Cell.objects.get(wave=w["wave"], node=w["f"])
    assert harvest.state_of(cell)[0] == Cell.ONE_SOURCE

    inputs.sync_stocks()
    run = compute.compute(2025, 2026)
    m.refresh_from_db()
    assert m.status == DemandModel.ACTIVE and m.checks_passed
    assert harvest.state_of(cell)[0] == Cell.CONFIRMED
    g = GapResult.objects.get(run=run, profession__code="214", node=None, region=None, year=2026)
    assert g.demand == pytest.approx(220) and g.supply == pytest.approx(150)        # 1,100 x 0.2 against 150


def test_a_bad_model_rolls_back_whole_and_the_findings_stay(w):
    res = landing.land(batch(driver_finding=9), w["avi"])
    assert "models" not in res and "did not land" in res["rejected"][0]["reason"]
    assert not DemandModel.objects.exists() and res["landed"] == 4


def test_a_second_model_on_an_active_node_lands_as_a_check(w):
    landing.land(batch(), w["avi"])
    compute.activate_ready_models()
    res = landing.land(batch(name="בינוי: עוד דרך"), w["avi"])
    assert res["models"] == 1
    assert DemandModel.objects.get(name="בינוי: עוד דרך").role == DemandModel.CHECK
    again = landing.land(batch(), w["avi"])
    assert "exists" in again["rejected"][0]["reason"]


def test_a_model_is_a_task_of_its_own():
    cells = [{"id": 1, "metric": "demand_model"}, {"id": 2, "metric": "demand_model"}]
    assert pick(cells, 40) == [1]
    assert pick([{"id": 3, "metric": "wage"}, {"id": 4, "metric": "wage"}], 40) == [3, 4]


def test_the_waves_take_turns(w):
    from industry.models import ResearchTask
    plan = Wave.objects.create(name="גל 1", subject_kind="profession", subject_depth=1, status=Wave.RUNNING, order=1)
    plan.metrics.set([MetricKind.objects.get(key="employed_count")])
    harvest.generate_cells(plan)
    assert harvest.next_cells(1)[0].wave == plan            # nothing ran yet: the plan first
    ResearchTask.objects.create(question="an expert's task, no cells", channel="expert")   # froze all once
    first = harvest.next_cells(1)
    t = ResearchTask.objects.create(question="q", wave=plan)
    t.cells.set(first)
    assert harvest.next_cells(1)[0].wave == w["wave"]       # the plan just had a turn: the demand models now
    t2 = ResearchTask.objects.create(question="q", wave=w["wave"])
    t2.cells.set([Cell.objects.get(wave=w["wave"])])
    assert harvest.next_cells(1)[0].wave == plan
