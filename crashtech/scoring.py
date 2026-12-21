"""What a submission is worth (spec Rule 7.4, 8.4).

Three kinds of challenge, three different answers, and the differences are
the whole product:

- **Completion** pays a flat `points` the moment a team says it worked.
- **Measured** pays by *finishing position* against every other team, so a
  team's score for it moves when somebody else submits a better number.
  That is not a bug, it is what a ranked challenge means, and it is the
  kind the 2026 feedback asked for because a compiler cannot be talked
  into a number.
- **Creativity** pays nothing at all until a judge has graded it
  (Rule 8.2). It has no number to report and nothing a later spot check
  could compare against, so there is no honest tentative value. A team
  cannot report its own originality any more than its own final placing.

Since 2027 (data_model.md §10.1-10.3), two more shapes, both off by
default so nothing that existed moves:

- A measured challenge may have **a bar and a correctness condition**.
  Meeting the bar, with the condition ticked, pays `points`; only those
  who met it take a place on the podium.
- A creativity challenge may pay **by place**: `points` on the team's
  claim that it works, then `rank_points` by the place the judges give.
  The average grade sets the order; a judge may set it by hand. A tie on
  a paying place is never broken here, it waits for a person.

**Everything here is computed.** `Submission.tentative_points` exists as a
cache and is rewritten whenever a challenge's ranking could have moved,
because a stored total for a ranked challenge is stale the instant the
next team submits.
"""

from dataclasses import dataclass, field

from .models import Challenge, EventRole, JudgeGrade, Submission


def qualifies(submission, challenge=None):
    """May this measured submission take a place at all?

    A submission with no reported number is not ranked rather than ranked
    last: it has not attempted the measurement, and giving it a position
    would push a real attempt down. The same holds for a number the team
    has not said was correct (§10.2) and one that missed the bar (§10.1).
    """
    challenge = challenge or submission.challenge
    if submission.reported_value is None or submission.verification == Submission.WITHDRAWN:
        return False
    if challenge.correctness and not submission.claimed_complete:
        return False
    if challenge.qualify_value is not None:
        if challenge.metric_direction == Challenge.HIGHER:
            return submission.reported_value >= challenge.qualify_value
        return submission.reported_value <= challenge.qualify_value
    return True


def _ranked_submissions(challenge):
    """Qualifying submissions to a measured challenge, best first."""
    rows = [s for s in challenge.submissions.all() if qualifies(s, challenge)]
    reverse = challenge.metric_direction == Challenge.HIGHER
    return sorted(rows, key=lambda s: (s.reported_value, -s.pk), reverse=reverse)


def points_for(submission):
    """What this submission is worth right now."""
    challenge = submission.challenge

    if submission.verification == Submission.WITHDRAWN:
        return 0

    if challenge.kind == Challenge.COMPLETION:
        return challenge.points if submission.claimed_complete else 0

    if challenge.kind == Challenge.MEASURED:
        tiers = challenge.rank_points or []
        if not qualifies(submission, challenge):
            return 0
        # `points` is the base for meeting the bar, and means nothing
        # without one: before 2027 it was unused by measured challenges.
        base = challenge.points if challenge.qualify_value is not None else 0
        # A shared place for a shared number. The position is how many
        # submissions are strictly better, so two teams reporting the same
        # Fmax both take the higher tier and the next one down skips a
        # place, which is how every race scores a dead heat. The first
        # version broke the tie on whoever submitted first.
        better = 0
        higher = challenge.metric_direction == Challenge.HIGHER
        for other in _ranked_submissions(challenge):
            if other.pk == submission.pk:
                continue
            if (other.reported_value > submission.reported_value) if higher \
                    else (other.reported_value < submission.reported_value):
                better += 1
        return base + (tiers[better] if better < len(tiers) else 0)

    if challenge.by_placement:
        # §10.3: the base on the team's word, like a completion; the bonus
        # by the place the judges give.
        base = challenge.points if submission.claimed_complete else 0
        place = placement_state(challenge).places.get(submission.pk)
        tiers = challenge.rank_points or []
        bonus = tiers[place - 1] if place and place <= len(tiers) else 0
        return base + bonus

    if challenge.kind == Challenge.CREATIVITY:
        # Rule 8.2: nothing until a human has looked at it. Averaged across
        # judges, because more than one may grade the same submission and
        # the first one to arrive should not decide it.
        grades = [g.grade for g in submission.grades.all()]
        if not grades:
            return 0
        average = sum(grades) / len(grades)
        if challenge.points and challenge.max_grade:
            # The tech lead says what the challenge is worth; the judges
            # say what fraction of it this entry earned. Without the scale
            # a creativity challenge is silently worth `max_grade` and the
            # `points` field on it does nothing, which is the sort of
            # quiet inconsistency that shows up as an argument about the
            # results.
            return int(round(average / challenge.max_grade * challenge.points))
        return int(round(average))

    return 0


