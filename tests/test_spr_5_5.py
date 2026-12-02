"""
SPR-5.5 — Personalization, activation & measurement (REQ-5.6.2-5.6.5, REQ-5.7).
The deterministic recommender, the homepage rail + checklist, and the
funnel events in the rendered pages.
"""
import pytest
from django.contrib.auth.models import User
from django.test import Client
from django.utils import timezone

from app.models import Course, Enrollment, LearnerProfile, UserVideoProgress, Video
from app.onboarding import first_lesson_url, recommend


def _course(slug, domain="ai", track="ai-l1", published=True):
    c = Course.objects.create(slug=slug, title=f"קורס {slug}", is_published=published,
                              domain=domain, track=track)
    Video.objects.create(course=c, lesson_order=1, title="L1", is_free_preview=True)
    return c


def _onboarded_user(username="fan1", course=None):
    u = User.objects.create_user(username, password="pass12345")
    LearnerProfile.objects.create(
        user=u, interests=["ai"], experience_level="beginner",
        recommended_course=course, onboarding_completed_at=timezone.now(),
    )
    return u


# --- recommender (REQ-5.6.2, DEC-32) ---

@pytest.mark.django_db
def test_recommend_ai_beginner_maps_to_l1_intro():
    intro = _course("ai-user-journey")
    _course("other-ai", track="ai-l2")
    track, course = recommend(["ai"], "beginner")
    assert track == "ai-l1" and course == intro


@pytest.mark.django_db
def test_recommend_level_picks_ai_track():
    advanced = _course("ai-fundamentals", track="ai-l3")
    track, course = recommend(["ai"], "advanced")
    assert track == "ai-l3" and course == advanced


@pytest.mark.django_db
def test_recommend_entry_course_wins():
    """REQ-5.2.3: the course the visitor came for beats everything."""
    _course("ai-user-journey")
    came_for = _course("press-release", domain="innovation", track="presentation")
    track, course = recommend(["ai"], "beginner", came_for)
    assert course == came_for and track == "presentation"


@pytest.mark.django_db
def test_recommend_non_ai_domain_first_track():
    c3d = _course("print3d", domain="matazim", track="3d")
    track, course = recommend(["matazim"], "beginner")
    assert track == "3d" and course == c3d


@pytest.mark.django_db
def test_first_lesson_url():
    c = _course("hop")
    assert first_lesson_url(c) == "/courses/hop/lesson/1/"
    assert first_lesson_url(None) == "/courses/"


# --- rail: on the profile, for everyone with a learner profile (REQ-5.6.3) ---
# The one-time home rail went with the questionnaire (2026-11-30): it only
# ever showed right after someone finished it.

@pytest.mark.django_db
def test_home_has_no_questionnaire_rail():
    course = _course("ai-user-journey")
    u = _onboarded_user(course=course)
    c = Client()
    c.force_login(u)
    body = c.get("/babook/").content.decode()
    assert "לפי תחומי העניין והרמה שבחרת" not in body
    assert "profile/#recommended" in body  # the nav link stays


@pytest.mark.django_db
def test_profile_recommends_without_a_questionnaire():
    """A brand-new account that answered nothing still gets recommendations,
    from how it arrived (REQ-5.2.3) or the default track."""
    _course("ai-user-journey")
    u = User.objects.create_user("fresh", password="pass12345")
    LearnerProfile.objects.create(user=u)  # what signup creates
    c = Client()
    c.force_login(u)
    body = c.get("/profile/").content.decode()
    assert "מומלץ עבורך" in body and "ai-user-journey" in body
    assert "עדכון העדפות" not in body  # no way back into the questionnaire


@pytest.mark.django_db
def test_profile_shows_rail_permanently():
    course = _course("ai-user-journey")
    u = _onboarded_user("profman", course=course)
    c = Client()
    c.force_login(u)
    for _ in range(2):
        body = c.get("/profile/").content.decode()
        assert "מומלץ עבורך" in body and "ai-user-journey" in body


@pytest.mark.django_db
def test_nav_recommendations_icon_for_learner_profiles_only():
    """The bi-stars nav icon links to /profile/#recommended - shown to anyone
    with a learner profile (every signup since EPIC-5), absent for legacy
    users without one."""
    _course("ai-user-journey")
    u = User.objects.create_user("starred", password="pass12345")
    LearnerProfile.objects.create(user=u)  # never answered anything
    c = Client()
    c.force_login(u)
    assert "profile/#recommended" in c.get("/courses/").content.decode()

    legacy = User.objects.create_user("nostars", password="pass12345")
    c2 = Client()
    c2.force_login(legacy)
    assert "profile/#recommended" not in c2.get("/courses/").content.decode()


@pytest.mark.django_db
def test_home_generic_without_learner_profile():
    """Pre-EPIC-5 users keep the generic homepage (REQ-5.6.3 fallback)."""
    u = User.objects.create_user("legacy", password="pass12345")
    c = Client()
    c.force_login(u)
    body = c.get("/babook/").content.decode()
    assert "מומלץ עבורך" not in body
    assert "המרחבים שלך" in body, "the generic home lists the apps"


# --- funnel events (REQ-5.7.1) ---

@pytest.mark.django_db
def test_entry_event_fires_once():
    c = Client()
    first = c.get("/courses/").content.decode()
    assert "plausible('entry'" in first
    second = c.get("/babook/").content.decode()
    assert "plausible('entry'" not in second


@pytest.mark.django_db
def test_wall_and_lesson_events_present():
    course = _course("evented")
    c = Client()
    wall = c.get("/join/?course=evented").content.decode()
    assert "wall_shown" in wall
    # Login is the only gate now — the lesson opens for a logged-in user.
    u = User.objects.create_user("evviewer", password="pass12345")
    c.force_login(u)
    resp = c.get("/courses/evented/lesson/1/")
    assert resp.status_code == 200


@pytest.mark.django_db
def test_registered_event_fires_on_the_first_page_after_signup():
    """It used to fire on the /welcome/ page, retired 2026-11-30."""
    c = Client()
    c.post("/register/", {
        "username": "evt1", "name": "אירוע", "email": "evt1@example.com",
        "password": "StrongPass123!",
    })
    first = c.get("/babook/").content.decode()
    assert '"name": "registered"' in first
    assert '"name": "registered"' not in c.get("/babook/").content.decode()
