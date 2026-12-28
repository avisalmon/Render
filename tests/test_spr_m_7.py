"""SPR-M.7 — How anyone becomes anyone.

Before this, nothing in the app could create a `Leader` or a `Student` at all:
the roles existed and Django admin was the only way in. And passing the entrance
test unlocked a door that sent you to a registration form you had already
filled in.

Avi's brief was that the UX is the feature, so these tests are written as the
four journeys rather than as a list of endpoints. What they mostly check is that
nobody ever reaches a dead end and that an invite is never silently dropped,
because that is how a teenager ends up in the program attached to nobody.

Traces: REQ-M.9, M.10, M.16, M.25, M.66, M.72, M.73.
"""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

pytestmark = pytest.mark.sprm7

PASSWORD = "sprm7-pass-6612"


def _one_world():
    """REQ-M.88 — these suites describe a single institution.

    The first `Institution` found is the one every leader here belongs to,
    created on first use if none exists yet. Calling this a second time (to add
    a second manager to the same world) returns the same row rather than making
    a rival one.

    Rewritten 2026-09-14 for SPR-M.40 (the `Institution` row). The original let
    a `Leader` exist with no owner and retroactively claimed it when a program
    manager appeared, a workaround for a nullable FK that no longer exists:
    `Leader.institution` is required now, so a leader is filed in at creation
    and there is nothing left to claim.

    REQ-M.93, added in SPR-M.14: an unapproved `Leader` row is a candidate and
    `leader_of` refuses to return it. These suites predate candidates and mean
    "a leader" when they say so, so anything unapproved is approved here.
    """
    from django.utils import timezone

    from matazim.models import Institution, Leader

    inst = Institution.objects.order_by("created_at").first()
    if inst is None:
        inst = Institution.objects.create(name="עתיד נתניה")
    Leader.objects.filter(approved_at__isnull=True).update(approved_at=timezone.now())
    return inst


def make_user(email, name=""):
    from app.models import UserProfile

    user = User.objects.create_user(username=email, email=email, password=PASSWORD)
    UserProfile.objects.update_or_create(user=user, defaults={"display_name": name or email})
    return user


def make_admin(client, email="chief@example.com"):
    from matazim.models import MemberProfile

    user = make_user(email, "אבי")
    # Joins whichever institution `_one_world()` already has (or makes the
    # first one), rather than `_make_manager`'s always-new institution: this
    # helper can run before or after `make_leader()` in a given test, and the
    # two must end up in the same world either way.
    _one_world().managers.add(user)
    client.force_login(user)
    return user


def make_leader(email="noa@example.com", name="נעה מורה", school="עתיד נתניה"):
    from matazim.models import Leader, StudyClass

    leader = Leader.objects.create(
        user=make_user(email, name),
        institution=_one_world(),
        approved_at=timezone.now(),
    )
    StudyClass.objects.create(leader=leader, name="ט1", school_name=school)
    return leader


def sign_in(client, email="kid@example.com", name="יובל", passed=True):
    from matazim.models import MemberProfile

    user = make_user(email, name)
    MemberProfile.objects.update_or_create(
        user=user,
        defaults={
            "welcome_accepted_at": timezone.now(),
            "entrance_test_passed_at": timezone.now() if passed else None,
            # REQ-M.84, added in SPR-M.10. A ninth-grader cannot join a leader
            # without a parent's consent, so the fixture now builds the person
            # these tests were always about: a fourteen-year-old whose parent
            # has said yes. Consent is tested on its own in test_spr_m_10.
            "birth_year": 2012,
            "guardian_name": "רונית כהן",
            "guardian_email": "parent@example.com",
            "guardian_consent_at": timezone.now(),
        },
    )
    client.force_login(user)
    return user


# ------------------------------------------------- Journey C: the admin


def test_an_admin_can_make_someone_a_leader(client, db):
    """T-F-M.7.2-1: REQ-M.25. The thing an admin exists to do, and there was no screen."""
    from matazim.models import Leader

    make_admin(client)
    teacher = make_user("teacher@example.com", "רונית")

    client.post(
        reverse("matazim:staff_leaders"),
        {"action": "add", "email": "teacher@example.com"},
    )
    leader = Leader.objects.filter(user=teacher).first()
    assert leader is not None
    assert leader.is_active
    assert leader.join_code, "a leader is useless without a link to hand out"

    # Found 2026-09-14 by SPR-M.40's required `institution` FK, which turned a
    # silent gap into a crash: this screen never set `approved_at` either, so a
    # leader "assigned" here (REQ-M.25, "the thing an admin exists to do")
    # stayed a candidate forever. `leader_of()` refuses an unapproved row, so
    # the admin's own action would have produced someone who could never sign
    # in as a leader.
    from matazim.access import leader_of

    assert leader.institution_id is not None, "assigned into nobody's institution"
    assert leader.approved_at is not None, "assigned but left as a candidate forever"
    assert leader_of(teacher) is not None


