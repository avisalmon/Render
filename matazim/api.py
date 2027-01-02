"""The REST API for מטצים (REQ-M.134, REQ-M.139, methodology Rule 6).

Full documented CRUD over every model in this app, one `ModelViewSet` each,
registered on a router under `/matazim/api/`. DRF's browsable API is the
documentation, which is the call this site already made for ustrip.

**Every queryset comes from `matazim/access.py`, and that is the point of the
whole file.** §4.4 says scope is a property of the data rather than a rule
anybody remembers. An API that derived its own scope would be a second answer to
"who may see this", free to drift from the one the screens use, and the drift
stays invisible until somebody reads another institution's child's words. So
`Scoped.get_queryset` calls one function and there is nowhere else to put a
filter.

**Some verbs are refused, and the refusal is a requirement rather than a gap.**
Rule 6 asks for real CRUD instead of the couple of verbs a screen happens to
need. It does not ask for a way around rules this product already has:
`StatusLog` and `Feedback` are append-only, a certificate is issued and revoked
rather than deleted, a retry is a new attempt rather than an edit, and נעמי's
request text is hers. Where a verb is forbidden, the mixins below say so in
words and a test holds each one. `docs/matazim/data_model.md` §5 lists them all
in one table so nobody has to find out by trying.

Written 2026-09-14, when Avi stopped feature work to bring this app onto the
methodology's principles. The community module (SPR-M.32) was the first with an
API; this is the other seventeen models.
"""

from django.utils import timezone
from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.renderers import JSONRenderer

from . import access
from .models import (
    Application,
    EntranceAttempt,
    EntranceTarget,
    Event,
    PathStepApproval,
    ProgramMilestone,
    School,
    SchoolAlias,
    SiteUpdate,
    StudentAttendance,
    StudentMeeting,
    MentorGroup,
    MentorMembership,
    MentorMessage,
    ActivityEvent,
    MentorSession,
    Feedback,
    Graduate,
    GraduateAttendance,
    GraduateCourseApproval,
    GraduateDate,
    GraduateMeeting,
    GraduateResource,
    Institution,
    Leader,
    LeaderCourse,
    PracticumReport,
    LeaderInvite,
    MatazCertificate,
    MemberProfile,
    Notification,
    OpenClass,
    OpenClassMember,
    OfferedCourse,
    Post,
    RetentionRun,
    StatusLog,
    Student,
    StudyClass,
    Submission,
    TeachingSession,
)
from .serializers import (
    ActivityEventSerializer,
    ApplicationSerializer,
    EntranceAttemptSerializer,
    EntranceTargetSerializer,
    EventSerializer,
    PathStepApprovalSerializer,
    ProgramMilestoneSerializer,
    SchoolAliasSerializer,
    SchoolSerializer,
    SiteUpdateSerializer,
    StudentAttendanceSerializer,
    StudentMeetingSerializer,
    MentorGroupSerializer,
    MentorMembershipSerializer,
    MentorMessageSerializer,
    MentorSessionSerializer,
    FeedbackSerializer,
    GraduateAttendanceSerializer,
    GraduateCourseApprovalSerializer,
    GraduateDateSerializer,
    GraduateMeetingSerializer,
    GraduateResourceSerializer,
    GraduateSerializer,
    InstitutionSerializer,
    PracticumReportSerializer,
    LeaderCourseSerializer,
    LeaderInviteSerializer,
    LeaderSerializer,
    MatazCertificateSerializer,
    MemberProfileSerializer,
    NotificationSerializer,
    OfferedCourseSerializer,
    OpenClassMemberSerializer,
    OpenClassSerializer,
    PostSerializer,
    RetentionRunSerializer,
    StatusLogSerializer,
    StudentSerializer,
    StudyClassSerializer,
    SubmissionSerializer,
    TeachingSessionSerializer,
)

# --------------------------------------------------------------- foundations


class IsSignedIn(permissions.BasePermission):
    """The floor. Nothing in this app is readable by a stranger through the API.

    The public surfaces of מטצים are pages, not endpoints: the events page, the
    certificate verification page, the recruitment sections. Each of those has a
    view that decides exactly what a stranger may see, and none of them needs a
    queryset handed to an anonymous client.
    """

    def has_permission(self, request, view):
        return bool(getattr(request.user, "is_authenticated", False))


class IsProgramManager(permissions.BasePermission):
    message = "רק מנהל/ת התוכנית."

    def has_permission(self, request, view):
        return access.is_program_manager(request.user)


class IsRoot(permissions.BasePermission):
    """The narrowest role here, and the one the least code should need.

    REQ-M.114's shape: a program manager runs a programme, root decides what
    the programme *is*. Used where a write is a decision taken once for
    everybody rather than one institution's business.
    """

    message = "ההחלטה היא של מנהל המוצר."

    def has_permission(self, request, view):
        return bool(getattr(request.user, "is_superuser", False))


class IsInTheProgramme(permissions.BasePermission):
    """Signed in and belonging to an institution.

    A candidate is signed in and belongs to nobody yet (REQ-M.99), so they get
    the same answer here as on the screen: not yours yet.
    """

    message = "הקהילה נפתחת כשמצטרפים לתוכנית."

    def has_permission(self, request, view):
        if not getattr(request.user, "is_authenticated", False):
            return False
        return access.institution_of(request.user) is not None


def _refuse_if_frozen(user):
    """F-M.50.8, decided by Avi 2026-09-20: a certified מטצ's work is frozen.

    Here rather than inside each viewset, and asking `certification` rather than
    re-reading the certificate table, so the rule has one definition and the
    screens and the API cannot drift about what "certified" means.

    Applied to the work and to the practicum: both are what a leader had in
    front of them when they certified somebody by hand. It is not applied to
    posts, which are talk rather than evidence, and not to the right to erasure,
    which removes the account and everything in it.
    """
    from .certification import FROZEN_REFUSAL, work_is_frozen

    if work_is_frozen(user):
        raise PermissionDenied(FROZEN_REFUSAL)


class Scoped(viewsets.ModelViewSet):
    """Base for every viewset here: the queryset is `access.<scope>(user)`.

    Subclasses set `scope` to the function and never override `get_queryset` to
    add a filter of their own. If a subclass needs a different set of rows, the
    place to change it is `access.py`, so the screens change with it.
    """

    permission_classes = [IsSignedIn]
    scope = None

    def get_queryset(self):
        assert self.scope is not None, "a viewset here must name its access scope"
        return self.scope(self.request.user)


