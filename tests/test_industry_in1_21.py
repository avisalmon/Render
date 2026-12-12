"""IN-1.21: Avi may lift the 70% week buffer for a while; it comes back by itself.
Avi 2026-12-12: this week may go on, next week 70% again unless he says so."""
from datetime import datetime, timedelta, timezone

from industry import harvest
from industry.harvester import plan
from industry.harvester.loop import State, plan_week_of
from industry.harvester.supervisor import decide
from industry.harvester.usage import Record

NOW = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
BUDGETS = [dict(b, id=i, paused=False) for i, b in enumerate(harvest.DEFAULT_BUDGETS, 1)]
LIFTED = {"week_stop": {"pct": 100, "until": (NOW + timedelta(hours=20)).isoformat()}}


def recs(tokens, at):
    return [Record("m1", at, r"C:\Projects\Render", tokens, 0, 0, 0)]


def test_a_lifted_stop_lets_the_harvest_go_on_until_its_end():
    assert plan.week_stop({}, NOW) == plan.WEEK_STOP
    assert plan.week_stop(LIFTED, NOW) == 100
    assert plan.week_stop(LIFTED, NOW + timedelta(hours=21)) == plan.WEEK_STOP     # back by itself
    assert plan.week_stop({"week_stop": {"pct": 100, "until": "nonsense"}}, NOW) == plan.WEEK_STOP
    assert decide(NOW, [], [], BUDGETS, 100_000, week_pct=85, week_stop=100).go
    assert not decide(NOW, [], [], BUDGETS, 100_000, week_pct=85).go


def test_the_week_counts_from_the_reset_avi_gave(tmp_path):
    """Without a status line reading, a known reset starts the week: last week's tokens do not count."""
    cfg = {"week_resets": (NOW - timedelta(days=8)).isoformat()}        # so the week began a day ago
    rows = recs(150_000_000, NOW - timedelta(days=2)) + recs(10_000_000, NOW - timedelta(hours=3))
    old = plan_week_of(State(tmp_path / "a"), rows, NOW, path=tmp_path / "none.json", plan_week=200_000_000)
    new = plan_week_of(State(tmp_path / "b"), rows, NOW, path=tmp_path / "none.json", plan_week=200_000_000, cfg=cfg)
    assert old["pct"] == 80.0 and new["pct"] == 5.0 and new["stop_at"] == plan.WEEK_STOP
