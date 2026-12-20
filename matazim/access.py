"""Who sees whom.

The whole permission model of מטצים lives in this file, and it is deliberately
small. Nothing else in the app asks "may this person do that". Every screen asks
`visible_students(user)` and works with what comes back.

That is possible because scope is a **property of the data**, not a rule anyone
remembers. A leader cannot reach another leader's students because the query
cannot get there. If someone later writes a view that forgets to check, there is
nothing to forget: the queryset never contained the other students in the first
place.

Five roles, one source each (spec §4.3, settled with Avi 2026-09-11):

    root             User.is_superuser                     everything, every app
    program manager  MemberProfile.is_program_manager      their leaders, and those leaders' students
    leader           having an approved Leader row         their own students, nothing else
    student          having a Student row                  themselves
    visitor          none of the above                     the public pages

Precedence is program manager, then leader, then student. A person can hold more
than one, and this ordering is what decides, so it is stated here rather than
left as an accident of `if` order.

**The word "admin" is retired.** It pointed at root in conversation and at the
program manager on screen, and that ambiguity produced one wrong grant of
superuser before it was caught. If you are reading this because you typed
`is_admin` and it did not exist: you want `is_program_manager`.
"""

from django.db.models import Q

from .models import Leader, MemberProfile, Student

ROOT = "root"
PROGRAM_MANAGER = "program_manager"
LEADER = "leader"
STUDENT = "student"
VISITOR = "visitor"


def is_program_manager(user):
    """Does this person hold the role at all?

    Superusers count, so that root can use every screen a program manager can.
    Note this answers *whether*, never *whose*: scope comes from
    `visible_leaders` and `visible_students`, which treat root and a program
    manager differently on purpose (REQ-M.88).
    """
    if not getattr(user, "is_authenticated", False):
        return False
    if user.is_superuser:
        return True
    # The role is membership of `Institution.managers`, and nothing else says
    # so: the flag this used to read was a second copy of that fact and is gone.
    from .models import Institution

    return Institution.objects.filter(managers=user).exists()


def leader_of(user):
    """The Leader row for this person, or None.

    Two filters, and both are load-bearing.

    An inactive leader is not a leader: REQ-M.67 says deactivating takes away
    the view without touching the roster.

    An **unapproved** leader was never one. REQ-M.93 says signing up through an
    open invite makes a candidate, not a leader, and this is where that is true
    rather than merely displayed. Miss this filter and somebody who followed a
    link that was pinned to a staff-room noticeboard has a roster, an invite
    code of their own, and a view of named minors, before any person said yes.
    That is the same class of mistake as the unauthenticated QR endpoint in
    SPR-M.9, arriving by a different road.
    """
    if not getattr(user, "is_authenticated", False):
        return None
    return Leader.objects.filter(user=user, is_active=True, approved_at__isnull=False).first()


def candidate_of(user):
    """Their unapproved row, if they are waiting on somebody (REQ-M.93)."""
    if not getattr(user, "is_authenticated", False):
        return None
    return Leader.objects.filter(user=user, approved_at__isnull=True).first()


def role_of(user):
    """The highest role this person holds. Precedence: admin, leader, student."""
    if not getattr(user, "is_authenticated", False):
        return VISITOR
    if user.is_superuser:
        return ROOT
    if is_program_manager(user):
        return PROGRAM_MANAGER
    if leader_of(user):
        return LEADER
    if Student.objects.filter(user=user).exists():
        return STUDENT
    return VISITOR


def visible_students(user):
    """The students this person may see. The whole permission model.

    Always a queryset, never a list and never None, so callers can filter,
    count and paginate without asking what they were given.
    """
    if not getattr(user, "is_authenticated", False):
        return Student.objects.none()

    # REQ-M.88 — root is the only role that crosses worlds.
    if user.is_superuser:
        return Student.objects.all()

    if is_program_manager(user):
        # Their world, reached through the leaders they own. A program manager
        # seeing another institution's teenagers is the exact thing tenancy
        # exists to prevent, so this is a join and not an `.all()`.
        #
        # Plus the unclaimed, and that `Q` is the seam where Q15 will be
        # answered. A student who has passed the entrance test and joined
        # nobody has no leader, so no world, and a pure ownership join drops
        # them. Dropping them is the worse failure of the two available today:
        # with one program manager in production it would make a teenager
        # invisible to the only person who could help, and nothing else in the
        # product surfaces them. Including them costs, once a second program
        # manager exists, one manager seeing a name that will end up in the
        # other's institution. When Q15 is answered this line changes and the
        # test on it changes with it.
        return Student.objects.filter(Q(leader__institution__managers=user) | Q(leader__isnull=True))

    if leader := leader_of(user):
        return Student.objects.filter(leader=leader)

    return Student.objects.filter(user=user)


