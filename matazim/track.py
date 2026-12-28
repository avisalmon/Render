"""המסלול שלי as Litala drew it (SPR-M.56, screen 3 of her brief).

Her sentence, which REQ-M.5a already quotes as the acceptance test: *every
member sees immediately where they are, what they have completed, and what
their next task is*. Her screen answers it with three things, top to bottom:
a row of status cards, a horizontal path of named milestones each carrying a
status word and a date, and three panels (the course they are in now with its
lessons, their submissions, what is coming up).

Everything here is read from the tables that already exist and nothing is
invented to fill a slot. Her drawing has fourteen milestones with dates on all
of them because it is a drawing; a real member on day one has one. So a
milestone appears only when the programme actually has that step, and a date
appears only when something happened. The number of nodes is the number of
true things.

**Status is always a word plus a colour, never a colour alone** (her design
system, and §4.10 for the screen reader). Four states, matching her legend
minus the one we have no data for: `done`, `doing`, `fix`, `todo`.

Nothing here decides anything. `certification.eligibility` is still the only
place that says whether somebody is ready, and this reads its answer.
"""

from django.utils import timezone

from .content import REQUIRED_COURSE_SLUGS
from .tasks import TASKS, TINKERCAD_TASK

DONE, DOING, FIX, TODO = "done", "doing", "fix", "todo"

STATUS_WORD = {
    DONE: "הושלם",
    DOING: "בתהליך",
    FIX: "דורש תיקון",
    TODO: "טרם התחיל",
}

#: The legend under the path, in the order her drawing has it.
LEGEND = [(DONE, STATUS_WORD[DONE]), (DOING, STATUS_WORD[DOING]),
          (FIX, STATUS_WORD[FIX]), (TODO, STATUS_WORD[TODO])]


def _node(key, title, status, when=None, *, pct=None, where=None, where_args=None,
          word=None, parallel=False):
    """`parallel` is a step beside the road (REQ-M.177): shown, never "current"."""
    return {
        "key": key,
        "title": title,
        "status": status,
        "word": word or STATUS_WORD[status],
        "parallel": parallel,
        "when": when,
        "pct": pct,
        "where": where,
        "where_args": where_args or [],
        "is_current": False,
    }


