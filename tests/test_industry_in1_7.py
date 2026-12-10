"""IN-1.7: harvest tracking (spec chapter 4, 4.1; data model section 13).

Cells come from a wave's definition, never typed; their state comes from
the accepted findings; a wave closes itself when its exit criterion is met
and the next one starts; the PC gets the weakest cells, reports a heartbeat
with token samples, and reads its budget."""
import pytest
from django.contrib.auth.models import User

from industry import harvest
from industry.models import (Cell, Finding, HarvestBudget, Heartbeat, MetricKind, Profession, ResearchTask, Source,
                             UsageSample, Wave, WaveSnapshot)

pytestmark = pytest.mark.django_db
TOKEN = "t-harvest-0123456789"
J = "application/json"


@pytest.fixture
def w(db, settings):
    settings.INDUSTRY_AGENT_TOKEN = TOKEN
    User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    emp = MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    ai = MetricKind.objects.create(key="ai_exposure", name_he="חשיפה", unit="index")
    root = Profession.objects.create(code="2", name_en="Professionals", origin="isco")
    mid = Profession.objects.create(code="21", parent=root, origin="isco")
    minor = Profession.objects.create(code="214", parent=mid, origin="isco")
    units = [Profession.objects.create(code=c, parent=minor, origin="isco", name_en=c) for c in ["2141", "2142", "2143"]]
    w1 = Wave.objects.create(name="wave 1", order=1, subject_kind="profession", subject_depth=3, status=Wave.RUNNING,
                             year_from=2022, year_to=2025, exit_share=0.6)
    w1.metrics.set([emp, ai])
    w2 = Wave.objects.create(name="wave 2", order=2, subject_kind="profession", subject_depth=3, status=Wave.PLANNED)
    w2.metrics.set([emp])
    a = Source.objects.create(kind="official_statistics", title="LFS", tier="A")
    c = Source.objects.create(kind="consultant", title="Report C", tier="C")
    c2 = Source.objects.create(kind="consultant", title="Report C2", tier="C")
    return dict(emp=emp, ai=ai, units=units, w1=w1, w2=w2, a=a, c=c, c2=c2)


def f(w, prof, value, src, metric="emp", **kw):
    return Finding.objects.create(metric=w[metric], profession=prof, value=value, source=src, year_from=2023,
                                  status=Finding.ACCEPTED, **kw)


def test_cells_are_generated_from_the_wave_once(w):
    assert harvest.generate_cells(w["w1"]) == 6  # 3 unit groups x 2 metrics
    assert harvest.generate_cells(w["w1"]) == 0
    assert Cell.objects.filter(wave=w["w1"], state=Cell.EMPTY).count() == 6


def test_states_follow_the_findings(w):
    harvest.generate_cells(w["w1"])
    u1, u2, u3 = w["units"]
    f(w, u1, 100, w["a"])                          # tier A: confirmed
    f(w, u2, 100, w["c"]); f(w, u2, 160, w["c2"])  # two sources far apart: disputed
    Finding.objects.create(metric=w["emp"], profession=u3, value=50, judgement=True, assumption="guess",
                           year_from=2023, status=Finding.ACCEPTED)  # judgement only
    f(w, u1, 0.4, w["c"], metric="ai")             # one source
    f(w, u2, 0.4, w["c"], metric="ai"); f(w, u2, 0.42, w["c2"], metric="ai")  # two agree: confirmed
    harvest.refresh()
    st = {(c.profession.code, c.metric.key): c.state for c in Cell.objects.filter(wave=w["w1"])}
    assert st[("2141", "employed_count")] == Cell.CONFIRMED
    assert st[("2142", "employed_count")] == Cell.DISPUTED
    assert st[("2143", "employed_count")] == Cell.JUDGEMENT
    assert st[("2141", "ai_exposure")] == Cell.ONE_SOURCE
    assert st[("2142", "ai_exposure")] == Cell.CONFIRMED
    assert st[("2143", "ai_exposure")] == Cell.EMPTY


