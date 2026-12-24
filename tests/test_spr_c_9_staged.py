"""SPR-C.9, F-C.9.9: challenges open in stages (data_model.md Â§10.7).

The 2027 planning meeting: challenges are revealed gradually, including an
advanced one in the evening. Avi, 2026-12-23: the creative project opens a
week early, with the kit, so teams can start it at home.

`Challenge.opens_at` null means at kickoff, today's behaviour (mistake 116).
Before its time a challenge is sealed exactly as before kickoff (Rule 7.1):
no title, no count, no submit page. Opened before kickoff, it can be read by
the people on the event, and submissions still wait for the event.
"""

from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from crashtech import next_actions, submissions
from crashtech.models import (
    Challenge, EventRole, Hackathon, Registration, Team, TeamMembership,
)

pytestmark = [pytest.mark.django_db]

HOUR = timedelta(hours=1)


def _event(status):
    now = timezone.now()
    live = status in (Hackathon.LIVE, Hackathon.CLOSED, Hackathon.MUSEUM)
    starts = now - 2 * HOUR if live else now + 7 * 24 * HOUR
    return Hackathon.objects.create(
        name="CrashTech 2027", status=status,
        starts_at=starts, ends_at=starts + 24 * HOUR,
        submission_deadline=starts + 24 * HOUR,
    )


def _user(name):
    return User.objects.create_user(
        username=name, email=f"{name}@example.com", password="crashtech-7781",
        first_name=name.title(),
    )


def _participant(event, name="maya"):
    user = _user(name)
    EventRole.objects.create(hackathon=event, user=user, role=EventRole.PARTICIPANT)
    Registration.objects.create(hackathon=event, user=user, status=Registration.ACCEPTED)
    team = Team.objects.create(hackathon=event, name=f"Team {name}", anon_ordinal=1)
    TeamMembership.objects.create(hackathon=event, team=team, user=user)
    return user


def _lead(event):
    user = _user("lead")
    EventRole.objects.create(hackathon=event, user=user, role=EventRole.TECH_LEAD)
    return user


def _challenge(event, title, opens_at=None, **kwargs):
    return Challenge.objects.create(
        hackathon=event, title=title, kind=Challenge.COMPLETION, points=30,
        brief=f"The brief of {title}.", opens_at=opens_at, **kwargs,
    )


def _page(client, user, event):
    client.force_login(user)
    return client.get(reverse("crashtech:challenges", args=[event.slug])).content.decode()


# ------------------------------------------------------- nothing existing moved


def test_a_challenge_without_an_opening_time_opens_at_kickoff_as_before():
    event = _event(Hackathon.KITS)
    challenge = _challenge(event, "Voice Sniper")
    assert challenge.opens_at is None
    assert not challenge.is_open()
    event.status = Hackathon.LIVE
    event.save()
    assert challenge.is_open()


def test_before_kickoff_a_participant_still_sees_nothing_and_no_count(client):
    event = _event(Hackathon.KITS)
    _challenge(event, "Voice Sniper")
    _challenge(event, "Echo Singer")
    html = _page(client, _participant(event), event)
    assert "Voice Sniper" not in html and "Echo Singer" not in html
    assert " 2 " not in html.replace("<", " <")


# ------------------------------------------------------- during the event


def test_during_the_event_a_challenge_not_yet_open_is_sealed(client):
    event = _event(Hackathon.LIVE)
    _challenge(event, "Voice Sniper")
    _challenge(event, "Digit Race", opens_at=timezone.now() + 5 * HOUR)
    html = _page(client, _participant(event), event)
    assert "Voice Sniper" in html
    assert "Digit Race" not in html
    assert "The brief of Digit Race" not in html


def test_it_opens_by_itself_when_its_time_comes(client):
    event = _event(Hackathon.LIVE)
    _challenge(event, "Digit Race", opens_at=timezone.now() - timedelta(minutes=1))
    html = _page(client, _participant(event), event)
    assert "Digit Race" in html


def test_the_submit_page_of_a_sealed_challenge_is_not_found(client):
    event = _event(Hackathon.LIVE)
    _challenge(event, "Voice Sniper")
    sealed = _challenge(event, "Digit Race", opens_at=timezone.now() + 5 * HOUR)
    client.force_login(_participant(event))
    url = reverse("crashtech:challenge_submit", args=[event.slug, sealed.pk])
    assert client.get(url).status_code == 404
    assert client.post(url, {}).status_code == 404


