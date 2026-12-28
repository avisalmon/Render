"""SPR-M.101 - תמונת מצב, the right students and the progress so far. Lital,
2026-12-21, on SPR-M.100's page:

"הנתונים לא נכונים. לא מבחינת מספר תלמידים בבתי ספר ולא מבחינת ביצוע."
"אני רוצה לקבל תמונת מצב לגבי ההתקדמות שלהם עד עכשיו."

Held here: the students are the ones כל בתי הספר counts (a signed-up profile
with no student row, a rejected student and an adult are not); a הדרכה of the
path is finished when every lesson is done, certificate or not; the bands are
on the path's two Scratch הדרכות, not any two; the course table counts started,
finished, certificates and the average; the numbers match the schools page; a
leader and a student are refused; no child is named; both tables fit 320px.
"""

from html import unescape

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

URL = "/matazim/staff/snapshot/"
API = "/matazim/api/activity-events/snapshot/"


def _user(email, name="מישהו"):
    from app.models import UserProfile

    user = User.objects.create_user(username=email, email=email, password="sprm101-pass-1221")
    UserProfile.objects.update_or_create(user=user, defaults={"display_name": name})
    return user


def _course(slug, title, lessons):
    from app.models import Course, Video

    course = Course.objects.create(slug=slug, title=title, is_published=True)
    videos = [Video.objects.create(course=course, lesson_order=i, title=f"שיעור {i}") for i in range(1, lessons + 1)]
    return course, videos


def _watch(user, videos):
    from app.models import UserVideoProgress

    for v in videos:
        UserVideoProgress.objects.create(user=user, video=v, percent_watched=100)


def _cert(user, course):
    from app.models import CourseCertificate

    CourseCertificate.objects.create(user=user, course=course)


@pytest.fixture
def world(db):
    """Ours: a manager, a leader, two schools.

    עתיד נתניה: a finished both Scratch הדרכות by lessons (no certificate), b
    finished Scratch 1 and holds its certificate, c watched one lesson, e is
    rejected (never counted). עתיד לוד: d has nothing at all, and finished
    python, which is not a Scratch הדרכה. Also a profile that signed up from a
    school and has no student row, and another programme's student.
    """
    from matazim.models import Institution, Leader, MemberProfile, School, Student, StudyClass

    s1, s1v = _course("scratch", "סקראץ' 1", 3)
    s2, s2v = _course("scratch-advanced", "סקראץ' 2", 2)
    _course("tinkercad", "טינקרקאד", 2)
    py, pyv = _course("python", "פייתון", 1)
    now = timezone.now()

    pm = _user("pm101@example.com", "נעמי")
    ours = Institution.objects.create(name="רשת עתיד")
    ours.managers.add(pm)
    leader_user = _user("lead101@example.com", "נעה")
    leader = Leader.objects.create(user=leader_user, institution=ours, approved_at=now)
    _watch(leader_user, s1v + s2v)  # an adult: never counted
    ramla = StudyClass.objects.create(leader=leader, name="ט1", school_name="עתיד נתניה")
    lod = StudyClass.objects.create(leader=leader, name="ט2", school_name="עתיד לוד")

    def child(email, name, room, status="in_training"):
        user = _user(email, name)
        MemberProfile.objects.update_or_create(user=user, defaults={"first_seen_at": now})
        student = Student.objects.create(user=user, leader=leader, status=status, joined_at=now)
        student.classes.add(room)
        return user

    a = child("a101@example.com", "דנה כהן", ramla)
    _watch(a, s1v + s2v)
    b = child("b101@example.com", "יוסי לוי", ramla)
    _watch(b, s1v)
    _cert(b, s1)
    c = child("c101@example.com", "רוני מזרחי", ramla)
    _watch(c, s1v[:1])
    e = child("e101@example.com", "גל ברק", ramla, status=Student.REJECTED)
    _watch(e, s1v + s2v)
    d = child("d101@example.com", "שירה פרץ", lod)
    _watch(d, pyv)
    _cert(d, py)

    school = School.objects.create(name="עתיד נתניה")
    loose = _user("loose101@example.com", "עוד לא שובץ")
    MemberProfile.objects.update_or_create(user=loose, defaults={"first_seen_at": now, "school": school})

    other_pm = _user("otherpm101@example.com", "זרה")
    theirs = Institution.objects.create(name="רשת אחרת")
    theirs.managers.add(other_pm)
    other_leader = Leader.objects.create(user=_user("otherlead101@example.com"), institution=theirs, approved_at=now)
    stranger = _user("stranger101@example.com", "פלוני אלמוני")
    MemberProfile.objects.update_or_create(user=stranger, defaults={"first_seen_at": now})
    Student.objects.create(user=stranger, leader=other_leader, status="in_training", joined_at=now)
    _watch(stranger, s1v + s2v)

    root = _user("root101@example.com", "אבי")
    root.is_superuser = True
    root.is_staff = True
    root.save()

    return {"pm": pm, "leader": leader, "kids": [a, b, c, d], "root": root, "loose": loose}


