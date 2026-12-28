"""SPR-M.108 - Lital, 2026-12-28 (C73, C74, C75).

10:21 "אנחנו רוצים להכניס במסלול האישי משימה, תכניס את זה אחרי 2 הדרכות של טינקרקאד
תלת מימד ... התלמידים יצטרכו לעלות קובץ והמוביל צריך לאשר. תוודא שזה מעודכן במסלול
האישי"; 10:22 "תגדיר הדרכות טינקרקאד מחודש ינואר פברואר לא מדצמבר - פברואר";
11:01 "תוכל לעלות בבקשה לכיתה י את המערך הדרכה, הנחיות למטץ".
"""

import importlib
from datetime import date
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from tests.test_spr_m_90 import _path, world  # noqa: F401  (fixture)

TASK = "tinkercad_task"


@pytest.fixture(autouse=True)
def _through_the_entrance(request):
    """The hand-in page is behind the entrance test (`gate.entrance_gated`)."""
    if "world" in request.fixturenames:
        from matazim.views import member_profile

        w = request.getfixturevalue("world")
        profile = member_profile(w["kid"])  # makes the row when it is not there yet
        profile.entrance_test_passed_at = timezone.now()
        profile.save()


def _hand_in(client, world, **extra):
    client.force_login(world["kid"])
    data = {"task": TASK, "title": "משימת טינקרקאד", "about": "מחזיק מפתחות"}
    data.update(extra)
    return client.post("/matazim/my-work/", data)


def _stl():
    return SimpleUploadedFile("keyring.stl", b"solid k\nendsolid k\n", "model/stl")


def _review(client, world, action, body=""):
    from matazim.models import Submission

    row = Submission.objects.get(task_key=TASK)
    client.force_login(world["leader"].user)
    return client.post(f"/matazim/work/{row.pk}/", {"action": action, "body": body})


def test_tinkercad_is_january_to_february_and_the_task_comes_right_after(client, world):
    client.force_login(world["kid"])
    path = _path(client)
    assert "ינואר–פברואר 2027" in path and "דצמבר–פברואר" not in path
    order = ["2 הדרכות טינקרקאד", "משימת טינקרקאד", "2 הדרכות לבחירה"]
    positions = [path.index(item) for item in order]
    assert positions == sorted(positions)
    assert 'href="/matazim/my-work/?task=tinkercad_task"' in path
    assert "טרם הוגש" in path


def test_the_hand_in_page_shows_the_task_and_asks_for_a_file(client, world):
    client.force_login(world["kid"])
    html = client.get("/matazim/my-work/?task=tinkercad_task").content.decode()
    box = html[html.index('id="mzTaskBox"'):]
    box = box[:box.index("</div>")]
    assert "משימת טינקרקאד" in box and "STL" in box
    assert 'name="task" value="tinkercad_task"' in html
    assert 'value="משימת טינקרקאד"' in html
    assert "במשימה הזו צריך קובץ." in html


def test_a_task_without_a_file_is_refused_and_nothing_is_stored(client, world):
    from matazim.models import Submission

    resp = _hand_in(client, world, link="https://www.tinkercad.com/things/x")
    assert resp.status_code == 200
    assert "במשימה הזו צריך להעלות קובץ" in resp.content.decode()
    assert not Submission.objects.exists()


def test_handing_in_the_task_waits_for_the_leader(client, world):
    from matazim.models import Notification, Submission

    resp = _hand_in(client, world, work_file=_stl())
    assert resp.status_code == 302
    row = Submission.objects.get()
    assert row.task_key == TASK and row.leader == world["leader"] and row.work_file
    assert Notification.objects.filter(user=world["leader"].user).exists()

    client.force_login(world["kid"])
    path = _path(client)
    node = path[path.index("משימת טינקרקאד") - 400:path.index("משימת טינקרקאד") + 400]
    assert "הוגש, ממתין לאישור המוביל/ה" in node
    work = client.get("/matazim/my-work/").content.decode()
    assert "משימה במסלול" in work


def test_the_leader_approves_on_the_hand_in_not_with_a_step_button(client, world):
    _hand_in(client, world, work_file=_stl())
    client.force_login(world["leader"].user)
    html = client.get(f"/matazim/leader/students/{world['student'].pk}/").content.decode()
    assert 'id="mzApprove-tinkercad_task"' not in html
    assert 'id="mzTaskReview-tinkercad_task"' in html and "לבדיקת ההגשה ואישור" in html

    from matazim.models import Submission

    row = Submission.objects.get()
    review = client.get(f"/matazim/work/{row.pk}/").content.decode()
    assert 'id="mzReviewTask"' in review and "משימה במסלול השנתי" in review

    assert _review(client, world, "approve").status_code == 302
    client.force_login(world["kid"])
    path = _path(client)
    node = path[path.index("משימת טינקרקאד") - 400:path.index("משימת טינקרקאד") + 400]
    assert "אושר על ידי המוביל/ה" in node and "is-done" in node


def test_a_returned_task_needs_fixing_and_is_the_current_task(client, world):
    from matazim import track
    from matazim.models import PathStepApproval

    _hand_in(client, world, work_file=_stl())
    for key in ("scratch", "peak1", "tinkercad", f"meeting{world['meeting'].pk}"):
        PathStepApproval.objects.create(student=world["student"], step_key=key)
    _review(client, world, "return", body="תוסיף חור לטבעת")
    steps = {s["key"]: s for s in track.path_steps(world["kid"], world["student"], {}, [])}
    assert steps[TASK]["status"] == "fix" and steps[TASK]["word"] == "הוחזר לתיקון"
    assert steps[TASK]["is_current"]