def milestones(user, profile, student, state, per_course):
    """The path, as a list of nodes in programme order.

    One node per real step. The required הדרכות each contribute two, the
    learning and the certificate, because REQ-M.76 counts the certificate and
    a member half way through a course has done something a plain "course"
    node could not show.
    """
    from app.models import CourseCertificate

    from .models import EntranceAttempt, Submission, TeachingSession

    nodes = []

    # 1. Joining a leader. Pending is a real state and reads as one. Without a
    #    leader this is an offer and not the next task: learning needs no
    #    leader, so it is a parallel step and never marked "current".
    if student is not None and student.leader_id:
        nodes.append(_node("join", "הצטרפות למוביל/ה", DONE, student.joined_at))
    elif student is not None and student.pending_leader_id:
        nodes.append(_node("join", "הצטרפות למוביל/ה", DOING))
    else:
        nodes.append(_node("join", "הצטרפות למוביל/ה", TODO, where="matazim:code",
                           word="עם קוד", parallel=True))

    # 2. The entrance test, beside the road (REQ-M.177, REQ-M.178). Present
    #    only when it means something to this person: they passed it, they
    #    tried it, or their leader asks for it. A learner with no leader is
    #    never shown it.
    passed_at = getattr(profile, "entrance_test_passed_at", None) if profile else None
    tried = bool(profile) and EntranceAttempt.objects.filter(member=profile).exists()
    waived_at = getattr(profile, "entrance_waived_at", None) if profile else None
    if passed_at:
        nodes.append(_node("test", "מבחן הכניסה", DONE, passed_at, parallel=True))
    elif waived_at:
        # SPR-M.91, REQ-M.231 - let in by the leader's direct link, never "passed".
        nodes.append(_node("test", "מבחן הכניסה", DONE, waived_at,
                           word="צורף/ה בלי מבחן", parallel=True))
    elif state.entrance_test_required or tried:
        nodes.append(_node(
            "test", "מבחן הכניסה", FIX if tried else TODO, where="matazim:entrance_test",
            word=None if tried else ("מבוקש" if state.entrance_test_required else "רשות"),
            parallel=True,
        ))

    # 3. Each required הדרכה, then its certificate.
    issued = {
        c.course.slug: c.issued_at
        for c in CourseCertificate.objects.filter(
            user=user, course__slug__in=REQUIRED_COURSE_SLUGS
        ).select_related("course")
    }
    for slug in REQUIRED_COURSE_SLUGS:
        row = per_course.get(slug) or {}
        title = row.get("title") or slug
        pct = int(row.get("pct") or 0)
        if slug in state.certified_courses or pct >= 100:
            nodes.append(_node(f"course-{slug}", title, DONE, issued.get(slug), pct=100,
                               where="matazim:learn_course", where_args=[slug]))
        elif pct:
            nodes.append(_node(f"course-{slug}", title, DOING, pct=pct,
                               where="matazim:learn_course", where_args=[slug]))
        else:
            nodes.append(_node(f"course-{slug}", title, TODO,
                               where="matazim:learn_course", where_args=[slug]))
        if slug in state.certified_courses:
            nodes.append(_node(f"cert-{slug}", f"סיום ההדרכה: {title}", DONE, issued.get(slug)))
        else:
            nodes.append(_node(f"cert-{slug}", f"סיום ההדרכה: {title}", TODO))

    # 4. The first piece of work handed to a leader. Only once there is a
    #    leader to hand it to; before that the node would point at a wall.
    if student is not None and student.leader_id:
        rows = Submission.objects.filter(student=student).order_by("created_at")
        approved = rows.filter(status=Submission.APPROVED).first()
        waiting = rows.filter(status=Submission.WAITING).first()
        other = rows.exclude(status__in=[Submission.APPROVED, Submission.WAITING]).first()
        if approved:
            nodes.append(_node("work", "תוצר ראשון", DONE, approved.decided_at or approved.created_at,
                               where="matazim:my_work"))
        elif waiting:
            nodes.append(_node("work", "תוצר ראשון", DOING, waiting.created_at,
                               where="matazim:my_work"))
        elif other:
            nodes.append(_node("work", "תוצר ראשון", FIX, other.decided_at or other.created_at,
                               where="matazim:my_work"))
        else:
            nodes.append(_node("work", "תוצר ראשון", TODO, where="matazim:my_work"))

    # 5. Certification: the leader's yes.
    if student is not None and student.status == "certified":
        nodes.append(_node("certified", "מטצ מוסמך", DONE, student.certified_at,
                           where="matazim:my_certificate"))
    elif state.is_eligible:
        nodes.append(_node("certified", "מטצ מוסמך", DOING))
    else:
        nodes.append(_node("certified", "מטצ מוסמך", TODO))

    # 6. The thing the whole programme is for: teaching somebody younger.
    if student is not None and student.status == "certified":
        first = (TeachingSession.objects.filter(student=student, cancelled_at__isnull=True)
                 .order_by("happened_on").first())
        if first:
            nodes.append(_node("teach", "מפגש הדרכה ראשון", DONE, first.happened_on,
                               where="matazim:my_teaching"))
        else:
            nodes.append(_node("teach", "מפגש הדרכה ראשון", TODO, where="matazim:my_teaching"))

    # The current node is the first one not finished. Her drawing badges it
    # המשימה הנוכחית, and so does ours.
    for node in nodes:
        if node["status"] != DONE and not node["parallel"]:
            node["is_current"] = True
            break
    return nodes


