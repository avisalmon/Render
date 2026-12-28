"""SPR-M.104 - תמונת מצב by school and by month. Lital, 2026-12-27:

"אני מבקשת לקבל תמונת מצב לפי כל בית ספר ולפי כל התקדמות לפי חודשים"

Held here: for all the students and for each school, one row per month (Israel
time) with the students active that month, the lessons completed that month,
and how many had finished at least one and both Scratch הדרכות by the month's
end; a הדרכה is finished on the day of its last lesson or of its certificate,
whichever came first; a row with no `completed_at` counts on `updated_at`; the
last month equals the snapshot's bands; the queries do not grow with the
students; the staff only; no child named; every table fits a 320px phone.
"""

from datetime import datetime, timedelta
from html import unescape

import pytest
from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from matazim.analytics import TZ

URL = "/matazim/staff/snapshot/"
API = "/matazim/api/activity-events/snapshot/"


def _user(email, name="מישהו"):
    from app.models import UserProfile

    user = User.objects.create_user(username=email, email=email, password="sprm104-pass-1227")
    UserProfile.objects.update_or_create(user=user, defaults={"display_name": name})
    return user


def _course(slug, title, lessons):
    from app.models import Course, Video

    course = Course.objects.create(slug=slug, title=title, is_published=True)
    videos = [Video.objects.create(course=course, lesson_order=i, title=f"שיעור {i}") for i in range(1, lessons + 1)]
    return course, videos


def _months():
    """(last month's middle, this month's first day at noon), both in Israel."""
    today = timezone.now().astimezone(TZ)
    this = datetime(today.year, today.month, 1, 12, tzinfo=TZ)
    prev = (this - timedelta(days=10)).replace(day=15)
    return prev, this


def _key(dt):
    return f"{dt.year}-{dt.month:02d}"


def _watch(user, videos, at):
    from app.models import UserVideoProgress

    for v in videos:
        UserVideoProgress.objects.create(user=user, video=v, percent_watched=100, completed_at=at)


@pytest.fixture
def world(db):
    """עתיד נתניה: a did Scratch 1 last month and Scratch 2 this month; b did
    Scratch 1 this month but its certificate is dated last month; c has one old
    row with no date (so this month). עתיד לוד: d has done nothing."""
    from app.models import CourseCertificate, UserVideoProgress
    from matazim.models import Institution, Leader, MemberProfile, Student, StudyClass

    prev, this = _months()
    s1, s1v = _course("scratch", "סקראץ' 1", 3)
    _s2, s2v = _course("scratch-advanced", "סקראץ' 2", 2)
    now = timezone.now()

    pm = _user("pm104@example.com", "נעמי")
    ours = Institution.objects.create(name="רשת עתיד")
    ours.managers.add(pm)
    leader = Leader.objects.create(user=_user("lead104@example.com", "נעה"), institution=ours, approved_at=now)
    ramla = StudyClass.objects.create(leader=leader, name="ט1", school_name="עתיד נתניה")
    lod = StudyClass.objects.create(leader=leader, name="ט2", school_name="עתיד לוד")

    def child(email, name, room):
        user = _user(email, name)
        MemberProfile.objects.update_or_create(user=user, defaults={"first_seen_at": now})
        student = Student.objects.create(user=user, leader=leader, status="in_training", joined_at=now)
        student.classes.add(room)
        return user

    a = child("a104@example.com", "דנה כהן", ramla)
    _watch(a, s1v, prev)
    _watch(a, s2v, this)
    b = child("b104@example.com", "יוסי לוי", ramla)
    _watch(b, s1v, this)
    CourseCertificate.objects.create(user=b, course=s1)
    CourseCertificate.objects.filter(user=b).update(issued_at=prev)
    c = child("c104@example.com", "רוני מזרחי", ramla)
    UserVideoProgress.objects.create(user=c, video=s1v[0], percent_watched=100)
    d = child("d104@example.com", "שירה פרץ", lod)
    return {"pm": pm, "leader": leader, "kids": [a, b, c, d], "prev": prev, "this": this,
            "s1v": s1v, "child": child, "ramla": ramla}


def _rows(block):
    return {r["key"]: (r["active"], r["lessons"], r["one"], r["two"]) for r in block["rows"]}


