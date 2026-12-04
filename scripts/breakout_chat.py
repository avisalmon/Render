"""Read the conversations teachers have with breakout's writing assistant,
in production or in dev, as transcripts (B.6.4, the agent's window).

    python scripts/breakout_chat.py [--prod|--dev|--base URL] list
    python scripts/breakout_chat.py --prod show <idea id>
    python scripts/breakout_chat.py --prod last            # the newest conversation

The token comes from the environment, `BREAKOUT_AGENT_TOKEN` (on Windows,
also the user's own environment in the registry, so a shell started before
the variable was set still finds it). It reads as the admin account, sees
that account's own conversations and nothing else, and cannot write
(breakout/agent_auth.py). What it prints is a teacher's words and the
model's answers: read them to learn what the assistant gets wrong, and
keep them out of commits and chat logs that leave this PC.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

PROD = "https://babook.co.il"
DEV = "http://127.0.0.1:8000"


def token_from_environment():
    value = os.environ.get("BREAKOUT_AGENT_TOKEN", "")
    if value or not sys.platform.startswith("win"):
        return value
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            return winreg.QueryValueEx(key, "BREAKOUT_AGENT_TOKEN")[0]
    except OSError:
        return ""


class Client:
    def __init__(self, base, token):
        self.base, self.token = base.rstrip("/"), token

    def get(self, path, **params):
        url = f"{self.base}/breakout/api/{path}/"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"Accept": "application/json", "Authorization": f"Bearer {self.token}"})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            sys.exit(f"{e.code} from {url}: {e.read().decode('utf-8', 'replace')[:300]}")

    def all(self, path, **params):
        """Every row, through DRF's pagination when there is one."""
        data = self.get(path, **params)
        if isinstance(data, list):
            return data
        rows = list(data.get("results", []))
        while data.get("next"):
            req = urllib.request.Request(data["next"], headers={"Accept": "application/json", "Authorization": f"Bearer {self.token}"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            rows += data.get("results", [])
        return rows


ROLE = {"teacher": "המורה", "ai": "העוזר"}
STATE = {"pending": "ממתין לאישור", "applied": "הוחל", "declined": "נדחה", "": ""}


def transcript(idea, messages):
    """The conversation as people read it: who, what kind of turn, the
    words, and for a proposal its changes and what became of them."""
    lines = [f"# שיחה {idea.get('id')}: {idea.get('title') or '(בלי שם)'}",
             f"מצב: {idea.get('state')} · אתגר: {idea.get('experience') or 'עוד לא נבנה'} · עודכנה: {idea.get('updated_at', '')[:16]}",
             f"כרטיס: {idea.get('theme') or ''} · כיתות {idea.get('audience_from')}-{idea.get('audience_to')} · "
             f"{idea.get('duration_minutes') or '?'} דקות · {idea.get('station_count') or '?'} תחנות", ""]
    for n, m in enumerate(messages, start=1):
        who = ROLE.get(m.get("role"), m.get("role"))
        kind = {"build": " (בנייה)", "edit": " (שינוי)"}.get(m.get("kind"), "")
        state = f" [{m.get('state')}]" if m.get("state") != "done" else ""
        cost = f" · ${float(m.get('cost_usd') or 0):.3f}" if m.get("role") == "ai" and m.get("cost_usd") else ""
        took = f" · {int(m.get('took_ms') or 0) / 1000:.0f} שנ׳" if m.get("role") == "ai" and m.get("took_ms") else ""
        lines.append(f"--- {n}. {who}{kind}{state} · {m.get('created_at', '')[11:16]}{cost}{took}")
        lines.append((m.get("text") or "").strip())
        if m.get("changes"):
            lines.append(f"  הצעה ({STATE.get(m.get('changes_state'), m.get('changes_state'))}):")
            for c in m["changes"]:
                shown = c.get("shown") or c.get("summary") or (c.get("value") if isinstance(c.get("value"), str) else json.dumps(c.get("value"), ensure_ascii=False))
                shown = " ".join(str(shown).split())
                lines.append(f"  - {c.get('label')}: {shown[:300]}")
        lines.append("")
    return "\n".join(lines)


def challenge_text(exp, stations, figures):
    """A built challenge as its stations read: the words, the solution, the
    figures described, so a transcript's "I don't see it" can be checked."""
    lines = [f"# אתגר {exp.get('id')}: {exp.get('title')} ({exp.get('slug')}) · {exp.get('status')}", ""]
    for s in sorted(stations, key=lambda s: s.get("order", 0)):
        lines.append(f"## תחנה {s.get('order')}: {s.get('name')} · פתרון: {s.get('solution')} · תורמת: {s.get('contribution')}")
        for field, title in (("story_text", "הסיפור"), ("puzzle_text", "החידה")):
            if s.get(field):
                lines += [f"[{title}]", s[field].strip()]
        mine = [f for f in figures if f.get("station") == s.get("id")]
        for f in mine:
            lines.append(f"[תרשים] {f.get('key')}: {json.dumps(f.get('params'), ensure_ascii=False)[:400]}")
        lines.append("")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    where = p.add_mutually_exclusive_group()
    where.add_argument("--prod", action="store_true")
    where.add_argument("--dev", action="store_true")
    where.add_argument("--base")
    p.add_argument("--token", default=token_from_environment())
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="the conversations, newest first")
    show = sub.add_parser("show", help="one conversation as a transcript")
    show.add_argument("id", type=int)
    sub.add_parser("last", help="the newest conversation as a transcript")
    ch = sub.add_parser("challenge", help="a built challenge: its stations' words and figures")
    ch.add_argument("which", help="the experience's id or slug")
    a = p.parse_args()
    if not a.token:
        sys.exit("No token: set BREAKOUT_AGENT_TOKEN (the window is closed without it).")
    base = a.base or (PROD if a.prod else DEV)
    c = Client(base, a.token)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.command == "challenge":
        exps = c.all("experiences")
        exp = next((e for e in exps if str(e.get("id")) == a.which or e.get("slug") == a.which), None) or sys.exit(f"no challenge {a.which}")
        stations = [s for s in c.all("stations") if s.get("experience") == exp["id"]]
        ids = {s["id"] for s in stations}
        figures = [f for f in c.all("figures") if f.get("station") in ids]
        print(challenge_text(exp, stations, figures))
        return
    ideas = sorted(c.all("ideas"), key=lambda i: i.get("updated_at") or "", reverse=True)
    if a.command == "list":
        for i in ideas:
            print(f"{i['id']:>4}  {i.get('updated_at', '')[:16]}  {i.get('state'):<8}  {i.get('title') or '(בלי שם)'}")
        if not ideas:
            print("(אין שיחות)")
        return
    if a.command == "last":
        if not ideas:
            sys.exit("(אין שיחות)")
        idea = ideas[0]
    else:
        idea = next((i for i in ideas if i["id"] == a.id), None) or sys.exit(f"no conversation {a.id}")
    print(transcript(idea, c.all("idea-messages", idea=idea["id"])))


if __name__ == "__main__":
    main()
