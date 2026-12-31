"""Security sweep 2026-12-31: a leader's yes about a graduate, rewritten by PATCH.

`GraduateAttendanceViewSet` checked on create that the meeting is one of the
leader's own network (or one for everybody), and `GraduateCourseApprovalViewSet`
checked that the approved הדרכה is one the graduate finished. Neither check was
repeated on update (mistake 143: the create checks never repeated on update).
"""

import pytest
from django.utils import timezone

from tests.test_spr_m_84 import _graduate, world  # noqa: F401
from tests.test_spr_m_88 import finished, meeting  # noqa: F401


@pytest.fixture
def foreign_meeting(db):
    from matazim.models import GraduateMeeting, Institution

    there = Institution.objects.create(name="רשת אחרת")
    return GraduateMeeting.objects.create(institution=there, number=7, title="מפגש של רשת אחרת")


def test_a_patch_cannot_move_a_confirmation_to_another_networks_meeting(
    client, world, meeting, foreign_meeting  # noqa: F811
):
    from matazim.models import GraduateAttendance

    row = GraduateAttendance.objects.create(
        meeting=meeting, graduate=_graduate(world), confirmed_by=world["leader"].user
    )
    client.force_login(world["leader"].user)
    resp = client.patch(
        f"/matazim/api/graduate-attendance/{row.pk}/",
        {"meeting": foreign_meeting.pk},
        content_type="application/json",
    )
    assert resp.status_code == 403
    row.refresh_from_db()
    assert row.meeting_id == meeting.pk


def test_a_patch_can_still_move_a_confirmation_to_an_own_meeting(client, world, meeting):  # noqa: F811
    from matazim.models import GraduateAttendance, GraduateMeeting

    row = GraduateAttendance.objects.create(
        meeting=meeting, graduate=_graduate(world), confirmed_by=world["leader"].user
    )
    second = GraduateMeeting.objects.create(institution=world["inst"], number=2, title="מפגש 2")
    client.force_login(world["leader"].user)
    resp = client.patch(
        f"/matazim/api/graduate-attendance/{row.pk}/",
        {"meeting": second.pk},
        content_type="application/json",
    )
    assert resp.status_code == 200
    row.refresh_from_db()
    assert row.meeting_id == second.pk


def test_a_patch_cannot_turn_an_approval_into_one_for_an_unfinished_course(
    client, world, finished  # noqa: F811
):
    from matazim.content import REQUIRED_COURSE_SLUGS
    from matazim.models import GraduateCourseApproval

    graduate = _graduate(world)
    row = GraduateCourseApproval.objects.create(
        graduate=graduate, course_slug=REQUIRED_COURSE_SLUGS[0],
        approved_by=world["leader"].user, approved_at=timezone.now(),
    )
    client.force_login(world["leader"].user)
    resp = client.patch(
        f"/matazim/api/graduate-course-approvals/{row.pk}/",
        {"course_slug": REQUIRED_COURSE_SLUGS[1]},
        content_type="application/json",
    )
    assert resp.status_code == 403
    row.refresh_from_db()
    assert row.course_slug == REQUIRED_COURSE_SLUGS[0]
