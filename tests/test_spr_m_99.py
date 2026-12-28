"""SPR-M.99 - מגמות. Avi, 2026-12-20:

"אני רוצה יכולת אנליטיקה מצוינת, לראות כמה עשו איזה קורס, מתי, לפי לוחות
זמנים. אני רוצה לראות ממש טרנדים ומגמות בוויו שאתה תבנה בשבילי, לראות תמונה
כללית."

What is held here: the page is the staff's and nobody else's; a program manager
reads her own world and root everybody (REQ-M.88, REQ-M.97); the numbers come
from the rows that already carry a time, bucketed in Israel's day; the lesson
views write the one row nothing kept, once per sitting; the API gives the same
report; and the page does not grow a query per child.
"""

from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

URL = "/matazim/staff/trends/"
API = "/matazim/api/activity-events/"


def _user(email, name="מישהו"):
    from app.models import UserProfile

    user = User.objects.create_user(username=email, email=email, password="sprm96-pass-1220")
    UserProfile.objects.update_or_create(user=user, defaults={"display_name": name})
    return user


def _course(slug, title, lessons=3):
    from app.models import Course, Video

    course = Course.objects.create(slug=slug, title=title, is_published=True)
    for i in range(lessons):
        Video.objects.create(course=course, title=f"שיעור {i + 1}", lesson_order=i + 1, bunny_video_id="abc")
    return course


def _complete(user, course, order, when):
    from app.models import Enrollment, UserVideoProgress, Video

    Enrollment.objects.get_or_create(user=user, course=course, defaults={"enrolled_at": when})
    video = Video.objects.get(course=course, lesson_order=order)
    row, _ = UserVideoProgress.objects.get_or_create(user=user, video=video)
    row.percent_watched = 100
    row.completed_at = when
    row.save()


@pytest.fixture
def world(db):
    """Two programmes. Ours has a manager, a leader, three children with dated
    learning; the other has one child who learned a lot. Nothing of theirs
    may show in ours."""
    from matazim.models import Institution, Leader, MemberProfile, Student, StudyClass

    scratch = _course("scratch", "סקראץ׳ למתחילים", 6)
    advanced = _course("scratch-advanced", "סקראץ׳ מתקדם", 4)
    tinkercad = _course("tinkercad", "טינקרקאד", 3)
    now = timezone.now()

    pm = _user("pm96@example.com", "נעמי")
    ours = Institution.objects.create(name="רשת עתיד")
    ours.managers.add(pm)
    leader = Leader.objects.create(user=_user("lead96@example.com", "נעה"), institution=ours, approved_at=now)
    room = StudyClass.objects.create(leader=leader, name="ט1", school_name="עתיד נתניה")

    kids = []
    for i, email in enumerate(("a96@example.com", "b96@example.com", "c96@example.com")):
        user = _user(email, f"ילד {i}")
        MemberProfile.objects.update_or_create(
            user=user, defaults={"first_seen_at": now - timedelta(days=20 - i), "entrance_test_passed_at": now - timedelta(days=18)},
        )
        student = Student.objects.create(user=user, leader=leader, status="in_training", joined_at=now - timedelta(days=15))
        student.classes.add(room)
        kids.append(user)
    # Child a: two lessons this week, one forty days ago (the period before).
    _complete(kids[0], scratch, 1, now - timedelta(days=40))
    _complete(kids[0], scratch, 2, now - timedelta(days=3))
    _complete(kids[0], scratch, 3, now - timedelta(days=1))
    # Child b: tinkercad, yesterday, and a project saved.
    _complete(kids[1], tinkercad, 1, now - timedelta(days=1))
    # Child c: nothing yet.

    other_pm = _user("otherpm96@example.com", "זרה")
    theirs = Institution.objects.create(name="רשת אחרת")
    theirs.managers.add(other_pm)
    other_leader = Leader.objects.create(user=_user("otherlead96@example.com"), institution=theirs, approved_at=now)
    stranger = _user("stranger96@example.com", "פלוני אלמוני")
    MemberProfile.objects.update_or_create(user=stranger, defaults={"first_seen_at": now - timedelta(days=2)})
    Student.objects.create(user=stranger, leader=other_leader, status="in_training", joined_at=now - timedelta(days=2))
    for order in (1, 2, 3, 4):
        _complete(stranger, advanced, order, now - timedelta(days=order))

    root = _user("root96@example.com", "אבי")
    root.is_superuser = True
    root.is_staff = True
    root.save()

    return {
        "pm": pm, "leader": leader, "kids": kids, "root": root, "stranger": stranger,
        "scratch": scratch, "advanced": advanced, "tinkercad": tinkercad, "now": now,
    }


