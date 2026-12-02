"""המסלול שלי — the member's own screen.

REQ-M.12, and REQ-M.5a is its acceptance test, in Litala's words: *every member
sees immediately where they are, what they have completed, and what their next
task is.*

Until this, the teenager the whole programme exists for was the only role
without a screen of their own. Their leader could see their progress through
both Scratch courses; they could not.

**Everything here is read through the modules SPR-M.8 built**, never computed
locally. This screen and the leader's roster answer the same question from
opposite ends, and a member told they have finished four lessons while their
leader is told three is not a cosmetic bug: it is the product lying to one of
them, and neither would know. One source is the only defence that holds.

**What is deliberately absent.** REQ-M.12 as originally written promised cards
for the next submission due, the next יום שיא, and new feedback. None of those
have models (REQ-M.19, REQ-M.27), so they are not here. An empty card that will
never fill is worse than no card, because it teaches the reader that the screen
does not know things.
"""

from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import render

from .certification import eligibility, eligibility_for_user
from .content import FUNNEL, REQUIRED_COURSE_SLUGS
from .gate import graduate_gated
from .models import Student
from .progress import JustAUser, cohort_progress, track_summary
from .views import member_profile, shell

LOGIN_URL = "/matazim/login/"

# Which funnel stage a member is standing on, given their status. The funnel is
# the programme's five public stages (§4.7) and `Student.status` is the record;
# this is the one place they are joined, so the mapping cannot drift into two.
STAGE_FOR_STATUS = {
    Student.APPLIED: "apply",
    Student.IN_TRAINING: "learn",
    Student.PROJECT_SUBMITTED: "create",
    Student.CERTIFIED: "teach",
    Student.ALUMNUS: "impact",
}


def _current_stage(student, profile):
    """Where they are standing now.

    Somebody with no `Student` row has not joined anyone yet, which is a normal
    state (REQ-M.65) and is still a position on the path: they are at מתמיינים,
    either taking the entrance test or looking for a leader.
    """
    if student is None:
        return "apply"
    return STAGE_FOR_STATUS.get(student.status, "apply")


