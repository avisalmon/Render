# מט״צים — the data model

`docs/building_an_app.md` Rule 4: every app gets a data-model document separate
from its spec. The spec explains what the app does and why. This explains the
shape of the data on its own, so somebody can reason about the database without
reading a hundred requirements first.

Written 2026-09-14, at Avi's instruction to stop and bring this app onto the
methodology's principles. It is a retrofit: מט״צים was built over thirty-three
sprints before Rule 4 existed, and its data model lived as §4 of the spec, which
is the arrangement that rule exists to prevent. The spec's §4 stays where it is
and remains the place decisions are argued; this file is the structure.

Twenty models (eighteen when this file was written; `TeachingSession` and
`Institution` came after), one Django app, one migration chain. Source of truth
is `matazim/models.py`; if the two disagree, the code is right and this file is
stale.

---

## 1. The one thing that is not ours

`User` is babook's, and it is the only table shared in either direction
(RULE-4: babook never imports מט״צים). Everything else here belongs to this app.

Anything מט״צים needs to know about a person that babook does not is a field on
`MemberProfile`, never a new column on `User`. That is Rule 2, and it is also
why this app can be read on its own: follow a `User` FK out and you have left.

`app.UserProfile` (babook's) holds the display name. מט״צים reads it and never
writes a second copy, because a person with two names is a person whose name is
wrong on one screen.

---

## 2. The shape, in one picture

```
Institution ──m:n── User (babook, as .managers)
 ├─1:n─ Leader ──1:n── StudyClass
 │        │                 │
 │        │                 └─── m:n ── Student.classes
 │        └─1:n── Student (leader, and pending_leader)
 │                  ├─1:n── StatusLog
 │                  ├─1:n── Application
 │                  ├─1:1── MatazCertificate
 │                  ├─1:n── TeachingSession
 │                  └─1:n── Submission ──1:n── Feedback
 │                             └─1:n── Post (kind=work)
 ├─1:n─ Event  ── m:n ── Leader, StudyClass
 ├─1:n─ Post (as author's institution)
 ├─1:n─ LeaderInvite
 └─1:n─ RetentionRun (as ran_by, a User)

User (babook)
 ├─1:1─ MemberProfile ──1:n── EntranceAttempt ──n:1── EntranceTarget (by target_id, not FK)
 ├─1:n─ Notification
 └─1:n─ Request ──1:n── RequestMessage
```

Three things in that diagram are the whole design:

**`Institution` is the tenancy root** (REQ-M.144, §6). Every scoping question in
this product resolves to it: a student belongs to a leader, a leader belongs to
an institution, and that chain is what `matazim/access.py` walks. Until
2026-09-14 the root was a `User` (`Leader.program_manager` and three FKs like
it) rather than its own row, on the argument that a second network becomes a
table the day one exists and a second *manager* of the same one was not
expected to matter (spec §4.8). It mattered: the day a manager leaves, and the
day two people run one programme together, both real from the start (Litala's
brief describes צוות התכנית as two people). §6 has the full history.

**`Student.leader` is nullable and that is normal.** Somebody registers, passes
the entrance test, and belongs to nobody yet (REQ-M.65). Every query has to
survive it, which is why `access.unclaimed_students()` exists.

**There is no table about the children a מט״צ teaches.** The programme's whole
output is teenagers teaching younger children, and not one of those children is
a row anywhere here (REQ-M.29), `TeachingSession` included: it counts them and
names none. Teaching is recorded as the מט״צ's own declared activity. A guard
test walks every field on every model in this app and fails on a name that looks
like a record about a child, so the property is checked
against the schema rather than against one screen.

---

## 3. The models

### 3.1 People and roles

**`Institution`** — the tenancy root (REQ-M.144, full design and history in §6).
`name` and `managers` (m:n `User`). Being a program manager means being in that
m:n; there is no flag anywhere that could disagree with it. `Leader`, `Event`,
`LeaderInvite` and `Post` all carry a required `institution` FK.

**`MemberProfile`** — one row per person מט״צים has met, 1:1 with `User`.

| Field | Type | Notes |
|---|---|---|
| `user` | 1:1 User | the only link out of this app |
| `entered_via_matazim` | bool | REQ-M.35, which door they came through |
| `first_seen_at`, `welcome_accepted_at` | datetime | REQ-M.39/40, told once and it is recorded |
| `entrance_test_passed_at` | datetime | the gate to joining a leader (REQ-M.36) |
| `is_program_manager` | bool | the role; granted only through `roles.grant_program_manager` |
| `birth_year` | int, blank | year only, never a full date (REQ-M.84) |
| `guardian_name`, `guardian_email`, `guardian_consent_at` | | REQ-M.84 |
| `guardian_consent_recorded_by` | FK User, null | the staff member who entered a paper consent, null when a parent typed it here (REQ-M.85) |

A blank `birth_year` counts as a minor, deliberately. Reading blank as "adult"
would exempt the entire pre-existing population in a way nobody would notice.

The year rather than a date is the privacy trade: it is off by up to one
depending on their birthday, and it buys not holding a child's date of birth.

**`Leader`** — the adult. 1:1 with `User`. Having the row *is* the role; there is
no role column anywhere that could disagree with it.

| Field | Type | Notes |
|---|---|---|
| `user` | 1:1 User | |
| `join_code` | char, unique | REQ-M.9, the link a member uses to attach |
| `is_active` | bool | deactivating removes them from the join list, destroys nothing |
| `approved_at`, `approved_by` | | REQ-M.93. Unapproved is a real state: `access.leader_of()` refuses an unapproved row, so it grants nothing at all rather than merely looking different on a screen |
| `program_manager` | FK User | **the tenancy root** |
| `assigned_by`, `assigned_at` | | who put them in this world |

`is_active` and `approved_at` are different facts. Unapproved means nobody has
said yes yet; inactive means somebody said yes and later stopped it.

**`StudyClass`** — a leader's group at one school.

`school_name` is free text and lives here rather than on `Leader`, so a leader
running classes at two schools needs no second leader record and the label lands
where the students actually sit. בתי הספר המשתתפים is the distinct set of these.
Avi closed the question on 2026-09-14: a school is an attribute of a leader and
never a table.

**`Student`** — the מט״צ. One row per person per cohort.

| Field | Type | Notes |
|---|---|---|
| `user` | FK User | FK not 1:1, because a person can return in a later cohort |
| `leader` | FK Leader, **null** | REQ-M.65, belonging to nobody is normal |
| `pending_leader` | FK Leader, null | they asked; that leader has not answered |
| `status` | char | five public stages plus two ways out, defined once in `STATUS_CHOICES` |
| `cohort_year` | int | |
| `certified_at`, `certified_by` | | REQ-M.78, a person decides |
| `classes` | m:n StudyClass | |

**`status` is never assigned directly.** It goes through
`matazim.history.set_status`, which writes the `StatusLog` row in the same
breath. A guard test fails on any `something.status = ...` assignment outside
that function, and it has caught three sprints in a row.

### 3.2 The entrance test

**`EntranceTarget`** — one object in the bank. The geometry lives in files a
management command generated offline: an STL, a dimensioned drawing, and an
answer key the web process never exposes. This row exists so a *person* can take
an object out of circulation without anything being deleted (REQ-M.55).

**`EntranceAttempt`** — one go, by one member, at one target.

A retry is a **new row**, never an edit, because the history is the point:
somebody who missed, read the feedback and came back has shown more of what this
programme selects for than somebody who passed first time (REQ-M.53).

`model_file` is a minor's own work and is stored outside `MEDIA_ROOT` under a
random name, reachable only through a view that asks who is looking (REQ-M.80).
`MEDIA_ROOT` is served with no authentication at all, and school work is
routinely named after the pupil.

`target_id` is a string rather than an FK to `EntranceTarget`, because the bank
is generated files and the row is the curation layer over them.

### 3.3 Joining

**`LeaderInvite`** — two shapes (REQ-M.91, M.92). *Personal* is named to a
person by the program manager and single-use; the label may be wrong and that is
fine, because the real name arrives when they register. *Open* is a link that
can be used many times and creates candidates rather than leaders.

`token` is random and long: a sequential integer would let somebody walk the
endpoint into a harvest of join codes, and a join code attaches its holder to a
leader with no confirmation (REQ-M.79).

**`Application`** — what somebody wrote when they asked to join: their grade,
why they want in, what they have built. It existed in the spec and not in the
database for several sprints; the form asked a fourteen-year-old three questions,
validated two of them, and discarded all three, so the leader deciding saw a name
and an email.

### 3.4 The record of decisions

**`StatusLog`** — every change to a student's stage, and who made it (REQ-M.21).

**Append-only.** Nothing in this product updates or deletes one, and a guard test
asserts no code path tries. Every other record here answers "what is true now";
this one answers "who decided, and when".

It carries `from_leader`/`to_leader` as well as the statuses, so a transfer
between leaders is legible a year later.

**`MatazCertificate`** — 1:1 with a certified student. `public_id` is a UUID, so
the verification URL a school types off a printed page is unguessable and
reveals nothing by being incremented. `revoked_at` rather than deletion: a
certificate that was issued and withdrawn is a different fact from one that never
existed.

`name_on_certificate` and `awarded_by_name` are **copies taken at issue time**,
not joins. A certificate is a document about a moment, and it must not silently
change because somebody edited their display name two years later.

**`RetentionRun`** — one approved deletion and who approved it (REQ-M.87).
Retention runs behind a review rather than on a timer, because deletion is the
one action here where an unattended bug is irreversible.

### 3.5 The work, and the feedback that is the point

**`Submission`** — a member puts work in front of their leader (REQ-M.19).

`leader` is stored beside the row as well as being reachable through
`student.leader`, because `Student.leader` can change (REQ-M.98) and "who gave
this feedback" must still answer correctly a year later.

`answers` is a self-FK: a resubmission answers a returned one and **both are
kept** (REQ-M.125). Overwriting would destroy the thing the feedback was about,
and a member reading "you should change the base" wants the version that had
the base.

Either a `work_file` or a `link` or both: a Scratch project is a link and an STL
is a file, and a teenager should not have to care which kind the product prefers.

**`Feedback`** — what the leader said, its own table rather than a field, because
a leader may say more than one thing and the thing a member returns to read is
the words, dated and attributed. **Never edited or deleted.**

### 3.6 Telling people, and the room they are in

**`Notification`** — a pointer, not a record. The truth is the submission, the
feedback, the roster row; this says where to look. That is what makes it safe to
delete one or expire the lot, and it is the difference between a bell and a
second inbox nobody keeps in step with the first.

`url` is validated to stay inside `/matazim/` (RULE-1).

**`Event`** — a יום שיא. Owned by a program manager, so another institution's
diary is not merely hidden but unreachable. Aimed rather than broadcast:
`for_everyone`, or named `leaders`, or named `classes`. `is_public` is a tick and
never a default, because a public page about a programme for fourteen-year-olds
is a public statement of when and where children gather. `cancelled_at` rather
than deletion, because somebody arranged their week around it.

**`Post`** — קהילת מט״צים (§4.12). `program_manager` is stamped at write time
rather than read back through the author, because `Student.leader` can change and
a post must not move school when a teenager does. `hidden_at`/`hidden_by`/
`hidden_reason` rather than deletion: a post that vanishes teaches its writer
nothing.

### 3.7 The improvement loop

**`Request`** — what the person who runs the programme actually asked for
(§4.11). **The text is hers and is never edited** (REQ-M.112). The assessment,
the recommendation, the sprint id and the outcome are all fields *beside* her
words, never rewrites of them.

**`RequestMessage`** — one turn of the conversation behind a request. The chat
may propose new wording; it never gates submission and never replaces what she
typed unless she takes the proposal.

---

## 4. Rules that live in the data rather than in a screen

Collected here because they are the ones a new query is most likely to break.

| Rule | Where it lives | What breaks without it |
|---|---|---|
| Scope is a property of the queryset | `matazim/access.py`, one function per model | A view that forgets to filter reads another institution's children |
| A status change writes its log | `matazim.history.set_status` | The record of who decided disappears, silently |
| An append-only table is append-only | `StatusLog`, `Feedback` | The history becomes editable, which is the same as having none |
| Taken down, never deleted | `Event.cancelled_at`, `Post.hidden_at`, `MatazCertificate.revoked_at` | Somebody is left holding a date, a moderation, or a credential nobody will explain |
| A minor's file is not in `MEDIA_ROOT` | `matazim/storage.py` | Schoolwork named after the pupil is served to anyone who guesses |
| A name on a certificate is a copy | `MatazCertificate` | A document about a moment changes years later |
| Nothing records a child | every model | The programme's own privacy charter (REQ-M.29) |

---

## 5. The REST API over this model

`docs/building_an_app.md` Rule 6: full documented CRUD per model, DRF, and the
screens built on the API rather than beside it. `matazim/api.py` and
`matazim/serializers.py`.

**Every viewset's queryset comes from `matazim/access.py`.** That is the single
most important property of the API, and the reason it is stated here rather than
only in the code: an API that derived its own scope would be a second answer to
"who may see this", free to drift from the one the screens use, and the drift is
invisible until somebody reads another child's words.

**Fields that decide ownership are read-only everywhere** and set on the server
from `request.user`: authors, institutions, join codes, tokens, public ids, and
the timestamps that record who decided what. A client that could name its own
author could post as another teenager; a client that could name its own
`institution` could write into another institution's world.

**Some verbs are refused, and the refusal is the requirement.** Full CRUD is the
default; where a verb is forbidden, the viewset says so in words and a test holds
it. The complete list, so nobody has to find out by trying:

| Model | Refused | Why |
|---|---|---|
| `StatusLog` | create, update, delete | Append-only, written only by `history.set_status` (§4.7) |
| `Feedback` | update, delete | Never edited or deleted (REQ-M.123) |
| `RetentionRun` | create, update, delete | A record of a job that a person approved, not an editable row (REQ-M.87) |
| `Notification` | create | Creating one through the API is forging somebody else's bell |
| `MatazCertificate` | create, delete | Issued by `certification.certify` and revoked, never deleted (REQ-M.78) |
| `Request` | update of `body` by anyone but its author | Her words are hers (REQ-M.112) |
| `RequestMessage` | update, delete | A conversation is not rewritten after the fact |
| `EntranceAttempt` | update, delete | A retry is a new row; the history is the point (REQ-M.53) |
| `Student.status` | direct write | Goes through `history.set_status`, which logs it (§4.7) |
| `Post` | delete of somebody else's | Deletion is withdrawal by its author; moderation is `hide` (REQ-M.131) |
| `Institution` | create, delete, write to `managers` | No screen makes a second one yet (REQ-M.144); the role is granted on the root-only screen through `roles.py`, never by an m:n write here |

Read the browsable API at `/matazim/api/` as the documentation; DRF renders
every route, its verbs and its fields, which is the call this site already made
for ustrip.

---

## 6. Built: the `Institution` row (REQ-M.144)

**Status: done, 2026-09-14.** Written up here as a proposal, then Avi: "Go."
Built the same day. Kept in its original shape below (the problem, the design,
the cost, the payoff) because that is the record of why it exists; only the
status line and this note are new.

**The problem it closed.** The tenancy root was a person. `Leader.program_manager`,
`Event.program_manager`, `LeaderInvite.program_manager` and `Post.program_manager`
all pointed at the `User` who ran the programme, and `access.py` scoped every
screen by that user. §4.8 argued that a second network becomes a table on the
day one exists, and never considered the day the first manager leaves. On that
day her successor would sign in to an empty programme and every row she owned
would be stranded. The review of 2026-09-14 named this the largest structural
risk in the model.

**What existed before this, as a stopgap.** `manage.py matazim_handover old new
--apply` moved everything one manager owned to another, atomically, and left
the records of who did what untouched. It worked, needed somebody to remember
to run it, and left "who runs this institution" a fact living in nobody's
table. Superseded by this model rather than kept alongside it: see REQ-M.143.

**The model.** One small table:

| Field | Type | Notes |
|---|---|---|
| `name` | char | the institution as it names itself, e.g. רשת עתיד |
| `managers` | m:n User | who runs it; more than one is allowed and is the point |
| `created_at` | datetime | |

`Institution.default()` returns the earliest-created row, for the one callers
that don't yet need to ask "which one" (`roles.grant_program_manager`'s ordinary
path, the seed commands). The four `program_manager` FKs became `institution`
FKs, `institution_of()` returns the row instead of a user, and
`is_program_manager(user)` reads `Institution.objects.filter(managers=user)`
rather than a flag. `MemberProfile.is_program_manager` is gone: the m:n is the
role, and a flag beside it would have been a second copy of one fact.

