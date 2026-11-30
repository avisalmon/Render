"""SPR-M.92 - Naomi, 2026-11-30: what a leader made, the leader may delete, after a question.

"צור אפשרות מחיקה - כמו מחיקת כיתה. כל דבר שהמורים המובילים יוצרים שתהיה להם גם
האפשרות למחוק אותו - עם אישור כפול 'האם את\\ה בטוח\\ה שברצונך למחוק את...'"
"""

import re

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from tests.test_spr_m_84 import _signed_in, phone  # noqa: F401  (fixture)

PASSWORD = "sprm92-pass-1130"
ASK = "האם את/ה בטוח/ה שברצונך"


def _user(name):
    return User.objects.create_user(username=f"{name}@example.com", email=f"{name}@example.com",
                                    password=PASSWORD)


def _leader(name):
    from matazim.models import Institution, Leader

    inst = Institution.objects.order_by("created_at").first() or Institution.objects.create(name="רשת עתיד")
    return Leader.objects.create(user=_user(name), institution=inst, approved_at=timezone.now())


@pytest.fixture
def leader(db):
    return _leader("leader92")


def _forms_with(html, marker):
    return [f for f in re.findall(r"<form[^>]*>.*?</form>", html, re.S) if marker in f]


def test_each_of_my_classes_has_a_delete_that_asks_first(client, leader):
    from matazim.models import StudyClass

    StudyClass.objects.create(leader=leader, name="ט1", school_name="עתיד רמלה")
    client.force_login(leader.user)
    html = client.get("/matazim/classes/").content.decode()
    forms = _forms_with(html, 'value="delete_class"')
    assert len(forms) == 1
    assert f"{ASK} למחוק את הכיתה ט1?" in forms[0]
    assert "מחיקה</button>" in forms[0]


def test_deleting_a_class_keeps_its_students(client, leader):
    from matazim.models import Student, StudyClass

    cls = StudyClass.objects.create(leader=leader, name="ט2")
    student = Student.objects.create(user=_user("kid92"), leader=leader)
    student.classes.add(cls)
    client.force_login(leader.user)
    resp = client.post("/matazim/classes/", {"action": "delete_class", "class_id": cls.pk})
    assert resp.status_code == 302 and "deleted=1" in resp["Location"]
    assert not StudyClass.objects.filter(pk=cls.pk).exists()
    assert Student.objects.filter(pk=student.pk, leader=leader).exists()
    assert "הכיתה נמחקה" in client.get(resp["Location"]).content.decode()


def test_a_leader_cannot_delete_another_leaders_class(client, leader):
    from matazim.models import StudyClass

    theirs = StudyClass.objects.create(leader=_leader("other92"), name="י1")
    client.force_login(leader.user)
    client.post("/matazim/classes/", {"action": "delete_class", "class_id": theirs.pk})
    assert StudyClass.objects.filter(pk=theirs.pk).exists()


def test_open_class_delete_asks_first(client, leader):
    from matazim import open_class as oc

    cls = oc.create_class(leader.user, "חוג ערב")
    from django.urls import reverse

    client.force_login(leader.user)
    html =client.get(reverse("matazim:open_class", args=[cls.pk])).content.decode()
    forms = _forms_with(html, 'value="archive"')
    assert len(forms) == 1 and f"{ASK} למחוק את הכיתה חוג ערב?" in forms[0]
    assert "מחיקת הכיתה</button>" in forms[0]


def test_shelf_removal_and_own_post_delete_ask_first(client, leader):
    from django.urls import reverse

    from matazim.models import Post

    Post.objects.create(author=leader.user, institution=leader.institution, body="שלום לכולם")
    client.force_login(leader.user)
    html = client.get(reverse("matazim:community")).content.decode()
    forms = _forms_with(html, "/remove/")
    assert forms and all(f"{ASK} למחוק את הפוסט?" in f for f in forms)


def test_every_delete_button_on_the_site_asks_first():
    """A template that offers מחיקה without data-mz-confirm is a delete with no question."""
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent / "templates" / "matazim"
    missing = []
    for path in root.glob("*.html"):
        html = path.read_text(encoding="utf-8")
        for form in re.findall(r"<form[^>]*>.*?</form>", html, re.S):
            button = re.search(r"<button[^>]*>([^<]*)</button>", form)
            if button and button.group(1).strip().startswith("מחיק") and "data-mz-confirm" not in form:
                missing.append(path.name)
    # delete_me has its own, stronger question: the account's email typed in.
    assert [m for m in missing if m != "delete_me.html"] == []


def test_the_confirm_handler_is_in_the_shell():
    from pathlib import Path

    base = (Path(__file__).resolve().parent.parent / "templates" / "matazim" / "base.html").read_text(encoding="utf-8")
    assert 'getAttribute("data-mz-confirm")' in base and "window.confirm" in base


def test_in_a_browser_no_keeps_the_class_and_yes_deletes_it(phone, live_server, transactional_db):  # noqa: F811
    from matazim.models import MemberProfile, StudyClass

    lead = _leader("browser92")
    MemberProfile.objects.update_or_create(user=lead.user, defaults={"welcome_accepted_at": timezone.now()})
    cls = StudyClass.objects.create(leader=lead, name="ט3")
    _signed_in(phone, live_server, lead.user)
    page = phone.new_page()
    seen = []

    page.once("dialog", lambda d: (seen.append(d.message), d.dismiss()))
    page.goto(live_server.url + "/matazim/classes/", wait_until="domcontentloaded")
    page.click('form:has(input[value="delete_class"]) button')
    page.wait_for_timeout(300)
    assert seen and seen[0].startswith(ASK)
    assert StudyClass.objects.filter(pk=cls.pk).exists()

    page.once("dialog", lambda d: d.accept())
    page.click('form:has(input[value="delete_class"]) button')
    page.wait_for_url("**deleted=1")
    assert not StudyClass.objects.filter(pk=cls.pk).exists()
