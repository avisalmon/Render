"""SPR-C.9, F-C.9.10: a number of places (data_model.md §10.7).

`Hackathon.capacity` null means no limit, today's behaviour (mistake 116).
When the accepted registrations reach it, the event page says it is full,
an admin cannot accept more, and new applications stay `applied`: that is
the waiting list, no new status.
"""

from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from crashtech.models import EventRole, Hackathon, Registration

pytestmark = [pytest.mark.django_db]

DAY = timedelta(days=1)


def _event(capacity=None):
    starts = timezone.now() + 14 * DAY
    return Hackathon.objects.create(
        name="CrashTech 2027", status=Hackathon.PUBLISHED, capacity=capacity,
        starts_at=starts, ends_at=starts + DAY, submission_deadline=starts + DAY,
    )


def _user(name):
    return User.objects.create_user(
        username=name, email=f"{name}@example.com", password="crashtech-7781",
        first_name=name.title(),
    )


def _admin(event):
    user = _user("admin")
    EventRole.objects.create(hackathon=event, user=user, role=EventRole.ADMIN)
    return user


def _applied(event, name):
    return Registration.objects.create(hackathon=event, user=_user(name))


def _accepted(event, name):
    reg = _applied(event, name)
    reg.status = Registration.ACCEPTED
    reg.save()
    EventRole.objects.create(hackathon=event, user=reg.user, role=EventRole.PARTICIPANT)
    return reg


# ------------------------------------------------------------------ model


def test_no_capacity_means_no_limit():
    event = _event()
    for i in range(5):
        _accepted(event, f"p{i}")
    assert event.capacity is None
    assert event.places_left is None
    assert event.is_full is False


def test_places_left_counts_only_accepted():
    event = _event(capacity=3)
    _accepted(event, "a")
    _applied(event, "b")
    declined = _applied(event, "c")
    declined.status = Registration.DECLINED
    declined.save()
    assert event.places_left == 2
    assert event.is_full is False


def test_full_when_accepted_reaches_capacity():
    event = _event(capacity=2)
    _accepted(event, "a")
    _accepted(event, "b")
    assert event.places_left == 0
    assert event.is_full is True


def test_a_capacity_lowered_below_the_accepted_is_full_not_negative():
    event = _event(capacity=3)
    for name in "abc":
        _accepted(event, name)
    event.capacity = 1
    event.save()
    assert event.places_left == 0
    assert event.is_full is True


# ---------------------------------------------------------------- the admin


def test_admin_cannot_accept_past_capacity(client):
    event = _event(capacity=1)
    _accepted(event, "a")
    waiting = _applied(event, "b")
    client.force_login(_admin(event))
    response = client.post(
        reverse("crashtech:registrations", args=[event.slug]),
        {"registration": waiting.pk, "decision": "accepted"}, follow=True,
    )
    waiting.refresh_from_db()
    assert waiting.status == Registration.APPLIED
    assert not event.roles.filter(user=waiting.user, role=EventRole.PARTICIPANT).exists()
    assert "full" in response.content.decode().lower()


def test_admin_can_still_decline_when_full(client):
    event = _event(capacity=1)
    _accepted(event, "a")
    waiting = _applied(event, "b")
    client.force_login(_admin(event))
    client.post(
        reverse("crashtech:registrations", args=[event.slug]),
        {"registration": waiting.pk, "decision": "declined"},
    )
    waiting.refresh_from_db()
    assert waiting.status == Registration.DECLINED


def test_admin_accepts_up_to_the_last_place(client):
    event = _event(capacity=2)
    _accepted(event, "a")
    waiting = _applied(event, "b")
    client.force_login(_admin(event))
    client.post(
        reverse("crashtech:registrations", args=[event.slug]),
        {"registration": waiting.pk, "decision": "accepted"},
    )
    waiting.refresh_from_db()
    assert waiting.status == Registration.ACCEPTED


def test_a_withdrawal_frees_the_place_for_the_next(client):
    event = _event(capacity=1)
    first = _accepted(event, "a")
    waiting = _applied(event, "b")
    first.status = Registration.WITHDRAWN
    first.save()
    client.force_login(_admin(event))
    client.post(
        reverse("crashtech:registrations", args=[event.slug]),
        {"registration": waiting.pk, "decision": "accepted"},
    )
    waiting.refresh_from_db()
    assert waiting.status == Registration.ACCEPTED


