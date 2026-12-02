"""SPR-M.93 - a graduate follows a group of grade 9 students (REQ-M.233).

Naomi, 2026-11-30: "צור בבקשה לתלמידי כיתה י' את היכולת לראות את התקדמות התלמידים
וכך לעזור למובילים במעקב". Avi, 2026-12-02: only the grade 9 students who joined
the graduate's group, by invitation or by a request; the one joining is told
plainly that only the graduate sees their data; the year path and the הדרכות, no
files, no test, no contact details; messages; a teacher's say in the group.
"""

import pytest
from django.core import mail
from django.utils import timezone

from tests.test_spr_m_84 import _graduate, _section, _signed_in, _user, phone, world  # noqa: F401

PRIVACY = "רק הבוגר/ת שמוביל/ה את הקבוצה רואה את הנתונים שלך"


def _kid(world, name, display, school=None, leader=None, passed=True):  # noqa: F811
    from matazim.models import MemberProfile, Student

    user = _user(name, display)
    MemberProfile.objects.update_or_create(user=user, defaults={
        "birth_year": 1990, "welcome_accepted_at": timezone.now(),
        "school": school or world["school"],
        "entrance_test_passed_at": timezone.now() if passed else None,
    })
    if passed:
        Student.objects.create(user=user, leader=leader or world["leader"], status=Student.IN_TRAINING)
    return user


@pytest.fixture
def grad(world):  # noqa: F811
    return _graduate(world)


def _join_by_link(client, grad, kid):
    from matazim import access

    group = access.mentor_group_of(grad.user)
    client.force_login(kid)
    return client.post(f"/matazim/graduates/group-link/{group.code}/")


# ------------------------------------------------------------ the graduate's square


def test_the_space_has_a_square_for_the_group(client, world, grad):  # noqa: F811
    client.force_login(grad.user)
    html = client.get("/matazim/graduates/").content.decode()
    tile = _section(html, "mzGradGroup")
    assert "הקבוצה שלי" in tile and 'href="/matazim/graduates/group/"' in tile


def test_the_group_page_shows_the_invitation_link_and_what_joiners_are_told(client, world, grad):  # noqa: F811
    from matazim.models import MentorGroup

    client.force_login(grad.user)
    html = client.get("/matazim/graduates/group/").content.decode()
    group = MentorGroup.objects.get(graduate=grad)
    assert f"/matazim/graduates/group-link/{group.code}/" in _section(html, "mzMentorInvite")
    assert PRIVACY in html
    client.get("/matazim/graduates/group/")
    assert MentorGroup.objects.filter(graduate=grad).count() == 1


def test_a_graduate_waiting_for_their_leader_has_no_group(client, world):  # noqa: F811
    from matazim.models import MentorGroup

    g = _graduate(world, approved=False)
    client.force_login(g.user)
    assert client.get("/matazim/graduates/group/").status_code == 302
    assert not MentorGroup.objects.exists()


def test_a_new_link_closes_the_old_one(client, world, grad):  # noqa: F811
    from matazim import access

    old = access.mentor_group_of(grad.user).code
    client.force_login(grad.user)
    client.post("/matazim/graduates/group/", {"do": "new_code"})
    assert access.mentor_group_of(grad.user).code != old
    assert client.get(f"/matazim/graduates/group-link/{old}/").status_code == 404


# ------------------------------------------------------------ joining by invitation


def test_the_invitation_names_the_graduate_and_says_who_sees_what(client, world, grad):  # noqa: F811
    from matazim import access

    kid = _kid(world, "kid1", "נועה")
    code = access.mentor_group_of(grad.user).code
    client.force_login(kid)
    html = client.get(f"/matazim/graduates/group-link/{code}/").content.decode()
    assert "דנה כהן" in html and PRIVACY in html
    assert "שאר חברי הקבוצה לא רואים את הנתונים שלך" in html
    assert "לא רואה את הקבצים שהגשת, את מבחן הכניסה או את פרטי הקשר שלך" in html
    assert "מצטרפים לקבוצה" in html