def status_cards(*, summary, next_step, student, work_waiting, work_answered,
                 next_events, unread):
    """The row across the top of her screen, built only from what is true.

    Her drawing shows five cards every time because it is a drawing. A card
    that says "no submission", "no event" and "no feedback" three times across
    is a row that teaches people to stop reading it, so a card is present when
    there is something behind it. Progress and the next task are always
    something.
    """
    cards = []

    pct = int(summary.get("pct") or 0)
    if pct >= 100:
        mood = "סיימתם את כל ההדרכות. כל הכבוד!"
    elif pct >= 60:
        mood = "אתם בדרך הנכונה, המשיכו כך"
    elif pct > 0:
        mood = "התחלתם. כל שיעור נספר"
    else:
        mood = "הכל עוד לפניכם, וזה בסדר"
    cards.append({
        "key": "progress", "tone": "purple", "title": "התקדמות כללית",
        "figure": f"{pct}%", "pct": pct, "text": mood,
    })

    cards.append({
        "key": "next", "tone": "blue", "title": "המשימה הבאה",
        "text": next_step["text"], "sub": next_step.get("why", ""),
        "where": next_step.get("where"), "where_args": next_step.get("where_args") or [],
        "button": "קדימה",
    })

    if student is not None and student.leader_id:
        if work_waiting:
            cards.append({"key": "work", "tone": "teal", "title": "הגשה",
                          "text": "תוצר ממתין למוביל/ה", "where": "matazim:my_work",
                          "button": "לעבודות שלי"})
        elif not work_answered:
            cards.append({"key": "work", "tone": "teal", "title": "הגשה",
                          "text": "אפשר להגיש תוצר למוביל/ה", "where": "matazim:my_work",
                          "button": "להגשת תוצר"})

    if next_events:
        event = next_events[0]
        cards.append({"key": "event", "tone": "amber", "title": "יום שיא קרוב",
                      "text": event.title, "sub": timezone.localtime(event.starts_at).strftime("%d.%m.%Y"),
                      "where": "matazim:calendar", "button": "פרטים נוספים"})

    if work_answered or unread:
        cards.append({"key": "feedback", "tone": "purple", "title": "משוב חדש",
                      "text": "המוביל/ה כתב/ה לכם משוב" if work_answered else "יש לכם הודעה חדשה",
                      "where": "matazim:my_work" if work_answered else "matazim:notices",
                      "button": "לצפייה במשוב" if work_answered else "לצפייה"})

    return cards


def current_course(user, per_course):
    """The הדרכה they are in now, with its lessons as a checklist.

    The earliest required course that is not finished, or the last one when
    everything is. Lessons come with a done mark and the first unfinished one
    is the current one, which is what "continue" means on the button.
    """
    from app.models import Course, Video

    chosen = None
    for slug in REQUIRED_COURSE_SLUGS:
        row = per_course.get(slug) or {}
        if int(row.get("pct") or 0) < 100:
            chosen = slug
            break
    if chosen is None and REQUIRED_COURSE_SLUGS:
        chosen = REQUIRED_COURSE_SLUGS[-1]
    if chosen is None:
        return None

    course = Course.objects.filter(slug=chosen).first()
    if course is None:
        return None

    watched = set(
        Video.objects.filter(course=course, user_progress__user=user).values_list("id", flat=True)
    )
    lessons = [
        {"order": v.lesson_order, "title": v.title, "done": v.pk in watched, "is_current": False}
        for v in Video.objects.filter(course=course).order_by("lesson_order")
    ]
    resume = next((row for row in lessons if not row["done"]), None)
    if resume:
        resume["is_current"] = True

    # Her panel shows five. A nineteen-lesson course as a list of nineteen is
    # the course page, not a glance; keep a window around the current one.
    window = lessons
    if len(lessons) > 6:
        at = lessons.index(resume) if resume else len(lessons) - 1
        start = max(0, min(at - 2, len(lessons) - 6))
        window = lessons[start:start + 6]

    row = per_course.get(chosen) or {}
    return {
        "slug": chosen,
        "title": row.get("title") or course.title,
        "pct": int(row.get("pct") or 0),
        "done": int(row.get("done") or 0),
        "total": int(row.get("total") or 0),
        "lessons": window,
        "hidden": len(lessons) - len(window),
        "resume_order": resume["order"] if resume else None,
    }


