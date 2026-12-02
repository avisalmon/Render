"""SPR-M.93, REQ-M.233 - a graduate follows a group of grade 9 students.

Naomi, 2026-11-30 09:08: "צור בבקשה לתלמידי כיתה י' את היכולת לראות את התקדמות
התלמידים וכך לעזור למובילים במעקב". The bot did not build it alone (a minor seeing
other minors' progress is a decision for a person) and asked three questions. Avi
answered on 2026-12-02:

1. **Who.** "הבוגר יראה רק את תלמידי כתה ט שיצטרפו לקבוצה שלו". Two ways in: the
   graduate's invitation link, or the student's request that the graduate accepts.
   Whoever joins is told plainly that only the graduate sees their data.
2. **What.** The year path and the הדרכות, with no files, no entrance test and no
   contact details, and the graduate "יוכל לשלוח הודעות לחניך".
3. **What they may do.** "תן לו סמכות בקבוצה שלו כמו של מורה. לכתוב הודעות, נוכחות
   וכו": messages, the group's meetings with who was there, and taking someone out
   of the group or accepting them in.

The reach is `access.mentor_students`, never `visible_students`: a graduate is not
a leader, and nothing here widens what a leader, a student or the team sees.
"""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from . import access
from .models import (
    Graduate,
    MentorGroup,
    MentorMembership,
    MentorMessage,
    MentorSession,
    Notification,
    new_join_code,
)
from .notify import notify
from .views import member_profile, shell

LOGIN_URL = "/matazim/login/"

GROUP_URL = "/matazim/graduates/group/"
MINE_URL = "/matazim/my-graduate/"

# What the person joining is told, word for word, on every door into a group.
PRIVACY_LINES = (
    "רק הבוגר/ת שמוביל/ה את הקבוצה רואה את הנתונים שלך: המסלול השנתי וההדרכות שעשית.",
    "שאר חברי הקבוצה לא רואים את הנתונים שלך.",
    "הבוגר/ת לא רואה את הקבצים שהגשת, את מבחן הכניסה או את פרטי הקשר שלך.",
    "הבוגר/ת יכול/ה לשלוח לך הודעות ולרשום נוכחות במפגשים של הקבוצה.",
    "אפשר לצאת מהקבוצה בכל רגע.",
)


def _name(user):
    from .certification import _display_name

    return _display_name(user)


def _member_student(user):
    """The grade 9 student who may be in a group: through the gate, with a leader."""
    from .gate import MEMBER, learner_stage

    if learner_stage(user) != MEMBER:
        return None
    student = access._student_row(user)
    if student is None or student.leader_id is None:
        return None
    return student


def _group_name(group):
    return group.graduate.full_name


def _progress(students):
    """{user_id: {done, total, pct}} over the year's required הדרכות, in a fixed number of queries."""
    from .content import REQUIRED_COURSE_SLUGS
    from .progress import cohort_progress, track_summary

    students = list(students)
    if not students:
        return {}
    per = cohort_progress(students, REQUIRED_COURSE_SLUGS)
    return {uid: track_summary(rows) for uid, rows in per.items()}


# ------------------------------------------------------------ the graduate


def _graduate_reader(request):
    """("graduate", group), ("preview", None) or (None, None), as in the rest of the space."""
    from .graduate_views import _space_reader

    mode, _graduate = _space_reader(request)
    if mode == "graduate":
        return mode, access.mentor_group_of(request.user)
    return mode, None


@login_required(login_url=LOGIN_URL)
def group(request):
    """הקבוצה שלי: the graduate's group, the invitation, requests, messages and meetings."""
    mode, grp = _graduate_reader(request)
    if mode is None:
        return redirect("matazim:graduates")

    error = ""
    if request.method == "POST":
        if grp is None:
            raise PermissionDenied("תצוגה בלבד.")
        error = _group_action(request, grp)
        if not error:
            return redirect("matazim:mentor_group")

    ctx = {"group": grp, "graduate_preview": mode == "preview", "privacy": PRIVACY_LINES,
           "error": error, "today": timezone.localdate()}
    if grp is not None:
        memberships = list(
            grp.memberships.select_related("student__user", "student__user__profile")
        )
        active = [m for m in memberships if m.is_active]
        progress = _progress(m.student for m in active)
        ctx.update(
            invite_url=request.build_absolute_uri(f"/matazim/graduates/group-link/{grp.code}/"),
            requests=[{"m": m, "name": _name(m.student.user)} for m in memberships if not m.is_active],
            members=[
                {"m": m, "student": m.student, "name": _name(m.student.user),
                 "progress": progress.get(m.student.user_id) or {"done": 0, "total": 0, "pct": 0}}
                for m in active
            ],
            messages=list(grp.messages.select_related("student__user")[:20]),
            sessions=list(grp.sessions.prefetch_related("present")[:20]),
        )
        names = {row["student"].pk: row["name"] for row in ctx["members"]}
        for msg in ctx["messages"]:
            msg.to_name = names.get(msg.student_id, "") if msg.student_id else ""
        for s in ctx["sessions"]:
            s.present_names = [names[p.pk] for p in s.present.all() if p.pk in names]
    return render(request, "matazim/mentor_group.html", shell(request, "graduates", **ctx))


