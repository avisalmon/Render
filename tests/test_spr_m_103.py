"""SPR-M.103 - Naomi, 2026-12-27 10:58 (C68).

"כרגע קיימת במערכת אפשרות לשנות את שם המט״צ מתוך עמוד פרטי המט״צ, אך השינוי לא
מתעדכן בעמוד הראשי ("המט״צים שלי"), ושם ממשיך להופיע המייל שלו במקום השם החדש."

One name for a person on every leader screen (display name, else first and
last, else the email), and the lists are never shown from a stored copy.
"""

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from tests.test_spr_m_102 import PASSWORD, _rename, _user, names  # noqa: F401

LISTS = ["/matazim/leader/", "/matazim/leader/students/"]


def _page(client, url):
    return client.get(url).content.decode()


def test_after_a_rename_every_list_shows_the_new_name(client, names):  # noqa: F811
    kid = names["kid"]
    _rename(client, names["dana"].user, kid, "יובל כהן")
    for url in LISTS:
        html = _page(client, url)
        assert "יובל כהן" in html, url
        assert "Yuval Cohen" not in html, url
    # The student's page: the new name on top; the old one only in the history line.
    html = _page(client, f"/matazim/leader/students/{kid.pk}/")
    assert "<h1>יובל כהן</h1>" in html
    assert html.count("Yuval Cohen") == 1


def test_no_display_name_reads_the_first_and_last_name_before_the_email(client, names):  # noqa: F811
    from app.models import UserProfile
    from matazim.models import Student

    user = User.objects.create_user("noname103@example.com", "noname103@example.com", PASSWORD,
                                    first_name="Noa", last_name="Levi")
    UserProfile.objects.filter(user=user).update(display_name="")
    noa = Student.objects.create(user=user, leader=names["dana"], status=Student.IN_TRAINING)
    client.force_login(names["dana"].user)
    for url in LISTS + [f"/matazim/leader/students/{noa.pk}/"]:
        assert "Noa Levi" in _page(client, url), url
    roster = _page(client, "/matazim/leader/students/")
    assert '<span class="mz-roster-name"><bdi>Noa Levi</bdi></span>' in roster
    assert '<span class="mz-roster-name"><bdi>noname103@example.com</bdi></span>' not in roster


def test_the_email_is_only_the_last_resort(client, names):  # noqa: F811
    from app.models import UserProfile
    from matazim.models import Student
    from matazim.names import person_name

    user = User.objects.create_user("bare103@example.com", "bare103@example.com", PASSWORD)
    UserProfile.objects.filter(user=user).update(display_name="")
    Student.objects.create(user=user, leader=names["dana"], status=Student.IN_TRAINING)
    assert person_name(User.objects.get(pk=user.pk)) == "bare103@example.com"
    client.force_login(names["dana"].user)
    assert '<span class="mz-roster-name"><bdi>bare103@example.com</bdi></span>' in _page(
        client, "/matazim/leader/students/")
    assert person_name(None) == ""


def test_the_leader_pages_are_never_kept_as_a_stored_copy(client, names):  # noqa: F811
    client.force_login(names["dana"].user)
    for url in LISTS + [f"/matazim/leader/students/{names['kid'].pk}/"]:
        resp = client.get(url)
        assert resp.status_code == 200, url
        assert "no-store" in resp["Cache-Control"], url
        html = resp.content.decode()
        assert "data-mz-fresh" in html, url
        assert "event.persisted" in html, url


def test_a_latin_name_is_isolated_and_stays_on_the_right(client, names):  # noqa: F811
    """Screenshot, 2026-12-27: with dir=auto a Latin name sat on the left of the RTL list."""
    client.force_login(names["dana"].user)
    for url in LISTS:
        html = _page(client, url)
        assert '<span class="mz-roster-name"><bdi>Yuval Cohen</bdi></span>' in html, url
        assert 'class="mz-roster-name" dir="auto"' not in html, url


def test_another_leaders_list_never_shows_the_student(client, names):  # noqa: F811
    _rename(client, names["dana"].user, names["kid"], "יובל כהן")
    client.force_login(names["yossi"].user)
    for url in LISTS:
        assert "יובל כהן" not in _page(client, url), url


def test_a_student_cannot_open_the_leaders_list(client, names):  # noqa: F811
    client.force_login(names["kid"].user)
    assert client.get("/matazim/leader/students/").status_code == 403


@pytest.mark.django_db(transaction=True)
def test_back_to_the_list_after_a_rename_shows_the_new_name(live_server):
    """What Naomi did: the list, the student, the new name, Back to the list."""
    from django.test import Client

    from app.models import UserProfile
    from matazim.models import Institution, Leader, Student

    playwright = pytest.importorskip("playwright.sync_api")
    inst = Institution.objects.create(name="רשת עתיד")
    dana = Leader.objects.create(user=_user("dana103", "דנה"), institution=inst,
                                 approved_at=timezone.now())
    kid_user = User.objects.create_user("kid103@example.com", "kid103@example.com", PASSWORD)
    UserProfile.objects.filter(user=kid_user).update(display_name="")
    kid = Student.objects.create(user=kid_user, leader=dana, status=Student.IN_TRAINING)

    from matazim.views import member_profile

    profile = member_profile(dana.user)
    profile.welcome_accepted_at = timezone.now()
    profile.save(update_fields=["welcome_accepted_at"])
    c = Client()
    c.force_login(dana.user)
    sid = c.cookies["sessionid"].value
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True)
        ctx.add_cookies([{"name": "sessionid", "value": sid, "url": live_server.url}])
        page = ctx.new_page()
        page.goto(live_server.url + "/matazim/leader/students/")
        assert page.locator(".mz-roster-name").first.inner_text().strip() == "kid103@example.com"
        page.click(f'a[href="/matazim/leader/students/{kid.pk}/"]')
        page.click("#mzRename summary")
        page.fill('#mzRename input[name="display_name"]', "יובל כהן")
        page.click('#mzRename button[type="submit"]')
        page.wait_for_url("**rename=saved**")
        page.go_back()
        page.go_back()
        page.wait_for_load_state()
        assert page.url.endswith("/matazim/leader/students/")
        shown = page.locator(".mz-roster-name").first.inner_text().strip()
        browser.close()
    assert shown == "יובל כהן"
