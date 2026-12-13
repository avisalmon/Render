"""SPR-M.94, REQ-M.234 - a leader types their students in by hand.

Naomi, 2026-12-03: "אני צריכה אפשרות לכל מוביל להכניס את התלמידים באופן ידני."

The links of REQ-M.231 still need the student to open one and press a button.
Here the leader does the whole act: a line per student, a full name and an
email, and each one is in the leader's class at once, with the entrance test
waived and written down as a waiver (never as a pass), the same as the grade 9
link.

Three cases per line, and none of them is silent:

- **No account with that email.** One is made, with no password. The student is
  sent a mail with a personal link to choose a password (`welcome`), and the
  leader sees the same link to pass on by WhatsApp, because a ninth-grader may
  never read the mail. The link opens only an account that still has no
  password, so it can never take over somebody's real account.
- **An account that is nobody's student yet, or this leader's already.** It is
  attached (or left as it is). Nothing about the account changes.
- **Anything else** (another leader's student, a student taken out, a graduate,
  staff) is reported and left alone. Moving a student between leaders and
  bringing someone back stay the programme team's acts (REQ-M.98, REQ-M.203).

A parent's consent: when the consent gate is on (REQ-M.84), a student the
leader types in waits as a request on the leader's list instead of joining,
like the open door, since the account has no birth year yet.
"""

import re
import time

from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from . import access
from .as_leader import acting_leader, viewed_leader
from .consent import needs_guardian_consent
from .history import record_arrival, set_status
from .models import Graduate, MemberProfile, Student
from .views import member_profile, shell

LOGIN_URL = "/matazim/login/"
MAX_LINES = 60
# SPR-M.95 (Lital, 2026-12-13, a school got Render's 502 adding its students):
# the welcome mails went out one by one inside the request, each allowed 30
# seconds at the provider, so a slow provider and a long list ran past the
# server's 120 second limit and the page died half way. Now each mail gets
# MAIL_TIMEOUT seconds and all of them together MAIL_BUDGET seconds; past that,
# the student is still added and the leader gets the link to pass on, and the
# list at the bottom of the page can send the mail again.
MAIL_TIMEOUT = 8
MAIL_BUDGET = 40
EMAIL = re.compile(r"[^\s,;<>]+@[^\s,;<>]+\.[^\s,;<>]+")
NOTE = "נוסף/ה ידנית על ידי המוביל/ה, בלי מבחן כניסה"

# What each line came to, said to the leader.
ADDED, CREATED, ALREADY, WAITING, OTHER_LEADER, REMOVED, NOT_STUDENT, BAD = (
    "added", "created", "already", "waiting", "other", "removed", "not_student", "bad",
)
WORDS = {
    CREATED: "נוסף/ה לכיתה. נפתח חשבון חדש",
    ADDED: "נוסף/ה לכיתה, עם החשבון הקיים",
    ALREADY: "כבר בכיתה שלכם",
    WAITING: "מחכה לאישור הורה, ואז לאישור שלכם ברשימת הממתינים",
    OTHER_LEADER: "לא נוסף/ה: משויך/ת כבר למוביל/ה אחר/ת. העברה בין מובילים נעשית דרך צוות התכנית",
    REMOVED: "לא נוסף/ה: הוצא/ה מהתכנית. רק צוות התכנית יכול להחזיר",
    NOT_STUDENT: "לא נוסף/ה: החשבון הזה אינו של תלמיד/ה בכיתה ט",
    BAD: "לא נוסף/ה: צריך שם מלא ואימייל תקין בשורה",
}


def parse_lines(text):
    """Each non-empty line to (name, email). A line without an email gives ("line", "")."""
    rows = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        match = EMAIL.search(line)
        if not match:
            rows.append((line[:150], ""))
            continue
        email = match.group(0).strip().lower()
        name = (line[: match.start()] + " " + line[match.end():]).strip(" \t,;:-")
        rows.append((re.sub(r"\s+", " ", name)[:150], email))
    return rows


