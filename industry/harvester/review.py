"""The daily review of the harvest (Avi 2026-12-11: a post-mortem every day).

Run once a morning by the scheduled task "industry-review":
    python -m harvester.review          review the last day and post it
    python -m harvester.review packet   only write the packet (to look at it)

It gathers the day (runs from the site, what each agent wrote, the log,
the plan's week, coverage, yesterday's review), runs one reviewer agent in
review/<date>/ under the harvest folder (its tokens count as the
harvester's), and posts review.json to the site, where the board links it.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import runner as runner_mod
from .client import Client, Offline
from .loop import STATE_DIR, State, load_config
from .usage import ISRAEL

HERE = Path(__file__).resolve().parent
TIME_LIMIT_S = 40 * 60
MAX_TURNS = 60
TOOLS = "WebSearch,WebFetch,Read,Write,Glob,Grep"
PROMPT = ("Read packet.json in this folder and review the harvest as this folder's CLAUDE.md says. "
          "Write review.json in this folder, and nothing else.")
WAIT = re.compile(r"^(\S+) (waiting_for_avi|waiting_for_window|running|stopped|offline|idle)")


def collapse_log(lines):
    """Repeated waiting lines become one line with a count."""
    out, last, n = [], None, 0
    for line in lines:
        m = WAIT.match(line)
        key = line.split(" ", 1)[1] if m else None
        if key and key == last:
            n += 1
            continue
        if n:
            out.append(f"   (the line above {n} more times)")
        out.append(line)
        last, n = key, 0
    if n:
        out.append(f"   (the line above {n} more times)")
    return out


def packet(cfg, client, state_dir: Path, now: datetime, days: float = 1.0) -> dict:
    since = now - timedelta(days=days)
    try:
        runs = [r for r in (client.get("runs/") or []) if (r.get("started") or "") >= since.isoformat()[:19]]
        reviews = client.get("harvest-reviews/") or []
        cells = client.get("cells/") or []
        items = [i for i in (client.get("review/") or []) if i.get("status") == "open"]
    except Offline:
        runs, reviews, cells, items = [], [], [], []
    coverage = {}
    for c in cells:
        key = f"wave {c.get('wave')}"
        coverage.setdefault(key, {})
        coverage[key][c.get("state")] = coverage[key].get(c.get("state"), 0) + 1
    batches = []
    tasks = Path(cfg["harvest_folder"]) / "tasks"
    for f in sorted(tasks.glob("task-*/batch.json")):
        if datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc) >= since:
            try:
                batches.append({"task": f.parent.name, **json.loads(f.read_text(encoding="utf-8"))})
            except ValueError:
                batches.append({"task": f.parent.name, "error": "batch.json is not JSON"})
    log = []
    lf = state_dir / "harvest.log"
    if lf.exists():
        cut = since.astimezone(ISRAEL).isoformat(timespec="seconds")
        log = collapse_log([ln for ln in lf.read_text(encoding="utf-8").splitlines() if ln[:25] >= cut])
    plan = {}
    pf = state_dir / "state.json"
    if pf.exists():
        plan["tokens_per_week_pct"] = json.loads(pf.read_text(encoding="utf-8")).get("tokens_per_week_pct")
    up = state_dir / "plan_usage.json"
    if up.exists():
        plan["last_reading"] = json.loads(up.read_text(encoding="utf-8"))
    return {"from": since.isoformat(), "to": now.isoformat(), "runs": runs, "batches": batches, "log": log,
            "plan": plan, "coverage": coverage, "previous": reviews[0] if reviews else None,
            "open_review_items": items[:50]}


def review(cfg, client, state_dir: Path, now: datetime, run=runner_mod._run, claude=None) -> dict:
    day = now.astimezone(ISRAEL).date().isoformat()
    folder = Path(cfg["harvest_folder"]) / "review" / day
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy(HERE / "review_CLAUDE.md", folder / "CLAUDE.md")
    # the day's close first: findings become stocks and one computation runs, so the review sees results
    try:
        close = client.post("harvest/close/", {})
    except Offline as exc:
        close = {"error": str(exc)}
    pk = packet(cfg, client, state_dir, now)
    pk["close"] = close
    (folder / "packet.json").write_text(json.dumps(pk, ensure_ascii=False, indent=1, default=str),
                                        encoding="utf-8")
    out = folder / "review.json"
    out.unlink(missing_ok=True)
    cmd = [claude or runner_mod.find_claude(), "-p", "--output-format", "json", "--max-turns", str(MAX_TURNS),
           "--allowedTools", TOOLS, "--permission-mode", "acceptEdits", "--model", cfg.get("model") or runner_mod.MODEL]
    try:
        run(cmd, str(folder), TIME_LIMIT_S, PROMPT)
    except runner_mod.subprocess.TimeoutExpired:
        pass  # whatever was written is still read
    if not out.exists():
        return {"posted": False, "reason": "no review.json"}
    try:
        body = json.loads(out.read_text(encoding="utf-8"))
    except ValueError as exc:
        return {"posted": False, "reason": f"review.json is not JSON: {exc}"}
    body["date"] = day
    try:
        res = client.post("harvest/review/", body)
    except Offline as exc:
        return {"posted": False, "reason": str(exc)}
    return {"posted": True, "review": (res or {}).get("review"), "verdict": body.get("verdict")}


def main(argv=None):
    ap = argparse.ArgumentParser(description="the daily review of the industry harvest")
    ap.add_argument("command", nargs="?", default="review", choices=["review", "packet"])
    a = ap.parse_args(argv)
    cfg = load_config()
    client, state = Client(cfg["base"], cfg["token"]), State(STATE_DIR)
    now = datetime.now(timezone.utc)
    if a.command == "packet":
        print(json.dumps(packet(cfg, client, STATE_DIR, now), ensure_ascii=False, indent=1, default=str))
        return 0
    res = review(cfg, client, STATE_DIR, now)
    state.log(f"daily review: {json.dumps(res, ensure_ascii=False)}", now)
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