def test_the_team_card_does_not_count_a_sealed_challenge():
    event = _event(Hackathon.LIVE)
    user = _participant(event)
    _challenge(event, "Voice Sniper")
    _challenge(event, "Digit Race", opens_at=timezone.now() + 5 * HOUR)
    texts = " | ".join(
        action.text
        for _label, actions in next_actions.next_actions_for(user, event)
        for action, _href in actions
    )
    assert "of 1 challenges" in texts
    assert "of 2 challenges" not in texts


def test_staff_see_a_sealed_challenge_with_its_opening_time(client):
    event = _event(Hackathon.LIVE)
    _challenge(event, "Digit Race", opens_at=timezone.now() + 5 * HOUR)
    html = _page(client, _lead(event), event)
    assert "Digit Race" in html
    assert "Opens" in html


# ------------------------------------------------- open before the event (the kit week)


def test_a_challenge_opened_a_week_early_can_be_read_by_the_events_people(client):
    event = _event(Hackathon.KITS)
    _challenge(event, "The Human at the Centre", opens_at=timezone.now() - HOUR)
    _challenge(event, "Voice Sniper")
    html = _page(client, _participant(event), event)
    assert "The Human at the Centre" in html
    assert "Voice Sniper" not in html


def test_the_home_screen_says_an_early_challenge_is_open():
    event = _event(Hackathon.KITS)
    user = _participant(event)
    _challenge(event, "The Human at the Centre", opens_at=timezone.now() - HOUR)
    texts = " | ".join(
        action.text
        for _label, actions in next_actions.next_actions_for(user, event)
        for action, _href in actions
    )
    assert "A challenge is open already" in texts
    assert "The other challenges stay sealed until kickoff" in texts


def test_a_participant_reading_an_early_challenge_is_not_shown_the_staff_warning(client):
    event = _event(Hackathon.KITS)
    _challenge(event, "The Human at the Centre", opens_at=timezone.now() - HOUR)
    html = _page(client, _participant(event), event)
    assert "Not yet visible to participants" not in html


def test_but_not_by_someone_who_is_not_on_the_event(client):
    event = _event(Hackathon.KITS)
    _challenge(event, "The Human at the Centre", opens_at=timezone.now() - HOUR)
    stranger = _user("stranger")
    client.force_login(stranger)
    response = client.get(reverse("crashtech:challenges", args=[event.slug]))
    assert "The Human at the Centre" not in response.content.decode()


def test_an_early_challenge_takes_no_submissions_until_the_event(client):
    event = _event(Hackathon.KITS)
    early = _challenge(event, "The Human at the Centre", opens_at=timezone.now() - HOUR)
    user = _participant(event)
    assert submissions.submit_blocker(user, event, early) == (
        "You can read this challenge now. Submissions open when the event starts."
    )
    client.force_login(user)
    url = reverse("crashtech:challenge_submit", args=[event.slug, early.pk])
    response = client.get(url)
    assert response.status_code == 200
    assert "Submissions open when the event starts" in response.content.decode()


def test_an_early_time_does_not_open_a_challenge_on_an_event_still_in_setup():
    event = _event(Hackathon.SETUP)
    early = _challenge(event, "The Human at the Centre", opens_at=timezone.now() - HOUR)
    assert not early.is_open()


# ------------------------------------------------------- after the event


def test_after_the_event_every_challenge_is_open():
    event = _event(Hackathon.CLOSED)
    late = _challenge(event, "Never reached", opens_at=timezone.now() + 50 * HOUR)
    assert late.is_open()


# ------------------------------------------------------- the editor


def test_the_editor_saves_the_opening_time_in_the_events_zone(client):
    event = _event(Hackathon.KITS)
    challenge = _challenge(event, "Digit Race")
    client.force_login(_lead(event))
    url = reverse("crashtech:challenge_edit", args=[event.slug, challenge.pk])
    client.post(url, {"title": "Digit Race", "kind": Challenge.COMPLETION, "points": "30",
                      "opens_at": "2027-04-08T20:00"})
    challenge.refresh_from_db()
    local = timezone.localtime(challenge.opens_at, event.tz)
    assert (local.year, local.month, local.day, local.hour, local.minute) == (2027, 4, 8, 20, 0)

    client.post(url, {"title": "Digit Race", "kind": Challenge.COMPLETION, "points": "30",
                      "opens_at": ""})
    challenge.refresh_from_db()
    assert challenge.opens_at is None


def test_the_editor_shows_the_field_and_says_what_empty_means(client):
    event = _event(Hackathon.KITS)
    challenge = _challenge(event, "Digit Race")
    client.force_login(_lead(event))
    html = client.get(reverse("crashtech:challenge_edit", args=[event.slug, challenge.pk])).content.decode()
    assert 'name="opens_at"' in html
    assert "Empty: opens at kickoff" in html