**How it shipped against a database with real rows.** Four migrations rather
than one, because the FK could not go straight from "does not exist" to
"required": `0031` adds the table and four *nullable* FKs; `0032` is a data
migration that creates the one institution production already implies (from
whoever held the old flag) and files every existing `Leader`, `Event`,
`LeaderInvite` and `Post` into it; `0033` drops the old flag and the four user
FKs now that nothing reads them; `0034` makes the four `institution` FKs
required, written by hand rather than by `makemigrations` (which stops to ask
for a one-off default that `0032` had already made unnecessary).

**What it cost.** About thirty call sites in `access.py`, the views, the API and
the admin, and every test fixture that built a manager or a leader — several
hundred lines across roughly twenty test files, most of it mechanical and some
of it not: a handful of fixtures had silently relied on the old FK being
nullable (a leader "orphaned" with no owner at all, or created through a screen
that never set the field), and the required FK turned each of those from a
silent gap into a test failure, which is exactly the trade a required column is
for. The sweep in `test_spr_m_34.py` (REQ-M.139) is what made the whole change
safe to make: it asks all eighteen endpoints for everything from inside one
institution and fails the moment a second one's rows answer.

**What it bought.** A manager can be added or removed without moving a row.
Two managers can share one institution, which is what Litala's brief describes
for צוות התכנית (Avi and Litala) and which a single-owner FK could never
represent. The day a second network arrives, it is a second row, not a
redesign.

