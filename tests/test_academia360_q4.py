"""Academia360 Q.4: the program's lead, 2026-12-13 (spec 7.2, rows 13 to 17).

Research and researchers are hidden from the site and kept for the admin
alone (pages, the bar, search, compare, the API); the follow-up committee is
listed on the program page from the CHE's published roster, entered by the
admin; the program's calendar of events is seeded once, with month-only
dates for what has no day yet; the login page says plainly how a person
without a Google account gets in; the public wording is formal.
"""

import importlib
from datetime import date

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.urls import reverse

from academia360 import access
from academia360.models import (
    ChangeLog,
    Distinction,
    FollowUpMember,
    ForumEvent,
    Institution,
    Program,
    ResearchCenter,
    Researcher,
    Role,
)

pytestmark = pytest.mark.django_db

SEED = importlib.import_module("academia360.migrations.0014_seed_program_calendar")


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""


@pytest.fixture
def world(db):
    program = Program.objects.create(slug="academia-360", name="אקדמיה 360")
    tech = Institution.objects.create(slug="technion", name_he="הטכניון", kind=Institution.UNIVERSITY)
    huji = Institution.objects.create(slug="huji", name_he="האוניברסיטה העברית", kind=Institution.UNIVERSITY)
    r = Researcher.objects.create(institution=tech, slug="prof-x", name_he="פרופ׳ חוקרת לדוגמה", areas="אופטיקה")
    Distinction.objects.create(institution=tech, researcher=r, kind="israel_prize", year=2020)
    ResearchCenter.objects.create(institution=tech, name="מרכז מחקר לדוגמה")
    return {"program": program, "tech": tech, "huji": huji, "r": r}


def _user(name, kind=None):
    u = User.objects.create_user(name, f"{name}@example.com", "pw-12345-x")
    if kind:
        Role.objects.create(user=u, kind=kind)
    return u


@pytest.fixture
def admin(db):
    return _user("boss", Role.ADMIN)


@pytest.fixture
def member(db):
    return _user("member", Role.COMMITTEE_MEMBER)


@pytest.fixture
def owner(db):
    """The site's owner (a superuser). Q.11: research is theirs alone."""
    return User.objects.create_superuser("owner", "owner@example.com", "pw-12345-x")


# ---------------------------------------------------------------- research hidden

def test_research_is_the_owners_alone(world, owner, admin, member):
    assert access.sees_research(owner)
    assert not access.sees_research(admin), "Q.11: the app's admin role does not open research"
    assert not access.sees_research(member)
    assert not access.sees_research(AnonymousUser())


@pytest.mark.parametrize("who", ["public", "member", "admin"])
def test_researcher_pages_are_closed_to_everyone_but_the_owner(client, world, member, admin, who):
    if who != "public":
        client.force_login(member if who == "member" else admin)
    for url in (reverse("academia360:researchers"), reverse("academia360:researcher", args=["prof-x"])):
        res = client.get(url)
        assert res.status_code == 403, url
        assert "חוקרת לדוגמה" not in res.content.decode()


def test_the_owner_still_sees_the_research_pages(client, world, owner):
    client.force_login(owner)
    assert client.get(reverse("academia360:researchers")).status_code == 200
    assert "חוקרת לדוגמה" in client.get(reverse("academia360:researcher", args=["prof-x"])).content.decode()


def test_the_bar_and_footer_drop_researchers_for_all_but_the_owner(client, world, admin, owner):
    html = client.get(reverse("academia360:home")).content.decode()
    assert ">החוקרים</a>" not in html
    client.force_login(admin)
    assert ">החוקרים</a>" not in client.get(reverse("academia360:home")).content.decode()
    client.force_login(owner)
    assert ">החוקרים</a>" in client.get(reverse("academia360:home")).content.decode()


def test_the_institution_page_hides_research_from_the_public(client, world, admin, owner):
    url = reverse("academia360:institution", args=["technion"])
    html = client.get(url).content.decode()
    assert "חוקרת לדוגמה" not in html and "מרכז מחקר לדוגמה" not in html and "פרס ישראל" not in html
    client.force_login(admin)
    assert "חוקרת לדוגמה" not in client.get(url).content.decode()
    client.force_login(owner)
    html = client.get(url).content.decode()
    assert "חוקרת לדוגמה" in html and "מוצג למנהלי האתר בלבד" in html


def test_search_and_compare_hide_research(client, world):
    html = client.get(reverse("academia360:search") + "?q=חוקרת").content.decode()
    assert "חוקרת לדוגמה" not in html
    html = client.get(reverse("academia360:compare") + "?a=technion&b=huji").content.decode()
    assert "חוקרים מובילים" not in html and "מרכזי מחקר" not in html


def test_the_api_hides_research_from_the_public_and_the_committee(client, world, member, admin, owner):
    for who in (None, member, admin):
        if who:
            client.force_login(who)
        for route in ("researchers", "distinctions", "researchcenters"):
            res = client.get(f"/academia360/api/{route}/?format=json")
            rows = res.json() if res.status_code == 200 else []
            rows = rows.get("results", rows) if isinstance(rows, dict) else rows
            assert rows == [], (route, who)
    client.force_login(owner)
    rows = client.get("/academia360/api/researchers/?format=json").json()
    rows = rows.get("results", rows) if isinstance(rows, dict) else rows
    assert len(rows) == 1


