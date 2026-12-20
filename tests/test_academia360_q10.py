"""Academia360 Q.10: the program's lead, 2026-12-20 (spec 7.2, row 29).

Events can be catalogued as a milestone of the program, "אבן דרך".
"""

from datetime import date

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from academia360.models import ForumEvent, Program, Role

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""


@pytest.fixture
def program(db):
    return Program.objects.create(slug="academia-360", name="אקדמיה 360")


def _member(name="member"):
    u = User.objects.create_user(name, f"{name}@example.com", "pw-12345-x")
    Role.objects.create(user=u, kind=Role.COMMITTEE_MEMBER)
    return u


def test_milestone_is_an_event_kind():
    assert dict(ForumEvent.KINDS)["milestone"] == "אבן דרך"
    # the catch-all "אירוע" stays last in the form
    assert ForumEvent.KINDS[-1][0] == ForumEvent.OTHER


def test_the_event_form_offers_and_saves_a_milestone(client, program):
    client.force_login(_member())
    page = client.get(reverse("academia360:events")).content.decode()
    assert 'value="milestone"' in page and "אבן דרך" in page
    client.post(reverse("academia360:event_new"), {"title": "אבן דרך לבדיקה", "kind": "milestone",
                                                   "when": "day", "starts_on": "2027-03-01", "circle": "public"})
    ev = ForumEvent.objects.get(title="אבן דרך לבדיקה")
    assert ev.kind == "milestone"
    edit = client.get(reverse("academia360:event", args=[ev.pk])).content.decode()
    assert 'value="milestone" selected' in edit


def test_a_milestone_shows_its_kind_on_the_list_and_its_page(client, program):
    ev = ForumEvent.objects.create(program=program, title="השקת התוכנית לבדיקה", kind="milestone",
                                   starts_on=date(2025, 1, 15), circle="public", published=True)
    row = client.get(reverse("academia360:events")).content.decode().split("השקת התוכנית לבדיקה", 1)[1]
    assert "אבן דרך" in row.split("</a>", 1)[0]
    lede = client.get(reverse("academia360:event", args=[ev.pk])).content.decode()
    assert "אבן דרך" in lede.split('class="a360-lede"', 1)[1].split("</p>", 1)[0]


def test_only_the_committee_may_set_the_kind(client, program):
    leader = User.objects.create_user("lead", "lead@example.com", "pw-12345-x")
    Role.objects.create(user=leader, kind=Role.LEADER)
    client.force_login(leader)
    r = client.post(reverse("academia360:event_new"), {"title": "ניסיון של מוביל", "kind": "milestone",
                                                       "when": "day", "starts_on": "2027-03-01", "circle": "public"})
    assert r.status_code in (403, 404)
    assert not ForumEvent.objects.filter(title="ניסיון של מוביל").exists()
    client.logout()
    r = client.post(reverse("academia360:event_new"), {"title": "ניסיון של אורח", "kind": "milestone",
                                                       "when": "day", "starts_on": "2027-03-01", "circle": "public"})
    assert r.status_code in (302, 403, 404)
    assert not ForumEvent.objects.filter(title="ניסיון של אורח").exists()
