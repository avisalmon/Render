"""Academia360 sprint Q.6: sign-up with an email and a forgotten password
(Avi 2026-12-13: there was only sign-in; a person without Google could not
come in, and a lost password had no way back).

The address is proved by a mailed link in both. Sign-up gives an account
with no role; the screen says the same whether or not an account exists;
mails are throttled per address.
"""

import re

import pytest
from django.contrib.auth.models import User
from django.core import mail as dj_mail
from django.core.cache import cache
from django.urls import reverse

from academia360.models import Program, Role

pytestmark = pytest.mark.django_db

PW = "q6-old-pass-4410"
NEW = "q6-New-pass-8812"


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def world(db):
    Program.objects.create(slug="academia-360", name="אקדמיה 360")
    return User.objects.create_user("member@che.example", "member@che.example", PW)


def _link(message):
    return re.search(r"https?://\S+", message.body).group(0).replace("http://testserver", "")


# ---------------------------------------------------------------- the login page

def test_login_page_offers_signup_and_forgot(client, world):
    html = client.get(reverse("academia360:login")).content.decode()
    assert reverse("academia360:signup") in html
    assert reverse("academia360:password_forgot") in html


# ---------------------------------------------------------------- sign-up

def test_signup_mails_a_link_and_the_link_makes_an_account_with_no_role(client, world):
    r = client.post(reverse("academia360:signup"), {"email": "Shira@CHE.example"})
    assert r.status_code == 200 and "a360-signup-sent" in r.content.decode()
    assert len(dj_mail.outbox) == 1 and dj_mail.outbox[0].to == ["shira@che.example"]
    assert not User.objects.filter(email="shira@che.example").exists()  # nothing until the link

    link = _link(dj_mail.outbox[0])
    assert client.get(link).status_code == 200
    r = client.post(link, {"password": NEW, "password2": NEW})
    assert r.status_code == 302 and r["Location"] == reverse("academia360:join")
    user = User.objects.get(email="shira@che.example")
    assert user.check_password(NEW) and not user.is_staff and not user.is_superuser
    assert not Role.objects.filter(user=user).exists()
    # signed in, and can sign in again with the password
    assert client.get(reverse("academia360:join")).status_code == 200
    client.logout()
    assert client.login(username="shira@che.example", password=NEW)


def test_signup_link_cannot_be_forged_or_reused(client, world):
    assert client.get(reverse("academia360:signup_finish", args=["not-a-token"])).status_code == 410
    client.post(reverse("academia360:signup"), {"email": "new@che.example"})
    link = _link(dj_mail.outbox[0])
    client.post(link, {"password": NEW, "password2": NEW})
    client.logout()
    assert client.post(link, {"password": NEW, "password2": NEW}).status_code == 409
    assert User.objects.filter(email="new@che.example").count() == 1


def test_signup_checks_the_passwords(client, world):
    client.post(reverse("academia360:signup"), {"email": "new@che.example"})
    link = _link(dj_mail.outbox[0])
    assert client.post(link, {"password": NEW, "password2": NEW + "x"}).status_code == 400
    assert client.post(link, {"password": "123", "password2": "123"}).status_code == 400
    assert not User.objects.filter(email="new@che.example").exists()


def test_signup_for_an_existing_address_says_the_same_and_mails_a_reset(client, world):
    r = client.post(reverse("academia360:signup"), {"email": "member@che.example"})
    assert "a360-signup-sent" in r.content.decode()
    assert len(dj_mail.outbox) == 1 and "/password/reset/" in dj_mail.outbox[0].body
    assert User.objects.filter(email="member@che.example").count() == 1


def test_signup_rejects_a_bad_address(client, world):
    assert client.post(reverse("academia360:signup"), {"email": "not an email"}).status_code == 400
    assert not dj_mail.outbox


def test_one_mail_per_address_for_a_while(client, world):
    for _ in range(3):
        client.post(reverse("academia360:signup"), {"email": "new@che.example"})
    assert len(dj_mail.outbox) == 1


def test_a_made_up_address_per_try_cannot_flood_mail_to_strangers(client, world):
    """Security sweep 2026-12-25: the per-visitor cap read the first
    X-Forwarded-For entry, which the visitor writes, so a new made-up address
    per post sent the site's mail to any number of strangers. A site-wide
    cap holds whatever the header says (mistake 136, PM-160)."""
    from academia360 import accounts
    for i in range(accounts.SITE_MAILS_PER_HOUR + 20):
        client.post(reverse("academia360:signup"), {"email": f"stranger{i}@else.example"},
                    HTTP_X_FORWARDED_FOR=f"10.9.{i // 250}.{i % 250}")
    assert len(dj_mail.outbox) == accounts.SITE_MAILS_PER_HOUR


def test_signed_in_signup_goes_to_join(client, world):
    client.force_login(world)
    r = client.get(reverse("academia360:signup"))
    assert r.status_code == 302 and r["Location"] == reverse("academia360:join")


# ---------------------------------------------------------------- forgotten password

def test_forgot_mails_a_link_that_sets_a_new_password_once(client, world):
    r = client.post(reverse("academia360:password_forgot"), {"email": "MEMBER@che.example"})
    assert r.status_code == 200 and "a360-forgot-sent" in r.content.decode()
    assert len(dj_mail.outbox) == 1 and dj_mail.outbox[0].to == ["member@che.example"]
    link = _link(dj_mail.outbox[0])
    assert client.get(link).status_code == 200
    r = client.post(link, {"password": NEW, "password2": NEW})
    assert r.status_code == 302 and r["Location"] == reverse("academia360:me")
    world.refresh_from_db()
    assert world.check_password(NEW)
    client.logout()
    # the link died with the old password
    assert client.get(link).status_code == 410


def test_forgot_for_an_unknown_address_says_the_same_and_sends_nothing(client, world):
    r = client.post(reverse("academia360:password_forgot"), {"email": "nobody@che.example"})
    assert r.status_code == 200 and "a360-forgot-sent" in r.content.decode()
    assert not dj_mail.outbox


def test_reset_link_cannot_be_forged(client, world):
    assert client.get(reverse("academia360:password_reset", args=["MQ", "bad-token"])).status_code == 410
    assert client.get(reverse("academia360:password_reset", args=["zzz", "bad-token"])).status_code == 410


def test_a_google_account_can_get_a_password_too(client, world):
    g = User.objects.create_user("g@che.example", "g@che.example")
    g.set_unusable_password()
    g.save()
    client.post(reverse("academia360:password_forgot"), {"email": "g@che.example"})
    link = _link(dj_mail.outbox[0])
    client.post(link, {"password": NEW, "password2": NEW})
    g.refresh_from_db()
    assert g.check_password(NEW)
