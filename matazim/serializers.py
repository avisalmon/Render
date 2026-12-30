"""DRF serializers for every מטצים model (REQ-M.139, methodology Rule 6).

One rule runs through this whole file, and it is the reason to read the top
before changing anything below.

**Anything that decides who a row belongs to is read-only and set on the server
from `request.user`.** Authors, institutions, join codes, invite tokens, public
ids, and the timestamps recording who decided what. A client that could name its
own author could post as another teenager. A client that could name its own
`institution` could write into another institution's world, which is §4.4
undone through the back door while every screen still looks correct.

**A second rule, narrower but just as load-bearing: `Student.status` is never
writable.** It changes through `matazim.history.set_status`, which writes the
`StatusLog` row in the same breath (§4.7). A serializer that accepted a status
would be a way to move a teenager between stages with no record of who did it,
and the sprm18 guard cannot see inside a `ModelSerializer`: it reads source for
bare assignments, and a serializer field is not one.

(That guard reads this file too, and an earlier draft of this paragraph tripped
it by quoting the pattern it greps for. Worth knowing before rewording it.)

Names, not emails, wherever a person is shown (§4.10). `PersonSerializer` is the
one shape used everywhere for that.
"""

from rest_framework import serializers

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
    Feedback,
    Graduate,
    GraduateAttendance,
    GraduateCourseApproval,
    GraduateDate,
    GraduateMeeting,
    GraduateResource,
    Institution,
    Leader,
    MentorGroup,
    MentorMembership,
    MentorMessage,
    ActivityEvent,
    MentorSession,
    PracticumReport,
    LeaderCourse,
    LeaderInvite,
    MatazCertificate,
    MemberProfile,
    OpenClass,
    OpenClassMember,
    Notification,
    OfferedCourse,
    Post,
    RetentionRun,
    StatusLog,
    Student,
    StudyClass,
    Submission,
    TeachingSession,
)


class PersonSerializer(serializers.Serializer):
    """Just enough about a `User` to show who somebody is.

    The display name and never the email. An email is an identifier and a way
    to reach a child outside this product, and no screen here has ever needed
    one to say who did something.
    """

    id = serializers.IntegerField(read_only=True)
    name = serializers.SerializerMethodField()

    def get_name(self, user):
        if user is None:
            return ""
        profile = getattr(user, "profile", None)
        return (getattr(profile, "display_name", "") or "").strip() or "חבר/ת התוכנית"


# --- People and roles -------------------------------------------------------


class MemberProfileSerializer(serializers.ModelSerializer):
    user = PersonSerializer(read_only=True)

    class Meta:
        model = MemberProfile
        fields = [
            "id", "user", "birth_year", "guardian_name", "guardian_email",
            "guardian_consent_at", "entrance_test_passed_at",
            "entered_via_matazim", "welcome_accepted_at", "first_seen_at", "updated_at",
        ]
        # The program-manager role is not a field here at all any more: it is
        # membership of `Institution.managers`, granted only through
        # `roles.grant_program_manager` behind a root-only screen (REQ-M.114).
        # When it was a flag it was once settable by anyone holding the role.
        #
        # `entrance_test_passed_at` is read-only because passing is something
        # the test decides (REQ-M.36); a writable field here is a way to walk
        # through the gate to the whole programme.
        read_only_fields = [
            "id", "user", "entrance_test_passed_at",
            "entered_via_matazim", "welcome_accepted_at", "first_seen_at", "updated_at",
        ]


class LeaderSerializer(serializers.ModelSerializer):
    user = PersonSerializer(read_only=True)
    schools = serializers.SerializerMethodField()
    # Write-only, and an id rather than an email, because a leader is made out
    # of an account that already exists. `staff_admins` learned the same lesson
    # from the other side: a typo must never conjure an account holding a role.
    user_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = Leader
        fields = [
            "id", "user", "user_id", "contact", "is_active", "approved_at",
            "approved_by", "institution", "assigned_at", "schools", "requires_entrance_test",
        ]
        # `join_code` is absent from `fields` entirely rather than read-only: a
        # code attaches its holder to this leader with no confirmation
        # (REQ-M.9), so a list endpoint that returned every leader's code would
        # be a harvest. It is shown by the leader's own screen, to them.
        #
        # `institution` is the tenancy root and is stamped server-side.
        read_only_fields = [
            "id", "user", "approved_at", "approved_by", "institution", "assigned_at",
        ]

    def get_schools(self, leader):
        return leader.school_names


class StudyClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudyClass
        fields = ["id", "leader", "name", "school_name", "year", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]
        # `leader` is optional on the way in: a leader creating their own class
        # should not have to name themselves, and the viewset fills it from
        # `request.user`. Found 2026-09-14 by a test that tried exactly that
        # and got a 400 demanding the field. A program manager may still name
        # one of their own leaders, and the viewset refuses anybody else's.
        extra_kwargs = {"leader": {"required": False}}


class StudentSerializer(serializers.ModelSerializer):
    user = PersonSerializer(read_only=True)

    class Meta:
        model = Student
        fields = [
            "id", "user", "leader", "pending_leader", "status", "cohort_year",
            "certified_at", "certified_by", "joined_at", "updated_at", "classes",
        ]
        # `status` read-only: see the note at the top of this file. Moving
        # somebody between stages happens through `history.set_status` and the
        # viewset's `set_status` action, which writes the log.
        read_only_fields = [
            "id", "user", "status", "certified_at", "certified_by", "joined_at",
            "updated_at",
        ]


# --- The entrance test ------------------------------------------------------


class EntranceTargetSerializer(serializers.ModelSerializer):
    class Meta:
        model = EntranceTarget
        fields = [
            "id", "target_id", "shape", "title", "brief", "is_retired",
            "retired_by", "retired_at",
        ]
        read_only_fields = ["id", "retired_by", "retired_at"]


class EntranceAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = EntranceAttempt
        fields = [
            "id", "member", "target_id", "number", "measured", "issues",
            "passed", "submitted_at", "created_at",
        ]
        # `model_file` is deliberately not a field. It is a minor's own work,
        # stored outside MEDIA_ROOT under a random name, and the only thing that
        # hands one over is a view that asks who is looking (REQ-M.80).
        read_only_fields = fields


# --- Joining ----------------------------------------------------------------


class LeaderInviteSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaderInvite
        fields = [
            "id", "institution", "kind", "label", "email", "used_at",
            "used_by", "revoked_at", "sent_at", "created_at",
        ]
        # `token` is absent for the same reason `join_code` is: it is the key.
        read_only_fields = [
            "id", "institution", "used_at", "used_by", "sent_at", "created_at",
        ]


class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ["id", "student", "asked", "grade", "motivation", "built_before", "created_at"]
        read_only_fields = ["id", "student", "created_at"]


# --- The record of decisions ------------------------------------------------


class StatusLogSerializer(serializers.ModelSerializer):
    changed_by = PersonSerializer(read_only=True)

    class Meta:
        model = StatusLog
        fields = [
            "id", "student", "from_status", "to_status", "changed_by",
            "from_leader", "to_leader", "note", "at",
        ]
        read_only_fields = fields  # append-only (§4.7)


class MatazCertificateSerializer(serializers.ModelSerializer):
    class Meta:
        model = MatazCertificate
        fields = [
            "id", "student", "public_id", "name_on_certificate",
            "awarded_by_name", "awarded_at", "revoked_at", "created_at",
        ]
        # The name and the awarding name are copies taken at issue time, not
        # joins: a certificate is a document about a moment and must not change
        # because somebody edited their display name two years later.
        read_only_fields = fields


class RetentionRunSerializer(serializers.ModelSerializer):
    ran_by = PersonSerializer(read_only=True)

    class Meta:
        model = RetentionRun
        fields = ["id", "ran_at", "ran_by", "deleted_count", "kind"]
        read_only_fields = fields


# --- The work, and the feedback that is the point ---------------------------


class SubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Submission
        fields = [
            "id", "student", "leader", "title", "about", "link", "status",
            "answers", "decided_by", "decided_at", "created_at", "task_key",
        ]
        # `task_key` (SPR-M.108): blank or a key of `tasks.TASKS`, checked below.
        # `work_file` absent for the same reason as `model_file` (REQ-M.122).
        # `status` read-only: it changes through the leader deciding, which is
        # the `approve` and `send_back` actions, because REQ-M.124 says sending
        # work back without words is refused and a bare field write has no
        # words in it.
        # `leader` read-only (security sweep 2026-12-30): it is the student's
        # leader, set when the work is handed in. Writable, a student could move
        # it onto any leader on the site, who would then decide on it.
        read_only_fields = [
            "id", "student", "leader", "status", "decided_by", "decided_at",
            "created_at",
        ]

    def validate_answers(self, value):
        # REQ-M.125: a new version answers one of the student's own returned
        # pieces, the same check `my_work` makes. Any other row's title would be
        # shown back to the student on their page.
        if value is None or (self.instance is not None and value.pk == self.instance.answers_id):
            return value
        request = self.context.get("request")
        user_id = getattr(getattr(request, "user", None), "id", None)
        if value.student.user_id != user_id or value.status != Submission.RETURNED:
            raise serializers.ValidationError("אפשר לענות רק על עבודה שלך שהוחזרה.")
        return value

    def validate_task_key(self, value):
        from .tasks import TASKS

        value = (value or "").strip()
        if value and value not in TASKS:
            raise serializers.ValidationError("אין משימה כזו במסלול.")
        # Security sweep 2026-12-29: the task is said once, when it is handed in.
        # Written later it would turn work the leader approved for something else
        # into the task, and the step would be done without the leader seeing it.
        if self.instance is not None and value != self.instance.task_key:
            raise serializers.ValidationError("המשימה של הגשה לא משתנה אחרי ההגשה.")
        return value


class FeedbackSerializer(serializers.ModelSerializer):
    author = PersonSerializer(read_only=True)

    class Meta:
        model = Feedback
        fields = ["id", "submission", "author", "body", "outcome", "created_at"]
        read_only_fields = ["id", "author", "outcome", "created_at"]


# --- Telling people, and the room they are in -------------------------------


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "kind", "text", "url", "created_at", "read_at"]
        # `user` is absent: this endpoint only ever returns your own, so a field
        # naming the owner would be either redundant or a lie waiting to happen.
        read_only_fields = ["id", "kind", "text", "url", "created_at"]


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = [
            "id", "institution", "title", "about", "starts_at", "ends_at",
            "place", "for_everyone", "is_public", "cancelled_at", "created_at",
            "leaders", "classes",
        ]
        # `cancelled_at` read-only: cancelling tells everybody who was invited,
        # so it is the `cancel` action and not a date somebody can set quietly.
        read_only_fields = ["id", "institution", "cancelled_at", "created_at"]


class ProgramMilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgramMilestone
        fields = [
            "id", "institution", "order", "when_text", "starts_on", "ends_on",
            "stage", "title", "activities", "is_peak_day",
        ]
        # The institution is the writer's own, never a field a caller sets.
        read_only_fields = ["id", "institution"]

    def validate(self, attrs):
        from .year import milestone_dates_ok

        starts = attrs.get("starts_on", getattr(self.instance, "starts_on", None))
        ends = attrs.get("ends_on", getattr(self.instance, "ends_on", None))
        if starts and not milestone_dates_ok(starts, ends):
            raise serializers.ValidationError({"ends_on": "אבן דרך לא יכולה להסתיים לפני שהתחילה."})
        return attrs


class SiteUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteUpdate
        fields = ["id", "institution", "title", "body", "pinned", "posted_by", "posted_at"]
        # Who wrote it and when are facts, not fields a caller sets.
        read_only_fields = ["id", "institution", "posted_by", "posted_at"]


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = ["id", "name", "is_active"]
        read_only_fields = ["id"]


