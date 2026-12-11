"""IN-1.8: the token supervisor and the harvester loop on the PC (spec 3.3, 3.5).

The supervisor decides each task from the measured tokens and the budget:
a usage limit and a pause stop everything, by day Avi comes first, the
hourly, window and weekly caps hold, and a task's estimate must fit. Every
agent run has a time and turn limit; a usage limit is recognised and not
retried; a task that fails three times is parked in the review queue. One
tick runs end to end against the real API."""
import json
from datetime import datetime, timedelta, timezone

import pytest
from django.contrib.auth.models import User

from industry import harvest
from industry.harvester import runner
from industry.harvester.client import Offline
from industry.harvester.loop import State, pick, tick
from industry.harvester.supervisor import decide
from industry.harvester.usage import Record
from industry.models import (
    Cell,
    Finding,
    HarvestRun,
    Heartbeat,
    Member,
    MetricKind,
    Profession,
    ResearchTask,
    ReviewItem,
    UsageSample,
    Wave,
)

TOKEN = "t-harvest-0123456789"
J = "application/json"
FOLDER = r"C:\Projects\Render-harvest"
DAY = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)    # 12:00 in Israel
NIGHT = datetime(2026, 12, 11, 0, 0, tzinfo=timezone.utc)   # 02:00 in Israel
BUDGETS = [dict(b, id=i, paused=False) for i, b in enumerate(harvest.DEFAULT_BUDGETS, 1)]


def rec(at, tokens, cwd=FOLDER + r"\tasks\task-1", n=[0]):
    n[0] += 1
    return Record(f"m{n[0]}", at, cwd, tokens, 0, 0, 0)


def avi(at, tokens=1000):
    return rec(at, tokens, cwd=r"C:\Projects\Render")


def d(now, records=(), budgets=BUDGETS, estimate=100_000, **kw):
    return decide(now, list(records), [FOLDER], budgets, estimate, **kw)


# --- the supervisor -----------------------------------------------------------------------------------------

def test_go_by_day_and_by_night_with_small_tasks_by_day():
    day, night = d(DAY), d(NIGHT)
    assert day.go and day.window == "day" and day.cells == 40
    assert night.go and night.window == "night" and night.cells == 130


def test_a_usage_limit_stops_until_it_resets():
    r = d(DAY, blocked_until=DAY + timedelta(minutes=30))
    assert not r.go and r.state == "stopped" and "usage limit" in r.reason
    assert d(DAY, blocked_until=DAY - timedelta(minutes=1)).go


def test_paused_from_the_board():
    paused = [dict(b, paused=True) for b in BUDGETS]
    r = d(NIGHT, budgets=paused)
    assert not r.go and r.state == "paused"


def test_by_day_it_runs_beside_avi_and_a_quiet_rule_still_works():
    assert d(DAY, [avi(DAY - timedelta(minutes=5))]).go           # Avi 2026-12-11: the day runs in parallel
    quiet = [dict(b, quiet_minutes=20) if b["window"] == "day" else b for b in BUDGETS]
    r = d(DAY, [avi(DAY - timedelta(minutes=5))], budgets=quiet)
    assert not r.go and r.state == "waiting_for_avi"
    assert d(DAY, [avi(DAY - timedelta(minutes=25))], budgets=quiet).go


def test_agents_at_once_by_window():
    assert not d(DAY, running=1).go
    assert d(NIGHT, running=1).go and not d(NIGHT, running=2).go


def test_the_hourly_cap_is_a_gate():
    r = d(DAY, [rec(DAY - timedelta(minutes=30), 300_000)])
    assert not r.go and "hourly" in r.reason
    assert d(DAY, [rec(DAY - timedelta(minutes=70), 300_000)]).go


def test_the_window_cap():
    spread = [rec(DAY - timedelta(hours=h), 120_000) for h in range(1, 3)]   # 09:00-11:00, same day window
    r = d(DAY, spread, budgets=[dict(b, cap_per_window=200_000) if b["window"] == "day" else b for b in BUDGETS])
    assert not r.go and "window" in r.reason