**A defect this caught in itself.** The first version of `handover.hand_over`
called `roles.grant_program_manager(new)` with no institution named, which
joins whichever institution `Institution.default()` finds — the earliest
created, not necessarily the one being handed over. Every test database
carries a second institution from `0032`'s backfill (the seeded row), so the
successor ended up managing both, and `institution_of()` picked the seeded one
over the one that actually owned the predecessor's rows.
`test_a_successor_inherits_the_whole_institution` failed on exactly that, which
is why `grant_program_manager` now takes an explicit `institutions=` argument
rather than always assuming the default.

## 7. Proposed: which הדרכות a member can take (awaiting Avi)

**Status: proposal. Nothing here is built.** Avi, 2026-09-16, asked for this and
the methodology says a model change of this size gets written down and approved
before any of it is code.

### What he asked for

> "מט״צים צריך להציג את כל ההדרכות שאני אבחר מהאתר הראשי. אתה יכול לבנות לכל
> מוביל חלון הבוחר איזה הדרכות יוכלו הסטודנטים לראות ולעבור דרך מט״צים, כמו גם
> הוא יכול להחליט שאצלו חובה קורסים נוספים להסמכה. אני אקבע את ברירת המחדל איזה
> קורסים יהיו חשופים למט״צים באופן כללי לבחור מתוכם... כל סטודנט שיכנס באופן
> עצמאי למערכת לא דרך מט״צים אלא דרך האתר המרכזי יכול לעשות איזה קורס שבא לו
> וזה ישתקף לו במט״צים ללא תלות בהגדרות שלי או של המוביל."