def test_joining_by_link_puts_the_student_in_the_group_and_tells_the_graduate(client, world, grad):  # noqa: F811
    from matazim.models import MentorMembership, Notification

    kid = _kid(world, "kid2", "נועה")
    resp = _join_by_link(client, grad, kid)
    assert resp.status_code == 302 and resp["Location"].endswith("/matazim/my-graduate/")
    row = MentorMembership.objects.get(student__user=kid)
    assert row.is_active and row.via == MentorMembership.INVITE
    assert Notification.objects.filter(user=grad.user, kind=Notification.MENTOR_JOINED).exists()
    html = client.get("/matazim/my-graduate/").content.decode()
    assert "דנה כהן" in _section(html, "mzMyGraduateGroup")


def test_a_student_before_the_test_is_told_why_and_cannot_join(client, world, grad):  # noqa: F811
    from matazim import access
    from matazim.models import MentorMembership

    kid = _kid(world, "kid3", "יואב", passed=False)
    code = access.mentor_group_of(grad.user).code
    client.force_login(kid)
    html = client.get(f"/matazim/graduates/group-link/{code}/").content.decode()
    assert 'id="mzMentorLinkWhy"' in html and "מצטרפים לקבוצה" not in html
    assert client.post(f"/matazim/graduates/group-link/{code}/").status_code == 403
    assert not MentorMembership.objects.exists()


def test_one_group_at_a_time(client, world, grad):  # noqa: F811
    from matazim import access
    from matazim.models import Graduate, MentorMembership

    kid = _kid(world, "kid4", "נועה")
    _join_by_link(client, grad, kid)
    other = Graduate.objects.create(
        user=_user("grad2", "עומר"), full_name="עומר לוי", school=world["school"], leader=world["leader"],
        guardian_name="x", guardian_email="x@example.com", guardian_signature="x",
        guardian_signed_at=timezone.now(), approved_at=timezone.now(),
    )
    code = access.mentor_group_of(other.user).code
    client.force_login(kid)
    assert 'id="mzMentorLinkOther"' in client.get(f"/matazim/graduates/group-link/{code}/").content.decode()
    assert client.post(f"/matazim/graduates/group-link/{code}/").status_code == 403
    assert MentorMembership.objects.get(student__user=kid).group.graduate == grad


# ------------------------------------------------------------ joining by request


def test_a_student_asks_and_the_graduate_accepts(client, world, grad):  # noqa: F811
    from matazim.models import MentorMembership, Notification

    kid = _kid(world, "kid5", "נועה")
    client.force_login(kid)
    html = client.get("/matazim/my-graduate/").content.decode()
    join = _section(html, "mzMyGraduateJoin")
    assert PRIVACY in join and "דנה כהן" in join
    client.post("/matazim/my-graduate/", {"do": "request", "graduate": grad.pk})
    row = MentorMembership.objects.get(student__user=kid)
    assert row.status == MentorMembership.REQUESTED
    assert Notification.objects.filter(user=grad.user, kind=Notification.MENTOR_REQUEST).exists()
    assert 'id="mzMyGraduateWaiting"' in client.get("/matazim/my-graduate/").content.decode()

    client.force_login(grad.user)
    assert "נועה" in _section(client.get("/matazim/graduates/group/").content.decode(), "mzMentorRequests")
    client.post("/matazim/graduates/group/", {"do": "accept", "id": row.pk})
    row.refresh_from_db()
    assert row.is_active and row.accepted_at
    assert Notification.objects.filter(user=kid, kind=Notification.MENTOR_JOINED).exists()


def test_the_list_offers_only_graduates_of_the_students_school(client, world, grad):  # noqa: F811
    kid = _kid(world, "kid6", "נועה", school=world["other_school"])
    client.force_login(kid)
    html = client.get("/matazim/my-graduate/").content.decode()
    assert "דנה כהן" not in html
    client.post("/matazim/my-graduate/", {"do": "request", "graduate": grad.pk})
    from matazim.models import MentorMembership

    assert not MentorMembership.objects.exists()