def test_applications_screen_shows_places_and_waiting_list(client):
    event = _event(capacity=1)
    _accepted(event, "a")
    _applied(event, "b")
    client.force_login(_admin(event))
    body = client.get(reverse("crashtech:registrations", args=[event.slug])).content.decode()
    assert "1 of 1 places taken" in body
    assert "Waiting list" in body
    # The accept button is gone while full, so nobody presses it for nothing.
    assert 'value="accepted"' not in body


def test_applications_screen_without_capacity_says_nothing_about_places(client):
    event = _event()
    _applied(event, "b")
    client.force_login(_admin(event))
    body = client.get(reverse("crashtech:registrations", args=[event.slug])).content.decode()
    assert "places taken" not in body
    assert 'value="accepted"' in body


def test_settings_save_and_clear_capacity(client):
    event = _event()
    admin = _admin(event)
    client.force_login(admin)
    url = reverse("crashtech:settings", args=[event.slug])
    form = {
        "name": event.name,
        "starts_at": timezone.localtime(event.starts_at, event.tz).strftime("%Y-%m-%dT%H:%M"),
        "ends_at": timezone.localtime(event.ends_at, event.tz).strftime("%Y-%m-%dT%H:%M"),
        "submission_deadline": timezone.localtime(
            event.submission_deadline, event.tz).strftime("%Y-%m-%dT%H:%M"),
        "timezone_name": event.timezone_name,
        "team_size_max": "2", "kits_per_team": "1",
        "leaderboard_visibility": event.leaderboard_visibility,
        "capacity": "60",
    }
    client.post(url, form)
    event.refresh_from_db()
    assert event.capacity == 60
    form["capacity"] = ""
    client.post(url, form)
    event.refresh_from_db()
    assert event.capacity is None


def test_settings_ignore_a_capacity_of_zero_or_nonsense(client):
    event = _event(capacity=40)
    client.force_login(_admin(event))
    url = reverse("crashtech:settings", args=[event.slug])
    base = {
        "name": event.name,
        "starts_at": timezone.localtime(event.starts_at, event.tz).strftime("%Y-%m-%dT%H:%M"),
        "ends_at": timezone.localtime(event.ends_at, event.tz).strftime("%Y-%m-%dT%H:%M"),
        "submission_deadline": timezone.localtime(
            event.submission_deadline, event.tz).strftime("%Y-%m-%dT%H:%M"),
        "timezone_name": event.timezone_name,
        "team_size_max": "2", "kits_per_team": "1",
        "leaderboard_visibility": event.leaderboard_visibility,
    }
    for bad in ("0", "-3", "many"):
        client.post(url, {**base, "capacity": bad})
        event.refresh_from_db()
        assert event.capacity == 40


# --------------------------------------------------------------- the public


def test_event_page_says_full_and_still_takes_applications(client):
    event = _event(capacity=1)
    _accepted(event, "a")
    client.force_login(_user("newcomer"))
    body = client.get(reverse("crashtech:event_home", args=[event.slug])).content.decode()
    assert "The event is full" in body
    assert "Join the waiting list" in body


def test_applying_when_full_lands_on_the_waiting_list(client):
    event = _event(capacity=1)
    _accepted(event, "a")
    user = _user("newcomer")
    client.force_login(user)
    response = client.post(reverse("crashtech:apply", args=[event.slug]), follow=True)
    reg = event.registrations.get(user=user)
    assert reg.status == Registration.APPLIED
    assert "waiting list" in response.content.decode().lower()


def test_an_applicant_sees_they_are_on_the_waiting_list(client):
    event = _event(capacity=1)
    _accepted(event, "a")
    reg = _applied(event, "b")
    client.force_login(reg.user)
    body = client.get(reverse("crashtech:event_home", args=[event.slug])).content.decode()
    assert "On the waiting list" in body


def test_an_accepted_person_does_not_see_full(client):
    event = _event(capacity=1)
    reg = _accepted(event, "a")
    client.force_login(reg.user)
    body = client.get(reverse("crashtech:event_home", args=[event.slug])).content.decode()
    assert "The event is full" not in body
    assert "waiting list" not in body.lower()


def test_no_capacity_event_page_is_as_before(client):
    event = _event()
    client.force_login(_user("newcomer"))
    body = client.get(reverse("crashtech:event_home", args=[event.slug])).content.decode()
    assert "Apply to take part" in body
    assert "The event is full" not in body
    assert "waiting list" not in body.lower()