def visible_leaders(user):
    """Leaders this person may see (REQ-M.88).

    Root crosses every world. A program manager sees the leaders they own, and
    another program manager's are not hidden but unreachable. A leader sees
    themselves, which is what lets one function answer for every screen.
    """
    if not getattr(user, "is_authenticated", False):
        return Leader.objects.none()
    if user.is_superuser:
        return Leader.objects.all()
    if is_program_manager(user):
        return Leader.objects.filter(institution__managers=user)
    if leader := leader_of(user):
        return Leader.objects.filter(pk=leader.pk)
    return Leader.objects.none()


def joinable_leaders():
    """Who a student may ask to join (REQ-M.10).

    Deactivated leaders are gone from here and take no new students, while
    keeping every student they already have.

    **Not scoped by world, and that is Q15 rather than an oversight.** A student
    arriving by invite is already inside a world; a student arriving cold has
    not declared one, so there is nothing yet to scope by. With one program
    manager in production this shows exactly the right list. With two it would
    show one institution's staff to the other's applicants, and the answer is a
    product decision (invite-only, pick an institution first, or a door per
    program manager) rather than a filter somebody can add here.
    """
    return Leader.objects.filter(is_active=True)


def unclaimed_students():
    """Students nobody has taken yet. A program manager's queue, not an error state.

    Deliberately not scoped by world, because an unclaimed student has no leader
    and therefore belongs to no world yet. That is Q15: someone who arrives
    without an invite has not declared which institution they are joining. Until
    that is answered, this is the one place a program manager can see beyond
    their own leaders, and it shows only people who belong to nobody.
    """
    return Student.objects.filter(leader__isnull=True)


def can_manage_leaders(user):
    """Assigning and deactivating leaders is what the role exists to do."""
    return is_program_manager(user)


def visible_events(user):
    """REQ-M.27, §4.4 — the events aimed at this person.

    Scope as a property of the queryset, like `visible_students` and
    `visible_leaders`, so no screen has to remember to filter and none of them
    can filter differently.

    Aimed rather than broadcast: a member sees their institution's
    whole-programme events plus anything aimed at their leader or one of their
    classes. A day for another school's ninth-graders is not merely hidden from
    them, it was never in the queryset.
    """
    from django.db.models import Q

    from .models import Event

    if not getattr(user, "is_authenticated", False):
        return Event.objects.none()

    if user.is_superuser:
        return Event.objects.all()

    if is_program_manager(user):
        return Event.objects.filter(institution__managers=user)

    if leader := leader_of(user):
        return Event.objects.filter(
            Q(institution=leader.institution)
        ).filter(
            Q(for_everyone=True) | Q(leaders=leader) | Q(classes__leader=leader)
        ).distinct()

    student = Student.objects.filter(user=user).select_related("leader").first()
    if student and student.leader:
        return Event.objects.filter(
            institution=student.leader.institution
        ).filter(
            Q(for_everyone=True)
            | Q(leaders=student.leader)
            | Q(classes__in=student.classes.all())
        ).distinct()

    # A member with no leader belongs to no institution yet, so no institution's
    # diary is theirs. Not an error: REQ-M.65 says that is a normal state.
    return Event.objects.none()


def public_events():
    """REQ-M.129 — what a stranger may see.

    Only what somebody ticked, and never cancelled ones. A public page about a
    programme for fourteen-year-olds is a public statement of when and where
    children gather, so the default is that the programme's diary is its own
    business.
    """
    from .models import Event

    return Event.objects.filter(is_public=True, cancelled_at__isnull=True)


def institution_of(user):
    """Which institution's world this person writes into, or None.

    One function because four roles reach the same answer by four different
    routes, and a screen that worked it out for itself would eventually work it
    out differently. A program manager is their own institution; a leader
    belongs to theirs; a member belongs to their leader's.

    None is a real answer, not an error: a member with no leader yet (REQ-M.65)
    and a candidate waiting on approval (REQ-M.99) both belong to no world, and
    the thing to do about that is refuse the write rather than guess a world.
    """
    if not getattr(user, "is_authenticated", False):
        return None

    from .models import Institution

    if not user.is_superuser:
        mine = Institution.objects.filter(managers=user).first()
        if mine is not None:
            return mine

    if leader := leader_of(user):
        return leader.institution

    student = Student.objects.filter(user=user).select_related("leader").first()
    if student and student.leader:
        return student.leader.institution

    # Root last, deliberately. A superuser who also runs an institution should
    # write into that one, not into a special case.
    if user.is_superuser:
        return Institution.default()

    return None


