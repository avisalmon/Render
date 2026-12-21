"""SPR-C.9, the scoring changes: F-C.9.1 and F-C.9.2 (data_model.md §10.1-10.3).

Three shapes the 2026 Technion event used and the model could not hold:

- **A qualifying bar, then a podium** (measured). Speed Loopback paid 50
  for beating 2,600 ms with a correct checksum, then +200 / +150 / +100
  for the three fastest. Only qualifiers take a place.
- **A correctness condition** (measured). A number counts only when the
  team ticks that it was correct, stored in `claimed_complete`.
- **Places for creativity** (Avi, 2026-12-20: "C with A as fallback", for
  creativity only). The average grade decides the order; a judge may set
  the whole order by hand; a tie on a paying place waits for a person; a
  judge who has not graded is named, never counted as zero.

Every new field defaults to today's behaviour (mistake 116), so the first
tests here pin that nothing existing moved.
"""

from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from crashtech import judging, scoring
from crashtech.models import (
    Challenge, EventRole, Hackathon, JudgeGrade, Registration, Submission,
    Team, TeamMembership,
)

pytestmark = [pytest.mark.django_db]


def _event(status=Hackathon.CLOSED):
    now = timezone.now()
    return Hackathon.objects.create(
        name="CrashTech VLSI 2027", status=status,
        starts_at=now - timezone.timedelta(hours=26),
        ends_at=now - timezone.timedelta(hours=2),
        submission_deadline=now - timezone.timedelta(hours=2),
    )


def _user(email):
    return User.objects.create_user(
        username=email.split("@")[0], email=email, password="crashtech-7781",
        first_name=email.split("@")[0].title(),
    )


def _with_role(event, email, role):
    user = _user(email)
    EventRole.objects.create(hackathon=event, user=user, role=role)
    return user


def _team(event, name, ordinal):
    team = Team.objects.create(hackathon=event, name=name, anon_ordinal=ordinal)
    user = _with_role(event, f"{name.lower()}@example.com", EventRole.PARTICIPANT)
    Registration.objects.create(hackathon=event, user=user, status=Registration.ACCEPTED)
    TeamMembership.objects.create(hackathon=event, team=team, user=user)
    return team


def _loopback(event, **kwargs):
    """2026 Speed Loopback, as data_model.md §10.1 writes it out."""
    defaults = dict(
        hackathon=event, title="Speed Loopback", kind=Challenge.MEASURED,
        points=50, qualify_value=Decimal("2600"), metric_name="Round trip",
        metric_unit="ms", metric_direction=Challenge.LOWER,
        rank_points=[200, 150, 100], visible=True,
    )
    defaults.update(kwargs)
    return Challenge.objects.create(**defaults)


def _entries(event, challenge, values, correct=True):
    out = []
    for i, value in enumerate(values, start=1):
        team = _team(event, f"Team{i}", i)
        out.append(Submission.objects.create(
            challenge=challenge, team=team,
            reported_value=None if value is None else Decimal(str(value)),
            claimed_complete=correct,
        ))
    return out


# ------------------------------------------------- nothing existing moved


def test_a_new_challenge_has_no_bar_no_condition_and_is_graded():
    event = _event()
    challenge = Challenge.objects.create(hackathon=event, title="Plain")
    assert challenge.qualify_value is None
    assert challenge.correctness == ""
    assert challenge.judging == Challenge.GRADE


def test_without_a_bar_a_measured_challenge_pays_by_position_as_before():
    event = _event()
    challenge = _loopback(event, qualify_value=None, points=0)
    a, b, c = _entries(event, challenge, [400, 900, 5000], correct=False)
    assert [scoring.points_for(s) for s in (a, b, c)] == [200, 150, 100]