def test_a_request_is_not_a_view(client, world, grad):  # noqa: F811
    """Until the graduate accepts, the student is not theirs to see."""
    from matazim.models import Student

    kid = _kid(world, "kid7", "נועה")
    client.force_login(kid)
    client.post("/matazim/my-graduate/", {"do": "request", "graduate": grad.pk})
    student = Student.objects.get(user=kid)
    client.force_login(grad.user)
    assert client.get(f"/matazim/graduates/group/{student.pk}/").status_code == 404


# ------------------------------------------------------------ what the graduate sees


def test_the_graduate_sees_the_path_and_courses_and_nothing_private(client, world, grad):  # noqa: F811
    from matazim.models import Student

    kid = _kid(world, "kid8", "נועה")
    _join_by_link(client, grad, kid)
    student = Student.objects.get(user=kid)
    client.force_login(grad.user)
    html = client.get(f"/matazim/graduates/group/{student.pk}/").content.decode()
    assert "נועה" in html
    assert 'id="mzMentorPath"' in html and "המסלול השנתי" in html
    assert 'id="mzMentorCourses"' in html
    assert kid.email not in html
    assert "מבחן הכניסה" not in _section(html, "mzMentorCourses")
    assert "/matazim/my-path/" not in _section(html, "mzMentorPath")


def test_a_student_outside_the_group_is_not_found(client, world, grad):  # noqa: F811
    from matazim.models import Student

    outsider = _kid(world, "kid9", "יואב")
    client.force_login(grad.user)
    student = Student.objects.get(user=outsider)
    assert client.get(f"/matazim/graduates/group/{student.pk}/").status_code == 404
    # and the leader's pages stay closed to the graduate
    assert client.get(f"/matazim/leader/students/{student.pk}/").status_code in (403, 404)


def test_members_do_not_see_each_other(client, world, grad):  # noqa: F811
    a = _kid(world, "kida", "אורי")
    b = _kid(world, "kidb", "מיכל")
    _join_by_link(client, grad, a)
    _join_by_link(client, grad, b)
    client.force_login(a)
    html = client.get("/matazim/my-graduate/").content.decode()
    assert "מיכל" not in html
    rows = client.get("/matazim/api/mentor-memberships/").json()
    rows = rows.get("results", rows) if isinstance(rows, dict) else rows
    assert len(rows) == 1


# ------------------------------------------------------------ messages and attendance


def test_a_message_to_the_group_reaches_each_member_and_the_mail_is_only_a_pointer(client, world, grad):  # noqa: F811
    from matazim.models import MentorMessage, Notification

    a = _kid(world, "kidc", "אורי")
    b = _kid(world, "kidd", "מיכל")
    _join_by_link(client, grad, a)
    _join_by_link(client, grad, b)
    mail.outbox.clear()
    client.force_login(grad.user)
    client.post("/matazim/graduates/group/", {"do": "message", "to": "", "text": "נפגשים ביום שלישי בספרייה"})
    assert MentorMessage.objects.filter(student__isnull=True).count() == 1
    assert Notification.objects.filter(kind=Notification.MENTOR_MESSAGE).count() == 2
    assert mail.outbox and all("ספרייה" not in m.body for m in mail.outbox)
    client.force_login(a)
    assert "נפגשים ביום שלישי בספרייה" in client.get("/matazim/my-graduate/").content.decode()


def test_a_personal_message_is_seen_only_by_its_student(client, world, grad):  # noqa: F811
    from matazim.models import Student

    a = _kid(world, "kide", "אורי")
    b = _kid(world, "kidf", "מיכל")
    _join_by_link(client, grad, a)
    _join_by_link(client, grad, b)
    client.force_login(grad.user)
    client.post("/matazim/graduates/group/", {"do": "message", "to": Student.objects.get(user=a).pk,
                                              "text": "כל הכבוד על סקראץ'"})
    client.force_login(a)
    assert "כל הכבוד על סקראץ" in client.get("/matazim/my-graduate/").content.decode()
    client.force_login(b)
    assert "כל הכבוד על סקראץ" not in client.get("/matazim/my-graduate/").content.decode()