def visible_entrance_attempts(user):
    """REQ-M.183, §4.4 - the entrance hand-ins this person may read.

    A program manager reads their own institution's members *and* the members who
    have taken the test and joined nobody yet. That second group is the seam
    `visible_students` already documents (Q15): a teenager who passed the test and
    is nobody's has no leader and so no world, and dropping them would make them
    invisible to the only person who can approve them. A leader reads their own
    students'. Root reads all. Writing is not decided here.
    """
    from django.db.models import Q

    from .models import EntranceAttempt

    base = EntranceAttempt.objects.filter(submitted_at__isnull=False)
    if not getattr(user, "is_authenticated", False):
        return base.none()
    if user.is_superuser:
        return base
    if is_program_manager(user):
        owned = Student.objects.filter(leader__institution__managers=user).values("user_id")
        claimed = Student.objects.filter(leader__isnull=False).values("user_id")
        return base.filter(
            Q(member__user_id__in=owned) | ~Q(member__user_id__in=claimed)
        )
    if leader := leader_of(user):
        return leader_entrance_attempts(leader)
    return base.none()


def leader_schools(leader):
    """REQ-M.208 - the schools a leader is at: their classes', and their own.

    A leader on day one has no class yet, and the school they chose when they
    signed up (REQ-M.195) is the only thing that says where they are.
    """
    names = set(leader.school_names)
    profile = MemberProfile.objects.filter(user_id=leader.user_id).select_related("school").first()
    if profile is not None and profile.school_id:
        names.add(profile.school.name)
    return sorted(names)


def leader_entrance_attempts(leader):
    """REQ-M.208, §4.4 - the entrance hand-ins a leader reads and decides.

    Naomi, 2026-10-29: the leaders see everyone who took the entrance test, with
    the file, and approve them or not. The test comes before joining a leader
    (C14), so a test-taker is nobody's student yet. A leader reads their own
    students' hand-ins and those of test-takers who are nobody's and chose the
    leader's school when signing up. A test-taker from another school, or one who
    chose no school, stays with the programme team (`visible_entrance_attempts`).
    """
    from .models import EntranceAttempt

    own = Student.objects.filter(leader=leader).values("user_id")
    claimed = Student.objects.filter(leader__isnull=False).values("user_id")
    return EntranceAttempt.objects.filter(submitted_at__isnull=False).filter(
        Q(member__user_id__in=own)
        | (~Q(member__user_id__in=claimed) & Q(member__user__matazim_leader__isnull=True)
           & Q(member__school__name__in=leader_schools(leader)))
    )


def visible_site_updates(user):
    """REQ-M.184, §4.4 - the change notes this person reads: their institution's.

    A person with no institution yet reads the programme's one institution's
    notes (the same fallback `visible_milestones` uses), because "what changed"
    is something a newcomer is entitled to see.
    """
    from .models import Institution, SiteUpdate

    institution = None
    if getattr(user, "is_authenticated", False):
        institution = institution_of(user)
    institution = institution or Institution.default()
    if institution is None or not getattr(user, "is_authenticated", False):
        return SiteUpdate.objects.none()
    return SiteUpdate.objects.filter(institution=institution)


def visible_milestones(user):
    """REQ-M.186, §4.4 - the year's schedule this person reads.

    Unlike events, the schedule is public: it is the table the client showed
    the schools at the exposure Zoom, and the annual path is one of the pages
    that are open to a stranger (REQ-M.5). A stranger and a person with no
    institution yet get the programme's one institution's schedule, which is
    the same fact `Institution.default()` already states for stamping
    ownership. Anyone attached to an institution gets that institution's own.
    Writing is not decided here: the program manager's screen and the API
    check the role.
    """
    from .models import Institution, ProgramMilestone

    institution = None
    if getattr(user, "is_authenticated", False):
        institution = institution_of(user)
    institution = institution or Institution.default()
    if institution is None:
        return ProgramMilestone.objects.none()
    return ProgramMilestone.objects.filter(institution=institution)