def test_a_graded_creativity_challenge_still_pays_in_proportion():
    event = _event()
    challenge = Challenge.objects.create(
        hackathon=event, title="Art", kind=Challenge.CREATIVITY,
        points=40, max_grade=10, visible=True,
    )
    team = _team(event, "Alpha", 1)
    entry = Submission.objects.create(challenge=challenge, team=team, is_finalist=True)
    judge = _with_role(event, "judge@example.com", EventRole.JUDGE)
    JudgeGrade.objects.create(submission=entry, judge=judge, grade=5)
    assert scoring.points_for(entry) == 20


# ------------------------------------------------ F-C.9.1 the bar, the podium


def test_the_worked_example_from_the_data_model():
    """§10.1: teams at 410, 950, 950, 2400 and 3100 ms score 250, 200, 200,
    50 and 0. The tie shares second; 2400 qualifies but is fourth."""
    event = _event()
    challenge = _loopback(event)
    entries = _entries(event, challenge, [410, 950, 950, 2400, 3100])
    assert [scoring.points_for(s) for s in entries] == [250, 200, 200, 50, 0]


def test_a_place_is_counted_among_qualifiers_only():
    """A team over the bar takes no place, so it cannot push a qualifier
    off the podium even when its number would sort ahead in the other
    direction."""
    event = _event()
    challenge = _loopback(
        event, metric_direction=Challenge.HIGHER, qualify_value=Decimal("100"),
    )
    slow, fast = _entries(event, challenge, [50, 120])
    assert scoring.points_for(slow) == 0
    assert scoring.points_for(fast) == 250


def test_meeting_the_bar_exactly_qualifies():
    event = _event()
    challenge = _loopback(event)
    (entry,) = _entries(event, challenge, [2600])
    assert scoring.points_for(entry) == 250


def test_a_bar_with_no_podium_pays_the_base_only():
    event = _event()
    challenge = _loopback(event, rank_points=[])
    a, b = _entries(event, challenge, [400, 3000])
    assert (scoring.points_for(a), scoring.points_for(b)) == (50, 0)


def test_no_number_reported_takes_no_place():
    event = _event()
    challenge = _loopback(event)
    blank, real = _entries(event, challenge, [None, 900])
    assert scoring.points_for(blank) == 0
    assert scoring.points_for(real) == 250


def test_the_spot_check_offers_qualifiers_only():
    """The scores that decide the outcome are the qualifiers' (Rule 8.3)."""
    event = _event()
    challenge = _loopback(event)
    a, b = _entries(event, challenge, [400, 3000])
    assert judging.spot_check_queue(event) == [a]


# ----------------------------------------------- F-C.9.1 correctness (§10.2)


def test_with_a_condition_an_unticked_number_is_not_ranked():
    event = _event()
    challenge = _loopback(event, correctness="checksum matches")
    entries = _entries(event, challenge, [300], correct=False)
    entries += _entries_more(event, challenge, [900], start=2)
    assert scoring.points_for(entries[0]) == 0
    assert scoring.points_for(entries[1]) == 250


def _entries_more(event, challenge, values, start):
    out = []
    for i, value in enumerate(values, start=start):
        team = _team(event, f"Late{i}", i)
        out.append(Submission.objects.create(
            challenge=challenge, team=team,
            reported_value=Decimal(str(value)), claimed_complete=True,
        ))
    return out


def test_without_a_condition_the_tick_does_not_matter_for_a_ranking():
    event = _event()
    challenge = _loopback(event, qualify_value=None, points=0)
    (entry,) = _entries(event, challenge, [300], correct=False)
    assert scoring.points_for(entry) == 200


def test_the_submit_screen_names_the_condition_and_the_bar(client):
    event = _event(status=Hackathon.LIVE)
    now = timezone.now()
    Hackathon.objects.filter(pk=event.pk).update(
        starts_at=now - timezone.timedelta(hours=2),
        ends_at=now + timezone.timedelta(hours=22),
        submission_deadline=now + timezone.timedelta(hours=22),
    )
    challenge = _loopback(event, correctness="checksum matches")
    team = _team(event, "Alpha", 1)
    member = team.memberships.first().user
    client.force_login(member)
    body = client.get(
        f"/crashtech/e/{event.slug}/challenges/{challenge.pk}/submit/"
    ).content.decode()
    assert "checksum matches" in body
    assert "2600" in body
    assert 'name="claimed_complete"' in body


