"""SPR-M.106 - one school, one name. Lital, 2026-12-27:

"יש כפילות לבתי ספר תוכל לסדר את זה?"

A student's school comes from their class (free text the leader typed) and
otherwise from the school chosen at sign-up (Lital's list), so one school
reached the reports under two names. Held here: a class's school is written
with the list's name when exactly one school on the list matches; a name
matching nothing, or two schools, stays as typed; the one-time migration does
the same to the classes already there; the snapshot then lists the school
once; the class form offers the list; only a leader gets the form.
"""

from html import unescape
from importlib import import_module

import pytest

from tests import test_spr_m_104 as base
from tests.test_spr_m_104 import _user

world = base.world


def _leader(email):
    from django.utils import timezone

    from matazim.models import Institution, Leader

    home, _ = Institution.objects.get_or_create(name="רשת עתיד")
    return Leader.objects.create(user=_user(email, "נעה"), institution=home, approved_at=timezone.now())

LIST = ["עתיד חנה סנש", "עתיד סאג'ור", "עתיד יוצר צור ים", "עתיד יצחק שמיר", "עתיד יגאל אלון"]


@pytest.mark.parametrize("typed, want", [
    ("עתיד חנה סנש", "עתיד חנה סנש"),
    ("חנה סנש", "עתיד חנה סנש"),
    ("סנש", "עתיד חנה סנש"),
    ("  עתיד   חנה סנש ירושלים ", "עתיד חנה סנש"),
    ("סאג׳ור", "עתיד סאג'ור"),            # another geresh
    ("תיכון עתיד סאג'ור", "עתיד סאג'ור"),
    ("עתיד - יצחק שמיר", "עתיד יצחק שמיר"),
    ("\u200fעתיד יגאל אלון\u200f", "עתיד יגאל אלון"),  # bidi marks
    ("צור ים", "עתיד יוצר צור ים"),
    ("עתיד נתניה", "עתיד נתניה"),             # not on the list: as typed
    ("עתיד", "עתיד"),                       # says nothing: as typed
])
def test_a_typed_name_takes_the_lists_name(typed, want):
    from matazim.school_match import canonical

    assert canonical(typed, LIST) == want


def test_two_schools_matching_is_no_match():
    from matazim.school_match import canonical

    assert canonical("אלון", ["עתיד יגאל אלון", "עתיד אלון מורה"]) == "אלון"


def test_a_class_is_saved_with_the_lists_name(db):
    from matazim.models import School, StudyClass

    for name in LIST:
        School.objects.get_or_create(name=name)
    leader = _leader("lead106@example.com")
    room = StudyClass.objects.create(leader=leader, name="ט1", school_name="סאג׳ור")
    assert room.school_name == "עתיד סאג'ור"
    other = StudyClass.objects.create(leader=leader, name="ט2", school_name="עתיד באר שבע")
    assert other.school_name == "עתיד באר שבע"  # not on the list (SPR-M.107 put רמלה on it)


def test_the_migration_fixes_the_classes_already_there(db):
    from django.apps import apps

    from matazim.models import School, StudyClass

    for name in LIST:
        School.objects.get_or_create(name=name)
    leader = _leader("lead106m@example.com")
    old = StudyClass.objects.create(leader=leader, name="ט1", school_name="x")
    StudyClass.objects.filter(pk=old.pk).update(school_name="חנה סנש")  # written before the rule
    other = StudyClass.objects.create(leader=leader, name="ט2", school_name="עתיד באר שבע")
    migration = import_module("matazim.migrations.0059_classes_use_school_list_names")
    migration.forwards(apps, None)
    old.refresh_from_db()
    other.refresh_from_db()
    assert old.school_name == "עתיד חנה סנש"
    assert other.school_name == "עתיד באר שבע"
    migration.forwards(apps, None)  # twice changes nothing more
    old.refresh_from_db()
    assert old.school_name == "עתיד חנה סנש"


def test_the_snapshot_lists_the_school_once(world):
    from matazim.models import MemberProfile, School, Student
    from matazim.snapshot import snapshot

    School.objects.get_or_create(name="עתיד נתניה")
    # A student with no class, who chose the school at sign-up, and a class
    # whose leader typed the short name.
    room = world["ramla"]
    room.school_name = "נתניה"
    room.save()
    assert room.school_name == "עתיד נתניה"
    lone = _user("lone106@example.com", "בודד")
    MemberProfile.objects.update_or_create(user=lone, defaults={"school": School.objects.get(name="עתיד נתניה")})
    Student.objects.create(user=lone, leader=world["leader"], status="in_training")
    data = snapshot(world["pm"])
    assert data["school_choices"].count("עתיד נתניה") == 1
    assert [r["school"] for r in data["schools"]].count("עתיד נתניה") == 1
    assert data["school_choices"] == ["עתיד נתניה", "עתיד לוד"]


def test_the_class_form_offers_the_list(client, db):
    from matazim.models import School

    School.objects.get_or_create(name="עתיד חנה סנש")
    School.objects.create(name="עתיד ישן", is_active=False)
    user = _leader("lead106f@example.com").user
    client.force_login(user)
    html = unescape(client.get("/matazim/classes/").content.decode())
    assert 'list="mzSchoolList"' in html
    assert '<option value="עתיד חנה סנש">' in html
    assert "עתיד ישן" not in html  # a school switched off is not offered

    client.post("/matazim/classes/", {"action": "add", "name": "ט3", "school_name": "חנה סנש"})
    from matazim.models import StudyClass

    assert StudyClass.objects.get(name="ט3").school_name == "עתיד חנה סנש"


def test_no_leader_no_form(client, db):
    from matazim.models import School

    School.objects.get_or_create(name="עתיד חנה סנש")
    user = _user("member106@example.com", "סתם")
    client.force_login(user)
    html = unescape(client.get("/matazim/classes/").content.decode())
    assert 'id="mzSchoolList"' not in html
    assert "עתיד חנה סנש" not in html
