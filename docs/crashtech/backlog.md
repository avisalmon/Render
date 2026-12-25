# CrashTech — backlog

Sprints and their status. Spec references are
[spec.md](spec.md) rule numbers. The two sources of truth are this file
and the spec, updated together in the commit that acts on them
(Rule 14.1).

**Status: C.1 to C.6.5 live in production. Next: the Technion 2027 event
(SPR-C.9). Its data model changes (data_model.md §10) were approved
2026-12-21, and its look is race control (spec 11.9).** An admin can
create an event, shape it, lay out its timeline, appoint people by email
before they have accounts, decide applications, and hand out hardware at a
desk built for a queue. A tech lead can write challenges of three kinds
and declare what each one needs; a team can turn work in against a
checklist that names what is still missing, and sees its own score while
the standings stay shut. Judges shortlist and grade, the top numbers get
a spot check, and one gated click publishes the results permanently and
issues the certificates. **An event can now be run from end to end.**
The event then ends in a permanent public page that assembles itself.
233 CrashTech tests, 269 including the 2026 platform's. C.7 is next.

---

## The sprints

| Sprint | Name | What it delivers | Status |
| --- | --- | --- | --- |
| C.1 | The skeleton and the seal | The app exists, is sealed both ways, has its own base template and its own auth screens, and every model with its migration and its admin | `DONE (dev), 2026-10-14` |
| C.2 | The event, its lifecycle and its roles | Create an event, advance it by checklist, grant roles, invite by email | `DONE (dev), 2026-10-14` |
| C.3 | Registration, teams, hardware | Apply, accept, form a team, define the kit, and the kit desk | `DONE (dev), 2026-10-15` |
| C.4 | Challenges and submitting | Author challenges with deliverables, kickoff, submit, tentative points | `DONE (dev), 2026-10-15` |
| C.5 | Judging, results, publishing | Shortlist, grade, verify, and the one gated click | `DONE (dev), 2026-10-15` |
| C.6 | The museum and media | The public permanent page, moderation, consent-computed exhibition | `DONE (dev), 2026-10-15, except GCS` |
| C.6.5 | The checkpoint | Everything a review of C.1 to C.6 found: correctness, privacy, and every role's home | `DONE (dev), 2026-10-16` |
| C.7 | Research | Studies, questionnaires per milestone, consent, data for researchers | `TODO` |
| C.8 | The public face and the retirement | The public event page, the API surface, and taking `/crashtech/` from the 2026 app | `TODO` |
| C.9 | Repeat events, Technion 2027 first | The 2026 challenge shapes, starter files, content screens, series and new editions, the 2026 exhibit, and the real event created, in the race-control look | `TODO`, data model §10 approved 2026-12-21 |

**Order and reasoning.** C.1 first because nothing can be reviewed until
the app has its own front door. C.2 and C.3 next because they are the
chain an admin walks before an event can exist at all, and because
Avi asked to start with the admin assigning roles. C.4 and C.5 are the
event itself. C.6 is the thing that outlives it. C.7 can land any time
after C.2 but is placed late because no study can run until an event has
happened. C.8 last because retiring the old app should wait until the new
one has been looked at.

---

## SPR-C.1 — The skeleton and the seal `DONE (dev), 2026-10-14`

The app exists, is sealed in both directions, and has its own face.

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.1.1 | The Django app, mounted at `/crashtech/` before the catch-all, own migrations from `0001` | Rule 2.1.1, 2.1.3 |
| F-C.1.2 | Own base template, own navigation, own static files. Never `base.html` | Rule 2.2.1 |
| F-C.1.3 | Own auth screens: sign in, sign up, sign out, password reset, against the shared `User` | Rule 2.2.2 |
| F-C.1.4 | Visual identity: English, LTR, and a look that is not babook's | Rule 2.2.4 |
| F-C.1.5 | Every model from the data model, with migrations and admin registration | data_model.md |
| F-C.1.6 | The seal, tested: no import from `app`, `matazim`, `memz`, `ustrip`, `sensorlab` except the two named adapters; no link out of `/crashtech/` | Rule 2.1.1, 2.1.2 |
| F-C.1.7 | babook's portal links in; CrashTech links nowhere out | Rule 2.2.3 |
| F-C.1.8 | Tests, and every screen looked at as an image | Rule 14.2, 14.3 | DONE — `tests/test_spr_c_1.py` (36), marker `sprc1` |

