"""Academia360 Q.7: the program's lead, 2026-12-14 (spec 7.2, rows 21 to 23).

The program's launch conference of 8.10.2024 joins the calendar, public; the
two Intel study days get a short description from their invitations, never
over one written by hand; and a page explains, step by step, how a committee
member adds an event or an output, linked from the events page.
"""

import importlib
from datetime import date

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from academia360.models import ForumEvent, Program, Role

pytestmark = pytest.mark.django_db

SEED = importlib.import_module("academia360.migrations.0016_launch_conference_intel_days")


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


def test_the_launch_conference_is_added_once_public_and_in_the_past(client, program):
    ForumEvent.objects.filter(title=SEED.LAUNCH).delete()
    _seed()
    _seed()
    launch = ForumEvent.objects.get(title=SEED.LAUNCH)
    assert launch.starts_on == date(2024, 10, 8) and launch.kind == "conference"
    assert launch.circle == "public" and launch.published and "Wix" in launch.place
    html = client.get(reverse("academia360:events")).content.decode()
    past = html.split('id="past"', 1)[1]
    assert SEED.LAUNCH in past
    page = client.get(reverse("academia360:event", args=[launch.pk])).content.decode()
    assert "LEAD" in page and "פורום חברות הצמיחה" in page


def test_the_intel_days_get_a_description_but_a_written_one_is_kept(program):
    ForumEvent.objects.filter(title=SEED.INTEL_DAY).delete()
    haifa = ForumEvent.objects.create(program=program, title=SEED.INTEL_DAY, starts_on=date(2026, 1, 5),
                                      place="אינטל, חיפה", circle="public")
    gat = ForumEvent.objects.create(program=program, title=SEED.INTEL_DAY, starts_on=date(2026, 1, 13),
                                    place="אינטל, קריית גת", circle="public", description="נכתב ביד.")
    _seed()
    haifa.refresh_from_db()
    gat.refresh_from_db()
    assert "מדעי הנתונים" in haifa.description
    assert gat.description == "נכתב ביד."


def test_the_howto_page_walks_from_no_account_to_the_output(client, program):
    html = client.get(reverse("academia360:events_howto")).content.decode()
    for step in ('id="step-1"', 'id="step-2"', 'id="step-3"'):
        assert step in html
    assert reverse("academia360:signup") in html and reverse("academia360:join") in html
    assert "להוסיף תוצר" in html and "כל אחד" in html and "100 MB" in html
    assert "—" not in html.split("<main", 1)[-1], "no em dashes on the page"
    events = client.get(reverse("academia360:events")).content.decode()
    assert reverse("academia360:events_howto") in events


def test_the_howto_page_tells_a_member_they_may_add_already(client, program):
    u = User.objects.create_user("member", "member@example.com", "pw-12345-x")
    Role.objects.create(user=u, kind=Role.COMMITTEE_MEMBER)
    assert 'id="ready"' not in client.get(reverse("academia360:events_howto")).content.decode()
    client.force_login(u)
    assert 'id="ready"' in client.get(reverse("academia360:events_howto")).content.decode()
