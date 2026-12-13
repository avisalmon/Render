"""Academia360 C.7 (Avi, 2026-11-29): in the admin's people screen, find any
account by name or email (a part of either) and give it a role right there;
on the home page, every signed-in person may ask to be a committee member or
a program leader, and sees when a request waits or the role is already theirs.
"""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from academia360.models import Institution, LeaderOf, Program, PublicProfile, Role, RoleRequest

pytestmark = pytest.mark.django_db

PW = "find-4410-pw"


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""


@pytest.fixture
def world(db):
    Program.objects.create(slug="academia-360", name="אקדמיה 360")
    tech = Institution.objects.create(slug="technion", name_he="הטכניון", short_name_he="הטכניון", kind=Institution.UNIVERSITY)
    avi = User.objects.create_user("avi@example.com", "avi@example.com", PW, is_superuser=True, is_staff=True)
    dana = User.objects.create_user("dana.cohen@uni.example", "dana.cohen@uni.example", PW, first_name="דנה", last_name="כהן")
    yossi = User.objects.create_user("y.levi@example.org", "y.levi@example.org", PW)
    PublicProfile.objects.create(user=yossi, display_name="יוסי לוי")
    Role.objects.create(user=yossi, kind=Role.LEADER)
    LeaderOf.objects.create(user=yossi, institution=tech, title="דיקן")
    RoleRequest.objects.create(user=dana, role_kind=Role.COMMITTEE_MEMBER, message="בבקשה")
    return {"avi": avi, "dana": dana, "yossi": yossi, "tech": tech}


def _people(client, q):
    return client.get(reverse("academia360:manage_people"), {"q": q})


def test_the_admin_finds_people_by_a_part_of_the_name_or_the_email(client, world):
    client.login(username="avi@example.com", password=PW)
    assert [u.pk for u in _people(client, "cohen").context["found"]] == [world["dana"].pk]
    assert [u.pk for u in _people(client, "דנה כה").context["found"]] == [world["dana"].pk]
    assert [u.pk for u in _people(client, "יוסי").context["found"]] == [world["yossi"].pk]  # the name set for comments
    html = _people(client, "levi").content.decode()
    assert "מוביל/ת תכנית במוסד" in html and "הטכניון" in html  # what they already are
    assert "ביקש/ה: חבר/ת ועדה" in _people(client, "dana").content.decode()  # a waiting request shows
    assert "אין חשבון שמתאים" in _people(client, "nobody-here").content.decode()
    assert _people(client, "a").context["found"] == []  # one letter is not a search


def test_the_search_is_admin_only(client, world):
    client.login(username="y.levi@example.org", password=PW)
    r = _people(client, "dana")
    assert r.status_code in (302, 403, 404) or "found" not in (r.context or {})
    assert "dana.cohen" not in r.content.decode()


def test_approving_from_a_search_result_gives_the_role_and_returns_to_the_search(client, world):
    client.login(username="avi@example.com", password=PW)
    here = reverse("academia360:manage_people") + "?q=dana"
    r = client.post(reverse("academia360:manage_act"), {"action": "grant", "email": "dana.cohen@uni.example",
                                                        "kind": Role.COMMITTEE_MEMBER, "next": here})
    assert r.status_code == 302 and r["Location"] == here
    assert Role.objects.filter(user=world["dana"], kind=Role.COMMITTEE_MEMBER, active=True).exists()
    r = client.post(reverse("academia360:manage_act"), {"action": "grant", "email": "dana.cohen@uni.example",
                                                        "kind": Role.LEADER, "institution": world["tech"].pk,
                                                        "title": "ראש תכנית", "next": here})
    assert LeaderOf.objects.filter(user=world["dana"], institution=world["tech"], active=True).exists()


def test_home_offers_every_signed_in_person_to_ask_for_either_role(client, world):
    assert "בקשת הרשאה:" not in client.get(reverse("academia360:home")).content.decode()  # anonymous: no strip
    User.objects.create_user("new@example.com", "new@example.com", PW)
    client.login(username="new@example.com", password=PW)
    html = client.get(reverse("academia360:home")).content.decode()
    assert f'{reverse("academia360:join")}?kind={Role.COMMITTEE_MEMBER}' in html
    assert f'{reverse("academia360:join")}?kind={Role.LEADER}' in html


def test_home_says_a_request_waits_and_a_role_is_held_and_admins_see_no_strip(client, world):
    client.login(username="dana.cohen@uni.example", password=PW)
    html = client.get(reverse("academia360:home")).content.decode()
    assert "הבקשה להיות חבר/ת ועדה ממתינה לאישור" in html
    assert "בקשת הרשאה: מוביל/ת התכנית במוסד" in html and "בקשת הרשאה: חבר/ת ועדה" not in html
    client.login(username="y.levi@example.org", password=PW)
    html = client.get(reverse("academia360:home")).content.decode()
    assert "ההרשאה שלך: מוביל/ת התכנית במוסד" in html
    client.login(username="avi@example.com", password=PW)
    assert "רוצים לקחת חלק?" not in client.get(reverse("academia360:home")).content.decode()