def test_no_message_to_someone_outside_the_group(client, world, grad):  # noqa: F811
    from matazim.models import MentorMessage, Student

    _join_by_link(client, grad, _kid(world, "kidg", "אורי"))
    outsider = _kid(world, "kidh", "יואב")
    client.force_login(grad.user)
    html = client.post("/matazim/graduates/group/", {"do": "message", "to": Student.objects.get(user=outsider).pk,
                                                     "text": "שלום"}).content.decode()
    assert "רק למי שבקבוצה" in html
    assert not MentorMessage.objects.exists()


def test_the_graduate_records_a_meeting_and_who_was_there(client, world, grad):  # noqa: F811
    from matazim.models import MentorSession, Student

    a = _kid(world, "kidi", "אורי")
    _join_by_link(client, grad, a)
    outsider = _kid(world, "kidj", "יואב")
    client.force_login(grad.user)
    today = timezone.localdate().isoformat()
    client.post("/matazim/graduates/group/", {
        "do": "add_session", "on": today, "topic": "מפגש פתיחה",
        "present": [Student.objects.get(user=a).pk, Student.objects.get(user=outsider).pk],
    })
    session = MentorSession.objects.get()
    assert list(session.present.values_list("user", flat=True)) == [a.pk]
    client.force_login(a)
    assert "מפגש פתיחה" in _section(client.get("/matazim/my-graduate/").content.decode(), "mzMyGraduateSessions")


def test_a_meeting_in_the_future_is_refused(client, world, grad):  # noqa: F811
    from matazim.models import MentorSession

    _join_by_link(client, grad, _kid(world, "kidk", "אורי"))
    client.force_login(grad.user)
    later = (timezone.localdate() + timezone.timedelta(days=3)).isoformat()
    client.post("/matazim/graduates/group/", {"do": "add_session", "on": later, "topic": "x"})
    assert not MentorSession.objects.exists()


def test_removing_and_leaving_ask_first_and_work(client, world, grad):  # noqa: F811
    from matazim.models import MentorMembership

    a = _kid(world, "kidl", "אורי")
    b = _kid(world, "kidm", "מיכל")
    _join_by_link(client, grad, a)
    _join_by_link(client, grad, b)
    client.force_login(grad.user)
    html = client.get("/matazim/graduates/group/").content.decode()
    assert "data-mz-confirm" in _section(html, "mzMentorMembers")
    client.post("/matazim/graduates/group/", {"do": "remove", "id": MentorMembership.objects.get(student__user=a).pk})
    assert not MentorMembership.objects.filter(student__user=a).exists()
    client.force_login(b)
    assert "data-mz-confirm" in _section(client.get("/matazim/my-graduate/").content.decode(), "mzMyGraduateGroup")
    client.post("/matazim/my-graduate/", {"do": "leave"})
    assert not MentorMembership.objects.exists()


def test_another_graduate_cannot_touch_my_group(client, world, grad):  # noqa: F811
    from matazim.models import Graduate, MentorMembership

    _join_by_link(client, grad, _kid(world, "kidn", "אורי"))
    row = MentorMembership.objects.get()
    other = Graduate.objects.create(
        user=_user("grad3", "עומר"), full_name="עומר לוי", school=world["school"], leader=world["leader"],
        guardian_name="x", guardian_email="x@example.com", guardian_signature="x",
        guardian_signed_at=timezone.now(), approved_at=timezone.now(),
    )
    client.force_login(other.user)
    assert client.post("/matazim/graduates/group/", {"do": "remove", "id": row.pk}).status_code == 404
    assert MentorMembership.objects.filter(pk=row.pk).exists()


# ------------------------------------------------------------ the leader and the student's path


def test_the_leader_and_the_student_see_which_graduate_follows(client, world, grad):  # noqa: F811
    from matazim.models import Student

    kid = _kid(world, "kido", "נועה")
    _join_by_link(client, grad, kid)
    client.force_login(world["leader"].user)
    student = Student.objects.get(user=kid)
    html = client.get(f"/matazim/leader/students/{student.pk}/").content.decode()
    assert "דנה כהן" in html[html.index('id="mzStudentMentor"'):][:300]
    client.force_login(kid)
    path = client.get("/matazim/my-path/").content.decode()
    assert "דנה כהן" in _section(path, "mzPathMentor")


