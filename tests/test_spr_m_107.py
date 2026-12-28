"""SPR-M.107 - one Shamir school, and תמונת מצב in the menu. Lital, 2026-12-28:

"שמיר רמלה ויצחק שמיר זה אותו בית ספר מבקשות שתכניס אותם לקטגוריה אחת של
עתיד שמיר רמלה. תכניס את כולם אנחנו רוצות לאחד. בנוסף את תמונת מצב אנחנו
מבקשות שתשים תת נושא ליד המובילים שלי שכתוב תמונת מצב"

Held here: an alias joins names that share too few words; the one-time
migration renames the list's שמיר school, moves the people of any other שמיר
row, keeps the old names as aliases and rewrites the classes; a class typed
with an old name later is written with the new one; the snapshot shows the
school once; the aliases API is for program managers only; the staff menu
carries תמונת מצב right after המובילים שלי, and nobody else's does.
"""

import re
from html import unescape
from importlib import import_module

import pytest

from tests import test_spr_m_104 as base
from tests.test_spr_m_104 import _user

world = base.world

TARGET = "עתיד שמיר רמלה"


def _migrate():
    from django.apps import apps

    import_module("matazim.migrations.0061_merge_shamir_ramla").forwards(apps, None)


def _leader(email):
    from django.utils import timezone

    from matazim.models import Institution, Leader

    home, _ = Institution.objects.get_or_create(name="רשת עתיד")
    return Leader.objects.create(user=_user(email, "נעה"), institution=home, approved_at=timezone.now())


def test_an_alias_joins_names_with_too_few_words_in_common():
    from matazim.school_match import canonical

    aliases = {"עתיד יצחק שמיר": TARGET}
    schools = [TARGET, "עתיד חנה סנש"]
    assert canonical("יצחק שמיר", schools, aliases) == TARGET
    assert canonical("עתיד - יצחק שמיר", schools, aliases) == TARGET
    assert canonical("שמיר רמלה", schools, aliases) == TARGET
    assert canonical("חנה סנש", schools, aliases) == "עתיד חנה סנש"
    # Without the alias the two names stay apart, which is the bug she saw.
    assert canonical("יצחק שמיר", schools) == "יצחק שמיר"


def test_the_migration_makes_one_school_and_moves_everybody(db):
    from matazim.models import MemberProfile, School, SchoolAlias, StudyClass

    School.objects.filter(name__contains="שמיר").delete()
    old = School.objects.create(name="עתיד יצחק שמיר")
    extra = School.objects.create(name="שמיר רמלה")
    kid = _user("kid107@example.com", "ילד")
    MemberProfile.objects.update_or_create(user=kid, defaults={"school": extra})
    leader = _leader("lead107m@example.com")
    a = StudyClass.objects.create(leader=leader, name="ט1", school_name="x")
    b = StudyClass.objects.create(leader=leader, name="ט2", school_name="x")
    StudyClass.objects.filter(pk=a.pk).update(school_name="שמיר רמלה")
    StudyClass.objects.filter(pk=b.pk).update(school_name="יצחק שמיר")
    other = StudyClass.objects.create(leader=leader, name="ט3", school_name="עתיד חנה סנש")

    _migrate()

    assert list(School.objects.filter(name__contains="שמיר").values_list("name", flat=True)) == [TARGET]
    assert School.objects.get(name=TARGET).pk == old.pk  # renamed, not replaced
    assert MemberProfile.objects.get(user=kid).school.name == TARGET
    a.refresh_from_db()
    b.refresh_from_db()
    other.refresh_from_db()
    assert a.school_name == TARGET
    assert b.school_name == TARGET
    assert other.school_name == "עתיד חנה סנש"
    assert SchoolAlias.objects.filter(name="עתיד יצחק שמיר", school__name=TARGET).exists()

    _migrate()  # twice changes nothing more
    assert School.objects.filter(name__contains="שמיר").count() == 1
    a.refresh_from_db()
    assert a.school_name == TARGET


