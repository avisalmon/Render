"""Academia360 K.1: events and outputs (spec 7.2 #2-3, data_model §13).

The forum's calendar and the outputs of each event. Who sees a row is set
per row: everyone, the committee and every institution's program leaders
(the default), or the committee alone; a material is never seen wider than
its event; a draft is the committee's. The committee and the admin write;
every change is logged; files live in private storage and are served by the
app with an access log row.
"""

from datetime import date, timedelta

import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from academia360.models import (
    AccessLog,
    ChangeLog,
    EventMaterial,
    ForumEvent,
    Institution,
    LeaderOf,
    Program,
    Role,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""
    settings.ACADEMIA360_GCS_BUCKET = ""
    from academia360.models_program import reset_storage_for_tests
    reset_storage_for_tests()


def _user(email, kind=None, inst=None):
    u = User.objects.create_user(email, email, "pw-a360-k1-x")
    if kind:
        Role.objects.create(user=u, kind=kind)
    if inst is not None:
        LeaderOf.objects.create(user=u, institution=inst, active=True)
    return u


@pytest.fixture
def world(db):
    Program.objects.create(slug="academia-360", name="אקדמיה 360")
    tech = Institution.objects.create(slug="technion", name_he="הטכניון", kind=Institution.UNIVERSITY)
    today = date.today()
    pub = ForumEvent.objects.create(title="כנס פתוח", starts_on=today + timedelta(days=10), circle="public")
    forum = ForumEvent.objects.create(title="מפגש פורום שלישי", starts_on=today - timedelta(days=5))  # default circle
    closed = ForumEvent.objects.create(title="ישיבת ועדה סגורה", starts_on=today - timedelta(days=3), circle="committee")
    draft = ForumEvent.objects.create(title="טיוטת אירוע", starts_on=today + timedelta(days=30), circle="public",
                                      published=False)
    m_pub = EventMaterial.objects.create(event=pub, title="תכנית הכנס", kind="presentation", circle="public",
                                         url="https://example.org/agenda")
    m_forum = EventMaterial.objects.create(event=forum, title="סיכום המפגש", kind="summary", circle="public",
                                           url="https://example.org/summary")  # public material, event wider? no
    return {"tech": tech, "pub": pub, "forum": forum, "closed": closed, "draft": draft,
            "m_pub": m_pub, "m_forum": m_forum,
            "member": _user("member@example.com", Role.COMMITTEE_MEMBER),
            "leader": _user("leader@example.com", Role.LEADER, inst=tech),
            "someone": _user("someone@example.com")}


def _main(client, url):
    r = client.get(url)
    assert r.status_code == 200, r.status_code
    return r.content.decode().split("<main", 1)[1]


def test_the_public_sees_public_published_events_only(client, world):
    main = _main(client, reverse("academia360:events"))
    assert "כנס פתוח" in main
    for hidden in ("מפגש פורום שלישי", "ישיבת ועדה סגורה", "טיוטת אירוע"):
        assert hidden not in main, hidden
    client.force_login(world["someone"])  # signing in alone opens nothing
    main = _main(client, reverse("academia360:events"))
    assert "מפגש פורום שלישי" not in main and "כנס פתוח" in main


def test_any_program_leader_sees_the_forum_and_the_committee_sees_everything(client, world):
    client.force_login(world["leader"])
    main = _main(client, reverse("academia360:events"))
    assert "כנס פתוח" in main and "מפגש פורום שלישי" in main
    assert "ישיבת ועדה סגורה" not in main and "טיוטת אירוע" not in main
    client.force_login(world["member"])
    main = _main(client, reverse("academia360:events"))
    for title in ("כנס פתוח", "מפגש פורום שלישי", "ישיבת ועדה סגורה", "טיוטת אירוע"):
        assert title in main, title


def test_coming_events_first_and_past_after(client, world):
    client.force_login(world["member"])
    main = _main(client, reverse("academia360:events"))
    coming, past = main.split('id="coming"', 1)[1].split('id="past"', 1)
    assert "כנס פתוח" in coming and "טיוטת אירוע" in coming and "מפגש פורום שלישי" not in coming
    assert "מפגש פורום שלישי" in past and "ישיבת ועדה סגורה" in past


def test_a_material_is_never_seen_wider_than_its_event(client, world):
    # the summary is marked public, but its event is for the committee and leaders
    r = client.get(reverse("academia360:event", args=[world["forum"].pk]))
    assert r.status_code == 302 and reverse("academia360:login") in r["Location"]
    # Q.12: the public reads outputs only after the shared password
    from academia360.models import MaterialPasscode
    MaterialPasscode.objects.create(password_hash="k1-shared-pass")
    client.post(reverse("academia360:events_unlock"), {"passcode": "k1-shared-pass"})
    api = client.get("/academia360/api/eventmaterials/").json()
    titles = [row["title"] for row in (api["results"] if isinstance(api, dict) else api)]
    assert "תכנית הכנס" in titles and "סיכום המפגש" not in titles
    client.force_login(world["someone"])
    assert client.get(reverse("academia360:event", args=[world["closed"].pk])).status_code == 403


def test_the_committee_adds_an_event_and_it_is_logged(client, world):
    client.force_login(world["member"])
    r = client.post(reverse("academia360:event_new"), {
        "title": "מפגש פורום רביעי", "kind": "forum", "starts_on": "2027-02-10", "starts_time": "10:00",
        "place": "ירושלים", "circle": "institution", "published": "1"})
    event = ForumEvent.objects.get(title="מפגש פורום רביעי")
    assert r.status_code == 302 and r["Location"] == reverse("academia360:event", args=[event.pk])
    assert event.circle == "institution" and str(event.starts_time) == "10:00:00"
    assert ChangeLog.objects.filter(model="academia360.ForumEvent", row_id=str(event.pk)).exists()


def test_a_leader_and_the_public_cannot_write(client, world):
    data = {"title": "x", "kind": "forum", "starts_on": "2027-01-01"}
    client.force_login(world["leader"])
    assert client.post(reverse("academia360:event_new"), data).status_code == 403
    assert client.post("/academia360/api/forumevents/", data).status_code == 403
    client.logout()
    assert client.post(reverse("academia360:event_new"), data).status_code in (302, 403)
    assert not ForumEvent.objects.filter(title="x").exists()


def test_a_file_goes_to_private_storage_and_opens_only_to_who_may_see_it(client, world, settings):
    client.force_login(world["member"])
    up = SimpleUploadedFile("deck.pdf", b"%PDF-1.4 test deck", content_type="application/pdf")
    r = client.post(reverse("academia360:event_material_add", args=[world["forum"].pk]),
                    {"kind": "presentation", "title": "המצגת", "file": up, "circle": "institution"})
    assert r.status_code == 302
    m = EventMaterial.objects.get(title="המצגת")
    assert m.original_name == "deck.pdf" and m.size > 0
    assert str(settings.ACADEMIA360_PRIVATE_DIR) in m.file.path  # outside MEDIA_ROOT, no URL
    url = reverse("academia360:event_material_file", args=[m.pk])
    client.force_login(world["leader"])
    r = client.get(url)
    assert r.status_code == 200 and b"".join(r.streaming_content).startswith(b"%PDF")
    assert AccessLog.objects.filter(target_model="academia360.EventMaterial", target_id=str(m.pk)).exists()
    client.force_login(world["someone"])
    assert client.get(url).status_code == 403
    client.logout()
    assert client.get(url).status_code == 302


def test_a_bad_file_or_nothing_is_refused_kindly(client, world):
    client.force_login(world["member"])
    url = reverse("academia360:event_material_add", args=[world["forum"].pk])
    r = client.post(url, {"title": "x", "file": SimpleUploadedFile("run.exe", b"MZ")}, follow=True)
    assert "סוג הקובץ הזה לא נתמך" in r.content.decode()
    r = client.post(url, {"title": "y"}, follow=True)
    assert "צריך קובץ או קישור" in r.content.decode()
    assert not EventMaterial.objects.filter(title__in=["x", "y"]).exists()


def test_removing_a_material_deletes_its_file_and_deleting_an_event_needs_the_box(client, world):
    client.force_login(world["member"])
    up = SimpleUploadedFile("notes.txt", b"hello", content_type="text/plain")
    client.post(reverse("academia360:event_material_add", args=[world["forum"].pk]),
                {"kind": "summary", "title": "הערות", "file": up})
    m = EventMaterial.objects.get(title="הערות")
    path = m.file.path
    client.post(reverse("academia360:event_material_delete", args=[m.pk]))
    assert not EventMaterial.objects.filter(pk=m.pk).exists()
    import os
    assert not os.path.exists(path)
    client.post(reverse("academia360:event_delete", args=[world["forum"].pk]))
    assert ForumEvent.objects.filter(pk=world["forum"].pk).exists()  # no box ticked
    client.post(reverse("academia360:event_delete", args=[world["forum"].pk]), {"confirm": "1"})
    assert not ForumEvent.objects.filter(pk=world["forum"].pk).exists()
    assert not EventMaterial.objects.filter(pk=world["m_forum"].pk).exists()
    assert ChangeLog.objects.filter(model="academia360.ForumEvent", row_id=str(world["forum"].pk)).exists()


def test_events_sit_in_the_bar_after_360_and_before_institutions(client, world):
    html = client.get(reverse("academia360:home")).content.decode()
    bar = html.split('class="a360-nav"', 1)[1].split("</nav>", 1)[0]
    assert bar.index(">360</a>") < bar.index(">אירועים</a>") < bar.index(">המוסדות</a>")
