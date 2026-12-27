"""SPR-M.102, REQ-M.242 - a student presses "finished" and sees it is finished.

Naomi, 2026-12-27: "כשהם מסיימים שיעור\\פעילות\\מבחן לא רואים את סיום הפעילות
שלהם כהושלמה בהצלחה". The lesson page had a finish button, but it was a script
that posted and then moved on to the next lesson without a word, and coming back
to the lesson showed nothing at all. The lesson list ticked a lesson on any
visit, while the path and the leader read the stricter rule of `progress`
(a lesson with a required answer needs the answer), so the two screens disagreed.

Now there is one reader of "is this lesson done" for one person, the same rule
as `progress.cohort_progress`, and one writer, a plain form post that works
without a script, which hands the lesson to babook's own heartbeat (RULE-3), so
the row is babook's `UserVideoProgress`, the one every screen reads: nothing new
is stored, and nothing is ever downgraded.
"""

from app.models import Course, UserVideoProgress, Video

from .progress import _required_video_ids

DONE = "done"
NEEDS_ANSWER = "needs_answer"
NOT_YET = "not_yet"


def lesson_states(user, course):
    """`{video_id: DONE | NEEDS_ANSWER}` for every lesson of `course` this person touched.

    A lesson missing from the dict has not been started. Two queries whatever
    the course's size.
    """
    if not getattr(user, "is_authenticated", False) or course is None:
        return {}
    required = _required_video_ids([course.pk], {course.pk: course})
    out = {}
    rows = UserVideoProgress.objects.filter(user=user, video__course=course).values(
        "video_id", "quiz_passed"
    )
    for row in rows:
        gated = row["video_id"] in required and not row["quiz_passed"]
        out[row["video_id"]] = NEEDS_ANSWER if gated else DONE
    return out


def lesson_state(user, lesson):
    """DONE, NEEDS_ANSWER (finished, but its question is still open) or NOT_YET."""
    course = Course.objects.filter(pk=lesson.course_id).first()
    return lesson_states(user, course).get(lesson.pk, NOT_YET)


def mark_done(user, lesson: Video):
    """Record that this person finished the lesson, through babook's own heartbeat.

    RULE-3 and REQ-M.14: מטצים never writes learning state itself. The old
    button posted to `/api/video-progress/` from a script; this calls the same
    view on the server, with the same body, so there is one code path for what
    anybody has watched. The heartbeat sets percent and `completed_at` once and
    never lowers `quiz_passed`, so a lesson that needs an answer still needs it.
    The position sent is never lower than the one already kept.
    """
    import json

    from django.http import HttpRequest

    from app.views import video_progress_heartbeat

    kept = UserVideoProgress.objects.filter(user=user, video=lesson).values_list(
        "last_position_seconds", flat=True
    ).first() or 0
    beat = HttpRequest()
    beat.method = "POST"
    beat.user = user
    beat._body = json.dumps({
        "video_id": lesson.pk,
        "position": max(int(kept), int(lesson.duration_seconds or 0)),
        "percent": 100,
    }).encode()
    return video_progress_heartbeat(beat).status_code == 200