def test_the_weekly_ceiling():
    week = [rec(DAY - timedelta(days=k), 40_000_000) for k in range(1, 5)]   # 160M, ceiling 0.6 x 250M
    r = d(NIGHT + timedelta(days=1), week)
    assert not r.go and "weekly" in r.reason


def test_a_big_task_shrinks_to_what_is_left_and_waits_only_when_almost_nothing_is():
    r = d(DAY, estimate=6_000_000)          # 3M left in the day: half the cells
    assert r.go and r.cells == 20
    used = [rec(DAY - timedelta(minutes=90), 2_800_000)]   # 200k left: not worth a task
    r = d(DAY, used, estimate=6_000_000)
    assert not r.go and r.state == "waiting_for_window" and "6,000,000" in r.reason
    assert d(NIGHT, estimate=6_000_000).cells == 130


def test_the_night_has_no_cap_of_its_own():
    night = [rec(NIGHT - timedelta(minutes=30), 12_000_000)]
    assert d(NIGHT, night, estimate=2_000_000).go


def test_avis_own_tokens_do_not_count_against_the_harvester_caps():
    assert d(NIGHT, [avi(NIGHT - timedelta(minutes=10), 5_000_000)]).go


# --- one agent run ------------------------------------------------------------------------------------------

TASK = {"task": 7, "question": "Israel: employed_count for 2512", "cells": []}


def fake(code=0, out='{"is_error": false, "subtype": "success"}', err="", write=None, raise_=None):
    seen = {}

    def run(cmd, cwd, timeout, prompt):
        seen.update(cmd=cmd, cwd=cwd, timeout=timeout, prompt=prompt)
        if write is not None:   # written during the run, so a stopped run may have saved it
            (runner.Path(cwd) / "batch.json").write_text(write, encoding="utf-8")
        if raise_:
            raise raise_
        return code, out, err
    return run, seen


def test_a_run_writes_the_task_and_reads_the_batch(tmp_path):
    run, seen = fake(write=json.dumps({"findings": []}))
    r = runner.run_agent(TASK, tmp_path, run=run, claude="claude", time_limit=60, max_turns=5)
    assert r.stop_reason == "done" and r.batch == {"findings": [], "task": 7}
    assert json.loads((tmp_path / "tasks" / "task-7" / "task.json").read_text(encoding="utf-8"))["task"] == 7
    assert seen["cwd"].endswith("task-7") and seen["timeout"] == 60
    assert "-p" in seen["cmd"] and "--max-turns" in seen["cmd"] and "5" in seen["cmd"]
    assert "task.json" in seen["prompt"] and seen["prompt"] not in seen["cmd"]   # the prompt goes on stdin


def test_time_and_turn_limits(tmp_path):
    run, _ = fake(raise_=runner.subprocess.TimeoutExpired("claude", 60))
    assert runner.run_agent(TASK, tmp_path, run=run, claude="c").stop_reason == "time_limit"
    run, _ = fake(code=1, out='{"is_error": true, "subtype": "error_max_turns"}')
    assert runner.run_agent(TASK, tmp_path, run=run, claude="c").stop_reason == "turn_limit"


def test_a_usage_limit_is_recognised_with_its_reset(tmp_path):
    now = datetime(2026, 12, 11, 10, tzinfo=timezone.utc)
    run, _ = fake(code=1, out='{"is_error": true, "result": "Claude AI usage limit reached|1796990400"}')
    r = runner.run_agent(TASK, tmp_path, run=run, claude="c", now=now)
    assert r.stop_reason == "usage_limit" and r.blocked_until == datetime.fromtimestamp(1796990400, tz=timezone.utc)
    run, _ = fake(code=1, out="", err="You've hit your limit")
    assert runner.run_agent(TASK, tmp_path, run=run, claude="c", now=now).blocked_until == now + timedelta(hours=1)


def test_the_reset_clock_in_the_message_is_read():
    """PM-137: the real message, "resets 2:50am (Asia/Jerusalem)", was waited out as one unknown hour."""
    now = datetime(2026, 12, 10, 22, 10, tzinfo=timezone.utc)      # 00:10 in Israel
    run, _ = fake(code=1, out='{"is_error": true, "api_error": "usage_limit_reached", '
                              '"result": "You\'ve hit your 5-hour limit \u00b7 resets 2:50am (Asia/Jerusalem)"}')
    r = runner.run_agent(TASK, tmp_path_factory_dir(), run=run, claude="c", now=now)
    assert r.stop_reason == "usage_limit" and r.blocked_until == datetime(2026, 12, 11, 0, 50, tzinfo=timezone.utc)