Four layers, narrowest to widest:

1. **Avi's pool.** Which of babook's courses are exposed to מט״צים at all.
2. **The leader's shelf.** Which of that pool this leader's מט״צים see, and
   and which of them the leader **recommends** (a pointer, never a gate: see
   7.3, decided 2026-09-16).
3. **What the member started themselves**, on the main site, which appears in
   מט״צים regardless of 1 and 2.
4. **Where a lesson plays**, which is the one part that collides with a rule.

### Why this is not one table

Layers 1 and 2 are decisions somebody made and must be stored. Layer 3 is not a
decision at all: it is a fact that already exists in babook's `Enrollment` and
`UserVideoProgress`, and storing it again would be the second copy REQ-M.14 and
REQ-M.74 exist to forbid. So layer 3 gets **no model**. It is read.

### 7.1 `OfferedCourse` — Avi's pool

| Field | Type | Why |
|---|---|---|
| `slug` | `CharField`, unique | babook's course slug |
| `is_active` | `bool` | retiring an offer must not erase the history of having offered it |
| `added_by` | FK `User` | REQ-M.21's habit: a decision carries a name |
| `added_at` | datetime | |
| `note` | text, blank | why this one is here, for the next person |

**A slug rather than a foreign key to `app.Course`**, deliberately. That is what
`REQUIRED_COURSE_SLUGS` already is, and it keeps מט״צים's tables free of a
database-level dependency on another app's table (Rule 2). The cost is that a
slug can point at a course that no longer exists, which the screen handles the
way `courses.html` already handles it: "ההדרכה הזאת לא נטענה. נתקן."

