"""IN-8.1 asking the data (spec 5.9), with no model on the site: a member's
question waits in a queue, the PC takes it with a context the site builds
(as that member may see it), Claude Code answers from it, the answer lands,
the asker gets a mail, and an uncovered question becomes a research task."""
from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.utils import timezone

from industry import questions
from industry.harvester import loop
from industry.harvester.runner import AgentResult
from industry.models import (
    Finding,
    HarvestRun,
    Member,
    MetricKind,
    Profession,
    Question,
    ResearchTask,
    Source,
)

pytestmark = pytest.mark.django_db
TOKEN = "t-question-0123456789"


@pytest.fixture
def w(db, settings):
    settings.INDUSTRY_AGENT_TOKEN = TOKEN
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    other = User.objects.create_user("o@example.com", "o@example.com", "x")
    for u in (reader, other):
        Member.objects.create(user=u, level=Member.READER)
    emp = MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    civ = Profession.objects.create(code="2142", name_he="מהנדסים אזרחיים", name_en="Civil engineers", origin="isco")
    secret = Source.objects.create(kind="consultant", title="דוח סודי", tier="C", visibility="private")
    Finding.objects.create(metric=emp, profession=civ, value=21400, source=secret, year_from=2024,
                           status=Finding.ACCEPTED, locator="p. 3")
    return dict(avi=avi, reader=reader, other=other, civ=civ)


def ask(client, user, text="כמה מהנדסים אזרחיים יחסרו ב־2035?"):
    client.force_login(user)
    return client.post("/industry/questions/", {"text": text})


def test_a_member_asks_and_sees_it_queued(client, w):
    r = ask(client, w["reader"])
    q = Question.objects.get()
    assert r.status_code == 302 and r["Location"] == f"/industry/questions/{q.pk}/"
    assert q.status == Question.QUEUED and q.link.endswith(f"/industry/questions/{q.pk}/")
    html = client.get(f"/industry/questions/{q.pk}/").content.decode()
    assert "בתור" in html and 'http-equiv="refresh"' in html


def test_open_questions_are_capped(client, w):
    for i in range(questions.MAX_OPEN):
        ask(client, w["reader"], f"שאלה מספר {i}")
    r = ask(client, w["reader"], "עוד שאלה אחת")
    assert r.status_code == 200 and Question.objects.count() == questions.MAX_OPEN


def test_a_question_is_its_askers(client, w):
    ask(client, w["reader"])
    q = Question.objects.get()
    client.force_login(w["other"])
    assert client.get(f"/industry/questions/{q.pk}/").status_code == 404
    assert q.text not in client.get("/industry/questions/").content.decode()
    client.force_login(w["avi"])
    assert client.get(f"/industry/questions/{q.pk}/").status_code == 200


def test_the_context_finds_the_profession_through_a_hebrew_prefix_and_hides_private_sources(w):
    q = Question.objects.create(asker=w["reader"], text="והמהנדסים האזרחיים, כמה יחסרו?")
    task = questions.take()
    assert task["task"] == f"q{q.pk}" and task["kind"] == "question"
    (prof,) = task["context"]["professions"]
    assert prof["code"] == "2142"
    assert prof["findings"][0]["value"] == 21400 and prof["findings"][0]["source"]["title"] == "מקור פרטי"
    q.refresh_from_db()
    assert q.status == Question.ANSWERING and q.tries == 1


def test_landing_an_answer_mails_the_asker_and_records_the_tokens(w):
    q = Question.objects.create(asker=w["reader"], text="כמה מהנדסים?", link="https://x/industry/questions/1/")
    questions.take()
    questions.land(q.pk, {"answer": "כ־21,400 מועסקים (מקור פרטי, 2024).", "sureness": "medium",
                          "refs": [{"kind": "profession", "code": "2142", "label": "מהנדסים אזרחיים"}],
                          "tokens": 30000, "window": "day"})
    q.refresh_from_db()
    assert q.status == Question.ANSWERED and q.sureness == "medium" and q.refs[0]["code"] == "2142"
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["r@example.com"] and q.link in mail.outbox[0].body
    run = HarvestRun.objects.get()
    assert run.stop_reason == "question" and run.tokens_harvester == 30000


def test_an_uncovered_question_becomes_research(w):
    q = Question.objects.create(asker=w["reader"], text="כמה רופאי שיניים בנגב?")
    questions.take()
    questions.land(q.pk, {"answer": "אין עדיין נתונים על רופאי שיניים.", "uncovered": True})
    q.refresh_from_db()
    assert q.uncovered and q.task and "רופאי שיניים" in q.task.question
    assert ResearchTask.objects.count() == 1


def test_no_answer_goes_back_to_the_queue_then_fails(w):
    q = Question.objects.create(asker=w["reader"], text="x y z שאלה")
    for _ in range(questions.MAX_TRIES):
        questions.take()
        questions.land(q.pk, {"note": "time_limit"})
    q.refresh_from_db()
    assert q.status == Question.FAILED and q.tries == questions.MAX_TRIES


def test_a_stale_take_is_retried(w):
    q = Question.objects.create(asker=w["reader"], text="שאלה ישנה")
    questions.take()
    Question.objects.filter(pk=q.pk).update(taken_at=timezone.now() - timedelta(hours=1))
    assert questions.take()["task"] == f"q{q.pk}"


def test_the_api_is_the_agents(client, w):
    auth = {"HTTP_AUTHORIZATION": f"Bearer {TOKEN}"}
    assert client.get("/industry/api/harvest/question/next/", **auth).status_code == 204
    q = Question.objects.create(asker=w["reader"], text="מהנדסים אזרחיים")
    r = client.get("/industry/api/harvest/question/next/", **auth)
    assert r.status_code == 200 and r.json()["task"] == f"q{q.pk}"
    r = client.post(f"/industry/api/harvest/question/{q.pk}/answer/", {"answer": "תשובה"},
                    content_type="application/json", **auth)
    assert r.status_code == 201 and r.json()["status"] == "answered"
    assert client.post(f"/industry/api/harvest/question/{q.pk}/answer/", {"answer": "שוב"},
                       content_type="application/json", **auth).status_code == 409
    client.force_login(w["reader"])
    assert client.get("/industry/api/harvest/question/next/").status_code == 403


class FakeClient:
    def __init__(self, question):
        self.question, self.posts = question, []

    def get(self, path):
        if path == "harvest/question/next/":
            q, self.question = self.question, None
            return q
        return []

    def post(self, path, body):
        self.posts.append((path, body))
        return {"status": "answered"}


def test_the_pc_answers_a_question_before_taking_cells(tmp_path, monkeypatch):
    state = loop.State(tmp_path / "state")
    cfg = {"harvest_folder": str(tmp_path / "h"), "time_limit": 1800, "max_turns": 40}
    q = {"task": "q7", "kind": "question", "question": "?", "context": {}}
    client = FakeClient(q)
    seen = {}

    def fake_agent(task, folder, time_limit, max_turns):
        seen.update(task=task, time_limit=time_limit)
        return AgentResult("done", batch={"answer": "a", "sureness": "low"}, folder=str(tmp_path / "h" / "q7"))

    now = timezone.now()
    out = loop.answer_question(cfg, client, state, q, now, lambda: now, lambda since: [], fake_agent)
    assert out["state"] == "answered" and seen["task"]["kind"] == "question"
    assert seen["time_limit"] == loop.QUESTION_TIME_S
    path, body = client.posts[0]
    assert path == "harvest/question/7/answer/" and body["answer"] == "a" and "tokens" in body
    assert not list((tmp_path / "state" / "running").glob("*"))  # the hold is released
