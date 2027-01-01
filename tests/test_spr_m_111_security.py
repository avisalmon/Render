"""Security sweep 2027-01-01: work the leader already decided on is not rewritten.

`SubmissionViewSet.perform_update` checked only that the hand-in is the
student's own. A student could then PATCH the title, the words or the link of
work the leader had approved, and the community feed (which takes approved
work only, REQ-M.132) showed words no leader read. A returned piece could be
overwritten the same way, destroying what the feedback was about (REQ-M.125:
a new version is a new row). The screens never edit a hand-in; only the API did.
"""

import pytest
from django.utils import timezone

from tests.test_spr_m_90 import world  # noqa: F401  (fixture)


@pytest.fixture(autouse=True)
def _through_the_entrance(world):  # noqa: F811
    from matazim.views import member_profile

    profile = member_profile(world["kid"])
    profile.entrance_test_passed_at = timezone.now()
    profile.save()


def _work(world, status):
    from matazim.models import Submission

    return Submission.objects.create(
        student=world["student"], leader=world["leader"], title="משחק מבוך",
        about="מה שהמוביל/ה קרא/ה", link="https://scratch.mit.edu/projects/1", status=status,
        decided_by=world["leader"].user, decided_at=timezone.now(),
    )


def test_approved_work_shared_on_the_feed_cannot_be_rewritten(client, world):  # noqa: F811
    from matazim.models import Post, Submission

    row = _work(world, Submission.APPROVED)
    Post.objects.create(author=world["kid"], institution=world["leader"].institution,
                        kind=Post.WORK, body="תראו מה עשיתי", submission=row)
    client.force_login(world["kid"])
    for data in ({"title": "כותרת שאף מוביל/ה לא ראה/תה"},
                 {"about": "מילים שאף מוביל/ה לא קרא/ה"},
                 {"link": "https://example.com/other"}):
        resp = client.patch(f"/matazim/api/submissions/{row.pk}/", data,
                            content_type="application/json")
        assert resp.status_code == 403, (data, resp.content)
    row.refresh_from_db()
    assert (row.title, row.about, row.link) == (
        "משחק מבוך", "מה שהמוביל/ה קרא/ה", "https://scratch.mit.edu/projects/1")
    assert "שאף מוביל/ה" not in client.get("/matazim/community/").content.decode()


def test_returned_work_is_answered_by_a_new_version_not_overwritten(client, world):  # noqa: F811
    from matazim.models import Submission

    row = _work(world, Submission.RETURNED)
    client.force_login(world["kid"])
    resp = client.put(f"/matazim/api/submissions/{row.pk}/",
                      {"title": "אחר", "about": "אחר", "link": "https://example.com/x"},
                      content_type="application/json")
    assert resp.status_code == 403
    assert Submission.objects.get(pk=row.pk).title == "משחק מבוך"


def test_waiting_work_is_still_the_students_to_fix(client, world):  # noqa: F811
    from matazim.models import Submission

    row = Submission.objects.create(
        student=world["student"], leader=world["leader"], title="טיוטה",
        link="https://scratch.mit.edu/projects/2",
    )
    client.force_login(world["kid"])
    resp = client.patch(f"/matazim/api/submissions/{row.pk}/", {"about": "תיקנתי"},
                        content_type="application/json")
    assert resp.status_code == 200
    assert Submission.objects.get(pk=row.pk).about == "תיקנתי"