def test_making_a_leader_is_admin_only(client, db):
    """T-F-M.7.2-2."""
    make_user("outsider@example.com")
    sign_in(client, "member@example.com")

    response = client.post(
        reverse("matazim:staff_leaders"),
        {"action": "add", "email": "outsider@example.com"},
    )
    assert response.status_code in (302, 403)


def test_an_admin_sees_a_leaders_link_and_can_rotate_it(client, db):
    """T-F-M.7.2-3: REQ-M.9. A code that cannot be rotated is a code you cannot recall."""
    make_admin(client)
    leader = make_leader()
    before = leader.join_code

    page = client.get(reverse("matazim:staff_leader", args=[leader.pk])).content.decode()
    assert before in page

    client.post(reverse("matazim:staff_leader", args=[leader.pk]), {"action": "rotate"})
    leader.refresh_from_db()
    assert leader.join_code != before


def test_the_qr_is_a_real_image(client, db):
    """T-F-M.7.3-1: printed on a page and stuck on a wall, so it has to be an image."""
    make_admin(client)
    leader = make_leader()

    response = client.get(reverse("matazim:leader_qr", args=[leader.pk]))
    assert response.status_code == 200
    assert response["Content-Type"] == "image/png"
    assert response.content[:8] == b"\x89PNG\r\n\x1a\n"


# ------------------------------------------------- Journey A: the invite link


def test_the_invite_landing_works_logged_out_and_names_who_is_inviting(client, db):
    """T-F-M.7.3-2: REQ-M.9.

    The link gets pasted into WhatsApp groups, so it meets people with no
    account. A bare login form would tell them nothing about where they landed.
    """
    leader = make_leader(name="נעה מורה", school="עתיד נתניה")

    html = client.get(reverse("matazim:join", args=[leader.join_code])).content.decode()
    assert "נעה מורה" in html
    assert "עתיד נתניה" in html


def test_a_bad_code_does_not_pretend_to_be_an_invite(client, db):
    """T-F-M.7.3-3: a mistyped link should say so, not show an empty invitation."""
    response = client.get(reverse("matazim:join", args=["not-a-real-code"]))
    assert response.status_code == 404


def test_the_invite_survives_the_entrance_test(client, db):
    """T-F-M.7.7-1: REQ-M.72, and the thing most likely to lose a teenager.

    They tap the link before doing the test. If we forget who invited them, they
    come back later and join nobody.
    """
    leader = make_leader(name="נעה מורה")
    sign_in(client, passed=False)

    client.get(reverse("matazim:join", args=[leader.join_code]))

    # The invite is carried, and said out loud, everywhere they are sent next.
    for page in ("matazim:entrance_test", "matazim:home"):
        assert "נעה מורה" in client.get(reverse(page)).content.decode()


def test_joining_by_link_needs_no_confirmation(client, db):
    """T-F-M.7.3-4: REQ-M.9. The leader handed out the link; the choice is theirs."""
    from matazim.models import Student

    leader = make_leader()
    user = sign_in(client, passed=True)

    client.get(reverse("matazim:join", args=[leader.join_code]))
    client.post(reverse("matazim:join", args=[leader.join_code]), {"action": "join"})

    student = Student.objects.get(user=user)
    assert student.leader == leader
    assert student.pending_leader is None


def test_you_cannot_join_before_passing_the_test(client, db):
    """T-F-M.7.7-2, turned round again by REQ-M.192 (Lital, 2026-10-15): the test
    comes first, so an invite in hand waits and attaches nobody before it."""
    from matazim.models import Student

    leader = make_leader()
    user = sign_in(client, passed=False)

    resp = client.post(reverse("matazim:join", args=[leader.join_code]), {"action": "join"})
    assert resp["Location"] == "/matazim/test/?gate=1"
    assert not Student.objects.filter(user=user).exists()


# ------------------------------------------------- Journey B: the open door


def test_the_second_door_leads_to_the_code_box(client, db):
    """T-F-M.7.4-1, REQ-M.166: "I want to be a מטצ" asks for a leader's code."""
    sign_in(client, passed=True)
    html = client.get(reverse("matazim:join_leader")).content.decode()
    assert reverse("matazim:code") in html


def test_applying_creates_the_student_and_asks_a_leader(client, db):
    """T-F-M.7.4-2, T-F-M.7.5-1: REQ-M.16 and REQ-M.10.

    Three questions only. The application is not what assesses anyone, the
    entrance test is, so every extra field is a teenager who does not finish.
    """
    from matazim.models import Student

    leader = make_leader()
    user = sign_in(client, passed=True)

    client.post(
        reverse("matazim:apply"),
        {
            "grade": "ט1",
            "motivation": "אני רוצה לבנות דברים",
            "built_before": "משחק בסקראץ׳",
            "leader": leader.pk,
        },
    )

    student = Student.objects.get(user=user)
    assert student.status == Student.APPLIED
    assert student.pending_leader == leader
    assert student.leader is None, "asking is not being accepted"