def tmp_path_factory_dir():
    import tempfile
    return runner.Path(tempfile.mkdtemp())


def test_a_stopped_run_keeps_what_it_saved_and_runs_on_opus(tmp_path):
    saved = json.dumps({"findings": [{"metric": "employed_count", "value": 1}]})
    run, seen = fake(code=1, out='{"is_error": true, "result": "You\'ve hit your limit"}', write=saved)
    r = runner.run_agent(TASK, tmp_path, run=run, claude="c")
    assert r.stop_reason == "usage_limit" and r.batch["task"] == 7 and len(r.batch["findings"]) == 1
    assert seen["cmd"][seen["cmd"].index("--model") + 1] == "claude-opus-5-5"
    run, _ = fake(raise_=runner.subprocess.TimeoutExpired("claude", 60), write=saved)
    assert runner.run_agent(TASK, tmp_path, run=run, claude="c").batch is not None


def test_no_batch_a_bad_batch_and_an_old_batch(tmp_path):
    run, _ = fake()
    assert runner.run_agent(TASK, tmp_path, run=run, claude="c").stop_reason == "no_batch"
    run, _ = fake(write="not json")
    assert runner.run_agent(TASK, tmp_path, run=run, claude="c").stop_reason == "bad_batch"
    # batch.json is still there from the bad try; a run that writes nothing must not read it
    run, _ = fake()
    assert runner.run_agent(TASK, tmp_path, run=run, claude="c").stop_reason == "no_batch"


def test_pick_takes_one_metric_across_subjects():
    cells = [{"id": 1, "metric": "employed_count", "subject": {"profession": "2512"}},
             {"id": 2, "metric": "wage", "subject": {"profession": "2512"}},
             {"id": 3, "metric": "employed_count", "subject": {"profession": "2513"}},
             {"id": 4, "metric": "employed_count", "subject": {"profession": "2514"}}]
    assert pick(cells, 2) == [1, 3] and pick([], 2) == []


# --- the site's side: claim and finish ----------------------------------------------------------------------

@pytest.fixture
def w(db, settings):
    settings.INDUSTRY_AGENT_TOKEN = TOKEN
    User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    emp = MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    ai = MetricKind.objects.create(key="ai_exposure", name_he="חשיפה", unit="index")
    root = Profession.objects.create(code="2", origin="isco")
    mid = Profession.objects.create(code="25", parent=root, origin="isco")
    minor = Profession.objects.create(code="251", parent=mid, origin="isco")
    units = [Profession.objects.create(code=c, parent=minor, origin="isco", name_en=c) for c in ["2511", "2512"]]
    wave = Wave.objects.create(name="wave 1", order=1, subject_kind="profession", subject_depth=3,
                               status=Wave.RUNNING, year_from=2022, year_to=2025, exit_share=0.9)
    wave.metrics.set([emp, ai])
    harvest.generate_cells(wave)
    return dict(emp=emp, units=units, wave=wave)


def cells_of(w, code):
    return list(Cell.objects.filter(wave=w["wave"], profession__code=code).order_by("pk"))


def test_a_claim_holds_its_cells(w):
    mine = cells_of(w, "2511")
    task = harvest.claim([c.pk for c in mine])
    assert task.status == ResearchTask.RUNNING and task.assigned_to == harvest.PC and task.due
    assert set(task.cells.all()) == set(mine) and "2511" in task.question
    assert {c.pk for c in harvest.next_cells()}.isdisjoint({c.pk for c in mine})
    assert harvest.claim([c.pk for c in mine]) is None   # taken


def test_a_task_of_one_metric_names_every_subject(w):
    cells = list(Cell.objects.filter(wave=w["wave"], metric=w["emp"]).order_by("pk"))
    task = harvest.claim([c.pk for c in cells])
    assert "2511" in task.question and "2512" in task.question and "employed_count" in task.question