def test_the_editor_saves_the_bar_and_the_condition(client):
    event = _event(status=Hackathon.SETUP)
    lead = _with_role(event, "lead@example.com", EventRole.TECH_LEAD)
    client.force_login(lead)
    client.post(f"/crashtech/e/{event.slug}/challenges/new/", {
        "title": "Speed Loopback", "kind": Challenge.MEASURED, "points": "50",
        "metric_name": "Round trip", "metric_unit": "ms",
        "metric_direction": Challenge.LOWER, "rank_points": "200, 150, 100",
        "qualify_value": "2,600", "correctness": "checksum matches",
    })
    challenge = Challenge.objects.get(hackathon=event)
    assert challenge.qualify_value == Decimal("2600")
    assert challenge.correctness == "checksum matches"
    assert challenge.rank_points == [200, 150, 100]


def test_an_empty_bar_saves_as_no_bar(client):
    event = _event(status=Hackathon.SETUP)
    lead = _with_role(event, "lead@example.com", EventRole.TECH_LEAD)
    client.force_login(lead)
    client.post(f"/crashtech/e/{event.slug}/challenges/new/", {
        "title": "Fmax", "kind": Challenge.MEASURED, "qualify_value": "",
    })
    assert Challenge.objects.get(hackathon=event).qualify_value is None


# ------------------------------------------- F-C.9.2 creativity by places


def _game(event, **kwargs):
    """2026 PC Retro Game: 100 for working, then judges' places."""
    defaults = dict(
        hackathon=event, title="Retro Game", kind=Challenge.CREATIVITY,
        judging=Challenge.PLACEMENT, points=100, max_grade=10,
        rank_points=[250, 200, 150], visible=True,
    )
    defaults.update(kwargs)
    return Challenge.objects.create(**defaults)


def _finalists(event, challenge, n, working=True):
    return [
        Submission.objects.create(
            challenge=challenge, team=_team(event, f"Game{i}", i),
            is_finalist=True, claimed_complete=working,
        )
        for i in range(1, n + 1)
    ]


def _grade(judge, entries, grades):
    for entry, value in zip(entries, grades):
        JudgeGrade.objects.create(submission=entry, judge=judge, grade=value)


def test_placement_pays_the_base_on_the_claim_before_any_judging():
    event = _event()
    challenge = _game(event)
    working, not_yet = _finalists(event, challenge, 2)
    Submission.objects.filter(pk=not_yet.pk).update(claimed_complete=False)
    not_yet.refresh_from_db()
    assert scoring.points_for(working) == 100
    assert scoring.points_for(not_yet) == 0


def test_the_average_grade_sets_the_places():
    event = _event()
    challenge = _game(event)
    a, b, c, d = _finalists(event, challenge, 4)
    j1 = _with_role(event, "j1@example.com", EventRole.JUDGE)
    j2 = _with_role(event, "j2@example.com", EventRole.JUDGE)
    _grade(j1, [a, b, c, d], [6, 9, 7, 2])
    _grade(j2, [a, b, c, d], [8, 9, 5, 3])
    state = scoring.placement_state(challenge)
    assert state.places == {b.pk: 1, a.pk: 2, c.pk: 3, d.pk: 4}
    assert state.by_hand is False
    assert state.settled is True
    assert [scoring.points_for(s) for s in (a, b, c, d)] == [300, 350, 250, 100]