def visible_posts(user):
    """REQ-M.26, §4.4 — the community rows this person may read.

    Scope as a property of the queryset, like `visible_students` and
    `visible_events`, so no screen has to remember to filter and none of them
    can filter differently. The REST API (REQ-M.134) reads this same function,
    which is the point of it existing: one scope, not one per consumer.

    Hidden rows are not filtered here. Who may see a taken-down post is a
    different question from which institution it belongs to, and folding the two
    together would make the program manager's own moderation view impossible to
    write without going around the scope. `readable_posts` answers that one.
    """
    from .models import Post

    if not getattr(user, "is_authenticated", False):
        return Post.objects.none()

    if user.is_superuser:
        return Post.objects.all()

    institution = institution_of(user)
    if institution is None:
        # A candidate or an unattached member. Not an error, and not everybody's
        # feed either (§4.12: a candidate has no standing in the room yet).
        return Post.objects.none()

    return Post.objects.filter(institution=institution)


def readable_posts(user):
    """What actually appears in the feed: visible, minus what was taken down.

    A hidden post stays readable to the person who wrote it and to the program
    manager, and to nobody else. The writer, because REQ-M.131 says a take-down
    has to be legible to the person it happened to: a post that simply vanishes
    teaches them nothing. The program manager, because she is the one who did
    it and has to be able to look at what she has done.
    """
    rows = visible_posts(user)
    if is_program_manager(user):
        return rows
    return rows.filter(Q(hidden_at__isnull=True) | Q(author=user))


# --- The rest of the model, scoped the same way -----------------------------
#
# Added 2026-09-14 for the REST API (REQ-M.139, methodology Rule 6). Every one
# of these derives from `visible_students` or `visible_leaders` rather than
# rebuilding the tenancy rule, because a second copy of that rule is a second
# thing that can be wrong, and this file exists precisely so there is one.
#
# An API and a page that answer "who may see this" differently is the failure
# this whole module is built to make impossible.


def visible_classes(user):
    """Classes, reached through their leader."""
    from .models import StudyClass

    if not getattr(user, "is_authenticated", False):
        return StudyClass.objects.none()
    if user.is_superuser:
        return StudyClass.objects.all()
    if student := Student.objects.filter(user=user).first():
        # A member sees the classes they are in, which is how a class appears
        # on their own screen at all. Not their leader's whole timetable.
        return StudyClass.objects.filter(students=student)
    return StudyClass.objects.filter(leader__in=visible_leaders(user))


def visible_members(user):
    """`MemberProfile` rows: yourself, and the people you are responsible for.

    A leader sees their own students' profiles, because the roster shows a name
    and a standing. Nobody sees the profile of somebody who is not theirs, which
    includes a leader and another leader's student: the case `visible_students`
    already refuses.
    """

    if not getattr(user, "is_authenticated", False):
        return MemberProfile.objects.none()
    if user.is_superuser:
        return MemberProfile.objects.all()

    mine = Q(user=user)
    theirs = Q(user__in=visible_students(user).values("user"))
    if is_program_manager(user):
        theirs = theirs | Q(user__in=visible_leaders(user).values("user"))
    return MemberProfile.objects.filter(mine | theirs).distinct()


def visible_attempts(user):
    """Entrance-test attempts (REQ-M.80).

    Through `visible_members`, so a leader sees their own students' and nobody
    else's. The file itself is never handed out by a queryset: it lives outside
    MEDIA_ROOT and only `entrance_views.attempt_file` gives one up, after asking
    who is looking.
    """
    from .models import EntranceAttempt

    if not getattr(user, "is_authenticated", False):
        return EntranceAttempt.objects.none()
    return EntranceAttempt.objects.filter(member__in=visible_members(user))


def visible_submissions(user):
    """Work handed in, reached through the student who handed it in."""
    from .models import Submission

    if not getattr(user, "is_authenticated", False):
        return Submission.objects.none()
    return Submission.objects.filter(student__in=visible_students(user))


def visible_feedback(user):
    """What was said about that work."""
    from .models import Feedback

    if not getattr(user, "is_authenticated", False):
        return Feedback.objects.none()
    return Feedback.objects.filter(submission__in=visible_submissions(user))


def visible_status_logs(user):
    """The record of who decided what about whom (REQ-M.21)."""
    from .models import StatusLog

    if not getattr(user, "is_authenticated", False):
        return StatusLog.objects.none()
    return StatusLog.objects.filter(student__in=visible_students(user))


def visible_certificates(user):
    """Certificates, through the student.

    Not how a stranger verifies one. That goes by `public_id` through
    `certificate_views.verify`, which is public on purpose: a school checking a
    printed certificate has no account (REQ-M.20).
    """
    from .models import MatazCertificate

    if not getattr(user, "is_authenticated", False):
        return MatazCertificate.objects.none()
    return MatazCertificate.objects.filter(student__in=visible_students(user))