def _kpi(data, label):
    return next(k for k in data["kpis"] if k["label"] == label)


# ----------------------------------------------------------------- the door


def test_the_page_is_the_staffs_and_nobody_elses(client, world):
    client.force_login(world["leader"].user)
    assert client.get(URL).status_code == 403
    client.force_login(world["kids"][0])
    assert client.get(URL).status_code == 403
    client.force_login(world["pm"])
    assert client.get(URL).status_code == 200
    client.force_login(world["root"])
    assert client.get(URL).status_code == 200


def test_a_stranger_is_sent_to_sign_in(client, world):
    response = client.get(URL)
    assert response.status_code == 302
    assert "/matazim/login/" in response["Location"]


def test_the_staff_door_links_to_it(client, world):
    client.force_login(world["pm"])
    html = client.get("/matazim/staff/").content.decode()
    assert URL in html
    assert "מגמות" in html


# ----------------------------------------------------------------- the scope


def test_a_program_manager_reads_her_own_world_only(world):
    from matazim import analytics

    data = analytics.report(world["pm"], days=30)
    assert data["people"] == 3
    # Three completions in our world this period; the stranger's four are not here.
    assert _kpi(data, "שיעורים שהושלמו")["value"] == 3
    assert _kpi(data, "לומדים פעילים")["value"] == 2
    slugs = {r["slug"] for r in data["courses"]}
    assert "scratch-advanced" not in slugs


def test_root_crosses_every_world(world):
    from matazim import analytics

    data = analytics.report(world["root"], days=30)
    assert data["people"] == 4
    assert _kpi(data, "שיעורים שהושלמו")["value"] == 7


def test_adults_are_not_counted_as_learners(world):
    from matazim import analytics

    # The leader and the manager both have no profile row here; give them one
    # and a completion, and the count must not move.
    from matazim.models import MemberProfile

    for adult in (world["leader"].user, world["pm"]):
        MemberProfile.objects.update_or_create(user=adult, defaults={"first_seen_at": world["now"]})
        _complete(adult, world["scratch"], 1, world["now"] - timedelta(hours=1))
    data = analytics.report(world["pm"], days=30)
    assert data["people"] == 3
    assert _kpi(data, "שיעורים שהושלמו")["value"] == 3


def test_nothing_on_the_page_names_a_child(client, world):
    client.force_login(world["pm"])
    html = client.get(URL).content.decode()
    for name in ("ילד 0", "ילד 1", "ילד 2", "a96@example.com", "פלוני"):
        assert name not in html


# ---------------------------------------------------------------- the numbers


def test_the_period_before_is_the_comparison(world):
    from matazim import analytics

    data = analytics.report(world["pm"], days=30)
    completed = _kpi(data, "שיעורים שהושלמו")
    assert completed["value"] == 3
    assert completed["before"] == 1  # the lesson of forty days ago
    assert completed["delta"] == {"sign": "up", "text": "+2"}


def test_seven_days_sees_only_the_week(world):
    from matazim import analytics

    data = analytics.report(world["pm"], days=7)
    assert _kpi(data, "שיעורים שהושלמו")["value"] == 3
    data = analytics.report(world["pm"], days=7, course="tinkercad")
    assert _kpi(data, "שיעורים שהושלמו")["value"] == 1
    assert _kpi(data, "לומדים פעילים")["value"] == 1


