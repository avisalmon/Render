"""B.6.4: the agent's window. One token reads the admin's conversations with
the writing assistant through the API, as transcripts, and writes nothing;
unset or wrong, the door is closed; outside the two viewsets it is no key."""

import json
import sys
from pathlib import Path

import pytest
from django.contrib.auth.models import User
from django.test import Client

from breakout import access
from breakout.models import Idea, IdeaMessage

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import breakout_chat  # noqa: E402

TOKEN = "window-token-for-tests"


@pytest.fixture
def world(db, settings):
    settings.BREAKOUT_AGENT_TOKEN = TOKEN
    avi = User.objects.create_superuser("avi", "avi@example.com", "pw", first_name="אבי")
    p = access.profile_for(avi)
    p.is_teacher, p.is_creator = True, True
    p.save()
    dana = User.objects.create_user("dana", "dana@example.com", "pw")
    p = access.profile_for(dana)
    p.is_teacher, p.is_creator = True, True
    p.save()
    mine = Idea.objects.create(author=avi, title="ההודעה שהשתבשה", theme="הצפנה", audience_from=9, audience_to=9)
    IdeaMessage.objects.create(idea=mine, role="teacher", text="משהו על הצפנה")
    IdeaMessage.objects.create(idea=mine, role="ai", text="אפשר לבנות אתגר", model="x", cost_usd="0.004")
    IdeaMessage.objects.create(idea=mine, role="teacher", kind="edit", text="תרשים בבקשה")
    IdeaMessage.objects.create(idea=mine, role="ai", kind="edit", text="הנה", changes_state="applied",
                               changes=[{"target": "figures", "station": 1, "label": "תחנה 1: תרשימים מצוירים", "shown": "רשת 4×4"}])
    hers = Idea.objects.create(author=dana, title="של דנה")
    IdeaMessage.objects.create(idea=hers, role="teacher", text="סודי")
    return avi, dana, mine, hers


def _bearer(token):
    return {"HTTP_AUTHORIZATION": f"Bearer {token}"}


def test_the_token_reads_the_admins_conversations_and_no_one_elses(world):
    avi, dana, mine, hers = world
    c = Client()
    r = c.get("/breakout/api/ideas/", **_bearer(TOKEN))
    assert r.status_code == 200
    rows = r.json()["results"] if isinstance(r.json(), dict) else r.json()
    assert [i["id"] for i in rows] == [mine.pk]
    r = c.get(f"/breakout/api/idea-messages/?idea={mine.pk}", **_bearer(TOKEN))
    msgs = r.json()["results"] if isinstance(r.json(), dict) else r.json()
    assert [m["text"] for m in msgs] == ["משהו על הצפנה", "אפשר לבנות אתגר", "תרשים בבקשה", "הנה"]
    r = c.get(f"/breakout/api/idea-messages/?idea={hers.pk}", **_bearer(TOKEN))
    msgs = r.json()["results"] if isinstance(r.json(), dict) else r.json()
    assert msgs == []


def test_the_door_is_closed_without_a_token_with_a_wrong_one_and_when_unset(world, settings):
    c = Client()
    assert c.get("/breakout/api/ideas/").status_code in (401, 403)
    assert c.get("/breakout/api/ideas/", **_bearer("wrong")).status_code in (401, 403)
    settings.BREAKOUT_AGENT_TOKEN = ""
    assert c.get("/breakout/api/ideas/", **_bearer("")).status_code in (401, 403)
    assert c.get("/breakout/api/ideas/", **_bearer(TOKEN)).status_code in (401, 403)


def test_the_token_writes_nothing_and_opens_nothing_else(world):
    avi, dana, mine, hers = world
    c = Client()
    r = c.post("/breakout/api/ideas/", json.dumps({"title": "x"}), content_type="application/json", **_bearer(TOKEN))
    assert r.status_code == 403 and Idea.objects.filter(title="x").count() == 0
    assert c.delete(f"/breakout/api/ideas/{mine.pk}/", **_bearer(TOKEN)).status_code == 403
    assert Idea.objects.filter(pk=mine.pk).exists()
    # The same token on a viewset that never lists the class is no key (the
    # experiences and their children do list it since B.6.5, read-only).
    assert c.get("/breakout/api/profiles/", **_bearer(TOKEN)).status_code in (401, 403)
    assert c.get("/breakout/api/experiences/", **_bearer(TOKEN)).status_code == 200
    assert c.post("/breakout/api/experiences/", json.dumps({"title": "x"}), content_type="application/json", **_bearer(TOKEN)).status_code == 403


def test_the_transcript_reads_like_the_conversation(world):
    avi, dana, mine, hers = world
    c = Client()
    idea = c.get(f"/breakout/api/ideas/{mine.pk}/", **_bearer(TOKEN)).json()
    r = c.get(f"/breakout/api/idea-messages/?idea={mine.pk}", **_bearer(TOKEN)).json()
    msgs = r["results"] if isinstance(r, dict) else r
    text = breakout_chat.transcript(idea, msgs)
    assert text.startswith(f"# שיחה {mine.pk}: ההודעה שהשתבשה")
    assert "1. המורה" in text and "2. העוזר" in text and "$0.004" in text
    assert "4. העוזר (שינוי)" in text and "הצעה (הוחל):" in text and "תחנה 1: תרשימים מצוירים: רשת 4×4" in text
    assert "סודי" not in text
