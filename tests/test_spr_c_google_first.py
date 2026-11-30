"""CrashTech: Google first and big, the password folded away (Avi, 2026-11-30).

Google sign-up never runs CrashTech's own sign-up view, so it never runs
`redeem_for` there. The invitation link therefore sends a signed-out person
to sign up with `next` pointing back at the invitation, which redeems.
"""

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from crashtech.models import EventRole, Hackathon, RoleInvitation

pytestmark = [pytest.mark.django_db]


def _event():
    now = timezone.now()
    return Hackathon.objects.create(
        name="CrashTech Google 2027",
        starts_at=now + timezone.timedelta(days=30),
        ends_at=now + timezone.timedelta(days=31),
        submission_deadline=now + timezone.timedelta(days=31),
    )


def _google_then_folded_form(html):
    google = html.index('href="/accounts/google/login/?process=login')
    details = html.index("<details", google)
    form = html.index('<form method="post"', details)
    assert google < details < form < html.index("</details>", form)


def test_sign_in_puts_google_first_and_keeps_next(client):
    html = client.get("/crashtech/login/?next=/crashtech/e/x/").content.decode()
    _google_then_folded_form(html)
    assert "next=/crashtech/e/x/" in html
    assert '<details class="ct-more" open' not in html


def test_sign_up_puts_google_first_and_keeps_next(client):
    html = client.get("/crashtech/signup/?next=/crashtech/e/x/").content.decode()
    _google_then_folded_form(html)
    assert "next=/crashtech/e/x/" in html
    assert "babook" not in html.lower()


def test_without_next_google_returns_to_crashtech(client):
    for path in ("/crashtech/login/", "/crashtech/signup/"):
        assert "next=/crashtech/\"" in client.get(path).content.decode(), path


def test_errors_open_the_fold(client):
    html = client.post("/crashtech/login/", {"username": "no@example.com", "password": "x"}).content.decode()
    assert '<details class="ct-more" open>' in html
    html = client.post("/crashtech/signup/", {"name": "", "email": "", "password": ""}).content.decode()
    assert '<details class="ct-more" open>' in html


def test_an_invitee_who_signs_up_with_google_lands_holding_the_role(client):
    event = _event()
    invitation = RoleInvitation.objects.create(hackathon=event, email="judge@example.com", role=EventRole.JUDGE)

    back = f"/crashtech/invite/{invitation.token}/"
    response = client.get(back)
    assert response["Location"] == f"/crashtech/signup/?next={back}"

    # What Google hands back: a brand-new shared User, signed in, sent to `next`.
    google_user = User.objects.create_user("judge", "judge@example.com", first_name="Dana", last_name="Levi")
    client.force_login(google_user)
    response = client.get(back)
    assert response.status_code == 302 and response["Location"] == f"/crashtech/e/{event.slug}/"
    assert EventRole.objects.filter(hackathon=event, user=google_user, role=EventRole.JUDGE).exists()


def test_an_invitee_who_signs_up_with_a_password_still_lands_holding_the_role(client):
    event = _event()
    invitation = RoleInvitation.objects.create(hackathon=event, email="lead@example.com", role=EventRole.TECH_LEAD)
    back = f"/crashtech/invite/{invitation.token}/"
    response = client.post(f"/crashtech/signup/?next={back}", {
        "name": "Noa Bar", "email": "lead@example.com", "password": "a-long-pass-7781",
    }, follow=True)
    assert response.redirect_chain[-1][0] == f"/crashtech/e/{event.slug}/"
    assert EventRole.objects.filter(hackathon=event, user__email="lead@example.com", role=EventRole.TECH_LEAD).exists()
