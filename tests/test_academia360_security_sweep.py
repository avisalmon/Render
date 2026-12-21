"""Daily security sweep findings for academia360 (2026-12-19).

An invitation's token is the bearer credential: whoever is signed in and opens
/academia360/invite/<token>/ gets the role. The generic API served Invitation
with every field, so any committee member could list the open invitations,
read an admin invitation's token and take the admin role. The token is now
never in the API, for anyone; the admin's link goes out by mail only.

Hidden public comments (moderated away) were still served by the API to
anyone; they are now the admin's and their author's only.
"""

import pytest
from django.contrib.auth.models import User

from academia360 import access, people
from academia360.models import Institution, Invitation, Program, PublicComment, Role

pytestmark = pytest.mark.django_db

PW = "sweep-4410-pw"


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"


@pytest.fixture
def world(db):
    Program.objects.create(slug="academia-360", name="אקדמיה 360")
    technion = Institution.objects.create(slug="technion", name_he="הטכניון", short_name_he="הטכניון",
                                          kind=Institution.UNIVERSITY)
    avi = User.objects.create_user("avi", "avi@example.com", PW, is_superuser=True, is_staff=True)
    member = User.objects.create_user("member@example.com", "member@example.com", PW)
    people.grant_role(avi, member, Role.COMMITTEE_MEMBER)
    stranger = User.objects.create_user("stranger@example.com", "stranger@example.com", PW)
    return {"avi": avi, "member": member, "stranger": stranger, "technion": technion}


def test_a_committee_member_cannot_read_an_invitation_token_and_become_admin(client, world):
    done = people.invite(world["avi"], "new.admin@example.com", Role.ADMIN)
    assert done.ok
    token = Invitation.objects.get(email="new.admin@example.com").token

    client.force_login(world["member"])
    listed = client.get("/academia360/api/invitations/")
    assert listed.status_code in (200, 403, 404)
    assert token not in listed.content.decode()
    row = Invitation.objects.get(email="new.admin@example.com")
    one = client.get(f"/academia360/api/invitations/{row.pk}/")
    assert token not in one.content.decode()
    assert not access.is_admin(User.objects.get(pk=world["member"].pk))


def test_the_admin_api_view_of_an_invitation_has_no_token_either(client, world):
    people.invite(world["avi"], "leader@example.com", Role.LEADER, institution=world["technion"])
    token = Invitation.objects.get(email="leader@example.com").token
    client.force_login(world["avi"])
    r = client.get("/academia360/api/invitations/")
    assert r.status_code == 200
    assert "leader@example.com" in r.content.decode()
    assert token not in r.content.decode()


def test_a_hidden_comment_is_not_served_to_the_public(client, world):
    PublicComment.objects.create(author=world["stranger"], institution=world["technion"],
                                 body="moderated-away-text", hidden=True)
    PublicComment.objects.create(author=world["stranger"], institution=world["technion"],
                                 body="shown-text", hidden=False)
    body = client.get("/academia360/api/publiccomments/").content.decode()
    assert "shown-text" in body
    assert "moderated-away-text" not in body
    client.force_login(world["member"])
    assert "moderated-away-text" not in client.get("/academia360/api/publiccomments/").content.decode()
    client.force_login(world["stranger"])  # the author still sees their own
    assert "moderated-away-text" in client.get("/academia360/api/publiccomments/").content.decode()
    client.force_login(world["avi"])
    assert "moderated-away-text" in client.get("/academia360/api/publiccomments/").content.decode()


def test_the_author_cannot_unhide_a_comment_the_admin_hid(client, world):
    """Security sweep, 2026-12-20: hiding a comment is the admin's moderation;
    its author may still edit the text, never the flag."""
    row = PublicComment.objects.create(author=world["stranger"], institution=world["technion"],
                                       body="moderated-away-text", hidden=True)
    client.force_login(world["stranger"])
    r = client.patch(f"/academia360/api/publiccomments/{row.pk}/", {"hidden": False},
                     content_type="application/json")
    assert r.status_code == 403
    row.refresh_from_db()
    assert row.hidden
    client.logout()
    assert "moderated-away-text" not in client.get("/academia360/api/publiccomments/").content.decode()


