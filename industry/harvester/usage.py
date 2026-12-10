"""Token measurement on the PC (spec 3.5, sprint IN-1.1).

Claude Code writes every session to JSON lines under ~/.claude/projects,
one line per content block, each assistant line carrying the message's
usage. One message can be written as several lines with the same usage,
so a message is counted once, by its id.

Weighted tokens: input + output + cache writes + a tenth of cache reads
(cache reads are priced at a tenth of input). The components are kept, so
the weighting can change without reading again.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ISRAEL = ZoneInfo("Asia/Jerusalem")
DEFAULT_ROOT = Path.home() / ".claude" / "projects"
CACHE_READ_WEIGHT = 0.1
NIGHT_START, NIGHT_END = 23, 9  # Avi, 2026-12-10: loose from 23:00 to 09:00


@dataclass(frozen=True)
class Record:
    message_id: str
    at: datetime  # aware, UTC
    cwd: str
    input: int
    output: int
    cache_write: int
    cache_read: int

    def weighted(self) -> int:
        return int(self.input + self.output + self.cache_write
                   + self.cache_read * CACHE_READ_WEIGHT)


def _parse_time(s: str) -> datetime | None:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, AttributeError):
        return None


def _records_in(path: Path):
    try:
        f = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return
    with f:
        for line in f:
            if '"usage"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            msg = d.get("message")
            if not isinstance(msg, dict) or not isinstance(msg.get("usage"), dict):
                continue
            at = _parse_time(d.get("timestamp", ""))
            mid = msg.get("id")
            if at is None or not mid:
                continue
            u = msg["usage"]
            yield Record(
                message_id=mid, at=at, cwd=d.get("cwd") or "",
                input=int(u.get("input_tokens") or 0),
                output=int(u.get("output_tokens") or 0),
                cache_write=int(u.get("cache_creation_input_tokens") or 0),
                cache_read=int(u.get("cache_read_input_tokens") or 0),
            )


def read_records(root: Path = DEFAULT_ROOT, since: datetime | None = None) -> list[Record]:
    """Every assistant message under root, once each, optionally since a time.

    A file last written before `since` is not opened at all, so a scan of the
    last hour stays cheap however many old sessions there are.
    """
    root = Path(root)
    cutoff = since.timestamp() if since else None
    seen: dict[str, Record] = {}
    for path in root.rglob("*.jsonl"):
        if cutoff is not None:
            try:
                if path.stat().st_mtime < cutoff:
                    continue
            except OSError:
                continue
        for r in _records_in(path):
            if since and r.at < since:
                continue
            seen.setdefault(r.message_id, r)
    return sorted(seen.values(), key=lambda r: r.at)


def _norm(p: str) -> str:
    return p.replace("\\", "/").rstrip("/").lower()


def is_harvester(rec: Record, folders) -> bool:
    """A message is the harvester's when its session ran in a harvest folder."""
    cwd = _norm(rec.cwd)
    for f in folders:
        f = _norm(f)
        if cwd == f or cwd.startswith(f + "/"):
            return True
    return False


def window_of(t: datetime) -> str:
    h = t.astimezone(ISRAEL).hour
    return "night" if (h >= NIGHT_START or h < NIGHT_END) else "day"


def window_start(t: datetime) -> datetime:
    """When the window that contains t began, in Israeli time."""
    local = t.astimezone(ISRAEL)
    if window_of(local) == "day":
        return local.replace(hour=NIGHT_END, minute=0, second=0, microsecond=0)
    start = local.replace(hour=NIGHT_START, minute=0, second=0, microsecond=0)
    if local.hour < NIGHT_END:
        start -= timedelta(days=1)
    return start


def _hour_key(t: datetime) -> str:
    local = t.astimezone(ISRAEL).replace(minute=0, second=0, microsecond=0)
    return local.isoformat(timespec="minutes")


def hourly(records, folders) -> list[dict]:
    rows: dict[str, dict] = {}
    for r in records:
        k = _hour_key(r.at)
        row = rows.setdefault(k, {"hour": k, "window": window_of(r.at), "all": 0, "harvester": 0})
        w = r.weighted()
        row["all"] += w
        if is_harvester(r, folders):
            row["harvester"] += w
    return [rows[k] for k in sorted(rows)]


def _sum(records, folders, since) -> dict:
    s = {"all": 0, "harvester": 0}
    for r in records:
        if r.at >= since:
            w = r.weighted()
            s["all"] += w
            if is_harvester(r, folders):
                s["harvester"] += w
    return s


def summary(records, folders, now: datetime | None = None) -> dict:
    now = now or datetime.now(ISRAEL)
    return {
        "now": now.astimezone(ISRAEL).isoformat(timespec="minutes"),
        "window": window_of(now),
        "window_started": window_start(now).isoformat(timespec="minutes"),
        "this_window": _sum(records, folders, window_start(now)),
        "last_hour": _sum(records, folders, now - timedelta(hours=1)),
        "last_7_days": _sum(records, folders, now - timedelta(days=7)),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Claude Code token use on this PC")
    ap.add_argument("--days", type=float, default=1.0)
    ap.add_argument("--harvest-folder", action="append", default=[])
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    a = ap.parse_args(argv)
    since = datetime.now(timezone.utc) - timedelta(days=max(a.days, 7))
    recs = read_records(Path(a.root), since=since)
    print(json.dumps(summary(recs, a.harvest_folder), indent=2))
    cut = datetime.now(timezone.utc) - timedelta(days=a.days)
    for row in hourly([r for r in recs if r.at >= cut], a.harvest_folder):
        print(f'{row["hour"]}  {row["window"]:5}  all {row["all"]:>12,}  harvester {row["harvester"]:>10,}')


if __name__ == "__main__":
    main()
