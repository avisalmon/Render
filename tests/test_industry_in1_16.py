"""IN-1.16: the daily review of the harvest (Avi 2026-12-11: a post-mortem
every day, of the work and of how it serves the app's purpose)."""
import json
from datetime import datetime, timezone

import pytest
from django.contrib.auth.models import User

from industry.harvester import review
from industry.models import HarvestReview

TOKEN = "t-review-0123456789"
NOW = datetime(2026, 12, 11, 7, 30, tzinfo=timezone.utc)   # 09:30 in Israel
GOOD = {"verdict": "mixed", "summary": "24 ממצאים טובים, יקר מדי",
        "numbers": {"tasks": 4, "findings landed": 24}, "proposals": ["משימה לפי טבלה"], "report": "הדוח"}


class FakeClient:
    def __init__(self):
        self.posted = []

    def get(self, path):
        return {"runs/": [{"task": 2, "started": "2026-12-10T21:00:43Z", "stop_reason": "done", "landed": 9},
                          {"task": 1, "started": "2026-12-09T17:04:12Z", "stop_reason": "bad_batch", "landed": 0}],
                "harvest-reviews/": [],
                "cells/": [{"wave": 1, "state": "one_source"}, {"wave": 1, "state": "empty"},
                           {"wave": 1, "state": "empty"}],
                "review/": [{"kind": "jump", "status": "open"}, {"kind": "hole", "status": "answered"}]}[path]

    def post(self, path, body):
        self.posted.append((path, body))
        return {"review": 1}


def setup(tmp_path):
    folder = tmp_path / "harvest"
    t = folder / "tasks" / "task-2"
    t.mkdir(parents=True)
    (t / "batch.json").write_text(json.dumps({"note": "LFS", "findings": [{"value": 4700}]}), encoding="utf-8")
    state = tmp_path / "state"
    state.mkdir()
    (state / "harvest.log").write_text("\n".join([
        "2026-12-10T08:00:00+02:00 waiting_for_avi: old line",
        "2026-12-11T01:20:43+02:00 waiting_for_window: the next task needs about 1,523,624 tokens",
        "2026-12-11T01:25:43+02:00 waiting_for_window: the next task needs about 1,523,624 tokens",
        "2026-12-11T01:30:43+02:00 waiting_for_window: the next task needs about 1,523,624 tokens",
        "2026-12-11T02:00:43+02:00 task 5: done, landed 30, 900,000 tokens"]), encoding="utf-8")
    return {"harvest_folder": str(folder)}, state


def test_the_log_repeats_collapse():
    out = review.collapse_log(["a waiting_for_window: x", "b waiting_for_window: x", "c waiting_for_window: x",
                               "d task 5: done"])
    assert out == ["a waiting_for_window: x", "   (the line above 2 more times)", "d task 5: done"]


def test_the_packet_holds_the_day(tmp_path):
    cfg, state = setup(tmp_path)
    p = review.packet(cfg, FakeClient(), state, NOW)
    assert [r["task"] for r in p["runs"]] == [2]                       # yesterday's only
    assert p["batches"][0]["task"] == "task-2" and p["batches"][0]["findings"][0]["value"] == 4700
    assert not any("old line" in ln for ln in p["log"]) and "   (the line above 2 more times)" in p["log"]
    assert p["coverage"] == {"wave 1": {"one_source": 1, "empty": 2}}
    assert p["open_review_items"] == [{"kind": "jump", "status": "open"}]


def test_a_review_runs_one_agent_on_opus_and_posts_its_answer(tmp_path):
    cfg, state = setup(tmp_path)
    seen = {}

    def run(cmd, cwd, timeout, prompt):
        seen.update(cmd=cmd, cwd=cwd)
        (review.Path(cwd) / "review.json").write_text(json.dumps(GOOD, ensure_ascii=False), encoding="utf-8")
        return 0, "{}", ""
    client = FakeClient()
    res = review.review(cfg, client, state, NOW, run=run, claude="c")
    assert res == {"posted": True, "review": 1, "verdict": "mixed"}
    assert seen["cwd"].endswith("2026-12-11") and "--model" in seen["cmd"]
    assert (review.Path(seen["cwd"]) / "CLAUDE.md").read_text(encoding="utf-8").startswith("# The daily review")
    assert client.posted[0][0] == "harvest/close/"  # the day's close comes first (IN-1.19)
    path, body = client.posted[-1]
    assert path == "harvest/review/" and body["date"] == "2026-12-11" and body["verdict"] == "mixed"


def test_no_answer_posts_nothing(tmp_path):
    cfg, state = setup(tmp_path)
    client = FakeClient()
    res = review.review(cfg, client, state, NOW, run=lambda *a: (0, "", ""), claude="c")
    assert not res["posted"] and [p for p, _ in client.posted] == ["harvest/close/"]


@pytest.mark.django_db
def test_the_site_keeps_one_review_a_day_and_shows_it(client, settings):
    settings.INDUSTRY_AGENT_TOKEN = TOKEN
    User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    auth = {"HTTP_AUTHORIZATION": f"Bearer {TOKEN}"}
    url = "/industry/api/harvest/review/"
    assert client.post(url, {**GOOD, "date": "2026-12-11"}, content_type="application/json", **auth).status_code == 201
    again = {**GOOD, "date": "2026-12-11", "verdict": "good"}
    assert client.post(url, again, content_type="application/json", **auth).status_code == 201
    assert HarvestReview.objects.count() == 1 and HarvestReview.objects.get().verdict == "good"
    assert client.post(url, {"date": "2026-12-11", "verdict": "great", "report": "x"},
                       content_type="application/json", **auth).status_code == 400
    client.login(username="avi@example.com", password="x")
    page = client.get("/industry/harvest/reviews/").content.decode()
    assert "משימה לפי טבלה" in page and "טובה" in page
    assert "הבדיקה היומית" in client.get("/industry/harvest/").content.decode()
    client.logout()
    assert client.get("/industry/harvest/reviews/").status_code in (302, 403, 404)