def test_a_new_comment_cannot_be_born_hidden_by_its_author_either_way(client, world):
    client.force_login(world["stranger"])
    r = client.post("/academia360/api/publiccomments/", {"author": world["stranger"].pk,
                    "institution": world["technion"].pk, "body": "hi", "hidden": True},
                    content_type="application/json")
    assert r.status_code == 403
    assert not PublicComment.objects.exists()


def _hidden_researcher(world):
    from academia360.models import Researcher

    return Researcher.objects.create(institution=world["technion"], slug="hidden-prof", name_he="חוקרת-חבויה-שם",
                                     title="פרופ׳-חבוי", areas="תחום-חבוי")


@pytest.mark.parametrize("action", ["comment", "like", "correct"])
def test_talk_back_cannot_reach_a_hidden_researcher(client, world, action):
    """Security sweep, 2026-12-21: research is the site owner's alone (Q.4,
    Q.11), but the talk-back forms found a researcher by slug with no check,
    and /me/ then printed the researcher's name and the proposal's current
    value. Anyone may sign up, so anyone could read hidden researchers."""
    from academia360.models import CorrectionProposal, Like

    _hidden_researcher(world)
    client.force_login(world["stranger"])
    r = client.post(f"/academia360/talk/{action}/", {"researcher": "hidden-prof", "body": "hello there",
                                                      "field": "title", "proposed_value": "x"})
    assert r.status_code == 404
    assert not PublicComment.objects.exists() and not Like.objects.exists()
    assert not CorrectionProposal.objects.exists()
    me = client.get("/academia360/me/").content.decode()
    assert "חוקרת-חבויה-שם" not in me and "פרופ׳-חבוי" not in me


def test_the_api_cannot_point_a_comment_at_a_hidden_researcher(client, world):
    row = _hidden_researcher(world)
    client.force_login(world["stranger"])
    r = client.post("/academia360/api/publiccomments/", {"author": world["stranger"].pk, "researcher": row.pk,
                    "body": "hi"}, content_type="application/json")
    assert r.status_code == 403
    assert not PublicComment.objects.exists()
    assert "חוקרת-חבויה-שם" not in client.get("/academia360/me/").content.decode()


def test_me_does_not_name_a_hidden_researcher_from_an_older_row(client, world):
    from academia360.models import CorrectionProposal

    row = _hidden_researcher(world)
    PublicComment.objects.create(author=world["stranger"], researcher=row, body="old comment")
    CorrectionProposal.objects.create(proposer=world["stranger"], model="academia360.Researcher", row_id=str(row.pk),
                                      field="title", current_value="פרופ׳-חבוי", proposed_value="x")
    client.force_login(world["stranger"])
    r = client.get("/academia360/me/")
    assert r.status_code == 200
    assert "חוקרת-חבויה-שם" not in r.content.decode()
    assert "פרופ׳-חבוי" not in r.content.decode()


def test_the_owner_still_talks_back_on_a_researcher(client, world):
    _hidden_researcher(world)
    client.force_login(world["avi"])
    r = client.post("/academia360/talk/comment/", {"researcher": "hidden-prof", "body": "hello there"})
    assert r.status_code == 302
    assert PublicComment.objects.filter(researcher__slug="hidden-prof").exists()
    assert "חוקרת-חבויה-שם" in client.get("/academia360/me/").content.decode()


def test_the_admin_still_hides_and_unhides_through_the_api(client, world):
    row = PublicComment.objects.create(author=world["stranger"], institution=world["technion"], body="x")
    client.force_login(world["avi"])
    r = client.patch(f"/academia360/api/publiccomments/{row.pk}/", {"hidden": True},
                     content_type="application/json")
    assert r.status_code == 200
    row.refresh_from_db()
    assert row.hidden
