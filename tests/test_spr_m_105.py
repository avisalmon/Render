"""SPR-M.105 - תמונת מצב for one school. Lital, 2026-12-27:

"אני יכולה שתמונת מצב תפולטר לפי בתי ספר ?"

Held here: the page has a school box listing the schools of the reader's
students, most students first; a chosen school narrows every number on the
page (the top numbers, the schools table, the path הדרכות, the months, the
not-joined line) to its students; an unknown name shows all the schools; the
API reads the same `?school=`; the staff only; no child named; the box and
the tables fit a 320px phone.
"""

from html import unescape
from urllib.parse import quote

import pytest

from tests import test_spr_m_104 as base
from tests.test_spr_m_104 import API, URL, _key, _rows, _user

world = base.world  # the same seeded world as SPR-M.104


def test_the_choices_are_the_readers_schools(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["pm"])
    assert data["school_choices"] == ["עתיד נתניה", "עתיד לוד"]
    assert data["school"] == ""
    assert data["total"] == 4


def test_one_school_narrows_every_number(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["pm"], school="עתיד נתניה")
    assert data["school"] == "עתיד נתניה"
    assert data["total"] == 3
    assert [r["school"] for r in data["schools"]] == ["עתיד נתניה"]
    bands = {b["key"]: b["value"] for b in data["bands"]}
    assert bands == {"two": 1, "one": 1, "doing": 1, "none": 0}
    assert data["months"]["schools"] == []
    assert data["months"]["all"]["school"] == "עתיד נתניה"
    assert data["months"]["all"]["students"] == 3
    prev, this = _key(world["prev"]), _key(world["this"])
    assert _rows(data["months"]["all"]) == {prev: (1, 3, 2, 0), this: (3, 6, 2, 1)}
    assert data["school_choices"] == ["עתיד נתניה", "עתיד לוד"]  # the box still lists them all

    lod = snapshot(world["pm"], school="עתיד לוד")
    assert lod["total"] == 1
    assert {b["key"]: b["value"] for b in lod["bands"]}["none"] == 1


def test_not_joined_is_the_schools(world):
    from matazim.models import MemberProfile, School
    from matazim.snapshot import snapshot

    ramla = School.objects.create(name="עתיד נתניה")
    School.objects.create(name="עתיד לוד")
    waiting = _user("wait105@example.com", "ממתין")
    MemberProfile.objects.update_or_create(user=waiting, defaults={"school": ramla})
    assert snapshot(world["pm"])["not_joined"] == 1
    assert snapshot(world["pm"], school="עתיד נתניה")["not_joined"] == 1
    assert snapshot(world["pm"], school="עתיד לוד")["not_joined"] == 0


def test_an_unknown_school_shows_them_all(world):
    from matazim.snapshot import snapshot

    data = snapshot(world["pm"], school="בית ספר שלא קיים")
    assert data["school"] == "" and data["total"] == 4
    assert len(data["months"]["schools"]) == 2


def test_the_page_filters_and_names_no_child(client, world):
    client.force_login(world["pm"])
    html = unescape(client.get(URL).content.decode())
    assert 'id="mzSnapFilter"' in html and 'name="school"' in html
    assert '<option value="עתיד נתניה"' in html and '<option value="עתיד לוד"' in html
    assert 'id="mzSnapSchoolNow"' not in html
    assert "סך הכול" in html

    html = unescape(client.get(URL + "?school=" + quote("עתיד לוד")).content.decode())
    assert 'id="mzSnapSchoolNow"' in html and "עתיד לוד" in html
    assert '<option value="עתיד לוד" selected' in html
    assert 'data-school="עתיד נתניה"' not in html  # no other school's months
    assert "סך הכול" not in html
    assert 'href="/matazim/staff/snapshot/">ניקוי הסינון' in html  # back to all the schools
    for name in ("דנה כהן", "יוסי לוי", "רוני מזרחי", "שירה פרץ"):
        assert name not in html
    assert "קורס" not in html and "{{" not in html and "{%" not in html

    data = client.get(API, {"school": "עתיד נתניה"}).json()
    assert data["total"] == 3 and data["school"] == "עתיד נתניה"


def test_one_school_is_the_staffs(client, world):
    q = "?school=" + quote("עתיד נתניה")
    client.force_login(world["leader"].user)
    assert client.get(URL + q).status_code == 403
    assert client.get(API, {"school": "עתיד נתניה"}).status_code == 403
    client.force_login(world["kids"][0])
    assert client.get(URL + q).status_code == 403
    assert client.get(API, {"school": "עתיד נתניה"}).status_code == 403
    client.logout()
    assert client.get(URL + q).status_code in (302, 403)


@pytest.mark.django_db(transaction=True)
def test_the_box_and_one_school_fit_a_320_phone(live_server, world):
    from django.test import Client

    playwright = pytest.importorskip("playwright.sync_api")
    from django.utils import timezone

    from matazim.views import member_profile

    for u in (world["pm"],):
        profile = member_profile(u)
        profile.welcome_accepted_at = timezone.now()
        profile.save(update_fields=["welcome_accepted_at"])
    c = Client()
    c.force_login(world["pm"])
    sid = c.cookies["sessionid"].value
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 700}, is_mobile=True, has_touch=True)
        ctx.add_cookies([{"name": "sessionid", "value": sid, "url": live_server.url}])
        page = ctx.new_page()
        page.goto(live_server.url + URL)
        page.select_option("#mzSnapFilter select[name=school]", "עתיד נתניה")
        page.click("#mzSnapFilter button[type=submit]")
        page.wait_for_selector("#mzSnapSchoolNow")
        total = page.inner_text("#mzSnapTotal .mz-kpi-value").strip()
        # The two buttons of the box sit on one row, not one under the other.
        tops = page.evaluate("() => [...document.querySelectorAll('#mzSnapFilter .mz-btn')]"
                             ".map(b => Math.round(b.getBoundingClientRect().top))")
        wide = page.evaluate("() => document.documentElement.scrollWidth")
        browser.close()
    assert total == "3"
    assert len(tops) == 2 and tops[0] == tops[1], tops
    assert wide <= 320