**Two real defects this sprint, both caught rather than shipped.**

Sign-up would have **500'd for every single user**. `login()` refuses to
guess when a project configures more than one auth backend, and this one
does (allauth sits beside the model backend). Caught by the C.1 suite.

Every date rendered with a **Hebrew month**, on pages whose templates
contain no Hebrew at all, because the project's `LANGUAGE_CODE` is Hebrew
and Django localises month names. The source-only Hebrew test passed
happily throughout; a **screenshot** caught it, which is Rule 14.3 earning
its place on the first sprint. Fixed by forcing English for everything
inside CrashTech's base template, and a second test now checks the
*rendered response* rather than the template source.

A third thing worth recording rather than a defect: the 2026 platform
already claims `crashtech_roles` and `crashtech_teams` as reverse
accessors on `User`, so the new models use a `ct_` prefix until it
retires (Rule 13.1 says do not touch it).

---

## SPR-C.2 — The event, its lifecycle and its roles `DONE (dev), 2026-10-14`

Everything an admin does before anyone else can do anything.

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.2.1 | A superuser creates an event and becomes its first admin | Rule 4.2 |
| F-C.2.2 | Event settings, each with its consequence stated beside it | Rule 3.6, 11.5 |
| F-C.2.3 | Milestones as a timeline with dates | Rule 3.6 |
| F-C.2.4 | Grant and remove roles; one person may hold several | Rule 4.1, 4.4 |
| F-C.2.5 | **Invite by email**, redeemed on sign-up, with "invited, not yet joined" visible | Rule 4.3 |
| F-C.2.6 | The lifecycle, advanced by a computed checklist, never a bare button | Rule 3.1, 3.4, 3.5 |
| F-C.2.7 | Role-aware home for every role | Rule 11.3, 11.4 |
| F-C.2.8 | The permission matrix, tested row by row | Rule 4.4, 14.2 | DONE — `tests/test_spr_c_2.py` (30), marker `sprc2` |

**Three defects, all found by looking at the screens rather than by any
assertion** (Rule 14.3, two sprints running now).

*"1 judges assigned"*, which is the kind of thing that makes a product
feel unfinished and is one line to avoid.

**"Go and fix it" links sat on the finished rows and not on the blocker**,
because the blocker pointed at a screen C.4 builds and the finished rows
pointed at one that exists. A link next to a green tick reads as though
something is wrong with it, so those are now shown only where there is
something to do.

**The whole navigation collapsed to one item** on four screens, because
the nav is built from `can_manage` and those views forgot to pass it.

**A fifth, and the worst of them, reached production.** A signed-out
visitor hitting any protected CrashTech page was redirected to **babook's**
sign-in at `/accounts/login/`, which is precisely the thing Rule 2.2.2
exists to prevent: another product's branding, mid-flow, in an app whose
whole point is that a Technion participant never learns babook exists.

Nothing caught it because **every permission test used `force_login`**, so
not one of them ever walked the signed-out path. memz made the same
mistake once before. Fixed with a single `@signed_in` decorator rather
than an argument at thirty call sites, because the call site you forget is
the one somebody finds. Reverted-and-confirmed: the test fails with the
bug back in.

Both of the first two now have tests. A fourth defect was found by the
tests themselves: a participant during kit distribution could land on a
**completely empty screen** if no pickup date had been set yet, which is
the exact moment they most need telling what is going on.

**One collision worth recording.** The create route was first mounted at
`/crashtech/new/`, which the 2026 platform already owns, and shadowing it
broke two of its tests. That is precisely what the fall-through mounting
was chosen to avoid, so the new route moved to `/crashtech/create/` and
the old app keeps working until C.8 retires it.

---