class ReadOnlyScoped(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Readable, never written through the API.

    A refused verb here returns 405, which is the honest answer: the route
    exists and that method is not part of it. What it must never be is a verb
    that quietly succeeds and breaks a rule somewhere else.
    """

    permission_classes = [IsSignedIn]
    scope = None

    def get_queryset(self):
        assert self.scope is not None
        return self.scope(self.request.user)


class NoDeleteMixin:
    def destroy(self, request, *args, **kwargs):
        raise PermissionDenied(self.delete_refusal)


class NoUpdateMixin:
    def update(self, request, *args, **kwargs):
        raise PermissionDenied(self.update_refusal)

    def partial_update(self, request, *args, **kwargs):
        raise PermissionDenied(self.update_refusal)


class InstitutionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                          mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """REQ-M.139, REQ-M.143 — the tenancy root, readable and renameable by its
    own managers.

    No create, no delete: there is no screen that makes a second institution
    yet, and a POST here would be exactly the kind of quiet capability Rule 6
    warns against building before it is asked for. `managers` is read-only in
    the serializer, so an update can only ever be the name.
    """

    serializer_class = InstitutionSerializer
    scope = staticmethod(access.visible_institutions)
    permission_classes = [IsProgramManager]

    def get_queryset(self):
        return self.scope(self.request.user)


# --------------------------------------------------------- people and roles


class MemberProfileViewSet(NoDeleteMixin, Scoped):
    """REQ-M.84, REQ-M.85 — a person's own row, and the people they run.

    Deleting a profile through here is refused because deleting a person's
    record is REQ-M.86's job: `delete_me` removes everything in one deliberate
    act the person themselves asks for, with their email typed. A DELETE on one
    row would leave the student, the submissions and the certificate behind and
    orphan them.
    """

    serializer_class = MemberProfileSerializer
    scope = staticmethod(access.visible_members)
    delete_refusal = "מחיקת חשבון נעשית במסך 'המידע שלי', כדי שלא יישארו שאריות."

    def perform_update(self, serializer):
        target = serializer.instance
        me = self.request.user
        # Guardian details may be entered by the person themselves or recorded
        # by staff who collected them on paper (REQ-M.85). Everything else about
        # somebody else's profile is not a staff member's to edit.
        if target.user_id != me.id and not access.is_program_manager(me):
            raise PermissionDenied("אפשר לערוך רק את הפרופיל שלכם.")
        recorder = me if target.user_id != me.id else None
        serializer.save(
            **({"guardian_consent_recorded_by": recorder} if recorder else {})
        )


class LeaderViewSet(Scoped):
    """REQ-M.88, REQ-M.93 — the leaders in your world.

    `institution` is stamped from whoever creates the row, which is what
    makes a leader belong to an institution at all (§4.4), and approval is an
    act by a person rather than a default: a created row is unapproved, and
    `leader_of()` refuses an unapproved row, so a leader created here grants
    nothing until somebody says yes through `approve`.
    """

    serializer_class = LeaderSerializer
    scope = staticmethod(access.visible_leaders)
    permission_classes = [IsProgramManager]

    def perform_create(self, serializer):
        from django.contrib.auth.models import User as AuthUser

        user_id = serializer.validated_data.pop("user_id", None)
        person = AuthUser.objects.filter(pk=user_id).first() if user_id else None
        if person is None:
            # Refused in words rather than crashing on a NOT NULL. A leader is
            # made out of an account that already exists; nothing here invents
            # one, which is the lesson `staff_admins` learned from the other
            # side: a typo must never conjure a record holding a role.
            raise ValidationError(
                {"user_id": "צריך חשבון קיים. אפשר להוסיף רק מי שכבר נרשם לאתר."}
            )
        if Leader.objects.filter(user=person).exists():
            raise ValidationError({"user_id": "כבר יש למשתמש/ת הזה/הזאת רשומת מוביל/ה."})

        serializer.save(
            user=person,
            institution=access.institution_of(self.request.user),
            assigned_by=self.request.user,
        )

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        """REQ-M.93 — somebody says yes, and it is recorded who and when."""
        leader = self.get_object()
        if leader.approved_at is None:
            leader.approved_at = timezone.now()
            leader.approved_by = request.user
            leader.save(update_fields=["approved_at", "approved_by"])
        return Response(LeaderSerializer(leader).data)


class StudyClassViewSet(Scoped):
    """REQ-M.24 — a leader's groups."""

    serializer_class = StudyClassSerializer
    scope = staticmethod(access.visible_classes)

    def perform_create(self, serializer):
        leader = access.leader_of(self.request.user)
        given = serializer.validated_data.get("leader")
        if leader is not None and (given is None or given.pk == leader.pk):
            serializer.save(leader=leader)
            return
        # A program manager may create a class for one of their own leaders.
        if given is not None and access.visible_leaders(self.request.user).filter(
            pk=given.pk
        ).exists():
            serializer.save()
            return
        raise PermissionDenied("אפשר ליצור כיתה רק למוביל/ה שלכם.")

    def perform_update(self, serializer):
        # Security sweep 2026-12-30 (mistake 143): the same check as create, so
        # a class is not handed to a leader of another network on the way.
        given = serializer.validated_data.get("leader")
        if given is not None and given.pk != serializer.instance.leader_id and not (
            access.visible_leaders(self.request.user).filter(pk=given.pk).exists()
        ):
            raise PermissionDenied("אפשר להעביר כיתה רק למוביל/ה שלכם.")
        serializer.save()


class StudentViewSet(NoDeleteMixin, Scoped):
    """§4.4, §4.7 — the teenagers, and the one way their stage changes.

    `status` is not a writable field (see `serializers.py`), and this is the
    reason: a stage change has to write its `StatusLog` row in the same breath,
    or the record of who decided disappears. `set_status` is that door.
    """

    serializer_class = StudentSerializer
    scope = staticmethod(access.visible_students)
    delete_refusal = (
        "מטצ לא נמחק/ת. יציאה מהתוכנית היא שינוי סטטוס, שנשמר עם מי שהחליט ומתי."
    )

    def perform_update(self, serializer):
        """Security sweep 2026-12-30 (mistake 143): `leader`, `pending_leader`
        and `classes` route a teenager to the adult who sees them. A member
        does not write them on their own row (joining a leader is a request
        the leader accepts, REQ-M.65); staff move somebody only to a leader
        and a class in their own reach, and the class is the new leader's."""
        user = self.request.user
        row = serializer.instance
        data = serializer.validated_data
        staff = user.is_superuser or access.is_program_manager(user) or bool(access.leader_of(user))
        reach = access.visible_leaders(user)
        for key in ("leader", "pending_leader"):
            if key not in data:
                continue
            new = data[key]
            if getattr(new, "pk", None) == getattr(row, f"{key}_id"):
                continue
            if not staff or (new is not None and not reach.filter(pk=new.pk).exists()):
                raise PermissionDenied("אפשר לשייך מטצ רק למוביל/ה שלכם.")
        if "classes" in data:
            leader_id = data["leader"].pk if data.get("leader") is not None else (
                None if "leader" in data else row.leader_id
            )
            had = set(row.classes.values_list("pk", flat=True))
            allowed = access.visible_classes(user)
            for cls in data["classes"]:
                if cls.pk in had:
                    continue
                if not staff or cls.leader_id != leader_id or not allowed.filter(pk=cls.pk).exists():
                    raise PermissionDenied("אפשר לשבץ מטצ רק בכיתה של המוביל/ה שלו/ה.")
        serializer.save()

    @action(detail=True, methods=["post"])
    def set_status(self, request, pk=None):
        """REQ-M.21, §4.7 — through `history.set_status`, which logs it."""
        from .history import set_status

        student = self.get_object()
        to = (request.data.get("status") or "").strip()
        valid = {key for key, _label in Student.STATUS_CHOICES}
        if to not in valid:
            raise ValidationError({"status": f"לא סטטוס מוכר. אפשרויות: {sorted(valid)}"})

        set_status(
            student, to, by=request.user, note=(request.data.get("note") or "").strip()
        )
        student.refresh_from_db()
        return Response(StudentSerializer(student).data)


# --------------------------------------------------------- the entrance test


class EntranceTargetViewSet(Scoped):
    """REQ-M.55, REQ-M.62 — the bank, and retiring an object from it.

    Retiring rather than deleting, because the attempts that referenced a target
    stay readable and a retired object can come back.
    """

    serializer_class = EntranceTargetSerializer
    scope = staticmethod(access.visible_targets)
    permission_classes = [IsProgramManager]

    @action(detail=True, methods=["post"])
    def retire(self, request, pk=None):
        target = self.get_object()
        target.is_retired = True
        target.retired_by = request.user
        target.retired_at = timezone.now()
        target.save(update_fields=["is_retired", "retired_by", "retired_at"])
        return Response(EntranceTargetSerializer(target).data)

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        target = self.get_object()
        target.is_retired = False
        target.retired_by = None
        target.retired_at = None
        target.save(update_fields=["is_retired", "retired_by", "retired_at"])
        return Response(EntranceTargetSerializer(target).data)


class EntranceAttemptViewSet(ReadOnlyScoped):
    """REQ-M.53, REQ-M.80 — read-only, and the file is not here.

    A retry is a new row rather than an edit, because the history is the point:
    somebody who missed, read the feedback and came back has shown more of what
    this programme selects for than somebody who passed first time. Editing one
    would rewrite that, and deleting one would erase it. Creating one is the
    upload flow, which measures the model before it decides anything.
    """

    serializer_class = EntranceAttemptSerializer
    scope = staticmethod(access.visible_attempts)


# ------------------------------------------------------------------- joining


class LeaderInviteViewSet(NoUpdateMixin, Scoped):
    """REQ-M.91, REQ-M.92 — invitations, and revoking one.

    Not editable: an invitation that has been sent is a thing somebody is
    holding, and changing what it means underneath them is worse than issuing a
    new one. Revoking is the honest verb, and it is reversible by issuing again.
    """

    serializer_class = LeaderInviteSerializer
    scope = staticmethod(access.visible_invites)
    permission_classes = [IsProgramManager]
    update_refusal = "הזמנה שנשלחה לא נערכת. אפשר לבטל ולהנפיק חדשה."

    def perform_create(self, serializer):
        serializer.save(institution=access.institution_of(self.request.user))

    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        invite = self.get_object()
        if invite.revoked_at is None:
            invite.revoked_at = timezone.now()
            invite.save(update_fields=["revoked_at"])
        return Response(LeaderInviteSerializer(invite).data)


class ApplicationViewSet(Scoped):
    """REQ-M.16 — what somebody wrote when they asked to join."""

    serializer_class = ApplicationSerializer
    scope = staticmethod(access.visible_applications)

    def perform_create(self, serializer):
        student = Student.objects.filter(user=self.request.user).first()
        if student is None:
            raise PermissionDenied("רק מי שנרשם/ה לתוכנית יכול/ה לבקש להצטרף למוביל/ה.")
        serializer.save(student=student)

    def perform_update(self, serializer):
        if serializer.instance.student.user_id != self.request.user.id:
            raise PermissionDenied("אפשר לערוך רק את הבקשה שלכם.")
        # Security sweep 2027-01-02 (mistakes 143, 146): a request is a row per
        # asking, never overwritten. Who was asked routes it (that leader reads
        # a child's words), so it is never moved; and once the leader answered,
        # the words are what they answered. Only the open request, still
        # waiting on the leader it asked, is the student's to fix.
        row = serializer.instance
        if "asked" in serializer.validated_data and (
            getattr(serializer.validated_data["asked"], "pk", None) != row.asked_id
        ):
            raise ValidationError({"asked": "בקשה לא עוברת למוביל/ה אחר/ת. אפשר לבקש מחדש."})
        latest = (
            Application.objects.filter(student_id=row.student_id)
            .order_by("-created_at", "-pk").values_list("pk", flat=True).first()
        )
        if not (
            latest == row.pk
            and row.asked_id is not None
            and row.student.pending_leader_id == row.asked_id
        ):
            raise PermissionDenied("בקשה שהמוביל/ה כבר ענה/תה עליה לא נערכת.")
        serializer.save()


# -------------------------------------------------------- record of decisions


class StatusLogViewSet(ReadOnlyScoped):
    """REQ-M.21, §4.7 — append-only, and written only by `history.set_status`.

    Every other record here answers "what is true now". This one answers "who
    decided, and when", and a history somebody can edit is the same as no
    history. Write it through `StudentViewSet.set_status`.
    """

    serializer_class = StatusLogSerializer
    scope = staticmethod(access.visible_status_logs)


class MatazCertificateViewSet(ReadOnlyScoped):
    """REQ-M.20, REQ-M.78 — issued by a person, revoked rather than deleted.

    Read-only here and not out of caution: `certification.certify` copies the
    name and the awarding name onto the row at the moment of issue, so a
    certificate created through a generic POST would be a document about a
    moment that never happened. Revoking is on the screen a person uses.
    """

    serializer_class = MatazCertificateSerializer
    scope = staticmethod(access.visible_certificates)


class RetentionRunViewSet(ReadOnlyScoped):
    """REQ-M.87 — the record of an approved deletion. Never written here.

    Retention runs behind a person's review rather than on a timer, because
    deletion is the one action in this product where an unattended bug is
    irreversible. A POST that created one of these rows would be a claim that a
    review happened.
    """

    serializer_class = RetentionRunSerializer
    scope = staticmethod(access.visible_retention_runs)
    permission_classes = [IsProgramManager]


# ----------------------------------------------- the work, and the feedback


class SubmissionViewSet(Scoped):
    """REQ-M.19, REQ-M.123, REQ-M.124 — work handed in, and the answer to it.

    The two decisions are actions rather than a writable `status`, because
    REQ-M.124 refuses to send work back without words: "החזרה בלי מילים אומרת
    למי שכתב אותה שהוא נכשל, ולא מה לעשות." A bare field write has no words in
    it, so the field is read-only and `send_back` requires them.
    """

    serializer_class = SubmissionSerializer
    scope = staticmethod(access.visible_submissions)

    def perform_create(self, serializer):
        student = Student.objects.filter(user=self.request.user).first()
        if student is None:
            raise PermissionDenied("רק מטצ/ית בתוכנית מגיש/ה עבודה.")
        serializer.save(student=student, leader=student.leader)

    def perform_update(self, serializer):
        if serializer.instance.student.user_id != self.request.user.id:
            raise PermissionDenied("אפשר לערוך רק את ההגשה שלכם.")
        # Security sweep 2027-01-01 (mistake 145): once the leader decided, the
        # work is what they decided on. Approved, it is on the feed as the leader
        # read it (REQ-M.132); returned, it is answered by a new version, never
        # overwritten (REQ-M.125).
        if serializer.instance.status != Submission.WAITING:
            raise PermissionDenied("עבודה שהמוביל/ה כבר ענה/תה עליה לא נערכת. אפשר להגיש גרסה חדשה.")
        _refuse_if_frozen(self.request.user)
        serializer.save()

    def perform_destroy(self, instance):
        if instance.student.user_id != self.request.user.id:
            raise PermissionDenied("הגשה של מישהו אחר לא נמחקת.")
        _refuse_if_frozen(self.request.user)
        instance.delete()

    def _decide(self, request, outcome, words_required):
        submission = self.get_object()
        if not access.is_program_manager(request.user) and not access.leader_of(request.user):
            raise PermissionDenied("רק מוביל/ה מחליט/ה על הגשה.")

        said = (request.data.get("body") or "").strip()
        if words_required and not said:
            raise ValidationError(
                {
                    "body": "כדי להחזיר עבודה צריך לכתוב מה לשנות. "
                    "החזרה בלי מילים אומרת למי שכתב אותה שהוא נכשל, ולא מה לעשות."
                }
            )

        Feedback.objects.create(
            submission=submission, author=request.user, body=said, outcome=outcome
        )
        submission.status = outcome  # not-a-student-status: Submission
        submission.decided_by = request.user
        submission.decided_at = timezone.now()
        submission.save(update_fields=["status", "decided_by", "decided_at"])
        return Response(SubmissionSerializer(submission).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._decide(request, Submission.APPROVED, words_required=False)

    @action(detail=True, methods=["post"], url_path="send-back")
    def send_back(self, request, pk=None):
        return self._decide(request, Submission.RETURNED, words_required=True)


class FeedbackViewSet(NoUpdateMixin, NoDeleteMixin, Scoped):
    """REQ-M.123 — never edited, never deleted.

    The same reasoning as `StatusLog`, with one difference that makes it
    sharper: this one is read by a fourteen-year-old. Words that can be changed
    afterwards are words they cannot rely on having read.
    """

    serializer_class = FeedbackSerializer
    scope = staticmethod(access.visible_feedback)
    update_refusal = "מה שנכתב נשאר. אפשר להוסיף משוב חדש."
    delete_refusal = "משוב לא נמחק. מי שקרא אותו קרא אותו."

    def perform_create(self, serializer):
        submission = serializer.validated_data.get("submission")
        if not access.visible_submissions(self.request.user).filter(
            pk=getattr(submission, "pk", None)
        ).exists():
            raise NotFound()

        # SPR-M.50 — a member could write feedback on their own work.
        #
        # `visible_submissions` includes a member's own, correctly, because
        # they have to read what was said. Creating was scoped to the same
        # queryset, so the person the feedback is *about* could add rows to it
        # under their own name. REQ-M.123 calls this table "what the leader
        # said"; the subject writing in it is not a small untidiness, it is the
        # record of a judgement being written by the person being judged.
        #
        # Same rule as `_decide` two classes up: deciding and saying are both a
        # leader's. Found by the write sweep, which is the first thing that
        # ever ran this path.
        if not (access.is_program_manager(self.request.user)
                or access.leader_of(self.request.user)):
            raise PermissionDenied("משוב על עבודה נכתב על ידי מוביל/ה.")

        serializer.save(author=self.request.user, outcome=submission.status)


# --------------------------------------------- telling people, and the room


class NotificationViewSet(NoUpdateMixin, Scoped):
    """REQ-M.33 — your own bell.

    Creating one through the API is refused because it is forging somebody
    else's bell: a notification says "something happened to you", and a client
    that can write one can tell a teenager anything and point them anywhere.
    They are written by `notify.notify`, next to the thing that actually
    happened. Marking read and deleting your own are yours.
    """

    serializer_class = NotificationSerializer
    scope = staticmethod(access.visible_notifications)
    update_refusal = "התראה לא נערכת. אפשר לסמן כנקראה או למחוק."

    def create(self, request, *args, **kwargs):
        raise PermissionDenied("התראות נכתבות על ידי מה שקרה, לא על ידי בקשה.")

    @action(detail=True, methods=["post"], url_path="mark-read")
    def mark_read(self, request, pk=None):
        row = self.get_object()
        if row.read_at is None:
            row.read_at = timezone.now()
            row.save(update_fields=["read_at"])
        return Response(NotificationSerializer(row).data)


class EventViewSet(Scoped):
    """REQ-M.27 — ימי שיא. Owned by a program manager, aimed rather than broadcast."""

    serializer_class = EventSerializer
    scope = staticmethod(access.visible_events)

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsSignedIn()]
        return [IsProgramManager()]

    def perform_create(self, serializer):
        data = serializer.validated_data
        if not data.get("for_everyone", True) and not (
            data.get("leaders") or data.get("classes")
        ):
            # An event for nobody is a row no screen can show.
            raise ValidationError(
                {"for_everyone": "בחרו למי האירוע: לכל התוכנית, או מובילים או כיתות."}
            )
        serializer.save(institution=access.institution_of(self.request.user))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """Taken down rather than deleted: somebody arranged their week around it."""
        event = self.get_object()
        if event.cancelled_at is None:
            event.cancelled_at = timezone.now()
            event.save(update_fields=["cancelled_at"])
        return Response(EventSerializer(event).data)


class ProgramMilestoneViewSet(Scoped):
    """REQ-M.186 - the year's schedule. Signed-in people read it, a program manager writes it.

    The *page* is public (it is the table the client showed the schools), but the
    API keeps the rule every endpoint here keeps: a stranger gets nothing, so the
    one test that asks every endpoint to refuse an anonymous client stays true.
    """

    serializer_class = ProgramMilestoneSerializer
    scope = staticmethod(access.visible_milestones)

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsSignedIn()]
        return [IsProgramManager()]

    def perform_create(self, serializer):
        serializer.save(institution=access.institution_of(self.request.user))


