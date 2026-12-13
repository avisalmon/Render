"""Academia360 Q: the leads' frame (spec chapter 7, Avi's rulings of 2026-12-09).

The banner names the builder as a member of the follow-up committee; the
program is "360" in the bar; the institution page leads with teaching and
research comes after it; an institution outside the budget is "not
eligible", never "did not apply"; and every active budgeted institution
takes part (the program's lead said so, and her word wins).
"""

import importlib

import pytest
from django.apps import apps as django_apps
from django.contrib.auth.models import User
from django.urls import reverse

from academia360.models import ChangeLog, Institution, InstitutionMetric, Participation, Program, PublicDocument, Role

pytestmark = pytest.mark.django_db

MIGRATION = importlib.import_module("academia360.migrations.0011_every_budgeted_takes_part")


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
    runi = Institution.objects.create(slug="reichman-university", name_he="אוניברסיטת רייכמן",
                                      kind=Institution.UNIVERSITY, budgeted_by_vatat=False)
    closed = Institution.objects.create(slug="closed", name_he="מכללה שנסגרה", kind=Institution.COLLEGE, active=False)
    Participation.objects.create(program=program, institution=tech, applied=True, status="responded")
    Participation.objects.create(program=program, institution=huji, applied=False, status="did_not_apply")
    Participation.objects.create(program=program, institution=runi, applied=False, status="did_not_apply")
    Participation.objects.create(program=program, institution=closed, applied=False, status="did_not_apply")
    return {"program": program, "tech": tech, "huji": huji, "runi": runi, "closed": closed}


def test_the_banner_names_the_builder_as_a_member_of_the_follow_up_committee(client, world):
    html = client.get(reverse("academia360:home")).content.decode()
    banner = html.split('id="a360-pilot"', 1)[1].split("</div>", 1)[0]
    assert "אתר פיילוט שנבנה על ידי חבר ועדת המעקב, אבי סלמון" in banner
    assert "אינו אתר רשמי" in banner


def test_the_program_is_360_in_the_bar_and_researchers_stay(client, world):
    html = client.get(reverse("academia360:home")).content.decode()
    bar = html.split('class="a360-nav"', 1)[1].split("</nav>", 1)[0]
    assert ">360</a>" in bar and ">התכנית</a>" not in bar
    assert bar.index(">360</a>") < bar.index(">המוסדות</a>")
    # Q.4 (the program's lead, 2026-12-13): research is the admin's alone, so the public bar has no researchers tab
    assert ">החוקרים</a>" not in bar


def test_the_institution_page_teaches_first_then_what_matters_then_research(client, world):
    tech = world["tech"]
    InstitutionMetric.objects.create(institution=tech, key="students_total", year=2024, value=14000, source="למ״ס")
    PublicDocument.objects.create(institution=tech, title="דמות הבוגר", kind="graduate_profile", source="אתר המוסד")
    html = client.get(reverse("academia360:institution", args=["technion"])).content.decode()
    main = html.split("<main", 1)[1]
    teach = main.index("תחומי הלימוד והסטודנטים")
    matters = main.index("מסמכי המוסד בנושאי אקדמיה 360")
    assert teach < matters
    if "מוצג למנהלי האתר בלבד" in main:
        assert matters < main.index("מוצג למנהלי האתר בלבד")


def test_an_institution_outside_the_budget_is_not_eligible_never_did_not_apply(client, world):
    page = client.get(reverse("academia360:institution", args=["reichman-university"])).content.decode()
    assert "אינו זכאי להשתתף בתכנית אקדמיה 360" in page and "לא ניגש" not in page
    lst = client.get(reverse("academia360:institutions")).content.decode()
    main = lst.split("<main", 1)[1]
    assert "שלא ניגשו" not in main and "אינו זכאי להשתתף" in main
    cmp = client.get(reverse("academia360:compare") + "?a=technion&b=reichman-university").content.decode()
    row = cmp.split('<th scope="row">באקדמיה 360</th>', 1)[1].split("</tr>", 1)[0]
    assert "אינו מתוקצב על ידי ות״ת" in row and "לא ניגש" not in row


def test_every_active_budgeted_institution_takes_part_after_the_migration(world):
    MIGRATION.forward(django_apps, None)
    parts = {p.institution.slug: p for p in Participation.objects.select_related("institution")}
    assert parts["huji"].applied and parts["huji"].status == "invited"
    assert parts["technion"].applied and parts["technion"].status == "responded"  # untouched
    assert not parts["reichman-university"].applied  # outside the budget
    assert not parts["closed"].applied  # inactive
    logged = ChangeLog.objects.filter(model="academia360.Participation", row_id=str(parts["huji"].pk))
    assert logged.count() == 1 and "every budgeted institution takes part" in logged.get().reason
    MIGRATION.forward(django_apps, None)  # idempotent
    assert ChangeLog.objects.filter(model="academia360.Participation").count() == 1


def test_a_budgeted_institution_without_a_participation_row_gets_one(world):
    Institution.objects.create(slug="new-college", name_he="מכללה חדשה", kind=Institution.COLLEGE)
    MIGRATION.forward(django_apps, None)
    part = Participation.objects.get(institution__slug="new-college")
    assert part.applied and part.status == "invited"


def test_the_committee_sees_taking_part_not_yet_submitted(client, world):
    MIGRATION.forward(django_apps, None)
    member = User.objects.create_user("member@example.com", "member@example.com", "pw-a360-q-1")
    Role.objects.create(user=member, kind=Role.COMMITTEE_MEMBER)
    client.force_login(member)
    main = client.get(reverse("academia360:institution", args=["huji"])).content.decode().split("<main", 1)[1]
    assert "שותף בתכנית, טרם הגיש" in main and "הגיש תכנית ארבע־שנתית" not in main


def test_the_admin_finds_a_person_from_the_top_of_the_manage_page(client, world):
    # Avi, 2026-12-09: he opened ניהול and saw no way to search people; the search was one click deeper
    admin = User.objects.create_user("boss@example.com", "boss@example.com", "pw-a360-q-2")
    Role.objects.create(user=admin, kind=Role.ADMIN)
    client.force_login(admin)
    main = client.get(reverse("academia360:manage")).content.decode().split("<main", 1)[1]
    form = main.split('id="a360-manage-find"', 1)[1].split("</form>", 1)[0]
    assert 'name="q"' in form and 'type="search"' in form
    assert main.index('id="a360-manage-find"') < main.index("מה מחכה למישהו")
    assert reverse("academia360:manage_people") + "#invite" in main
    action = main.split('id="a360-manage-find"', 1)[0].rsplit("<form", 1)[1]
    assert reverse("academia360:manage_people") in action
    found = client.get(reverse("academia360:manage_people") + "?q=boss").content.decode()
    assert "boss@example.com" in found and "לתת תפקיד" in found