Root only. `Institution` is the tenancy root for everything else here, but Avi
described this as one list for the whole product, so it is global and the
screen refuses anybody who is not root, the same shape `staff_admins` uses.

### 7.2 `LeaderCourse` — the leader's shelf

| Field | Type | Why |
|---|---|---|
| `leader` | FK `Leader` | whose shelf |
| `slug` | `CharField` | must be an active `OfferedCourse` at the time of choosing |
| `recommended` | `bool` | the leader is pointing at this one, not gating on it |
| `chosen_by`, `chosen_at` | | the same habit again |

Unique on `(leader, slug)`.

**The default when a leader has chosen nothing** must be decided, and I would
propose: they see Avi's pool as it stands. A leader who never opens the picker
should not have students staring at an empty shelf, and "nothing chosen" is far
more likely to mean "has not got to it" than "wants none".

### 7.3 What this does to REQ-M.76: nothing. Decided 2026-09-16

The first draft of this proposal let a leader add courses that were **required**
for certification, and flagged the cost: two teenagers in one programme would
face different bars, and the word "certified" would stop meaning one thing.

Avi settled it the same day, and settled it the other way:

> "נעשה שהסמכה למט״צ היא עם סקראץ 1 וסקראץ 2 ואישור המוביל. והקורסים הנוספים
> שהמוביל יקבע הם המלצה. (הוא יכול להתייחס לזה באישור הידני שלו כרצונו אם הוא
> רוצה שההמלצה תהיה חובה אבל זה לא סיסטמתי במערכת)"

So **REQ-M.76 is untouched**: the entrance test, `scratch`, `scratch-advanced`,
and the leader's approval. A leader's extra courses are a recommendation, and
the place a leader can insist on one is the approval they already give by hand.

This is the cheaper design as well as the smaller promise, and worth naming why:

- `certification.py` does not change at all. No new input to eligibility, no new
  way for a member to be short of certification, no migration of what "eligible"
  meant last week. The riskiest part of the original proposal is simply gone.
- A מט״צ who changes leaders cannot lose ground. Under the required version,
  moving from a leader who demanded four courses to one who demanded none would
  have quietly changed what they owed, which nothing on the screen could have
  explained honestly.
- The judgement stays where the programme already puts judgement. REQ-M.78 has a
  person sign the certificate precisely because a machine cannot tell whether
  somebody is ready, and "she did the electronics course I asked for" is exactly
  the sort of thing that person should be weighing.

The screens must therefore never render a recommended course as a requirement.
ההדרכות shows two groups with different weight: **נדרש להסמכה**, which is the
programme's two, and **מומלץ על ידי המוביל/ה שלי**, which is not a gate. The
certification checklist on המסלול שלי keeps showing three items and only three.

### 7.4 Where a lesson plays, and the rule it hits

Avi: *"אפשר לשקול שבקורסים אלה הוא ייזרק לאתר המרכזי וזה ינוהל שם אבל הקרדיט
והמעקב ישתקפו במט״צים."*

**This breaks RULE-1**, which is not a preference but a test:
`test_rule_1_no_outbound_links` fails on any `href` in a מט״צים template that
does not start with `/matazim/`. Two honest ways forward:

- **(i) Play everything inside our walls.** RULE-1 survives untouched. The risk
  is real and worth stating: `learn_lesson.html` renders video, summary, written
  notes, a quiz and a reflection. A course built around anything else, practice
  cells for instance, would render thin or not at all, and the member would get
  materially less of the lesson than a babook learner — the exact complaint
  REQ-M.126 was written to answer. So the pool in 7.1 can only honestly hold
  courses מט״צים can actually render, and something has to check that.

