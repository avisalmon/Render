"""SPR-M.102 - Naomi, 2026-12-27 (C66, C67).

"לתלמידים המשתתפים ישנה בעיה, כשהם מסיימים שיעור\\פעילות\\מבחן לא רואים את סיום
הפעילות שלהם כהושלמה בהצלחה. צור כפתור סיום בכל שיעור או פעילות, שהתלמידים יוכלו
לסמן אותו כאשר השלימו את המשימה במלואה."

"צור אפשרות לשינוי שם התלמיד ע"י המורים המובילים (יש תלמידים שכותבים את השם שלהם
בשפה זרה וזה מקשה על המורה)."
"""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from tests.test_spr_m_29 import _lesson, _member

PASSWORD = "sprm102-pass-2712"


def _progress(user, lesson):
    from app.models import UserVideoProgress

    return UserVideoProgress.objects.filter(user=user, video=lesson).first()


def _second(lesson, **extra):
    from app.models import Video

    return Video.objects.create(course=lesson.course, title="שיעור שני", lesson_order=2,
                                bunny_video_id="", notes_markdown="טקסט", **extra)


# ------------------------------------------------------------ the lesson


def test_a_new_lesson_has_a_finish_button_that_works_without_a_script(client, db):
    lesson = _lesson()
    client.force_login(_member())
    html = client.get(reverse("matazim:learn_lesson", args=["scratch", 1])).content.decode()

    action = reverse("matazim:lesson_done", args=["scratch", 1])
    assert f'action="{action}"' in html
    assert "סיימתי את השיעור" in html
    assert "השיעור הושלם בהצלחה" not in html
    assert lesson.pk


def test_pressing_finish_records_the_lesson_and_the_page_says_it_is_done(client, db):
    lesson = _lesson()
    _second(lesson)
    kid = _member()
    client.force_login(kid)

    resp = client.post(reverse("matazim:lesson_done", args=["scratch", 1]))
    assert resp.status_code == 302
    assert resp["Location"].endswith("/matazim/learn/scratch/1/?done=1#mzLessonState")
    row = _progress(kid, lesson)
    assert row.percent_watched == 100 and row.completed_at is not None

    html = client.get(resp["Location"]).content.decode()
    assert 'data-lesson-state="done"' in html
    assert "השיעור הושלם בהצלחה" in html and "כל הכבוד" in html
    assert 'id="mzDone"' not in html and "סיימתי את השיעור" not in html
    # The way on is the main button now.
    assert 'class="mz-btn mz-btn-primary" href="/matazim/learn/scratch/2/"' in html

    # Coming back later still says so, without the cheer.
    later = client.get(reverse("matazim:learn_lesson", args=["scratch", 1])).content.decode()
    assert "השיעור הושלם בהצלחה" in later and "כל הכבוד" not in later


def test_the_lesson_list_ticks_it_and_agrees_with_the_path(client, db):
    from matazim.progress import JustAUser, cohort_progress

    lesson = _lesson()
    _second(lesson)
    kid = _member()
    client.force_login(kid)
    client.post(reverse("matazim:lesson_done", args=["scratch", 1]))

    html = client.get(reverse("matazim:learn_course", args=["scratch"])).content.decode()
    assert html.count('<span class="mz-tick">✓') == 1
    # Rule 131: the list counts what the path and the leader count.
    assert cohort_progress([JustAUser(kid.id)], ["scratch"])[kid.id]["scratch"]["done"] == 1
    assert "1 מתוך 2 שיעורים" in html


def test_a_lesson_with_a_required_answer_says_what_is_left(client, db):
    from app.models import LessonQuiz

    lesson = _lesson()
    LessonQuiz.objects.create(video=lesson, question="מה עושים?", requires_correct=True,
                              options_json=[{"text": "כך", "is_correct": True},
                                            {"text": "אחרת", "is_correct": False}])
    kid = _member()
    client.force_login(kid)
    client.post(reverse("matazim:lesson_done", args=["scratch", 1]))

    html = client.get(reverse("matazim:learn_lesson", args=["scratch", 1])).content.decode()
    assert 'data-lesson-state="needs_answer"' in html
    assert 'href="#mzQuiz"' in html
    assert "השיעור הושלם בהצלחה" not in html
    listing = client.get(reverse("matazim:learn_course", args=["scratch"])).content.decode()
    assert "נשארה שאלה" in listing and '<span class="mz-tick">✓' not in listing

    row = _progress(kid, lesson)
    row.quiz_passed = True
    row.save()
    html = client.get(reverse("matazim:learn_lesson", args=["scratch", 1])).content.decode()
    assert 'data-lesson-state="done"' in html


