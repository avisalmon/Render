"""Academia360 Q.11: the program's lead, 2026-12-20 (spec 7.2, rows 30 to 32).

The bar is the lead's five tabs, הבית, 360, אירועים, המוסדות, הוועדה (search a
magnifier beside them); the researchers tab is the site owner's alone, not the
app's other admins; the committee's tab is open to everyone and lists the
members with a short bio, while the committee's materials (submissions, the
letters answering them, the first report, the letters answering it, the
summaries of its meetings) open to committee members only.
"""

import re
from datetime import date

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from academia360.models import (
    ChangeLog,
    FollowUpMember,
    ForumEvent,
    Institution,
    LeaderOf,
    Participation,
    Program,
    ResponseLetter,
    Role,
    Submission,
)

pytestmark = pytest.mark.django_db

PAGE = "/academia360/follow-up-committee/"


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""


def _user(name, kind=None):
    u = User.objects.create_user(name, f"{name}@example.com", "pw-12345-x")
    if kind:
        Role.objects.create(user=u, kind=kind)
    return u


@pytest.fixture
def world(db):
    program = Program.objects.create(slug="academia-360", name="אקדמיה 360")
    tech = Institution.objects.create(slug="technion", name_he="הטכניון", kind=Institution.UNIVERSITY)
    part = Participation.objects.create(program=program, institution=tech, applied=True, status="responded")
    proposal = Submission.objects.create(participation=part, kind="proposal", status="responded")
    ResponseLetter.objects.create(submission=proposal, sent_at=date(2025, 4, 1))
    Submission.objects.create(participation=part, kind="execution_report", status="submitted")
    FollowUpMember.objects.create(program=program, name="חברה לדוגמה", title="פרופ׳", affiliation="מוסד לדוגמה",
                                  bio="חוקרת חינוך הנדסי, לשעבר דיקנית.", order=1)
    meeting = ForumEvent.objects.create(program=program, title="ישיבת ועדה סגורה לבדיקה", kind="committee",
                                        starts_on=date(2026, 3, 1), circle="committee", published=True)
    leader = _user("lead", Role.LEADER)
    LeaderOf.objects.create(user=leader, institution=tech)
    return {"program": program, "tech": tech, "meeting": meeting, "leader": leader,
            "member": _user("member", Role.COMMITTEE_MEMBER), "admin": _user("boss", Role.ADMIN),
            "owner": User.objects.create_superuser("owner", "owner@example.com", "pw-12345-x")}


def _bar(html):
    return html.split('aria-label="ניווט ראשי"', 1)[1].split("</nav>", 1)[0]


# ---------------------------------------------------------------- the bar

def test_the_bar_is_the_leads_five_tabs_in_her_order(client, world):
    bar = _bar(client.get(reverse("academia360:home")).content.decode())
    tabs = [">הבית</a>", ">360</a>", ">אירועים</a>", ">המוסדות</a>", ">הוועדה</a>"]
    places = [bar.index(t) for t in tabs]
    assert places == sorted(places)
    assert ">החוקרים</a>" not in bar
    assert ">חיפוש<" not in bar and 'aria-label="חיפוש"' in bar, "search stays, as a magnifier"


@pytest.mark.parametrize("who", ["member", "admin", "leader"])
def test_researchers_are_hidden_from_everyone_but_the_owner(client, world, who):
    client.force_login(world[who])
    assert ">החוקרים</a>" not in _bar(client.get(reverse("academia360:home")).content.decode())
    assert client.get(reverse("academia360:researchers")).status_code == 403


def test_the_owner_keeps_the_researchers_tab(client, world):
    client.force_login(world["owner"])
    assert ">החוקרים</a>" in _bar(client.get(reverse("academia360:home")).content.decode())
    assert client.get(reverse("academia360:researchers")).status_code == 200


# ---------------------------------------------------------------- the committee's page

def test_the_committee_page_is_public_with_members_and_bios(client, world):
    res = client.get(PAGE)
    assert res.status_code == 200
    html = res.content.decode()
    assert "פרופ׳ חברה לדוגמה" in html and "חוקרת חינוך הנדסי, לשעבר דיקנית." in html
    assert 'aria-current="page"' in _bar(html).split(">הוועדה</a>", 1)[0].rsplit("<a", 1)[1]