- **(ii) Send them out for these courses only.** Cheap, works with any course,
  and costs the rule. If Avi wants it, RULE-1 is amended in writing to "no
  outbound links except a member's own self-chosen course", the test is narrowed
  to match, and the seam is one function rather than a habit of linking out.

Layer 3, the self-started courses, is the case that argues for (ii): those
courses were never chosen for מט״צים and nobody checked they render here.

### 7.5 What gets read rather than stored

Layer 3 needs no table. `Enrollment` already says which courses a member
started, and `cohort_progress` already reads progress for any set of slugs. The
screen unions three lists: the required two, the leader's shelf, and anything
with an enrolment. The last group is labelled as theirs rather than the
programme's, so nobody mistakes a course they picked up alone for a requirement.

### 7.6 Screens this implies

1. **Root:** the pool. Every babook course, a tick each, a note field.
2. **Leader:** the shelf, inside ניהול, with a required toggle per row.
3. **Member:** ההדרכות grows from two cards to three groups — נדרש להסמכה,
   מומלץ על ידי המוביל/ה שלי, and מה שהתחלתם בעצמכם. Only the first is a gate,
   and the other two must not look like one.

And one sentence has to change wherever it appears: ההדרכות currently promises
*"שאר ההדרכות באתר פתוחות לכם תמיד"* while showing exactly two and linking to
none. That promise is what this whole proposal is finally making true.


## 8. Open classes and the open door (built, SPR-M.59 and SPR-M.60)

Specified 2026-10-12 from the brainstorm in `spec.md` section 4.13 and
REQ-M.162 to REQ-M.176, and built on 2026-10-12 as written (migrations 0036 and
0037). It adds two tables and two columns, and **changes no existing table's
meaning**.

### 8.1 What it is, in one picture

```
Leader ---< StudyClass ---< Student          OFFICIAL, unchanged
   |                           |
   |                    MatazCertificate     only a leader presses certify

User ---< OpenClass ---< OpenClassMember >--- User      OPEN, new
 (owner)                     (joined by code, by their own act)

OfferedCourse.open_to_all  ->  the courses any signed-in User may take
```

The two halves meet only at `User`. There is no foreign key from an open table
to `Leader`, `Student`, `StudyClass` or `MatazCertificate`, and none the other
way, so no query in the official half can return an open row and no open query
can reach a roster.

### 8.2 `OpenClass`

| Field | Type | Why |
|---|---|---|
| `owner` | FK `User`, `PROTECT` | who made it. Deleting an owner is an erasure case (§4.10) and is handled there, not by cascade |
| `name` | `CharField(80)` | what the joiner sees on the join page |
| `code` | `CharField`, unique | the bearer credential. `secrets.token_urlsafe(9)`, the same generator as `Leader.join_code`, and checked unique against that table too (REQ-M.171) |
| `is_open` | `bool`, default True | closed to new joiners without ending the class. Replacing the code is a second, separate action |
| `terms_accepted_at` | datetime | the owner read "I am not a leader, I cannot certify, I will see only this" (REQ-M.167). A decision carries a time, REQ-M.21's habit |
| `archived_at` | datetime, null | a finished class stops counting toward the cap and disappears from the owner's hub, and nothing is deleted |
| `created_at` | datetime | |

Unique together: none beyond `code`. Two classes may share a name, even for one
owner, because a pupil will make "Scratch" twice.

### 8.3 `OpenClassMember`

| Field | Type | Why |
|---|---|---|
| `open_class` | FK `OpenClass`, `CASCADE` | |
| `user` | FK `User`, `CASCADE` | the person who joined, **by their own request** |
| `joined_at` | datetime | |
| `ended_at` | datetime, null | set when they leave or are removed. Active means `ended_at IS NULL` |
| `ended_by` | FK `User`, null | themselves, or the owner. Whether it was a choice or a removal is a thing a person may later need to know |

Unique together: (`open_class`, `user`). Rejoining reuses the row: it clears
`ended_at` and sets `joined_at` again, so a person cannot be in a class twice
and the owner cannot count them twice.

**What is deliberately not stored.** No role, no stage, no score, no copy of
progress, no consent flag. Progress is read from babook's tables by account
(RULE-3) and the guardian-consent gate is `consent.needs_guardian_consent`,
asked at join time. A snapshot would be a second answer that drifts.

**No way to create a member row for somebody else.** The only code path that
inserts an `OpenClassMember` is the join view, and it inserts `request.user`.
The API's create serializer takes the class from the code and the user from the
session; it has no `user` field to write. That is REQ-M.168 as a property of the
schema's only door, not as a check in a screen.

### 8.4 Two columns on existing tables

#### `OfferedCourse.open_to_all`

| Field | Type | Why |
|---|---|---|
| `open_to_all` | `bool`, default False | this course is open to any signed-in account with no leader and no shelf entry (REQ-M.163) |