def _next_step(profile, student, state, per_course):
    """The one sentence a member actually acts on (REQ-M.5a).

    Ordered the way the programme is ordered, so the answer is always the
    earliest thing still open rather than a list of everything outstanding. A
    teenager given five things to do does none of them.
    """
    # REQ-M.177 — neither the test nor a leader comes first any more. Learning
    # is open to anyone who registered, so the earliest thing open is a course,
    # and the test and the code are waited for below, never in front of it.
    # Waiting on somebody else's decision is deliberately *not* checked here,
    # above the courses (SPR-M.43).
    #
    # It used to be: a member whose join request was pending got "לחכות
    # לאישור", no button, and "ברגע שיאשרו, תוכלו להתחיל". Measured on the
    # real screen, that left the whole page with no action on it at all, at the
    # stage where a teenager most needs one.
    #
    # It was also untrue. The הדרכות are open to them right then, and the panel
    # directly underneath was showing 6/19 in סקראץ' 1 while the card told them
    # to sit and wait for permission to begin. The programme says so itself:
    # "כל מה שתלמדו נשמר ונספר לכם, גם אם למדתם לפני שהצטרפתם".
    #
    # So the wait is context, not a task. It stays on המוביל/ה שלי, which says
    # who was asked and that an answer is outstanding, and the next step is the
    # earliest thing actually open to them.

    # The earliest unfinished required course, named the way a reader would.
    for slug in REQUIRED_COURSE_SLUGS:
        if slug in state.missing_courses:
            row = per_course.get(slug) or {}
            title = row.get("title", slug)
            done, total = row.get("done", 0), row.get("total", 0)
            # "Continue" to somebody who has not started is the kind of small
            # wrongness that makes a screen feel like it is not looking at you.
            started = done > 0
            return {
                "text": f"{'להמשיך' if started else 'להתחיל'} ב{title}",
                # REQ-M.13 — somewhere to actually go. This was None, so the
                # card told a member what to do next and rendered no button:
                # the screen the spec calls the product was a dead end.
                "where": "matazim:learn_course",
                "where_args": [slug],
                "course": slug,
                "why": (
                    f"{done} מתוך {total} שיעורים. בסוף ההדרכה מקבלים תעודה."
                    if started
                    else f"{total} שיעורים, ובסוף מקבלים תעודה."
                ),
            }

    # Reached only once the learning is done, which is the point at which the
    # wait really is the next thing rather than an interruption of it.
    if student is not None and student.leader is None and student.pending_leader is not None:
        return {
            "text": "לחכות לאישור",
            "where": None,
            "why": f"סיימתם את ההדרכות. ביקשתם להצטרף ל{_leader_name(student.pending_leader)}, "
            "וההסמכה מחכה לאישור.",
        }

    if student is None or (student.leader is None and student.pending_leader is None):
        return {
            "text": "להמשיך ללמוד",
            "where": "matazim:courses",
            "why": "סיימתם את שתי ההדרכות הראשונות, ויש עוד הדרכות פתוחות לכולם. "
            "כדי להיות מטצ מוסמך צריך קוד ממוביל/ה.",
        }

    if not state.test_met:
        return {
            "text": "לעבור את מבחן הכניסה",
            "where": "matazim:entrance_test",
            "why": "המוביל/ה שלכם ביקש/ה אותו. הוא הדרכת טינקרקאד קצרה, "
            "ואפשר לנסות שוב בלי הגבלה.",
        }

    if student.status != Student.CERTIFIED:
        return {
            "text": "אתם מוכנים",
            "where": None,
            "why": "השלמתם את כל מה שתלוי בכם. ההחלטה עכשיו אצל המוביל/ה שלכם.",
        }

    # "מכאן מדריכים אחרים" used to be the end of the road, with nowhere to go
    # from it (SPR-M.43). The sentence names the next stage of the programme and
    # the screen for it already exists, so it points at it: מדריכים is where a
    # מטצ actually spends the rest of the year.
    return {
        "text": "להעביר מפגש",
        "where": "matazim:my_teaching",
        "why": "אתם מטצ מוסמך. מכאן מדריכים אחרים, וכל מפגש שתעבירו נרשם כאן.",
    }


def _teaching(student):
    """REQ-M.32 — what their practicum adds up to, or None before they join.

    Read through `teaching_views.summary_for` rather than counted here, so the
    figure on this panel and the figure on ההדרכות שלי cannot disagree.
    """
    if student is None:
        return None
    from .teaching_views import summary_for

    return summary_for(student)


def _next_events(user):
    from .event_views import upcoming_for

    return upcoming_for(user, limit=2)


def _work_state(student, which):
    """Whether work is sitting with the leader, or an answer is sitting unread.

    Two booleans rather than a count, because the panel is a signpost: the
    numbers live on the screen it points at, and repeating them here would be
    two places to keep in step.
    """
    if student is None:
        return False
    from .models import Submission

    rows = Submission.objects.filter(student=student)
    if which == "waiting":
        return rows.filter(status=Submission.WAITING).exists()
    return rows.exclude(status=Submission.WAITING).exists()


def _unread_count(user):
    """The bell's number, for the משוב חדש card. Same reader the header uses."""
    from .views import _unread_notices

    try:
        return int(_unread_notices(user) or 0)
    except (TypeError, ValueError):
        return 0


def _leader_name(leader):
    if leader is None:
        return ""
    profile = getattr(leader.user, "profile", None)
    return getattr(profile, "display_name", "") or leader.user.email


def _peak_days(user):
    """The programme's peak days in date order, from the schedule rows (editable by the team)."""
    from .access import visible_milestones

    return sorted((m for m in visible_milestones(user) if m.is_peak_day), key=lambda m: m.starts_on)


def _mentor_name(student):
    from .mentor_views import mentor_of

    return mentor_of(student) or ""


