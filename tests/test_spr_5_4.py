"""
SPR-5.4, as of 2026-11-30: the post-signup questionnaire is retired.

It used to be a /welcome/ flow (a basics form, then an AI welcome chat) that
every new account was sent through, from any app. Avi removed it: whoever
signs up or signs in, with Google or a password, goes straight to where they
were heading. These tests hold that, and that /welcome/ only redirects.
"""
import pytest
from django.contrib.auth.models import User
from django.test import Client, RequestFactory
from django.urls import NoReverseMatch, reverse

from app.models import LearnerProfile


def _signup(c, name="אבי הלומד", email="onb1@example.com", next_url=""):
    url = "/register/" + (f"?next={next_url}" if next_url else "")
    resp = c.post(url, {"name": name, "email": email, "password": "StrongPass123!"})
    return resp, User.objects.get(email=email)


@pytest.mark.django_db
def test_signup_captures_name_and_email():
    """T-F-7.2.1-1: name + email captured at signup (REQ-7.2.1/7.2.2)."""
    c = Client()
    _, user = _signup(c, name="דנה כהן", email="dana@example.com")
    user.refresh_from_db()
    assert user.first_name == "דנה"
    assert user.email == "dana@example.com"
    assert user.profile.display_name == "דנה כהן"
    assert user.profile.email_verified is False  # password path needs verification


@pytest.mark.django_db
def test_password_signup_lands_on_next_not_a_questionnaire():
    c = Client()
    resp, _ = _signup(c, email="straight@example.com", next_url="/bkm/")
    assert resp.status_code == 302
    assert resp.url == "/bkm/"


@pytest.mark.django_db
def test_password_signup_without_next_lands_home():
    resp, _ = _signup(Client(), email="home@example.com")
    assert resp.status_code == 302
    assert resp.url == "/"


@pytest.mark.django_db
def test_password_signup_refuses_an_outside_next():
    resp, _ = _signup(Client(), email="evil@example.com", next_url="https://evil.example/")
    assert resp.url == "/"


@pytest.mark.django_db
def test_new_user_is_never_intercepted_afterwards():
    """The next pages after signup open as they are, in any app."""
    c = Client()
    _signup(c, email="free@example.com")
    for path in ("/courses/", "/babook/", "/profile/"):
        assert c.get(path).status_code == 200, path


@pytest.mark.django_db
def test_google_signup_sets_no_questionnaire_flag_and_keeps_attribution():
    """allauth's user_signed_up handler: attribution + verified email, and no
    flag that could route the person anywhere."""
    from app.onboarding import FIRST_TOUCH_KEY, handle_social_signup

    u = User.objects.create_user("googler2", password="x")
    req = RequestFactory().get("/bkm/")
    c = Client()
    c.get("/bkm/")  # a real session object
    req.session = c.session
    req.session[FIRST_TOUCH_KEY] = {"entry_path": "/bkm/", "entry_type": "other"}
    handle_social_signup(req, u)
    assert "onboarding_pending" not in req.session
    assert LearnerProfile.objects.get(user=u).source_entry_path == "/bkm/"
    u.profile.refresh_from_db()
    assert u.profile.email_verified is True


@pytest.mark.django_db
def test_signup_still_counts_as_registered_in_analytics():
    """The 'registered' funnel event used to fire on the questionnaire page."""
    c = Client()
    _signup(c, email="counted@example.com")
    body = c.get("/babook/").content.decode()
    assert "registered" in body


@pytest.mark.django_db
def test_welcome_only_redirects():
    u = User.objects.create_user("oldlink", password="pass12345")
    c = Client()
    c.force_login(u)
    resp = c.get("/welcome/")
    assert resp.status_code == 302 and resp.url == "/"
    resp = c.get("/welcome/?next=/bkm/")
    assert resp.url == "/bkm/"
    resp = c.get("/welcome/?next=https://evil.example/")
    assert resp.url == "/"
    # anonymous visitors are not asked to sign in for a page that is gone
    assert Client().get("/welcome/").url == "/"


@pytest.mark.django_db
def test_the_questionnaire_endpoints_are_gone():
    for name in ("welcome_basics", "welcome_chat", "welcome_complete", "welcome_skip"):
        with pytest.raises(NoReverseMatch):
            reverse(name)
    u = User.objects.create_user("poster", password="pass12345")
    c = Client()
    c.force_login(u)
    for path in ("/welcome/chat/", "/welcome/skip/", "/welcome/complete/", "/welcome/basics/"):
        assert c.post(path).status_code == 404, path


def _google_first(html, google_id):
    """Google's button comes before the fold, and every password field is
    inside the <details> that folds it away."""
    g = html.index(f'id="{google_id}"')
    d = html.index('<details class="bb-auth-more')
    end = html.index("</details>", d)
    assert g < d, "Google must come before the folded password form"
    assert "/accounts/google/login/" in html[g - 300:g + 300]
    pw = [i for i in range(len(html)) if html.startswith('type="password"', i)]
    assert pw and all(d < i < end for i in pw), "a password field outside the fold"


@pytest.mark.django_db
def test_login_page_is_google_first_and_keeps_next():
    html = Client().get("/login/?next=/bkm/").content.decode()
    _google_first(html, "login-google")
    assert "next=/bkm/" in html or "next=%2Fbkm%2F" in html


@pytest.mark.django_db
def test_register_page_is_google_first():
    html = Client().get("/register/?next=/courses/").content.decode()
    _google_first(html, "register-google")
    assert "/accounts/google/login/?process=login&next=/courses/" in html


@pytest.mark.django_db
def test_register_errors_open_the_fold():
    html = Client().post("/register/", {"name": "", "email": "x", "password": "1"}).content.decode()
    assert '<details class="bb-auth-more" open' in html


@pytest.mark.django_db
def test_join_wall_is_google_first_and_its_email_form_works():
    html = Client().get("/join/?next=/courses/").content.decode()
    _google_first(html, "join-google")
    # the form posts the fields /register/ reads, so signing up through it works
    for name in ('name="name"', 'name="email"', 'name="password"'):
        assert name in html
    c = Client()
    resp = c.post("/register/", {"name": "דן", "email": "wall@example.com",
                                 "password": "StrongPass123!", "next": "/courses/"})
    assert resp.status_code == 302 and resp.url == "/courses/"


def test_the_chat_code_is_gone():
    import app.onboarding as onboarding
    for gone in ("interview_system_prompt", "mark_signup", "fixed_opener",
                 "ONBOARDING_PENDING_KEY"):
        assert not hasattr(onboarding, gone), gone
