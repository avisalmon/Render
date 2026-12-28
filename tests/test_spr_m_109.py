"""SPR-M.109 - grade 9 and grade 10 apart in תמונת מצב, and who "לא צוין בית ספר"
is. Lital, 2026-12-28 14:53:

"תשים לב למשהו חשוב תלמידי כיתה י לא נספרים בכמות התלמידים אלא הם בנפרד לכן
בתמונת מצב תתן תמונה של תלמידי כיתה ט ואת תלמידי כיתה י ויש עוד נתון בתמונת
מצב של "לא צוין בית ספר" - מה שם התלמיד פה?"

Held here: a graduate (grade 10) is never counted with the students, even with
a `Student` row, on תמונת מצב and on כל בתי הספר alike; grade 10 has its own
part (how many, approved or waiting, approved practicum hours, who reached the
target, by school), narrowed by the school box too; a school with only grade 10
is offered in the box; the "לא צוין בית ספר" row links to the names on כל בתי
הספר, which says why they are there; no child named on תמונת מצב; staff only;
the page fits a 320px phone.
"""

from datetime import date
from decimal import Decimal
from html import unescape
from urllib.parse import quote

import pytest
from django.utils import timezone

from tests.test_spr_m_104 import API, URL, _user

SCHOOLS = "/matazim/staff/schools/"


def _graduate(user, school=None, leader=None, approved=True, full_name="בוגר"):
    from matazim.models import Graduate

    now = timezone.now()
    return Graduate.objects.create(
        user=user, full_name=full_name, school=school, leader=leader,
        guardian_name="הורה", guardian_email="parent109@example.com",
        guardian_signature="data:image/png;base64,AAAA", guardian_signed_at=now,
        approved_at=now if approved else None,
    )


def _hours(graduate, hours, status="approved"):
    from matazim.models import PracticumReport

    PracticumReport.objects.create(
        graduate=graduate, happened_on=date(2026, 12, 1), place="בית ספר",
        topic="סקראץ'", hours=Decimal(hours), status=status,
    )


@pytest.fixture
def world(db):
    """Grade 9: 3 students in עתיד נתניה, 1 in עתיד לוד. Grade 10: g1 approved in
    עתיד נתניה with 120 approved hours and a Student row left from last year; g2
    waiting in עתיד חיפה (no grade 9 there) with 5 hours and 7 more not yet
    approved; g3 with no school."""
    from matazim.models import Institution, Leader, MemberProfile, School, Student, StudyClass

    now = timezone.now()
    pm = _user("pm109@example.com", "נעמי")
    ours = Institution.objects.create(name="רשת עתיד")
    ours.managers.add(pm)
    leader = Leader.objects.create(user=_user("lead109@example.com", "נעה"), institution=ours, approved_at=now)
    ramla = StudyClass.objects.create(leader=leader, name="ט1", school_name="עתיד נתניה")
    lod = StudyClass.objects.create(leader=leader, name="ט2", school_name="עתיד לוד")
    kids = []
    for email, name, room in (("a109@example.com", "דנה כהן", ramla), ("b109@example.com", "יוסי לוי", ramla),
                              ("c109@example.com", "רוני מזרחי", ramla), ("d109@example.com", "שירה פרץ", lod)):
        user = _user(email, name)
        MemberProfile.objects.update_or_create(user=user, defaults={"first_seen_at": now})
        student = Student.objects.create(user=user, leader=leader, status="in_training", joined_at=now)
        student.classes.add(room)
        kids.append(user)
    w = {"pm": pm, "leader": leader, "kids": kids, "ramla": ramla}
    netanya = School.objects.create(name="עתיד נתניה")
    haifa = School.objects.create(name="עתיד חיפה")

    g1u = _user("g1-109@example.com", "גל בוגרת")
    old = Student.objects.create(user=g1u, leader=leader, status="alumnus", joined_at=timezone.now())
    old.classes.add(w["ramla"])
    g1 = _graduate(g1u, netanya, leader, full_name="גל בוגרת")
    _hours(g1, "100")
    _hours(g1, "20")
    g2 = _graduate(_user("g2-109@example.com", "עומר בוגר"), haifa, leader, approved=False,
                   full_name="עומר בוגר")
    _hours(g2, "5")
    _hours(g2, "7", status="waiting")
    _graduate(_user("g3-109@example.com", "טל בוגר"), None, leader, full_name="טל בוגר")
    w.update(g1=g1, g2=g2, netanya=netanya, haifa=haifa)
    return w


def test_grade_10_is_not_counted_with_the_students(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["pm"])
    assert data["total"] == 4  # g1's old Student row is not counted
    assert {r["school"]: r["total"] for r in data["schools"]} == {"עתיד נתניה": 3, "עתיד לוד": 1}
    assert data["months"]["all"]["students"] == 4


def test_grade_10_has_its_own_numbers(world):
    from matazim.schools import NO_SCHOOL
    from matazim.snapshot import snapshot

    g = snapshot(world["pm"])["grade10"]
    assert (g["total"], g["approved"], g["waiting"]) == (3, 2, 1)
    assert g["hours"] == 125 and g["reached"] == 1 and g["target"] == 120
    rows = {r["school"]: (r["total"], r["approved"], r["waiting"], r["hours"]) for r in g["schools"]}
    assert rows == {"עתיד נתניה": (1, 1, 0, 120), "עתיד חיפה": (1, 0, 1, 5), NO_SCHOOL: (1, 1, 0, 0)}
    assert g["schools"][-1]["school"] == NO_SCHOOL


