"""SPR-M.94 - Naomi, 2026-12-03: a leader types their students in by hand.

"אני צריכה אפשרות לכל מוביל להכניס את התלמידים באופן ידני."
"""

import re

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.utils import timezone

PASSWORD = "sprm94-pass-1203"
URL = "/matazim/leader/add-students/"


def _user(name, password=PASSWORD):
    return User.objects.create_user(username=f"{name}@example.com", email=f"{name}@example.com",
                                    password=password)


@pytest.fixture
def leader(db):
    from matazim.models import Institution, Leader

    inst = Institution.objects.order_by("created_at").first() or Institution.objects.create(name="רשת עתיד")
    return Leader.objects.create(user=_user("leader94"), institution=inst, approved_at=timezone.now())


def _add(client, leader, text):
    client.force_login(leader.user)
    return client.post(URL, {"lines": text})


def _link(html):
    return re.search(r"/matazim/first-entry/[^/\"]+/[^/\"]+/", html).group(0)


def test_the_leader_page_offers_the_manual_add(client, leader):
    client.force_login(leader.user)
    html = client.get("/matazim/leader/").content.decode()
    box = html[html.index('id="mzManualAdd"'):]
    assert f'href="{URL}"' in box[:400] and "הוספת תלמידים ידנית" in box[:400]


def test_only_a_leader_reaches_it(client, leader):
    assert client.get(URL).status_code == 302  # signed out: to the login
    client.force_login(_user("kid94x"))
    assert client.get(URL).status_code == 403


def test_a_new_student_gets_an_account_joins_at_once_and_is_mailed(client, leader):
    from matazim.gate import MEMBER, learner_stage
    from matazim.models import MemberProfile, Student

    resp = _add(client, leader, "נועה כהן, Noa94@Example.com")
    html = resp.content.decode()
    assert resp.status_code == 200
    kid = User.objects.get(email="noa94@example.com")
    assert not kid.has_usable_password()
    assert kid.profile.display_name == "נועה כהן"
    student = Student.objects.get(user=kid)
    assert student.leader == leader and student.status == Student.IN_TRAINING
    profile = MemberProfile.objects.get(user=kid)
    assert profile.entrance_test_passed_at is None
    assert profile.entrance_waived_by == leader.user
    assert learner_stage(kid) == MEMBER
    # The leader sees the outcome and the first-entry link; the student got a mail with it.
    results = html[html.index('id="mzAddResults"'):]
    assert 'data-outcome="created"' in results
    link = _link(results)
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["noa94@example.com"]
    assert link in mail.outbox[0].body


def test_the_first_entry_link_sets_a_password_once_and_lets_them_in(client, leader):
    html = _add(client, leader, "יונתן לוי yoni94@example.com").content.decode()
    link = _link(html)
    client.logout()
    page = client.get(link).content.decode()
    assert "yoni94@example.com" in page and 'name="password"' in page
    bad = client.post(link, {"password": "short", "password2": "short"})
    assert "8 תווים" in bad.content.decode()
    resp = client.post(link, {"password": "a-good-pass-94", "password2": "a-good-pass-94"})
    assert resp.status_code == 302
    assert client.get("/matazim/my-path/").status_code == 200
    client.logout()
    # Used: the link is spent, and the ordinary login works.
    again = client.get(link).content.decode()
    assert "כבר לא בתוקף" in again and 'name="password"' not in again
    assert client.post("/matazim/login/", {"email": "yoni94@example.com",
                                           "password": "a-good-pass-94"}).status_code == 302


def test_the_link_never_opens_an_account_that_has_a_password(client, leader):
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    real = _user("real94")
    uid = urlsafe_base64_encode(force_bytes(real.pk))
    token = default_token_generator.make_token(real)
    resp = client.post(f"/matazim/first-entry/{uid}/{token}/",
                       {"password": "hijack-pass-94", "password2": "hijack-pass-94"})
    assert "כבר לא בתוקף" in resp.content.decode()
    real.refresh_from_db()
    assert real.check_password(PASSWORD)


