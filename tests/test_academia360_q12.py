"""Academia360 Q.12: the program's lead, 2026-12-23 (spec 7.2, row 33).

The events board stays open to everyone, but opening or downloading an
output takes one shared password that the lead hands to whom it concerns.
The committee, the admins and the institutions' program leaders, signed in,
need no password. The password never widens a circle: an output for the
committee alone stays the committee's.
"""

from datetime import date

import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from academia360.models import ChangeLog, EventMaterial, ForumEvent, MaterialPasscode, Program, Role

pytestmark = pytest.mark.django_db

PASS = "forum-2026-pass"


@pytest.fixture(autouse=True)
def quiet(settings, tmp_path):
    settings.OPENAI_API_KEY = ""
    settings.ACADEMIA360_PRIVATE_DIR = tmp_path / "private"
    settings.ACADEMIA360_AGENT_TOKEN = ""
    cache.clear()


def _user(name, kind=None):
    u = User.objects.create_user(name, f"{name}@example.com", "pw-12345-x")
    if kind:
        Role.objects.create(user=u, kind=kind)
    return u


@pytest.fixture
def world(db):
    program = Program.objects.create(slug="academia-360", name="אקדמיה 360")
    event = ForumEvent.objects.create(program=program, title="מפגש פורום לבדיקת סיסמה", kind="forum",
                                      starts_on=date(2025, 6, 1), circle="public")
    deck = EventMaterial(event=event, kind="presentation", title="המצגת של המפגש", circle="public")
    deck.original_name = "deck.pdf"
    deck.file.save("deck.pdf", SimpleUploadedFile("deck.pdf", b"%PDF-1.4 deck"), save=False)
    deck.size = 13
    deck.save()
    link = EventMaterial.objects.create(event=event, kind="recording", title="ההקלטה",
                                        url="https://www.youtube.com/watch?v=secret1", circle="public")
    inner = EventMaterial(event=event, kind="summary", title="סיכום פנימי", circle="committee")
    inner.file.save("inner.pdf", SimpleUploadedFile("inner.pdf", b"%PDF-1.4 inner"), save=False)
    inner.save()
    return {"event": event, "deck": deck, "link": link, "inner": inner,
            "admin": _user("admin", Role.ADMIN), "member": _user("member", Role.COMMITTEE_MEMBER),
            "leader": _user("leader", Role.LEADER), "plain": _user("plain")}


def _set(client, admin, raw=PASS, again=None):
    client.force_login(admin)
    r = client.post(reverse("academia360:events_passcode"), {"passcode": raw, "passcode2": again or raw})
    client.logout()
    return r


def _file(m):
    return reverse("academia360:event_material_file", args=[m.pk])


def _unlock(client, raw, nxt=""):
    return client.post(reverse("academia360:events_unlock"), {"passcode": raw, "next": nxt})


def test_the_board_stays_open_but_a_visitor_sees_no_link_or_file(client, world):
    board = client.get(reverse("academia360:events")).content.decode()
    assert "מפגש פורום לבדיקת סיסמה" in board and "המצגת של המפגש" in board
    assert 'id="locked-note"' in board
    page = client.get(reverse("academia360:event", args=[world["event"].pk])).content.decode()
    assert "המצגת של המפגש" in page and "ההקלטה" in page
    assert "secret1" not in page and _file(world["deck"]) not in page
    assert 'id="unlock"' in page
    r = client.get(_file(world["deck"]))
    assert r.status_code == 302 and reverse("academia360:events_unlock") in r["Location"]


def test_until_a_password_is_set_nothing_opens_to_the_public(client, world):
    page = client.get(reverse("academia360:events_unlock")).content.decode()
    assert 'id="no-passcode"' in page and 'name="passcode"' not in page
    _unlock(client, "anything")
    assert client.get(_file(world["deck"])).status_code == 302


def test_only_the_admin_sets_the_password_and_only_its_hash_is_kept(client, world):
    for who in ("member", "leader", "plain"):
        client.force_login(world[who])
        assert client.post(reverse("academia360:events_passcode"),
                           {"passcode": PASS, "passcode2": PASS}).status_code == 403
    client.logout()
    assert client.post(reverse("academia360:events_passcode"), {"passcode": PASS, "passcode2": PASS}).status_code == 403
    assert MaterialPasscode.objects.count() == 0
    _set(client, world["admin"], "short")
    _set(client, world["admin"], PASS, again=PASS + "x")
    assert MaterialPasscode.objects.count() == 0
    _set(client, world["admin"])
    code = MaterialPasscode.objects.get()
    assert PASS not in code.password_hash and code.matches(PASS) and not code.matches("wrong")
    _set(client, world["admin"], PASS + "-new")
    assert MaterialPasscode.objects.count() == 1
    logged = " ".join(ChangeLog.objects.filter(model="academia360.MaterialPasscode").values_list("new", flat=True))
    logged += " ".join(ChangeLog.objects.filter(model="academia360.MaterialPasscode").values_list("old", flat=True))
    assert PASS not in logged and MaterialPasscode.objects.get().password_hash not in logged
    assert ChangeLog.objects.filter(model="academia360.MaterialPasscode", field="password_hash").exists()