class SiteUpdateViewSet(Scoped):
    """REQ-M.184 - what changed on the site. Signed-in people read, a program manager writes."""

    serializer_class = SiteUpdateSerializer
    scope = staticmethod(access.visible_site_updates)

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsSignedIn()]
        return [IsProgramManager()]

    def perform_create(self, serializer):
        from .site_updates import announce

        row = serializer.save(
            institution=access.institution_of(self.request.user),
            posted_by=self.request.user,
        )
        announce(row, by=self.request.user)


class SchoolViewSet(viewsets.ModelViewSet):
    """The schools a person can sign up from (Lital, 2026-10-15). Anyone signed in reads
    the list, a program manager keeps it."""

    serializer_class = SchoolSerializer
    queryset = School.objects.all()

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsSignedIn()]
        return [IsProgramManager()]


class SchoolAliasViewSet(viewsets.ModelViewSet):
    """SPR-M.107, REQ-M.248: other names of a school on the list. Only the
    program managers who keep the list read or change them."""

    serializer_class = SchoolAliasSerializer
    queryset = SchoolAlias.objects.select_related("school")
    permission_classes = [IsProgramManager]


class PostViewSet(Scoped):
    """קהילת מטצים (REQ-M.26, REQ-M.131, §4.12).

    Three departures from plain CRUD, each a requirement. `create` stamps the
    author and the institution server-side and moderates the text. `destroy` is
    the writer's own withdrawal, never a way to remove somebody else's words.
    And a take-down is not `destroy` at all but `hide`, because a post that
    vanishes teaches its writer nothing.
    """

    serializer_class = PostSerializer
    permission_classes = [IsInTheProgramme]
    scope = staticmethod(access.readable_posts)

    def get_queryset(self):
        return self.scope(self.request.user).select_related(
            "author", "author__profile", "submission"
        )

    def perform_create(self, serializer):
        from .community_views import moderate

        user = self.request.user
        body = (serializer.validated_data.get("body") or "").strip()
        if len(body) < 2:
            raise ValidationError({"body": "כדאי לכתוב משהו לפני ששולחים."})

        ok, why = moderate(body, user)
        if not ok:
            raise ValidationError({"body": why})

        submission = serializer.validated_data.get("submission")
        if submission is not None:
            owned = Submission.objects.filter(
                pk=submission.pk,
                student__user=user,
                status=Submission.APPROVED,
                shared_as__isnull=True,
            ).exists()
            if not owned:
                raise ValidationError({"submission": "התוצר הזה לא זמין לשיתוף."})

        serializer.save(
            author=user,
            institution=access.institution_of(user),
            kind=(
                Post.ANNOUNCEMENT
                if access.is_program_manager(user)
                else (Post.WORK if submission else Post.POST)
            ),
        )

    def perform_update(self, serializer):
        from .community_views import moderate

        if serializer.instance.author_id != self.request.user.id:
            raise PermissionDenied("אפשר לערוך רק את מה שכתבתם.")
        # Security sweep 2026-12-30 (mistake 143): the shared work is chosen
        # once, when the post is made, under the owned-and-approved check above.
        # Rewritten later it could point at any child's hand-in and put its
        # title and words on the community page.
        if "submission" in serializer.validated_data and (
            getattr(serializer.validated_data["submission"], "pk", None)
            != serializer.instance.submission_id
        ):
            raise ValidationError({"submission": "התוצר של פוסט לא משתנה אחרי השיתוף."})
        ok, why = moderate(
            (serializer.validated_data.get("body") or "").strip(), self.request.user
        )
        if not ok:
            raise ValidationError({"body": why})
        serializer.save()

    def perform_destroy(self, instance):
        if instance.author_id != self.request.user.id:
            raise PermissionDenied(
                "פוסט של מישהו אחר לא נמחק. אפשר להסתיר אותו, עם סיבה."
            )
        instance.delete()

    @action(detail=True, methods=["post"])
    def hide(self, request, pk=None):
        """REQ-M.131 — taken down by a person, with a reason, never deleted."""
        if not access.is_program_manager(request.user):
            raise PermissionDenied("רק מנהל/ת התוכנית יכולה להסתיר.")

        post = access.visible_posts(request.user).filter(pk=pk).first()
        if post is None:
            raise NotFound()

        reason = (request.data.get("reason") or "").strip()
        if not reason:
            raise ValidationError(
                {
                    "reason": "כדי להסתיר פוסט צריך לכתוב למה. "
                    "הסתרה בלי מילים לא אומרת לכותב כלום."
                }
            )

        post.hidden_at = timezone.now()
        post.hidden_by = request.user
        post.hidden_reason = reason
        post.save(update_fields=["hidden_at", "hidden_by", "hidden_reason"])
        return Response(PostSerializer(post).data)

    @action(detail=True, methods=["post"])
    def show(self, request, pk=None):
        """The way back. A judgement can be a mistake."""
        if not access.is_program_manager(request.user):
            raise PermissionDenied("רק מנהל/ת התוכנית יכולה להחזיר.")

        post = access.visible_posts(request.user).filter(pk=pk).first()
        if post is None:
            raise NotFound()

        post.hidden_at = None
        post.hidden_by = None
        post.hidden_reason = ""
        post.save(update_fields=["hidden_at", "hidden_by", "hidden_reason"])
        return Response(PostSerializer(post).data)