def visible_applications(user):
    """What somebody wrote when they asked to join (REQ-M.16).

    Two ways in, and the second matters: the leader who was *asked* may read it
    before they accept, because that is the whole point of the form. Until they
    accept, the applicant is not yet their student, so going through
    `visible_students` alone would hide the thing the leader is deciding on.
    """
    from .models import Application

    if not getattr(user, "is_authenticated", False):
        return Application.objects.none()
    if user.is_superuser:
        return Application.objects.all()

    return Application.objects.filter(
        Q(student__in=visible_students(user)) | Q(asked__in=visible_leaders(user))
    ).distinct()


def visible_notifications(user):
    """Your own bell, and nobody else's, ever.

    No role reads another person's notifications, not a leader and not a program
    manager. A notification is a pointer to something they can already reach if
    they are entitled to it, so there is nothing here a staff member needs and a
    good deal that is none of their business.
    """
    from .models import Notification

    if not getattr(user, "is_authenticated", False):
        return Notification.objects.none()
    return Notification.objects.filter(user=user)


def visible_invites(user):
    """Leader invitations (REQ-M.79).

    A program manager's own. Deliberately unreadable by a leader: an invite
    carries a token that attaches its holder to somebody with no confirmation,
    so the list of live invites is a list of live keys.
    """
    from .models import LeaderInvite

    if not getattr(user, "is_authenticated", False):
        return LeaderInvite.objects.none()
    if user.is_superuser:
        return LeaderInvite.objects.all()
    if is_program_manager(user):
        return LeaderInvite.objects.filter(institution__managers=user)
    return LeaderInvite.objects.none()


def visible_targets(user):
    """The entrance-test bank (REQ-M.62). Staff only, and not scoped further.

    The bank is one shared set of objects rather than anybody's property: there
    is nothing per-institution about a cube. Not public, because listing every
    target next to its brief is most of the test.
    """
    from .models import EntranceTarget

    if not is_program_manager(user):
        return EntranceTarget.objects.none()
    return EntranceTarget.objects.all()


def visible_retention_runs(user):
    """Who approved which deletion (REQ-M.87). Your own, and read-only.

    Scoped by who ran it, not merely by holding the role. Found 2026-09-14 by
    the sweep in `test_spr_m_34.py`, which asked every endpoint for everything
    from inside one institution: this one returned the other institution's
    deletion history. "Manager X deleted N rows at time T" is an operational
    record about somebody else's programme, and the fact that it names no
    teenager does not make it ours to read.
    """
    from .models import RetentionRun

    if not is_program_manager(user):
        return RetentionRun.objects.none()
    if user.is_superuser:
        return RetentionRun.objects.all()
    return RetentionRun.objects.filter(ran_by=user)


def visible_sessions(user):
    """REQ-M.32 — פרקטיקום, reached through the student who ran it.

    A leader reads their own מטצים's teaching because a leader who approves
    work and signs a certificate should be able to see the thing being
    certified. Nobody else does: a session is a teenager's own account of their
    own year, including what they found hard.
    """
    from .models import TeachingSession

    if not getattr(user, "is_authenticated", False):
        return TeachingSession.objects.none()
    return TeachingSession.objects.filter(student__in=visible_students(user))


def visible_institutions(user):
    """REQ-M.139 — the institution row itself, for its own managers and root.

    Added with `Institution` (SPR-M.40). Nobody who is not running a programme
    has a reason to read this: a leader and a member reach their institution's
    name through their own screens, never through this endpoint, so there is
    nothing here for them.
    """
    from .models import Institution

    if not getattr(user, "is_authenticated", False):
        return Institution.objects.none()
    if user.is_superuser:
        return Institution.objects.all()
    return Institution.objects.filter(managers=user)