## SPR-C.3 — Registration, teams, hardware `DONE (dev), 2026-10-15`

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.3.1 | Public application, accept and decline with a note | Rule 5.1 |
| F-C.3.2 | Teams up to `team_size_max`, one team per person per event, enforced by the database | Rule 5.2, 5.3 |
| F-C.3.3 | No captain: every member holds every authority | Rule 5.4 |
| F-C.3.4 | The kit defined per event as items with photos and quantities | Rule 6.1 |
| F-C.3.5 | Allocation to teams, `kits_per_team` | Rule 6.2 |
| F-C.3.6 | **The kit desk**: an event screen, two taps, under five seconds, bad wifi | Rule 6.3, 6.4, 11.2 | DONE — `tests/test_spr_c_3.py` (33), marker `sprc3` |

**The desk is the only screen with a hard time budget**, and the shape it
produced: a team of **one** is a single tap, because the desk does not ask
a question that has one answer; a team of **two or more** shows its
members as buttons and the admin taps whoever is actually standing there,
which is also how `collected_by` gets recorded; submitting returns to an
**empty search** ready for the next person; and there is **no JavaScript
anywhere on it**, because the corridor it runs in has the worst wifi of
the event.

**The screenshot finding this sprint:** the seven-item navigation pushed
the search field **a third of the way down a phone**, on the one screen
that is supposed to be a single action. The desk now carries one way back
and nothing else, and the nav elsewhere scrolls on one line rather than
stacking into three rows. That change made an earlier test of mine fail,
correctly, so it was rewritten to say that planning screens carry the menu
and event screens do not.

**Three guards were perturbed and confirmed**: one team per person per
event, the team size cap, and the kit allocation cap. All three tests fail
with their guard removed.

---

## SPR-C.4 — Challenges and submitting `DONE (dev), 2026-10-15`

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.4.1 | Author challenges of three kinds, with the kind picker explaining itself | Rule 7.2 |
| F-C.4.2 | Deliverables declared per challenge | Rule 7.3 |
| F-C.4.3 | Preview exactly what a participant will see, before it is too late | user_journeys.md 2.2 |
| F-C.4.4 | **Secrecy**, tested: invisible until kickoff, not even a count | Rule 7.1, 14.2 |
| F-C.4.5 | Kickoff reveals everything at once, irreversibly, with the consequence stated | Rule 3.2, 11.7 |
| F-C.4.6 | Submitting as a checklist that names what is missing | Rule 7.3, 11.6 |
| F-C.4.7 | Tentative points on submit; creativity renders "judged after the event", never `0` | Rule 7.4, 11.8 |
| F-C.4.8 | Demo video is a URL, with no upload path, told at kit pickup | Rule 7.5 |
| F-C.4.9 | QR upload for images | Rule 7.6 |
| F-C.4.10 | Own score always visible; standings gated | Rule 8.4 | DONE — `tests/test_spr_c_4.py` (59), marker `sprc4` |

**Three things this sprint changed that were not on the list.**

A refusal used to cost a team everything they had already typed:
`save_submission` ran inside one transaction and raised on the first
problem, so ticking "it worked" too early rolled back the two fields
filled in beside it. It now saves what is valid, collects the problems,
and complains afterwards. At 3am that is the difference between a
correction and a retyped submission.

Every `PermissionDenied` under `/crashtech/` was rendering **babook's**
403 page, and had been since C.1. Django's error handlers are
project-wide and CrashTech was never added to `mysite/errors.py`. No
test caught it because 403 is 403 whichever page it is; a screenshot of
one did. Fixed in `crashtech/errors.py`, with a 404 and a 500 besides.

The phone upload printed the URL as text and expected somebody to type
forty characters of random token. It is now an actual QR, inline.

---

## SPR-C.5 — Judging, results, publishing `DONE (dev), 2026-10-15`

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.5.1 | Judges locked out during the event, and told why | Rule 8.1 |
| F-C.5.2 | Shortlisting, side by side, because it is a comparison | Rule 8.2 |
| F-C.5.3 | Grading the shortlist, blind, with the criteria on the screen | Rule 8.2, 4.6 |
| F-C.5.4 | Verification where "left alone" is plainly the normal answer | Rule 8.3 |
| F-C.5.5 | The computed leaderboard | Rule 8.4 |
| F-C.5.6 | **Publishing**: one gated click, three permanent effects | Rule 8.5, 11.7 |
| F-C.5.7 | Certificates at permanent unguessable URLs | Rule 8.6 | DONE — `tests/test_spr_c_5.py` (45), marker `sprc5` |