class TeachingSessionViewSet(Scoped):
    """REQ-M.32 — פרקטיקום, the stage the whole programme exists to produce.

    A member writes their own and nobody else's; their leader reads it because
    a leader who approves work and signs a certificate should be able to see
    the teaching being certified. Editing is real CRUD and deliberate: this is
    a teenager's own account of their own year, and getting the number of
    learners wrong should be fixable without asking anybody.

    `cancel` rather than a `cancelled_at` a client can set, so a session that
    did not happen is always something somebody marked.
    """

    serializer_class = TeachingSessionSerializer
    scope = staticmethod(access.visible_sessions)

    def perform_create(self, serializer):
        student = Student.objects.filter(user=self.request.user).first()
        if student is None:
            raise PermissionDenied("הפרקטיקום נפתח כשמצטרפים למוביל/ה.")
        serializer.save(student=student)

    def _mine_or_refuse(self, instance):
        if instance.student.user_id != self.request.user.id:
            raise PermissionDenied("זה התיעוד של מישהו אחר.")

    def perform_update(self, serializer):
        self._mine_or_refuse(serializer.instance)
        _refuse_if_frozen(self.request.user)
        serializer.save()

    def perform_destroy(self, instance):
        self._mine_or_refuse(instance)
        _refuse_if_frozen(self.request.user)
        instance.delete()

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """It was planned and did not happen. The row stays and stops counting."""
        session = self.get_object()
        self._mine_or_refuse(session)
        if session.cancelled_at is None:
            session.cancelled_at = timezone.now()
            session.save(update_fields=["cancelled_at"])
        return Response(TeachingSessionSerializer(session).data)