def test_the_right_password_opens_the_outputs_and_the_wrong_one_does_not(client, world):
    _set(client, world["admin"])
    r = _unlock(client, "wrong-pass")
    assert "הסיסמה אינה נכונה" in r.content.decode()
    assert client.get(_file(world["deck"])).status_code == 302
    r = _unlock(client, PASS, _file(world["deck"]))
    assert r.status_code == 302 and r["Location"] == _file(world["deck"])
    r = client.get(_file(world["deck"]))
    assert r.status_code == 200 and b"".join(r.streaming_content).startswith(b"%PDF")
    page = client.get(reverse("academia360:event", args=[world["event"].pk])).content.decode()
    assert "secret1" in page and 'id="unlock"' not in page


def test_the_password_never_opens_a_committee_only_output(client, world):
    _set(client, world["admin"])
    _unlock(client, PASS)
    page = client.get(reverse("academia360:event", args=[world["event"].pk])).content.decode()
    assert "סיכום פנימי" not in page
    assert client.get(_file(world["inner"])).status_code in (302, 403, 404)
    assert not client.get(_file(world["inner"])).has_header("Content-Disposition")


def test_a_new_password_closes_what_the_old_one_opened(client, world):
    _set(client, world["admin"])
    _unlock(client, PASS)
    assert client.get(_file(world["deck"])).status_code == 200
    from django.test import Client
    _set(Client(), world["admin"], PASS + "-new")
    assert client.get(_file(world["deck"])).status_code == 302


def test_committee_admins_and_leaders_need_no_password_a_plain_account_does(client, world):
    _set(client, world["admin"])
    for who in ("admin", "member", "leader"):
        client.force_login(world[who])
        assert client.get(_file(world["deck"])).status_code == 200, who
        page = client.get(reverse("academia360:event", args=[world["event"].pk])).content.decode()
        assert "secret1" in page and 'id="unlock"' not in page, who
    client.force_login(world["plain"])
    assert client.get(_file(world["deck"])).status_code == 302
    assert "secret1" not in client.get(reverse("academia360:event", args=[world["event"].pk])).content.decode()


def test_the_api_gives_the_outputs_only_after_the_password(client, world):
    _set(client, world["admin"])
    assert client.get("/academia360/api/eventmaterials/").json() == []
    _unlock(client, PASS)
    urls = [m["url"] for m in client.get("/academia360/api/eventmaterials/").json()]
    assert "https://www.youtube.com/watch?v=secret1" in urls
    client.force_login(world["member"])
    assert client.get("/academia360/api/materialpasscodes/").json() == []
    client.force_login(world["admin"])
    rows = client.get("/academia360/api/materialpasscodes/").json()
    assert len(rows) == 1 and "password_hash" not in rows[0]


def test_a_plain_value_written_through_the_api_is_hashed(world):
    code = MaterialPasscode.objects.create(password_hash="typed-in-plain")
    assert code.password_hash != "typed-in-plain" and code.matches("typed-in-plain")


def test_too_many_wrong_tries_are_stopped(client, world):
    _set(client, world["admin"])
    for _ in range(8):
        _unlock(client, "wrong-pass")
    r = _unlock(client, PASS)
    assert "יותר מדי ניסיונות" in r.content.decode()
    assert client.get(_file(world["deck"])).status_code == 302


def test_a_made_up_forwarded_address_does_not_buy_more_tries(client, world):
    """Security sweep 2026-12-24: the cap counted by the first X-Forwarded-For
    entry, which the visitor writes, so a new made-up address per try made the
    cap endless. Every guess, whatever header it carries, counts."""
    _set(client, world["admin"])
    for n in range(40):
        client.post(reverse("academia360:events_unlock"), {"passcode": f"guess-{n}"},
                    HTTP_X_FORWARDED_FOR=f"198.51.100.{n}")
    r = client.post(reverse("academia360:events_unlock"), {"passcode": PASS},
                    HTTP_X_FORWARDED_FOR="203.0.113.250")
    assert "יותר מדי ניסיונות" in r.content.decode()
    assert client.get(_file(world["deck"])).status_code == 302


def test_the_unlock_page_never_sends_a_visitor_off_the_site(client, world):
    _set(client, world["admin"])
    r = _unlock(client, PASS, "https://evil.example.com/")
    assert r.status_code == 302 and r["Location"] == reverse("academia360:events")


def test_the_admin_sees_the_password_box_others_do_not(client, world):
    client.force_login(world["admin"])
    page = client.get(reverse("academia360:events")).content.decode()
    assert 'id="passcode"' in page and "טרם נקבעה" in page
    client.force_login(world["member"])
    assert 'id="passcode"' not in client.get(reverse("academia360:events")).content.decode()
    assert "—" not in page


def test_a_write_only_secret_is_never_written_to_the_change_log(world):
    from academia360 import api, people
    from academia360.models import Invitation
    inv = Invitation(token="plain-bearer-token-123", email="x@example.com")
    for snap in (api._snapshot(inv), people._snapshot(inv)):
        assert "plain-bearer-token-123" not in " ".join(snap.values())
        assert snap["token"].startswith("hidden:")
    code = MaterialPasscode.objects.create(password_hash="typed-in-plain")
    assert code.password_hash not in " ".join(api._snapshot(code).values())