**What a screenshot found.** The publish screen told an admin that three
entries had no grade and linked them at the judging screen, which refused
them: the one screen that says what is blocking publication was pointing
an admin somewhere they are forbidden. Reading judging is now its own
capability, held by admins as well as judges, while shortlisting and
grading stay the judges'. The same blocker now names the challenge it is
in, since "3 entries somewhere" is not something anybody can act on.

---

## SPR-C.6 — The museum and media `DONE (dev), 2026-10-15, except F-C.6.5`

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.6.1 | The museum, public and permanent, readable with no account | Rule 9.1, 9.2 |
| F-C.6.2 | The exhibition computed from consent, withdrawable | Rule 9.4 |
| F-C.6.3 | Uploads from anyone signed in, downloads by anyone | Rule 9.2 |
| F-C.6.4 | Moderation through the one named adapter | Rule 9.3, 2.1.2 |
| F-C.6.5 | **GCS**: dedicated bucket, `django-storages`, resize on upload, size caps | Rule 9.5 |
| F-C.6.6 | Deleting a row deletes its file, on commit | Rule 9.5 | DONE — `tests/test_spr_c_6.py` (27), marker `sprc6` |

**F-C.6.5 is built and switched off, which is deliberate rather than
forgotten.** `crashtech/storage.py` holds the indirection and both user
upload fields already go through it, with migration 0002 recording the
callable rather than a backend, so a laptop with no credentials and a
production server with a bucket run the same code. Turning it on needs
three things this session cannot do: the `crashtech-media` bucket (Avi's
billed account), `django-storages[google]` in `requirements.txt`, and
`CRASHTECH_GCS_BUCKET` in the Render environment. Until then uploads go
to the application disk, which is fine for a demo and is **not** fine for
a real event: one event's photographs against a 1 GB disk shared by every
app on the site. Resize-on-upload and size caps go in with the switch,
since they are about what reaches the bucket.

**What a screenshot found.** A measured challenge has no file to link, so
the exhibition rendered a team's best achievement as a heading with
nothing under it. The number is the achievement, and it is on the page
now. The four headline figures also stacked one per row on a phone,
putting four full-width cards between a stranger and the first word.

---

## SPR-C.6.5 — The checkpoint `DONE (dev), 2026-10-16`

Not planned. Avi called a checkpoint after C.6 and asked for a review of
everything against the spec, the intent, and how every role actually
experiences it, on a phone and on a laptop. The review shot every role at
every stage side by side and read the code against the rules, and it
found more than any sprint suite had: seven correctness and privacy bugs,
four gaps against what was dictated, and a role-aware home that routed
people correctly while telling them almost nothing.

The lesson worth keeping: each sprint verified its own screens, and no
test ever asked "does this role's next action lead somewhere useful, at
this stage". Looking at all the roles at once is what found it.

### Must fix

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.6.5.1 | **No email address on any public page.** Sign-up collects a name; public pages fall back to "A participant", never an email | Rule 9.2, privacy |
| F-C.6.5.2 | **One door to publishing.** Readiness no longer publishes from `closed`; only the publish screen does, with the freeze and the certificates | Rule 8.5 |
| F-C.6.5.3 | **Teams lock at kickoff.** No joining or leaving once the event is live; a late solo team is still allowed, so nobody is stranded | Rule 5.5 |
| F-C.6.5.4 | Removing a deliverable is refused once any team has turned something in for it | Rule 7.3 |
| F-C.6.5.5 | The phone upload stops at the deadline like every other submission path | Rule 7.7 |
| F-C.6.5.6 | "Last saved by" names who last saved | Rule 10.5 |
| F-C.6.5.7 | **Ties share a place**, on the standings, in a ranked challenge, and on the certificates | Rule 8.4, 8.6 |
| F-C.6.5.8 | Certificates reachable: from the participant's home and the museum | Rule 8.6 |
| F-C.6.5.9 | People who can read the challenges early cannot apply to compete; applying is a POST | Rule 4.5, 7.1 |