# ---------------------------------------------------------------- the follow-up committee

def test_the_committee_page_lists_the_committee_with_its_source(client, world):
    # Q.11: the roster moved from the program page to the committee's own tab
    FollowUpMember.objects.create(program=world["program"], name="חברה ראשונה", title="פרופ׳",
                                  affiliation="חברת מל״ג", order=1, source="החלטת ות״ת",
                                  source_url="https://che.org.il/decision/x/", as_of=date(2025, 7, 30))
    FollowUpMember.objects.create(program=world["program"], name="יושב ראש", title="פרופ׳", is_chair=True, order=2)
    program = client.get(reverse("academia360:program")).content.decode()
    assert reverse("academia360:committee_page") in program.split('id="committee"', 1)[1]
    html = client.get(reverse("academia360:committee_page")).content.decode()
    part = html.split('id="members"', 1)[1]
    assert "ועדת המעקב" in html
    assert part.index("יושב ראש") < part.index("חברה ראשונה"), "the chair comes first"
    assert "יו״ר הוועדה" in part and "חברת מל״ג" in part
    assert "https://che.org.il/decision/x/" in part and "30.07.2025" in part
    assert "הוספת חבר/ת ועדה" not in part, "the public sees no form"


def test_only_the_admin_adds_and_removes_members_and_it_is_logged(client, world, member, admin):
    add = reverse("academia360:follow_up_add")
    client.force_login(member)
    assert client.post(add, {"name": "לא אמור להיכנס"}).status_code == 403
    client.force_login(admin)
    res = client.post(add, {"name": "חבר חדש", "title": "ד״ר", "affiliation": "מוסד", "is_chair": "1",
                            "source_url": "https://che.org.il/decision/x/", "as_of": "2025-07-30"})
    assert res.status_code == 302
    row = FollowUpMember.objects.get(name="חבר חדש")
    assert row.is_chair and row.as_of == date(2025, 7, 30)
    assert ChangeLog.objects.filter(model__icontains="followupmember").exists()
    assert client.post(add, {"name": "", "title": "x"}).status_code == 302
    assert FollowUpMember.objects.count() == 1, "an empty name is refused"
    client.force_login(member)
    assert client.post(reverse("academia360:follow_up_delete", args=[row.pk])).status_code == 403
    client.force_login(admin)
    client.post(reverse("academia360:follow_up_delete", args=[row.pk]))
    assert not FollowUpMember.objects.exists()


# ---------------------------------------------------------------- the calendar

def test_the_calendar_seed_is_idempotent_and_public(world):
    from django.apps import apps as django_apps

    ForumEvent.objects.all().delete()
    SEED.seed(django_apps, None)
    n = ForumEvent.objects.count()
    assert n == len(SEED.ROWS)
    SEED.seed(django_apps, None)
    assert ForumEvent.objects.count() == n
    assert set(ForumEvent.objects.values_list("circle", flat=True)) == {"public"}
    assert ForumEvent.objects.filter(month_only=True, starts_on__day=1).count() == ForumEvent.objects.filter(
        month_only=True).count()


def test_a_month_only_event_shows_its_month_and_stays_coming_all_month(client, world, monkeypatch):
    from django.utils import timezone

    e = ForumEvent.objects.create(program=world["program"], title="מפגש בחודש", starts_on=date(2027, 2, 1),
                                  month_only=True, circle="public")
    assert e.last_day == date(2027, 2, 28)
    monkeypatch.setattr(timezone, "localdate", lambda: date(2027, 2, 15))
    html = client.get(reverse("academia360:events")).content.decode()
    coming = html.split('id="coming"', 1)[1].split('id="past"', 1)[0]
    assert "מפגש בחודש" in coming and "פברואר" in coming
    page = client.get(reverse("academia360:event", args=[e.pk])).content.decode()
    assert "המועד המדויק טרם נקבע" in page


def test_the_event_form_saves_month_only_as_the_first_of_the_month(client, world, member):
    client.force_login(member)
    client.post(reverse("academia360:event_new"), {"title": "כנס עתידי", "kind": "conference",
                                                    "starts_on": "2027-01-17", "month_only": "1", "circle": "public"})
    e = ForumEvent.objects.get(title="כנס עתידי")
    assert e.month_only and e.starts_on == date(2027, 1, 1)


# ---------------------------------------------------------------- sign-in help and wording

def test_the_login_page_explains_the_way_in_without_google(client, world):
    html = client.get(reverse("academia360:login")).content.decode()
    help_box = html.split('id="a360-login-help"', 1)[1].split("</div>", 1)[0]
    # Avi 2026-12-13 (sprint Q.6): sign-up with any email replaced "no open sign-up"
    assert "הרשמה עם דואר אלקטרוני" in help_box and "הזמנה" in help_box


@pytest.mark.parametrize("name", ["home", "program", "institutions", "events", "login"])
def test_the_public_pages_are_formal(client, world, name):
    html = client.get(reverse(f"academia360:{name}")).content.decode()
    for casual in ("אני סקרן", "רוצים לקחת חלק", "בקשו להצטרף", "לחשוב מחדש", "שכדאי להכיר", "מצאתם טעות", "—"):
        assert casual not in html, (name, casual)