def test_a_preferred_finding_settles_a_dispute(w):
    harvest.generate_cells(w["w1"])
    u2 = w["units"][1]
    f(w, u2, 100, w["c"]); f(w, u2, 160, w["c2"], preferred=True, preferred_reason="newer table")
    harvest.refresh()
    assert Cell.objects.get(wave=w["w1"], profession=u2, metric=w["emp"]).state == Cell.ONE_SOURCE


def test_not_found_is_a_state_of_its_own(w):
    harvest.generate_cells(w["w1"])
    cell = Cell.objects.get(wave=w["w1"], profession=w["units"][2], metric=w["ai"])
    t = ResearchTask.objects.create(question="x", status=ResearchTask.NOT_FOUND)
    t.cells.add(cell)
    harvest.refresh()
    cell.refresh_from_db()
    assert cell.state == Cell.NOT_FOUND


def test_a_wave_closes_itself_and_the_next_starts(w):
    harvest.generate_cells(w["w1"])
    for u in w["units"]:
        f(w, u, 100, w["a"])
    f(w, w["units"][0], 0.4, w["a"], metric="ai")  # 4 of 6 filled: above the 0.6 exit share
    harvest.refresh()
    w["w1"].refresh_from_db(); w["w2"].refresh_from_db()
    assert w["w1"].status == Wave.COMPLETE and w["w1"].completed_at
    assert w["w2"].status == Wave.RUNNING
    assert Cell.objects.filter(wave=w["w2"]).count() == 3
    snap = WaveSnapshot.objects.get(wave=w["w1"])
    assert snap.confirmed == 4 and snap.empty == 2 and snap.exit_met


def test_refresh_twice_a_day_keeps_one_snapshot(w):
    harvest.refresh(); harvest.refresh()
    assert WaveSnapshot.objects.filter(wave=w["w1"]).count() == 1


def test_next_cells_skips_what_a_task_is_working_on(client, w):
    harvest.refresh()
    first = harvest.next_cells(2)
    t = ResearchTask.objects.create(question="x", status=ResearchTask.RUNNING)
    t.cells.add(first[0])
    r = client.get("/industry/api/harvest/next/?limit=10", HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    assert r.status_code == 200
    ids = [c["id"] for c in r.json()]
    assert first[0].pk not in ids and len(ids) == 5
    assert r.json()[0]["subject"]["profession"] in {"2141", "2142", "2143"}


def test_heartbeat_with_usage_samples(client, w):
    body = {"state": "running", "reason": "wave 1 task", "window": "night",
            "usage": [{"start": "2026-12-10T00:00:00+02:00", "end": "2026-12-10T00:05:00+02:00",
                       "window": "night", "harvester": 1200, "all": 1500}]}
    r = client.post("/industry/api/harvest/heartbeat/", body, content_type=J, HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    assert r.status_code == 201 and r.json()["samples"] == 1 and r.json()["paused"] is False
    client.post("/industry/api/harvest/heartbeat/", body, content_type=J, HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    assert UsageSample.objects.count() == 1  # the same interval is not counted twice
    assert Heartbeat.objects.count() == 2


def test_budget_has_two_windows_and_pause_reaches_the_pc(client, w):
    r = client.get("/industry/api/harvest/budget/", HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    rows = {b["window"]: b for b in r.json()}
    assert set(rows) == {"night", "day"}
    assert rows["night"]["start_hour"] == 23 and rows["night"]["end_hour"] == 9
    assert rows["day"]["agents_at_once"] == 1 and rows["night"]["cap_per_hour"] > rows["day"]["cap_per_hour"]
    HarvestBudget.objects.filter(window="day").update(paused=True)
    r = client.post("/industry/api/harvest/heartbeat/", {"state": "running"}, content_type=J,
                    HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    assert r.json()["paused"] is True


def test_harvest_endpoints_closed_to_readers(client, w):
    from industry.models import Member
    u = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=u, level=Member.READER)
    client.force_login(u)
    assert client.get("/industry/api/harvest/next/").status_code == 403
    assert client.post("/industry/api/harvest/heartbeat/", {}, content_type=J).status_code == 403
    assert client.get("/industry/api/harvest/budget/").status_code == 200
    for name in ["waves", "cells", "feeds", "budgets", "runs", "heartbeats", "usage", "wave-snapshots", "review"]:
        assert client.get(f"/industry/api/{name}/").status_code == 200, name