### Gaps against the spec and the dictation

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.6.5.10 | Event dates editable after creation | Avi, 2026-10-14: "after we are live we will set dates" |
| F-C.6.5.11 | Every time shown and typed in the event's own timezone | Rule 12.3 |
| F-C.6.5.12 | The supporting repository shown to accepted participants from kit stage | Avi's milestone 2; CONSEQUENCES[KITS] |
| F-C.6.5.13 | The event page states when it is, and shows its About and Rules pages, schedule and sponsors | Rule 3.6, 11.3 |

### Every role's home

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.6.5.14 | A clock during the event, for everybody | Rule 11.2 |
| F-C.6.5.15 | Each role's next actions carry state and lead to the screen that acts on them, at every stage | Rule 11.3 |
| F-C.6.5.16 | The results moment: a participant sees their place, their certificate and the museum | Rule 8.6, 9.1 |

### Phone and polish

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.6.5.17 | A real phone menu instead of a nav scrolled off the edge, with the current page marked | Rule 11.2 |
| F-C.6.5.18 | Small buttons as a class, not repeated inline styles; form controls in the product's colour | Rule 2.2.1 | DONE — `tests/test_spr_c_6_5.py` (60), marker `sprc65` |

**What building it found on top of the review.**

- **Blind labels were sign-up order.** `create_team` handed out "Entry n"
  as `teams.count() + 1` and the close skipped any team that already had
  one, so "Entry 1" meant "signed up first". Nothing is assigned before
  the close now, and the close shuffles.
- **Sign-up followed any `?next=`**, including another site. Now only this
  one.
- **Applying was a GET with a side effect**, so a link prefetch could apply
  somebody to an event. POST only.
- **Every time was UTC.** A kickoff at 10:00 in Haifa printed as 07:00 or
  08:00. Pages render in the event's zone, typed times are read in it, and
  the zone is named by its city, because "IST" is Israel to the organiser
  and India to half the readers.
- **Two "Next" items on one home** (a tech lead with neither challenges nor
  a kit). The new test that no home ever has more than one caught it.

**The test the review showed was missing all along:**
`test_every_link_on_every_roles_home_opens_for_that_role`, run at every
stage. No sprint suite ever asked whether a role's next action leads
somewhere that role can open.

**For the demo:** a site superuser is admin on every event, and people who
can read the challenges early can no longer apply to compete. Run the
participant side from a second account in a private window.

---

## SPR-C.7 — Research `TODO`

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.7.1 | A study across events, with thesis, questions and literature review | Rule 10.1 |
| F-C.7.2 | References as rows | Rule 10.1 |
| F-C.7.3 | Questionnaires attached to milestones | Rule 10.2 |
| F-C.7.4 | **Consent**: per person, per study, per event, versioned, withdrawable | Rule 10.4 |
| F-C.7.5 | Never blocking, tested | Rule 10.3, 14.2 |
| F-C.7.6 | Behavioural data as a by-product, and the museum's feedback section built from it | Rule 10.5, 9.1 |

---

## SPR-C.8 — The public face and the retirement `TODO`

| Feature | Description | Spec |
| --- | --- | --- |
| F-C.8.1 | The public event page: what, when, where, who, what you need, how to apply, above the fold | user_journeys.md 2.6 |
| F-C.8.2 | No sign-in wall on reading anything public | Rule 9.2 |
| F-C.8.3 | The six emails, and no others | Rule 12.1 |
| F-C.8.4 | Full DRF CRUD with the role gates, documented | Rule 2.3.1, 2.3.2 |
| F-C.8.5 | **Retire the 2026 app**: take `/crashtech/`, remove its routes, leave its models | Rule 13.1, 13.2, 13.3 |

---

## SPR-C.9 — The Technion 2027 event `TODO`

Avi, 2026-12-13: the next Technion CrashTech runs through this system, with
new challenges in the 2026 shapes, the same kit plus new devices, and the
2026 event as the museum's first exhibit. Every row names its data model
section (mistake 115).