def _group_action(request, grp):
    """One door for the graduate's acts on their group. Returns an error, or ""."""
    post = request.POST
    do = post.get("do")
    user = request.user

    if do in ("accept", "decline", "remove"):
        row = get_object_or_404(MentorMembership, pk=post.get("id"), group=grp)
        if do == "accept":
            if not row.is_active:
                row.status = MentorMembership.ACTIVE  # not-a-student-status: MentorMembership, a place in a graduate's group
                row.accepted_at = timezone.now()
                row.save(update_fields=["status", "accepted_at"])
                notify(row.student.user, Notification.MENTOR_JOINED,
                       "הבקשה שלך להצטרף לקבוצה של בוגר/ת אושרה.", url=MINE_URL, actor=user)
        else:
            row.delete()
        return ""

    if do == "message":
        text = (post.get("text") or "").strip()[:1000]
        if not text:
            return "צריך לכתוב הודעה."
        members = access.mentor_students(user).select_related("user")
        to = post.get("to") or ""
        if to:
            student = members.filter(pk=to).first() if to.isdigit() else None
            if student is None:
                return "אפשר לשלוח הודעה רק למי שבקבוצה."
            recipients = [student]
        else:
            recipients = list(members)
            student = None
            if not recipients:
                return "עוד אין אף אחד בקבוצה."
        MentorMessage.objects.create(group=grp, student=student, text=text, sent_by=user)
        for person in recipients:
            notify(person.user, Notification.MENTOR_MESSAGE,
                   "יש לך הודעה חדשה מהבוגר/ת של הקבוצה שלך.", url=MINE_URL, actor=user)
        return ""

    if do == "add_session":
        on = parse_date(post.get("on") or "")
        topic = (post.get("topic") or "").strip()[:160]
        if on is None or not topic:
            return "למפגש צריך תאריך ונושא."
        if on > timezone.localdate():
            return "רושמים נוכחות במפגש שכבר היה."
        ids = [int(x) for x in post.getlist("present") if x.isdigit()]
        session = MentorSession.objects.create(group=grp, on=on, topic=topic)
        session.present.set(access.mentor_students(user).filter(pk__in=ids))
        return ""

    if do == "delete_session":
        get_object_or_404(MentorSession, pk=post.get("id"), group=grp).delete()
        return ""

    if do == "delete_message":
        get_object_or_404(MentorMessage, pk=post.get("id"), group=grp).delete()
        return ""

    if do == "new_code":
        grp.code = new_join_code()
        grp.save(update_fields=["code"])
        return ""

    raise PermissionDenied


@login_required(login_url=LOGIN_URL)
def group_student(request, student_id):
    """One student of the group: the year path and the הדרכות, and messages to them.

    Reached only through `mentor_students`, so anybody else's student is a 404.
    """
    from . import track
    from .content import REQUIRED_COURSE_SLUGS
    from .graduate_views import _course_slugs
    from .path_views import _peak_days
    from .progress import cohort_progress

    person = get_object_or_404(
        access.mentor_students(request.user).select_related("user", "user__profile"), pk=student_id
    )
    grp = access.mentor_group_of(request.user)
    per_course = cohort_progress([person], REQUIRED_COURSE_SLUGS).get(person.user_id, {})

    from app.models import Course

    slugs = _course_slugs()
    every = cohort_progress([person], slugs).get(person.user_id, {})
    titles = dict(Course.objects.filter(slug__in=slugs).values_list("slug", "title"))
    courses = sorted(
        ({"title": titles[s] or s, "pct": int((every.get(s) or {}).get("pct") or 0)}
         for s in slugs if s in titles and int((every.get(s) or {}).get("pct") or 0) > 0),
        key=lambda r: (-r["pct"], r["title"]),
    )
    return render(
        request,
        "matazim/mentor_member.html",
        shell(
            request, "graduates",
            person=person, name=_name(person.user), group=grp,
            path_steps=track.path_steps(person.user, person, per_course, _peak_days(person.user)),
            legend=track.LEGEND, for_leader=True, courses=courses,
            messages=list(grp.messages.filter(student=person)[:20]),
            sessions_here=grp.sessions.filter(present=person).count(),
            sessions_all=grp.sessions.count(),
        ),
    )