# ------------------------------------------------------- the improvement loop


class OfferedCourseViewSet(Scoped):
    """SPR-M.52 — the pool of הדרכות leaders may choose from.

    **Root writes, everybody else reads what is live.** The permission is
    method-based rather than a flat class because a leader genuinely needs to
    read this (it is the list their shelf screen is built from) and must never
    be able to widen it. `IsRoot` on the whole viewset would have closed the
    screen; `IsSignedIn` on the whole viewset would have let a leader add
    seventeen courses to their own pool and call it curation.

    Withdrawal is `is_active = False`, which is an ordinary PATCH here. A
    DELETE is allowed and means something different: the row never should have
    existed. Neither touches anybody's progress or certificate, which live in
    babook's tables and were never this row's to hold.
    """

    serializer_class = OfferedCourseSerializer
    scope = staticmethod(access.visible_offered_courses)

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [IsSignedIn()]
        return [IsRoot()]

    def perform_create(self, serializer):
        from app.models import Course

        slug = serializer.validated_data.get("slug", "")
        if not Course.objects.filter(slug=slug).exists():
            raise ValidationError({"slug": "אין הדרכה כזאת בקטלוג."})
        serializer.save(added_by=self.request.user)


class LeaderCourseViewSet(Scoped):
    """SPR-M.52 — what one leader puts in front of their own מטצים.

    Two rules, and they are the same two the screen enforces, asked of the same
    function so they cannot drift (RULE-3):

    1. **Your own shelf.** `leader` comes from the session, never from the body.
    2. **Out of the live pool only.** `access.shelvable_slugs()` decides, so a
       leader cannot reach past what root opened by posting a slug directly.

    Rule 2 is checked here rather than trusted to the scope, because a queryset
    filters what comes back and this is about what goes in.
    """

    serializer_class = LeaderCourseSerializer
    scope = staticmethod(access.visible_leader_courses)

    def _my_shelf(self):
        leader = access.leader_of(self.request.user)
        if leader is None:
            raise PermissionDenied("מדף ההדרכות הוא של מוביל/ה.")
        return leader

    def perform_create(self, serializer):
        leader = self._my_shelf()
        slug = serializer.validated_data.get("slug", "")
        if slug not in access.shelvable_slugs():
            raise ValidationError({"slug": "ההדרכה הזאת לא פתוחה לבחירה."})
        row, _ = LeaderCourse.objects.get_or_create(
            leader=leader, slug=slug, defaults={"chosen_by": self.request.user}
        )
        serializer.instance = row

    def perform_update(self, serializer):
        if serializer.instance.leader_id != self._my_shelf().pk:
            raise PermissionDenied("זה המדף של מוביל/ה אחר/ת.")
        slug = serializer.validated_data.get("slug", serializer.instance.slug)
        if slug not in access.shelvable_slugs():
            raise ValidationError({"slug": "ההדרכה הזאת לא פתוחה לבחירה."})
        serializer.save()

    def perform_destroy(self, instance):
        """Taking something off the shelf. Nobody loses what they started:
        `visible_course_slugs` keeps a member's own enrolments whatever any
        shelf says."""
        if instance.leader_id != self._my_shelf().pk:
            raise PermissionDenied("זה המדף של מוביל/ה אחר/ת.")
        instance.delete()