One data migration sets it for the eight slugs, creating the `OfferedCourse`
row first when a slug is not yet in the pool (`added_by` null for the seed, so
the migration needs `added_by` to allow null or to use the first root; see the
open point below). It runs once. After it, root owns the set.

`visible_course_slugs` gains one term, the active `open_to_all` rows. Nothing
else about `OfferedCourse` changes, including the way a withdrawn course keeps
serving whoever is part-way through.

*Open point for the build:* `OfferedCourse.added_by` is a required FK today. The
seed migration should use the oldest superuser and skip with a printed note when
there is none, which is the case on a fresh test database, rather than loosening
the column for one migration.

#### `Leader.requires_entrance_test`

| Field | Type | Why |
|---|---|---|
| `requires_entrance_test` | `bool`, default False | the leader asks their members to pass the entrance test to be officially accepted, and it counts as condition one of certification (REQ-M.178) |

The migration sets it True for every leader that exists when it runs, so
nothing changes for anyone today; leaders created afterwards start False.
Nothing is removed by flipping it either way. Whether a given student has
"passed" is still `MemberProfile.entrance_test_passed_at`, which this does not
touch; the flag only says whether that fact is asked for.

### 8.5 Scope, as querysets (`matazim/access.py`)

| Function | Returns |
|---|---|
| `visible_open_classes(user)` | classes the user owns, classes they are an active member of, all for root, none for anyone else. A program manager and a leader get no extra view |
| `visible_open_members(user)` | active members of classes the user owns, the user's own membership rows, all for root |
| `open_class_for_code(code)` | the one `OpenClass` a code names, only when `is_open` and not archived. The join view's only lookup, constant-time compared |

A class id outside `visible_open_classes` is a 404. The owner's lens reads
progress through the existing `cohort_progress` and `JustAUser` readers for the
open slugs only, never through `Student`.

### 8.6 The REST API (Rule 6)

Full CRUD on both models, under `/matazim/api/`, each viewset's queryset from
the two functions above:

- `open-classes/`: list and retrieve are scoped; create makes the caller the
  owner and requires `terms_accepted`; update changes `name` and `is_open` and
  may rotate `code`; delete archives, it does not remove rows.
- `open-class-members/`: list and retrieve are scoped. **Create takes a code**
  and joins the caller; there is no `user` field. Delete ends the membership,
  by the member or by the class owner.
- `open-class-members/` returns the lens fields only. The serializer has no
  email, birth year or consent field to leak, which is stronger than hiding them
  in a screen.

Throttled on the code-taking endpoint (REQ-M.171). Documented in the same place
as section 5.

### 8.7 What this does to the privacy picture (§4.10)

| Fact | Who can read it now | Who can read it after |
|---|---|---|
| A learner's progress in an open course | the learner, their leader, their program manager, root | the same, plus the owner of any open class they joined, for open courses only |
| That a person is in an open class | n/a | the person, the owner, root |
| A learner's email, birth year, consent | unchanged | unchanged. The owner never gets them |

The new reader is a class owner, who can be a child. The mitigations are
structural: a narrow lens (REQ-M.169), shown before joining (REQ-M.170), only
for people who chose to join (REQ-M.168), and revocable by one tap. Q19 records
that no age floor or email verification is proposed.

### 8.8 Decisions to confirm

Defaults chosen so nothing waits; each is a one-line change.

1. Separate tables rather than a flag on `StudyClass` (section 4.13 gives the
   reason). This reverses the lean I voiced in the brainstorm.
2. Both Arduino courses are open (Q17).
3. Members do not see each other (Q18).
4. 10 live classes per owner, 100 members per class (Q20).
5. The entrance test is a leader's optional choice and runs beside the road, not before joining (Q16 answered; defaults in Q23).
6. The list of leaders to apply to is retired for new people (Q22).


## 9. The client's requirements of 2026-10-15 (spec chapter 0)

Hard requirements from Atid, so built on the shape below without waiting on the
usual approval gate; Avi's instruction on 2026-10-15 was to realign and build.
Shout if any of it is wrong and it is one migration to change. Everything is
inside `matazim`, owned by an `Institution` where it is institutional data, and
reachable only through the scope functions in `access.py` (RULE-2, §4.4).

### 9.1 New models

| Model | Fields | Why it exists |
|---|---|---|
| `ProgramMilestone` | `institution` FK, `order` int, `when_text` (the date as the client wrote it), `starts_on` date, `ends_on` date null, `stage` (choices: screening, training, recruiting, learning, peak, practicum), `title`, `activities` text, `is_peak_day` bool | The ten rows of her milestones table (REQ-M.186). Seeded once; the database is the only source afterwards. Ordering is `starts_on`, then `order`. |
| `SiteUpdate` | `institution` FK, `title`, `body`, `posted_by` FK User null, `posted_at`, `pinned` bool | (as built: also a `site_update` kind of `Notification`) | "What changed on the site" (REQ-M.184). A change note is a row, not a deploy log. |

### 9.2 Changes to existing models