def test_the_timeline_has_a_column_per_day_and_the_values_land_in_them(world):
    from matazim import analytics

    data = analytics.report(world["pm"], days=7, bucket="day")
    cols = data["timeline"]["completed"]["cols"]
    assert len(cols) == 8  # today and the seven days before it
    assert sum(c["value"] for c in cols) == 3
    assert cols[-1]["labelled"] is True
    assert max(c["pct"] for c in cols) == 100


def test_a_day_is_israels_day(world):
    """A lesson completed at 22:30 UTC on Monday is Tuesday 00:30 in Israel and
    counts under Tuesday."""
    from datetime import datetime
    from datetime import timezone as dt_tz

    from matazim import analytics

    at = datetime(2026, 12, 14, 22, 30, tzinfo=dt_tz.utc)  # a Monday
    assert analytics.bucket_key(at, "day").isoformat() == "2026-12-15"
    assert analytics.bucket_key(at, "week").isoformat() == "2026-12-13"  # Sunday
    assert analytics.bucket_key(at, "month").isoformat() == "2026-12-01"


def test_a_course_keeps_its_colour_whatever_the_period_shows(world):
    """Series order is the required track first, then by activity; the slot a
    הדרכה gets does not depend on which period is open."""
    from matazim import analytics

    seven = analytics.report(world["pm"], days=7)["by_course"]["series"]
    thirty = analytics.report(world["pm"], days=30)["by_course"]["series"]
    assert [s["slug"] for s in seven][:2] == ["scratch", "scratch-advanced"]
    assert [s["slug"] for s in seven] == [s["slug"] for s in thirty]
    assert [s["slot"] for s in seven] == [1, 2, 3]


def test_the_funnel_counts_every_step(world):
    from matazim import analytics

    funnel = analytics.report(world["pm"], days=30)["funnel"]
    by = {f["label"]: f for f in funnel}
    assert by["נכנסו לאתר"]["value"] == 3
    assert by["עברו את המבחן או קיבלו פטור"]["value"] == 3
    assert by["הצטרפו למוביל/ה"]["value"] == 3
    assert by["התחילו הדרכה"]["value"] == 2
    assert by["הוסמכו כמטצים"]["value"] == 0
    assert by["נכנסו לאתר"]["pct"] == 100


def test_the_schools_table_follows_the_class(world):
    from matazim import analytics

    rows = analytics.report(world["pm"], days=30)["schools"]
    assert rows[0]["school"] == "עתיד נתניה"
    assert rows[0]["learners"] == 3
    assert rows[0]["active"] == 2
    assert rows[0]["completed"] == 3
    filtered = analytics.report(world["pm"], days=30, school="עתיד נתניה")
    assert filtered["people"] == 3
    assert analytics.report(world["pm"], days=30, school="אין כזה")["people"] == 0


def test_the_heatmap_knows_when(world):
    from matazim import analytics

    heat = analytics.report(world["pm"], days=30)["heat"]
    assert heat["total"] == 3
    assert len(heat["rows"]) == 7 and all(len(r["hours"]) == 24 for r in heat["rows"])
    assert heat["peak_day"].startswith("יום ")
    assert "עד" in heat["peak_hours"]


def test_bad_filters_fall_back_to_the_defaults(world):
    from matazim import analytics

    chosen = analytics.filters_from({"days": "999", "bucket": "year", "course": "x" * 200})
    assert chosen["days"] == 30
    assert chosen["bucket"] == "day"
    assert len(chosen["course"]) == 80
    assert analytics.filters_from({"days": "abc"})["days"] == 30
    assert analytics.filters_from({"days": "365"})["bucket"] == "month"


# ------------------------------------------------------------- the event row