@pytest.mark.parametrize("who", [None, "leader"])
def test_the_public_and_a_leader_see_that_materials_exist_but_nothing_of_them(client, world, who):
    if who:
        client.force_login(world[who])
    html = client.get(PAGE).content.decode()
    assert "פתוחים לחברי ועדת המעקב בלבד" in html
    assert "a360-committee-materials" not in html
    assert 'href="/academia360/committee/"' not in html
    assert "ישיבת ועדה סגורה לבדיקה" not in html
    assert reverse("academia360:event", args=[world["meeting"].pk]) not in html
    assert ("כניסה לחברי הוועדה" in html) is (who is None)


@pytest.mark.parametrize("who", ["member", "admin"])
def test_a_committee_member_sees_the_materials_and_the_meetings(client, world, who):
    client.force_login(world[who])
    html = client.get(PAGE).content.decode()
    box = html.split("a360-committee-materials", 1)[1].split("</div>\n    <h3", 1)[0]
    def first_number(label):
        cell = box.split(label, 1)[1].split('class="a360-b">', 1)[1].split("</div>", 1)[0]
        return re.sub(r"<[^>]+>", " ", cell).split()[0]

    rows = dict(
        (label, first_number(label))
        for label in ("הגשות המוסדות", "מכתבי מענה להגשות", "הדוח הראשון (דוחות ביצוע)", "מכתבי מענה לדוח הראשון")
    )
    assert rows == {"הגשות המוסדות": "1", "מכתבי מענה להגשות": "1",
                    "הדוח הראשון (דוחות ביצוע)": "1", "מכתבי מענה לדוח הראשון": "0"}
    assert "נשלחו: 1" in box
    assert 'href="/academia360/committee/"' in html
    assert "ישיבת ועדה סגורה לבדיקה" in html


def test_the_committee_only_meeting_stays_off_the_public_events_page(client, world):
    assert "ישיבת ועדה סגורה לבדיקה" not in client.get(reverse("academia360:events")).content.decode()


def test_a_new_output_of_a_committee_meeting_defaults_to_the_committee_alone(client, world):
    world["meeting"].circle = "public"
    world["meeting"].save()
    client.force_login(world["member"])
    html = client.get(reverse("academia360:event", args=[world["meeting"].pk])).content.decode()
    form = html.split('name="circle"', 1)[1].split("</select>", 1)[0]
    assert 'value="committee" selected' in form and 'value="public" selected' not in form


# ---------------------------------------------------------------- editing the roster

def test_only_the_admin_edits_a_member_and_it_is_logged(client, world):
    row = FollowUpMember.objects.get(name="חברה לדוגמה")
    url = reverse("academia360:follow_up_save", args=[row.pk])
    data = {"name": "חברה לדוגמה", "title": "פרופ׳", "affiliation": "מוסד אחר", "bio": "ביוגרפיה חדשה"}
    assert client.post(url, data).status_code == 403
    for who in ("member", "leader"):
        client.force_login(world[who])
        assert client.post(url, data).status_code == 403, who
    row.refresh_from_db()
    assert row.bio == "חוקרת חינוך הנדסי, לשעבר דיקנית."
    client.force_login(world["admin"])
    assert client.post(url, data).status_code == 302
    row.refresh_from_db()
    assert row.bio == "ביוגרפיה חדשה" and row.affiliation == "מוסד אחר"
    assert ChangeLog.objects.filter(model__icontains="followupmember", row_id=str(row.pk)).exists()
    assert client.post(url, {**data, "name": ""}).status_code == 302
    row.refresh_from_db()
    assert row.name == "חברה לדוגמה", "an empty name is refused"


def test_the_admin_sees_the_forms_and_others_do_not(client, world):
    assert "הוספת חבר/ת ועדה" not in client.get(PAGE).content.decode()
    client.force_login(world["member"])
    assert "a360-member-edit" not in client.get(PAGE).content.decode()
    client.force_login(world["admin"])
    html = client.get(PAGE).content.decode()
    assert "הוספת חבר/ת ועדה" in html and "a360-member-edit" in html and 'name="bio"' in html


def test_a_bio_is_shown_as_text_never_as_markup(client, world):
    FollowUpMember.objects.create(program=world["program"], name="בדיקה", bio='<script>alert(1)</script>\nשורה שנייה')
    html = client.get(PAGE).content.decode()
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html and "<br>שורה שנייה" in html
