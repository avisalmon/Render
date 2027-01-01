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


def _another_leader():
    from matazim.models import Institution, Leader
    from tests.test_spr_m_90 import _user

    inst = Institution.objects.create(name="רשת אחרת")
    return Leader.objects.create(user=_user("leader_far"), institution=inst,
                                 approved_at=timezone.now())


def test_a_student_cannot_hand_their_work_to_a_leader_who_is_not_theirs(client, world):
    """Security sweep 2026-12-30: `leader` was writable on update, so a student
    could PATCH a waiting task hand-in onto any leader on the site, who then
    found it on their desk and could approve it, and the path counted it."""
    from matazim.models import Submission

    row = Submission.objects.create(
        student=world["student"], leader=world["leader"], title="משימת טינקרקאד",
        link="https://www.tinkercad.com/things/x", task_key=TASK,
    )
    far = _another_leader()
    client.force_login(world["kid"])
    resp = client.patch(f"/matazim/api/submissions/{row.pk}/", {"leader": far.pk},
                        content_type="application/json")
    assert Submission.objects.get(pk=row.pk).leader_id == world["leader"].pk
    assert resp.status_code in (200, 400)

    client.force_login(far.user)
    assert client.get(f"/matazim/work/{row.pk}/").status_code == 404
    client.post(f"/matazim/work/{row.pk}/", {"action": "approve"})
    assert Submission.objects.get(pk=row.pk).status == Submission.WAITING


def test_a_student_cannot_name_another_leader_when_handing_in_through_the_api(client, world):
    from matazim.models import Submission

    far = _another_leader()
    client.force_login(world["kid"])
    resp = client.post("/matazim/api/submissions/",
                       {"title": "עבודה", "link": "https://scratch.mit.edu/projects/2",
                        "leader": far.pk}, content_type="application/json")
    assert resp.status_code == 201, resp.content
    assert Submission.objects.get(pk=resp.json()["id"]).leader_id == world["leader"].pk


def test_a_new_version_answers_only_the_students_own_returned_work(client, world):
    """Pointing `answers` at another child's hand-in put that child's title on
    this student's own page."""
    from matazim.models import Submission

    theirs = Submission.objects.create(
        student=world["student2"], leader=world["leader"], title="הפרויקט הפרטי של שני",
        link="https://scratch.mit.edu/projects/3", status=Submission.RETURNED,
    )
    mine = Submission.objects.create(
        student=world["student"], leader=world["leader"], title="שלי",
        link="https://scratch.mit.edu/projects/4", status=Submission.RETURNED,
    )
    row = Submission.objects.create(
        student=world["student"], leader=world["leader"], title="גרסה 2",
        link="https://scratch.mit.edu/projects/5",
    )
    client.force_login(world["kid"])
    resp = client.patch(f"/matazim/api/submissions/{row.pk}/", {"answers": theirs.pk},
                        content_type="application/json")
    assert resp.status_code == 400
    assert Submission.objects.get(pk=row.pk).answers_id is None
    assert "הפרויקט הפרטי של שני" not in client.get("/matazim/my-work/").content.decode()

    resp = client.patch(f"/matazim/api/submissions/{row.pk}/", {"answers": mine.pk},
                        content_type="application/json")
    assert resp.status_code == 200
    assert Submission.objects.get(pk=row.pk).answers_id == mine.pk


def test_editing_other_fields_still_works(client, world):
    """Waiting work: once decided it is not edited at all (sweep 2027-01-01)."""
    from matazim.models import Submission

    row = Submission.objects.create(
        student=world["student"], leader=world["leader"], title="משחק מבוך",
        link="https://scratch.mit.edu/projects/1",
    )
    client.force_login(world["kid"])
    resp = client.patch(f"/matazim/api/submissions/{row.pk}/", {"about": "גרסה עם מכשולים"},
                        content_type="application/json")
    assert resp.status_code == 200
    assert Submission.objects.get(pk=row.pk).about == "גרסה עם מכשולים"


def test_a_student_cannot_move_themselves_to_another_leader_through_the_api(client, world):
    """Security sweep 2026-12-30 (mistake 143): `leader`, `pending_leader` and
    `classes` were writable on a student's own row, so a student could join any
    leader on the site, or any class, without the leader accepting them."""
    from matazim.models import Student, StudyClass

    far = _another_leader()
    their_class = StudyClass.objects.create(leader=far, name="כיתה אחרת", school_name="בית ספר")
    client.force_login(world["kid"])
    pk = world["student"].pk
    for data in ({"leader": far.pk}, {"pending_leader": far.pk}, {"classes": [their_class.pk]}):
        client.patch(f"/matazim/api/students/{pk}/", data, content_type="application/json")
    row = Student.objects.get(pk=pk)
    assert row.leader_id == world["leader"].pk
    assert row.pending_leader_id is None
    assert not row.classes.exists()


def test_a_leader_cannot_hand_a_student_to_another_institutions_leader(client, world):
    from matazim.models import Student, StudyClass

    far = _another_leader()
    their_class = StudyClass.objects.create(leader=far, name="כיתה אחרת", school_name="בית ספר")
    client.force_login(world["leader"].user)
    pk = world["student"].pk
    for data in ({"leader": far.pk}, {"classes": [their_class.pk]}):
        client.patch(f"/matazim/api/students/{pk}/", data, content_type="application/json")
    row = Student.objects.get(pk=pk)
    assert row.leader_id == world["leader"].pk
    assert not row.classes.exists()


def test_a_leader_cannot_give_their_class_to_another_institutions_leader(client, world):
    from matazim.models import StudyClass

    far = _another_leader()
    mine = StudyClass.objects.create(leader=world["leader"], name="שלי", school_name="בית ספר")
    client.force_login(world["leader"].user)
    client.patch(f"/matazim/api/classes/{mine.pk}/", {"leader": far.pk},
                 content_type="application/json")
    assert StudyClass.objects.get(pk=mine.pk).leader_id == world["leader"].pk


def test_a_post_cannot_be_pointed_at_another_childs_work_afterwards(client, world):
    """The post's shared work was checked on create only; a PATCH could point
    it at any child's hand-in, and the community page showed its title."""
    from matazim.models import Post, Submission

    theirs = Submission.objects.create(
        student=world["student2"], leader=world["leader"], title="טיוטה פרטית של שני",
        about="מה שעוד לא הראיתי", link="https://scratch.mit.edu/projects/6",
    )
    client.force_login(world["kid"])
    resp = client.post("/matazim/api/posts/", {"body": "שלום לכולם"},
                       content_type="application/json")
    assert resp.status_code == 201, resp.content
    pk = resp.json()["id"]
    resp = client.patch(f"/matazim/api/posts/{pk}/", {"body": "שלום לכולם", "submission": theirs.pk},
                        content_type="application/json")
    assert resp.status_code == 400
    assert "טיוטה פרטית של שני" not in resp.content.decode()
    assert Post.objects.get(pk=pk).submission_id is None