def test_all_the_students_month_by_month(world):
    from matazim.snapshot import snapshot

    months = snapshot(world["pm"])["months"]
    prev, this = _key(world["prev"]), _key(world["this"])
    assert [r["key"] for r in months["all"]["rows"]] == [prev, this]
    rows = _rows(months["all"])
    # Last month: a's three lessons; a finished Scratch 1, and b's certificate
    # is dated last month. This month: a, b, c active, 2 + 3 + 1 lessons, and a
    # has both.
    assert rows[prev] == (1, 3, 2, 0)
    assert rows[this] == (3, 6, 2, 1)
    assert months["all"]["students"] == 4


def test_each_school_has_its_months(world):
    from matazim.snapshot import snapshot

    months = snapshot(world["pm"])["months"]
    schools = {b["school"]: b for b in months["schools"]}
    assert list(schools) == ["עתיד נתניה", "עתיד לוד"]  # the order of the schools table
    prev, this = _key(world["prev"]), _key(world["this"])
    assert _rows(schools["עתיד נתניה"]) == {prev: (1, 3, 2, 0), this: (3, 6, 2, 1)}
    assert _rows(schools["עתיד לוד"]) == {prev: (0, 0, 0, 0), this: (0, 0, 0, 0)}
    assert (schools["עתיד נתניה"]["students"], schools["עתיד לוד"]["students"]) == (3, 1)


def test_the_last_month_is_the_snapshot(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["pm"])
    bands = {b["key"]: b["value"] for b in data["bands"]}
    last = data["months"]["all"]["rows"][-1]
    assert last["two"] == bands["two"]
    assert last["one"] == bands["two"] + bands["one"]
    for row, block in zip(data["schools"], data["months"]["schools"]):
        assert block["school"] == row["school"]
        assert (block["two"], block["one"]) == (row["two"], row["two"] + row["one"])


def test_the_queries_do_not_grow_with_the_students(world):
    from matazim.snapshot import by_month, snapshot

    snapshot(world["pm"])
    with CaptureQueriesContext(connection) as small:
        by_month([k.pk for k in world["kids"]], {}, {}, [])
    for i in range(6):
        kid = world["child"](f"more{i}@example.com", f"עוד {i}", world["ramla"])
        _watch(kid, world["s1v"], world["this"])
    more = list(User.objects.filter(username__startswith="more").values_list("pk", flat=True))
    with CaptureQueriesContext(connection) as big:
        by_month([k.pk for k in world["kids"]] + more, {}, {}, [])
    assert len(big) == len(small)


def test_no_students_is_no_months(db):
    from matazim.snapshot import by_month

    assert by_month([], {}, {}, []) == {"all": {"school": "", "students": 0, "rows": [], "one": 0, "two": 0},
                                        "schools": []}


def test_the_page_shows_the_months_and_no_name(client, world):
    client.force_login(world["pm"])
    html = unescape(client.get(URL).content.decode())
    assert 'id="mzSnapMonths"' in html and "ההתקדמות לפי חודשים" in html
    assert 'data-school="עתיד נתניה"' in html and 'data-school="עתיד לוד"' in html
    assert f'data-month="{_key(world["this"])}"' in html
    for name in ("דנה כהן", "יוסי לוי", "רוני מזרחי", "שירה פרץ"):
        assert name not in html
    assert "קורס" not in html and "{{" not in html and "{%" not in html
    data = client.get(API).json()
    assert data["months"]["all"]["rows"][-1]["lessons"] == 6


def test_the_months_are_the_staffs(client, world):
    client.force_login(world["leader"].user)
    assert client.get(URL).status_code == 403
    assert client.get(API).status_code == 403
    client.force_login(world["kids"][0])
    assert client.get(URL).status_code == 403
    assert client.get(API).status_code == 403
    client.logout()
    assert client.get(URL).status_code in (302, 403)


@pytest.mark.django_db(transaction=True)
def test_the_month_tables_fit_a_320_phone(live_server, world):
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
        page.evaluate("() => document.querySelectorAll('#mzSnapMonths details').forEach(d => d.open = true)")
        widths = page.evaluate(
            "() => [...document.querySelectorAll('#mzSnapMonths table')].map(t =>"
            " [t.scrollWidth, t.parentElement.clientWidth])"
            ".concat([[document.documentElement.scrollWidth, 320]])"
        )
        browser.close()
    assert len(widths) == 4
    for inner, box in widths:
        assert inner <= box, widths