def test_finishing_never_takes_anything_back(client, db):
    from app.models import UserVideoProgress

    lesson = _lesson()
    kid = _member()
    first = timezone.now() - timezone.timedelta(days=3)
    UserVideoProgress.objects.create(user=kid, video=lesson, percent_watched=100,
                                     quiz_passed=True, completed_at=first)
    client.force_login(kid)
    client.post(reverse("matazim:lesson_done", args=["scratch", 1]))
    row = _progress(kid, lesson)
    assert row.quiz_passed is True and row.completed_at == first


def test_only_a_signed_in_post_records(client, db):
    lesson = _lesson()
    url = reverse("matazim:lesson_done", args=["scratch", 1])
    resp = client.post(url)
    assert resp.status_code == 302 and "/matazim/login/" in resp["Location"]
    client.force_login(_member())
    assert client.get(url).status_code == 405
    assert _progress(User.objects.get(username="kid@example.com"), lesson) is None


def test_a_course_not_offered_is_not_reachable(client, db):
    from app.models import Course, Video

    other = Course.objects.create(slug="secret-course", title="אחר", is_published=True)
    Video.objects.create(course=other, title="x", lesson_order=1)
    client.force_login(_member())
    assert client.post(reverse("matazim:lesson_done", args=["secret-course", 1])).status_code == 404


# ------------------------------------------------- the entrance test lessons


def _test_lessons():
    from app.models import Course, Video

    course = Course.objects.create(slug="tinkercad", title="טינקרקאד", is_published=True)
    one = Video.objects.create(course=course, title="צורות", lesson_order=1)
    Video.objects.create(course=course, title="מידות", lesson_order=2)
    return one


def test_an_entrance_test_lesson_can_be_marked_and_is_ticked(client, db):
    one = _test_lessons()
    kid = User.objects.create_user("t@example.com", "t@example.com", PASSWORD)
    client.force_login(kid)

    page = client.get(reverse("matazim:test_lesson", args=[1])).content.decode()
    assert f'action="{reverse("matazim:test_lesson_done", args=[1])}"' in page

    resp = client.post(reverse("matazim:test_lesson_done", args=[1]))
    assert resp["Location"].endswith("/matazim/test/lesson/1/?done=1#mzLessonState")
    assert _progress(kid, one).completed_at is not None

    page = client.get(resp["Location"]).content.decode()
    assert "השיעור הושלם בהצלחה" in page and 'id="mzDone"' not in page
    listing = client.get(reverse("matazim:test_lessons")).content.decode()
    assert listing.count('<span class="mz-tick">✓') == 1


# ------------------------------------------------------------- the name


def _user(name, display=None):
    from app.models import UserProfile

    person = User.objects.create_user(username=f"{name}@example.com", email=f"{name}@example.com",
                                      password=PASSWORD)
    if display:
        UserProfile.objects.update_or_create(user=person, defaults={"display_name": display})
    return person


@pytest.fixture
def names(db):
    from matazim.models import Institution, Leader, Student

    inst = Institution.objects.create(name="רשת עתיד")
    pm = _user("pm102", "נעמי")
    inst.managers.add(pm)
    dana = Leader.objects.create(user=_user("dana102", "דנה"), institution=inst,
                                 approved_at=timezone.now())
    yossi = Leader.objects.create(user=_user("yossi102", "יוסי"), institution=inst,
                                  approved_at=timezone.now())
    kid = Student.objects.create(user=_user("kid102", "Yuval Cohen"), leader=dana,
                                 status=Student.IN_TRAINING)
    return {"pm": pm, "dana": dana, "yossi": yossi, "kid": kid}


def _rename(client, who, kid, name):
    client.force_login(who)
    return client.post(f"/matazim/leader/students/{kid.pk}/",
                       {"action": "rename", "display_name": name})