def test_a_dead_runs_hold_runs_out_and_the_same_task_is_taken_again(w):
    mine = cells_of(w, "2511")
    task = harvest.claim([c.pk for c in mine], minutes=10)
    later = task.due + timedelta(minutes=1)
    again = harvest.claim([c.pk for c in mine], now=later)
    assert again.pk == task.pk and again.due > later


def test_finish_records_the_run_and_returns_the_task(w):
    task = harvest.claim([c.pk for c in cells_of(w, "2511")])
    out = harvest.finish({"task": task.pk, "window": "night", "landed": 2, "tokens_harvester": 90_000,
                          "stop_reason": "done"})
    task.refresh_from_db()
    run = HarvestRun.objects.get(pk=out["run"])
    assert task.status == ResearchTask.RETURNED and run.tokens_harvester == 90_000 and not out["parked"]
    assert harvest.estimate() == 90_000


def test_three_failures_park_the_task_and_the_harvest_goes_on(w):
    mine = [c.pk for c in cells_of(w, "2511")]
    task = harvest.claim(mine)
    for n in range(1, 3):
        out = harvest.finish({"task": task.pk, "stop_reason": "time_limit"})
        assert out == {"run": out["run"], "parked": False, "failures": n}
        assert harvest.claim(mine).pk == task.pk           # free again, and the same task
    out = harvest.finish({"task": task.pk, "stop_reason": "bad_batch"})
    task.refresh_from_db()
    assert out["parked"] and task.assigned_to == harvest.PARKED
    assert ReviewItem.objects.filter(kind="hole", status="open").count() == 1
    nxt = {c.pk for c in harvest.next_cells()}
    assert nxt.isdisjoint(mine) and nxt                    # parked cells are left, the rest go on
    assert harvest.claim(mine) is None


def api(client, method, path, body=None):
    fn = getattr(client, method)
    kw = {"HTTP_AUTHORIZATION": f"Bearer {TOKEN}"}
    return fn(f"/industry/api/{path}", json.dumps(body), content_type=J, **kw) if body is not None else fn(
        f"/industry/api/{path}", **kw)


def test_the_claim_and_finish_doors(w, client):
    ids = [c.pk for c in cells_of(w, "2512")]
    r = api(client, "post", "harvest/claim/", {"cells": ids, "minutes": 40})
    assert r.status_code == 201 and len(r.json()["cells"]) == 2 and r.json()["estimate"] == 200_000
    assert api(client, "post", "harvest/claim/", {"cells": ids}).status_code == 409
    assert api(client, "post", "harvest/claim/", {"cells": "x"}).status_code == 400
    r = api(client, "post", "harvest/finish/", {"task": r.json()["task"], "stop_reason": "done"})
    assert r.status_code == 201


def test_a_reader_cannot_claim(w, client):
    u = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=u, level="reader")
    client.force_login(u)
    assert client.post("/industry/api/harvest/claim/", json.dumps({"cells": [1]}), content_type=J).status_code == 403


# --- one tick, end to end against the API -------------------------------------------------------------------

class SiteClient:
    """The PC's client, talking to the test site instead of the network."""

    def __init__(self, django_client, down=False):
        self.c, self.down = django_client, down

    def _do(self, method, path, body=None):
        if self.down:
            raise Offline("no network")
        r = api(self.c, method, path, body)
        if r.status_code == 409:
            return None
        if r.status_code >= 400:
            raise Offline(f"HTTP {r.status_code}")
        return None if r.status_code == 204 else r.json()  # as the real client: an empty body is None

    def get(self, path):
        return self._do("get", path)

    def post(self, path, body):
        return self._do("post", path, body)

    def patch(self, path, body):
        return self._do("patch", path, body)