def test_an_applicant_is_told_who_they_are_waiting_for(client, db):
    """T-F-M.7.5-2: REQ-M.5a. "Waiting" with no name attached is just silence."""
    leader = make_leader(name="נעה מורה")
    sign_in(client, passed=True)
    client.post(
        reverse("matazim:apply"),
        {"grade": "ט1", "motivation": "כי כן", "built_before": "כלום", "leader": leader.pk},
    )

    html = client.get(reverse("matazim:profile")).content.decode()
    assert "נעה מורה" in html
    assert "ממתין" in html or "אישור" in html


def test_the_application_does_not_wait_for_the_test(client, db):
    """T-F-M.7.4-3, turned round by REQ-M.177."""
    make_leader()
    sign_in(client, passed=False)
    response = client.get(reverse("matazim:apply"))
    assert response.status_code == 200


# ------------------------------------------------- Journey D: the leader


def test_a_leader_lands_on_their_own_page(client, db):
    """T-F-M.7.6-1: REQ-M.73."""
    leader = make_leader()
    client.force_login(leader.user)

    html = client.get(reverse("matazim:leader_home")).content.decode()
    assert leader.join_code in html


def test_a_leader_confirms_someone_who_asked(client, db):
    """T-F-M.7.6-2: REQ-M.10. Without this the open door has no exit."""
    from matazim.models import Student

    leader = make_leader()
    student = Student.objects.create(
        user=make_user("waiting@example.com", "יובל"), pending_leader=leader
    )

    client.force_login(leader.user)
    html = client.get(reverse("matazim:leader_home")).content.decode()
    assert "יובל" in html

    client.post(reverse("matazim:leader_confirm", args=[student.pk]), {"action": "confirm"})
    student.refresh_from_db()
    assert student.leader == leader
    assert student.pending_leader is None


def test_a_leader_cannot_confirm_someone_who_asked_another_leader(client, db):
    """T-F-M.7.6-3: the scoping from SPR-M.6, enforced on a write this time."""
    from matazim.models import Student

    mine = make_leader("mine@example.com")
    theirs = make_leader("theirs@example.com")
    student = Student.objects.create(user=make_user("notyours@example.com"), pending_leader=theirs)

    client.force_login(mine.user)
    response = client.post(
        reverse("matazim:leader_confirm", args=[student.pk]), {"action": "confirm"}
    )

    student.refresh_from_db()
    assert response.status_code in (302, 403, 404)
    assert student.leader is None


# ------------------------------------------------- Doors


def test_the_leader_door_does_not_offer_a_registration_form(client, db):
    """T-F-M.7.8-1: REQ-M.66. A door labelled for one role must not be the other."""
    html = client.get(reverse("matazim:leader_entrance")).content.decode()
    page = html.split("<main")[1].split("</main>")[0]      # the page, not the menu
    assert reverse("matazim:register") not in page
    assert "צוות התוכנית" in html or "מנהלי התוכנית" in html


def test_the_leader_door_sends_an_actual_leader_to_their_page(client, db):
    """T-F-M.7.8-2: the same door, doing the right thing for the right person."""
    leader = make_leader()
    client.force_login(leader.user)

    response = client.get(reverse("matazim:leader_entrance"))
    assert response.status_code == 302
    assert response.url == reverse("matazim:leader_home")


def test_a_leader_can_get_back_to_their_area_from_anywhere(client, db):
    """T-F-M.7.6-4: found by using it.

    The leader page was reachable only through the כניסת מובילים door on the
    home page, which is a strange way to ask someone to return to their own
    desk. Nobody who is not a leader sees the entry.
    """
    leader = make_leader()
    client.force_login(leader.user)
    assert reverse("matazim:leader_home") in client.get(reverse("matazim:home")).content.decode()

    client.logout()
    sign_in(client, "justakid@example.com")
    assert (
        reverse("matazim:leader_home") not in client.get(reverse("matazim:home")).content.decode()
    )


def test_an_admin_reaches_the_leaders_screen_from_the_staff_area(client, db):
    """T-F-M.7.2-4: a screen you have to know the URL for is a screen nobody uses."""
    make_admin(client)
    html = client.get(reverse("matazim:staff_home")).content.decode()
    assert reverse("matazim:staff_leaders") in html


# --- SPR-M.40: the role is Institution.managers, the FKs are `institution` ---

def _make_manager(user):
    """One institution per test manager, so two managers are two worlds."""
    from matazim.models import Institution

    Institution.objects.create(name=f"מוסד {user.pk}").managers.add(user)


def _inst(user):
    from matazim.access import institution_of

    return institution_of(user)


def _is_pm(user):
    from matazim.access import is_program_manager

    return is_program_manager(user)