def recent_work(student, limit=3):
    """The last few submissions, each with the word its status has."""
    if student is None or not student.leader_id:
        return []
    from .models import Submission

    out = []
    for row in Submission.objects.filter(student=student).order_by("-created_at")[:limit]:
        if row.status == Submission.APPROVED:
            status, word = DONE, "אושר"
        elif row.status == Submission.WAITING:
            status, word = DOING, "ממתין למוביל/ה"
        else:
            status, word = FIX, row.get_status_display()
        out.append({"title": row.title, "status": status, "word": word,
                    "when": row.decided_at or row.created_at})
    return out


# ------------------------------------------------------------------ the year's path
#
# Lital, 2026-10-15 (mail, 23:30): "המסלול שלי בתכנית" lists the training itself, by
# months, and nothing else: a Scratch הדרכה, arriving at a peak day, a Python הדרכה,
# the good-instruction day, two elective הדרכות from what is left, two practicums
# and the closing peak day. The certificate comes after all of it, and is not a
# step in the list.

#
# Lital, 2026-11-10 (mail, 21:33), SPR-M.83: the year is two Scratch הדרכות, the peak
# day at Intel, two Tinkercad הדרכות, two elective הדרכות, the good-instruction day,
# two practicums and the closing peak day. Tinkercad takes the place Python had, and
# a member may learn as many more הדרכות as they like beyond these six.

PATH_COURSE_SCRATCH = REQUIRED_COURSE_SLUGS
PATH_COURSE_TINKERCAD = ("tinkercad", "arduino-tinkercad")
TINKERCAD_MONTHS = "ינואר–פברואר 2027"


def _add_task(steps, student, task):
    """A task step (SPR-M.108): where the student's hand-in for it stands.

    The newest hand-in for the task decides, except that an approved one always
    counts: approved is done (the leader's approval is the step's, `by_work`),
    waiting is with the leader, returned needs fixing, none is not handed in.
    """
    from .models import Submission

    status, word, approved_at, review = TODO, "טרם הוגש", None, None
    if student is not None:
        rows = list(Submission.objects.filter(student=student, task_key=task["key"])
                    .order_by("-created_at", "-pk"))
        approved = next((r for r in rows if r.status == Submission.APPROVED), None)
        latest = rows[0] if rows else None
        if approved is not None:
            status, word = DONE, APPROVED_WORD
            approved_at, review = approved.decided_at or approved.created_at, approved.pk
        elif latest is not None and latest.status == Submission.WAITING:
            status, word, review = DOING, f"הוגש, {WAITING_WORD}", latest.pk
        elif latest is not None:
            status, word, review = FIX, "הוחזר לתיקון", latest.pk
    # Only somebody with a leader has anybody to hand it to (SPR-M.37: no door
    # to a stage that has not opened).
    door = student is not None and bool(student.leader_id)
    steps.append({
        "key": task["key"], "month": task["month"], "title": task["title"],
        "status": status, "word": word, "where": "matazim:my_work" if door else None,
        "where_args": [], "query": f"?task={task['key']}" if door else "",
        "pct": None, "by_work": True,
        "approved_at": approved_at, "review_id": review,
    })


def _date_status(start, end, today):
    """A day the programme holds: ahead, on now, or held. Attendance is not tracked."""
    if start is None:
        return TODO, "בהמשך"
    if today < start:
        return TODO, "בהמשך"
    if today <= (end or start):
        return DOING, "עכשיו"
    return DONE, "התקיים"


