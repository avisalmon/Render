"""Claude Code status line: shows the plan's 5-hour and weekly use, and saves
them for the harvester (plan.py). Installed as the statusLine command in
~/.claude/settings.json; reads the session JSON on stdin, prints one line.
Never fails the status line: any error prints a plain line."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

OUT = Path.home() / ".claude" / "industry-harvest" / "plan_usage.json"


def line(data: dict) -> str:
    rl = data.get("rate_limits") or {}
    parts = []
    for key, label in (("five_hour", "5h"), ("seven_day", "week")):
        pct = (rl.get(key) or {}).get("used_percentage")
        if pct is not None:
            parts.append(f"{label} {round(pct)}%")
    model = (data.get("model") or {}).get("display_name") or ""
    return " · ".join([p for p in [model] + parts if p])


def save(data: dict, out: Path = OUT, now: datetime | None = None) -> bool:
    rl = data.get("rate_limits")
    if not rl:
        return False
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps({"at": (now or datetime.now(timezone.utc)).isoformat(), "rate_limits": rl}),
                   encoding="utf-8")
    os.replace(tmp, out)
    return True


def install(settings: Path, command: str) -> str:
    """Set this script as the statusLine of Claude Code, unless one is set."""
    d = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
    if d.get("statusLine"):
        return "statusLine already set, left as it is"
    d["statusLine"] = {"type": "command", "command": command}
    settings.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return "statusLine set"


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "install":
        cmd = f'"{sys.executable}" "{Path(__file__).resolve()}"'
        print(install(Path.home() / ".claude" / "settings.json", cmd))
        return 0
    try:
        data = json.loads(sys.stdin.read() or "{}")
        save(data)
        print(line(data))
    except Exception:  # a status line must never break the session
        print("")
    return 0


if __name__ == "__main__":
    sys.exit(main())