def test_when_the_new_name_is_already_on_the_list_the_old_row_joins_it(db):
    from matazim.models import Graduate, MemberProfile, School

    School.objects.filter(name__contains="שמיר").delete()
    target = School.objects.create(name=TARGET)
    old = School.objects.create(name="עתיד יצחק שמיר")
    kid = _user("kid107b@example.com", "ילד")
    MemberProfile.objects.update_or_create(user=kid, defaults={"school": old})
    _migrate()
    assert MemberProfile.objects.get(user=kid).school_id == target.pk
    assert not School.objects.filter(name="עתיד יצחק שמיר").exists()
    assert Graduate.objects.filter(school__name="עתיד יצחק שמיר").count() == 0


def test_a_class_typed_with_an_old_name_later_gets_the_new_one(db):
    from matazim.models import StudyClass

    _migrate()
    leader = _leader("lead107@example.com")
    room = StudyClass.objects.create(leader=leader, name="ט1", school_name="יצחק שמיר")
    assert room.school_name == TARGET
    room2 = StudyClass.objects.create(leader=leader, name="ט2", school_name="שמיר רמלה")
    assert room2.school_name == TARGET
    # "תכניס את כולם": a bare "עתיד רמלה" is the same school (the one on the
    # list with רמלה in its name, SPR-M.106's rule).
    room3 = StudyClass.objects.create(leader=leader, name="ט3", school_name="עתיד רמלה")
    assert room3.school_name == TARGET


def test_the_snapshot_shows_the_school_once(world):
    from matazim.models import MemberProfile, School, Student
    from matazim.snapshot import snapshot

    _migrate()
    room = world["ramla"]
    room.school_name = "יצחק שמיר"
    room.save()
    lone = _user("lone107@example.com", "בודד")
    MemberProfile.objects.update_or_create(user=lone, defaults={"school": School.objects.get(name=TARGET)})
    Student.objects.create(user=lone, leader=world["leader"], status="in_training")
    data = snapshot(world["pm"])
    assert data["school_choices"].count(TARGET) == 1
    assert [r["school"] for r in data["schools"]].count(TARGET) == 1
    assert not any("יצחק" in s for s in data["school_choices"])


def test_the_aliases_api_is_for_program_managers_only(client, world):
    from matazim.models import School

    _migrate()
    url = "/matazim/api/school-aliases/"
    client.force_login(world["leader"].user)
    assert client.get(url).status_code == 403
    client.logout()
    assert client.get(url).status_code in (401, 403)
    client.force_login(world["pm"])
    response = client.get(url)
    assert response.status_code == 200
    school = School.objects.get(name=TARGET)
    made = client.post(url, {"school": school.pk, "name": "שמיר"}, content_type="application/json")
    assert made.status_code == 201


def _nav(html):
    return unescape(html.split('<nav class="mz-nav"')[1].split("</nav>")[0])


def test_staff_menu_has_the_snapshot_after_my_leaders(client, world):
    client.force_login(world["pm"])
    nav = _nav(client.get("/matazim/staff/").content.decode())
    assert 'id="mzNavSnapshot"' in nav
    assert nav.index("המובילים שלי") < nav.index("תמונת מצב") < nav.index("המחזור")
    assert len(re.findall(r"<a\s", nav)) <= 7

    on = _nav(client.get("/matazim/staff/snapshot/").content.decode())
    link = re.search(r'<a [^>]*id="mzNavSnapshot"[^>]*>', on).group(0)
    assert "is-active" in link
    leaders = re.search(r'<a [^>]*>המובילים שלי</a>', on).group(0)
    assert "is-active" not in leaders


def test_nobody_else_sees_the_snapshot_link_or_page(client, world):
    client.force_login(world["leader"].user)
    nav = _nav(client.get("/matazim/leader/").content.decode())
    assert "mzNavSnapshot" not in nav
    assert client.get("/matazim/staff/snapshot/").status_code in (403, 404)