class OpenClassViewSet(Scoped):
    """SPR-M.60 — classes anybody may open.

    Any signed-in account can create one (REQ-M.167), and the terms must be
    accepted in the same request. The owner is the session. Changing or ending a
    class is the owner's alone: a member who can read a class gets a refusal, a
    stranger gets a 404 because the scope never returned the row. DELETE
    archives, because a class that has had members is a record, and archiving
    is what frees the place under the cap (REQ-M.174).
    """

    serializer_class = OpenClassSerializer
    scope = staticmethod(access.visible_open_classes)

    def _must_own(self, instance):
        if instance.owner_id != self.request.user.id:
            raise PermissionDenied("הכיתה הזו לא שלכם.")
        if instance.is_archived:
            raise PermissionDenied("הכיתה הסתיימה.")

    def perform_create(self, serializer):
        from . import open_class as oc

        if not serializer.validated_data.get("terms_accepted"):
            raise ValidationError({"terms_accepted": "כדי לפתוח כיתה צריך לאשר את התנאים."})
        if not oc.can_open_another(self.request.user):
            raise ValidationError(
                {"name": f"אפשר להחזיק עד {oc.MAX_LIVE_CLASSES} כיתות פתוחות בו זמנית."}
            )
        serializer.instance = oc.create_class(self.request.user, serializer.validated_data["name"])

    def perform_update(self, serializer):
        from . import open_class as oc

        self._must_own(serializer.instance)
        rotate = serializer.validated_data.pop("rotate_code", False)
        serializer.validated_data.pop("terms_accepted", None)
        row = serializer.save()
        if rotate:
            oc.replace_code(row)

    def perform_destroy(self, instance):
        from . import open_class as oc

        self._must_own(instance)
        oc.archive(instance)


class OpenClassMemberViewSet(NoUpdateMixin, Scoped):
    """SPR-M.60 — memberships, and the one way one is made.

    POST takes a class `code` and joins **the caller**. There is no `user` in
    the serializer, so there is nothing to name anyone else with (REQ-M.168).
    Wrong, closed and archived codes are one and the same answer, and wrong ones
    are counted so the endpoint rests after a few (REQ-M.171). DELETE ends a
    membership; it is allowed to the member (leaving) and to the owner
    (removing), and the row is kept so a person is never listed twice. JSON
    only: there is no browsable form for a box that takes a secret.
    """

    serializer_class = OpenClassMemberSerializer
    scope = staticmethod(access.visible_open_members)
    update_refusal = "חברות בכיתה לא נערכת. אפשר להצטרף או לעזוב."

    renderer_classes = [JSONRenderer]

    def perform_create(self, serializer):
        from . import open_class as oc
        from .consent import consent_blocker, needs_guardian_consent
        from .views import member_profile

        request = self.request
        key = f"mz_class_code_fail:{request.user.id}"
        if oc.guessing_rested(key):
            raise PermissionDenied("ניסיתם הרבה פעמים. נסו שוב בעוד כמה דקות.")
        raw = (serializer.validated_data.get("code") or "").strip()
        code = raw.rstrip("/").rsplit("/", 1)[-1].strip()
        cls = access.open_class_for_code(code)
        if cls is None:
            oc.note_wrong_guess(key)
            raise ValidationError({"code": "הקוד הזה לא מוכר."})
        if cls.owner_id == request.user.id:
            raise ValidationError({"code": "זו הכיתה שלכם."})
        profile = member_profile(request.user)
        if needs_guardian_consent(profile):
            raise PermissionDenied(consent_blocker(profile))
        try:
            row, created = oc.join_class(cls, request.user)
        except oc.ClassFull:
            raise ValidationError({"code": "הכיתה מלאה כרגע."})
        except oc.ClassClosed:
            raise ValidationError({"code": "הקוד הזה לא מוכר."})
        if created:
            oc.announce_join(cls, request.user)
        serializer.instance = row

    def perform_destroy(self, instance):
        from . import open_class as oc

        oc.end_membership(instance, by=self.request.user)


# ------------------------------------------------------------- בוגרי מטצים


class GraduateViewSet(ReadOnlyScoped):
    """SPR-M.84, REQ-M.216. Read through the same scope as the screens.

    Joining is the page's, because it needs a parent's drawn signature; the
    leader's yes is the one write, as an action.
    """

    serializer_class = GraduateSerializer
    scope = staticmethod(access.visible_graduates)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        from .graduate_views import _may_decide

        graduate = self.get_object()
        if not _may_decide(request.user, graduate):
            raise PermissionDenied("רק המורה המוביל/ה או צוות התכנית.")
        if graduate.approved_at is None:
            graduate.approved_at = timezone.now()
            graduate.approved_by = request.user
            graduate.save(update_fields=["approved_at", "approved_by"])
        return Response(GraduateSerializer(graduate).data)


class PracticumReportViewSet(Scoped):
    """SPR-M.84, REQ-M.219. A graduate writes their own; their leader decides.

    An approved report is a fact the leader signed, so its author can no longer
    change or delete it.
    """

    serializer_class = PracticumReportSerializer
    scope = staticmethod(access.visible_practicum_reports)

    def perform_create(self, serializer):
        graduate = access.graduate_of(self.request.user)
        if graduate is None or not graduate.is_approved:
            raise PermissionDenied("הדיווח נפתח כשההצטרפות לבוגרים מאושרת.")
        serializer.save(graduate=graduate)

    def _mine_and_open(self, report):
        if report.graduate.user_id != self.request.user.id:
            raise PermissionDenied("זה הדיווח של מישהו אחר.")
        if report.status == PracticumReport.APPROVED:
            raise PermissionDenied("דיווח שאושר נשאר כמו שהוא.")

    def perform_update(self, serializer):
        self._mine_and_open(serializer.instance)
        serializer.save(status=PracticumReport.WAITING)

    def perform_destroy(self, instance):
        self._mine_and_open(instance)
        instance.delete()

    def _decide(self, request, status):
        from .graduate_views import _may_decide

        report = self.get_object()
        if not _may_decide(request.user, report.graduate):
            raise PermissionDenied("רק המורה המוביל/ה או צוות התכנית.")
        report.status = status  # not-a-student-status: PracticumReport, a report's review
        report.decision_note = (request.data.get("note") or "")[:300] if status == PracticumReport.RETURNED else ""
        report.decided_by = request.user
        report.decided_at = timezone.now()
        report.save(update_fields=["status", "decision_note", "decided_by", "decided_at"])
        return Response(PracticumReportSerializer(report).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._decide(request, PracticumReport.APPROVED)

    @action(detail=True, methods=["post"], url_path="return")
    def send_back(self, request, pk=None):
        return self._decide(request, PracticumReport.RETURNED)


class GraduateDateViewSet(Scoped):
    """SPR-M.84, REQ-M.220. Signed-in people read, a program manager writes."""

    serializer_class = GraduateDateSerializer
    scope = staticmethod(access.visible_graduate_dates)

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsSignedIn()]
        return [IsProgramManager()]

    def perform_create(self, serializer):
        serializer.save(institution=access.institution_of(self.request.user))


class GraduateResourceViewSet(Scoped):
    """SPR-M.84, REQ-M.218. Signed-in people read, a program manager writes."""

    serializer_class = GraduateResourceSerializer
    scope = staticmethod(access.visible_graduate_resources)

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsSignedIn()]
        return [IsProgramManager()]

    def perform_create(self, serializer):
        serializer.save(institution=access.institution_of(self.request.user), added_by=self.request.user)


class GraduateMeetingViewSet(Scoped):
    """SPR-M.88, REQ-M.226. Signed-in people read, a program manager writes."""

    serializer_class = GraduateMeetingSerializer
    scope = staticmethod(access.visible_graduate_meetings)

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsSignedIn()]
        return [IsProgramManager()]

    def perform_create(self, serializer):
        serializer.save(institution=access.institution_of(self.request.user))