def test_a_judge_who_has_not_graded_is_named_not_counted_as_zero():
    event = _event()
    challenge = _game(event)
    a, b = _finalists(event, challenge, 2)
    j1 = _with_role(event, "j1@example.com", EventRole.JUDGE)
    j2 = _with_role(event, "j2@example.com", EventRole.JUDGE)
    _grade(j1, [a, b], [6, 8])
    _grade(j2, [a], [9])
    state = scoring.placement_state(challenge)
    # b's average is 8 from one judge, not (8 + 0) / 2.
    assert state.places == {a.pk: 2, b.pk: 1}
    assert [(judge, [s.pk for s in todo]) for judge, todo in state.missing] == [(j2, [b.pk])]
    assert state.settled is False


def test_a_tie_on_a_paying_place_waits_for_a_judge():
    event = _event()
    challenge = _game(event)
    a, b, c = _finalists(event, challenge, 3)
    judge = _with_role(event, "j1@example.com", EventRole.JUDGE)
    _grade(judge, [a, b, c], [9, 7, 7])
    state = scoring.placement_state(challenge)
    assert [sorted(s.pk for s in group) for group in state.ties] == [sorted([b.pk, c.pk])]
    assert state.settled is False
    blockers = [b_.text for b_ in judging.publish_blockers(event)]
    assert any("tied" in text and "Retro Game" in text for text in blockers)


def test_a_tie_below_the_paying_places_does_not_block():
    event = _event()
    challenge = _game(event, rank_points=[250])
    a, b, c = _finalists(event, challenge, 3)
    judge = _with_role(event, "j1@example.com", EventRole.JUDGE)
    _grade(judge, [a, b, c], [9, 7, 7])
    assert scoring.placement_state(challenge).settled is True


def test_a_judge_can_set_the_whole_order_by_hand():
    event = _event()
    challenge = _game(event)
    a, b, c = _finalists(event, challenge, 3)
    judge = _with_role(event, "j1@example.com", EventRole.JUDGE)
    _grade(judge, [a, b, c], [9, 7, 7])
    judging.set_placement(challenge, judge, [c.pk, a.pk, b.pk])
    state = scoring.placement_state(challenge)
    assert state.by_hand is True
    assert state.set_by == judge
    assert state.places == {c.pk: 1, a.pk: 2, b.pk: 3}
    assert state.settled is True
    c.refresh_from_db()
    assert c.tentative_points == 350
    assert not judging.publish_blockers(event)


def test_a_hand_order_needs_no_grades_at_all():
    """The panel conferred instead of grading. Publishing is not held for
    grades nobody is going to give."""
    event = _event()
    challenge = _game(event)
    a, b, c = _finalists(event, challenge, 3)
    judge = _with_role(event, "j1@example.com", EventRole.JUDGE)
    judging.set_placement(challenge, judge, [b.pk, a.pk, c.pk])
    assert not judging.publish_blockers(event)


def test_a_hand_order_must_cover_every_paying_place():
    event = _event()
    challenge = _game(event)
    a, b, c = _finalists(event, challenge, 3)
    judge = _with_role(event, "j1@example.com", EventRole.JUDGE)
    with pytest.raises(judging.JudgingError):
        judging.set_placement(challenge, judge, [a.pk])


def test_clearing_the_hand_order_returns_to_the_grades():
    event = _event()
    challenge = _game(event)
    a, b, c = _finalists(event, challenge, 3)
    judge = _with_role(event, "j1@example.com", EventRole.JUDGE)
    _grade(judge, [a, b, c], [9, 8, 7])
    judging.set_placement(challenge, judge, [c.pk, b.pk, a.pk])
    judging.clear_placement(challenge)
    state = scoring.placement_state(challenge)
    assert state.by_hand is False
    assert state.places == {a.pk: 1, b.pk: 2, c.pk: 3}
    assert Submission.objects.filter(challenge=challenge, placement__isnull=False).count() == 0