def visible_course_slugs(user):
    """Every הדרכה this person may see and take inside מטצים.

    SPR-M.52. One function because four screens ask the same question and a
    second opinion would eventually answer differently: the courses list, the
    course page, the lesson page and the hand-in all gate on this.

    Three sources, in the order a member would name them:

    1. **The programme's own two.** `REQUIRED_COURSE_SLUGS` is what REQ-M.76
       makes a מטצ out of, and it is never withdrawable by anybody.
    2. **What their leader put on the shelf**, out of the pool Avi allows
       (`OfferedCourse`). Exposure, not a requirement: Avi, 2026-09-16 and
       again on the 19th.
    3. **Anything they already started.** A member who began a course on the
       main site keeps it here, whatever anybody has chosen since, because
       taking away a course somebody is half-way through is not curation.

    A member with no leader gets 1 and 3, which is right: REQ-M.65 says having
    no leader yet is a normal state, and it must not cost them the track or
    their own history.

    SPR-M.59 adds a fourth, the widest: **the open basics** (REQ-M.163), every
    active `OfferedCourse` marked `open_to_all`. Any signed-in account has
    them, with no leader, no shelf entry and no test. Avi, 2026-10-12.
    """
    from app.models import Enrollment

    from .content import REQUIRED_COURSE_SLUGS
    from .models import LeaderCourse

    slugs = set(REQUIRED_COURSE_SLUGS)
    if not getattr(user, "is_authenticated", False):
        return slugs

    slugs |= open_slugs()

    leader = leader_of(user)
    if leader is None:
        student = _student_row(user)
        leader = student.leader if student else None
    if leader is not None:
        offered = shelvable_slugs()
        slugs |= {
            row.slug
            for row in LeaderCourse.objects.filter(leader=leader)
            if row.slug in offered
        }

    slugs |= set(
        Enrollment.objects.filter(user=user).values_list("course__slug", flat=True)
    )
    # REQ-M.217 - an approved graduate may go back over every הדרכה of the
    # programme, for review and practice: the whole live pool.
    graduate = graduate_of(user)
    if graduate is not None and graduate.is_approved:
        slugs |= shelvable_slugs()
    return slugs


# ------------------------------------------------------------- בוגרי מטצים


def graduate_of(user):
    """This person's row in the graduates' space, approved or not, or None (REQ-M.216)."""
    if not getattr(user, "is_authenticated", False):
        return None
    from .models import Graduate

    return Graduate.objects.filter(user=user).select_related("leader", "school").first()


def visible_graduates(user):
    """The graduates this person may see. The same shape as `visible_students`.

    Root sees all; a program manager the graduates of their institution's leaders
    and any with no leader; a leader their own; a graduate themselves.
    """
    from .models import Graduate

    if not getattr(user, "is_authenticated", False):
        return Graduate.objects.none()
    if user.is_superuser:
        return Graduate.objects.all()
    if is_program_manager(user):
        return Graduate.objects.filter(
            Q(leader__institution__managers=user) | Q(leader__isnull=True)
        ).distinct()
    if leader := leader_of(user):
        return Graduate.objects.filter(leader=leader)
    return Graduate.objects.filter(user=user)


def visible_practicum_reports(user):
    """REQ-M.219 - a graduate's reports, reached through the graduate."""
    from .models import PracticumReport

    if not getattr(user, "is_authenticated", False):
        return PracticumReport.objects.none()
    return PracticumReport.objects.filter(graduate__in=visible_graduates(user))


def _graduate_world(user):
    """The institution whose graduate content this person reads."""
    from .models import Institution

    graduate = graduate_of(user)
    if graduate is not None and graduate.leader_id:
        return graduate.leader.institution
    return institution_of(user) or Institution.default()


def _for_graduates(model, user):
    if not getattr(user, "is_authenticated", False):
        return model.objects.none()
    if user.is_superuser:
        return model.objects.all()
    world = _graduate_world(user)
    if world is None:
        return model.objects.filter(institution__isnull=True)
    return model.objects.filter(Q(institution=world) | Q(institution__isnull=True))


def visible_graduate_dates(user):
    """REQ-M.220 - the graduates' peak days: their institution's, and the ones for all."""
    from .models import GraduateDate

    return _for_graduates(GraduateDate, user)


def visible_graduate_resources(user):
    """REQ-M.218 - the content on the graduates' two shelves."""
    from .models import GraduateResource

    return _for_graduates(GraduateResource, user)


def visible_graduate_meetings(user):
    """REQ-M.226 - the meetings on the graduates' yearly track."""
    from .models import GraduateMeeting

    return _for_graduates(GraduateMeeting, user)


def visible_graduate_attendance(user):
    """REQ-M.226 - the leader's confirmations, reached through the graduate."""
    from .models import GraduateAttendance

    if not getattr(user, "is_authenticated", False):
        return GraduateAttendance.objects.none()
    return GraduateAttendance.objects.filter(graduate__in=visible_graduates(user))


def visible_graduate_course_approvals(user):
    """REQ-M.227 - the leader's approvals of finished הדרכות, through the graduate."""
    from .models import GraduateCourseApproval

    if not getattr(user, "is_authenticated", False):
        return GraduateCourseApproval.objects.none()
    return GraduateCourseApproval.objects.filter(graduate__in=visible_graduates(user))