def test_the_step_button_cannot_approve_the_task(client, world):
    from matazim.models import PathStepApproval

    client.force_login(world["leader"].user)
    resp = client.post(f"/matazim/leader/students/{world['student'].pk}/",
                       {"action": "approve_step", "step": TASK})
    assert resp.status_code == 403
    assert not PathStepApproval.objects.exists()
    resp = client.post("/matazim/api/path-approvals/", {"student": world["student"].pk, "step_key": TASK})
    assert resp.status_code == 403


def test_another_leader_cannot_read_or_approve_the_task(client, world):
    from matazim.models import Leader, Submission

    _hand_in(client, world, work_file=_stl())
    other = Leader.objects.create(
        user=User.objects.create_user(username="other108@example.com", email="other108@example.com",
                                      password="x-108-pass"),
        institution=world["leader"].institution, approved_at=timezone.now(),
    )
    row = Submission.objects.get()
    client.force_login(other.user)
    assert client.get(f"/matazim/work/{row.pk}/").status_code == 404
    assert client.post(f"/matazim/work/{row.pk}/", {"action": "approve"}).status_code == 404
    assert Submission.objects.get().status == Submission.WAITING


def test_an_unknown_task_is_an_ordinary_hand_in(client, world):
    from matazim.models import Submission

    _hand_in(client, world, task="nonsense", link="https://scratch.mit.edu/projects/1")
    assert Submission.objects.get().task_key == ""


def test_the_api_takes_only_a_real_task():
    from matazim.serializers import SubmissionSerializer
    from rest_framework.exceptions import ValidationError

    s = SubmissionSerializer()
    assert s.validate_task_key(TASK) == TASK and s.validate_task_key("") == ""
    with pytest.raises(ValidationError):
        s.validate_task_key("nonsense")


def test_all_steps_done_needs_the_task_approved(client, world):
    from matazim.models import PathStepApproval
    from tests.test_spr_m_97 import KEYS

    for key in KEYS + (f"meeting{world['meeting'].pk}",):
        PathStepApproval.objects.create(student=world["student"], step_key=key)
    client.force_login(world["kid"])
    assert 'id="mzPathComplete"' not in client.get("/matazim/my-path/").content.decode()
    _hand_in(client, world, work_file=_stl())
    _review(client, world, "approve")
    client.force_login(world["kid"])
    assert 'id="mzPathComplete"' in client.get("/matazim/my-path/").content.decode()


# --- the schedule row and the documents for grade 10 (migration 0063) ---------


def _migration():
    return importlib.import_module("matazim.migrations.0063_tinkercad_january_and_grade10_docs")


@pytest.mark.django_db
def test_the_seeded_schedule_row_moves_to_january_and_an_edited_one_stays():
    from django.apps import apps

    from matazim.models import Institution, ProgramMilestone

    inst = Institution.objects.create(name="מוסד בדיקה 108")
    seeded = ProgramMilestone.objects.create(
        institution=inst, order=7, when_text="דצמבר-פברואר", starts_on=date(2026, 12, 18),
        ends_on=date(2027, 2, 28), stage="learning", title="למידה עצמאית")
    edited = ProgramMilestone.objects.create(
        institution=inst, order=8, when_text="דצמבר עד פברואר", starts_on=date(2026, 12, 20),
        stage="learning", title="למידה")
    _migration().forwards(apps, None)
    seeded.refresh_from_db()
    edited.refresh_from_db()
    assert seeded.when_text == "ינואר-פברואר 2027" and seeded.starts_on == date(2027, 1, 1)
    assert seeded.ends_on == date(2027, 2, 28)
    assert edited.when_text == "דצמבר עד פברואר" and edited.starts_on == date(2026, 12, 20)


@pytest.mark.django_db
def test_the_two_documents_are_on_the_teaching_shelf_once():
    from django.apps import apps

    from matazim.models import GraduateResource

    _migration().forwards(apps, None)  # a second run adds nothing
    for title, _about, link in _migration().DOCS:
        rows = GraduateResource.objects.filter(title=title)
        assert rows.count() == 1
        row = rows.get()
        assert row.section == "teaching" and row.institution_id is None and row.link == link
        assert (Path(settings.BASE_DIR) / link.lstrip("/")).is_file()


def test_a_graduate_sees_the_documents(client, world):
    from matazim.models import Graduate

    g = Graduate.objects.create(
        user=User.objects.create_user(username="grad108@example.com", email="grad108@example.com",
                                      password="x-108-pass"),
        full_name="בוגר בדיקה", leader=world["leader"], guardian_name="הורה",
        guardian_email="parent108@example.com", guardian_signature="data:image/png;base64,AA",
        guardian_signed_at=timezone.now(), approved_at=timezone.now(),
    )
    client.force_login(g.user)
    html = client.get("/matazim/graduates/teaching/").content.decode()
    assert 'href="/static/matazim/docs/grade10-guide.pdf"' in html
    assert 'href="/static/matazim/docs/lesson-plan-template.pdf"' in html
    assert "תבנית מערך הדרכה" in html


@pytest.mark.django_db
def test_somebody_signed_out_does_not_get_the_shelf(client):
    resp = client.get("/matazim/graduates/teaching/")
    assert resp.status_code == 302 and "/login/" in resp["Location"]