class SchoolAliasSerializer(serializers.ModelSerializer):
    """SPR-M.107, REQ-M.248: another name of one school on the list."""

    class Meta:
        model = SchoolAlias
        fields = ["id", "school", "name", "created_at"]
        read_only_fields = ["id", "created_at"]


class PostAuthorSerializer(PersonSerializer):
    """Kept as its own name because the community shipped with it."""


class PostSerializer(serializers.ModelSerializer):
    author = PostAuthorSerializer(read_only=True)
    kind_display = serializers.CharField(source="get_kind_display", read_only=True)
    is_hidden = serializers.BooleanField(read_only=True)
    submission_title = serializers.CharField(
        source="submission.title", read_only=True, default=""
    )

    class Meta:
        model = Post
        fields = [
            "id", "author", "kind", "kind_display", "body", "submission",
            "submission_title", "is_hidden", "hidden_reason", "created_at",
        ]
        read_only_fields = [
            "id", "author", "kind", "kind_display", "is_hidden",
            "hidden_reason", "created_at",
        ]


# --- The improvement loop ---------------------------------------------------


class TeachingSessionSerializer(serializers.ModelSerializer):
    """REQ-M.32 — פרקטיקום.

    `learners` is an integer and there is no field beside it that a name could
    go into, which is REQ-M.29 expressed as a schema rather than as a rule
    somebody remembers. `place`, `went_well` and `was_hard` are prose and are
    the one place that rule can still be broken; the form says so, and no
    serializer can check it.
    """

    is_cancelled = serializers.BooleanField(read_only=True)
    is_planned = serializers.BooleanField(read_only=True)

    class Meta:
        model = TeachingSession
        fields = [
            "id", "student", "title", "happened_on", "minutes", "learners",
            "place", "went_well", "was_hard", "is_cancelled", "is_planned",
            "cancelled_at", "created_at",
        ]
        # `cancelled_at` is read-only: a session that did not happen is marked
        # through the action, so "cancelled" is always something somebody did
        # rather than a date that appeared.
        read_only_fields = ["id", "student", "cancelled_at", "created_at"]

# --- The institution itself ------------------------------------------------


class InstitutionSerializer(serializers.ModelSerializer):
    """REQ-M.139, REQ-M.143 — the row `access.py` scopes everything else by.

    `managers` is read-only here on purpose. Granting or revoking the role is
    REQ-M.114's decision, made on the root-only screen through `roles.py`, and
    a writable m:n on this endpoint would put the hole that requirement closed
    (the role could once grant itself) straight back, in a place no screen
    shows. `name` is the one thing a manager may actually change: renaming the
    institution is not a tenancy decision, it is a label.
    """

    managers = PersonSerializer(many=True, read_only=True)

    class Meta:
        model = Institution
        fields = ["id", "name", "managers", "created_at"]
        read_only_fields = ["id", "managers", "created_at"]


# --- The shelf (SPR-M.52) --------------------------------------------------


class OfferedCourseSerializer(serializers.ModelSerializer):
    """The pool: which of babook's catalogue מטצים may offer at all.

    `added_by` is read-only and set from `request.user`, like every other
    "who decided this" on this file's first rule. Withdrawal is `is_active`
    rather than a delete, so the row keeps who opened it and when, and can be
    reopened without inventing a new history.
    """

    class Meta:
        model = OfferedCourse
        fields = ["id", "slug", "is_active", "open_to_all", "note", "added_by", "added_at"]
        read_only_fields = ["id", "added_by", "added_at"]


class LeaderCourseSerializer(serializers.ModelSerializer):
    """One leader's shelf: an offer to their own מטצים, never a requirement.

    `leader` is read-only for the reason at the top of this file: it decides
    whose members are affected, so it comes from the session. A client that
    could name its own leader could stock somebody else's shelf.

    **There is no `required` field to leave out, and that absence is the
    design.** REQ-M.76 is uniform across the programme and a flag here would
    promise a leader something certification does not honour.
    """

    class Meta:
        model = LeaderCourse
        fields = ["id", "leader", "slug", "chosen_by", "chosen_at"]
        read_only_fields = ["id", "leader", "chosen_by", "chosen_at"]


