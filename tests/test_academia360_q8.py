"""Academia360 Q.8: the program's lead, 2026-12-17 (spec 7.2, row 24).

The lead could not find where to add outputs: the "add an output" form shows
only to committee members and admins, and to anyone else the page said
nothing. Now whoever cannot add is told why and given the next step: sign in,
ask for the committee role, or wait for the admin to approve the request.
"""

from datetime import date

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from academia360.models import ForumEvent, Program, Role, RoleRequest

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""


@pytest.fixture
def event(db):
    program = Program.objects.create(slug="academia-360", name="אקדמיה 360")
    return ForumEvent.objects.create(program=program, title="מפגש בדיקה", starts_on=date(2026, 11, 16),
                                     circle="public")


def _page(client, event):
    return client.get(reverse("academia360:event", args=[event.pk])).content.decode()


def test_a_visitor_is_told_to_sign_in_to_add(client, event):
    html = _page(client, event)
    assert 'id="door"' in html and reverse("academia360:login") in html and reverse("academia360:signup") in html
    assert 'id="add"' not in html


def test_a_signed_in_person_with_no_role_is_given_the_request(client, event):
    client.force_login(User.objects.create_user("p", "p@example.com"))
    html = _page(client, event)
    assert 'id="door"' in html and "kind=committee" in html and 'id="add"' not in html
    events = client.get(reverse("academia360:events")).content.decode()
    assert 'id="door"' in events and "kind=committee" in events


def test_a_waiting_request_says_it_waits(client, event):
    u = User.objects.create_user("w", "w@example.com")
    RoleRequest.objects.create(user=u, role_kind="committee")
    client.force_login(u)
    html = _page(client, event)
    assert "ממתינה לאישור" in html and "kind=committee" not in html


def test_a_committee_member_sees_the_form_and_no_note(client, event):
    u = User.objects.create_user("c", "c@example.com")
    Role.objects.create(user=u, kind=Role.COMMITTEE_MEMBER)
    client.force_login(u)
    html = _page(client, event)
    assert 'id="add"' in html and 'id="door"' not in html
    assert 'id="door"' not in client.get(reverse("academia360:events")).content.decode()


def test_the_events_list_stays_quiet_for_a_visitor(client, event):
    assert 'id="door"' not in client.get(reverse("academia360:events")).content.decode()