@dataclass
class PlacementState:
    """Where a creativity challenge judged by placement stands (§10.3).

    `places` maps a submission's pk to its place (1 is first). Entries level
    on average grade share a place, as in a race; when they share a PAYING
    place they are listed in `ties` and the challenge is not settled until
    a judge sets the order by hand. `missing` names each judge with the
    finalists they have not graded, because an absent grade is not a zero.
    """

    places: dict = field(default_factory=dict)
    by_hand: bool = False
    set_by: object = None
    set_at: object = None
    paying: int = 0
    ties: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    gaps: list = field(default_factory=list)
    ungraded: list = field(default_factory=list)
    averages: dict = field(default_factory=dict)

    @property
    def settled(self):
        return not (self.ties or self.missing or self.gaps or self.ungraded)


def finalists_of(challenge):
    return [
        s for s in challenge.submissions.all().order_by("id")
        if s.is_finalist and s.verification != Submission.WITHDRAWN
    ]


def placement_state(challenge):
    """The order of a creativity challenge judged by placement, worked out.

    Nothing here is stored except a hand order. By grades, the order is the
    average grade, highest first, over the grades that exist. By hand, once
    any finalist has a `placement`, that is the order and it has to cover
    every paying place.
    """
    finalists = finalists_of(challenge)
    paying = min(len(challenge.rank_points or []), len(finalists))
    state = PlacementState(paying=paying)

    hand = [s for s in finalists if s.placement is not None]
    if hand:
        state.by_hand = True
        latest = max(hand, key=lambda s: (s.placed_at or s.created_at, s.pk))
        state.set_by, state.set_at = latest.placed_by, latest.placed_at
        state.places = {s.pk: s.placement for s in hand}
        taken = set(state.places.values())
        state.gaps = [n for n in range(1, paying + 1) if n not in taken]
        return state

    grades = {}
    for row in JudgeGrade.objects.filter(submission__in=finalists).select_related("judge"):
        grades.setdefault(row.submission_id, []).append(row)
    for submission in finalists:
        rows = grades.get(submission.pk)
        if rows:
            state.averages[submission.pk] = sum(r.grade for r in rows) / len(rows)
        else:
            state.ungraded.append(submission)

    judges = [
        role.user for role in EventRole.objects.filter(
            hackathon_id=challenge.hackathon_id, role=EventRole.JUDGE,
        ).select_related("user").order_by("id")
    ]
    for judge in judges:
        todo = [
            s for s in finalists
            if not any(r.judge_id == judge.pk for r in grades.get(s.pk, []))
        ]
        if todo:
            state.missing.append((judge, todo))

    ordered = sorted(
        (s for s in finalists if s.pk in state.averages),
        key=lambda s: (-state.averages[s.pk], s.pk),
    )
    groups = {}
    place, previous = 0, None
    for index, submission in enumerate(ordered):
        average = state.averages[submission.pk]
        if average != previous:
            place, previous = index + 1, average
        state.places[submission.pk] = place
        groups.setdefault(place, []).append(submission)
    state.ties = [
        group for start, group in sorted(groups.items())
        if len(group) > 1 and start <= paying
    ]
    return state