def test_the_school_box_narrows_grade_10_and_offers_its_schools(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["pm"])
    assert "עתיד חיפה" in data["school_choices"]
    haifa = snapshot(world["pm"], school="עתיד חיפה")
    assert haifa["school"] == "עתיד חיפה" and haifa["total"] == 0
    assert haifa["grade10"]["total"] == 1 and haifa["grade10"]["waiting"] == 1
    netanya = snapshot(world["pm"], school="עתיד נתניה")
    assert netanya["total"] == 3 and netanya["grade10"]["total"] == 1


def test_the_schools_page_agrees(world):
    from matazim.schools import school_rows, totals

    rows = school_rows(world["pm"])
    assert totals(rows)["students"] == 4
    names = [s["name"] for r in rows for s in r["students"]]
    assert "גל בוגרת" not in names


def test_the_page_shows_both_grades_and_no_child(client, world):
    from matazim.models import Student

    # A grade 9 student nobody placed in a school.
    loose = _user("loose109@example.com", "נועה בלי")
    Student.objects.create(user=loose, status="in_training", joined_at=timezone.now())
    client.force_login(world["pm"])
    html = unescape(client.get(URL).content.decode())
    assert 'id="mzSnapGrade9"' in html and 'id="mzSnapGrade10"' in html
    assert "תלמידי כיתה ט רשומים" in html and "תלמידי כיתה י רשומים" in html
    assert 'href="#mzSnapGrade10"' in html
    assert 'id="mzSnapG10Schools"' in html and "עתיד חיפה" in html
    assert 'href="/matazim/staff/schools/#mzSchoolNone" id="mzSnapNoneLink"' in html
    assert 'id="mzSnapNoneWhy"' in html
    assert 'href="/matazim/staff/graduates/"' in html
    for name in ("דנה כהן", "יוסי לוי", "רוני מזרחי", "שירה פרץ", "גל בוגרת", "עומר בוגר", "טל בוגר", "נועה בלי"):
        assert name not in html
    assert "קורס" not in html and "{{" not in html and "{%" not in html and "\u2014" not in html

    data = client.get(API).json()
    assert data["total"] == 5 and data["grade10"]["total"] == 3

    html = unescape(client.get(URL + "?school=" + quote("עתיד חיפה")).content.decode())
    assert 'id="mzSnapSchoolNow"' in html and "0 תלמידי כיתה ט ו-1 תלמידי כיתה י" in html

    # The names are on כל בתי הספר, under the no-school heading, open, with the reason.
    html = unescape(client.get(SCHOOLS).content.decode())
    assert 'id="mzSchoolNone"' in html and 'id="mzSchoolNoneWhy"' in html
    assert "נועה בלי" in html and "גל בוגרת" not in html


def test_no_school_link_only_when_there_is_such_a_row(client, world):
    client.force_login(world["pm"])
    html = unescape(client.get(URL).content.decode())
    assert 'id="mzSnapNoneLink"' not in html and 'id="mzSnapNoneWhy"' not in html


def test_only_the_staff(client, world):
    client.force_login(world["leader"].user)
    assert client.get(URL).status_code == 403
    assert client.get(SCHOOLS).status_code == 403
    client.force_login(world["g1"].user)
    assert client.get(URL).status_code == 403
    assert client.get(API).status_code == 403
    client.logout()
    assert client.get(URL).status_code in (302, 403)


@pytest.mark.django_db(transaction=True)
def test_grade_10_fits_a_320_phone(live_server, world):
    from django.test import Client

    playwright = pytest.importorskip("playwright.sync_api")
    from matazim.models import Student
    from matazim.views import member_profile

    Student.objects.create(user=_user("loose-ph@example.com", "נועה"), status="in_training",
                           joined_at=timezone.now())
    profile = member_profile(world["pm"])
    profile.welcome_accepted_at = timezone.now()
    profile.save(update_fields=["welcome_accepted_at"])
    c = Client()
    c.force_login(world["pm"])
    sid = c.cookies["sessionid"].value
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 700}, is_mobile=True, has_touch=True)
        ctx.add_cookies([{"name": "sessionid", "value": sid, "url": live_server.url}])
        page = ctx.new_page()
        page.goto(live_server.url + URL)
        total = page.inner_text("#mzSnapG10Total .mz-kpi-value").strip()
        # Three tiles: the first takes the row, the other two share the next one.
        tops = page.evaluate("() => [...document.querySelectorAll('#mzSnapGrade10 .mz-kpi')]"
                             ".map(k => Math.round(k.getBoundingClientRect().top))")
        wide = page.evaluate("() => document.documentElement.scrollWidth")
        # The no-school link lands with its heading below the sticky menu.
        page.goto(live_server.url + SCHOOLS + "#mzSchoolNone")
        page.wait_for_timeout(300)
        under = page.evaluate(
            "() => [document.querySelector('.mz-header').getBoundingClientRect().bottom,"
            " document.querySelector('#mzSchoolNone h2').getBoundingClientRect().top]")
        browser.close()
    assert under[1] >= under[0], under
    assert total == "3"
    assert len(tops) == 3 and tops[0] < tops[1] == tops[2], tops
    assert wide <= 320
