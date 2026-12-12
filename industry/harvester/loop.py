"""The harvester on the PC (spec 3.3, 3.5; sprint IN-1.8).

A scheduled task runs one tick every few minutes. A tick:
1. reads the tokens Claude Code used on this PC (usage.py);
2. reads the budget from the site;
3. asks the supervisor whether a task may start;
4. sends a heartbeat with the decision and the hourly token samples;
5. if it may: takes the weakest cells as one task, runs one agent on it,
   lands the agent's batch through the landing gate, and reports the run
   with its tokens.

Nothing in a tick waits or retries: what fails is reported and the next
tick decides again. Run state lives in ~/.claude/industry-harvest:
config.json, state.json (a usage-limit stop), running/ (one file per
agent at work), a STOP file (stops everything without the network), and
harvest.log.

    python -m industry.harvester.loop tick      one tick (the scheduled task)
    python -m industry.harvester.loop status    what the supervisor would decide now
    python -m industry.harvester.loop pause     pause from the PC (the board has the same button)
    python -m industry.harvester.loop resume
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import plan as plan_mod
from . import runner as runner_mod
from .client import Client, Offline
from .supervisor import PLAN_WEEK, decide
from .usage import ISRAEL, hourly, is_harvester, read_records, window_of

STATE_DIR = Path.home() / ".claude" / "industry-harvest"
DEFAULT_FOLDER = r"C:\Projects\Render-harvest"
SAMPLE_HOURS = 3


def load_config(state_dir: Path = STATE_DIR) -> dict:
    cfg = {"base": "https://babook.co.il", "a360_pull": True, "harvest_folder": DEFAULT_FOLDER, "plan_week": PLAN_WEEK,
           "time_limit": runner_mod.TIME_LIMIT_S, "max_turns": runner_mod.MAX_TURNS, "token": ""}
    f = state_dir / "config.json"
    if f.exists():
        cfg.update(json.loads(f.read_text(encoding="utf-8")))
    cfg["token"] = os.environ.get("INDUSTRY_AGENT_TOKEN") or cfg["token"]
    return cfg


class State:
    def __init__(self, root: Path):
        self.root = Path(root)
        (self.root / "running").mkdir(parents=True, exist_ok=True)

    def log(self, line, now):
        stamp = now.astimezone(ISRAEL).isoformat(timespec="seconds")
        with (self.root / "harvest.log").open("a", encoding="utf-8") as f:
            f.write(f"{stamp} {line}\n")
        (self.root / "last-tick.txt").write_text(f"{stamp} {line}\n", encoding="utf-8")

    def stopped(self):
        return (self.root / "STOP").exists()

    def _data(self):
        f = self.root / "state.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}

    def blocked_until(self):
        v = self._data().get("blocked_until")
        return datetime.fromisoformat(v) if v else None

    def _set(self, **kw):
        d = self._data()
        d.update(kw)
        (self.root / "state.json").write_text(json.dumps(d), encoding="utf-8")

    def block(self, until):
        self._set(blocked_until=until.isoformat())

    def estimate(self):
        return self._data().get("estimate")

    def remember_estimate(self, tokens):
        """The site's estimate from the latest finished runs (spec 3.5: learned, not guessed)."""
        self._set(estimate=int(tokens))

    def running(self, now, stale_after):
        """Agents at work; a file older than the time limit plus a margin is a
        dead run's and is removed (a crash must not hold a place for ever)."""
        n = 0
        for f in (self.root / "running").glob("*.json"):
            try:
                started = datetime.fromisoformat(json.loads(f.read_text(encoding="utf-8"))["started"])
            except (ValueError, KeyError, OSError):
                started = None
            if started is None or now - started > stale_after:
                f.unlink(missing_ok=True)
                continue
            n += 1
        return n

    def hold(self, task_id, now):
        f = self.root / "running" / f"task-{task_id}.json"
        f.write_text(json.dumps({"task": task_id, "started": now.isoformat(), "pid": os.getpid()}), encoding="utf-8")
        return f


def plan_week_of(state, records, now, path=None, plan_week=None, cfg=None):
    """How full the plan's week is (plan.py): read when Avi's status line saved
    it lately, else estimated from this PC's tokens and the last calibration."""
    reading = plan_mod.read(path or state.root / "plan_usage.json", now)
    cfg = cfg or {}
    since = plan_mod.week_start(reading, now, plan_mod.known_reset(cfg))
    tokens = sum(r.weighted() for r in records if r.at >= since)
    per = plan_mod.calibrate(reading, tokens)
    if per:
        state._set(tokens_per_week_pct=per)
    pct, how = plan_mod.estimate(reading, tokens, per or state._data().get("tokens_per_week_pct"), plan_week)
    return {"pct": None if pct is None else round(pct, 1), "how": how, "stop_at": plan_mod.week_stop(cfg, now),
            "week_tokens": tokens, "five_pct": reading and reading.get("five_pct")}