def agent_that_finds(value):
    def run_agent(task, folder, time_limit, max_turns):
        code = task["cells"][0]["subject"]["profession"]
        batch = {"task": task["task"], "note": "CBS table",
                 "sources": [{"ref": "s1", "kind": "official_statistics", "title": "Labour Force Survey 2024",
                              "publisher": "CBS", "url": "https://www.cbs.gov.il/", "tier": "A"}],
                 "findings": [{"source": "s1", "metric": "employed_count", "unit": "people",
                               "subject": {"profession": code}, "value": value, "year_from": 2024,
                               "locator": "table 3", "quote": "..."}],
                 "second_reading": {"checked": 1, "passed": 1}}
        return runner.AgentResult("done", batch=batch, folder=str(runner.task_folder(folder, task["task"])))
    return run_agent


def cfg(tmp_path):
    return {"harvest_folder": str(tmp_path / "harvest"), "plan_week": 250_000_000, "time_limit": 1800,
            "max_turns": 40}


def test_one_tick_lands_a_finding_and_reports_the_run(w, client, tmp_path):
    state = State(tmp_path / "state")
    folder = str(tmp_path / "harvest")

    def recs(since):
        """The agent's own messages appear once its task exists, in its task folder."""
        t = ResearchTask.objects.order_by("-pk").first()
        if t is None:
            return []
        return [Record("x1", NIGHT + timedelta(minutes=5), folder + rf"\tasks\task-{t.pk}", 50_000, 1_000, 0, 0)]

    out = tick(cfg(tmp_path), SiteClient(client), state, clock=lambda: NIGHT,
               records_fn=recs, run_agent=agent_that_finds(41000))
    assert out["state"] == "ran" and out["landed"] == 1 and out["stop_reason"] == "done"
    assert Finding.objects.filter(value=41000, status=Finding.ACCEPTED).count() == 1
    run = HarvestRun.objects.get()
    assert run.tokens_harvester == 51_000 and run.window == "night"
    assert Heartbeat.objects.filter(state="running").exists() and UsageSample.objects.exists()
    assert not list((tmp_path / "state" / "running").iterdir())      # the hold is let go
    assert "landed 1" in (tmp_path / "state" / "last-tick.txt").read_text(encoding="utf-8")


def test_a_paused_tick_only_beats(w, client, tmp_path):
    for b in harvest.budgets():
        b.paused = True
        b.save()
    out = tick(cfg(tmp_path), SiteClient(client), State(tmp_path / "s"), clock=lambda: NIGHT,
               records_fn=lambda since: [], run_agent=agent_that_finds(1))
    assert out["state"] == "paused" and Heartbeat.objects.get().state == "paused"
    assert not ResearchTask.objects.exists()


def test_stop_file_offline_and_usage_limit(w, client, tmp_path):
    state = State(tmp_path / "s")
    (tmp_path / "s" / "STOP").write_text("")
    assert tick(cfg(tmp_path), SiteClient(client), state, clock=lambda: NIGHT,
                records_fn=lambda since: [])["state"] == "stopped"
    (tmp_path / "s" / "STOP").unlink()
    assert tick(cfg(tmp_path), SiteClient(client, down=True), state, clock=lambda: NIGHT,
                records_fn=lambda since: [])["state"] == "offline"

    until = NIGHT + timedelta(hours=2)
    out = tick(cfg(tmp_path), SiteClient(client), state, clock=lambda: NIGHT, records_fn=lambda since: [],
               run_agent=lambda *a, **k: runner.AgentResult("usage_limit", blocked_until=until))
    assert out["stop_reason"] == "usage_limit" and state.blocked_until() == until
    assert ResearchTask.objects.get().status == ResearchTask.OPEN                 # cells freed, no failure
    assert harvest.failures(ResearchTask.objects.get()) == 0
    again = tick(cfg(tmp_path), SiteClient(client), state, clock=lambda: NIGHT + timedelta(minutes=5),
                 records_fn=lambda since: [])
    assert again["state"] == "stopped"                                  # no retry until it resets


def test_a_dead_hold_does_not_block_for_ever(tmp_path):
    state = State(tmp_path / "s")
    state.hold(5, NIGHT - timedelta(hours=2))
    assert state.running(NIGHT, timedelta(minutes=40)) == 0
    state.hold(6, NIGHT - timedelta(minutes=10))
    assert state.running(NIGHT, timedelta(minutes=40)) == 1