def _name(kid):
    from app.models import UserProfile

    return UserProfile.objects.get(user=kid.user).display_name


def test_the_leader_sees_the_rename_form_on_the_students_page(client, names):
    client.force_login(names["dana"].user)
    html = client.get(f"/matazim/leader/students/{names['kid'].pk}/").content.decode()
    assert 'id="mzRename"' in html and 'value="rename"' in html
    assert "שינוי השם" in html and 'value="Yuval Cohen"' in html


def test_the_leader_renames_their_student_and_it_is_in_the_history(client, names):
    resp = _rename(client, names["dana"].user, names["kid"], "  יובל   כהן ")
    assert resp.status_code == 302 and resp["Location"].endswith("?rename=saved#mzRename")
    assert _name(names["kid"]) == "יובל כהן"

    line = names["kid"].history.first()
    assert line.changed_by == names["dana"].user
    assert line.note == "שינוי שם: \u2068Yuval Cohen\u2069 ← \u2068יובל כהן\u2069"

    html = client.get(resp["Location"]).content.decode()
    assert "השם נשמר" in html
    assert "<h1>יובל כהן</h1>" in html
    assert "שינוי שם: \u2068Yuval Cohen\u2069 ← \u2068יובל כהן\u2069" in html
    # Not drawn as a stage change of the student to the same stage.
    assert "לומדים</span> ←" not in html


def test_a_name_too_short_is_refused(client, names):
    resp = _rename(client, names["dana"].user, names["kid"], " x ")
    assert resp["Location"].endswith("?rename=bad#mzRename")
    assert _name(names["kid"]) == "Yuval Cohen"
    assert not names["kid"].history.exists()


def test_another_leader_cannot_rename_someone_elses_student(client, names):
    assert _rename(client, names["yossi"].user, names["kid"], "שם אחר").status_code == 404
    assert _name(names["kid"]) == "Yuval Cohen"


def test_the_student_cannot_rename_through_the_leaders_page(client, names):
    assert _rename(client, names["kid"].user, names["kid"], "שם אחר").status_code == 403
    assert _name(names["kid"]) == "Yuval Cohen"


def test_the_programme_team_may_rename_but_not_while_looking_as_a_leader(client, names):
    client.force_login(names["pm"])
    client.get(f"/matazim/as-leader/?leader={names['dana'].pk}")
    page = client.get(f"/matazim/leader/students/{names['kid'].pk}/").content.decode()
    assert 'value="rename"' not in page
    assert client.post(f"/matazim/leader/students/{names['kid'].pk}/",
                       {"action": "rename", "display_name": "שם אחר"}).status_code == 403
    assert _name(names["kid"]) == "Yuval Cohen"

    session = client.session
    session.pop("mz_as_leader", None)
    session.save()
    _rename(client, names["pm"], names["kid"], "יובל כהן")
    assert _name(names["kid"]) == "יובל כהן"


@pytest.mark.django_db(transaction=True)
def test_the_entrance_lesson_buttons_fit_two_rows_on_a_320_phone(live_server):
    """Screenshot, 2026-12-27: three buttons stacked in three rows at 320px."""
    from django.test import Client

    playwright = pytest.importorskip("playwright.sync_api")
    _test_lessons()
    kid = User.objects.create_user("p@example.com", "p@example.com", PASSWORD)
    c = Client()
    c.force_login(kid)
    sid = c.cookies["sessionid"].value
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 700}, is_mobile=True, has_touch=True)
        ctx.add_cookies([{"name": "sessionid", "value": sid, "url": live_server.url}])
        page = ctx.new_page()
        page.goto(live_server.url + "/matazim/test/lesson/2/")
        rows = page.evaluate(
            "() => [...document.querySelectorAll('.mz-page-actions .mz-btn, .mz-page-actions .mz-linkbtn')]"
            ".map(b => { const r = b.getBoundingClientRect(); return (r.top + r.bottom) / 2; })"
            ".sort((a, b) => a - b).filter((y, i, all) => i === 0 || y - all[i - 1] > 20).length"
        )
        wide = page.evaluate("() => document.documentElement.scrollWidth")
        browser.close()
    assert rows <= 2, rows
    assert wide <= 320