def _bands(data):
    return {b["key"]: b["value"] for b in data["bands"]}


def test_only_students_are_counted(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["pm"])
    # a, b, c, d. Not the rejected one, not the leader, not the profile with no
    # student row, not the other programme's.
    assert data["total"] == 4
    assert data["not_joined"] == 1


def test_finished_is_every_lesson_done_on_the_scratch_pair(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["pm"])
    # a finished both by lessons with no certificate; b one, with its
    # certificate; c started; d finished python, which is not on this step.
    assert _bands(data) == {"two": 1, "one": 1, "doing": 1, "none": 1}
    assert data["done_pct"] == 50
    assert data["foot"] == {"two": 1, "one": 1, "not_yet": 2}


def test_the_schools_add_up_and_match_the_schools_page(client, world):
    from matazim.schools import school_rows
    from matazim.snapshot import snapshot

    rows = {r["school"]: r for r in snapshot(world["pm"])["schools"]}
    assert set(rows) == {"עתיד נתניה", "עתיד לוד"}
    r = rows["עתיד נתניה"]
    assert (r["total"], r["two"], r["one"], r["not_yet"]) == (3, 1, 1, 1)
    r = rows["עתיד לוד"]
    assert (r["total"], r["two"], r["one"], r["not_yet"]) == (1, 0, 0, 1)
    page = {row["school"]: row["total"] for row in school_rows(world["pm"]) if row["total"]}
    assert page == {name: row["total"] for name, row in rows.items()}


def test_the_course_table(world):
    from matazim.snapshot import snapshot

    courses = {c["slug"]: c for c in snapshot(world["pm"])["courses"]}
    # Only the path's הדרכות that exist here, in path order.
    assert list(courses) == ["scratch", "scratch-advanced", "tinkercad"]
    s1 = courses["scratch"]
    assert (s1["started"], s1["finished"], s1["certified"]) == (3, 2, 1)
    # 3 + 3 + 1 + 0 lessons of 12.
    assert s1["avg_pct"] == 58
    s2 = courses["scratch-advanced"]
    assert (s2["started"], s2["finished"], s2["certified"], s2["avg_pct"]) == (1, 1, 0, 25)
    assert courses["tinkercad"]["started"] == 0


def test_root_counts_every_student_and_no_stray_profile(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["root"])
    assert data["total"] == 5
    assert _bands(data)["two"] == 2


def test_the_page_and_api_are_the_staffs(client, world):
    client.force_login(world["leader"].user)
    assert client.get(URL).status_code == 403
    assert client.get(API).status_code == 403
    client.force_login(world["kids"][0])
    assert client.get(URL).status_code == 403
    assert client.get(API).status_code == 403
    client.force_login(world["pm"])
    data = client.get(API).json()
    assert data["total"] == 4 and len(data["courses"]) == 3


def test_the_page_shows_progress_and_no_name(client, world):
    client.force_login(world["pm"])
    html = unescape(client.get(URL).content.decode())
    assert "סיימו את 2 הדרכות הסקראץ'" in html and "עוד לא התחילו" in html
    assert 'id="mzSnapCourses"' in html and "ההתקדמות בהדרכות של המסלול" in html
    assert 'id="mzSnapNotJoined"' in html
    assert "/matazim/staff/schools/" in html
    for name in ("דנה כהן", "יוסי לוי", "רוני מזרחי", "שירה פרץ", "גל ברק", "פלוני אלמוני", "עוד לא שובץ"):
        assert name not in html
    assert "רשת אחרת" not in html
    assert "קורס" not in html


@pytest.mark.django_db(transaction=True)
def test_both_tables_fit_a_320_phone(live_server, world):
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
            "() => ['mzSnapSchools', 'mzSnapCourses'].map(id => { const t = document.getElementById(id);"
            " return [t.scrollWidth, t.parentElement.clientWidth]; })"
            ".concat([[document.documentElement.scrollWidth, 320]])"
        )
        # Five tiles: the first takes the whole row, so the last is not left alone.
        tiles = page.evaluate(
            "() => [...document.querySelectorAll('.mz-kpis > .mz-kpi')].map(t => t.getBoundingClientRect().top)"
        )
        browser.close()
    assert len(tiles) == 5 and tiles[0] < tiles[1] == tiles[2] and tiles[3] == tiles[4], tiles
    for inner, box in widths:
        assert inner <= box, widths