| Feature | Description | Data model |
| --- | --- | --- |
| F-C.9.1 | Measured challenges with a qualifying bar and a correctness condition: base points for meeting it, podium bonus among those that did. `DONE (dev), 2026-12-21` | §10.1, §10.2 |
| F-C.9.2 | Creativity judged by placement: base points for a working entry, bonus by the place the judges give. The average grade sets the places, a judge may set the order by hand, ties and missing graders are named and hold publishing. `DONE (dev), 2026-12-21` | §10.3 |
| F-C.9.3 | Starter files on a challenge, sealed until kickoff, in the shared bucket (set the bucket up) | §10.4, §10.6 |
| F-C.9.4 | Edit screens for pages, schedule and sponsors; the event page shows the schedule (pre-events) and sponsors | §4 |
| F-C.9.5 | A recorded event: CrashTech VLSI 2026 entered with its 8 challenges, sponsors and feedback, museum published | §10.5 |
| F-C.9.6 | The DEMO event leaves the public list | §1 |
| F-C.9.7 | The 2027 event created on production by Avi's screens, from his dates, kit and challenges | none |
| F-C.9.9 | Challenges open in stages: each challenge's opening time, sealed until then, its column and announcement on the big screen when it opens. `DONE (dev), 2026-12-23`: sealed means not found (404) for a participant, no title and no count; a time before kickoff opens it early for the event's people, read only (the kit week); the big-screen announcement is F-C.9.13 | §10.7 |
| F-C.9.10 | A number of places: "full" on the event page, accepting refused past it, the waiting list. `DONE (dev), 2026-12-24`: set in Settings (empty is no limit); the applications screen shows "N of M places taken" and, when full, a numbered waiting list, oldest first, with no Accept button; applying when full says "waiting list". There is no withdraw button yet, so today a place frees only when a registration is set to withdrawn | §10.7 |
| F-C.9.11 | Registration questions written per event, answered when applying, shown, sorted and filtered on the admin's registrations screen | §10.7 |
| F-C.9.8 | Repeat events: a series with its page, and "New edition" that copies a past event's setup with dates moved, ticked staff and ticked challenges as copies | §10.8 |
| F-C.9.12 | The race-control look: crashtech.css rewritten to spec 11.9 (tokens, type, components), every existing screen looked at as an image once at desktop and phone width. `DONE (dev), 2026-12-21`: fonts self-hosted, class names kept so all 34 templates changed at once | none |
| F-C.9.13 | The hall's big screen: a full-screen page an admin opens on the hall's display. The clock, each challenge announced as it opens (9.9), the demo videos from the links handed in, and the timing tower and measured cut line only if the event's standings visibility (Rule 8.4) allows it. Refreshes itself | none |

**Order inside the sprint.** F-C.9.12 first, so every new screen after it
is built once in the final look, not restyled later. Then the scoring
changes (9.1, 9.2) with their tests, then 9.9 to 9.11, then 9.8, then the
rest. 9.7 last, on production, on Avi's word.

Before the event date, also: the emails (F-C.8.3) and a post-event
questionnaire (C.7) so 2027's feedback can be compared with 2026's.

---

## Open decisions

| Decision | Who | Status |
| --- | --- | --- |
| Media storage | Avi | Superseded by Core Rule 7: the site's one shared bucket, prefix `crashtech/` (data_model.md §10.5). The shared bucket itself is not set up yet |
| 2027 dates, new devices, size | Avi | Asked 2026-12-13 |
| Spec 15.5 Q1 to Q4: how challenges open, speed bonus, capacity, who places | Avi | Asked 2026-12-13; data_model.md §10.7 has the model for each "yes" |
| Approve data_model.md §10 | Avi | Ready for review 2026-12-13 |
| Visual identity | Avi, or my proposal to react to | Needed for C.1 |

---

## Not in scope

Anything that makes this a notification system (Rule 12.4). Anything that
compiles, simulates or measures a submission (Rule 1.9). Shipping hardware
across borders. A second interface language.
