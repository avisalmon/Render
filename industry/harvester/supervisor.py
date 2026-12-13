"""The token supervisor (spec 3.5, sprint IN-1.8).

Before every task it decides, from the tokens Claude Code really used on
this PC and the budget the site holds, whether the task may start. It is a
pure function of its inputs, so every rule is tested without a clock or a
network.

Rules, in order:
1. a usage limit reported by Claude Code stops everything until it resets;
2. a paused budget stops everything (Avi's button);
3. no more agents than the window allows;
4. in the day, Avi comes first: wait until his own sessions are quiet;
5. the hourly cap, the window's cap and the weekly ceiling;
6. the task's estimate must fit what is left of the window and the week,
   or it waits (a big task waits for the night).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .plan import WEEK_STOP  # Avi's buffer: the harvester stops at this share of the plan's week
from .usage import _sum, is_harvester, window_of, window_start

# What the plan gives in a week, in weighted tokens. A starting value with
# a margin (the first measured week was about 125M, all Avi's own); the
# weekly ceiling is weekly_share of it. Set from measurement, in config.
PLAN_WEEK = 250_000_000
CELLS_PER_TASK = {"day": 40, "night": 130}  # a whole table in one task (PM-137, review of 2026-12-11)
MIN_ROOM = 300_000  # below this a smaller task is not worth starting


@dataclass
class Decision:
    go: bool
    state: str          # running / waiting_for_avi / waiting_for_window / paused / stopped
    reason: str
    window: str
    room: int = 0       # tokens the next task may use
    cells: int = 0      # cells per task
    used: dict = field(default_factory=dict)


def _budget(budgets, window):
    for b in budgets:
        if b.get("window") == window:
            return b
    return None


def last_avi_activity(records, folders):
    times = [r.at for r in records if not is_harvester(r, folders)]
    return max(times) if times else None


def decide(now: datetime, records, folders, budgets, estimate: int, running: int = 0,
           blocked_until: datetime | None = None, plan_week: int = PLAN_WEEK,
           week_pct: float | None = None, week_stop: float = WEEK_STOP) -> Decision:
    window = window_of(now)
    hour = _sum(records, folders, now - timedelta(hours=1))
    this_window = _sum(records, folders, window_start(now))
    week = _sum(records, folders, now - timedelta(days=7))
    used = {"hour": hour, "window": this_window, "week": week}

    def wait(state, reason):
        return Decision(False, state, reason, window, used=used)

    if week_pct is not None and week_pct >= week_stop:
        return wait("waiting_for_window", f"the plan's week is {week_pct:.0f}% used: the rest is kept for Avi")
    if blocked_until and now < blocked_until:
        return wait("stopped", f"Claude Code usage limit, waiting until {blocked_until.isoformat(timespec='minutes')}")
    if any(b.get("paused") for b in budgets):
        return wait("paused", "paused from the board")
    b = _budget(budgets, window)
    if b is None:
        return wait("stopped", f"no budget for the {window} window")
    if running >= int(b.get("agents_at_once") or 1):
        return wait("running", f"{running} agent(s) already running, the {window} allows {b.get('agents_at_once')}")

    quiet = int(b.get("quiet_minutes") or 0)
    if quiet:
        last = last_avi_activity(records, folders)
        if last and now - last < timedelta(minutes=quiet):
            free_at = (last + timedelta(minutes=quiet)).isoformat(timespec="minutes")
            return wait("waiting_for_avi", f"Avi is working, quiet needed until {free_at}")

    hour_left = int(b["cap_per_hour"]) - hour["harvester"]
    window_left = int(b["cap_per_window"]) - this_window["harvester"]
    week_left = int(float(b.get("weekly_share") or 0) * plan_week) - week["harvester"]
    if week_left <= 0:
        return wait("waiting_for_window", "the weekly ceiling is reached")
    if window_left <= 0:
        return wait("waiting_for_window", f"the {window} window's cap is reached")
    if hour_left <= 0:
        return wait("waiting_for_window", "the hourly cap is reached")
    room = min(window_left, week_left)  # a task may run past the hour; the hour is a gate
    cells = CELLS_PER_TASK[window]
    if estimate > room:
        if room < MIN_ROOM:
            return wait("waiting_for_window", f"the next task needs about {estimate:,} tokens, {room:,} are left")
        cells = max(1, int(cells * room / estimate))  # a smaller task fits what is left (PM-137)
    return Decision(True, "running", "ok", window, room=room, cells=cells, used=used)