def meeting_rows(user, student, today):
    """REQ-M.228, REQ-M.230 - the meetings of the year path, attended or not.

    SPR-M.90 (Lital, 18.11, 13:27): no more waiting for the leader. The student
    records that they were there (`can_mark`); a leader may still record it for them.
    `student` None (somebody not attached yet) reads every meeting as not recorded.
    """
    from .access import visible_student_meetings

    meetings = list(visible_student_meetings(user))
    confirmed = set()
    if student is not None and meetings:
        confirmed = set(student.meeting_attendance.values_list("meeting_id", flat=True))
    rows = []
    for m in meetings:
        future = bool(m.on and today < m.on)
        if m.pk in confirmed:
            status, word = DONE, "הנוכחות נרשמה"
        elif future:
            status, word = TODO, "בהמשך"
        else:
            status, word = TODO, "עוד לא נרשמה נוכחות"
        month = m.on.strftime("%d.%m.%Y") if m.on else ("פתיחת התכנית" if m.number == 1 else "")
        rows.append({"meeting": m, "status": status, "word": word, "month": month,
                     "marked": m.pk in confirmed, "can_mark": student is not None and not future})
    return rows


def path_steps(user, student, per_course, peaks, today=None):
    """The member's path, in her order, each step with where it stands.

    `peaks` is the programme's peak days in date order, from `ProgramMilestone`
    rows (so the team moves them on the schedule screen and this follows):
    the first is the first peak day, the second the good-instruction day, the
    last the closing day. Missing ones leave that step unscheduled and never
    invented.
    """
    from django.utils import timezone

    from app.models import CourseCertificate, Enrollment

    from .models import TeachingSession

    today = today or timezone.localdate()
    held = {c.course.slug for c in CourseCertificate.objects.filter(user=user).select_related("course")}
    enrolled = set(Enrollment.objects.filter(user=user).values_list("course__slug", flat=True))

    def peak(i):
        if i < len(peaks):
            return peaks[i].starts_on, peaks[i].ends_on
        return None, None

    # Scratch: both of the programme's two, as one step with the figure of how far.
    scratch_pcts = [int((per_course.get(slug) or {}).get("pct") or 0) for slug in PATH_COURSE_SCRATCH]
    scratch_held = sum(1 for slug in PATH_COURSE_SCRATCH if slug in held)
    scratch_done = scratch_held == len(PATH_COURSE_SCRATCH)
    scratch_pct = 100 if scratch_done else int(sum(scratch_pcts) / max(len(scratch_pcts), 1))
    scratch_status = DONE if scratch_done else (DOING if scratch_pct or scratch_held else TODO)

    # Tinkercad: the two of them, counted the same way.
    tinker_held = sum(1 for slug in PATH_COURSE_TINKERCAD if slug in held)
    tinker_started = any(slug in enrolled for slug in PATH_COURSE_TINKERCAD)
    tinker_status = DONE if tinker_held >= 2 else (DOING if tinker_held or tinker_started else TODO)

    other = {s for s in held if s not in PATH_COURSE_SCRATCH and s not in PATH_COURSE_TINKERCAD}
    electives = len(other)
    elective_status = DONE if electives >= 2 else (DOING if electives == 1 else TODO)
    elective_word = f"{min(electives, 2)} מתוך 2"

    # SPR-M.98, REQ-M.238 - Lital, 16.12: two more electives, for March. The first
    # two finished electives count for the year step, the next two for March, and
    # anything beyond four is her "more if they want".
    march = max(electives - 2, 0)
    march_status = DONE if march >= 2 else (DOING if march == 1 else TODO)
    march_word = f"{min(march, 2)} מתוך 2"
    if march > 2:
        march_word += f", ועוד {march - 2} לבחירה"

    practicums = 0
    if student is not None:
        practicums = TeachingSession.objects.filter(student=student, cancelled_at__isnull=True).count()
    practicum_status = DONE if practicums >= 2 else (DOING if practicums == 1 else TODO)

    steps = []

    def add(key, month, title, status, word, where=None, where_args=None, pct=None):
        steps.append({"key": key, "month": month, "title": title, "status": status,
                      "word": word, "where": where, "where_args": where_args or [], "pct": pct})

    # SPR-M.89, REQ-M.228 - Lital, 18.11: מפגש 1, היכרות עם התכנית, comes first on
    # the path. SPR-M.90: it counts once the student records they were there.
    for row in meeting_rows(user, student, today):
        add(f"meeting{row['meeting'].pk}", row["month"], str(row["meeting"]), row["status"], row["word"])
        steps[-1].update(meeting_id=row["meeting"].pk, marked=row["marked"], can_mark=row["can_mark"])

    add("scratch", "נובמבר–דצמבר 2026", "2 הדרכות סקראץ'", scratch_status,
        f"{scratch_held} מתוך 2", "matazim:learn_course", [PATH_COURSE_SCRATCH[0]],
        pct=scratch_pct or None)

    status, word = _date_status(*peak(0), today)
    add("peak1", "17.12.2026", "הגעה ליום שיא באינטל", status, word)

    # SPR-M.108, REQ-M.249 - Lital, 28.12: the Tinkercad הדרכות are January to
    # February, not December to February.
    add("tinkercad", TINKERCAD_MONTHS, "2 הדרכות טינקרקאד", tinker_status,
        f"{tinker_held} מתוך 2", "matazim:learn_course", [PATH_COURSE_TINKERCAD[0]])

    # SPR-M.108, REQ-M.249 - and right after them, a task: a file the leader approves.
    _add_task(steps, student, TASKS[TINKERCAD_TASK])

    add("electives", "לאורך השנה", "2 הדרכות לבחירה, מתוך ההדרכות שנשארו", elective_status,
        elective_word, "matazim:courses")

    status, word = _date_status(*peak(1), today)
    add("good", "פברואר 2027", "השתתפות ביום הדרכה טובה", status, word)

    add("electives_march", "מרץ 2027", "2 הדרכות לבחירה נוספות, לחודש מרץ", march_status,
        march_word, "matazim:courses")

    add("practicum", "פברואר–מאי 2027", "2 פרקטיקומים", practicum_status,
        f"{min(practicums, 2)} מתוך 2", "matazim:my_teaching" if student is not None else None)

    status, word = _date_status(*peak(len(peaks) - 1 if len(peaks) > 2 else 2), today)
    add("final", "24.05.2027", "הגעה ליום שיא מסכם", status, word)

    _apply_approvals(steps, student)

    for step in steps:
        step["is_current"] = False
    for step in steps:
        if step["status"] in (DOING, TODO, FIX):
            step["is_current"] = True
            break
    out = PathSteps(steps)
    out.complete = bool(steps) and all(step["status"] == DONE for step in steps)
    out.needs_approval = bool(student is not None and student.leader_id)
    return out