def test_opening_a_lesson_writes_one_row_per_sitting(client, world):
    from matazim.models import ActivityEvent

    kid = world["kids"][0]
    client.force_login(kid)
    for _ in range(3):
        assert client.get("/matazim/learn/scratch/1/").status_code == 200
    rows = ActivityEvent.objects.filter(user=kid, kind=ActivityEvent.LESSON_VIEW)
    assert rows.count() == 1
    row = rows.get()
    assert (row.course_slug, row.lesson_order) == ("scratch", 1)
    # Another lesson is another sitting.
    client.get("/matazim/learn/scratch/2/")
    assert ActivityEvent.objects.filter(user=kid, kind=ActivityEvent.LESSON_VIEW).count() == 2


def test_a_lesson_view_counts_as_activity_and_the_table_sees_it(client, world):
    from matazim import analytics

    kid = world["kids"][2]  # has done nothing
    client.force_login(kid)
    client.get("/matazim/learn/scratch/1/")
    data = analytics.report(world["pm"], days=7)
    assert _kpi(data, "לומדים פעילים")["value"] == 3
    scratch = next(r for r in data["courses"] if r["slug"] == "scratch")
    assert scratch["views"] == 1


def test_the_record_never_breaks_the_page(world, monkeypatch):
    from matazim import analytics
    from matazim.models import ActivityEvent

    def boom(*args, **kwargs):
        raise RuntimeError("the table is gone")

    monkeypatch.setattr(ActivityEvent.objects, "create", boom)
    assert analytics.record(world["kids"][0], ActivityEvent.PROJECT_SAVED, "scratch", 1) is None


# -------------------------------------------------------------------- the API


def test_the_api_gives_the_same_report(client, world):
    client.force_login(world["pm"])
    response = client.get(API + "summary/?days=30")
    assert response.status_code == 200
    data = response.json()
    assert data["people"] == 3
    assert _kpi(data, "שיעורים שהושלמו")["value"] == 3
    assert data["start"] < data["end"]


def test_the_summary_is_the_staffs_too(client, world):
    client.force_login(world["kids"][0])
    assert client.get(API + "summary/").status_code == 403
    client.force_login(world["leader"].user)
    assert client.get(API + "summary/").status_code == 403


def test_the_rows_are_read_through_the_scope_and_never_written(client, world):
    from matazim import analytics
    from matazim.models import ActivityEvent

    analytics.record(world["kids"][0], ActivityEvent.LESSON_VIEW, "scratch", 1)
    analytics.record(world["stranger"], ActivityEvent.LESSON_VIEW, "scratch-advanced", 1)
    client.force_login(world["pm"])
    listed = client.get(API).json()
    rows = listed["results"] if isinstance(listed, dict) else listed
    assert {r["course_slug"] for r in rows} == {"scratch"}
    assert client.post(API, {"kind": "lesson_view"}).status_code == 405
    client.force_login(world["kids"][0])
    mine = client.get(API).json()
    rows = mine["results"] if isinstance(mine, dict) else mine
    assert len(rows) == 1


def test_every_model_still_has_an_endpoint(world):
    from django.apps import apps

    from matazim.api import ROUTES
    from matazim.models import ActivityEvent

    wired = {model for _prefix, _viewset, model in ROUTES}
    assert ActivityEvent in wired
    assert set(apps.get_app_config("matazim").get_models()) <= wired


# ------------------------------------------------------------------ the cost


def test_the_report_does_not_grow_with_the_programme(world, django_assert_max_num_queries):
    from matazim import analytics
    from matazim.models import MemberProfile, Student

    def measure():
        with django_assert_max_num_queries(40) as captured:
            analytics.report(world["pm"], days=30)
        return len(captured)

    before = measure()
    now = world["now"]
    for i in range(12):
        user = _user(f"more{i}@example.com")
        MemberProfile.objects.create(user=user, first_seen_at=now - timedelta(days=i))
        Student.objects.create(user=user, leader=world["leader"], status="in_training", joined_at=now)
        _complete(user, world["scratch"], 1 + i % 6, now - timedelta(hours=i))
    assert measure() == before