def visible_student_meetings(user):
    """REQ-M.228 - the meetings on the first-year students' year path.

    The person's institution's and the ones for everybody; a stranger or somebody
    with no institution yet sees the ones for everybody and the programme's own.
    """
    from .models import Institution, StudentMeeting

    if not getattr(user, "is_authenticated", False):
        return StudentMeeting.objects.none()
    if user.is_superuser:
        return StudentMeeting.objects.all()
    institution = institution_of(user) or Institution.default()
    if institution is None:
        return StudentMeeting.objects.filter(institution__isnull=True)
    return StudentMeeting.objects.filter(Q(institution=institution) | Q(institution__isnull=True))


def visible_student_attendance(user):
    """REQ-M.228 - the leader's confirmations, reached through the student."""
    from .models import StudentAttendance

    if not getattr(user, "is_authenticated", False):
        return StudentAttendance.objects.none()
    return StudentAttendance.objects.filter(student__in=visible_students(user))


def visible_path_approvals(user):
    """REQ-M.237 - the leader's approvals of path steps: the students one sees, and one's own."""
    from .models import PathStepApproval

    if not getattr(user, "is_authenticated", False):
        return PathStepApproval.objects.none()
    return PathStepApproval.objects.filter(
        Q(student__in=visible_students(user)) | Q(student__user=user)
    ).distinct()


# --- SPR-M.93: a graduate's group of grade 9 students (REQ-M.233) -------------
#
# Avi, 2026-12-02: a graduate sees only the grade 9 students who joined their
# group. That is a reach of its own, beside `visible_students` and not inside it:
# a graduate is not a leader, and their students are only the active members of
# their one group. The other members of a group never see each other.


def mentor_group_of(user):
    """The approved graduate's own group, made the first time it is asked for, or None."""
    graduate = graduate_of(user)
    if graduate is None or not graduate.is_approved:
        return None
    from .models import MentorGroup

    group, _ = MentorGroup.objects.get_or_create(graduate=graduate)
    return group


def mentor_students(user):
    """The students in this graduate's group, active members only."""
    from .models import MentorMembership

    if not getattr(user, "is_authenticated", False):
        return Student.objects.none()
    return Student.objects.filter(
        mentor_membership__group__graduate__user=user,
        mentor_membership__group__graduate__approved_at__isnull=False,
        mentor_membership__status=MentorMembership.ACTIVE,
    )


def visible_mentor_groups(user):
    """The graduate's own; their leader's and the team's; the group a student is in or asked."""
    from .models import MentorGroup

    if not getattr(user, "is_authenticated", False):
        return MentorGroup.objects.none()
    if user.is_superuser:
        return MentorGroup.objects.all()
    return MentorGroup.objects.filter(
        Q(graduate__in=visible_graduates(user)) | Q(memberships__student__in=visible_students(user))
    ).distinct()


def visible_mentor_memberships(user):
    """A student sees their own row, never the other members'; the graduate, their leader
    and the team see the group's."""
    from .models import MentorMembership

    if not getattr(user, "is_authenticated", False):
        return MentorMembership.objects.none()
    if user.is_superuser:
        return MentorMembership.objects.all()
    return MentorMembership.objects.filter(
        Q(group__graduate__in=visible_graduates(user)) | Q(student__in=visible_students(user))
    ).distinct()


def visible_mentor_messages(user):
    """The graduate's messages: to the group they were sent to, or to the one student."""
    from .models import MentorMembership, MentorMessage

    if not getattr(user, "is_authenticated", False):
        return MentorMessage.objects.none()
    if user.is_superuser:
        return MentorMessage.objects.all()
    mine = visible_students(user)
    return MentorMessage.objects.filter(
        Q(group__graduate__in=visible_graduates(user))
        | Q(student__in=mine)
        | Q(
            student__isnull=True,
            group__memberships__student__in=mine,
            group__memberships__status=MentorMembership.ACTIVE,
        )
    ).distinct()


def visible_mentor_sessions(user):
    """The group's meetings: for the graduate, their leader and the team, and for whoever was there."""
    from .models import MentorSession

    if not getattr(user, "is_authenticated", False):
        return MentorSession.objects.none()
    if user.is_superuser:
        return MentorSession.objects.all()
    return MentorSession.objects.filter(
        Q(group__graduate__in=visible_graduates(user)) | Q(present__in=visible_students(user))
    ).distinct()