class _LeaderDecides(Scoped):
    """A row that is a leader's yes about a graduate: only their leader or the team writes it."""

    def _check(self, graduate):
        from .graduate_views import _may_decide

        if not _may_decide(self.request.user, graduate) or not graduate.is_approved:
            raise PermissionDenied("רק המורה המוביל/ה או צוות התכנית.")

    def perform_update(self, serializer):
        self._check(serializer.instance.graduate)
        self._check(serializer.validated_data.get("graduate", serializer.instance.graduate))
        serializer.save()

    def perform_destroy(self, instance):
        self._check(instance.graduate)
        instance.delete()


class GraduateAttendanceViewSet(_LeaderDecides):
    """SPR-M.88, REQ-M.226. The leader confirms that a graduate took part in a meeting."""

    serializer_class = GraduateAttendanceSerializer
    scope = staticmethod(access.visible_graduate_attendance)

    def _check_meeting(self, meeting):
        if not access.visible_graduate_meetings(self.request.user).filter(pk=meeting.pk).exists():
            raise PermissionDenied("המפגש הזה לא שייך לכאן.")

    def perform_create(self, serializer):
        self._check(serializer.validated_data["graduate"])
        self._check_meeting(serializer.validated_data["meeting"])
        serializer.save(confirmed_by=self.request.user)

    def perform_update(self, serializer):
        # Security sweep 2026-12-31 (mistake 143): the create check, on update too,
        # so a confirmation is not moved onto another network's meeting.
        if "meeting" in serializer.validated_data:
            self._check_meeting(serializer.validated_data["meeting"])
        super().perform_update(serializer)


class GraduateCourseApprovalViewSet(_LeaderDecides):
    """SPR-M.88, REQ-M.227. The leader approves a הדרכה the graduate finished."""

    serializer_class = GraduateCourseApprovalSerializer
    scope = staticmethod(access.visible_graduate_course_approvals)

    def _check_finished(self, graduate, slug):
        from .graduate_views import _finished_slugs, _per_course

        if slug not in _finished_slugs(_per_course([graduate]).get(graduate.user_id)):
            raise PermissionDenied("אפשר לאשר רק הדרכה שהושלמה.")

    def perform_create(self, serializer):
        graduate = serializer.validated_data["graduate"]
        self._check(graduate)
        self._check_finished(graduate, serializer.validated_data["course_slug"])
        serializer.save(approved_by=self.request.user)

    def perform_update(self, serializer):
        # Security sweep 2026-12-31 (mistake 143): an approval rewritten by PATCH
        # (another course, another graduate) is still one for a finished הדרכה.
        row = serializer.instance
        data = serializer.validated_data
        graduate = data.get("graduate", row.graduate)
        slug = data.get("course_slug", row.course_slug)
        if graduate.pk != row.graduate_id or slug != row.course_slug:
            self._check(graduate)
            self._check_finished(graduate, slug)
        super().perform_update(serializer)


class StudentMeetingViewSet(Scoped):
    """SPR-M.89, REQ-M.228. Signed-in people read, a program manager writes."""

    serializer_class = StudentMeetingSerializer
    scope = staticmethod(access.visible_student_meetings)

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsSignedIn()]
        return [IsProgramManager()]

    def perform_create(self, serializer):
        serializer.save(institution=access.institution_of(self.request.user))


class StudentAttendanceViewSet(Scoped):
    """SPR-M.89, REQ-M.228; SPR-M.90, REQ-M.230. Who was at a meeting.

    The student records their own presence (Lital, 18.11, 13:27); a leader or the
    team may record it for a student they see (`visible_students`). Nobody else.
    """

    serializer_class = StudentAttendanceSerializer
    scope = staticmethod(access.visible_student_attendance)

    def _check(self, student, meeting=None):
        user = self.request.user
        if student.user_id == user.pk:
            if meeting is not None and not access.visible_student_meetings(user).filter(pk=meeting.pk).exists():
                raise PermissionDenied("המפגש הזה לא שייך לכאן.")
            return
        if access.leader_of(user) is None and not access.is_program_manager(user):
            raise PermissionDenied("רק המורה המוביל/ה או צוות התכנית.")
        if not access.visible_students(user).filter(pk=student.pk).exists():
            raise PermissionDenied("רק המורה המוביל/ה או צוות התכנית.")
        if meeting is not None and not access.visible_student_meetings(user).filter(pk=meeting.pk).exists():
            raise PermissionDenied("המפגש הזה לא שייך לכאן.")

    def perform_create(self, serializer):
        self._check(serializer.validated_data["student"], serializer.validated_data["meeting"])
        serializer.save(confirmed_by=self.request.user)

    def perform_update(self, serializer):
        self._check(serializer.instance.student)
        self._check(serializer.validated_data.get("student", serializer.instance.student),
                    serializer.validated_data.get("meeting", serializer.instance.meeting))
        serializer.save()

    def perform_destroy(self, instance):
        self._check(instance.student)
        instance.delete()


class PathStepApprovalViewSet(Scoped):
    """SPR-M.97, REQ-M.237. The leader (or the team) approves a step of a student's path.

    The student reads their own; only somebody who sees the student as a leader
    or the team writes, and never for a student with no leader.
    """

    serializer_class = PathStepApprovalSerializer
    scope = staticmethod(access.visible_path_approvals)
    KEYS = ("scratch", "peak1", "tinkercad", "electives", "good", "electives_march",
            "practicum", "final")

    def _check(self, student, key=None):
        user = self.request.user
        if access.leader_of(user) is None and not access.is_program_manager(user):
            raise PermissionDenied("רק המורה המוביל/ה או צוות התכנית.")
        if not access.visible_students(user).filter(pk=student.pk).exists() or not student.leader_id:
            raise PermissionDenied("רק המורה המוביל/ה או צוות התכנית.")
        if key is not None and key not in self.KEYS and not (
            key.startswith("meeting") and key[7:].isdigit()
            and access.visible_student_meetings(user).filter(pk=int(key[7:])).exists()
        ):
            raise PermissionDenied("אין שלב כזה במסלול.")

    def perform_create(self, serializer):
        self._check(serializer.validated_data["student"], serializer.validated_data["step_key"])
        serializer.save(approved_by=self.request.user)

    def perform_update(self, serializer):
        self._check(serializer.instance.student)
        self._check(serializer.validated_data.get("student", serializer.instance.student),
                    serializer.validated_data.get("step_key", serializer.instance.step_key))
        serializer.save()

    def perform_destroy(self, instance):
        self._check(instance.student)
        instance.delete()


# --- SPR-M.93, REQ-M.233: a graduate's group of grade 9 students ---------------


def _own_group(user):
    group = access.mentor_group_of(user)
    if group is None:
        raise PermissionDenied("רק בוגר/ת מאושר/ת, בקבוצה שלו/ה.")
    return group


class MentorGroupViewSet(ReadOnlyScoped):
    """SPR-M.93. Read through the same scope as the screens; made by opening the page."""

    serializer_class = MentorGroupSerializer
    scope = staticmethod(access.visible_mentor_groups)


