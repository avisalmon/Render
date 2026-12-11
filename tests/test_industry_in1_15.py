"""IN-1.15: the plan's week is kept for Avi (PM-137).

The harvester stops at 70 percent of the Claude plan's week. The reading
comes from Avi's status line (Claude Code gives it rate_limits); between
readings, this PC's tokens over a calibration estimate it."""
import io
import json
from datetime import datetime, timedelta, timezone

import pytest
from django.contrib.auth.models import User

from industry import board, harvest
from industry.harvester import plan, statusline
from industry.harvester.loop import State, plan_week_of
from industry.harvester.supervisor import decide
from industry.harvester.usage import Record
from industry.models import Heartbeat

NOW = datetime(2026, 12, 11, 1, 0, tzinfo=timezone.utc)   # 03:00 in Israel, the night
BUDGETS = [dict(b, id=i, paused=False) for i, b in enumerate(harvest.DEFAULT_BUDGETS, 1)]
SESSION = {"model": {"display_name": "Opus"},
           "rate_limits": {"five_hour": {"used_percentage": 23.4, "resets_at": int((NOW + timedelta(hours=2)).timestamp())},
                           "seven_day": {"used_percentage": 41.0,
                                         "resets_at": int((NOW + timedelta(days=3)).timestamp())}}}


def saved(tmp_path, data=SESSION, at=NOW):
    f = tmp_path / "plan_usage.json"
    statusline.save(data, f, now=at)
    return f


def recs(tokens, at=NOW - timedelta(hours=5)):
    return [Record("m1", at, r"C:\Projects\Render", tokens, 0, 0, 0)]


def test_the_status_line_saves_the_plan_and_shows_it(tmp_path, monkeypatch, capsys):
    f = saved(tmp_path)
    assert json.loads(f.read_text(encoding="utf-8"))["rate_limits"]["seven_day"]["used_percentage"] == 41.0
    assert statusline.line(SESSION) == "Opus · 5h 23% · week 41%"
    monkeypatch.setattr(statusline, "OUT", tmp_path / "x.json")
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    assert statusline.main() == 0                                  # never breaks the session
    assert not statusline.save({"model": {}}, tmp_path / "y.json")  # no plan data, nothing saved


def test_a_fresh_reading_is_used_and_an_old_one_is_not(tmp_path):
    r = plan.read(saved(tmp_path), NOW + timedelta(hours=1))
    assert r["fresh"] and r["week_pct"] == 41.0
    assert not plan.read(saved(tmp_path), NOW + timedelta(hours=5))["fresh"]
    assert plan.read(tmp_path / "missing.json", NOW) is None


def test_the_harvester_stops_at_seventy_percent_of_the_week():
    go = decide(NOW, [], [], BUDGETS, 100_000, week_pct=69)
    stop = decide(NOW, [], [], BUDGETS, 100_000, week_pct=70)
    assert go.go and not stop.go and "kept for Avi" in stop.reason
    assert decide(NOW, [], [], BUDGETS, 100_000, week_pct=None).go   # unknown: the weekly ceiling guards


def test_a_reading_calibrates_and_later_the_week_is_estimated(tmp_path):
    state = State(tmp_path / "state")
    f = saved(tmp_path)
    week = plan_week_of(state, recs(4_100_000), NOW, path=f)        # 41% read, 4.1M tokens: 100k per percent
    assert week["pct"] == 41.0 and week["how"] == "read"
    later = NOW + timedelta(hours=6)                                # the reading is old now
    week = plan_week_of(state, recs(7_500_000), later, path=f)
    assert week["how"] == "estimated" and week["pct"] == 75.0
    assert not decide(later, [], [], BUDGETS, 100_000, week_pct=week["pct"]).go


def test_no_reading_no_calibration_guesses_from_all_tokens(tmp_path):
    """Avi's own work counts too: 153M of a 250M guess is 61 percent before the harvester takes any."""
    week = plan_week_of(State(tmp_path / "s"), recs(1_000_000), NOW, path=tmp_path / "none.json")
    assert week["pct"] is None and week["how"] == "unknown"
    week = plan_week_of(State(tmp_path / "s"), recs(180_000_000), NOW, path=tmp_path / "none.json",
                        plan_week=250_000_000)
    assert week["how"] == "guessed" and week["pct"] == 72.0
    assert not decide(NOW, [], [], BUDGETS, 100_000, week_pct=week["pct"]).go


@pytest.mark.django_db
def test_the_board_shows_the_plans_week(client):
    User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    harvest.heartbeat({"state": "waiting_for_window", "reason": "the plan's week is 72% used",
                       "plan": {"pct": 72.0, "how": "estimated", "stop_at": 70}})
    assert Heartbeat.objects.first().plan["pct"] == 72.0
    assert board.week()["plan"]["how"] == "estimated"
    client.login(username="avi@example.com", password="x")
    page = client.get("/industry/harvest/").content.decode()
    assert "השבוע של מנוי Claude" in page and "72%" in page and "מוערך" in page


def test_the_status_line_installs_once_and_keeps_the_rest(tmp_path):
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"model": "x", "permissions": {"allow": ["a"]}}), encoding="utf-8")
    assert statusline.install(f, "py s.py") == "statusLine set"
    d = json.loads(f.read_text(encoding="utf-8"))
    assert d["statusLine"]["command"] == "py s.py" and d["permissions"] == {"allow": ["a"]}
    assert statusline.install(f, "other") == "statusLine already set, left as it is"