def open_slugs():
    """The open basics at this moment (REQ-M.163): active and open_to_all.

    Read on every request, like `shelvable_slugs`, so root withdrawing one
    takes effect for everyone who had not started it.
    """
    from .models import OfferedCourse

    return set(
        OfferedCourse.objects.filter(is_active=True, open_to_all=True)
        .values_list("slug", flat=True)
    )


def shelvable_slugs():
    """The live pool: what a leader may put on a shelf at this moment.

    One function because three places ask it and they must never answer
    differently: the shelf screen filters its list by it, the API validates a
    write against it, and `visible_course_slugs` above re-reads it on every
    request, which is what makes withdrawal take effect for members who had not
    started the course.
    """
    from .models import OfferedCourse

    return set(
        OfferedCourse.objects.filter(is_active=True).values_list("slug", flat=True)
    )


def visible_offered_courses(user):
    """The pool itself (SPR-M.52), as rows rather than slugs.

    Root reads all of it, including what has been withdrawn, because root is
    who decides the pool and a withdrawal is a row root can bring back. A
    leader and a program manager read what is live, which is the list a leader
    chooses from and nothing more.

    A member gets nothing here, and that is the feature rather than caution:
    the pool is everything a leader *could* open, and a member seeing it would
    be shown הדרכות their own leader deliberately did not put in front of them.
    """
    from .models import OfferedCourse

    if not getattr(user, "is_authenticated", False):
        return OfferedCourse.objects.none()
    if user.is_superuser:
        return OfferedCourse.objects.all()
    if is_program_manager(user) or leader_of(user):
        return OfferedCourse.objects.filter(is_active=True)
    return OfferedCourse.objects.none()


def visible_leader_courses(user):
    """One leader's shelf, reached through the leader (SPR-M.52).

    Scoped by `visible_leaders` rather than by a filter of its own, so this
    inherits REQ-M.88's answer instead of giving a second one: a leader sees
    their own shelf, a program manager sees their institution's leaders'
    shelves, root sees every shelf, and a member sees none of them. A member
    reads what their leader chose on the הדרכות screen, which is the shelf
    turned into an offer; the row that produced it is the leader's working
    surface, not theirs.
    """
    from .models import LeaderCourse

    if not getattr(user, "is_authenticated", False):
        return LeaderCourse.objects.none()
    return LeaderCourse.objects.filter(leader__in=visible_leaders(user))


def _student_row(user):
    from .models import Student

    return Student.objects.filter(user=user).select_related("leader").first()


# --- SPR-M.60: open classes ---------------------------------------------------
#
# Two scopes and a lookup, and nothing else queries the open tables directly
# (REQ-M.173). A program manager and a leader get no view into somebody else's
# open class: this is a different world from the roster, joined to it only at
# `User`.


def visible_open_classes(user):
    """Classes I own, classes I am in, everything for root."""
    from .models import OpenClass

    if not getattr(user, "is_authenticated", False):
        return OpenClass.objects.none()
    if user.is_superuser:
        return OpenClass.objects.all()
    return OpenClass.objects.filter(
        Q(owner=user)
        | Q(
            members__user=user,
            members__ended_at__isnull=True,
            archived_at__isnull=True,
        )
    ).distinct()


def visible_open_members(user):
    """Active members of classes I own, my own memberships, everything for root.

    Members do not see each other (Q18): the second term is a person's own
    rows, never the class's.
    """
    from .models import OpenClassMember

    if not getattr(user, "is_authenticated", False):
        return OpenClassMember.objects.none()
    if user.is_superuser:
        return OpenClassMember.objects.all()
    return OpenClassMember.objects.filter(
        Q(open_class__owner=user, open_class__archived_at__isnull=True, ended_at__isnull=True)
        | Q(user=user, ended_at__isnull=True)
    ).distinct()


def open_class_for_code(code):
    """The one class a code names, while it is open and not archived."""
    from .models import OpenClass
    from .open_class import code_matches

    code = (code or "").strip()
    if not code:
        return None
    row = OpenClass.objects.filter(code=code, is_open=True, archived_at__isnull=True).first()
    if row is None or not code_matches(code, row.code):
        return None
    return row


def visible_activity_events(user):
    """SPR-M.99. A moment belongs to the person it is about: yourself, and the
    people you are responsible for, through `visible_members`. Read only, and
    in the product read only in aggregate."""
    from .models import ActivityEvent

    if not getattr(user, "is_authenticated", False):
        return ActivityEvent.objects.none()
    if user.is_superuser:
        return ActivityEvent.objects.all()
    return ActivityEvent.objects.filter(
        Q(user=user) | Q(user__in=visible_members(user).values("user"))
    )