def test_an_answered_cell_leaves_the_queue_at_once(w, client):
    """PM-136: a not-found answer through the land door takes its cells out of next/ without a refresh."""
    ids = [c.pk for c in Cell.objects.filter(wave=w["wave"], metric=w["emp"]).order_by("pk")]
    task = api(client, "post", "harvest/claim/", {"cells": ids, "minutes": 40}).json()["task"]
    body = {"task": task, "note": "the source does not publish it", "sources": [],
            "findings": [{"metric": "employed_count", "subject": {"profession": c}, "value": None,
                          "year_from": 2022, "not_found": True} for c in ("2511", "2512")]}
    assert api(client, "post", "land/", body).json()["status"] == "not_found"
    assert {c.state for c in Cell.objects.filter(pk__in=ids)} == {Cell.NOT_FOUND}
    assert set(ids).isdisjoint({c.pk for c in harvest.next_cells(50)})


def test_a_not_found_row_in_a_mixed_batch_closes_its_own_cell(w, client):
    """PM-137: the army groups were researched three times because only a whole not-found batch closed cells."""
    ids = [c.pk for c in Cell.objects.filter(wave=w["wave"], metric=w["emp"]).order_by("pk")]
    task = api(client, "post", "harvest/claim/", {"cells": ids, "minutes": 40}).json()["task"]
    body = {"task": task, "note": "LFS minor groups",
            "sources": [{"ref": "s1", "kind": "official_statistics", "title": "LFS 2024", "publisher": "CBS",
                         "url": "https://www.cbs.gov.il/", "tier": "A"}],
            "findings": [{"source": "s1", "metric": "employed_count", "unit": "people",
                          "subject": {"profession": "2511"}, "value": 5000, "year_from": 2024,
                          "locator": "table 2.17", "quote": "5.0"},
                         {"metric": "employed_count", "subject": {"profession": "2512"}, "value": None,
                          "year_from": 2024, "not_found": True, "note": "not published"}],
            "second_reading": {"checked": 1, "passed": 1}}
    out = api(client, "post", "land/", body).json()
    assert out["landed"] == 1 and out["not_found_rows"] == 1
    states = {c.profession.code: c.state for c in Cell.objects.filter(pk__in=ids).select_related("profession")}
    assert states["2512"] == Cell.NOT_FOUND and states["2511"] != Cell.EMPTY
    assert set(ids).isdisjoint({c.pk for c in harvest.next_cells(50)})


def test_findings_beyond_the_task_take_their_cells_out_of_the_queue(w, client):
    """PM-137: the agent reads a whole table and answers cells its task did not name."""
    mine = [c.pk for c in cells_of(w, "2511") if c.metric_id == w["emp"].pk]
    task = api(client, "post", "harvest/claim/", {"cells": mine, "minutes": 40}).json()["task"]
    row = {"source": "s1", "metric": "employed_count", "unit": "people", "year_from": 2024,
           "locator": "table 2.17", "quote": "x"}
    body = {"task": task, "note": "LFS",
            "sources": [{"ref": "s1", "kind": "official_statistics", "title": "LFS 2024", "publisher": "CBS",
                         "url": "https://www.cbs.gov.il/", "tier": "A"}],
            "findings": [dict(row, subject={"profession": "2511"}, value=5000),
                         dict(row, subject={"profession": "2512"}, value=7000)],
            "second_reading": {"checked": 2, "passed": 2}}
    assert api(client, "post", "land/", body).json()["landed"] == 2
    other = Cell.objects.get(wave=w["wave"], metric=w["emp"], profession__code="2512")
    assert other.state != Cell.EMPTY and other.pk not in {c.pk for c in harvest.next_cells(50)}


def test_the_estimate_is_the_median_so_one_costly_run_does_not_stop_a_night(w):
    """Review of 2026-12-11: a mean of 1.5M froze the night while runs cost 265k."""
    from django.utils import timezone as tz
    for i, tokens in enumerate((1_556_210, 1_491_038, 267_200, 265_000, 270_000)):
        HarvestRun.objects.create(stop_reason="done", tokens_harvester=tokens, window="day",
                                  started=tz.now() - timedelta(hours=10 - i))
    assert harvest.estimate() == 270_000
