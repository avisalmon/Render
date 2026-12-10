"""One headless Claude Code agent run for one task (spec 3.5, IN-1.8).

The agent runs in its own folder under the harvest folder, so its tokens
are told apart from Avi's by the session's folder. It reads the task from
task.json, follows the harvest folder's CLAUDE.md, and writes its answer
to batch.json in the landing gate's one format. Every run has a time limit
and a turn limit; past the time limit the whole process tree is killed.
A usage limit is recognised and reported, never retried here.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

TIME_LIMIT_S = 30 * 60
MAX_TURNS = 40
TOOLS = "WebSearch,WebFetch,Read,Write,Edit,Glob,Grep"
USAGE_LIMIT = re.compile(r"usage limit|hit your limit|limit reached|rate[_ ]limit", re.I)
RESET_EPOCH = re.compile(r"\|(\d{10})\b")
PROMPT = ("Read task.json in this folder and do the task as the CLAUDE.md of the harvest folder says. "
          "Write your answer to batch.json in this folder, in the batch format, and nothing else.")


@dataclass
class AgentResult:
    stop_reason: str            # done / time_limit / turn_limit / usage_limit / failure / no_batch / bad_batch
    batch: dict | None = None
    note: str = ""
    blocked_until: datetime | None = None
    folder: str = ""


def task_folder(harvest_folder, task_id) -> Path:
    return Path(harvest_folder) / "tasks" / f"task-{task_id}"


def find_claude():
    """The newest claude.exe of the VS Code extension (as the mail bots use),
    else whatever is on the PATH."""
    ext = Path.home() / ".vscode" / "extensions"
    found = []
    for exe in ext.glob("anthropic.claude-code-*-win32-x64/resources/native-binary/claude.exe"):
        ver = exe.parts[-4].split("claude-code-")[1].split("-")[0]
        try:
            found.append((tuple(int(x) for x in ver.split(".")), exe))
        except ValueError:
            continue
    if found:
        return str(max(found)[1])
    return shutil.which("claude") or "claude"


def _run(cmd, cwd, timeout, prompt):
    """Run and return (code, out, err); raises subprocess.TimeoutExpired after
    killing the whole tree (a node child of claude must not stay behind).
    The prompt goes in on stdin, so claude never sits waiting for input (the
    mail bots hung for an hour that way)."""
    p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, encoding="utf-8", errors="replace")
    try:
        out, err = p.communicate(input=prompt, timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        p.kill()
        p.communicate()
        raise
    return p.returncode, out, err


def blocked_until_from(text, now):
    m = RESET_EPOCH.search(text or "")
    if m:
        return datetime.fromtimestamp(int(m.group(1)), tz=timezone.utc)
    return now + timedelta(hours=1)  # unknown reset: wait an hour, never a loop


def run_agent(task: dict, harvest_folder, now=None, run=_run, claude=None,
              time_limit=TIME_LIMIT_S, max_turns=MAX_TURNS) -> AgentResult:
    now = now or datetime.now(timezone.utc)
    folder = task_folder(harvest_folder, task["task"])
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    out_file = folder / "batch.json"
    if out_file.exists():
        out_file.unlink()  # an answer from an earlier try is not this run's answer
    claude = claude or find_claude()
    cmd = [claude, "-p", "--output-format", "json", "--max-turns", str(max_turns),
           "--allowedTools", TOOLS, "--permission-mode", "acceptEdits"]
    try:
        code, out, err = run(cmd, str(folder), time_limit, PROMPT)
    except subprocess.TimeoutExpired:
        return AgentResult("time_limit", note=f"stopped after {time_limit // 60} minutes", folder=str(folder))
    except OSError as exc:
        return AgentResult("failure", note=f"could not start claude: {exc}", folder=str(folder))

    text = f"{out}\n{err}"
    meta = {}
    try:
        meta = json.loads(out) if out and out.strip().startswith("{") else {}
    except ValueError:
        meta = {}
    if USAGE_LIMIT.search(str(meta.get("result", "")) + text) and (code != 0 or meta.get("is_error")):
        return AgentResult("usage_limit", note=text.strip()[-300:], blocked_until=blocked_until_from(text, now),
                           folder=str(folder))
    if meta.get("subtype") == "error_max_turns":
        return AgentResult("turn_limit", note=f"stopped after {max_turns} turns", folder=str(folder))
    if code != 0 or meta.get("is_error"):
        return AgentResult("failure", note=text.strip()[-300:], folder=str(folder))
    if not out_file.exists():
        return AgentResult("no_batch", note="the agent wrote no batch.json", folder=str(folder))
    try:
        batch = json.loads(out_file.read_text(encoding="utf-8"))
    except ValueError as exc:
        return AgentResult("bad_batch", note=f"batch.json is not JSON: {exc}", folder=str(folder))
    if not isinstance(batch, dict):
        return AgentResult("bad_batch", note="batch.json is not an object", folder=str(folder))
    batch["task"] = task["task"]
    return AgentResult("done", batch=batch, folder=str(folder))