class OpenClassSerializer(serializers.ModelSerializer):
    """SPR-M.60 — a class anybody may open.

    `owner` is not a field at all: it is the session and nothing a body can
    say. `code` is shown to the owner and to nobody else, because it is the
    credential. `terms_accepted` is write-only and is what stamps
    `terms_accepted_at` on the server; a client cannot supply the timestamp.
    `rotate_code` is write-only too, and replaces the code.
    """

    owner_name = serializers.SerializerMethodField()
    terms_accepted = serializers.BooleanField(write_only=True, required=False, default=False)
    rotate_code = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = OpenClass
        fields = [
            "id", "name", "code", "is_open", "owner_name", "archived_at", "created_at",
            "terms_accepted", "rotate_code",
        ]
        read_only_fields = ["id", "code", "owner_name", "archived_at", "created_at"]

    def get_owner_name(self, obj):
        from .open_class import display_name

        return display_name(obj.owner)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        if request is None or instance.owner_id != getattr(request.user, "id", None):
            data.pop("code", None)
        return data


class OpenClassMemberSerializer(serializers.ModelSerializer):
    """SPR-M.60 — one membership, shown through the lens and nothing else.

    **There is no `user` field, in either direction.** A request names a class
    by its code and the server joins the caller; nobody can be named. The read
    side carries exactly `open_class.LENS`: a name, open-course progress,
    certificates for open courses, and when they last learned. No email, birth
    year, consent, hand-in, feedback, leader or other class.
    """

    code = serializers.CharField(write_only=True)
    name = serializers.SerializerMethodField()
    started = serializers.SerializerMethodField()
    certificates = serializers.SerializerMethodField()
    last_active = serializers.SerializerMethodField()

    class Meta:
        model = OpenClassMember
        fields = [
            "id", "open_class", "code", "name", "joined_at", "ended_at",
            "started", "certificates", "last_active",
        ]
        read_only_fields = [
            "id", "open_class", "name", "joined_at", "ended_at",
            "started", "certificates", "last_active",
        ]

    def _lens(self, obj):
        from .open_class import lens_for

        cache = self.context.setdefault("_lens", {})
        if obj.pk not in cache:
            siblings = getattr(self.parent, "instance", None)
            many = isinstance(self.parent, serializers.ListSerializer)
            batch = list(siblings) if many and siblings is not None else [obj]
            if obj.pk not in {m.pk for m in batch}:
                batch = [obj]
            for row in lens_for(batch):
                cache[row["member"].pk] = row
        return cache[obj.pk]

    def get_name(self, obj):
        return self._lens(obj)["name"]

    def get_started(self, obj):
        return self._lens(obj)["started"]

    def get_certificates(self, obj):
        return self._lens(obj)["certificates"]

    def get_last_active(self, obj):
        return self._lens(obj)["last_active"]


# ------------------------------------------------------------- בוגרי מטצים (SPR-M.84)


class GraduateSerializer(serializers.ModelSerializer):
    """Read-only. Joining needs a parent's drawn signature, which only the page
    collects; the signature itself is never handed out here, only whether it exists."""

    has_signature = serializers.BooleanField(read_only=True)
    is_approved = serializers.BooleanField(read_only=True)

    class Meta:
        model = Graduate
        fields = [
            "id", "full_name", "school", "leader", "guardian_name", "guardian_signed_at",
            "has_signature", "is_approved", "approved_at", "created_at",
        ]
        read_only_fields = fields


class PracticumReportSerializer(serializers.ModelSerializer):
    """REQ-M.219. The decision is the leader's, through the actions, never a field."""

    class Meta:
        model = PracticumReport
        fields = [
            "id", "graduate", "happened_on", "place", "topic", "hours", "insight",
            "status", "decision_note", "decided_at", "created_at",
        ]
        read_only_fields = ["id", "graduate", "status", "decision_note", "decided_at", "created_at"]

    def validate_hours(self, value):
        if value <= 0 or value > 12 or (value * 2) != (value * 2).to_integral_value():
            raise serializers.ValidationError("מספר השעות הוא בין חצי שעה ל-12, בחצאי שעה.")
        return value