def test_only_finalists_can_be_placed():
    event = _event()
    challenge = _game(event)
    a, b, c = _finalists(event, challenge, 3)
    outsider = Submission.objects.create(
        challenge=challenge, team=_team(event, "Outside", 9), claimed_complete=True,
    )
    judge = _with_role(event, "j1@example.com", EventRole.JUDGE)
    with pytest.raises(judging.JudgingError):
        judging.set_placement(challenge, judge, [outsider.pk, a.pk, b.pk])


def test_placing_waits_for_the_close():
    """Rule 8.1 holds for places as for grades."""
    event = _event(status=Hackathon.LIVE)
    challenge = _game(event)
    a, b, c = _finalists(event, challenge, 3)
    judge = _with_role(event, "j1@example.com", EventRole.JUDGE)
    with pytest.raises(judging.JudgingError):
        judging.set_placement(challenge, judge, [a.pk, b.pk, c.pk])


def test_placement_is_for_creativity_only(client):
    """Avi, 2026-12-20: completion and measured are decided on the bench
    and by the number, never by the judges' opinion."""
    event = _event(status=Hackathon.SETUP)
    lead = _with_role(event, "lead@example.com", EventRole.TECH_LEAD)
    client.force_login(lead)
    client.post(f"/crashtech/e/{event.slug}/challenges/new/", {
        "title": "Blink", "kind": Challenge.COMPLETION, "judging": Challenge.PLACEMENT,
    })
    assert Challenge.objects.get(hackathon=event).judging == Challenge.GRADE


def test_the_editor_saves_placement_and_the_place_points(client):
    event = _event(status=Hackathon.SETUP)
    lead = _with_role(event, "lead@example.com", EventRole.TECH_LEAD)
    client.force_login(lead)
    client.post(f"/crashtech/e/{event.slug}/challenges/new/", {
        "title": "Retro Game", "kind": Challenge.CREATIVITY, "points": "100",
        "judging": Challenge.PLACEMENT, "place_points": "250 200 150 150 150",
    })
    challenge = Challenge.objects.get(hackathon=event)
    assert challenge.judging == Challenge.PLACEMENT
    assert challenge.rank_points == [250, 200, 150, 150, 150]


def test_the_shortlist_screen_shows_the_places_and_who_is_missing(client):
    event = _event()
    challenge = _game(event)
    a, b = _finalists(event, challenge, 2)
    j1 = _with_role(event, "j1@example.com", EventRole.JUDGE)
    _with_role(event, "j2@example.com", EventRole.JUDGE)
    _grade(j1, [a, b], [6, 8])
    client.force_login(j1)
    body = client.get(
        f"/crashtech/e/{event.slug}/judging/{challenge.pk}/shortlist/"
    ).content.decode()
    assert "Places" in body
    assert "J2" in body  # the judge still to grade, by name
    assert "Set the order by hand" in body


def test_the_shortlist_screen_sets_and_clears_a_hand_order(client):
    event = _event()
    challenge = _game(event)
    a, b, c = _finalists(event, challenge, 3)
    judge = _with_role(event, "j1@example.com", EventRole.JUDGE)
    client.force_login(judge)
    url = f"/crashtech/e/{event.slug}/judging/{challenge.pk}/shortlist/"
    client.post(url, {
        "set_places": "1", f"place_{a.pk}": "2", f"place_{b.pk}": "3", f"place_{c.pk}": "1",
    })
    assert scoring.placement_state(challenge).places == {c.pk: 1, a.pk: 2, b.pk: 3}
    client.post(url, {"clear_places": "1"})
    assert scoring.placement_state(challenge).by_hand is False


def test_two_entries_cannot_share_a_hand_place():
    from django.db import IntegrityError, transaction

    event = _event()
    challenge = _game(event)
    a, b = _finalists(event, challenge, 2)
    Submission.objects.filter(pk=a.pk).update(placement=1)
    with pytest.raises(IntegrityError), transaction.atomic():
        Submission.objects.filter(pk=b.pk).update(placement=1)
