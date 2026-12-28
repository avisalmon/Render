"""SPR-M.100 - תמונת מצב. Lital, 2026-12-20:

"אני רוצה שתתן לי תמונת מצב על כלל התלמידים. כמה תלמידים רשומים לנו, כמה
סיימו כבר 2 קורסים, כמה סיימו קורס 1, חלוקה לפי בתי ספר."

Held here: the page and its API are the staff's and nobody else's; a program
manager counts her own world and root everybody; adults are never counted;
the bands (2 or more, 1, none) and the schools add up; the page names no child;
and it does not grow a query per child.
"""

from html import unescape

import pytest
from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

URL = "/matazim/staff/snapshot/"
API = "/matazim/api/activity-events/snapshot/"


def _user(email, name="מישהו"):
    from app.models import UserProfile

    user = User.objects.create_user(username=email, email=email, password="sprm100-pass-1220")
    UserProfile.objects.update_or_create(user=user, defaults={"display_name": name})
    return user


def _course(slug, title):
    from app.models import Course

    return Course.objects.create(slug=slug, title=title, is_published=True)


def _finish(user, *courses):
    from app.models import CourseCertificate

    for course in courses:
        CourseCertificate.objects.create(user=user, course=course)


@pytest.fixture
def world(db):
    """Ours: a manager, a leader, two schools. Ramla has three children (one
    finished two הדרכות, one finished one, one none); Lod has one who finished
    three. The other programme has a child who finished two; never ours."""
    from matazim.models import Institution, Leader, MemberProfile, Student, StudyClass

    scratch = _course("scratch", "סקראץ׳")
    tinkercad = _course("tinkercad", "טינקרקאד")
    python = _course("python", "פייתון")
    now = timezone.now()

    pm = _user("pm100@example.com", "נעמי")
    ours = Institution.objects.create(name="רשת עתיד")
    ours.managers.add(pm)
    leader_user = _user("lead100@example.com", "נעה")
    leader = Leader.objects.create(user=leader_user, institution=ours, approved_at=now)
    _finish(leader_user, scratch, tinkercad)  # an adult: never counted
    ramla = StudyClass.objects.create(leader=leader, name="ט1", school_name="עתיד נתניה")
    lod = StudyClass.objects.create(leader=leader, name="ט2", school_name="עתיד לוד")

    def child(email, name, room, *finished):
        user = _user(email, name)
        MemberProfile.objects.update_or_create(user=user, defaults={"first_seen_at": now})
        student = Student.objects.create(user=user, leader=leader, status="in_training", joined_at=now)
        student.classes.add(room)
        _finish(user, *finished)
        return user

    kids = [
        child("a100@example.com", "דנה כהן", ramla, scratch, tinkercad),
        child("b100@example.com", "יוסי לוי", ramla, scratch),
        child("c100@example.com", "רוני מזרחי", ramla),
        child("d100@example.com", "שירה פרץ", lod, scratch, tinkercad, python),
    ]

    other_pm = _user("otherpm100@example.com", "זרה")
    theirs = Institution.objects.create(name="רשת אחרת")
    theirs.managers.add(other_pm)
    other_leader = Leader.objects.create(user=_user("otherlead100@example.com"), institution=theirs, approved_at=now)
    stranger = _user("stranger100@example.com", "פלוני אלמוני")
    MemberProfile.objects.update_or_create(user=stranger, defaults={"first_seen_at": now})
    Student.objects.create(user=stranger, leader=other_leader, status="in_training", joined_at=now)
    _finish(stranger, scratch, tinkercad)

    root = _user("root100@example.com", "אבי")
    root.is_superuser = True
    root.is_staff = True
    root.save()

    return {"pm": pm, "leader": leader, "kids": kids, "root": root, "stranger": stranger,
            "scratch": scratch, "tinkercad": tinkercad, "python": python}


def _bands(data):
    return {b["key"]: b["value"] for b in data["bands"]}


def test_the_page_is_the_staffs_and_nobody_elses(client, world):
    client.force_login(world["leader"].user)
    assert client.get(URL).status_code == 403
    assert client.get(API).status_code == 403
    client.force_login(world["kids"][0])
    assert client.get(URL).status_code == 403
    assert client.get(API).status_code == 403
    client.logout()
    response = client.get(URL)
    assert response.status_code == 302 and "/matazim/login/" in response["Location"]
    client.force_login(world["pm"])
    assert client.get(URL).status_code == 200
    assert client.get(API).status_code == 200