def test_an_existing_account_that_is_nobodys_joins_without_changes(client, leader):
    from matazim.models import Student

    kid = _user("kid94")
    html = _add(client, leader, "שם אחר, kid94@example.com").content.decode()
    assert 'data-outcome="added"' in html
    assert Student.objects.get(user=kid).leader == leader
    kid.refresh_from_db()
    assert kid.check_password(PASSWORD)
    assert len(mail.outbox) == 0 and "/matazim/first-entry/" not in html


def test_another_leaders_student_a_removed_one_and_staff_are_left_alone(client, leader):
    from matazim.models import Leader, Student
    from matazim.removal import remove_student

    other = Leader.objects.create(user=_user("other94"), institution=leader.institution,
                                  approved_at=timezone.now())
    theirs = Student.objects.create(user=_user("theirs94"), leader=other, status=Student.IN_TRAINING)
    gone = Student.objects.create(user=_user("gone94"), leader=leader, status=Student.IN_TRAINING)
    remove_student(gone, by=leader.user)
    html = _add(client, leader, "א, theirs94@example.com\nב, gone94@example.com\nג, other94@example.com\n"
                                "בלי אימייל").content.decode()
    outcomes = re.findall(r'data-outcome="(\w+)"', html)
    assert outcomes == ["other", "removed", "not_student", "bad"]
    theirs.refresh_from_db()
    gone.refresh_from_db()
    assert theirs.leader == other and gone.leader is None and gone.status == Student.REVOKED
    # What was not added stays in the box to fix.
    assert "theirs94@example.com" in html[html.index("<textarea"):]


def test_a_second_time_says_already_and_makes_nothing_new(client, leader):
    from matazim.models import Student

    _add(client, leader, "נועה, again94@example.com")
    html = _add(client, leader, "נועה, again94@example.com").content.decode()
    assert 'data-outcome="already"' in html
    assert User.objects.filter(email="again94@example.com").count() == 1
    assert Student.objects.filter(user__email="again94@example.com").count() == 1


def test_not_entered_list_and_resend(client, leader):
    _add(client, leader, "ממתין, wait94@example.com")
    mail.outbox.clear()
    html = client.get(URL).content.decode()
    box = html[html.index('id="mzNotEntered"'):]
    assert "wait94@example.com" in box and "/matazim/first-entry/" in box
    from matazim.models import Student

    sid = Student.objects.get(user__email="wait94@example.com").pk
    resp = client.post(URL, {"action": "resend", "student": sid})
    assert resp.status_code == 302 and "resent=1" in resp["Location"]
    assert len(mail.outbox) == 1


def test_with_the_consent_gate_on_the_student_waits_instead(client, leader, settings):
    from matazim.models import Student

    settings.MATAZIM_REQUIRE_GUARDIAN_CONSENT = True
    html = _add(client, leader, "קטינה, minor94@example.com").content.decode()
    assert 'data-outcome="waiting"' in html
    student = Student.objects.get(user__email="minor94@example.com")
    assert student.leader is None and student.pending_leader == leader


def test_a_manager_looking_as_the_leader_cannot_add(client, leader):
    from matazim.as_leader import KEY
    from matazim.roles import grant_program_manager

    pm = _user("pm94")
    grant_program_manager(pm, institutions=[leader.institution])
    client.force_login(pm)
    session = client.session
    session[KEY] = leader.pk
    session.save()
    html = client.get(URL).content.decode()
    if 'id="mzAddStudents"' in html:
        assert "זו תצוגה בלבד" in html
    assert client.post(URL, {"lines": "x, x94@example.com"}).status_code == 403
    assert not User.objects.filter(email="x94@example.com").exists()


def test_parse_lines_reads_commas_tabs_and_spaces():
    from matazim.manual_views import parse_lines

    assert parse_lines("נועה כהן, noa@x.com\nיונתן\tyoni@x.com\n\n  dana@x.com דנה  ") == [
        ("נועה כהן", "noa@x.com"), ("יונתן", "yoni@x.com"), ("דנה", "dana@x.com"),
    ]


def test_the_new_words_are_plain():
    from pathlib import Path

    for name in ("add_students.html", "first_entry.html", "_direct_links.html"):
        text = Path(f"templates/matazim/{name}").read_text(encoding="utf-8")
        assert "—" not in text and "מט\"צ" not in text and "קורס" not in text
    text = Path("matazim/manual_views.py").read_text(encoding="utf-8")
    assert "—" not in text and "קורס" not in text
