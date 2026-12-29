"""Security sweep, 2026-12-29: the task on the path is approved by the leader
approving the task's own hand-in (SPR-M.108, REQ-M.249). A student must not
turn work the leader approved for something else into the task afterwards by
writing `task_key` through the API."""

import pytest
from django.utils import timezone

from tests.test_spr_m_90 import world  # noqa: F401  (fixture)

TASK = "tinkercad_task"


@pytest.fixture(autouse=True)
def _through_the_entrance(world):
    from matazim.views import member_profile

    profile = member_profile(world["kid"])
    profile.entrance_test_passed_at = timezone.now()
    profile.save()


def _approved_ordinary_work(world):
    from matazim.models import Submission

    return Submission.objects.create(
        student=world["student"], leader=world["leader"], title="משחק מבוך",
        link="https://scratch.mit.edu/projects/1", status=Submission.APPROVED,
        decided_by=world["leader"].user, decided_at=timezone.now(),
    )


def test_a_student_cannot_relabel_approved_work_as_the_task(client, world):
    from matazim import track
    from matazim.models import Submission

    row = _approved_ordinary_work(world)
    client.force_login(world["kid"])
    resp = client.patch(f"/matazim/api/submissions/{row.pk}/", {"task_key": TASK},
                        content_type="application/json")
    assert resp.status_code == 400
    assert Submission.objects.get(pk=row.pk).task_key == ""
    steps = {s["key"]: s for s in track.path_steps(world["kid"], world["student"], {}, [])}
    assert steps[TASK]["status"] != "done"


def test_a_student_cannot_take_the_task_off_a_hand_in_either(client, world):
    from matazim.models import Submission

    row = Submission.objects.create(
        student=world["student"], leader=world["leader"], title="משימת טינקרקאד",
        link="https://www.tinkercad.com/things/x", task_key=TASK,
    )
    client.force_login(world["kid"])
    resp = client.patch(f"/matazim/api/submissions/{row.pk}/", {"task_key": ""},
                        content_type="application/json")
    assert resp.status_code == 400
    assert Submission.objects.get(pk=row.pk).task_key == TASK


def test_editing_other_fields_still_works(client, world):
    from matazim.models import Submission

    row = _approved_ordinary_work(world)
    client.force_login(world["kid"])
    resp = client.patch(f"/matazim/api/submissions/{row.pk}/", {"about": "גרסה עם מכשולים"},
                        content_type="application/json")
    assert resp.status_code == 200
    assert Submission.objects.get(pk=row.pk).about == "גרסה עם מכשולים"
