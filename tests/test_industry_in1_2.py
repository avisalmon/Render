"""IN-1.2: the app's skeleton (spec 1.6, data model section 1).

One door for everyone who is not approved: signed in or not, a person sees
only the page that says what this is and lets them ask to come in. The
admin approves or declines; an approved member gets in. The PC's agent
token acts as the admin inside /industry/ only. The API is closed to
strangers and read-only to readers.
"""
import pytest
from django.contrib.auth.models import User
from django.core import mail as dj_mail
from django.urls import reverse

from industry.models import AccessRequest, ChangeLog, DomainScope, Member

pytestmark = pytest.mark.django_db
PW = "industry-77-pw"
TOKEN = "t-industry-agent-0123456789"


@pytest.fixture(autouse=True)
def quiet(settings):
    settings.INDUSTRY_AGENT_TOKEN = ""
    settings.INDUSTRY_AGENT_USER = ""


@pytest.fixture
def people(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", PW, is_superuser=True, is_staff=True)
    arnon = User.objects.create_user("arnon@example.com", "arnon@example.com", PW)
    dana = User.objects.create_user("dana@example.com", "dana@example.com", PW)
    return {"avi": avi, "arnon": arnon, "dana": dana}


def _in(client, user):
    client.force_login(user)
    return client


# ---------------------------------------------------------------- the door

def test_anonymous_sees_only_the_door(client):
    r = client.get("/industry/")
    assert r.status_code == 200
    html = r.content.decode()
    assert 'data-door="industry"' in html
    assert 'href="/accounts/google/login/?process=login&amp;next=/industry/"' in html


def test_signed_in_stranger_sees_the_door_with_the_request_form(client, people):
    r = _in(client, people["dana"]).get("/industry/")
    html = r.content.decode()
    assert 'data-door="industry"' in html
    assert 'name="reason"' in html


def test_every_inner_page_is_the_door_for_a_stranger(client, people):
    _in(client, people["dana"])
    for url in ["/industry/requests/"]:
        r = client.get(url)
        assert r.status_code == 403
        assert 'data-door="industry"' in r.content.decode()


def test_asking_creates_one_pending_request_and_mails_the_admin(client, people):
    _in(client, people["dana"])
    r = client.post("/industry/ask/", {"reason": "אני מתכננת תוכניות לימודים"})
    assert r.status_code == 302
    req = AccessRequest.objects.get(user=people["dana"])
    assert req.status == AccessRequest.PENDING
    assert req.reason == "אני מתכננת תוכניות לימודים"
    assert [m.to for m in dj_mail.outbox] == [["avi@example.com"]]
    assert req.mailed is True
    client.post("/industry/ask/", {"reason": "again"})
    assert AccessRequest.objects.filter(user=people["dana"]).count() == 1
    html = client.get("/industry/").content.decode()
    assert 'data-request-state="pending"' in html


def test_reason_is_plain_text(client, people):
    _in(client, people["dana"]).post("/industry/ask/", {"reason": "<script>x</script>שלום"})
    # a script is dropped whole, its text too
    assert AccessRequest.objects.get().reason == "שלום"


def test_anonymous_cannot_ask(client):
    r = client.post("/industry/ask/", {"reason": "x"})
    assert r.status_code == 302 and "/industry/login/" in r["Location"]
    assert AccessRequest.objects.count() == 0


# ---------------------------------------------------------------- approval

def test_admin_sees_requests_and_approves(client, people):
    AccessRequest.objects.create(user=people["arnon"], reason="committee")
    _in(client, people["avi"])
    html = client.get("/industry/requests/").content.decode()
    assert 'data-request="arnon@example.com"' in html
    req = AccessRequest.objects.get()
    r = client.post(f"/industry/requests/{req.pk}/answer/", {"answer": "approve", "level": "reader"})
    assert r.status_code == 302
    req.refresh_from_db()
    assert req.status == AccessRequest.APPROVED and req.answered_by == people["avi"]
    m = Member.objects.get(user=people["arnon"])
    assert m.level == Member.READER and m.active and m.approved_by == people["avi"]
    assert ChangeLog.objects.filter(model="Member", row=str(m.pk)).exists()
    # the approved person is in
    client.logout()
    home = _in(client, people["arnon"]).get("/industry/").content.decode()
    assert 'data-door="industry"' not in home
    assert 'data-home="industry"' in home


def test_decline_keeps_them_out(client, people):
    req = AccessRequest.objects.create(user=people["dana"], reason="x")
    _in(client, people["avi"]).post(f"/industry/requests/{req.pk}/answer/", {"answer": "decline"})
    req.refresh_from_db()
    assert req.status == AccessRequest.DECLINED
    assert not Member.objects.filter(user=people["dana"]).exists()
    client.logout()
    assert 'data-door="industry"' in _in(client, people["dana"]).get("/industry/").content.decode()


def test_a_reader_cannot_answer_requests(client, people):
    Member.objects.create(user=people["arnon"], level=Member.READER)
    req = AccessRequest.objects.create(user=people["dana"], reason="x")
    r = _in(client, people["arnon"]).post(f"/industry/requests/{req.pk}/answer/", {"answer": "approve"})
    assert r.status_code == 403
    assert AccessRequest.objects.get().status == AccessRequest.PENDING


def test_superuser_is_admin_by_named_exception(people):
    from industry import access
    assert access.is_admin(people["avi"])
    assert not access.is_admin(people["dana"])


def test_inactive_member_is_out(client, people):
    Member.objects.create(user=people["arnon"], level=Member.READER, active=False)
    assert 'data-door="industry"' in _in(client, people["arnon"]).get("/industry/").content.decode()


# ---------------------------------------------------------------- the API

def test_api_closed_to_strangers_and_anonymous(client, people):
    assert client.get("/industry/api/members/").status_code in (401, 403)
    assert _in(client, people["dana"]).get("/industry/api/members/").status_code == 403


def test_api_readable_by_reader_not_writable(client, people):
    Member.objects.create(user=people["arnon"], level=Member.READER)
    _in(client, people["arnon"])
    assert client.get("/industry/api/members/").status_code == 200
    r = client.post("/industry/api/scopes/", {"member": 1}, content_type="application/json")
    assert r.status_code == 403


def test_admin_full_crud_on_scopes(client, people):
    m = Member.objects.create(user=people["arnon"], level=Member.DOMAIN_EXPERT)
    _in(client, people["avi"])
    r = client.post("/industry/api/scopes/", {"member": m.pk, "note": "תחבורה"}, content_type="application/json")
    assert r.status_code == 201, r.content
    pk = r.json()["id"]
    assert client.patch(f"/industry/api/scopes/{pk}/", {"note": "תשתיות"}, content_type="application/json").status_code == 200
    assert DomainScope.objects.get(pk=pk).note == "תשתיות"
    assert client.delete(f"/industry/api/scopes/{pk}/").status_code == 204
    assert ChangeLog.objects.filter(model="DomainScope").count() >= 3


# ---------------------------------------------------------------- the agent

def test_agent_token_closed_when_unset(client, people):
    r = client.get("/industry/api/members/", HTTP_AUTHORIZATION="Bearer ")
    assert r.status_code in (401, 403)
    r = client.get("/industry/api/members/", HTTP_AUTHORIZATION="Bearer anything")
    assert r.status_code == 401


def test_agent_token_acts_as_admin_inside_the_app(client, people, settings):
    settings.INDUSTRY_AGENT_TOKEN = TOKEN
    assert client.get("/industry/api/members/", HTTP_AUTHORIZATION="Bearer wrong").status_code == 401
    r = client.get("/industry/api/members/", HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    assert r.status_code == 200
    m = Member.objects.create(user=people["arnon"], level=Member.DOMAIN_EXPERT)
    r = client.post("/industry/api/scopes/", {"member": m.pk}, content_type="application/json",
                    HTTP_X_INDUSTRY_TOKEN=TOKEN)
    assert r.status_code == 201
    log = ChangeLog.objects.filter(model="DomainScope").latest("at")
    assert log.actor_kind == ChangeLog.AGENT


def test_agent_ping_says_who_it_is(client, people, settings):
    settings.INDUSTRY_AGENT_TOKEN = TOKEN
    r = client.get("/industry/api/ping/", HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    assert r.status_code == 200 and r.json()["agent"] is True


# ---------------------------------------------------------------- the frame

def test_own_frame_hebrew_rtl_no_link_out(client, people):
    html = _in(client, people["avi"]).get("/industry/").content.decode()
    assert '<html lang="he" dir="rtl"' in html
    assert 'data-frame="industry"' in html
    assert 'href="/"' not in html and "/babook/" not in html


def test_own_404(client):
    r = client.get("/industry/no-such-page/")
    assert r.status_code == 404
    assert 'data-frame="industry"' in r.content.decode()


def test_login_page_google_first(client):
    html = client.get("/industry/login/?next=/industry/").content.decode()
    g = html.index("/accounts/google/login/")
    d = html.index("<details")
    assert g < d
    assert html.index('type="password"') > d
