"""Academia360 Q.5: the program's lead, 2026-12-13, second mail (spec 7.2,
rows 18 to 20).

An event may have no date at all yet ("the date is not known"): it shows as
"not set yet", stays among the coming events after the dated ones, and the
event form offers it beside "the day" and "the month only" (and keeps what
the event had when edited). The defense industries conference is marked so,
and the coordinators' study day in Jerusalem is added, once.
"""

import importlib
from datetime import date

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from academia360.models import ForumEvent, Program, Role

pytestmark = pytest.mark.django_db

SEED = importlib.import_module("academia360.migrations.0015_event_date_unknown_study_day")


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""


@pytest.fixture
def program(db):
    return Program.objects.create(slug="academia-360", name="אקדמיה 360")


@pytest.fixture
def member(db):
    u = User.objects.create_user("member", "member@example.com", "pw-12345-x")
    Role.objects.create(user=u, kind=Role.COMMITTEE_MEMBER)
    return u


def _coming(client):
    html = client.get(reverse("academia360:events")).content.decode()
    return html.split('id="coming"', 1)[1].split('id="past"', 1)[0]


def test_an_event_with_no_date_stays_coming_and_comes_after_the_dated_ones(client, program, monkeypatch):
    from django.utils import timezone

    unknown = ForumEvent.objects.create(program=program, title="כנס בלי מועד", starts_on=date(2026, 1, 1),
                                        date_unknown=True, circle="public")
    ForumEvent.objects.create(program=program, title="מפגש מתוארך", starts_on=date(2030, 5, 5), circle="public")
    monkeypatch.setattr(timezone, "localdate", lambda: date(2029, 6, 1))
    coming = _coming(client)
    assert "כנס בלי מועד" in coming, "a date long past does not send it to the past"
    assert coming.index("מפגש מתוארך") < coming.index("כנס בלי מועד")
    box = coming.split("כנס בלי מועד")[0].rsplit("a360-event-date", 1)[1]
    assert "טרם" in box and "נקבע" in box
    page = client.get(reverse("academia360:event", args=[unknown.pk])).content.decode()
    assert "המועד טרם נקבע" in page
    assert "1.2026" not in box


def test_the_form_saves_no_date_and_keeps_the_choice_when_edited(client, program, member):
    client.force_login(member)
    client.post(reverse("academia360:event_new"), {"title": "כנס עתידי", "kind": "conference",
                                                    "starts_on": "", "when": "unknown", "circle": "public"})
    e = ForumEvent.objects.get(title="כנס עתידי")
    assert e.date_unknown and not e.month_only
    page = client.get(reverse("academia360:event", args=[e.pk])).content.decode()
    assert '<option value="unknown" selected>' in page
    client.post(reverse("academia360:event_save", args=[e.pk]), {"title": "כנס עתידי", "kind": "conference",
                                                                  "starts_on": "2027-03-10", "when": "month",
                                                                  "circle": "public"})
    e.refresh_from_db()
    assert e.month_only and not e.date_unknown and e.starts_on == date(2027, 3, 1)
    page = client.get(reverse("academia360:event", args=[e.pk])).content.decode()
    assert '<option value="month" selected>' in page, "editing a month-only event keeps it month-only"


def test_a_dated_event_still_needs_a_date(client, program, member):
    client.force_login(member)
    client.post(reverse("academia360:event_new"), {"title": "בלי תאריך", "kind": "forum", "starts_on": "",
                                                    "when": "day", "circle": "public"})
    assert not ForumEvent.objects.filter(title="בלי תאריך").exists()


def test_the_seed_marks_the_conference_and_adds_the_study_day_once(program):
    from django.apps import apps as django_apps

    ForumEvent.objects.all().delete()
    ForumEvent.objects.create(program=program, title=SEED.CONFERENCE, kind="conference",
                              starts_on=date(2027, 1, 1), month_only=True, circle="public")
    SEED.seed(django_apps, None)
    SEED.seed(django_apps, None)
    conf = ForumEvent.objects.get(title=SEED.CONFERENCE)
    assert conf.date_unknown and not conf.month_only
    day = ForumEvent.objects.get(title=SEED.STUDY_DAY)
    assert day.starts_on == date(2027, 2, 9) and day.place == "ירושלים" and day.circle == "public"
    assert ForumEvent.objects.filter(title=SEED.STUDY_DAY).count() == 1