class GraduateDateSerializer(serializers.ModelSerializer):
    class Meta:
        model = GraduateDate
        fields = ["id", "institution", "title", "on"]
        read_only_fields = ["id", "institution"]


class GraduateResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = GraduateResource
        fields = ["id", "institution", "section", "title", "about", "link", "created_at"]
        read_only_fields = ["id", "institution", "created_at"]


class GraduateMeetingSerializer(serializers.ModelSerializer):
    """SPR-M.88, REQ-M.226."""

    class Meta:
        model = GraduateMeeting
        fields = ["id", "institution", "number", "title", "on"]
        read_only_fields = ["id", "institution"]


class GraduateAttendanceSerializer(serializers.ModelSerializer):
    """SPR-M.88, REQ-M.226. The leader writes; who confirmed and when is the server's."""

    class Meta:
        model = GraduateAttendance
        fields = ["id", "meeting", "graduate", "confirmed_at"]
        read_only_fields = ["id", "confirmed_at"]


class GraduateCourseApprovalSerializer(serializers.ModelSerializer):
    """SPR-M.88, REQ-M.227."""

    class Meta:
        model = GraduateCourseApproval
        fields = ["id", "graduate", "course_slug", "approved_at"]
        read_only_fields = ["id", "approved_at"]


class StudentMeetingSerializer(serializers.ModelSerializer):
    """SPR-M.89, REQ-M.228."""

    class Meta:
        model = StudentMeeting
        fields = ["id", "institution", "number", "title", "on"]
        read_only_fields = ["id", "institution"]


class StudentAttendanceSerializer(serializers.ModelSerializer):
    """SPR-M.89, REQ-M.228. The leader writes; who confirmed and when is the server's."""

    class Meta:
        model = StudentAttendance
        fields = ["id", "meeting", "student", "confirmed_at"]
        read_only_fields = ["id", "confirmed_at"]


class PathStepApprovalSerializer(serializers.ModelSerializer):
    """SPR-M.97, REQ-M.237. The leader writes; who approved and when is the server's."""

    class Meta:
        model = PathStepApproval
        fields = ["id", "student", "step_key", "approved_at"]
        read_only_fields = ["id", "approved_at"]


class MentorGroupSerializer(serializers.ModelSerializer):
    """SPR-M.93, REQ-M.233. Read only. The invitation code is the graduate's
    secret and shown on their page, never here."""

    class Meta:
        model = MentorGroup
        fields = ["id", "graduate", "created_at"]
        read_only_fields = fields


class MentorMembershipSerializer(serializers.ModelSerializer):
    """SPR-M.93. A student asks for a group; who and in what state is the server's."""

    class Meta:
        model = MentorMembership
        fields = ["id", "group", "student", "status", "via", "created_at", "accepted_at"]
        read_only_fields = ["id", "student", "status", "via", "created_at", "accepted_at"]


class MentorMessageSerializer(serializers.ModelSerializer):
    """SPR-M.93. The graduate writes; the group and the sender are the server's."""

    class Meta:
        model = MentorMessage
        fields = ["id", "group", "student", "text", "created_at"]
        read_only_fields = ["id", "group", "created_at"]


class MentorSessionSerializer(serializers.ModelSerializer):
    """SPR-M.93. A meeting of the group and who was there; the group is the server's."""

    class Meta:
        model = MentorSession
        fields = ["id", "group", "on", "topic", "present", "created_at"]
        read_only_fields = ["id", "group", "created_at"]


class ActivityEventSerializer(serializers.ModelSerializer):
    """SPR-M.99. A moment: who (by id), what, which הדרכה, when. Never written
    through the API; the lesson views write it."""

    class Meta:
        model = ActivityEvent
        fields = ["id", "user", "kind", "course_slug", "lesson_order", "at"]
        read_only_fields = fields
