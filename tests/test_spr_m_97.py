"""SPR-M.97 - Lital, 2026-12-16 (C59, C61): the leader approves every step of the path.

"חשוב מאוד שכל מוביל יאשר לתלמיד את המסלול ... בכל המסלול שהתווינו לתלמידים המוביל
מחוייב לאשר חשוב שהתלמיד יראה שסיים את המסלול", and with a photo of the leader's view:
"חשוב לתת אופציה למוביל לאשר כל חלק במסלול.. לדוגמא פה יש סימון וי אבל לא נתנו אופציה
למוביל לאשר".
"""

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from tests.test_spr_m_90 import _path, world  # noqa: F401  (fixture)

KEYS = ("scratch", "peak1", "tinkercad", "electives", "good", "electives_march", "practicum", "final")


def _leader_page(client, world):
    client.force_login(world["leader"].user)
    return client.get(f"/matazim/leader/students/{world['student'].pk}/").content.decode()


def _approve(client, world, key, undo=False):
    client.force_login(world["leader"].user)
    return client.post(f"/matazim/leader/students/{world['student'].pk}/",
                       {"action": "unapprove_step" if undo else "approve_step", "step": key})


def test_a_meeting_the_student_recorded_waits_for_the_leader(client, world):
    m = world["meeting"]
    client.force_login(world["kid"])
    client.post(f"/matazim/my-path/meeting/{m.pk}/present/")
    path = _path(client)
    assert "הנוכחות נרשמה, ממתין לאישור המוביל/ה" in path
    assert "is-doing is-current" in path


def test_the_leader_sees_an_approve_button_on_every_step(client, world):
    html = _leader_page(client, world)
    assert html.count('value="approve_step"') == len(KEYS) + 1
    for key in KEYS + (f"meeting{world['meeting'].pk}",):
        assert f'id="mzApprove-{key}"' in html


def test_approving_a_meeting_makes_it_done_for_the_student(client, world):
    from matazim.models import PathStepApproval

    m = world["meeting"]
    client.force_login(world["kid"])
    client.post(f"/matazim/my-path/meeting/{m.pk}/present/")
    resp = _approve(client, world, f"meeting{m.pk}")
    assert resp.status_code == 302 and resp["Location"].endswith("#mzStudentPath")
    row = PathStepApproval.objects.get()
    assert row.approved_by == world["leader"].user and row.student == world["student"]

    client.force_login(world["kid"])
    path = _path(client)
    assert "אושר על ידי המוביל/ה" in path
    # The meeting's own waiting line, not any step's: once a dated step of the
    # fixture is in the past it waits for the leader too (it broke on 19.12.2026).
    assert "הנוכחות נרשמה, ממתין לאישור" not in path

    html = _leader_page(client, world)
    assert 'value="unapprove_step"' in html
    _approve(client, world, f"meeting{m.pk}", undo=True)
    assert not PathStepApproval.objects.exists()


def test_the_roster_confirmation_counts_as_approval(client, world):
    from matazim.models import StudentAttendance

    StudentAttendance.objects.create(meeting=world["meeting"], student=world["student"],
                                     confirmed_by=world["leader"].user)
    client.force_login(world["kid"])
    assert "אושר על ידי המוביל/ה" in _path(client)


def test_all_steps_approved_tells_the_student_they_finished(client, world):
    client.force_login(world["kid"])
    assert "סיימת את המסלול השנתי" not in client.get("/matazim/my-path/").content.decode()
    for key in KEYS + (f"meeting{world['meeting'].pk}",):
        _approve(client, world, key)
    # SPR-M.108: the Tinkercad task is approved on the hand-in itself.
    from matazim.models import Submission

    Submission.objects.create(student=world["student"], leader=world["leader"], title="משימה",
                              task_key="tinkercad_task", status=Submission.APPROVED,
                              decided_at=timezone.now())
    client.force_login(world["kid"])
    html = client.get("/matazim/my-path/").content.decode()
    assert 'id="mzPathComplete"' in html and "סיימת את המסלול השנתי" in html
    assert 'id="mzPathComplete"' in _leader_page(client, world)


def test_an_unknown_step_is_refused(client, world):
    from matazim.models import PathStepApproval

    assert _approve(client, world, "nonsense").status_code == 403
    assert not PathStepApproval.objects.exists()


def test_another_leader_cannot_approve(client, world):
    from matazim.models import Leader, PathStepApproval

    other = Leader.objects.create(
        user=User.objects.create_user(username="other97@example.com", email="other97@example.com",
                                      password="x-97-pass"),
        institution=world["leader"].institution, approved_at=timezone.now(),
    )
    client.force_login(other.user)
    resp = client.post(f"/matazim/leader/students/{world['student'].pk}/",
                       {"action": "approve_step", "step": "scratch"})
    assert resp.status_code in (403, 404)
    assert not PathStepApproval.objects.exists()


def test_the_student_cannot_approve_through_the_api(client, world):
    from matazim.models import PathStepApproval

    client.force_login(world["kid"])
    resp = client.post("/matazim/api/path-approvals/",
                       {"student": world["student"].pk, "step_key": "scratch"})
    assert resp.status_code in (403, 404)
    assert not PathStepApproval.objects.exists()


def test_the_leader_approves_through_the_api_and_the_student_reads_it(client, world):
    client.force_login(world["leader"].user)
    resp = client.post("/matazim/api/path-approvals/",
                       {"student": world["student"].pk, "step_key": "scratch"})
    assert resp.status_code == 201, resp.content
    bad = client.post("/matazim/api/path-approvals/",
                      {"student": world["student"].pk, "step_key": "nonsense"})
    assert bad.status_code == 403
    client.force_login(world["kid"])
    rows = client.get("/matazim/api/path-approvals/").json()
    rows = rows.get("results", rows) if isinstance(rows, dict) else rows
    assert [r["step_key"] for r in rows] == ["scratch"]


@pytest.mark.django_db
def test_a_student_with_no_leader_reads_as_before():
    from matazim import track

    steps = track.path_steps(
        User.objects.create_user(username="solo97@example.com", password="x-97-pass"), None, {}, [],
    )
    assert not steps.needs_approval
    assert all("ממתין לאישור" not in s["word"] for s in steps)