| Model | Change | Why |
|---|---|---|
| `EntranceAttempt` | `decision` (waiting, approved, returned; default waiting), `decided_by` FK User null, `decided_at`, `decision_note` text | A person approves the entrance product (REQ-M.182). The measurement fields (`passed`, `issues`, `measured`) stay as advice. |
| `Submission` | `course_slug` char(80), blank | Which course's product this is, a slug and not a foreign key into babook (REQ-M.179, RULE-4). Blank means a free-standing hand-in, as today. |
| `OfferedCourse` | `stage` (blank, scratch, 3d, elective) | The programme track by stage (REQ-M.181, REQ-M.185). Order is derived from the stage, not stored, so there is no second number to keep in step with it. |

### 9.3 Derived, never stored

- *Entrance state* of a member: no attempt, measuring failed, waiting for the
  team, returned, approved. Computed from the latest submitted attempt.
- *Patrol count* of a school: confirmed students on that school's leaders'
  rosters, against `PATROL_TARGET = 10` (a constant in one module, because it
  is a target and not a rule the database enforces).
- *Course hand-in state*: whether a `Submission` exists for
  (student, `course_slug`).

### 9.4 The rule that carries over

`MemberProfile.entrance_test_passed_at` stays the one flag every downstream
reader asks. What changes is who sets it: approval by a program manager, not
the measuring script. No reader changes.

## 10. בוגרי מטצים (SPR-M.84, Lital 2026-11-17)

| Model | What it is | Key fields |
|---|---|---|
| `Graduate` | A graduate in the graduates' space, one per user | `user` (1:1), `full_name`, `school`, `leader`, `guardian_name`, `guardian_email`, `guardian_signature` (PNG data URL, never in the API), `guardian_signed_at`, `approved_at`, `approved_by` |
| `PracticumReport` | One teaching session towards 120 hours | `graduate`, `happened_on`, `place`, `topic`, `hours` (0.5 to 12), `insight`, `status` (waiting, approved, returned), `decision_note`, `decided_by`, `decided_at` |
| `GraduateDate` | A peak day graduates must attend | `institution` (null: everybody), `title`, `on` |
| `GraduateResource` | Content on the two shelves | `institution`, `section` (ai, teaching), `title`, `about`, `link` |

Derived, never stored: approved (`approved_at`), approved hours, hours left (120 minus approved).
Scope: `access.visible_graduates` has the shape of `visible_students` (root all, a program manager
their institution's leaders' graduates and those with no leader, a leader their own, a graduate
themselves); reports follow their graduate.

## 11. A graduate's group of grade 9 students (SPR-M.93, Naomi 2026-11-30, Avi 2026-12-02)

| Model | What it is | Key fields |
|---|---|---|
| `MentorGroup` | One approved graduate's group, made the first time it is opened | `graduate` (1:1), `code` (the invitation secret, unique, replaceable) |
| `MentorMembership` | A grade 9 student in a group, or asking to be; one per student | `group`, `student` (1:1 to `Student`), `status` (requested, active), `via` (invite, request), `accepted_at` |
| `MentorMessage` | A message from the graduate | `group`, `student` (null: the whole group), `text`, `sent_by` |
| `MentorSession` | A meeting the graduate held with the group | `group`, `on`, `topic`, `present` (M2M to `Student`) |

Scope: `access.mentor_students` (the active members of the graduate's own group) is the graduate's
whole reach, kept apart from `visible_students`. A student sees their own membership, the messages
sent to them or to their group since they joined, and the meetings they were at, never another
member. The graduate's leader and the team see the group through `visible_graduates`. Leaving or
being taken out deletes the membership row only.

## 12. What happened, when (SPR-M.99, Avi 2026-12-20)

| Model | What it is | Key fields |
|---|---|---|
| `ActivityEvent` | One moment a learner did something the site kept no dated row for; written once, never edited | `user`, `kind` (lesson_view, test_lesson_view, project_saved, test_submitted, course_finished), `course_slug`, `lesson_order`, `at` (indexed; also by user and by course) |

Written by the lesson views (`learn_views.learn_lesson`, `entrance_views.test_lesson`), the project
save, the entrance task's POST and `finish_course`, through `analytics.record`, which never raises
and drops a second opening of the same lesson by the same person within ten minutes. It carries no
content: no answer, no file, no text. Most of the מגמות page needs no row of its own: lessons
completed are babook's `UserVideoProgress.completed_at`, projects `LessonModelSubmission.created_at`,
הדרכות started and finished `Enrollment` and `CourseCertificate`, the funnel the dates `MemberProfile`,
`EntranceAttempt` and `Student` already keep. This row only adds the sitting down.

Scope: `access.visible_activity_events` (yourself, and the people you are responsible for, through
`visible_members`). The page and the API read it in aggregate only: `analytics.report` returns counts
per period, per bucket (Israel's day, a week from Sunday, a month), per הדרכה, per school, per weekday
and hour, and the funnel; the population is `visible_members` minus the adults in it (leaders, program
managers, root). API: `activity-events` (read), `activity-events/summary/` (the report, staff only).