class MentorMembershipViewSet(NoUpdateMixin, Scoped):
    """SPR-M.93. A grade 9 student asks to join; the group's graduate accepts.

    Removing a row is leaving (the student) or taking someone out (the graduate).
    The invitation link is the page's, since the code is the graduate's secret.
    """

    serializer_class = MentorMembershipSerializer
    scope = staticmethod(access.visible_mentor_memberships)
    update_refusal = "מצטרפים בבקשה או בקישור, ומאשרים בפעולה accept."

    def perform_create(self, serializer):
        from .mentor_views import _member_student

        student = _member_student(self.request.user)
        if student is None:
            raise PermissionDenied("הקבוצות פתוחות לתלמידי כיתה ט׳ בתכנית.")
        if MentorMembership.objects.filter(student=student).exists():
            raise PermissionDenied("כבר יש לך קבוצה או בקשה שמחכה.")
        group = serializer.validated_data["group"]
        if not group.graduate.is_approved:
            raise PermissionDenied("הבוגר/ת עוד לא אושר/ה.")
        serializer.save(student=student, status=MentorMembership.REQUESTED, via=MentorMembership.REQUEST)

    def perform_destroy(self, instance):
        user = self.request.user
        if instance.student.user_id != user.pk and instance.group.graduate.user_id != user.pk:
            raise PermissionDenied("רק התלמיד/ה או הבוגר/ת של הקבוצה.")
        instance.delete()

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        row = self.get_object()
        if row.group_id != _own_group(request.user).pk:
            raise PermissionDenied("רק הבוגר/ת של הקבוצה.")
        if not row.is_active:
            row.status = MentorMembership.ACTIVE  # not-a-student-status: MentorMembership, a place in a graduate's group
            row.accepted_at = timezone.now()
            row.save(update_fields=["status", "accepted_at"])
        return Response(MentorMembershipSerializer(row).data)


class MentorMessageViewSet(Scoped):
    """SPR-M.93. The group's graduate writes, to one member or to all; members read."""

    serializer_class = MentorMessageSerializer
    scope = staticmethod(access.visible_mentor_messages)

    def _check_to(self, student):
        if student is not None and not access.mentor_students(self.request.user).filter(pk=student.pk).exists():
            raise PermissionDenied("אפשר לכתוב רק למי שבקבוצה.")

    def perform_create(self, serializer):
        group = _own_group(self.request.user)
        self._check_to(serializer.validated_data.get("student"))
        serializer.save(group=group, sent_by=self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.group_id != _own_group(self.request.user).pk:
            raise PermissionDenied("רק הבוגר/ת של הקבוצה.")
        self._check_to(serializer.validated_data.get("student", serializer.instance.student))
        serializer.save()

    def perform_destroy(self, instance):
        if instance.group_id != _own_group(self.request.user).pk:
            raise PermissionDenied("רק הבוגר/ת של הקבוצה.")
        instance.delete()


class MentorSessionViewSet(Scoped):
    """SPR-M.93. The group's graduate records a meeting and who was there."""

    serializer_class = MentorSessionSerializer
    scope = staticmethod(access.visible_mentor_sessions)

    def _check_present(self, people):
        allowed = set(access.mentor_students(self.request.user).values_list("pk", flat=True))
        if any(p.pk not in allowed for p in people or ()):
            raise PermissionDenied("נוכחות רושמים רק למי שבקבוצה.")

    def perform_create(self, serializer):
        group = _own_group(self.request.user)
        self._check_present(serializer.validated_data.get("present"))
        serializer.save(group=group)

    def perform_update(self, serializer):
        if serializer.instance.group_id != _own_group(self.request.user).pk:
            raise PermissionDenied("רק הבוגר/ת של הקבוצה.")
        self._check_present(serializer.validated_data.get("present"))
        serializer.save()

    def perform_destroy(self, instance):
        if instance.group_id != _own_group(self.request.user).pk:
            raise PermissionDenied("רק הבוגר/ת של הקבוצה.")
        instance.delete()


class ActivityEventViewSet(ReadOnlyScoped):
    """SPR-M.99, REQ-M.239. The moments behind מגמות, and the numbers themselves.

    The rows are read through `access.visible_activity_events`: a member their
    own, a leader their students', a program manager her world's. The page's
    whole report is `GET .../summary/?days=30&bucket=day&course=&school=`, for
    the staff only, so a script or a sheet reads the same numbers the page
    draws without a second implementation of them.
    """

    serializer_class = ActivityEventSerializer
    scope = staticmethod(access.visible_activity_events)

    @action(detail=False, methods=["get"], permission_classes=[IsProgramManager])
    def summary(self, request):
        from . import analytics

        chosen = analytics.filters_from(request.query_params)
        data = analytics.report(request.user, **chosen)
        data["start"] = data["start"].isoformat()
        data["end"] = data["end"].isoformat()
        return Response(data)

    @action(detail=False, methods=["get"], permission_classes=[IsProgramManager])
    def snapshot(self, request):
        """SPR-M.100, REQ-M.240: the numbers of תמונת מצב; `?school=` for one
        school (SPR-M.105, REQ-M.246)."""
        from .snapshot import snapshot

        return Response(snapshot(request.user, school=request.query_params.get("school") or None))


# Every model in this app, and the route it answers on. Kept here rather than in
# urls.py so that adding a model and forgetting its endpoint is visible in one
# place: `test_every_model_has_an_endpoint` reads this.
ROUTES = [
    ("institutions", InstitutionViewSet, Institution),
    ("member-profiles", MemberProfileViewSet, MemberProfile),
    ("leaders", LeaderViewSet, Leader),
    ("classes", StudyClassViewSet, StudyClass),
    ("students", StudentViewSet, Student),
    ("entrance-targets", EntranceTargetViewSet, EntranceTarget),
    ("entrance-attempts", EntranceAttemptViewSet, EntranceAttempt),
    ("leader-invites", LeaderInviteViewSet, LeaderInvite),
    ("applications", ApplicationViewSet, Application),
    ("status-logs", StatusLogViewSet, StatusLog),
    ("certificates", MatazCertificateViewSet, MatazCertificate),
    ("retention-runs", RetentionRunViewSet, RetentionRun),
    ("submissions", SubmissionViewSet, Submission),
    ("feedback", FeedbackViewSet, Feedback),
    ("notifications", NotificationViewSet, Notification),
    ("events", EventViewSet, Event),
    ("milestones", ProgramMilestoneViewSet, ProgramMilestone),
    ("schools", SchoolViewSet, School),
    ("school-aliases", SchoolAliasViewSet, SchoolAlias),
    ("site-updates", SiteUpdateViewSet, SiteUpdate),
    ("posts", PostViewSet, Post),
    ("teaching", TeachingSessionViewSet, TeachingSession),
    ("offered-courses", OfferedCourseViewSet, OfferedCourse),
    ("leader-courses", LeaderCourseViewSet, LeaderCourse),
    ("open-classes", OpenClassViewSet, OpenClass),
    ("open-class-members", OpenClassMemberViewSet, OpenClassMember),
    ("graduates", GraduateViewSet, Graduate),
    ("practicum-reports", PracticumReportViewSet, PracticumReport),
    ("graduate-dates", GraduateDateViewSet, GraduateDate),
    ("graduate-resources", GraduateResourceViewSet, GraduateResource),
    ("graduate-meetings", GraduateMeetingViewSet, GraduateMeeting),
    ("graduate-attendance", GraduateAttendanceViewSet, GraduateAttendance),
    ("graduate-course-approvals", GraduateCourseApprovalViewSet, GraduateCourseApproval),
    ("student-meetings", StudentMeetingViewSet, StudentMeeting),
    ("student-attendance", StudentAttendanceViewSet, StudentAttendance),
    ("path-approvals", PathStepApprovalViewSet, PathStepApproval),
    ("mentor-groups", MentorGroupViewSet, MentorGroup),
    ("mentor-memberships", MentorMembershipViewSet, MentorMembership),
    ("mentor-messages", MentorMessageViewSet, MentorMessage),
    ("mentor-sessions", MentorSessionViewSet, MentorSession),
    ("activity-events", ActivityEventViewSet, ActivityEvent),
]