@login_required(login_url=LOGIN_URL)
@graduate_gated
def my_path(request):
    """REQ-M.12 — where I am, what I have done, what is next.

    Built from `request.user` and nothing in the URL, so there is no identifier
    here to tamper with and no way to ask about somebody else (REQ-M.22).
    """
    from .year_views import year_context

    profile = member_profile(request.user)
    student = (
        Student.objects.filter(user=request.user)
        .select_related("leader__user", "leader__user__profile", "pending_leader__user")
        .order_by("-cohort_year")
        .first()
    )

    per_course = (
        cohort_progress([student], REQUIRED_COURSE_SLUGS).get(request.user.id, {})
        if student
        else {}
    )
    if not per_course:
        # No `Student` row yet, but their learning is still theirs and still
        # counts. The reader is keyed by user, so a lightweight stand-in is
        # enough to ask about somebody who has not joined anyone.
        per_course = cohort_progress([JustAUser(request.user.id)], REQUIRED_COURSE_SLUGS).get(
            request.user.id, {}
        )

    state = eligibility(student) if student else eligibility_for_user(request.user)

    current = _current_stage(student, profile)
    stages = [{**stage, "is_current": stage["key"] == current} for stage in FUNNEL]

    # SPR-M.56 — her screen 3, built from the same facts the panels below
    # already read. `track` is the only module that knows how her drawing
    # arranges them; this view just hands it what it already had.
    from . import track

    summary = track_summary(per_course)
    next_step = _next_step(profile, student, state, per_course)
    next_events = _next_events(request.user)
    work_waiting = _work_state(student, "waiting")
    work_answered = _work_state(student, "answered")

    return render(
        request,
        "matazim/my_path.html",
        shell(
            request,
            "path",
            student=student,
            stages=stages,
            year=year_context(request.user),
            summary=summary,
            path_steps=track.path_steps(request.user, student, per_course, _peak_days(request.user)),
            legend=track.LEGEND,
            status_cards=track.status_cards(
                summary=summary, next_step=next_step, student=student,
                work_waiting=work_waiting, work_answered=work_answered,
                next_events=next_events,
                unread=_unread_count(request.user),
            ),
            current_course=track.current_course(request.user, per_course),
            recent_work=track.recent_work(student),
            courses=[
                {
                    "slug": slug,
                    "progress": per_course.get(slug),
                    "certified": slug in state.certified_courses,
                }
                for slug in REQUIRED_COURSE_SLUGS
            ],
            eligibility=state,
            next_step=next_step,
            leader=student.leader if student else None,
            # REQ-M.19 — what the panel should say, which depends on whether
            # anything is waiting on somebody else or on them.
            # REQ-M.130 — a calendar somebody has to remember to visit tells
            # nobody anything, so the next thing comes to them.
            next_events=next_events,
            # REQ-M.32 — the teaching, counted, on the screen they open.
            teaching=_teaching(student),
            work_waiting=work_waiting,
            work_answered=work_answered,
            leader_name=_leader_name(student.leader) if student else "",
            pending_name=_leader_name(student.pending_leader) if student else "",
            # SPR-M.93, REQ-M.233 - the graduate whose group they are in.
            mentor_name=_mentor_name(student),
        ),
    )


@require_POST
@login_required(login_url=LOGIN_URL)
def my_meeting_present(request, meeting_id):
    """SPR-M.90, REQ-M.230 - the student records that they were at a meeting.

    Lital, 18.11, 13:27: "תוריד את מחכה לאישור מוביל בפגישה ה 1 חשוב שלאחר שלקח
    חלק הוא ירשום שהוא היה נוכח". Only the person's own `Student` row, only a meeting
    they see, never one dated in the future; `undo` takes the record back.
    """
    from django.http import Http404
    from django.shortcuts import get_object_or_404, redirect
    from django.urls import reverse
    from django.utils import timezone

    from .access import visible_student_meetings
    from .models import StudentAttendance

    meeting = get_object_or_404(visible_student_meetings(request.user), pk=meeting_id)
    student = Student.objects.filter(user=request.user).order_by("-cohort_year").first()
    if student is None or (meeting.on and timezone.localdate() < meeting.on):
        raise Http404
    if request.POST.get("undo"):
        StudentAttendance.objects.filter(meeting=meeting, student=student).delete()
    else:
        StudentAttendance.objects.get_or_create(
            meeting=meeting, student=student, defaults={"confirmed_by": request.user},
        )
    return redirect(reverse("matazim:my_path"))
