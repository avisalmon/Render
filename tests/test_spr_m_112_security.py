"""Security sweep 2027-01-02: a join request is not rewritten after the leader answered.

`ApplicationViewSet.perform_update` checked only that the request is the
student's own. Through the API a student could then PATCH the words a leader
had already accepted them on, or move the request to another leader (`asked`
routes it: that leader then reads a child's free text), rewriting the record a
leader reads to see "has this person asked before" (the model's own doc: a row
per asking, never overwritten). The screens never edit a request; only the API
did. Mistakes 143 and 145.
"""

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from tests.test_spr_m_90 import world  # noqa: F401  (fixture)


@pytest.fixture(autouse=True)
def _through_the_entrance(world):  # noqa: F811
    from matazim.views import member_profile

    profile = member_profile(world["kid"])
    profile.entrance_test_passed_at = timezone.now()
    profile.save()


def _other_leader():
    from matazim.models import Institution, Leader

    inst = Institution.objects.create(name="רשת אחרת")
    user = get_user_model().objects.create_user("leader112", "leader112@example.com", "pw-112-xx")
    return Leader.objects.create(user=user, institution=inst, approved_at=timezone.now())


def _asked(world):
    from matazim.models import Application

    return Application.objects.create(
        student=world["student"], asked=world["leader"], grade="ח",
        motivation="מה שהמוביל/ה קרא/ה", built_before="",
    )


def test_a_request_the_leader_accepted_is_not_rewritten(client, world):  # noqa: F811
    from matazim.models import Application

    row = _asked(world)  # the kid is already the leader's student: answered
    client.force_login(world["kid"])
    for data in ({"motivation": "מילים שאף מוביל/ה לא קרא/ה"}, {"grade": "יב"}):
        resp = client.patch(f"/matazim/api/applications/{row.pk}/", data,
                            content_type="application/json")
        assert resp.status_code == 403, (data, resp.content)
    assert Application.objects.get(pk=row.pk).motivation == "מה שהמוביל/ה קרא/ה"


def test_a_request_is_never_moved_to_another_leader(client, world):  # noqa: F811
    from matazim.models import Application

    row = _asked(world)
    other = _other_leader()
    world["student"].leader = None
    world["student"].pending_leader = world["leader"]
    world["student"].save()
    client.force_login(world["kid"])
    resp = client.patch(f"/matazim/api/applications/{row.pk}/", {"asked": other.pk},
                        content_type="application/json")
    assert resp.status_code in (400, 403), resp.content
    assert Application.objects.get(pk=row.pk).asked_id == world["leader"].pk


def test_a_waiting_request_is_still_the_students_to_fix(client, world):  # noqa: F811
    from matazim.models import Application

    row = _asked(world)
    world["student"].leader = None
    world["student"].pending_leader = world["leader"]
    world["student"].save()
    client.force_login(world["kid"])
    resp = client.patch(f"/matazim/api/applications/{row.pk}/", {"motivation": "תיקנתי"},
                        content_type="application/json")
    assert resp.status_code == 200, resp.content
    assert Application.objects.get(pk=row.pk).motivation == "תיקנתי"