def test_a_manager_counts_her_world_by_band(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["pm"])
    # SPR-M.101: the bands are on the path's Scratch pair; only "scratch" exists here.
    assert data["total"] == 4
    assert _bands(data) == {"two": 0, "one": 3, "doing": 0, "none": 1}
    assert data["done_pct"] == 75


def test_the_schools_add_up(world):
    from matazim.snapshot import snapshot

    rows = {r["school"]: r for r in snapshot(world["pm"])["schools"]}
    assert set(rows) == {"עתיד נתניה", "עתיד לוד"}
    assert (rows["עתיד נתניה"]["total"], rows["עתיד נתניה"]["two"], rows["עתיד נתניה"]["one"],
            rows["עתיד נתניה"]["not_yet"], rows["עתיד נתניה"]["done_pct"]) == (3, 0, 2, 1, 67)
    assert (rows["עתיד לוד"]["total"], rows["עתיד לוד"]["one"], rows["עתיד לוד"]["done_pct"]) == (1, 1, 100)
    # Most students first.
    assert snapshot(world["pm"])["schools"][0]["school"] == "עתיד נתניה"


def test_root_counts_everybody_and_never_an_adult(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["root"])
    assert data["total"] == 5
    assert _bands(data) == {"two": 0, "one": 4, "doing": 0, "none": 1}


def test_the_page_shows_the_numbers_and_no_name(client, world):
    client.force_login(world["pm"])
    html = unescape(client.get(URL).content.decode())
    assert "תמונת מצב" in html
    assert "סיימו את 2 הדרכות הסקראץ'" in html and "סיימו הדרכת סקראץ' אחת" in html
    assert "עתיד נתניה" in html and "עתיד לוד" in html
    for name in ("דנה כהן", "יוסי לוי", "רוני מזרחי", "שירה פרץ", "פלוני אלמוני"):
        assert name not in html
    assert "רשת אחרת" not in html
    assert "קורס" not in html


def test_the_api_gives_the_same_numbers(client, world):
    client.force_login(world["pm"])
    data = client.get(API).json()
    assert data["total"] == 4
    assert _bands(data)["one"] == 3


def test_the_staff_home_links_to_it(client, world):
    client.force_login(world["pm"])
    assert URL in client.get("/matazim/staff/").content.decode()


@pytest.mark.django_db(transaction=True)
def test_the_schools_table_fits_a_320_phone(live_server, world):
    """The screenshot of 2026-12-20 found the six-column table cut in half on a
    phone, with the rest behind a sideways scroll. Now it fits."""
    from django.test import Client

    playwright = pytest.importorskip("playwright.sync_api")
    c = Client()
    c.force_login(world["pm"])
    sid = c.cookies["sessionid"].value
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 700}, is_mobile=True, has_touch=True)
        ctx.add_cookies([{"name": "sessionid", "value": sid, "url": live_server.url}])
        page = ctx.new_page()
        page.goto(live_server.url + URL)
        widths = page.evaluate(
            "() => { const t = document.getElementById('mzSnapSchools');"
            " return [t.scrollWidth, t.parentElement.clientWidth, document.documentElement.scrollWidth]; }"
        )
        browser.close()
    table, box, doc = widths
    assert table <= box, f"table {table}px in a {box}px box"
    assert doc <= 320


def test_no_query_per_child(client, world):
    from matazim.models import Leader, MemberProfile, Student, StudyClass

    client.force_login(world["pm"])
    client.get(URL)
    with CaptureQueriesContext(connection) as before:
        client.get(URL)
    leader = Leader.objects.get(pk=world["leader"].pk)
    room = StudyClass.objects.create(leader=leader, name="ט3", school_name="עתיד נוסף")
    for i in range(6):
        user = _user(f"more{i}@example.com")
        MemberProfile.objects.update_or_create(user=user, defaults={"first_seen_at": timezone.now()})
        student = Student.objects.create(user=user, leader=leader, status="in_training", joined_at=timezone.now())
        student.classes.add(room)
        _finish(user, world["scratch"])
    with CaptureQueriesContext(connection) as after:
        html = client.get(URL).content.decode()
    assert "עתיד נוסף" in html
    assert len(after.captured_queries) <= len(before.captured_queries) + 2
