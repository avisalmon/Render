"""SPR-M.95 - Lital, 2026-12-13: a school got Render's 502 adding its students.

"יש בעיה בית ספר יהוד מונסון ניסה להכניס את התלמידים וזה הראב להם שגיאה"

The welcome mails of the manual add (REQ-M.234) went out one by one inside the
request, each allowed 30 seconds at the provider. Now each mail has a short
timeout and all of them together a budget; past it, the student is still in
the class and the leader gets the link instead.
"""

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.utils import timezone

URL = "/matazim/leader/add-students/"


@pytest.fixture
def leader(db):
    from matazim.models import Institution, Leader

    inst = Institution.objects.order_by("created_at").first() or Institution.objects.create(name="רשת עתיד")
    user = User.objects.create_user(username="leader95@example.com", email="leader95@example.com",
                                    password="sprm95-pass-1213")
    return Leader.objects.create(user=user, institution=inst, approved_at=timezone.now())


def test_past_the_budget_every_student_is_still_added_and_the_leader_gets_the_links(
        client, leader, monkeypatch):
    from matazim import manual_views
    from matazim.models import Student

    now = [0.0]

    def clock():
        now[0] += 25.0  # a slow provider: each look at the clock is 25 seconds later
        return now[0]

    monkeypatch.setattr(manual_views, "_clock", clock)
    lines = "\n".join(f"תלמיד {i}, kid95_{i}@example.com" for i in range(5))
    client.force_login(leader.user)
    resp = client.post(URL, {"lines": lines})
    html = resp.content.decode()

    assert resp.status_code == 200
    assert Student.objects.filter(leader=leader).count() == 5
    assert 0 < len(mail.outbox) < 5  # mails stopped once the budget was spent
    assert html.count('data-outcome="created"') == 5
    assert html.count("/matazim/first-entry/") >= 5
    assert "המייל לא נשלח. שלחו לתלמיד/ה את הקישור הזה:" in html


def test_each_mail_gets_a_short_timeout_at_the_provider(client, leader, monkeypatch):
    from django.core import mail as django_mail

    from matazim import manual_views

    seen = []
    real = django_mail.get_connection

    def spy(*args, **kwargs):
        seen.append(kwargs.get("requests_timeout"))
        return real(*args, **kwargs)

    monkeypatch.setattr(django_mail, "get_connection", spy)
    client.force_login(leader.user)
    client.post(URL, {"lines": "נועה, noa95@example.com"})
    assert manual_views.MAIL_TIMEOUT <= 10
    assert manual_views.MAIL_TIMEOUT in seen
    assert len(mail.outbox) == 1


def test_a_provider_error_is_not_fatal(client, leader, monkeypatch):
    from django.core import mail as django_mail

    from matazim.models import Student

    def broken(*args, **kwargs):
        raise TimeoutError("provider is slow")

    monkeypatch.setattr(django_mail, "get_connection", broken)
    client.force_login(leader.user)
    resp = client.post(URL, {"lines": "דן, dan95@example.com\nרון, ron95@example.com"})
    assert resp.status_code == 200
    assert Student.objects.filter(leader=leader).count() == 2
    assert "המייל לא נשלח" in resp.content.decode()