def recompute_challenge(challenge):
    """Rewrite the cached points for every submission to this challenge.

    Called after anything that could move a ranking: a new submission, a
    changed number, a withdrawal, a grade. Cheap, because a challenge has
    as many submissions as the event has teams.
    """
    for submission in challenge.submissions.all():
        value = points_for(submission)
        if submission.tentative_points != value:
            Submission.objects.filter(pk=submission.pk).update(tentative_points=value)


def team_score(team):
    """A team's own total, which they may **always** see (Rule 8.4).

    This is not the leaderboard and is not gated by it. "My points" and
    "where I rank" are different questions, and twenty-four hours of
    submitting into silence is a dropbox rather than a competition.
    """
    return sum(points_for(s) for s in team.submissions.select_related("challenge"))


def leaderboard(hackathon):
    """Every team, best first, as `[(team, points), ...]`.

    Computed, never stored (Rule 8.4): a stored total is a second source of
    truth and goes stale the moment a verification changes a score.

    Ties break on the team that got there first, so a leaderboard is
    stable rather than reshuffling between two equal scores on every
    refresh.
    """
    rows = []
    for team in hackathon.teams.prefetch_related("submissions__challenge", "submissions__grades"):
        rows.append((team, sum(points_for(s) for s in team.submissions.all())))
    return sorted(rows, key=lambda row: (-row[1], row[0].created_at, row[0].pk))


def standings(hackathon):
    """The leaderboard with places, as `[(place, team, points), ...]`.

    Competition ranking: equal points share a place and the next place is
    skipped (1, 1, 3). The order inside a tie is still stable, so the page
    does not reshuffle on refresh, but the order is no longer the result.
    It used to be: two teams level on points became "Winner" and
    "Runner-up" on permanent certificates, decided by who formed their team
    first.
    """
    rows = []
    place = 0
    previous = None
    for index, (team, points) in enumerate(leaderboard(hackathon)):
        if points != previous:
            place = index + 1
            previous = points
        rows.append((place, team, points))
    return rows


def awaiting_judgement(hackathon):
    """Creativity submissions that are shortlisted and not yet graded.

    The publish gate asks this question (Rule 8.5), and so does a judge's
    home screen, so it lives in one place.
    """
    # A challenge judged by placement asks its own question instead
    # (placement_state): a hand order needs no grades at all.
    return Submission.objects.filter(
        challenge__hackathon=hackathon,
        challenge__kind=Challenge.CREATIVITY,
        challenge__judging=Challenge.GRADE,
        is_finalist=True,
    ).exclude(
        pk__in=JudgeGrade.objects.values("submission_id"),
    )


def unshortlisted_creativity_challenges(hackathon):
    """Creativity challenges with submissions but no shortlist at all.

    Publishing without one would mean nobody ever looked at them, which is
    worse than a low score.
    """
    out = []
    for challenge in hackathon.challenges.filter(kind=Challenge.CREATIVITY):
        if challenge.submissions.exists() and not challenge.submissions.filter(is_finalist=True).exists():
            out.append(challenge)
    return out


def disputed(hackathon):
    return Submission.objects.filter(
        challenge__hackathon=hackathon, verification=Submission.DISPUTED,
    )


def top_measured(hackathon, per_challenge=3):
    """The handful of scores that decide the outcome, for the spot check.

    Explicitly not everything: Rule 8.3 says verification is a spot check
    and **left alone is the normal answer**. A screen that lists every
    submission invites judges to check every submission, and then the
    trust model has quietly become the 2026 one it replaced.
    """
    out = []
    for challenge in hackathon.challenges.filter(kind=Challenge.MEASURED):
        for submission in _ranked_submissions(challenge)[:per_challenge]:
            out.append(submission)
    return out
