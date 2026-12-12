"""Avi's Claude plan: how much of the week is used, so the harvester never
drains it (Avi 2026-12-11: "make sure the nightly jobs don't drain me").

The only documented source of the plan's percentages is the JSON Claude
Code gives a status line command (rate_limits.five_hour / seven_day, with
used_percentage and resets_at). Headless runs do not call the status line,
so the reading comes from Avi's own interactive sessions: statusline.py
saves it to plan_usage.json each time it runs.

Between readings the week is estimated from this PC's own token count: each
fresh reading calibrates tokens per percent of the week, and the estimate is
the week's tokens divided by it. With no reading and no calibration, the
supervisor's own weekly ceiling is the guard.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

WEEK_STOP = 70        # the harvester stops when the week is this full: the rest is Avi's
FRESH = timedelta(hours=3)
MIN_PCT_TO_CALIBRATE = 5


def read(path: Path, now: datetime) -> dict | None:
    """The saved reading, or None. `fresh` when recent and its week still runs."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    week = (d.get("rate_limits") or {}).get("seven_day") or {}
    if week.get("used_percentage") is None:
        return None
    at = datetime.fromisoformat(d["at"])
    resets = datetime.fromtimestamp(int(week["resets_at"]), tz=timezone.utc) if week.get("resets_at") else None
    five = (d.get("rate_limits") or {}).get("five_hour") or {}
    return {"week_pct": float(week["used_percentage"]), "week_resets": resets, "at": at,
            "five_pct": five.get("used_percentage"),
            "fresh": now - at <= FRESH and (resets is None or resets > now)}


def week_stop(cfg: dict, now: datetime) -> float:
    """The share of the week the harvester may use. Avi may lift it for a while
    (config "week_stop": {"pct": 100, "until": "<iso>"}); past "until" the
    buffer is WEEK_STOP again by itself (Avi 2026-12-12)."""
    o = cfg.get("week_stop") or {}
    try:
        until = datetime.fromisoformat(o["until"])
    except (KeyError, TypeError, ValueError):
        return WEEK_STOP
    return float(o.get("pct", WEEK_STOP)) if now < until else WEEK_STOP


def known_reset(cfg: dict) -> datetime | None:
    """The plan's weekly reset as Avi gave it (config "week_resets", any past one)."""
    try:
        return datetime.fromisoformat(cfg["week_resets"])
    except (KeyError, TypeError, ValueError):
        return None


def week_start(reading: dict | None, now: datetime, reset: datetime | None = None) -> datetime:
    """The plan's week starts 7 days before its reset (read, else the one in the
    config); without one, the last 7 days."""
    resets = (reading and reading.get("week_resets")) or reset
    while resets and resets <= now:
        resets += timedelta(days=7)
    return (resets - timedelta(days=7)) if resets else now - timedelta(days=7)


def estimate(reading, week_tokens: int, per_pct: float | None,
             plan_week: int | None = None) -> tuple[float | None, str]:
    """(percent of the week used, how it is known). With no reading and no
    calibration, all of this PC's tokens over the configured plan week: a
    rough guess, but one that counts Avi's own work, so the buffer holds."""
    if reading and reading["fresh"]:
        return reading["week_pct"], "read"
    if per_pct:
        return week_tokens / per_pct, "estimated"
    if plan_week:
        return 100 * week_tokens / plan_week, "guessed"
    return None, "unknown"


def calibrate(reading, week_tokens: int) -> float | None:
    """Tokens of this PC per percent of the week, from a fresh reading."""
    if reading and reading["fresh"] and reading["week_pct"] >= MIN_PCT_TO_CALIBRATE and week_tokens > 0:
        return week_tokens / reading["week_pct"]
    return None