def samples(records, folders, now, hours=SAMPLE_HOURS):
    cut = now - timedelta(hours=hours)
    out = []
    for row in hourly([r for r in records if r.at >= cut], folders):
        start = datetime.fromisoformat(row["hour"])
        out.append({"start": start.isoformat(), "end": (start + timedelta(hours=1)).isoformat(),
                    "window": row["window"], "harvester": row["harvester"], "all": row["all"]})
    return out


ONE_PER_TASK = {"demand_model"}   # a model is a whole piece of research (IN-1.20)


def pick(cells, per_task):
    """Cells of one metric, the first cell's metric first, up to per_task: one
    table of the CBS usually gives a metric for many professions at once, so a
    task about one metric across subjects is cheaper than one subject's metrics."""
    if not cells:
        return []
    key = cells[0].get("metric")
    if key in ONE_PER_TASK:
        per_task = 1
    return [c["id"] for c in cells if c.get("metric") == key][:per_task]


def run_tokens(records, folder, since):
    """The run's own tokens: messages since it started, in its task folder."""
    return sum(r.weighted() for r in records if r.at >= since and is_harvester(r, [folder]))


def _utcnow():
    return datetime.now(timezone.utc)


def tick(cfg, client, state: State, clock=_utcnow, records_fn=read_records, run_agent=runner_mod.run_agent):
    now = clock()
    folders = [cfg["harvest_folder"]]
    if state.stopped():
        state.log("stopped: the STOP file is there", now)
        return {"state": "stopped", "reason": "STOP file"}
    records = records_fn(since=now - timedelta(days=7))
    try:
        budgets = client.get("harvest/budget/")
    except Offline as exc:
        state.log(f"offline: {exc}", now)
        return {"state": "offline", "reason": str(exc)}
    if cfg.get("a360_pull"):
        pull_a360(cfg, client, state, now)
    stale = timedelta(seconds=int(cfg["time_limit"])) + timedelta(minutes=10)
    estimate = int(state.estimate() or cfg.get("estimate") or 200_000)
    week = plan_week_of(state, records, now, plan_week=int(cfg["plan_week"]), cfg=cfg)
    d = decide(now, records, folders, budgets, estimate, running=state.running(now, stale),
               blocked_until=state.blocked_until(), plan_week=int(cfg["plan_week"]), week_pct=week["pct"],
               week_stop=week["stop_at"])
    beat = {"state": d.state, "reason": d.reason, "window": d.window, "usage": samples(records, folders, now),
            "plan": week}
    try:
        client.post("harvest/heartbeat/", beat)
        if not d.go:
            state.log(f"{d.state}: {d.reason}", now)
            return {"state": d.state, "reason": d.reason}
        question = client.get("harvest/question/next/")
        if question:
            return answer_question(cfg, client, state, question, now, clock, records_fn, run_agent)
        cells = client.get(f"harvest/next/?limit={d.cells * 4}") or []
        ids = pick(cells, d.cells)
        if not ids:
            state.log("nothing to do: no open cell in a running wave", now)
            return {"state": "idle", "reason": "no open cell"}
        task = client.post("harvest/claim/", {"cells": ids, "minutes": int(cfg["time_limit"]) // 60 + 10})
    except Offline as exc:
        state.log(f"offline: {exc}", now)
        return {"state": "offline", "reason": str(exc)}
    if not task:
        state.log("the cells were taken meanwhile", now)
        return {"state": "idle", "reason": "cells taken"}

    if task.get("estimate"):
        state.remember_estimate(task["estimate"])
    hold = state.hold(task["task"], now)
    started = now
    try:
        kw = {"model": cfg["model"]} if cfg.get("model") else {}
        res = run_agent(task, cfg["harvest_folder"], time_limit=int(cfg["time_limit"]),
                        max_turns=int(cfg["max_turns"]), **kw)
        landed, reason, note = 0, res.stop_reason, res.note
        if res.stop_reason == "usage_limit" and res.blocked_until:
            state.block(res.blocked_until)
        if res.batch:  # done, or stopped with work saved on the way (PM-137)
            try:
                out = client.post("land/", res.batch) or {}
            except Offline as exc:
                out, reason, note = {}, "failure", f"landing failed: {exc}"
            landed = int(out.get("landed") or 0)
            if out.get("status") == "failed" or (reason == "done" and out.get("status") != "not_found"
                                                 and landed == 0 and out.get("rejected")):
                reason, note = "bad_batch", json.dumps(out.get("rejected") or out.get("status"))[:1000]
        finished = clock()
        recs = records_fn(since=started - timedelta(minutes=1))
        mine = run_tokens(recs, res.folder or runner_mod.task_folder(cfg["harvest_folder"], task["task"]), started)
        report = {"task": task["task"], "started": started.isoformat(), "finished": finished.isoformat(),
                  "window": window_of(started), "batches": 1 if res.batch else 0, "landed": landed,
                  "tokens_harvester": mine, "tokens_all": sum(r.weighted() for r in recs if r.at >= started),
                  "stop_reason": reason, "note": note}
        try:
            fin = client.post("harvest/finish/", report) or {}
            client.post("harvest/heartbeat/", {"state": "running", "task": task["task"], "window": window_of(started),
                                               "reason": f"task {task['task']} ended: {reason}",
                                               "usage": samples(recs, folders, finished)})
        except Offline as exc:
            fin = {"error": str(exc)}
        state.log(f"task {task['task']}: {reason}, landed {landed}, {mine:,} tokens"
                  + (", parked" if fin.get("parked") else ""), now)
        return {"state": "ran", "task": task["task"], "stop_reason": reason, "landed": landed,
                "parked": bool(fin.get("parked"))}
    finally:
        hold.unlink(missing_ok=True)


A360_EVERY = timedelta(hours=24)


def _read_public(url, timeout=60):
    import urllib.request
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "industry-harvester"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def pull_a360(cfg, client, state, now, read=_read_public):
    """IN-11.1: once a day, read Academia360's public routes and post them to
    industry, which lands them. No model and no tokens, so it runs whatever
    the supervisor decides; a failure is logged and waits for tomorrow."""
    last = state._data().get("a360_at")
    if last and now - datetime.fromisoformat(last) < A360_EVERY:
        return None
    try:
        plan = client.get("harvest/a360/") or {}
        base = cfg["base"].rstrip("/") + "/academia360/api/"
        payload = {r: read(f"{base}{r}/?format=json") for r in plan.get("routes", [])}
        res = client.post("harvest/a360/", payload)
    except (Offline, OSError, ValueError) as exc:
        state.log(f"academia360 pull failed: {exc}", now)
        res = None
    state._set(a360_at=now.isoformat())
    if res is not None:
        state.log(f"academia360 pull: {res}", now)
    return res


QUESTION_TIME_S = 600   # a question is answered from the context the site sent; no long research
QUESTION_TURNS = 12


def answer_question(cfg, client, state, question, now, clock, records_fn, run_agent):
    """IN-8: a member's question first, since someone is waiting for it. The
    agent answers only from the context in task.json (CLAUDE.md, "kind:
    question"); the answer and its tokens go back to the site."""
    hold = state.hold(question["task"], now)
    started = now
    try:
        res = run_agent(question, cfg["harvest_folder"], time_limit=QUESTION_TIME_S, max_turns=QUESTION_TURNS)
        if res.stop_reason == "usage_limit" and res.blocked_until:
            state.block(res.blocked_until)
        recs = records_fn(since=started - timedelta(minutes=1))
        mine = run_tokens(recs, res.folder or runner_mod.task_folder(cfg["harvest_folder"], question["task"]),
                          started)
        body = dict(res.batch or {}) if res.stop_reason == "done" else {"note": f"{res.stop_reason}: {res.note}"}
        body.update({"tokens": mine, "window": window_of(started)})
        pk = str(question["task"]).lstrip("q")
        try:
            out = client.post(f"harvest/question/{pk}/answer/", body) or {}
        except Offline as exc:
            out = {"error": str(exc)}
        state.log(f"question {pk}: {res.stop_reason}, {out.get('status', out.get('error', ''))}, {mine:,} tokens", now)
        return {"state": "answered", "question": pk, "stop_reason": res.stop_reason, "status": out.get("status")}
    finally:
        hold.unlink(missing_ok=True)


def set_paused(client, paused: bool):
    for b in client.get("budgets/") or []:
        client.patch(f"budgets/{b['id']}/", {"paused": paused})


def main(argv=None):
    ap = argparse.ArgumentParser(description="the industry harvester on this PC")
    ap.add_argument("command", choices=["tick", "status", "pause", "resume"])
    a = ap.parse_args(argv)
    cfg = load_config()
    if not cfg["token"]:
        print("no agent token: set INDUSTRY_AGENT_TOKEN or put it in config.json", file=sys.stderr)
        return 2
    client, state = Client(cfg["base"], cfg["token"]), State(STATE_DIR)
    if a.command == "tick":
        print(json.dumps(tick(cfg, client, state), ensure_ascii=False))
    elif a.command == "status":
        now = datetime.now(timezone.utc)
        recs = read_records(since=now - timedelta(days=7))
        budgets = client.get("harvest/budget/")
        d = decide(now, recs, [cfg["harvest_folder"]], budgets, int(state.estimate() or cfg.get("estimate") or 200_000),
                   running=state.running(now, timedelta(seconds=int(cfg["time_limit"]) + 600)),
                   blocked_until=state.blocked_until(), plan_week=int(cfg["plan_week"]))
        print(json.dumps({"go": d.go, "state": d.state, "reason": d.reason, "window": d.window,
                          "room": d.room, "used": d.used}, ensure_ascii=False, indent=2))
    else:
        set_paused(client, a.command == "pause")
        print(a.command + "d")
    return 0


if __name__ == "__main__":
    sys.exit(main())
