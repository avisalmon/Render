"""Academia360 I.4: institutions the CHE recognizes and ות"ת does not budget
(Avi, 2026-11-28). No category of their own: in the list a red asterisk with
one line that explains it, on the institution page a tag and a sentence.
They are outside the program, so the home page's "who takes part", its count
and the door to join list only budgeted institutions.
"""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from academia360.models import Institution, Program

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""


@pytest.fixture
def world(db):
    Program.objects.create(slug="academia-360", name="אקדמיה 360")
    tech = Institution.objects.create(slug="technion", name_he="הטכניון", kind=Institution.UNIVERSITY)
    runi = Institution.objects.create(slug="reichman-university", name_he="אוניברסיטת רייכמן",
                                      kind=Institution.UNIVERSITY, budgeted_by_vatat=False)
    return {"tech": tech, "runi": runi}


def _star_before(html, name):
    i = html.index(name)
    return 'class="a360-star"' in html[i:i + 200]


def test_the_list_marks_an_unbudgeted_institution_with_a_red_asterisk_and_says_why(client, world):
    html = client.get(reverse("academia360:institutions")).content.decode()
    assert _star_before(html, "אוניברסיטת רייכמן")
    assert not _star_before(html, "הטכניון")
    assert "אינו מתוקצב על ידי ות״ת" in html  # the one line under the title explains the asterisk


def test_the_institution_page_says_it_is_outside_the_program(client, world):
    html = client.get(reverse("academia360:institution", args=["reichman-university"])).content.decode()
    assert "a360-tag-red" in html and "לא מתוקצב על ידי ות״ת" in html
    assert "אינו חלק מתכנית אקדמיה 360" in html
    tech = client.get(reverse("academia360:institution", args=["technion"])).content.decode()
    assert "a360-tag-red" not in tech and "אינו חלק מתכנית אקדמיה 360" not in tech


def test_who_takes_part_and_the_door_count_only_budgeted_institutions(client, world):
    home = client.get(reverse("academia360:home"))
    assert home.context["count"] == 1
    assert "אוניברסיטת רייכמן" not in home.content.decode()
    User.objects.create_user("dana@example.com", "dana@example.com", "pw-4410-x")
    client.login(username="dana@example.com", password="pw-4410-x")
    join = client.get(reverse("academia360:join"))
    assert [i.slug for i in join.context["institutions"]] == ["technion"]