def test_the_team_previews_the_group_page_and_saves_nothing(client, world):  # noqa: F811
    from matazim.models import MentorGroup

    client.force_login(world["pm"])
    resp = client.get("/matazim/graduates/group/")
    assert resp.status_code == 200 and 'id="mzGradPreviewBar"' in resp.content.decode()
    assert client.post("/matazim/graduates/group/", {"do": "new_code"}).status_code == 403
    assert not MentorGroup.objects.exists()


# ------------------------------------------------------------ the API (Rule 6)


def test_the_api_request_accept_and_message(client, world, grad):  # noqa: F811
    from matazim import access
    from matazim.models import MentorMembership, Student

    group = access.mentor_group_of(grad.user)
    kid = _kid(world, "kidp", "נועה")
    other = _kid(world, "kidq", "יואב")
    client.force_login(kid)
    resp = client.post("/matazim/api/mentor-memberships/", {"group": group.pk}, content_type="application/json")
    assert resp.status_code == 201
    row = MentorMembership.objects.get()
    assert row.status == MentorMembership.REQUESTED
    assert client.post(f"/matazim/api/mentor-memberships/{row.pk}/accept/").status_code == 403

    client.force_login(grad.user)
    assert client.post(f"/matazim/api/mentor-memberships/{row.pk}/accept/").status_code == 200
    row.refresh_from_db()
    assert row.is_active
    out = Student.objects.get(user=other).pk
    assert client.post("/matazim/api/mentor-messages/", {"student": out, "text": "x"},
                       content_type="application/json").status_code == 403
    assert client.post("/matazim/api/mentor-messages/", {"student": row.student_id, "text": "שלום"},
                       content_type="application/json").status_code == 201

    client.force_login(other)
    listed = client.get("/matazim/api/mentor-messages/").json()
    listed = listed.get("results", listed) if isinstance(listed, dict) else listed
    assert listed == []


# ------------------------------------------------------------ on a phone


def test_on_a_phone_a_student_opens_the_invitation_and_joins(phone, live_server, transactional_db):  # noqa: F811
    """Rule 27 and Rule 52: the new door, at 360px, start to finish."""
    from matazim import access
    from matazim.models import (
        Graduate,
        Institution,
        Leader,
        MemberProfile,
        MentorMembership,
        School,
        Student,
    )

    inst = Institution.objects.create(name="רשת עתיד")
    school = School.objects.create(name="אורט ראמה")
    lead = Leader.objects.create(user=_user("lead93", "רונית"), institution=inst, approved_at=timezone.now())
    g = Graduate.objects.create(
        user=_user("grad93", "דנה"), full_name="דנה כהן", school=school, leader=lead,
        guardian_name="x", guardian_email="x@example.com", guardian_signature="x",
        guardian_signed_at=timezone.now(), approved_at=timezone.now(),
    )
    kid = _user("kid93", "נועה")
    MemberProfile.objects.update_or_create(user=kid, defaults={
        "birth_year": 1990, "welcome_accepted_at": timezone.now(), "school": school,
        "entrance_test_passed_at": timezone.now(),
    })
    Student.objects.create(user=kid, leader=lead, status=Student.IN_TRAINING)
    code = access.mentor_group_of(g.user).code

    _signed_in(phone, live_server, kid)
    page = phone.new_page()
    page.goto(f"{live_server.url}/matazim/graduates/group-link/{code}/", wait_until="domcontentloaded")
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    assert PRIVACY in page.inner_text("#mzMentorLinkPrivacy")
    page.click("#mzMentorLinkJoin button")
    page.wait_for_url("**/matazim/my-graduate/")
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    assert MentorMembership.objects.get(student__user=kid).is_active

    # The graduate's pages, with someone in the group, at the same width.
    wide_js = """() => [...document.querySelectorAll('main *')].filter(
        el => el.getBoundingClientRect().right > document.documentElement.clientWidth + 1).length"""
    _signed_in(phone, live_server, g.user)
    student = Student.objects.get(user=kid)
    for url in ("/matazim/graduates/group/", f"/matazim/graduates/group/{student.pk}/"):
        page.goto(live_server.url + url, wait_until="domcontentloaded")
        assert page.evaluate(wide_js) == 0, f"{url} is wider than a 360px phone"