class PathSteps(list):
    """The steps, plus `complete` (every step done) for the line that says so."""

    complete = False
    needs_approval = False


WAITING_WORD = "ממתין לאישור המוביל/ה"
APPROVED_WORD = "אושר על ידי המוביל/ה"


def _apply_approvals(steps, student):
    """REQ-M.237 - Lital, 16.12: the leader approves every step of the path.

    A student with a leader finishes a step only when the leader approved it.
    What the student did shows as before, and a step whose part is done reads
    "ממתין לאישור המוביל/ה" until then. A meeting the leader recorded for the
    student (on the roster, REQ-M.228) counts as approved. A student with no
    leader has nobody to approve, so their path reads as it always did.
    """
    for step in steps:
        if step.get("by_work"):
            # A task (SPR-M.108): the leader approved the work itself, so the
            # approval is already in its status and never needs a second one.
            step.update(approved=step["status"] == DONE, ready=step["status"] == DONE)
            continue
        step.update(approved=False, ready=step["status"] == DONE, approved_at=None)
    if student is None or not student.leader_id:
        return
    approved = dict(student.path_approvals.values_list("step_key", "approved_at"))
    for row in student.meeting_attendance.exclude(confirmed_by_id=student.user_id).exclude(
        confirmed_by__isnull=True
    ):
        approved.setdefault(f"meeting{row.meeting_id}", row.confirmed_at)
    for step in steps:
        if step.get("by_work"):
            continue
        if step["key"] in approved:
            step.update(status=DONE, word=APPROVED_WORD, approved=True,
                        approved_at=approved[step["key"]])
        elif step["status"] == DONE:
            step.update(status=DOING, word=f"{step['word']}, {WAITING_WORD}")