# ------------------------------------------------------------ the student


def _graduates_to_ask(student):
    """Approved graduates of the student's school, or of their leader's institution."""
    profile = member_profile(student.user)
    rows = Graduate.objects.filter(approved_at__isnull=False).select_related("school")
    if profile is not None and profile.school_id:
        rows = rows.filter(school_id=profile.school_id)
    elif student.leader_id:
        rows = rows.filter(leader__institution_id=student.leader.institution_id)
    return list(rows.order_by("full_name"))


@login_required(login_url=LOGIN_URL)
def my_graduate(request):
    """הבוגר/ת שלי: the student's side. Join by request, see messages, leave."""
    from .gate import entrance_gated

    return entrance_gated(_my_graduate)(request)


def _my_graduate(request):
    student = _member_student(request.user)
    error = ""
    if request.method == "POST":
        if student is None:
            raise PermissionDenied
        error = _student_action(request, student)
        if not error:
            return redirect("matazim:my_graduate")

    row = None
    if student is not None:
        row = MentorMembership.objects.filter(student=student).select_related("group__graduate").first()
    ctx = {"student": student, "row": row, "privacy": PRIVACY_LINES, "error": error}
    if row is not None and row.is_active:
        grp = row.group
        ctx.update(
            graduate_name=_group_name(grp),
            messages=list(
                grp.messages.filter(student__isnull=True, created_at__gte=row.accepted_at or row.created_at)
                | grp.messages.filter(student=student)
            )[:30],
            sessions=list(grp.sessions.filter(present=student)[:20]),
        )
    elif row is not None:
        ctx["graduate_name"] = _group_name(row.group)
    elif student is not None:
        ctx["graduates"] = _graduates_to_ask(student)
    return render(request, "matazim/my_graduate.html", shell(request, "path", **ctx))


def _student_action(request, student):
    do = request.POST.get("do")
    row = MentorMembership.objects.filter(student=student).first()
    if do == "request":
        if row is not None:
            return "כבר יש לך קבוצה או בקשה שמחכה. כדי לבחור אחרת, קודם יוצאים ממנה."
        raw = request.POST.get("graduate") or ""
        graduate = next((g for g in _graduates_to_ask(student) if str(g.pk) == raw), None)
        if graduate is None:
            return "צריך לבחור בוגר/ת מהרשימה."
        grp, _ = MentorGroup.objects.get_or_create(graduate=graduate)
        MentorMembership.objects.create(group=grp, student=student, status=MentorMembership.REQUESTED,
                                        via=MentorMembership.REQUEST)
        notify(graduate.user, Notification.MENTOR_REQUEST,
               "תלמיד/ה ביקש/ה להצטרף לקבוצה שלך.", url=GROUP_URL, actor=request.user)
        return ""
    if do in ("cancel", "leave"):
        if row is not None:
            row.delete()
        return ""
    raise PermissionDenied


@login_required(login_url=LOGIN_URL)
def group_link(request, code):
    """The graduate's invitation: the student sees who and what, and joins with one button."""
    grp = MentorGroup.objects.filter(code=code, graduate__approved_at__isnull=False).select_related("graduate").first()
    if grp is None:
        raise Http404("unknown link")
    student = _member_student(request.user)
    row = MentorMembership.objects.filter(student=student).select_related("group__graduate").first() if student else None

    if request.method == "POST":
        if student is None:
            raise PermissionDenied
        if row is not None and row.is_active and row.group_id != grp.pk:
            raise PermissionDenied("כבר יש לך קבוצה.")
        if row is None or not row.is_active:
            if row is not None:
                row.delete()
            MentorMembership.objects.create(
                group=grp, student=student, status=MentorMembership.ACTIVE,
                via=MentorMembership.INVITE, accepted_at=timezone.now(),
            )
            notify(grp.graduate.user, Notification.MENTOR_JOINED,
                   "תלמיד/ה הצטרף/ה לקבוצה שלך בקישור ההזמנה.", url=GROUP_URL, actor=request.user)
        return redirect("matazim:my_graduate")

    return render(
        request,
        "matazim/mentor_link.html",
        shell(
            request, "path", group=grp, graduate_name=_group_name(grp), student=student,
            row=row, privacy=PRIVACY_LINES,
            is_graduate=access.graduate_of(request.user) is not None,
        ),
    )


def mentor_of(student):
    """For the leader's page about a student, and their own path: the group they are in, or None."""
    if student is None:
        return None
    row = (
        MentorMembership.objects.filter(student=student, status=MentorMembership.ACTIVE)
        .select_related("group__graduate").first()
    )
    return row.group.graduate.full_name if row else None