def welcome_url(request, user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return request.build_absolute_uri(f"/matazim/first-entry/{uid}/{token}/")


def never_entered(user):
    """An account a leader made that its owner has not opened yet."""
    return not user.has_usable_password() and user.last_login is None


def _clock():
    return time.monotonic()


def _send(subject, body, to):
    """One mail, allowed MAIL_TIMEOUT seconds at the provider (SPR-M.95). True only if it went."""
    from django.conf import settings
    from django.core.mail import get_connection, send_mail

    try:
        connection = get_connection(requests_timeout=MAIL_TIMEOUT)
        return bool(send_mail(subject=subject, message=body, from_email=settings.DEFAULT_FROM_EMAIL,
                              recipient_list=[to], connection=connection))
    except Exception:  # provider trouble, never fatal
        return False


def _mail_welcome(request, user, leader_name):
    body = (
        "שלום,\n\n"
        f"{leader_name} צירף/ה אותך לכיתה בתכנית מטצים.\n\n"
        "כדי להיכנס בפעם הראשונה, בוחרים סיסמה בקישור הזה:\n"
        f"{welcome_url(request, user)}\n\n"
        f"בפעמים הבאות נכנסים ב {request.build_absolute_uri('/matazim/login/')} "
        f"עם האימייל {user.email} והסיסמה.\n\n"
        "בהצלחה,\nצוות מטצים\n"
    )
    return _send("צורפת לכיתה במטצים", body, user.email)


def _join(student_user, leader, by):
    """Into the leader's class now, the test waived, one line of history."""
    from .direct_views import waive_entrance

    waive_entrance(student_user, leader)
    student = Student.objects.filter(user=student_user).order_by("-cohort_year").first()
    waits = needs_guardian_consent(member_profile(student_user))
    if student is None:
        student = Student.objects.create(
            user=student_user,
            leader=None if waits else leader,
            pending_leader=leader if waits else None,
            status=Student.APPLIED if waits else Student.IN_TRAINING,
        )
        record_arrival(student, by=by, note=NOTE)
    elif waits:
        student.pending_leader = leader
        student.save(update_fields=["pending_leader", "updated_at"])
        set_status(student, Student.APPLIED, by=by, note=NOTE)
    else:
        student.leader = leader
        student.pending_leader = None
        student.save(update_fields=["leader", "pending_leader", "updated_at"])
        set_status(student, Student.IN_TRAINING, by=by, note=NOTE)
    return WAITING if waits else None


def add_one(request, leader, name, email):
    """One typed line. Returns (outcome, user or None)."""
    if not name or not email:
        return BAD, None
    person = User.objects.filter(email__iexact=email).first()
    if person is None:
        from app.models import UserProfile

        with transaction.atomic():
            person = User.objects.create_user(username=email, email=email, password=None)
            UserProfile.objects.update_or_create(user=person, defaults={"display_name": name})
            fields = {"entered_via_matazim": True}
            own = MemberProfile.objects.filter(user=leader.user).first()
            if own is not None and own.school_id:
                fields["school"] = own.school
            MemberProfile.objects.update_or_create(user=person, defaults=fields)
            waits = _join(person, leader, request.user)
        return waits or CREATED, person

    if (person.is_superuser or access.is_program_manager(person) or access.leader_of(person)
            or access.candidate_of(person) or Graduate.objects.filter(user=person).exists()):
        return NOT_STUDENT, person
    student = Student.objects.filter(user=person).order_by("-cohort_year").first()
    if student is not None:
        if student.status == Student.REVOKED:
            return REMOVED, person
        if student.leader_id == leader.pk:
            return ALREADY, person
        if student.leader_id is not None:
            return OTHER_LEADER, person
    with transaction.atomic():
        waits = _join(person, leader, request.user)
    return waits or ADDED, person


def _waiting_to_enter(leader):
    """This leader's students whose account a leader made and nobody has opened."""
    rows = (
        Student.objects.filter(leader=leader, user__last_login__isnull=True)
        .select_related("user", "user__profile")
        .order_by("user__email")
    )
    return [s for s in rows if never_entered(s.user)]


@login_required(login_url=LOGIN_URL)
def add_students(request):
    """`/matazim/leader/add-students/`: the form, what each line came to, and who has not entered."""
    leader = acting_leader(request)
    if leader is None:
        raise PermissionDenied
    looking = viewed_leader(request) is not None
    from .joining_views import _name_of

    leader_name = _name_of(leader)
    results = []
    error = ""
    text = ""
    if request.method == "POST":
        if looking:
            raise PermissionDenied
        action = request.POST.get("action")
        if action == "resend":
            student = get_object_or_404(Student, pk=request.POST.get("student"), leader=leader)
            if not never_entered(student.user):
                return redirect("matazim:add_students")
            sent = _mail_welcome(request, student.user, leader_name)
            return redirect(f"/matazim/leader/add-students/?resent={'1' if sent else '0'}")
        text = request.POST.get("lines") or ""
        lines = parse_lines(text)
        if not lines:
            error = "כתבו שורה לכל תלמיד/ה: שם מלא ואימייל."
        elif len(lines) > MAX_LINES:
            error = f"עד {MAX_LINES} תלמידים בכל פעם."
        else:
            started = _clock()
            for name, email in lines:
                outcome, person = add_one(request, leader, name, email)
                row = {"name": name, "email": email, "outcome": outcome, "words": WORDS[outcome],
                       "ok": outcome in (CREATED, ADDED, ALREADY, WAITING)}
                if outcome == CREATED or (outcome == WAITING and person and never_entered(person)):
                    row["link"] = welcome_url(request, person)
                    in_time = _clock() - started < MAIL_BUDGET
                    row["mailed"] = in_time and _mail_welcome(request, person, leader_name)
                results.append(row)
            text = "\n".join(f"{r['name']}, {r['email']}" for r in results if not r["ok"])

    return render(
        request,
        "matazim/add_students.html",
        shell(
            request, "leader", leader=leader, leader_name=leader_name, looking=looking,
            results=results, error=error, text=text,
            resent=request.GET.get("resent"),
            not_entered=[
                {"student": s, "link": welcome_url(request, s.user)} for s in _waiting_to_enter(leader)
            ],
        ),
    )


def welcome(request, uidb64, token):
    """The first door of an account a leader made: choose a password, and in."""
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (User.DoesNotExist, ValueError, TypeError, OverflowError):
        user = None
    good = (
        user is not None and user.is_active and not user.has_usable_password()
        and default_token_generator.check_token(user, token)
    )
    error = ""
    if good and request.method == "POST":
        password = request.POST.get("password") or ""
        again = request.POST.get("password2") or ""
        if len(password) < 8:
            error = "הסיסמה צריכה להיות באורך 8 תווים לפחות."
        elif password != again:
            error = "שתי הסיסמאות לא זהות. נסו שוב."
        else:
            user.set_password(password)
            user.save(update_fields=["password"])
            auth_login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            from .views import _landing_for, _stamp_entry

            _stamp_entry(user)
            return redirect(_landing_for(user))
    return render(
        request,
        "matazim/first_entry.html",
        shell(request, "login", good=good, error=error, email=user.email if good else ""),
    )
