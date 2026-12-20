"""Academia360 Q.9: the program's lead, 2026-12-20 (spec 7.2, rows 26 to 28).

The forum's first meeting (5.5.2025) joins the calendar; the meeting with the
CBS and the engineering-education forum's meeting are online meetings, not
meetings of the Academia 360 forum (a new kind, "מפגש מקוון"); and the
events list names each output by its file or link, not by its kind.
"""

import importlib
from datetime import date

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from academia360.models import EventMaterial, ForumEvent, Program, Role

pytestmark = pytest.mark.django_db

SEED = importlib.import_module("academia360.migrations.0017_online_meeting_first_forum")


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""


@pytest.fixture
def program(db):
    return Program.objects.create(slug="academia-360", name="אקדמיה 360")


def _seed():
    from django.apps import apps as django_apps
    SEED.seed(django_apps, None)


def test_the_first_forum_meeting_is_added_once_public_and_in_the_past(client, program):
    ForumEvent.objects.filter(starts_on=SEED.FIRST_ON).delete()
    _seed()
    _seed()
    first = ForumEvent.objects.get(starts_on=date(2025, 5, 5))
    assert first.title == SEED.FIRST and first.kind == "forum"
    assert first.circle == "public" and first.published
    html = client.get(reverse("academia360:events")).content.decode()
    assert SEED.FIRST in html.split('id="past"', 1)[1]


def test_a_forum_meeting_added_by_hand_on_that_day_is_not_doubled(program):
    ForumEvent.objects.filter(starts_on=SEED.FIRST_ON).delete()
    ForumEvent.objects.create(program=program, title="מפגש ראשון פורום אקדמיה 360", kind="forum",
                              starts_on=SEED.FIRST_ON, circle="public")
    _seed()
    assert ForumEvent.objects.filter(starts_on=SEED.FIRST_ON).count() == 1


def test_the_cbs_and_engineering_meetings_become_online_meetings(client, program):
    for title, day in SEED.NOT_FORUM:
        ForumEvent.objects.filter(title=title, starts_on=day).delete()
    cbs_title, cbs_day = SEED.NOT_FORUM[0]
    eng_title, eng_day = SEED.NOT_FORUM[1]
    cbs = ForumEvent.objects.create(program=program, title=cbs_title, kind="forum", starts_on=cbs_day,
                                    circle="public")
    eng = ForumEvent.objects.create(program=program, title=eng_title, kind="conference", starts_on=eng_day,
                                    circle="public")  # a kind set by hand stays
    _seed()
    cbs.refresh_from_db()
    eng.refresh_from_db()
    assert cbs.kind == "online" and cbs.get_kind_display() == "מפגש מקוון"
    assert eng.kind == "conference"
    page = client.get(reverse("academia360:event", args=[cbs.pk])).content.decode()
    assert "מפגש מקוון" in page


def test_an_online_meeting_does_not_say_online_twice(client, program):
    ev = ForumEvent.objects.create(program=program, title="מפגש מקוון לבדיקה", kind="online", place="מקוון",
                                   starts_on=date(2026, 3, 3), circle="public")
    row = client.get(reverse("academia360:events")).content.decode().split("מפגש מקוון לבדיקה", 1)[1]
    row = row.split("</a>", 1)[0]
    assert "מפגש מקוון" in row and "מקוון · " not in row and row.count("מקוון") == 1
    lede = client.get(reverse("academia360:event", args=[ev.pk])).content.decode()
    lede = lede.split('class="a360-lede"', 1)[1].split("</p>", 1)[0]
    assert lede.count("מקוון") == 1


def test_the_event_form_offers_and_saves_an_online_meeting(client, program):
    u = User.objects.create_user("member", "member@example.com", "pw-12345-x")
    Role.objects.create(user=u, kind=Role.COMMITTEE_MEMBER)
    client.force_login(u)
    assert 'value="online"' in client.get(reverse("academia360:events")).content.decode()
    client.post(reverse("academia360:event_new"), {"title": "מפגש מקוון לבדיקה", "kind": "online",
                                                   "when": "day", "starts_on": "2027-03-01", "circle": "public"})
    assert ForumEvent.objects.get(title="מפגש מקוון לבדיקה").kind == "online"


def _event_with_outputs(program):
    event = ForumEvent.objects.create(program=program, title="מפגש לבדיקת שמות", kind="forum",
                                      starts_on=date(2025, 6, 1), circle="public")
    EventMaterial.objects.create(event=event, kind="other", title="סיכום המפגש.pdf", circle="public")
    EventMaterial.objects.create(event=event, kind="link", title="https://www.youtube.com/watch?v=x",
                                 url="https://www.youtube.com/watch?v=x", circle="public")
    EventMaterial.objects.create(event=event, kind="presentation", title="מצגת פנימית של הוועדה",
                                 circle="committee")
    return event


def test_the_events_list_names_each_output_not_its_kind(client, program):
    _event_with_outputs(program)
    html = client.get(reverse("academia360:events")).content.decode()
    row = html.split("מפגש לבדיקת שמות", 1)[1].split("</a>", 1)[0]
    assert "סיכום המפגש.pdf" in row
    assert "youtube.com" in row and "https://www.youtube.com" not in row.split('title="', 1)[0]
    assert ">חומר<" not in row and ">קישור<" not in row


def test_a_committee_only_output_name_is_not_shown_to_the_public_or_a_leader(client, program):
    _event_with_outputs(program)
    assert "מצגת פנימית של הוועדה" not in client.get(reverse("academia360:events")).content.decode()
    leader = User.objects.create_user("lead", "lead@example.com", "pw-12345-x")
    Role.objects.create(user=leader, kind=Role.LEADER)
    client.force_login(leader)
    assert "מצגת פנימית של הוועדה" not in client.get(reverse("academia360:events")).content.decode()
    member = User.objects.create_user("member", "member@example.com", "pw-12345-x")
    Role.objects.create(user=member, kind=Role.COMMITTEE_MEMBER)
    client.force_login(member)
    assert "מצגת פנימית של הוועדה" in client.get(reverse("academia360:events")).content.decode()


def test_shown_name_falls_back_to_the_file_then_the_site():
    m = EventMaterial(kind="other", title="", original_name="a.pdf")
    assert m.shown_name == "a.pdf"
    m = EventMaterial(kind="link", title="https://drive.google.com/x", url="https://drive.google.com/x")
    assert m.shown_name == "drive.google.com"
