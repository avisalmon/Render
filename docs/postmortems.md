# Post-mortems

Every failure, every better way of working, and every correction lands
here first, then in this repo's methodology, then in
[FullStackBKM](https://github.com/avisalmon/FullStackBKM), which Avi shares
with friends. The rule and its triggers are in [CLAUDE.md](../CLAUDE.md),
section "Every lesson goes back to FullStackBKM".

Each entry ends with two lines:

- `Here:` the file in this repo that now carries the rule.
- `BKM:` `pending`, the FullStackBKM commit that carries it, or
  `deferred - <reason>`. The pre-push hook refuses to push babook while
  any entry says `pending`.

Newest first.

---

## PM-170 · 2027-01-02 · matazim: a join request could be rewritten after the leader answered, or moved to another leader

**What happened.** The daily sweep ran mistake 145 over every model, not only
the ones with a status field. A child's join request (grade, why they want in,
what they built) has no status of its own: the leader's answer is written on
the student (`pending_leader` cleared, `leader` set). The request's API update
checked only that it is the student's own. So a student could PATCH the words a
leader had already accepted them on, and PATCH `asked` to a leader in another
network, who could then read the request. The screens never edit a request;
only the API did. In production since the API was built.

**Why the process let it.** Mistake 145 was read as "models with an approved or
returned status". Here the decision lives on another row, so the request did not
look decided. Mistake 143 lists routing foreign keys by introspection, but
`asked` was set only by the screen and never checked on the API.

**Rule.** A row is decided when anything records a decision about it, wherever
that is written: on the row, on its parent, or on the person it is about. Rule
51's question is asked of every row the decider reads before deciding, and the
field that says who was asked is server-set, never moved (mistake 146).

- Here: `docs/building_an_app.md` mistake 146 and rule 51.
- BKM: landed, FullStackBKM 77f8797 (mistake 169)

---

## PM-169 · 2027-01-01 · matazim: a student could rewrite work after the leader approved it

**What happened.** The daily sweep read the hand-in viewset's update beside its
create once more after PM-168. The update checked only that the work is the
student's own. Through the API a student could PATCH the title, the words or the
link of work the leader had approved, and the community feed, which takes only
approved work, then showed words no leader read to every child in the network.
A returned piece could be overwritten too, though the spec says a new version is
a new row and the feedback keeps the one it was about. The screens never edit a
hand-in; only the API did. In production since the API was built; a test from
the 2026-12-29 sweep even asserted that editing approved work works.

**Why the process let it.** Mistakes 143 and 144 ask whether each written field
is in the writer's scope and whether create and update check the same. Here
every field was the writer's own; what changed is the row's state. Nothing asked
what an author may still change once somebody decided on the row, and the guard
test was written on approved work without asking whether it should be.

**Rule.** A decision freezes the row it was about: once approved, returned or
signed, its author's update is refused in the API as on the screen, and a change
is a new row that waits again. Rule 51 asks it of every model with a decision,
with a PATCH test per content field of a decided row (mistake 145).

- Here: `docs/building_an_app.md` mistake 145 and rule 51.
- BKM: landed, FullStackBKM 32b7e06 (mistake 168)

---

## PM-168 · 2026-12-31 · matazim: a leader's yes about a graduate was checked on create and not on update

**What happened.** The daily sweep walked the API's writable fields once more
after PM-167. Two viewsets checked a field on create and forgot it on update. A
graduate's attendance confirmation checked that the meeting is the leader's own
network's (or one for everybody); a PATCH could then move it onto another
network's meeting. A course approval checked that the graduate finished the
הדרכה; a PATCH could then rename it to one they never finished, and the
graduate's track counted it approved. Only the leader of that graduate (or the
team) could do it, and only through the API. In production since SPR-M.88.

**Why the process let it.** PM-167's walk listed `meeting` as a writable
foreign key and read the create check, which was right, and stopped there.
Mistake 143 asks of each foreign key whether it is in scope, not whether the
update path asks the same; and `course_slug` is not a foreign key at all, so the
introspection list never showed it.

**Rule.** For every viewset, every check `perform_create` makes on a field is
made again in `perform_update` when that field changes, whatever kind of field
it is. The sweep reads the two side by side, and a test PATCHes each checked
field to a value the create would refuse (mistake 144, rule 51).

- Here: `docs/building_an_app.md` mistake 144 and rule 51.
- BKM: landed, FullStackBKM 9715357 (mistake 167)

---

## PM-167 · 2026-12-30 · matazim: writable foreign keys in the API routed children to the wrong adult

**What happened.** The 2026-12-29 sweep closed `task_key` on the hand-in
serializer. The next sweep read the same serializer again and found `leader`
writable on update: a student could PATCH a waiting hand-in onto any leader on
the site, who found it on their desk and could approve it, and the path counted
it. `answers` could point at another child's hand-in, whose title then showed on
the student's page. Listing every writable foreign key in the API found three
more of the same kind. A student could PATCH their own `leader`,
`pending_leader` or `classes` and join any leader or class on the site without
being accepted. A leader could move a child, or a class, to another network's
leader. A post's shared work, checked as the author's own approved work only on
create, could be pointed at any child's hand-in by a PATCH, and the community
page showed its title and description. All in production; the HTML screens set
these fields themselves, so only the API was open.

**Why the process let it.** Rule 51 asks about credentials, flags and hidden
rows, and mistake 126 about fields someone else decides, but nothing asked of
each foreign key whether it routes the row or points at someone else's row.
Each fix looked at the one field it was fixing, and the create checks were
never repeated on update.

**Rule.** When a fix touches one field of a serializer, list all its writable
fields in the same change. A foreign key that routes a row (to whom it goes,
who decides it) is set by the server; one that points at another row is checked
in the writer's scope on create and on update. Rule 51 now lists writable
foreign keys by introspection and walks the list (mistake 143).

- Here: `docs/building_an_app.md` mistake 143 and rule 51.
- BKM: landed, FullStackBKM d37bb55 (mistake 166)

---

## PM-166 · 2026-12-28 · matazim: a link to a section landed under the sticky menu

**What happened.** SPR-M.109 (Lital: grade 9 and grade 10 apart in תמונת מצב,
and who is under "לא צוין בית ספר") linked the no-school row to its section on
כל בתי הספר (`#mzSchoolNone`). The tests passed. The screenshots then showed
the section's heading hidden under the sticky menu after the jump. A first fix
of 150px still failed the new browser check at 320, where the menu is 189px
tall. A viewport shot taken right after a full-page shot also showed the wrong
place, because the full-page capture moves the scroll.

**Why the process let it.** Nothing said that a link to an `#anchor` on a page
with a sticky menu needs room for the menu, or that the menu is taller on a
phone than on a desktop.

**Rule.** A link to a section (`#id`) on a page with a sticky menu gives the
target `scroll-margin-top` at least as tall as the menu at the narrowest phone
width, and a browser test opens the link fresh and checks the heading's top is
below the menu's bottom. Never judge where a jump lands from a shot taken
after a full-page capture (mistake 142).

- Here: `docs/building_an_app.md` mistake 142.
- BKM: landed, FullStackBKM 05709f7 (mistake 165)

---

## PM-165 · 2026-12-28 · matazim: a new step on the path opened a door for somebody who cannot go through it

**What happened.** SPR-M.108 (Lital: a Tinkercad task on the personal path,
handed in as a file and approved by the leader) added a tenth step that links
to the hand-in page. The sprint's tests passed. The full app run then failed 9
older tests: six counted the path's steps or named its months, two found
missing screen-contract classes, and one was a real bug: a member with no
leader yet got a link to a hand-in page that has nobody to send the work to.
The screenshots then showed the leader's student page sliding sideways at 320
because a long unbroken name in the heading did not wrap (older, fixed too).

**Why the process let it.** The author checked the new step for the student
with a leader and for the leader, not for each kind of person who sees the
path. Nothing said to search the tests for counts of a list before adding to
it.

**Rule.** Before adding an item to a list many screens show, search the tests
for counts and lists of it, and check every link or button on the new item
for each kind of person who sees it, including the one who cannot use it yet
(no leader, not approved, signed out). A heading that shows a name someone
typed wraps anywhere (mistake 141).

- Here: `docs/building_an_app.md` mistake 141.
- BKM: landed, FullStackBKM 7dce9d8 (mistake 164)

---

## PM-164 · 2026-12-28 · matazim: a renamed list row renamed the test world

**What happened.** SPR-M.107 (Lital: join "שמיר רמלה" and "יצחק שמיר" as
"עתיד שמיר רמלה") renamed the seeded school in a one-time migration. The
sprint's tests passed. The full app run then failed 19 older tests: the test
database is built by running the migrations, so the list every test sees now
had "עתיד שמיר רמלה", and SPR-M.106's rule (a name whose words sit inside one
list name takes that name) turned the invented school most tests share,
"עתיד רמלה", into it. Found before shipping; the tests' invented school is now
"עתיד נתניה", and the new behaviour (a bare "עתיד רמלה" joins, as she asked
for all of them) has its own test.

**Why the process let it.** Nothing told the author that a data migration
changes the starting data of every test, or to look for names the new name
would match. The full run caught it only because the bot runs it.

**Rule.** Before a migration renames, merges or seeds rows that other code
matches by name, search the tests for the old name and for every name the new
one would match, and run the whole app's tests. Test worlds use invented
names that sit near no real list entry (mistake 140).

- Here: `docs/building_an_app.md` mistake 140.
- BKM: landed, FullStackBKM 4a81a1c (mistake 163)

---
## PM-163 · 2026-12-27 · matazim: a filter's reset carried the name of another page

**What happened.** SPR-M.105 put a school box on the snapshot page, with a
link back to all the schools named `כל בתי הספר`. The tests passed. The
screenshots then showed that the page's bottom already had a button with
those same words, which goes to a different page (the list of schools with
names). The same screenshots showed the box's two buttons stacked one under
the other at 320, three rows for one control. Both fixed before shipping:
the reset now says `ניקוי הסינון`, as on מגמות, and the two buttons share a
row (the phone test checks it).

**Why the process let it.** Rule 74 asks for lonely buttons and wrapped rows
in the screenshots, and that caught the stacking. Nothing asked whether one
text leads to two places, and a reset named after "everything" reads well
alone; it only clashes beside the rest of the page.

**Rule.** On one screen the same words always lead to the same place. A
control that undoes a filter says what it does, never the name of another
page. Reading the screenshots includes the list of every button and link text
on the page, each with one destination (mistake 139).

Here: docs/building_an_app.md mistake 139
BKM: FullStackBKM mistake 161 (d974569)

---

## PM-162 · 2026-12-27 · matazim: a renamed student still read as an email on the leader's list

**What happened.** SPR-M.102 let a leader correct a student's name on the
student's page, and it shipped in the morning. Two hours later Naomi wrote
that the change did not reach "המטצים שלי", where the email still showed. The
server did save the name, and both lists read it. But a sign-up creates the
profile with an empty display name, and each screen had its own fallback
straight to the email, so every student who came with Google read as an
address although the account held their first and last name. The leader
pages also carried no cache rule, so Back could bring a list back as it
was. Fixed in SPR-M.103: one `person_name` (display name, first and last,
email) on every screen, and the leader pages are never stored.

**Why the process let it.** The rename's tests opened the page where the
name was edited, never the lists that show it. No rule said that an
editable value shown on many screens has one reader, and the fallback was
written again on each screen, so no one noticed that it skipped a real name.

**Rule.** A value a person can edit and that many screens show (a name, a
title) is read through one function, and its fallback goes to the next real
value before a technical one (an email or an id). The edit's test changes
it and then opens every list that shows it, not only the page that edits
it. Pages that list such values are sent with no-store, and are read again
when the browser brings them back from memory (mistake 138).

Here: docs/building_an_app.md mistake 138
BKM: FullStackBKM mistake 160 (55200a5)

---

## PM-161 · 2026-12-27 · matazim: students pressed "finished" and never saw a lesson finished

**What happened.** Naomi wrote that students who finish a lesson, an
activity or the test do not see it marked as finished, and asked for a
finish button. There was one: `סיימתי את השיעור` on every lesson. But it
was a script that posted in the background and then moved to the next
lesson without a word, so the press looked like a jump. Opening the lesson
again showed nothing about it being done. The entrance test's lessons had
no button at all. And the lesson list ticked a lesson on any visit, while
the year path, the leader's page and the snapshot used the stricter rule (a
lesson with a required answer needs the answer), so one screen ticked what
another did not. Fixed in SPR-M.102: a plain form, the lesson then says
"✓ השיעור הושלם בהצלחה" (or what is still open), and the lists tick by the
path's rule.

**Why the process let it.** The button was tested by the request it sent,
never by what the student sees after pressing it. No test opened the lesson
again after the press, and no rule said a finish action must leave a state
on the item's own page. Rule 131 (same definition for a new count) came
after the lesson list, so the old list was never brought into line.

**Rule.** A "finished" or "mark as done" control is a server form, not a
script that posts and moves on. It returns to the same item, which shows
its done state every time it is opened, and says what is still missing
when it is not done. Every list that ticks the item uses the same
definition of done as the progress reports. A test presses it, opens the
item again and asserts the done state, and asserts the list and the report
count the same (mistake 137).

Here: docs/building_an_app.md mistake 137
BKM: FullStackBKM mistake 159 (fe8eaad)

---

## PM-160 · 2026-12-25 · academia360: the sign-up form could mail any number of strangers

**What happened.** The sign-up and forgotten-password forms (2026-12-13)
mail a link to the address typed. They allowed one mail per address per
five minutes and ten per visitor an hour, the visitor being the first
`X-Forwarded-For` entry, which the client writes. The daily security sweep
showed it with a test: sixty sign-ups, each with a new made-up header and a
new address, sent sixty mails. Anyone could use the site's sender to mail
strangers without limit, using up the mail quota (so real password resets
and the bots' mails would stop) and harming the domain's sender
reputation. The mail text is fixed, so nothing an attacker wrote reached
anyone, and no private data was exposed. Fixed: every mail also counts
toward one cap for the whole site (40 an hour).

**Why the process let it.** PM-159, the day before, fixed the same flaw in
the same app's password counter and looked at this throttle too, but
judged that its second key (the address mailed) held. It holds for one
address, not across addresses, and the visitor chooses the address too.
The rule written then (mistake 135) named only guess counters for typed
secrets, so the sweep checked the one counter and argued the other away.

**Rule.** Any abuse cap whose every key the visitor can choose (guesses,
mails, paid calls, public writes) also keeps one count for the whole site.
A second key only holds if the visitor cannot choose it. A sweep that
fixes one counter checks every `cache.incr` in the repo the same day
(mistake 136, and the rule 51 list).

Here: docs/building_an_app.md mistake 136 and the review list under rule 51
BKM: FullStackBKM mistake 158 (703ecf6)

---

## PM-159 · 2026-12-24 · academia360: the outputs' password cap could be walked around with a made-up header

**What happened.** Q.12 (shipped 2026-12-23) put the events' outputs behind
one shared password and capped wrong tries at eight per visitor in fifteen
minutes. The visitor was the first entry of `X-Forwarded-For`, which the
client writes. The daily security sweep showed it with a test: forty wrong
guesses, each with a different made-up header, and the right password still
opened the files. So the cap did not stop guessing at all. The password
opens only outputs already marked for everyone, never a committee one, so
the damage was limited to who may read those.

**Why the process let it.** Rule 51 asked "is a failure counted and
locked?" and the answer was yes. It did not ask what the count is keyed on.
The helper that reads the address had been copied from a mail throttle,
where a second key (the address being mailed) holds anyway; here it was the
only key. The sprint's test sent all its tries from one address.

**Rule.** A guess counter for a typed secret also counts every wrong guess
toward one cap for the whole site (30 per 15 minutes here), which no header
changes. A test sends wrong guesses with changing `X-Forwarded-For` values
(mistake 135, and the rule 51 list).

Here: docs/building_an_app.md mistake 135 and the review list under rule 51
BKM: FullStackBKM mistake 157 (9f62f22)

---

## PM-158 · 2026-12-23 · academia360: a write-only secret would have reached the change log

**What happened.** Q.12 put the events' outputs behind one shared password,
kept as a hash in a model the API never reads back (`API_WRITE_ONLY`).
Reviewing the diff before shipping showed that the change log is written
from a snapshot of every field, so each change of the password would have
logged its hash, and an invitation's token would have been logged in plain
had one ever changed. Separately, the first screenshots of the unlock form
showed a field 220 px tall with the button far below it: a flex basis set
on a field inside a form that is a column flex box. Then the first train
reported the branch as a conflict: another chat had taken the same
post-mortem and mistake numbers an hour earlier; the bot renumbered on top
of main and shipped again (the numbering race is PM-157's subject).

**Why the process let it.** Mistake 125 made secrets write-only in the API,
the one read path it looked at; the change log, a second read path, was not
in the rule or the review list. The form's layout had no test that measures
a field's height; only the picture showed it.

**Rule.** A secret field is a fingerprint in every log and snapshot, with a
test that reads the log after a change (mistake 134, and the review list
under rule 51). A field and its button in one row get `flex-direction: row`
on their own container; the screenshot is the check.

Here: docs/building_an_app.md mistake 134 and the review list
BKM: FullStackBKM mistake 156 (d313fb6)

---

## PM-157 · 2026-12-22 · the release train said "nothing to ship" over a conflict, then lost the request

**What happened.** crashtech asked for a push. Local main and origin had both
added a post-mortem as PM-154, so merging the shared tree conflicted in
docs/postmortems.md. The train aborted the merge, found no change left, and
reported "nothing to ship"; `ship --wait` printed `null`. Only reading the
train clone by hand showed the conflict. After the merge was resolved, the
next train shipped, and `--wait` printed `null` again.

**Why the process let it.** `_ride` checked "no changed files" before
"conflicts", so a merge that failed completely read as nothing new. And
`save()` kept the last 100 finished requests by list position, while a
waiting request is kept at the front: the moment it finished it was the
first one trimmed, so neither the waiter nor the board could read its status.
The tests covered a conflicting bot branch, never the shared tree, and never
a full history.

**Rule.** Mistake 133: a tool stopped by something says what stopped it,
never the quiet "nothing to do"; history is trimmed by time, never by list
position. Here: `_ride` returns `conflict` when nothing merged and something
conflicted; `save()` sorts finished requests by `ended`; tests
`test_a_conflict_in_the_shared_tree_is_called_a_conflict_not_nothing_to_ship`
and `test_a_finished_request_can_still_be_read_when_the_history_is_full`.
The duplicate number itself: the release-train entry became PM-156.

Here: docs/building_an_app.md mistake 133; scripts/train.py
BKM: FullStackBKM mistake 155 (d0c4a27)

---
## PM-156 · 2026-12-21 · the release train's task was gone for seven weeks

**What happened.** The scheduled task `release-train` disappeared on
2026-11-02 at about 18:07 (its last heartbeat). From then on trains ran
only when a chat or bot called `ship --run`, and no nightly full
regression ran at all. The watchdogs noticed: about 200 alert mails to
Avi ("train silent", "task missing", "no nightly"), twice a day, every
one unread; the board showed the same alerts to every chat. Found
2026-12-18 while answering Avi about the bots, restored 2026-12-21.

**Why the process let it.** Nothing restores a missing task; the
watchdogs only report. The report went to one channel, mail, which Avi
does not read for these, and repeating it changed nothing. Chats read
the board at the start of work (CLAUDE.md) and went on with their own
task. Who or what deleted the task is unknown: Task Scheduler's history
log is off on this PC, no chat transcript shows a delete, and the system
log shows no reboot or crash that evening.

**Rule.** Mistake 132: every scheduled job the site depends on keeps a
saved definition and the `pc-heal` watchdog registers a missing one
again; an alert repeated for a day without an answer is a failed
channel, and a chat that sees it on the board fixes or raises it first.

Here: docs/building_an_app.md mistake 132; docs/procedures/release_train.md "Staying alive"; CLAUDE.md (board alerts)
BKM: FullStackBKM mistake 154 (dd50bdf)

---
## PM-155 · 2026-12-21 · matazim: a new report counted students and "finished" differently from the screens beside it

**What happened.** Lital asked (C64) for a snapshot: how many students, how
many finished two הדרכות, how many one, by school. The bot built it in one run
(SPR-M.100) on מגמות's population, every `MemberProfile` in reach minus the
adults, and on certificates of any הדרכה. The next morning she wrote that the
numbers were wrong, both the students per school and the completions. The כל
בתי הספר page counts `Student` rows minus the rejected and the taken out, and
the path counts a הדרכה done by its lessons; a certificate waits for the
hand-in to the leader (REQ-M.179). So the new page disagreed with the screens
she already trusts, and read almost nobody as finished. The question the bot
asked back even named the wrong pair (Scratch and Tinkercad; the path's first
step is the two Scratch הדרכות).

**Why the process let it.** The sprint reused the nearest function (מגמות's
`population`) instead of asking which screen already answers "who is a
student" and "what is finished". Its tests pinned the numbers to its own
fixture, which agreed with itself; nothing compared the new page with the
schools page or the path. Screenshots cannot catch it: every number matched
the seed.

**Rule.** A report that counts something another screen already counts takes
that screen's definition, by calling the same function, and a test pins the
two numbers equal on the same data. "Finished" is the one the person sees on
their own path, not a side record that waits on a further step. When the user's
words are ambiguous, read the product's own plan (the year path) before asking.
Here: `snapshot` reads `visible_students` minus rejected and revoked and
`schools._school_of`; finished is every lesson done or the certificate;
`test_the_schools_add_up_and_match_the_schools_page` (SPR-M.101).

Here: docs/building_an_app.md mistake 131
BKM: FullStackBKM mistake 153 (7144510)

---
## PM-154 · 2026-12-21 · academia360: anyone signed in could read a hidden researcher through the talk-back forms

**What happened.** The daily security sweep found that academia360's
talk-back forms (comment, like, propose a correction on a fact) looked a
researcher up by slug with no check, although research has been hidden
since Q.4 and is the site owner's alone since Q.11. A signed-in person
(sign-up is open) could post to a researcher's slug, then read the
researcher's name and, for a correction, the title, areas or unit read from
the hidden row, on their own page /academia360/me/. The API also accepted a
comment or a like pointed at any researcher id, and /me/ then named it.

**Why the process let it.** Q.4 and Q.11 closed research where it is read:
`access.visible`, `can_see` and the researchers' own pages, search and
compare. The forms that take a researcher as their target are in another
file and never asked; the tests checked the pages, not every door that
looks the model up.

**Rule.** When a model's circle narrows, grep the model and every foreign
key to it; every lookup by slug or id and every row linking to it passes the
same check, with a test per door (mistake 130, rule 51). Here: `talk._target`
gives 404 unless `sees_research`, /me/ names no hidden researcher, and the
API refuses a non-admin row pointing at a research row
(`access.points_at_hidden_research`).

Here: docs/building_an_app.md mistake 130 and rule 51
BKM: FullStackBKM mistake 152 (173ee2b)

---

## PM-153 · 2026-12-20 · the product could not say whether anyone used it

**What happened.** Avi asked whether anybody uses מטצים: do children
sign up, sit the test, do the הדרכות. The staff screens show standing
(who is at which stage, who finished what), not time: nothing on the site
could say what happened this week against last week. The answer came
from Render's request logs, which keep seven days, by hand. Then he
asked for a real analytics view (SPR-M.99).

**Why the process let it.** The data model keeps a date on most rows
(joined, passed, completed, issued) and that felt like enough. One
moment had no row at all, the opening of a lesson, because babook's
progress row holds only its latest update; and no screen ever asked the
dated rows a question over time. "Is anyone using this" was never a
requirement, so nothing held it.

**Rule.** Every app records its own dated activity from the first sprint
(who, what kind, which object, when; never content), and has one staff
screen that reads the dated rows over time with a period and a
comparison (mistake 129). Logs are not the record: they expire, and the
bot could not open them on the day it mattered (C56).

Here: `docs/building_an_app.md` mistake 129; `matazim/analytics.py`,
`/matazim/staff/trends/`.
BKM: FullStackBKM lesson 151

## PM-152 · 2026-12-20 · academia360 bot: a train branch pushed with no new commit

**What happened.** The academia360 mail bot, shipping a new event kind the
program's lead asked for, ran `git commit -m @'...'@; git push ...` as one
PowerShell line. The message held double quotes around Hebrew words;
Windows PowerShell 5.1 passes such an argument to a native program split at
the quotes, so git took the rest as file names and refused the commit. The
`;` ran the push anyway, and the train branch went up pointing at main's
own tip. The bot saw `git log -1` still showing the old commit, committed
again from a message file (`git commit -F`), pushed again, checked the
branch tip with `git rev-parse`, and only then asked the train to ship.
Had it not looked, the train would have had nothing of the request to
ship, and the reply would have promised a change that was not there.

**Why the process let it.** STEP 5 said "commit, then push to a side
branch, then ship", with no check between the steps, and nothing in the
methodology said how to pass a multi-line message to git from PowerShell
5.1 or that `;` does not stop on a failure.

**Rule.** A multi-line commit message on Windows goes through a file
(`git commit -F msg.txt`), never an inline argument with quotes in it; a
push runs only after its commit succeeded (`if ($?)`, never `;`); and
before a branch is handed to the train its tip must be the new commit
(`git rev-parse origin/<branch>` equals `git rev-parse HEAD`, and differs
from `origin/main`) (mistake 128).

Here: docs/building_an_app.md mistake 128
BKM: FullStackBKM mistake 149 (55ed401)

---

## PM-151 · 2026-12-20 · academia360 bot: the test gate ran no tests and exited 0

**What happened.** The academia360 mail bot, building three event changes
the program's lead asked for, ran its STEP 4 command
`pytest tests/test_academia360_*.py -n 6` from PowerShell. PowerShell passes
the `*` to a native program as is, so pytest found no such file, printed
"no tests ran" and exited 0. The bot saw the empty result, re-ran the suite
from Bash (280 passed), and only then went on. The same run's screenshots
also caught that an online meeting read "מפגש מקוון · מקוון"; a dev server
left from the first round, still serving old templates, hid the fix once
(PM-2 already covers that: suspect the server before the code).

**Why the process let it.** Every gate was phrased as "must pass", and a
green exit code reads as a pass. Neither the bot's prompt nor this repo's
methodology said a passing run must show how many tests ran, or which shell
runs a command that carries a file pattern.

**Rule.** A test gate passes only on "N passed" with N above zero and no
"failed", never on the exit code alone; a command with a file pattern runs
from Bash on Windows, or the pattern is expanded first (mistake 127).

Here: docs/building_an_app.md mistake 127
BKM: FullStackBKM mistake 148 (ac427aa)

---

## PM-150 · 2026-12-20 · academia360: a comment's author could un-hide a comment the admin had hidden

**What happened.** The daily security sweep found that academia360's API
lets a signed-in person change their own public comment, including its
`hidden` flag. The admin hides a comment to moderate it; its author could
PATCH `hidden` back to false and the comment was public again, or post a
comment already hidden so that it skipped the moderation view. The
previous day's sweep (PM-149) had made hidden comments leave the public
read, but not the owner's write.

**Why the process let it.** The write policy is decided per row ("is this
your comment?"), and only two models had a list of fields another role
decides (CHAIR_ONLY_FIELDS). A moderation flag on a row its owner writes was
never asked about, and PM-149's fix looked at reading the flag, not at who
may set it.

**Rule.** On every model its owner may write, the fields someone else
decides are guarded by role on create and update (here ADMIN_ONLY_FIELDS),
with a test that writes each as the owner and is refused. A fix to the read
side of a flag checks the write side in the same change (mistake 126, rule
51).

Here: docs/building_an_app.md mistake 126 and rule 51
BKM: FullStackBKM mistake 147 (a18ba77)

---

## PM-149 · 2026-12-19 · academia360: a committee member could read an admin invitation's link from the API

**What happened.** The first daily security sweep found that academia360's
generic API serves every model with every field. An invitation's token is
the whole credential (whoever is signed in and opens the link gets the
role), and invitations are in the committee's circle, so any committee
member could list the open invitations, read an admin invitation's token
and make themselves admin. The same rule served comments the admin had
hidden to anyone. In matazim, the entrance task (open to anyone who signs
up) and the work hand-in took files of any size into the private disk.

**Why the process let it.** The API was built "every field, filtered by
circle", which decides which rows a person sees but never which fields of a
row are secret. No test asked a role to read a credential through the API,
and rule 51 checked secret compares but not secrets sitting in readable
fields. Upload size was on the sweep list, but no sprint that added an
upload ran it.

**Rule.** A field that is a credential (an invitation token, a reset code,
a key) is write-only in every API, for every role, and a test lists the
model as the lowest role that sees it and asserts the token is absent. A
row that is hidden is filtered out of the public read, not only out of the
page. Every upload has a size cap with a test (mistake 125).

Here: docs/building_an_app.md mistake 125 and rule 51
BKM: FullStackBKM mistake 146 (7a4555d)

---

## PM-148 · 2026-12-18 · the mail bots skipped gates the methodology requires

**What happened.** Avi asked whether the matazim and Academia 360 mail
bots run the full process. They did spec, sprint, tests and the release
train, but not a review of their own diff, a security check or a
post-mortem, and the matazim bot took no screenshots. Both build and
publish from outside mail with Avi's full authority. In the same check
the board showed no nightly full regression since 2026-11-02 (the
scheduled task is missing), so "the full suite runs nightly" was not
true either.

**Why the process let it.** The bot prompts were written once, from
the rules of that week, and nothing tied them to building_an_app.md as
it grew. A chat checks its work against the methodology; a prompt does
not unless it says so.

**Rule.** A bot that ships runs every gate a person would (mistake 124):
screenshots always, a review of its own diff before it commits, a daily
security sweep of what the bots changed (task bots-security-sweep,
04:30, skips days with no change), and a post-mortem only when it is
meaningful, with its general rule pushed to FullStackBKM from the bots'
own clone. Applied to ~/.claude/matazim-mail/run.md,
~/.claude/academia360-mail/run.md and ~/.claude/security-sweep/.

Here: docs/building_an_app.md mistake 124; the bots' run.md files
BKM: FullStackBKM mistake 145 (e47dc38)

---

## PM-147 · 2026-12-14 · the mail bots' Hebrew mails were left-aligned

**What happened.** The matazim and Academia 360 mail bots reply to Lital,
Naomi, Shira and Arnon in Hebrew, and mail Avi too, as plain text. Gmail
shows plain text left-aligned, so every mail they sent was hard to read.
Avi noticed after weeks of mails.

**Why the process let it.** The bot prompts said "plain Hebrew" and named
no format; the Gmail tool defaults to plain text; nobody read a bot mail
the way its recipients see it.

**Rule.** An unattended agent that mails people in a right-to-left
language sends htmlBody wrapped in dir="rtl" plus the plain body as a
fallback, with the exact HTML shape in its prompt, and one mail to the
owner checks it (mistake 123). Applied to both run.md files under
~/.claude/matazim-mail and ~/.claude/academia360-mail.

Here: docs/building_an_app.md mistake 123; the two bots' run.md
BKM: FullStackBKM mistake 144

---

## PM-146 · 2026-12-14 · crashtech: the data model was written for one event

**What happened.** Asked to prepare the next Technion CrashTech, I wrote
data model §10 and spec chapter 15 as "the Technion 2027 event". Avi
corrected it: the system needs to repeat events. Nothing linked one event
to the next, and each new one would start empty.

**Why the process let it.** The kickoff checks the model against the
request in front of it; nothing asked whether the thing being prepared
happens again.

**Rule.** When an app runs things that happen more than once, the data
model groups them into a series and says how the next one starts as a copy
of the last (mistake 122). Applied: data model §10.8, spec Rule 15.0,
backlog F-C.9.8.

Here: docs/building_an_app.md mistake 122; docs/crashtech/data_model.md §10.8
BKM: FullStackBKM mistake 143 (50cc5a7)

---

## PM-145 · 2026-12-13 · industry: a landing refreshed other cells by profession only

**What happened.** Task 162 read one table and wrote the kindergarten
teachers beside the stages it was asked. The row landed, but its cell
stayed as before: the code that refreshes the other cells a batch names
looked at profession subjects only, from the time every cell was a
profession. The step's review caught it, not a test.

**Why the process let it.** Cells by sector node came with the pilot, but
nobody listed the code that assumed a cell's subject is a profession.

**Rule.** When a key gains a new kind (a subject that can now be a node),
search every place that reads that key and test each one with the new
kind (mistake 121).

Here: docs/building_an_app.md mistake 121; industry/harvest.py cells_named; tests/test_industry_in1_23.py
BKM: FullStackBKM mistake 142 (ea4e37b)

## PM-144 · 2026-12-13 · industry: the agent could not read the bureau's PDFs, and a whole hid its missing parts

**What happened.** The pilot's teachers task (160) spent about 545k
tokens and landed the national totals only, from a news item and a
search snippet. Every stage came back "not found". The stages were in
table א of the bureau's own release, a PDF the agent had already
fetched: WebFetch returned it as raw bytes, the agent's Read cannot
render a PDF on the PC, and it had no other way to read it. The cell
then showed "confirmed" because the total was in, so nothing would ever
ask for the stages again.

**Why the process let it.** We gave the agent tools without testing them
on the format of its main source. A tool failure was reported as "the
data is not found". And the cell measured the whole only: the parts we
wanted were not cells, so their absence was invisible.

**Rule.** Before an agent harvests from a source, open one file of that
source with the agent's own tools; if a format cannot be read, give it a
narrow tool that can, and say in its prompt how to use it. "Could not
read" is a different answer from "not published". Everything the plan
needs, each part as well as the whole, is a cell of its own, so a gap
shows as a gap (mistake 120).

Here: docs/building_an_app.md mistake 120; industry/harvester/pdftext.py and runner.py; industry/harvest.py (whole_and_parts); docs/industry/pilot_education.md
BKM: FullStackBKM mistake 141 (22d6ec2)

## PM-143 · 2026-12-13 · industry: the pilot's first task asked for numbers no source publishes

**What happened.** Step 1 of the education pilot asked for workers,
pupils and teachers by ISIC class under education (8510, 8521 and so
on). The first task spent about 586k tokens to find, correctly, that the
bureau publishes education employment only as a whole, and landed one
number. The stages that matter in Israel (kindergarten, primary, lower
and upper secondary) are not ISIC classes either. The stop after the
first task caught it; the wave was held and redesigned before a second
task ran.

**Why the process let it.** The cells were designed from the
classification tree we hold, not from what the sources publish. Nobody
opened the source before asking it a question.

**Rule.** Before designing what an agent harvests, open the main source
and see at which breakdown it publishes; ask for that breakdown, and let
the agent add finer parts as nodes under a whole the source gives. A
hand-changed wave drops the cells it no longer asks (mistake 119).

Here: docs/building_an_app.md mistake 119; docs/industry/pilot_education.md (log); industry/harvest.py generate_cells
BKM: FullStackBKM mistake 140 (5b0cda1)

## PM-142 · 2026-12-13 · industry: running wide before one domain was right

**What happened.** The harvest ran over the whole economy for three days
and reached a demand model for 20 of 21 sectors. When Avi asked to stop
and take one domain (education) from top to bottom, a first look found
the numbers could not answer the domain's real question: demand sat at
the broad occupation groups ("professionals in education"), supply at the
detailed ones (primary, secondary teachers), and nothing checked that
the parts add up to the whole. The engine's double-count check compared
identical professions only, so a broad group in a sector model and a
detailed one in a model under it, the same people, would not be caught.

**Why the process let it.** Each stage was built and tested wide (all
professions, all sectors) on invented data, and progress was measured by
coverage. No single domain was taken to the end and read by a person who
knows it, so questions like "how many teachers do we need" and "do the
parts close" were never asked of the real numbers.

**Rule.** A data pipeline is proven on one domain first, end to end,
before it runs wide: the domain's questions are answered from real data,
the parts are checked to add up to the whole, and a person who knows the
domain reads the result; it stops after every step for a review and a
correction of the agents' instructions. An overlap check between two
levels of a tree compares along the tree, not equal ids (mistake 118).

Here: docs/building_an_app.md mistake 118; docs/industry/pilot_education.md; industry/compute.py (IN-1.22)
BKM: FullStackBKM mistake 139 (e4c8a14)

## PM-141 · 2026-12-11 · industry: two days of harvest, and no number reached a page

**What happened.** Avi asked whether the harvest board should show final
numbers. It had none to show: 480 accepted findings, and no supply stock,
no demand model, no computation run, so every result page was empty. The
harvest was built and tuned (tasks, budgets, landing, the daily review),
but nothing turned a finding into an input of the computation, and the
plan had no wave that would ever produce demand. Built the same day: the
findings become stocks by the machine, a daily close runs the computation,
the board shows what is known, and a standing wave drafts demand models.
Writing its test also found an older bug: one open task with no cells put
a NULL into a `NOT IN` list and would have frozen every cell.

**Why the process let it.** Each stage was tested and reviewed on its own
(the agent, the landing, the board, the review), and "is the pipeline
working" was judged by its own counters (findings landed, cells filled).
Nobody followed one finding to the screen the user reads. The daily
review judged the harvest's quality, not whether its output arrived.

**Rule.** A pipeline is done when its output reaches the page its user
reads: after the first real run, follow one item from the source to that
page, and make the daily review check the end result, not only the
stage's counters (mistake 117). Exclude NULLs from any subquery used with
`NOT IN`.

Here: docs/building_an_app.md mistake 117; industry/harvester/review_CLAUDE.md (the results step); docs/industry/data_model.md section 24
BKM: FullStackBKM mistake 138 (26adda8)

## PM-140 · 2026-12-11 · industry: a field that was always empty starts to fill

**What happened.** Regional gaps needed the region on demand results, a
field the computation had always left empty. Setting it on the existing
rows would have silently dropped that demand from every national page,
because those pages read "region is empty" to mean "national". Caught
while reading the readers before writing, so it never shipped: regional
rows are written as extra copies and every reader filters on region.

**Why the process let it nearly happen.** Nothing says that an always-empty
field is an unwritten contract: every query written while it was empty
treats empty as a meaning, not as missing data.

**Rule.** Before filling a field that has always been empty, list every
reader of the model and see what each assumes about it; prefer new rows or
a new value over changing what existing rows mean (mistake 116).

Here: docs/building_an_app.md mistake 116; docs/industry/data_model.md section 23
BKM: FullStackBKM mistake 137 (9167d70)

## PM-139 · 2026-12-11 · industry IN-14: a model built past its approved design

**What happened.** The plan builder shipped with a Plan model of its own (a
basket of links to programs and recommendations). The approved data model
already defined Plan and PlanAction in section 8: actions of seven kinds
with level, region, status and cost. Found an hour later while planning the
next sprints; rebuilt on section 8 the same day (one migration; no real
plans existed yet).

**Why the process let it.** The sprint started from the spec's one line
("assembling a plan and computing the gap with and without it") and from
the code that existed, not from the data model document; the backlog row
did not point to section 8.

**Rule.** Before adding a model, search the app's data model document for
its name and build what it says; a backlog row names the data model
section it builds (mistake 115).

Here: docs/building_an_app.md mistake 115; docs/industry/data_model.md section 22
BKM: FullStackBKM mistake 136 (e0b4032)

## PM-138 · 2026-12-11 · Files were landing on the 1 GB disk the database lives on

**What happened.** A SQLite health check (the database is 80 MB, healthy,
growing 10 to 18 MB a week) found that most apps save uploads on the Render
disk: `media/` and seven private folders. Only Books and academia360 had a
bucket, and ustrip used Drive. Avi's intent was always that files live in
Google storage, not on the server.

**Why the process let it.** The methodology said nothing about where files
go, so every app took Django's default, `MEDIA_ROOT`, and each new app added
its own private folder on the same disk.

**Rule.** Core Rule 7: files and media go to the one shared GCS bucket under
the app's own prefix, private with signed links; the disk is a dev fallback
only. Older apps stay where they are unless the disk gets tight.

Here: `docs/building_an_app.md` (Rule 7), `.claude/skills/building-an-app/SKILL.md`
BKM: FullStackBKM 9c73ffa

## PM-137 · 2026-12-11 · industry harvest: the first night filled 1% at full price

**What happened.** The first night (23:00 to 09:00) landed 24 numbers, all
well sourced and read twice, for 8 of 130 professions. Two tasks of 5 cells
each cost about 1.5M tokens apiece, mostly finding the same three CBS
tables and reading 5 rows of 130. A third task was cut by Claude's 5-hour
limit and its work was lost; the message named the reset ("resets 2:50am")
but the runner did not read it and waited an unknown hour. From 01:15 the
harvester sat idle for eight hours: its own night cap (6M) had 0.84M left
and a task was estimated at 1.5M. Cells a task did not find (the army
groups) stayed open in a mixed batch and were researched three times. Every
task also searched for 2025, which the CBS publishes only in 2027.

**Why the process let it.** The budgets were starting guesses, never
measured; tasks were sized by cell, not by what one source answers; the
runner was tested on a made-up limit message, not the real one; and "not
found" was handled for a whole batch only.

**Rule.** A research task is sized by its source: one table, every subject
it covers. A stopped run lands what it saved. A real limit message is a
test fixture. The night uses what the plan allows; the harvester's own caps
protect the day, not the night. Fixed: 40 cells a night task (10 by day),
the agent saves batch.json after every table and skips unpublished years,
a not-found row closes its own cell, the reset clock is read, a smaller
task runs when less room is left, Opus is named explicitly, and the budgets
follow Avi's split (night uncapped, day 300k an hour and 3M a day beside
him). Next: a year-over-year jump of more than 40 percent goes to review.
The same morning showed three more: the PC's default model was Fable and
the runs named none (every run now names Opus); the scheduler killed runs at
45 minutes while a task may now take 60 (raised to 75); and a board test
that read the old weekly share was not in the files run before the train
(run every test file that names a changed constant). Avi's two standing
asks from it: keep a buffer of the plan's week for him (the harvester stops
at 70 percent, IN-1.15) and review every day's harvest against the app's
purpose (IN-1.16).

Here: docs/building_an_app.md mistake 114; industry/harvester/agent_CLAUDE.md; tests/test_industry_in1_8.py
BKM: FullStackBKM mistake 135 (0393bcb)

## PM-136 · 2026-12-10 · industry harvest: the first real task was thrown away

**What happened.** Before calling the harvester ready, one real task was run
on production. The agent did good work (four sources read, an honest "the
army does not publish this") and wrote "not found" on each row; the landing
gate accepted "not found" only on the whole batch, so it rejected every row
as "not a number". The same run cost about 890 thousand tokens for one cell,
because tasks were grouped by subject while the queue is ordered by metric,
so each task held one cell. Fixed: a row's "not found" is an honest gap
(all rows not found = a not-found batch); a task takes one metric across
several professions; the question names every subject; the agent's guide
says to look for one table that answers them all. Re-landing that batch showed a third gap: nothing refreshed a cell after its answer landed, so the same cells stayed first in the queue; the land door now refreshes the task's cells.

**Why the process let it.** The agent's guide and the landing gate were
tested apart: the tests fed the gate batches written by hand, never a batch
written by the agent from its guide, and the picker was tested on a list
ordered unlike the real queue. No real task had run end to end.

**Rule.** A pipeline whose producer is an agent is ready only after one real
task ran through it on production, and its output is kept as a test fixture
for the gate (mistake 113).

Here: docs/building_an_app.md mistake 113; tests/test_industry_in1_6.py, tests/test_industry_in1_8.py
BKM: FullStackBKM mistake 134 (5af866a)

## PM-135 · 2026-12-10 · industry IN-7.1: AI skill needs summed over the years

**What happened.** The AI dashboard (live since IN-7.1) counted people per
AI skill level by adding every `AiSkillNeed` row up to the chosen year, so
a profession researched for 2028 and 2030 counted twice. Found while
building IN-7.2, after the same mistake had been avoided by hand on the
institution page an hour earlier. Fixed: one need per profession and level,
the year closest to the chosen one; a test with two years for one
profession.

**Why the process let it.** The IN-7.1 fixture had one year per profession,
so the sum and the right answer agreed.

**Rule.** Rows that carry a year are reduced to one year per subject before
they are added up, and the test gives one subject two years (mistake 112).

Here: docs/building_an_app.md mistake 112; tests/test_industry_in7_2.py
BKM: FullStackBKM mistake 133 (c335f04)

## PM-134 · 2026-12-10 · industry IN-11.1: an import whose data the computation skipped

**What happened.** The Academia360 pull maps each study program to its
study field, with no profession. The computation read only mappings that
name a profession, so the pull would have landed hundreds of rows and
changed no supply number. Caught while writing the institution page,
before shipping; the computation now spreads a field-level mapping over
the field-to-occupation matrix, and a test drives it from the pull's own
output. The same sprint: a PDF test failed on mixed Hebrew and numbers
because the text reader orders them its own way (now checked per word),
and a fixture's source was private by the model's default.

**Why the process let it.** The sprint's tests checked the import's rows,
not whether the consumer of those rows moved.

**Rule.** Data added for an existing calculation is done only when a test
shows the import's own output changing the calculation's result (mistake
111).

Here: docs/building_an_app.md mistake 111; tests/test_industry_in5_1.py
BKM: FullStackBKM mistake 132 (7e51dbb)

## PM-133 · 2026-12-10 · industry milestone 1: asked Avi for what the other apps already showed

**What happened.** To switch on the harvest I asked Avi to generate an
agent token, set it on Render and approve the PC install. Avi: "I don't
understand what token you need. Just do it like you do it in every other
app." academia360 and breakout had already set their agent tokens through
the Render API from this PC. In the same turn the spec still planned a
model call inside the site, against his rule that every agent runs as
Claude Code on his PC.

**Why the process let it.** The kickoff and milestone steps say what to
build, not to look first at how a sibling app already did the same setup
step; an unfamiliar step became a question to Avi.

**Rule.** Before asking Avi about a setup step (a token, an env var, a
scheduled task, a deploy), find a sibling app that did it and do it the
same way; ask only for a real decision (methodology mistake 110). The
spec now says the site calls no model; classifying, AI-effect drafts and
answers are tasks for the PC.

Here: docs/building_an_app.md mistake 110; docs/industry/spec.md 3.3
BKM: FullStackBKM mistake 131 (8b75c39)

## PM-132 · 2026-12-10 · industry IN-1.8 and IN-1.9: a parser trusted only against fakes

**What happened.** The harvester's runner parses a headless Claude Code
result (turn limit, usage limit, failure). Its tests used fakes written
from memory of that format. Before committing, one tiny real call checked
the fields; they matched, so nothing broke, but the check was luck of
habit, not a step. In the same sprint the supervisor first counted the
hourly cap as the room a task may use, which would have kept every day task
waiting; reasoning caught it, not a test.

**Why the process let it.** Nothing in the sprint flow asks to see a
foreign program's real output before code depends on it.

**Rule.** One cheap real call per outcome the code branches on, the fakes
made to match, the prompt on stdin (methodology mistake 109). The hourly
cap is now a gate and the room is the window and the week, with a test
that a 200k task fits the day.

Here: docs/building_an_app.md mistake 109; industry/harvester/runner.py
BKM: FullStackBKM mistake 130

## PM-131 · 2026-12-09 · Academia360: the person search was live and the admin could not find it

**What happened.** Avi opened the app's ניהול page to make two people
admins and saw no way to search users. The search (C.7) had been live since
2026-11-30, on the people page one click inside.

**Why the process let it.** The sprint tested the search on its own page
and the screen contract measured every page, but nothing asked where the
admin arrives and whether the task starts there.

**Rule.** The first control of each admin task sits on the page the admin
lands on, above the summaries, with a test (methodology mistake 108).
Fixed in Q: the search box at the top of ניהול.

Here: docs/building_an_app.md mistake 108; tests/test_academia360_q.py
BKM: FullStackBKM mistake 129

## PM-130 · 2026-12-06 · breakout frozen as a draft: nothing new

**What happened.** Avi decided to make the escape rooms directly on GitHub
(the separate escape-rooms repo) and asked to freeze the breakout app
without touching the site: what is live stays live, B.6.6 and B.6.7 stay
committed and unshipped, nothing is exported, nothing is removed.

**Why the process let it.** Not a failure. A product direction changed
after the chat-writing sprints had shown how much work the assistant still
needed to do real pages well.

**Rule.** Nothing new: the freeze is recorded where every chat reads first
(the backlog header, the dashboard, memory), so no chat continues, ships
or points to the app without his word.

Here: docs/breakout/backlog.md (the frozen-draft note)
BKM: deferred - a freeze of one product, no general lesson

## PM-129 · 2026-12-04 · breakout B.6.7: the assistant read fields, the teacher read pages, and a review found nothing

**What happened.** Avi said the writing assistant "is not smart and
responsive enough". His 27-turn conversation, read through the window,
and the pages it produced, rendered from the production rows, showed four
things the assistant never saw: station names that printed "תחנה 1:
תחנה 1:", diagrams made of arrows and brackets that the right-to-left
print turns around and collapses, the group's working grid written as
sentences ("שורה 1: עמודה 1 = 1; ..."), and figures a page away from the
words they explain. Asked "go over the products, I think there are
errors", it audited its own earlier sentences, listed four observations
and proposed nothing; asked "the instructions are not well explained", it
asked which station. A proposal sat pending for four days unmentioned.

**Why the process let it.** The model read the database fields and the
teacher read PDF pages; nothing showed the model what it had produced, so
it could say "check that the diagrams stay aligned" in good faith. The
honesty rules of B.6.3 stopped new text diagrams but said nothing about
the old ones. The prompt treated figures as decoration, never said that
working material must be drawn, and had no rule for what a review turn
must end with. Our own reading of the transcript (B.6.4) looked at the
words and not at the print until this sprint rendered it.

**Rule.** An AI that changes things sees its output the way the user
does: the real pages go into every turn as pictures, with deterministic
facts about them in its language, and the same checks run before a build
is saved. A vague complaint ("check this", "something is wrong") is
answered by auditing the product and ending with a proposal; an answer
without changes while problems are known is sent back once. When we
read a real session, we render what the user printed, not only the
transcript.

- Here: `docs/building_an_app.md` (mistakes 106, 107), `docs/breakout/spec.md` (ch. 14, B.6.7), `breakout/lint.py`, `breakout/ai.py`.
- BKM: c637f49 (mistakes 118, 119)

---

## PM-128 · 2026-11-30 · A site-wide questionnaire met every new user of every app; sign-in doors were not Google-first

**What happened.** Avi watched a friend sign up to BKM with Google and get
sent into the main site's questionnaire (a basics form, then an AI welcome
chat), which has nothing to do with BKM. It sat in a middleware, so it
caught new users of every app. He asked to remove it and to make every
sign-in and sign-up page lead with Google. The sweep found about half the
apps still showing the password form first, and the main site's join page
posting fields the signup view does not read, so its email signup could
never succeed.

**Why the process let it.** The questionnaire was built when babook was one
site, and stayed as a global hook when the apps came. Nobody walked a new
user's road from an app's own door (mistake 40 is about walking it from the
link). Google-first was decided per app as each was built, never written as
a rule, so older doors kept the old order.

**Rule.** Every door leads with one big Google button; the password is folded
below it, with a test per page that holds the order. After signing up a
person lands where they were going: no questionnaire, in any app. A global
hook that changes where a person lands is checked from every app's door.

- Here: `docs/building_an_app.md` (Auth section), `docs/main_spec.md` (5.5 retired, REQ-7.2.8), `tests/test_spr_5_4.py`.
- BKM: 71c5e6c

---

## PM-125 · 2026-11-28 · Academia360: two shell changes broke the screens test, and nobody ran it

**What happened.** The Google-first door tucked the password behind a
link, and the sticky menu wrapped the pilot line in a box. Both shipped
with only the feature's own tests run. The app's browser test of every
screen signs in by typing the password and checks that the pilot line
comes first, so it failed on both; it was found a sprint later.

**Why the process let it.** "Run your app's tests" was read as "run the
tests near the change". The screens test is slow, so it was skipped, but
it is the one test that walks the shared shell (base template, door).

**Rule.** A change to anything every page shares (the base template, the
menu, the sign-in door, the shared CSS) runs the app's browser test of
every screen before it is committed, however slow it is.

- Here: `docs/building_an_app.md` (mistake 103; first numbered 101, which another chat took too), `tests/test_academia360_screens.py`.
- BKM: 4efec29

---

## PM-127 · 2026-11-30 · Academia360 C.7 stopped another app's train: a class with no rule

**What happened.** The admin's search marks a waiting request with
`a360-status a360-status-open`. The other statuses have a rule; `open`
had none. The app's test that every class used in a template is defined
caught it, but in the next train (T1129-190500, a breakout train), which
failed on it, because the C.7 commit was already ready to ship.

**Why the process let it.** Before committing, C.7 ran its own tests, the
people tests and the screens test, but not the app's class contract
test, which lives in the foundation sprint's file (a1).

**Rule.** A template or CSS change runs the app's whole-app checks (the
class contract and the screens test) before it is committed, because the
commit is ready to ship and any train carries it.

- Here: `docs/building_an_app.md` (mistake 105), `static/academia360/a360.css`.
- BKM: 381e3e1 (mistake 117)

---

## PM-126 · 2026-11-29 · Academia360 C.7: two class names already taken, found only by the screenshot

**What happened.** The admin's new person search gave its rows the
classes `a360-person` and `a360-found`. Both already existed in the
stylesheet for other things (the researcher card, a search hit). The
researcher card rule came later in the file and won, so the search
result, and the committee list that had used the same class since C.4,
were drawn as a centred card with a form spilling past its edge on the
phone. The tests passed; the desktop and phone screenshots showed it.

**Why the process let it.** Nothing checks that a class name is new.
The tests read the HTML, not how it is drawn.

**Rule.** Grep the stylesheet before naming a class; reuse only on
purpose, else a new name or a rule scoped to the screen. Every new
screen is looked at in a screenshot at both widths before it is called
done.

- Here: `docs/building_an_app.md` (mistake 104), `static/academia360/a360.css` (the room's rows scoped).
- BKM: c35881b (mistake 116)

---

## PM-125 · 2026-11-29 · breakout B.6.3: the figures existed, and the teacher still could not see them (read through the window)

**What happened.** The first transcript read through the agent's window
(B.6.4) showed the morning after B.6.3 went live: Avi asked for
illustrations, the assistant proposed four real figures, he applied
them, and said "I don't see it". The assistant answered with facts this
time (they are saved, they print under the task), and both were right:
the figures were drawn in the PDFs only, while the page the idea card
links to first shows each station's words as HTML. He then asked for
bits as black and white squares; the grid drew digits, so the assistant
said it could not, and offered digits with highlights.

**Why the process let it.** B.6.3 added a new kind of content and
rendered it in one place (the kit), without asking where else the
station's words are shown. The figure's picture existed only as paper.
And the figure library was designed from the model's point of view
("what can it fill") rather than from the classroom's ("what does the
picture of parity look like": black and white squares).

**Rule.** A new kind of content is shown everywhere the content around it
is shown, from the first sprint: list the screens that show the parent
(here: the challenge page, the editor, the prints, the chat's own
proposal) and put the new thing on each, as a picture when it is a
picture. And the reading habit worked: the window found both gaps in
one transcript within an hour of shipping; keep reading every real
session.

**Also this sprint.** Inserting the new picture view above `printable_file`
with the edit anchored on its `def` line moved that view's
`@access.signed_in` onto the new function: the file download opened to
anonymous visitors. The app's own earlier tests (B.3, B.4, B.5: "a
stranger is sent to the door") caught it in the full run before the
train, as they should. Rule: insert new code above a decorated function
by anchoring on the decorator, never on the `def`, and read the diff for
a decorator that moved (mistake 102).

- Here: `docs/building_an_app.md` (mistakes 101, 102), `docs/breakout/spec.md`
  (4, 14), `breakout/sheets/figures.py` (`render_png`, `fill_ones`),
  `tests/test_breakout_b65.py`.
- BKM: 70eba08 (mistake 114), 0de640d (mistake 115)

---

## PM-124 · 2026-11-28 · breakout B.6.3: the symbols font passed the app's tests and failed on the train (a shared registry)

**What happened.** The new symbols font was registered inside the same
`if "Heebo" not in registered fonts` block as Heebo. Every breakout test
was green. The train runs the whole site's suite in one process, where
exo and academia360 register "Heebo" themselves; they ran first, the
block never ran, and six figure tests failed with `KeyError: 'Symbols'`
(T1128-190926). Fixed in e560ff5: each font registers on its own, with
a test that puts Heebo in the registry first.

**Why the process let it.** ReportLab's font registry is one per
process, so the code's correctness depended on who else had run before
it, and the sprint's tests only ever ran breakout alone. Nothing asked
"who else writes here?" when touching a global.

**Rule.** Code that writes to a process-wide registry (fonts, signal
handlers, codecs, module-level caches) registers each item on its own,
never behind "if the first one is missing", and gets a test that fills
the registry the way a neighbour would before calling it. When a sprint
touches such a global, say so in the report and run the neighbours' tests
(here: the other PDF apps) before the train does.

- Here: `docs/building_an_app.md` (mistake 100), `breakout/sheets/toolkit.py`
  (`register_fonts`), `tests/test_breakout_b63.py`.
- BKM: 7f6af0f

---

## PM-123 · 2026-11-28 · breakout B.6: the AI said "done" to a request it could not do, and the print could not show what it wrote (Avi's first real session)

**What happened.** Avi's first real writing session after B.6 went live.
He asked for graphic examples on the theory cards. The chat can change
only text, so the model wrote "diagrams" out of arrows and box characters
(←, ──>, │), put them in the puzzle texts and called it done. The print
font (Heebo) has none of those glyphs, so the applied change printed as
blank lines; to Avi the prints had not changed. He said so; the model
invented a cause ("no changes were attached last time", false: the
proposal shows applied), and re-proposed the same text. Also: it asked
"how much time" five turns in a row while he did not answer, and each
proposal pasted the full text of four stations, unreadable on a phone.

**Why the process let it.** Three gaps. The prompt never told the model
what it can and cannot change, so it filled a request it could not meet
with a substitute and presented it as the thing. The model had no record
of what happened to its last proposal, so "I don't see it" was answered
with a guess. And nothing checked that what the model writes can be shown
by the renderer it lands in: the kit's tests checked words, never glyphs,
so a change that printed as nothing passed every test. B.6 was measured
on one session that happened to ask for nothing outside the model's
powers (PM-120), which is not the same as a session that does.

**Rule.** (1) An AI that changes things is told, in its prompt, exactly
what it can change and that nothing else exists; a request outside that
gets a plain refusal plus the nearest thing it can do, never a substitute
handed over as the thing asked for. (2) Every turn carries the state of
the model's last action (applied, waiting, declined, and what it was), so
"it didn't happen" is answered from facts. (3) Text that lands in another
renderer (a PDF font, a terminal, a label printer) is checked against what
that renderer can show: a font-coverage check in code, a test that
renders arrows and reads the font back, and the medium's warning for what
remains. (4) A question not answered is not asked again. (5) The first
real session of a new AI feature is read turn by turn, as this one was,
looking for the request it could not meet.

- Here: `docs/building_an_app.md` (mistakes 98, 99), `docs/breakout/spec.md`
  (4, 14), `breakout/sheets/toolkit.py` (`runs`, `unprintable`),
  `breakout/sheets/figures.py`, `breakout/ai.py` (`EDIT_SYSTEM`,
  `last_proposal`), `tests/test_breakout_b63.py`.
- BKM: 5f2d113

---

## PM-122 · 2026-11-28 · breakout B.6.2 (the machine library): a guard for a rare case was tested where the case never happened (sprint end)

**What happened.** The cards machine prints its cards shuffled and has a
guard: if the shuffle comes out in the right order, it moves the cards.
Breaking each rule on purpose before calling the tests done, removing
that guard left every test green. The test shuffled one fixed seed per
card count, and none of them happened to come out in order, so the guard
was never used. The new test runs 200 seeds of three cards (in order one
time in six), and fails without the guard. Also this sprint: an edit
script passed through a shell heredoc turned a `\n` inside a string into
a real line break in a test file (mistake 75, again); it was seen at once
in the diff and fixed with the editor.

**Why the process let it.** The perturbation step (mistakes 4 and 5)
caught it, which is what it is for. The test itself was written from the
rule ("never in order") without asking how often the case the guard
handles actually happens in the inputs the test uses.

**Rule.** A guard for a rare case (a random result that must not happen,
a collision, an empty pick) is tested with inputs where the case does
happen: enough seeds that it happens many times over, or an input built
to force it. Then remove the guard once and watch the test fail.

- Here: `docs/building_an_app.md` (mistake 97), `tests/test_breakout_b62.py`.
- BKM: 9fd954b

---

## PM-121 · 2026-11-28 · Academia360 I.3: formal sources for who works where (sprint end)

**What happened.** Avi asked for a formal source behind the researchers.
The universities' official research portals block automated page reads,
but each offers a standard harvesting interface (OAI-PMH) that returns
its official person roster. ORCID's public API gives a person's
employments with years. Matching the numbers by exact ORCID showed that
two earlier name matches had taken another person's profile.

**Why the process let it.** The recheck matched external records by name,
and treated a staff page an agent once opened as proof forever.

**Rule.** (a) Before scraping a site, look for the machine interface it
publishes for harvesting (OAI-PMH, a public API) and use that. (b) A
partial official list proves presence, never absence: it confirms, it does
not hide. (c) Records about a person are matched by a registry id (ORCID)
when one exists, and the page says which source confirmed the fact and
when.

- Here: `docs/building_an_app.md` (mistake 96), `academia360/affiliation.py`,
  `tests/test_academia360_i3.py`, `docs/academia360/backlog.md` (I.3).
- BKM: 7067917

---

## PM-120 · 2026-11-28 · Academia360: five duplicate researchers reached production with the I.2 recheck

**What happened.** Right after the recheck went live, while applying Avi's
held decisions, five people turned out to appear twice on the public
site. Two were empty rows holding only a prize: the agent added the prize
under the person's correct name, the stored name was still misspelt (the
name fix itself was held), so the name match failed and the loader made a
new person. Three came from the central OpenAlex pass, where OpenAlex
spells the name differently from the staff page (Dimitri / Dmitry, Fried /
Frid), so it made a second row with the same numbers and papers.

**Why the process let it.** The loader treated "no match by name" as "a
new person", even for an entry with nothing but a prize or numbers. The
review after landing counted researchers and checked pages, but never
looked for the same person twice within an institution. The OpenAlex id
already stored on the real row was not used to match.

**Rule.** (a) A loader matches a person by a stable id first (here the
OpenAlex author id on a stored link), then by name. (b) An entry that only
attaches something (a prize, metrics) to a person never creates that
person; it is reported as unmatched. (c) After any load that adds people,
list rows with no description and same-id pairs per institution before
publishing.

- Here: `docs/building_an_app.md` (mistake 95), `academia360/research_load.py`,
  `tests/test_academia360_i2.py`.
- BKM: 2eb95be

---

## PM-119 · 2026-11-28 · breakout B.6 (writing a challenge with AI): a caller's copy went stale after a step that saved through its own

**What happened.** The build step loads the conversation fresh, writes
the draft and marks the conversation built, all on its own copy. The
screen world that called it kept its older copy, so its next message was
sent as plain chat instead of a change request. The screenshot showed a
built conversation with no proposal on it. The views were not affected,
because each request loads the conversation again, but any later caller
holding the object would have been.

**Why the process let it.** The unit tests went through the views, which
always load fresh rows, so they never held a copy across the step. Only
a caller that held one object across two calls could see the problem,
and the first such caller was the screen world. The screenshot caught
it because it was read against what the screen should show.

**Rule.** A function that saves through a copy it loaded itself either
refreshes the caller's object before it returns, or takes only an id and
returns the fresh object. A test that holds the object across two calls
is the test for it. A screenshot is read against what that state should
show, not only checked for breakage.

- Here: `docs/building_an_app.md` (mistake 94), `breakout/ai.py`
  (`_answer` refreshes the idea after an inline turn).
- BKM: FullStackBKM (mistake 106)

---

## PM-118 · 2026-11-28 · Academia360: most of the reference import was invented, found only when Avi asked for a recheck

**What happened.** Avi asked to recheck every institution. Agents compared
each stored row with public sources and found that most of what the
October reference import brought was not true: researchers who do not
exist, chapter headings and projects stored as people, academic ranks
stored as faculties, invented prizes, papers, datasets, partners and
grants, real people given the wrong field, wrong founding years and
rankings, and h-index numbers that were rounded guesses. It had been on
the public site for weeks, each row with a source line that looked
trustworthy.

**Why the process let it.** The reference was treated as a source. It was
itself written with an AI, so "from the reference" only said where the text
came from, never that a fact was checked. The import's tests checked shape
(kinds, links, years), not truth. The first research pass (I.1) required a
URL per fact for the new institutions, but nobody applied the same bar to
the rows already there.

**Rule.** (a) Knowledge imported from any document that is not itself a
primary source, above all one an AI helped write, is unverified until each
fact is checked against a page that states it; before a public page shows
it, it is either checked or marked as unchecked. (b) A recheck pass reads
what is stored row by row and returns corrections by id with the quoted
current value, removals and additions; the applier changes a field only
while it still holds the quoted value, hides before it deletes, and logs
every change. (c) Numbers about people (h-index, citations) come from the
one database that states them, fetched centrally, never from prose.

- Here: `docs/building_an_app.md` (mistake 93), `academia360/research_recheck.py`,
  `tests/test_academia360_i2.py`, `docs/academia360/backlog.md` (I.2).
- BKM: f45fc1d

---

## PM-117 · 2026-11-28 · Academia360: raw markdown on the institution pages and a blocked map, both found by Avi on the live site

**What happened.** Avi saw `**` and list dashes inside section text on the
live institution pages, and the map showing OpenStreetMap's "Access
blocked" tiles. ProfileSection.body is documented as markdown and the
research pass wrote markdown, but the template showed it through
`|linebreaks`. The site's referrer policy (same-origin) sends no Referer to
other sites, and OSM now refuses tile requests without one.

**Why the process let it.** The field's contract ("Markdown; sanitized
before it is shown") lived in the model's help text and nobody checked the
template against it; the first import's text had no markdown, so it looked
right until rows with markdown arrived. The screenshots were read for
layout, not for stray markup. The map was never looked at after the last
deploys; tiles are a third party whose policy changes without notice.

**Rule.** (a) A text field declared as markdown is rendered by the app's one
markdown renderer wherever it is shown, and a test puts markdown in it and
asserts no raw markup reaches the page. (b) Reading a screenshot includes
reading the text for raw markup (`**`, `- `, `#`). (c) A page that loads a
third party (tiles, fonts, embeds) is opened on the live site after a
deploy, and the request carries what that party's usage policy asks for
(here a Referer).

- Here: `docs/building_an_app.md` (mistake 92), `academia360/templatetags/a360.py`,
  `static/academia360/a360.js`, `tests/test_academia360_i1.py`.
- BKM: eb30aa1 (mistake 104)

---

## PM-116 · 2026-11-27 · Academia360 coverage list: eight counts on one join, fast on thin data, a 502 once the data was rich

**What happened.** After the research rows were replicated, the admin's
coverage list (page and API) timed out in production with a 502. The query
annotated eight related Counts on one queryset; each join multiplies the
rows, so 16 researchers x 57 publications x 45 distinctions x 14 timeline
rows ... became millions of rows. It took 42 s in dev on the same data and
0.03 s after the fix.

**Why the process let it.** The tests and the screen contract ran on a few
rows per institution, where the product of joins is small. Nobody timed the
admin screen after the bulk landing, only the public pages.

**Rule.** Never put more than one Count over different to-many relations on
one queryset; count each relation in its own grouped query and merge in
Python. A list that summarises related tables gets a query-count test, and
after any bulk landing the builder times every screen that aggregates the
new rows, not only the pages that show them.

- Here: `docs/building_an_app.md` (mistake 91), `academia360/coverage.py`,
  `tests/test_academia360_p5.py`.
- BKM: ade9240 (mistake 103)

---

## PM-115 · 2026-11-27 · Academia360 I.1: a bulk landing of researched people broke a page address, and research agents guessed where they should have stopped

**What happened.** Avi asked to fill the 12 empty institutions by public
research, rich and correct. Twelve research agents wrote one sourced JSON
file each; a loader landed 1,616 rows in dev. Rendering every new page
afterwards found a 500: one professor is listed at two colleges, and the
researcher page resolves by slug alone while slugs were unique only per
institution. The review of the files also found an agent's own count of
names in a directory stored as a faculty headcount, a year given to an
undated number, timeline years inferred from page dates, a vague prize line
and a ranking that matches no known table. And the agents shared one free
API's daily budget, so the later ones ran dry.

**Why the process let it.** The uniqueness rule (`unique_together`
institution + slug) was written for the table, not for the URL that reads
it; no test made two people with the same name at two places. The research
brief said "no URL, no fact" but an agent under pressure to be rich fills a
field with something near a fact; nothing checked the files before landing
except the loader's type checks. Parallel agents were planned as
independent, but they share the machine's network quota.

**Rule.** (a) The field a URL resolves by is unique over the URL's whole
scope, enforced where rows are created, and after any bulk landing the
builder renders every new row's page. (b) Agent research lands only after a
review pass that reads every number, year and prize against its source line
and drops what was counted, inferred or vague; the loader fills only empty
fields, so a dropped value stays a visible gap. (c) Plan shared quotas
before fanning out: a free API is one budget for all agents on one network,
so give one agent the API job or schedule a backfill after the reset.

- Here: `docs/building_an_app.md` (mistake 90), `academia360/research_load.py`,
  `academia360/reread.py`, `tests/test_academia360_i1.py`.
- BKM: dbe5d21 (mistake 102)

---

## PM-114 · 2026-11-27 · breakout B.5.1: the teachers' door opened with one level, and the owner asked for two the next morning

**What happened.** B.5 built the teachers' door in an evening: a person
asks, a curator approves, the whole site opens. Hours later Avi asked
for the same door with two levels, a teacher who views and prints and a
teacher who also creates challenges, because the next epic (AI
generation) is for the second kind only. The door had to be reopened:
a flag, a migration, two approve buttons, promote and demote, the API's
read of the level. Small, but a second sprint on a screen that was a
day old.

**Why the process let it.** The door was designed as a yes/no question
("may this person come in?") because that was the sentence Avi said. The
approver's side was never asked: what does the approver hand out with the
approval, and will every approved person get the same? The backlog already
held the answer (B.6 is for "authorised users", a smaller set than
"teachers"), and nobody read the two sentences together.

**Rule.** When a gate is built where one person approves others, ask at
design time what the approver hands out with the approval: which rights,
how many levels, and whether a level changes later. Read the next epic's
audience against the gate's audience before the gate ships. The level is
chosen on the approval screen, in the same click, and can be changed on
the same screen later; a yes/no door with a second screen for rights costs
the approver a second visit per person.

- Here: `docs/building_an_app.md` (mistake 89), `docs/breakout/spec.md`
  (chapters 5, 7, 9), `breakout/access.py` (`is_creator`, `may_write`).
- BKM: FullStackBKM (mistake 101)

---

## PM-113 · 2026-11-27 · Academia360 Epic P: the first import read 24 generated pages by their class names and lost most of what they said

**What happened.** Avi asked that everything his October 2025 research
holds find its place on the site. Counting production against the
reference showed the first import (A.2) had kept researcher names, areas
and links and dropped focus, position, h-index, citations, publications,
prizes, the faculty splits and the timelines; 0 of 219 researchers had a
metric. It had also taken 44 area headings ("בינה מלאכותית ומדעי המחשב",
"למידע נוסף") for people, because it split on a card class and took the
next heading as the name. Nobody noticed for a day because the pages
looked populated.

**Why the process let it.** The pages were generated one by one and do not
share a markup; a parser written against one page's class names reads the
others partly or wrongly, and silently. The import's test proved "it runs
twice and the second run changes nothing", which is true of a parser that
reads nothing. No test counted the parser's output against the source, and
no one read a sample of what it produced next to the page it came from.
The second reading also started with a regex block scanner that stopped at
the first closing tag, so a wrapper swallowed its children and a label's
value sat invisible next to it; and a value-then-label layout and a
label-then-value layout gave each other's numbers until the rule became
"a label is words only, and the neighbour whose class says value wins".

**Rule.** (a) Pages generated separately are read by meaning (a person is a
name with a title; a metric is a number next to its word; a prize is a
badge-like line that starts with the word), never by class names, and
with a real tag walk, never a regex that ends at the first closing tag.
(b) A parser over a corpus ships with a count test against the real corpus
(people, publications, metrics, splits: at least what was measured by
hand) and a sample test that pins a few known rows exactly, and the
builder reads a handful of parsed rows next to their source before the
rows are landed. (c) An import that lands rows only fills what is empty
and never overwrites, so a second, better reading can run over the first.
(d) "It runs twice and changes nothing" is not evidence that it read
anything.

- Here: `docs/building_an_app.md` (mistake 88), `academia360/reference_pages.py`,
  `academia360/reread.py`, `tests/test_academia360_p2.py`.
- BKM: d03590c (mistake 99)

---

## PM-112 · 2026-11-27 · breakout B.4 review: the teacher's job was never walked as the teacher

**What happened.** B.4 shipped with every sheet exact and every test
green, and Avi's first look as a teacher found the product hard to use:
the kit was one PDF that mixed plain paper with card and multiplied
itself by the number of groups, so a teacher could not load card for the
cut-outs, nor say "4 copies" at the printer; the one question, "how many
groups", was asked in two places; the experience page had seven folds
and no order of work; and the solutions were on pages any signed-in
person, a student included, could open. None of this was a bug. Every
piece worked as specified, and the specification had been written from
the data outward (what the rows hold, what the PDF contains), not from
the teacher's day inward (buy, load paper, print copies, run).

**Why the process let it.** The screen contract and the phone journey
test check that screens hold and that a flow completes; nothing asked
whether the flow is the one a real person has. "Print the kit" was the
spec's own phrase and the sprint built exactly that. The role gate was
"signed in", inherited from the site, never questioned against who the
pages are for. And a printer's physical constraint (one paper per job)
never entered a spec written at a desk.

**Rule.** Before a screen for a role ships, walk its job as that role,
start to finish, with the physical world in it: what they hold, what
machine they use, what it can and cannot do, who else is in the room. One
question is asked once. A document people print is split the way the
printer needs it (by paper, by copies), not the way the data is grouped.
And "who may see this" is asked per page against the people it is for,
not inherited from the site's sign-in.

- Here: `docs/building_an_app.md` (mistake 87), `docs/breakout/spec.md`
  (chapters 3, 4, 7, 9), `breakout/kit.py` (`compose_set`),
  `breakout/access.py` (`signed_in` is the teachers' door).
- BKM: FullStackBKM (mistake 100)

---

## PM-111 · 2026-11-27 · Academia360 Epic E ship: a "newest first" test that passed on the PC and failed on the train

**What happened.** Avi said "Push". The train (T1127-102056) ran the full
suite and failed on one test of mine: the bell test creates two
notifications in a row and asserts the newer one is first. Locally it had
passed in every run. On the train both rows got the same `created_at` (one
clock tick), the model orders by `-created_at` alone, and SQLite returned
the older row first.

**Why the process let it.** The ordering was written as if a timestamp
were unique. The test was written to pass on a machine where the clock
moved between two inserts, which is luck, not the contract. Nothing in the
sprint asked "what if these tie".

**Rule.** Every ordering by a timestamp carries the primary key as its
tiebreak, in Meta and in every `order_by` a screen depends on; a test that
asserts an order must pass when every row shares one timestamp.

- Here: `docs/building_an_app.md` (mistake 86),
  `academia360/models_program.py` (Notification.Meta, migration 0007).
- BKM: FullStackBKM 8f511d9 (mistake 98)

---

## PM-110 · 2026-11-27 · breakout B.4 (the hands-on flagship): three things the pictures caught, one the font caught, and a rule for rewriting seeded content

**What happened.** Avi asked for the example challenge to be made with
hands (cut, fold, assemble) and for the explanation pages to be illustrated
like a textbook, drawn as exact vector graphics. The sheets are drawn by
code (`breakout/sheets/`) and attached as `Printable` rows with a
`generator` key. Rendering every sheet to a picture and reading it, before
any test, found: (1) the bit tickets "01100" printed as "00110": a digit
string with spaces is several number runs, and the bidi pass laid them
right to left; (2) a filler glyph (✶) and the header's ✦ are not in Heebo
and printed as boxes; (3) three overlaps a bounds check cannot see (a label
across its own arrow, a caption into a drawing, a note on top of the
legend). The first kit render then showed an almost empty cover page before
each of the final lock's sheets, because the whole-experience sheets took
the uploaded picture's cover-page path. The seed also needed, for the first
time, to rewrite content that already exists in production.

**Why the process let it.** The kit's drawing code had one bidi rule for
every string; a glyph outside the font fails silently; a geometry check
proves "inside the page", not "not on top of each other"; the new kind of
printable was added to one of two code paths. Rule 15 (show the thing),
Rule 21 (read the picture against the data) and Rule 74 (look before done)
all say to look, and looking is what found every one of these.

**Rule.** (a) A string without a right-to-left letter skips the bidi pass
(digits, bit patterns, codes); the renderer decides per string, not per
document. (b) A glyph outside the shipped font is drawn as a shape or not
at all; the test that counts a sheet's words also renders it once, and a
reviewer reads every generated page as a picture, which is the only check
that sees overlap. (c) A document generator records the words it draws
through the same pen it draws with (a pen without a canvas records only),
so the content tests read generated pages too, and the geometry that
encodes a secret (the lock's offsets) is tested to be right at the answer
and wrong everywhere else. (d) A new kind of attachment is run through
every path that handles attachments (here: a station's and the whole
experience's) before the first render. (e) Seeded content that already
exists in production is rewritten only by an explicit, slug-naming flag
(`--refresh <slug>`) on the owner's word, through a deploy line that is
removed on the next ship; it keeps the row and bumps the version, never
recreates it.

- Here: `docs/building_an_app.md` (mistake 85), `breakout/sheets/toolkit.py`,
  `breakout/management/commands/seed_breakout.py`, `tests/test_breakout_b4.py`.
- BKM: FullStackBKM f638221 (mistake 97)

---

## PM-109 · 2026-11-27 · Epic E end (Academia360 discussion, decision, letters, bell): two small things, both mine

**What happened.** (1) The class sweep at the epic's end found two classes
written in templates and defined nowhere (`a360-letter-new`, and a letter
state pill spelled out by hand instead of through the loop the sweep
already allows). (2) Cleaning up after the screenshots, I turned off every
dev account ending in `@example.com` with one blanket update, which caught
54 demo accounts of other apps on the shared dev database; noticed from the
count, restored within the minute, and the five Academia360 screenshot
accounts were then turned off by name.

**Why the process let it.** A class written late in a sprint was not run
through the sweep until the epic's end; a cleanup on a database other chats
share was written as a pattern instead of a list of rows.

**Rule.** The class sweep runs with each sprint's tests, not only at the
epic's end. On a database shared with other work, a cleanup names its rows
(an explicit list of accounts or ids) and prints the count before it
writes; a pattern that matches more than the rows you made is a bug, and a
count that surprises you is read before anything else runs.

Here: `tests/test_academia360_a1.py` (the sweep), the dev cleanup in this
chat, [building_an_app.md](building_an_app.md) mistake 84
BKM: FullStackBKM (mistake 96, pushed 2026-11-27)

## PM-108 · 2026-11-27 · The first production extraction answered 502 on one spreadsheet, again and again

**What happened.** D2 shipped and the chat ran `a360 extract` against
production to read the text of 81 submitted files, as planned. The first
call answered 502; so did every call after it, with ten files or with two.
One file had been read; the next in line was a 2.8 MB spreadsheet. The
XLSX reader (our own, ElementTree) built the whole sheet as one tree, the
starter instance has 512 MB, the web worker was killed, and with one gunicorn
worker a killed worker is the whole site answering 502 for a moment. Each
retry started from the same file. In dev the same batch of 81 had taken 200
seconds on a PC with plenty of memory and never hinted at it.

**Why the process let it.** A reader of uploaded files ran inside the web
worker, with no limit on time or memory, and a background batch job was
first run against production at full size (ten per call) instead of one
item. The dev measurement was about speed, not about memory on the
production plan.

**Rule.** A reader of other people's files runs in a child process with a
time limit and a memory cap where the platform allows one; a crash or a
timeout becomes a note on the row, the server lives, and the queue moves
past it. Parsers of uploaded XML stream and drop what they have read. The
first production run of any batch job is one item, watched, before the
batch. A dev measurement of a reader says how fast it is on the PC, not
whether it fits the production instance.

Here: `academia360/extract.py` (`_in_child`, `_script`), `academia360/readers.py`,
`academia360/xlsx.py` (iterparse), `tests/test_academia360_d3.py`,
[building_an_app.md](building_an_app.md) mistake 83
BKM: FullStackBKM (mistake 95, pushed 2026-11-27)

## PM-107 · 2026-11-27 · The D2 train failed on a package the train never installed

**What happened.** Epic D2 added PyMuPDF to `requirements.txt`. The shared
tree had it (installed while measuring it against pypdf), 151 app tests
passed there, and the first train for D2 (T1127-072834) failed ten of them
at setup with "No module named 'pymupdf'". The train tests in its own clone
with its own virtualenv, and `train.py setup` installs the requirements once;
nothing installed into that env afterwards. The next chat's train, queued
behind it, was about to hit the same ten failures for a package it never
touched.

**Why the process let it.** The train knew that a change to `requirements`
means "run the full suite" and did not know that it also means "install
them first". The developer's environment and the train's drifted apart
silently, and the only check was the test run itself.

**Rule.** The environment that runs the tests installs the candidate's
requirements before anything imports them: every ride and every nightly
compares a hash of the requirement files with the one it last installed and
runs pip when they differ; a refused install fails the train and says why,
before any test runs. A new requirement is a change to the environment,
not only to the code, and the process that ships it owns both. The
immediate fix was one `pip install` into the clone's env while the next
train was already running.

Here: `scripts/train.py: ensure_requirements`, `tests/test_release_train.py`,
[building_an_app.md](building_an_app.md) mistake 82
BKM: FullStackBKM 72b2fcf

## PM-106 · 2026-11-26 · Epic D2 end (Academia360 committee room): five small things, all caught before Avi

**What happened.** (1) The API's change logger read DRF's `query_params`;
called from a page view with Django's plain request it crashed every review
and analysis page (the D2.4 tests found it on their first run). (2) A KPI
value formatted with `:g` kept the Decimal's exponent and read "12.00"
(D2.2's test). (3) A visually hidden `<legend>` inside the radios' fieldset
sat outside the page at every width and made the phone page 32px wider
(the contract and the first dev screenshot, 444px wide on a 412px phone).
(4) After the fix the dev server, started with `--noreload`, kept serving
the old template, so the second round of screenshots still showed the bug;
it was noticed only because the picture's width had not changed. (5) The
board marked a reviewer of an already-answered institution as "waiting",
because the waiting rule had no state condition (D2.1's test).

**Why the process let it.** A helper written for the API was reused by a
page without a page test; a format spec was trusted for a type it does not
suit; an accessibility idiom was carried from spans to a legend; a
screenshot was trusted because it was taken, not because it showed the new
thing; a "waits for me" rule was written from the person's side only.

**Rule.** A helper shared by pages and the API reads only what both request
types carry (`request.GET`, `request.headers`) and one page test drives it.
Numbers for people come from a normalized Decimal. A hidden group label is
an `aria-label` on the group, never a visually hidden legend. A screenshot
proves itself: the server was started after the last edit, and the picture
shows something only the new code has. A "waiting for you" rule names the
states in which the thing can still wait.

Here: `academia360/api.py: actor_of`, `committee.py: _kpi_table` and the board,
`templates/academia360/committee/review.html`, [building_an_app.md](building_an_app.md) mistake 81
BKM: FullStackBKM a4bc52c

## PM-105 · 2026-11-26 · Academia360 ships (Epics A, B, C): the secret was set, the service never saw it

**What happened.** After the train pushed, the agent token was written to
Render's environment through its API. A memory note from the summer said
that change redeploys the service by itself. It did not: the process kept
its old environment and answered "bad token". The one-request probe run
before the data replication caught it; a deploy was started through the API,
the probe passed, and only then did 1919 rows and 108 files travel. Nothing
reached Avi. The ship itself rode another chat's train (PM-13: any train
carries any ready commit) after that chat merged origin/main in the shared
tree; the merge renumbered the day's post-mortems and left two entries
numbered mistake 78 in the methodology, fixed here (79, 80).

**Why the process let it.** A note about a platform's side effects was
trusted as a fact about today instead of being checked by one request.

**Rule.** After setting a secret or a variable on the host, send one request
that needs it and read the answer before any step depends on it. A note
about a host's side effects is a hint to verify, not a step to skip; a note
that proves wrong is corrected the same hour.

Here: the memory note on the Render API corrected, [building_an_app.md](building_an_app.md) mistake 80
BKM: FullStackBKM 5fc5d3d

## PM-104 · 2026-11-26 · breakout B.3 end: a one-line field drawn as a box, radios swallowed by a generic rule, a file named after a parent it did not know

**What happened.** (1) The hint field is a `TextField` in the model, so the
model form drew it as a textarea; the phone authoring flow failed looking
for a one-line input, which is what a hint is. (2) The stylesheet's
`.br-field input` rule (16px, 44px tall, full width) also hit the radios
and boxes inside a choice fieldset, which came out as 44px circles with the
label pushed to the far side. Every measured check passed; the screenshot
showed it. (3) The printable's `upload_to` names the file after its
experience, and the form saved the file before the view had set the
experience, so the first upload landed in `printables/None/`. (4) Two tests
used the seed's author (a superuser, hence a curator) as "a stranger" and
were surprised that he could see a draft.

**Why the process let it.** Model forms are convenient and silent about
shape; the generic field rule was written for text fields when the app had
no other kind; the upload path was copied from a sibling whose instance
always knew its parent; the test fixtures name a superuser `avi` and it is
the handiest account.

**Rule.** A form control is declared by the shape of the answer (a hint is
one line: `TextInput`), not by the column type. A generic input rule is
scoped away from boxes and radios the day the first choice field appears,
and a choice field runs the phone screenshot the same day. A file named
after its parent is saved through a form whose instance already carries the
parent (`ModelForm(..., instance=Model(parent=...))`). The test's stranger
is a plain account; the superuser is a curator and sees drafts by design.

Here: `breakout/edit_forms.py` (HintForm widgets, PrintableForm), `breakout/edit_views.py`
(`printable_add`), `static/breakout/breakout.css` (the `.br-choices` line),
`tests/test_breakout_b3.py`, [building_an_app.md](building_an_app.md) mistake 78
BKM: FullStackBKM 963f0fa (mistake 91)

## PM-103 · 2026-11-26 · Epic C end (Academia360 people): a fallback that walks a null relation

**What happened.** The admin overview listed the public's comments as
`{{ c.institution.name_he|default:c.researcher.name_he }}`. Django resolves
a filter's argument before the filter runs, so a comment on an institution
(whose `researcher` is None) raised `VariableDoesNotExist` and the whole
admin page failed. The same line sat in `/me/` since Epic B, where no test
had rendered a comment on an institution and a researcher on one page. The
sprint's own test caught it (C.5, the seed had one comment); nothing
reached Avi. Two smaller things: a patch was sent through a shell heredoc
once more (mistake 75, the same day) and failed on its first backslash,
and the screenshot seed fed Hebrew through `manage.py shell < file` on
Windows, which mangled every name until the shots were re-taken.

**Why the process let it.** `default:` reads like a lazy "or"; it is not.
And the B.5 tests built one comment per target, never both shapes on one
page.

**Rule.** Choosing between two relations in a template is an explicit
`{% if %}`, never the argument of `default`, because the argument is
resolved whether or not it is needed. A page that lists rows of mixed
shapes is tested with every shape on it at once. Hebrew to a Django shell
on Windows goes as a script file run with `-X utf8`, or as `shell -c` with
escapes, never through the shell's stdin.

Here: `templates/academia360/manage/overview.html`, `templates/academia360/me.html`,
`tests/test_academia360_c4.py`, [building_an_app.md](building_an_app.md) mistake 79
BKM: FullStackBKM 062c4a2

## PM-102 · 2026-11-26 · breakout B.2 end: the kit's promise, tested on the content; a one-letter secret; a missing ignore line

**What happened.** (1) Spec chapter 4 promises that no solution reaches
the player pages of the printed kit. The first run of that test failed:
station 2's seeded solution was the single character "2", which is in any
puzzle text ("ב-2"). The content was wrong, not the test: a teacher-facing
solution is a sentence, so the seed now says "Z יוצא 1 פעמיים (הספרה 2)".
(2) `breakout_private/` was not in `.gitignore` after B.1, which added the
setting; nothing had been uploaded yet, so nothing leaked, but the first
test upload would have landed in the tree.

**Why the process let it.** The seed was written for the screen, where a
short solution reads fine under a "למורה" heading; nothing had yet asked
the content to be provably absent from somewhere. The private-dir setting
was copied from a sibling app without its ignore line.

**Rule.** A generated document is composed into text blocks first and drawn
second, and every promise about what it says is tested on the blocks (the
PDF holds visually reordered Hebrew, so parsing it proves little). A secret
that must stay off a page is at least a word; a one-character secret fails
the test on purpose and the content is fixed. The sprint that adds a
private-files setting adds its `.gitignore` line the same day.

Here: `breakout/kit.py` (compose, then render), `tests/test_breakout_b2.py`
(`leaks()` and the planted-leak test), `breakout/seed_assets/experiences.json`,
`.gitignore`, [building_an_app.md](building_an_app.md) mistake 77
BKM: FullStackBKM ec62f9f (mistake 90, which also carries PM-101)

## PM-101 · 2026-11-26 · breakout B.1 end: two small things, both caught by the sprint's own checks

**What happened.** (1) The puzzle text on the experience page came out
double-spaced: the template already turned blank lines into paragraphs
(`linebreaks`) and the stylesheet kept them again (`white-space: pre-line`).
Every test passed; the screenshot showed it (mistake 6, once more). (2) The
"every class is defined" sweep counted every `"br-..."` string in the
script, so element ids (`br-q`, `br-grade`) failed it as missing classes.

**Why the process let it.** Two mechanisms for one job, added in different
files an hour apart. The sweep was copied from an app whose script has no
ids.

**Rule.** A text field gets its line breaks from exactly one place, the
template filter or the stylesheet, never both. A class sweep over a script
matches the calls that apply a class (`classList.add/remove/toggle`), not
every string that starts with the prefix. Otherwise: the kickoff sequence,
the seed-twice test, the API ownership tests and the screen contract all
did their job on day one, nothing else to report.

Here: `static/breakout/breakout.css`, `tests/test_breakout_b1.py`,
[building_an_app.md](building_an_app.md) mistake 76
BKM: FullStackBKM ec62f9f (folded into mistake 90 with PM-102)

## PM-100 · 2026-11-26 · Epic B end (Academia360 public site): three small things the sprint should have caught

**What happened.** (1) The map's rows went into the page as
`json.dumps(...)|safe`, where a `<` in a name would have closed the script
tag; the security sweep found it at the epic's end, though mistake 51 says
the sprint that creates the subject runs its item. (2) The map was built on
CARTO's free basemap, which now answers "API KEY REQUIRED" across every
tile; it was only seen in the first screenshot. (3) Two code patches went
through a shell heredoc into Python again: `
` inside a string became a
real line break and `2` became a control byte; mistakes 22 and 73 both
say not to.

**Why the process let it.** The sweep is a list run "before saying secure"
and I ran it once, at the end. A third-party URL was copied from memory,
not opened first. The heredoc habit returns whenever a patch has several
anchors and the editor feels slower.

**Rule.** The sprint that renders data into a page uses the framework's
escaping helper (`json_script`), never `json.dumps|safe`, and greps `|safe`
before its own tests run. A third-party endpoint (tiles, fonts, a CDN
file) is opened in the browser, or fetched, before any code depends on it.
And a patch that contains a backslash goes through the file editor, no
exceptions.

Here: `docs/building_an_app.md` (mistake 75)
BKM: FullStackBKM 784715b

## PM-99 · 2026-11-26 · "It did not open nicely on the phone": the contract measured, nobody looked

**What happened.** Avi's first word on Academia360's Epic A was that the
style is right but it did not open nicely on his phone. The app's bar at
phone width wrapped into three ragged rows (brand and tabs, then the
sign-in button alone, a fifth of the screen), researcher links floated to
the far side of the name, and an empty link box left a gap under every
name. The screen contract had passed at five phone widths: it measured
overflow, 16px fields, 44px targets, labels and contrast, and none of those
was broken. The phone screenshots it wrote were looked at once, at one
width, after the fact.

**Why the process let it.** The contract checks what can be measured
without taste; layout that is merely ugly passes it. The rule "desktop
first, phone very good" had no step that makes someone look at a full
phone page before the epic review.

**Rule.** Before any screen is called done: a full-page screenshot on a
real phone profile (a narrow one, 320 or 375, and a common one, 390 or
412), opened and read top to bottom, looking for wrapped bars, controls
that drifted to the far side, empty boxes and lonely buttons; the same on
the desktop. And every layout flaw found that way becomes a measurable
line in the screen contract, so it cannot return (here: the bar is at most
two rows on a phone, its brand and sign-in on the same line).

Here: `docs/building_an_app.md` (mistake 74), `tests/test_academia360_screens.py`
BKM: FullStackBKM 178de07

## PM-98 · 2026-11-26 · Editing code while its test run was still going

**What happened.** During Academia360's Epic A a long suite (ten minutes:
the real import of 180 MB of reference files) ran in the background while
I kept building the next sprint in the same tree. I added a view to
`urls.py` before its class existed in `api.py`; Django loads the URLconf
on the first request, which came after the edit, so 38 tests failed with
an ImportError that had nothing to do with them. The run had to be
repeated. The same morning, two patch scripts written as shell heredocs
mangled escapes (a line break inside a string, a regex backreference
turned into a control byte), which PM-1 had already warned about.

**Why the process let it.** "Run the sprint's tests" said nothing about
what the tree may do while they run, and a background run invites
working on. PM-1's rule was known and skipped because the patch looked
small.

**Rule.** A test run owns the tree it reads: while a suite runs, edit no
file that suite imports or renders (the app's code, templates, static).
Work meanwhile on docs, on the next sprint's new files that nothing
imports yet, or on another app. If a file it reads has to change, stop
the run first and start it again after. And a multi-line code patch is
written with the file editor, never through a shell heredoc (PM-1,
again).

Here: `docs/building_an_app.md` (mistake 73)
BKM: FullStackBKM 1340936
## PM-97 · 2026-11-17 · Sprint M.85 end (the mail bot): "only then can they enter" was read loosely

**What happened.** Lital's first graduates mail said the leader approves
the students who joined. SPR-M.84 let a graduate who was still waiting see
the welcome text and the peak days, and left the site's other pages open
to them. Seventeen minutes later she wrote again: the leader approves them
"ורק כך הם יוכלו להיכנס למערכת", and asked for two clear doors on the
site, one for graduates and one for those starting. SPR-M.85 closed both.

**Why our process let it happen.** An approval step was built as a status
("waiting") instead of as a gate. Nothing asked what a waiting person can
still reach, so the pages outside the new space were never checked.

**Rule.** When someone approves a person in, the approval is a gate:
before it, the person reaches one page that says what they are waiting
for, and every other page sends them back to it. Test it from the waiting
person's side, on the pages outside the new feature too.

Here: this file, REQ-M.222, tests/test_spr_m_85.py
BKM: deferred - the mail bot may change only the matazim app; Avi's chat carries it to FullStackBKM (bkm_drift lists it)

## PM-96 · 2026-11-17 · Sprint M.84 end (graduates' space, the mail bot): nothing new

**What happened.** The first full run of the matazim suite "failed" in
seconds with exit code 5: PowerShell passes `tests/test_spr_m_*.py` to
pytest unexpanded, so nothing was collected. Run through bash it expanded.
One new test collided with a slug a migration had already seeded; renamed.
The screenshots showed the new form's dropdowns unstyled (the site styles
only their width), fixed for the new screens before shipping.

**Rule.** Nothing new: PM-1 already says Windows shells need care, and
methodology 6 (look at every screen) is what caught the dropdowns. Exit
code 5 from pytest means "nothing collected", never "passed" or "failed".

Here: this file
BKM: deferred - covered by PM-1 and methodology 6

## PM-95 · 2026-11-11 · The shared menu's first train: four failures my run did not cover

**What happened.** Train T1111-081822 stopped on four failures my own run
missed: books keeps every word of its interface in its strings file and I
wrote the menu's label into its template; and babook's own drawer has rules
(it links no app to strangers, it reads the portal registry, it does not
link into books) that the shared menu broke, while that drawer already
listed the apps. Fixed: books' label from its strings; babook draws no
shared menu and keeps its portal list.

**Why.** I ran the seal and class tests I could think of for each app, not
each app's whole test set, though I was changing their frames.

**Rule.** Nothing new: methodology 18 already says a change to a shared
frame runs that app's whole tests. I did not follow it.

Here: `docs/building_an_app.md` (methodology 18, Rule 3)
BKM: deferred - covered by an existing rule

## PM-94 · 2026-11-11 · A new way of working: one menu for all official apps

**What happened.** Avi asked that every official app show the same "more on
babook" menu, and that naming a new official app add it everywhere. Six apps
had six hand-made frames; doing it by hand would drift the first time
somebody forgot one.

**Rule.** One list (`mysite/more_on_babook.py`) feeds every frame through a
context processor, and a test fails while any official app lacks the menu.
Apps' own no-link-out tests strip that one block and check the rest. Building
it, the shared stylesheet's file name tripped a books test forbidding the
word "babook" anywhere, and a menu at the left end of an RTL bar opened past
the screen; both fixed before shipping.

Here: `docs/building_an_app.md` (Rule 3), `tests/test_more_on_babook.py`
BKM: FullStackBKM 189f508

## PM-93 · 2026-11-10 · Sprint G.11 end (gallery materials): nothing new

**What happened.** Porting cohort's materials brought a `.gl-icon` rule that
would have restyled the admin arrows (renamed `.gl-micon` before it shipped),
and the screen contract found material titles 20 to 40px tall as tap targets
(cohort has the same; fixed here). The privacy test passed first time and was
proved by breaking the rule.

**Rule.** Nothing new: methodology 7 (namespace classes) and the screen
contract caught both, as they are meant to.

Here: `docs/gallery/backlog.md` (SPR-G.11)
BKM: deferred - nothing general

## PM-92 · 2026-11-10 · Avi's first look at the live gallery: search in the way, BKM built wrong

**What happened.** Avi opened the live gallery and corrected two things: the
search fields took most of a phone's first screen, and BKMs were built as
cards Avi adds, when to him a BKM is only a link to his bkm app.

**Why.** The search: methodology 25 (on a phone the content comes first,
options fold) was known and not applied to the board's own tools. BKM: the
data model ended with three open points; Avi approved it without answering
them, and I built my defaults instead of asking once more.

**Rule.** An approval with open questions unanswered is not an answer to
them: ask them again in one short message before building on the defaults.
A screen's tools fold behind a button on a phone from the first build.

Here: `docs/gallery/spec.md` (REQ-G.80, G.110 to G.116), this file
BKM: FullStackBKM 495d07b

## PM-91 · 2026-11-09 · Sprints G.8 and G.9 end (gallery): the sweep found what earlier sprints should have

**What happened.** The final security sweep and the screen contract found
real problems: no daily cap on the paid skill chat (instant signup made the
per-chat ceiling no ceiling at all), cost records whose `PROTECT` would have
blocked deleting a babook account, and light text on the cork at 2.55:1,
inherited from cohort's look. A test written for SPR-G.8 caught an open
redirect on the people screen before it ever ran.

**Why.** Methodology 51 and the screen contract were both known; I ran them
once, at the end, instead of in the sprint that created each subject.

**Rule.** Each sweep item runs in the sprint that creates its subject: a paid
call's caps the day it lands, a copied look's contrast the day it is copied.

Here: `docs/building_an_app.md` (methodology 51), `tests/test_gallery_screens.py`
BKM: FullStackBKM 4ea547f

## PM-90 · 2026-11-09 · Sprints G.6 and G.7 end (skill chat): old tests reached the real key

**What happened.** The sprint that put the model behind the skill upload made
the earlier upload tests (written in G.5) reach this PC's real OpenAI key.
At most one reading ran (about $0.0002). It surfaced as a failing assertion,
not as a bill. The new chat tests had the guard; the old ones did not.

**Why.** Methodology 26 put the guard in a shared fixture for Books only; for
a new app I added it to the test file that was about the AI, not to the ones
that already walked the path the AI was about to sit on.

**Rule.** Every app's test files blank the key from the app's first test,
before any AI feature exists. Gallery's three test files now do.

Here: `docs/building_an_app.md` (methodology 26), `tests/test_gallery_*.py`
BKM: FullStackBKM 770c06f

## PM-89 · 2026-11-09 · Sprint G.5 end (gallery skills, no AI): nothing new

**What happened.** The screenshot script signed in by clicking the first
submit button on the page, which was the header's language switch, so the
"chat" screenshot showed a sign-in page in English. Caught by reading the
screenshot and the server log before believing it. A test's own pattern
matched a file name ("skill.md") as if it were a string key; narrowed.

**Rule.** Nothing new: methodology 14 (scope to the element) already covers
picking a button by its form, not by the page.

Here: `docs/gallery/backlog.md` (SPR-G.5)
BKM: deferred - nothing general

## PM-88 · 2026-11-09 · Sprints G.1 to G.4 end (gallery MVP): typed text read backwards

**What happened.** The gallery's tests all passed, and the first screenshot
still showed the card "BKM: GitHub Pages מאפס" reading backwards on a Hebrew
page, and a Hebrew blurb with its full stop on the wrong side of the English
page. Two old rules were also broken on the way and cost time: a
`--noreload` server served stale templates to the screenshots (PM-2), and
long shell heredocs failed (PM-1).

**Why.** Methodology 30 covered widgets and signed numbers, not text people
type, so nothing told me to mark it when the templates were first written.
PM-1 and PM-2 were known and I worked from memory instead of re-reading them.

**Rule.** Every element showing typed text gets `dir="auto"` from the first
template, aligned with the page in CSS. A regression test now checks it.
PM-1 and PM-2 stand as written.

Here: `docs/building_an_app.md` (methodology 30), `tests/test_gallery_mvp.py`
BKM: FullStackBKM 76a1447

## PM-87 · 2026-10-31 · Paid transcription where the phone does it for free

**What happened.** "Say it" shipped with OpenAI transcription. Avi: "I want
the system to transcribe, not OpenAI. Waste of tokens." Books had settled
exactly this ten days earlier (its mic uses the phone's own recognition, the
paid model is off unless switched on), and I even read that file for the
price and the audio formats without reading the decision at the top of it.

**Why.** I took the method from a sibling app but not its decision; I
checked what the device offers only as an aside in the proposal and then
built the paid path anyway because it was the one with code to copy.

**Rule.** Before paying a service for a capability, check what the device
already does for free (speech, camera, location, sharing) and what a sibling
app in the same repo already decided about the same question; its decision
stands unless the owner says otherwise. The paid path, if kept, is a fallback
behind a switch that is off.

Here: `static/design3d/design.js`, `design3d/voice.py` (`paid_enabled`), `mysite/settings.py` (`DESIGN3D_VOICE_PAID`), `docs/building_an_app.md` mistake 72
BKM: ad2ff0d

## PM-86 · 2026-10-31 · Sprint D3.20 end (say it): nothing new

**What happened.** The voice button went in the way Books already does it,
copied into design3d rather than imported. The browser test first opened a
second browser of its own; it was moved onto the shared one (launched with a
fake microphone) before the whole file ran, so nothing failed.

**Rule.** Nothing new.

Here: `docs/design3d/backlog.md` (D3.20)
BKM: deferred - nothing general

## PM-85 · 2026-10-31 · The self-check spoke English, forgot the red, and could not see the letters

**What happened.** A Hebrew keychain chat (third analysis) was answered in
English on every turn, lost the red letters on a follow-up, drew the Hebrew
letters from strokes until a web search, and once claimed it could not see
"your original pictures" that were never sent. A real rerun then showed the
fit check asking for a gap between the two colours of one object, which I had
shipped the same morning.

**Why.** The self-check's English instruction was the newest message, so the
rule "answer in the language of the latest message" picked English. The check
saw only the newest request and not the parts, so a follow-up lost what was
asked before. Its picture was one colour, so raised letters were invisible
from above and it kept "correcting" them. Its text said "my pictures"
whether or not there were any. The fit rule was written for parts that slide
together, and nobody asked what it says about two regions of one print. The
colour sprint's test used a request with no follow-up and was in English.

**Rule.** An automatic step that talks to the model as the user marks its text
as the system's and names which message sets the language. A checker gets
the request's history in short form and a view in which the thing it checks
is visible. A new kind of part is run through every existing check, not only
the new one. Test a conversation feature with a follow-up turn and a
non-English speaker.

Here: `design3d/jobs.py` (`_self_check`, `_colored`), `design3d/parts.py` (`fit`), `design3d/render.py` (`sheet`), `design3d/llm.py`, `docs/building_an_app.md` mistake 71
BKM: c3e3550

## PM-84 · 2026-10-31 · Sprint D3.18 end: nothing new

**What happened.** Colours in the 3MF went in one pass; the real model used
the new "together" parts correctly on the first try. One browser test timed
out once in the long full run and passed twice alone, the same slow-machine
pattern as before; written down in the backlog.

**Rule.** Nothing new.

Here: `docs/design3d/backlog.md` (D3.18)
BKM: deferred - nothing general

## PM-83 · 2026-10-30 · The chat built cases around electronics it never modelled

**What happened.** Two real chats (a DE10-Lite console, an arcade case)
produced shells with openings placed by eye, no supports or fastening, and
the same questions every turn, for $0.51 and 12 turns. Avi asked whether the
model needs to be better. Designing the same case by hand showed the gap was
mostly process: fix a frame, model the object first as unprinted parts,
derive the openings, decide the split and screws, mark estimates, run the
fit check and fix. The fit check also had a flaw: a vertex exactly on the
other part's vertical face read as inside (two posts with the same outline).

**Why.** The prompt said "build first" but nothing about modelling the thing
the case is for, and nothing about saying when a request is beyond the chat.
The fit findings only reached the model inside the one self-check.

**Rule.** A tool that builds around a real object models the object first,
in one fixed frame, and derives everything from it. Findings that mean "this
cannot be right" (overlaps) go back to the model to fix before the answer,
like a build error. A geometric ray test starts a hair off the point. And the
product says early, in its own words, what it does not do well, and where to
finish the job instead.

Here: `design3d/llm.py` (SYSTEM), `design3d/jobs.py` (`FIT_REPAIRS`), `design3d/parts.py` (`NUDGE`), `docs/building_an_app.md` mistake 70
BKM: b19e5a7

## PM-82 · 2026-10-30 · Sprint D3.16: stand-ins with a fixed shape, and a slider that clamps

**What happened.** Adding a `search` option to the model call and a
`reference` option to the build broke 19 tests at once: the tests' stand-ins
were written as `lambda items:` and `lambda code, part=None:`, so a new
keyword made them fail. Then the phone test caught a real bug: a measured
size of 130 went through the width slider's form field, and a range input
quietly clamps its value to its own maximum (120), so 120 was sent.

**Rule.** A test stand-in for a function takes `**kwargs`, so adding an
option does not break every test that replaces it. A value a person typed
goes to the server as typed, never through a range input, which clamps.

Here: `tests/test_design3d.py`, `static/design3d/design.js` (`applySizes`), `docs/building_an_app.md` mistake 69
BKM: b30d92f

## PM-81 · 2026-10-30 · One friend link for everyone, where Avi wanted one per send

**What happened.** I built each person's friend link as one fixed link that
never runs out. Avi, sharing it, saw the same link every time and asked for
a new one on every view, copy or share, one person each, like his one-time
links. Built the same day (REQ-D3.77); links already sent keep working.

**Why.** I took "anyone can invite" to mean one permanent link, and did not
ask whether a link should be reusable.

**Rule.** For anything that grants access or credit, ask whether one link
serves many people or one, before building it.

Here: `design3d/models.py` (`FriendLink`), `templates/design3d/_sharebox.html`
BKM: deferred - covered by lesson 78 (ask how the owner sends things)

## PM-80 · 2026-10-30 · Chapter 8: a photo I prepared on its side

**What happened.** For the tour I shrank Avi's cup photo with Pillow and
did not apply the phone's rotation marker, so the tablet screenshot showed
the cup lying down; the same sideways photo had gone to the model for the
example (it still built a sensible holder). The app itself turns uploads
upright (`ImageOps.exif_transpose` in `_clean_picture`); only my preparation
script did not. The screenshots at four widths found it, and also that the
computer layout left the pictures small and the screen half empty.

**Rule.** Anything that prepares a phone photo outside the app applies the
rotation marker first (`ImageOps.exif_transpose`). Screens are checked as
pictures at a phone, a tablet and a computer width, not only for sideways
scroll.

Here: `static/design3d/tour/`, `tests/test_design3d_browser.py` (the tour at four widths), `docs/building_an_app.md` mistake 68
BKM: 8ee8b0a

## PM-79 · 2026-10-30 · Sprint D3.14 end: a test that let the view settle first

**What happened.** The Home test waited for the view to stop moving before
tapping Home, so it never saw that Home did not stop the glide left from a
drag; in the full run it failed by 1 mm once. Home now stops the glide, and
the test taps it while the view is still moving. Avi also replaced the
email form for invitations a day after it shipped: he wanted one tap and his
own WhatsApp, which the first design did not ask him about.

**Rule.** Test a control in the state people use it in (here: right after a
drag, while the view still moves), not only after everything has settled.
When the person who sends something is the owner, ask how he sends it.

Here: `static/design3d/viewer.js` (`goHome`), `tests/test_design3d_browser.py`, `docs/building_an_app.md` mistake 67
BKM: 333d4b2

## PM-78 · 2026-10-29 · A commit went in while a test failed

**What happened.** For D3.13 I ran the design3d tests and committed in one
command: `pytest ... | grep ... && git commit`. One browser test failed (a
part file of a two-part design answered 404, once in three runs), and the
commit still went in, because `grep` succeeded in printing the failure. It
was not shipped. The failure did not come back in two more runs; the viewer
now asks for a part file a second time instead of breaking the page.

**Why.** The gate tested that the test output was printed, not that the
tests passed.

**Rule.** A commit after tests is gated on the test result itself (the exit
code, or a check for "failed" in the summary), never on a pipe that prints
it. A test that fails once and then passes is written down, not forgotten.

Here: `static/design3d/viewer.js` (`fetchPart`), `docs/building_an_app.md` mistake 66
BKM: 041e118

## PM-77 · 2026-10-29 · Sprint D3.13 end: nothing new

**What happened.** Make a copy and the full-size picture went in one pass;
the patch script checked every anchor first (PM-76). One test read a
design's current version from a stale object and failed; refreshing it
fixed the test, not the code.

**Rule.** Nothing new.

Here: `docs/design3d/backlog.md` (D3.13)
BKM: deferred - nothing general

## PM-76 · 2026-10-29 · Sprint D3.11-12 end: a patch script that stopped halfway

**What happened.** A script that edits several files stopped on its fourth
edit (the template had changed since I read it). The first three edits were
already written; I had to cut them out of the script before running it
again. The fit check also found a real overlap in a sliding lid the model
drew, on a first real turn.

**Why.** The script checked each anchor only just before using it.

**Rule.** A script that edits several files checks every anchor first and
changes nothing unless all of them match.

Here: the patch scripts of this sprint, `docs/building_an_app.md` mistake 65
BKM: 84019cb

## PM-75 · 2026-10-29 · Sprint D3.10 end: a script that never ran

**What happened.** The first attempt to add the invitation code was one long
shell command with a Python heredoc inside; the shell could not match a quote
and ran none of it. I checked, found nothing applied, and wrote the change as
a script file instead. The new notice email also changed an older test's mail
count, which the test caught.

**Rule.** Nothing new beyond PM-74: large code changes go through files, not
shell heredocs. Tests that count mail count the one subject they are about.

Here: `docs/design3d/backlog.md` (D3.10)
BKM: deferred - covered by lesson 75

## PM-74 · 2026-10-29 · The chat email I built for myself, I could not read

**What happened.** D3.8's "Email me this chat" put the pictures, the code
and the previews in attachments. When Avi sent the remote-holder chat, I
could read the text but not one attachment: the Gmail connection I read
mail through cannot open them. The comparison he asked for had to wait for
another sprint. On the way, three edits broke the same way: Python code with
"\n" inside, written through a shell heredoc, came out with real line
breaks and a syntax error.

**Why.** The test checked that the attachments were in the email, which they
were; nothing checked that the reader could open them. The one reader that
mattered was me, through a specific connection.

**Rule.** When you build a way to hand data to someone (an AI, a person, a
script), test it through that reader's own channel before calling it done.
Code with escape sequences is written with the file editor, not through a
shell heredoc.

Here: `design3d/mail.py` (code in the body, a signed link for a day), `docs/building_an_app.md` mistake 64
BKM: 0237fc9

## PM-73 · 2026-10-29 · Sprint D3.8 end: nothing new

**What happened.** "Email me this chat" was built and tested in one pass.
Avi had asked whether I could sign in as him to read a chat; I said no and
built a way for the chat to come to his own mail instead.

**Rule.** Nothing new. The standing rules held: the admin's own data only,
to his own address, with a test that nobody else gets it.

Here: `design3d/mail.py`, `design3d/views.py` (`email_chat`)
BKM: deferred - nothing general beyond existing rules

## PM-72 · 2026-10-28 · Sprint D3.7 end: a checker run on real parts before people see it

**What happened.** The print-ready checks were run over all 60 parts of the
engine evaluation before they were wired into the app. That found three
false alarms the hand-made test shapes never would have: modelling slivers
(0.01 to 0.08 mm) reported as walls, rounded bottom edges counted as
overhangs, and a thread's feather edge reported as a thin wall. All three
were fixed before anyone saw them. The phone screenshot then showed the
warning buried under the sliders, so the chat line now opens it.

**Rule.** A heuristic checker (anything that judges a person's work and can
be wrong) is run over a corpus of real outputs before it is shown, and each
alarm on that corpus is looked at by hand. A finding that is not certain is
a note, not a warning.

Here: `design3d/printcheck.py`, `docs/design3d/backlog.md` (D3.7), `docs/building_an_app.md` mistake 63
BKM: 99dea3d

## PM-71 · 2026-10-28 · The new engine could not start on Render, and every build failed

**What happened.** Sprint D3.6 pinned the OpenSCAD 2026.10.27 snapshot. On
Render it could not start ("libOpenGL.so.0: cannot open shared object
file"): the snapshot AppImage leaves about fifteen desktop libraries out,
and Render's runtime has none of them. Every design3d build in production
failed until another session found it, and bb03548 and c43e56c fixed it:
`scripts/openscad_libs.py` asks the server with ldd what is missing and fetches
exactly those from Debian (checksums checked), and build.sh now builds a real
1 mm cube with Manifold on every deploy, falling back to 2021.01 only if
that fails.

**Why.** The engine was measured and tested on the Windows PC only. The
2021.01 release had been proven on Render with a one-off job before it
shipped; the snapshot was not, and I called the sprint done and asked Avi to
look at a status line instead. The fallback in build.sh checked only that
the download worked, not that the program ran.

**Rule.** A new program for the server is proven on the server before the
work is called done: the deploy itself runs a real job with it (not
`--version`) and falls back to the last version that worked. A PC test proves
nothing about the server's libraries.

Here: `build.sh`, `scripts/openscad_libs.py`, `docs/building_an_app.md` mistake 62
BKM: 3ede49a

## PM-70 · 2026-10-28 · Sprint D3.6 end: a test file's own stub hid the real build

**What happened.** The new test for the inside-out check used the builder,
but the test file's autouse fixture replaces the build with a fixed cube for
every test, so the check never ran and the test failed for the wrong reason.
It failed rather than passed, so nothing slipped through. The engine lookup
also cached "not installed" from a test that pretended OpenSCAD was missing.

**Rule.** A test that must reach the real function takes a reference to it
at import, before any fixture replaces it, and a cached lookup never keeps an
empty answer.

Here: `tests/test_design3d.py` (`REAL_BUILD`), `design3d/builder.py` (`engine`), `docs/building_an_app.md` mistake 61
BKM: 84adf47

## PM-69 · 2026-10-28 · A part built on an open page could not be downloaded

**What happened.** Avi asked from his phone how to save and export. Reading
the page to answer, I found the Files section was drawn only on page load:
a part built while the page was open had no download button, or a button for
the previous version, until a reload. The first fix then gave the new
section an id the picture input already used; the browser test caught it.

**Why.** The live update (poll) redrew the 3D view, sizes and versions, but
nobody listed everything on the page that depends on "the current part".
The tests downloaded through the server, never through the live page.

**Rule.** When a page updates something live, list every control that
depends on it and update them all (here: files, share, continue-from); the
browser test uses the control after the live update, not after a reload,
and checks that no id appears twice on the page.

Here: `static/design3d/design.js` (`drawVersion`), `templates/design3d/design.html`, `tests/test_design3d_browser.py`, `docs/building_an_app.md` mistake 60
BKM: dc70e60

## PM-68 · 2026-10-28 · A simple request ran for minutes, and turns were lost

**What happened.** Right after PM-67 shipped, Avi asked design3d for "10x
bigger and fillet the edges" on a 10 mm cube with a hole. Two turns ended as
"This turn was interrupted", and a third sat on "Building version 4" past
1 min 40 s. He asked again how to know it is not stuck, how long answers
should take, and whether a serverless machine would be faster. Measured on
the PC with the same OpenSCAD 2021.01: rounding the whole part with its hole
by `minkowski` took 159 s; rounding the plain block and cutting the hole
afterwards took 2 s. Render's half CPU is several times slower than that.

**Why.** Our measurements (the sketch-to-stl skill) were of simple parts, so
a heavy but ordinary request ("fillet the edges") was never timed. The
prompt said "avoid minkowski" but gave no way to round edges, so the model
used it anyway. The time limit killed only the launcher OpenSCAD runs
through on Linux, not OpenSCAD itself, which could keep the CPU busy for every
later build, and nothing capped its memory on a 512 MB server, where running
out restarts the service and loses every running turn. From inside a turn, the
person saw one line and a clock, never that version 2 failed and a repair
was under way.

**Rule.** A worker that runs a heavy external program kills its whole
process group at the time limit and gives it a memory ceiling below the
server's, and a test proves a child of the launched program dies too
(`test_a_build_past_its_time_limit_is_killed_with_its_children`). Measure
the heavy common request (here: fillets, a 100 mm part with a hole), not
only the simple one, and give the model the fast recipe, not only the ban.
A long turn keeps a trail the person can open: each step, when, and what
failed (`Message.trail`, "How this turn went").

Here: `design3d/builder.py` (`_run`, `_limit_memory`), `design3d/llm.py` (SYSTEM), `design3d/jobs.py` (`_note`, `_built`), `docs/building_an_app.md` mistake 59
BKM: de2e0e3

## PM-67 · 2026-10-28 · A finished turn kept saying "Building", and nothing said what was happening

**What happened.** Avi's first real use of design3d in production: he asked
for a cube, then, while the page still showed "Building the part" under the
first answer, asked to make it ten times bigger. The cube was already built
and on screen, but the first message never changed: the page polled for
messages "after the newest one on screen", and once his second message was
on screen, the first, older message finishing was never asked for again.
And a turn only ever said "Thinking" or "Building the part", so he asked:
"how can I know it's not stuck?"

**Why.** The poll was written for one turn at a time and tested that way;
the browser test sent one message and waited. A state change on an older
row is invisible to an "after the last id" query. And the progress shown was
the state machine's two names, not what the person needs: what is happening,
for how long, and whether that is normal.

**Rule.** A page that polls a list asks from its oldest unfinished item, not
its newest item, and a test finishes an older item after a newer one exists
(`test_an_older_turn_that_finishes_late_is_redrawn`, proven to fail on the
old code). Long work shows its current step in words, its running time
counted from the server's clock, and a line once it is slower than usual;
whatever is ready (the part) shows as soon as it is ready.

Here: `static/design3d/design.js`, `design3d/jobs.py` (`_step`, `_show`), `tests/test_design3d_browser.py`
BKM: 00141df

## PM-66 · 2026-10-28 · design3d: a text box widened the page, twice the same rule

**What happened.** Building design3d (sprints D3.1 to D3.5, in dev). The
phone test that measures every element against the screen (methodology 39)
failed twice on the design page: first the 3D view's column, then the chat's,
were wider than a 320 to 412 px phone. The first fix (`minmax(0, 1fr)` on the
outer grid) was right but not enough: the chat is itself a grid, and its one
column was sized by the text box, whose default 20 columns made it 230 px
wide before any CSS. The screenshots then showed three more: the template's
own whitespace inside chat bubbles (the bubble had `white-space: pre-wrap`),
a slider showing 90 as "9E+1" (`Decimal.normalize()`), and the camera framed
too close on a tall phone view. The unit tests caught two of my own on the
way: an `ImageField` with `width_field` left the width empty at insert, and
stub mode built a second version through the self-check.

**Why.** Mistake 58 says grid tracks need `minmax(0, ...)`; I applied it to
the grid I was looking at, not to the grids inside it (mistake 16, a rule
applied to the case that prompted it). Form controls have an intrinsic width
of their own that sizes the track they sit in.

**Rule.** Every grid and flex container that holds a form control gets
`minmax(0, 1fr)` columns, and the control gets `flex: 1 1 0; width: 0;
min-width: 0`. `pre-wrap` goes on the element that holds the person's text,
never on a wrapper a template indents. Numbers for people are formatted with
`floatformat`, never `Decimal.normalize()`. Methodology 58 extended.

Here: `docs/building_an_app.md` (mistake 58), `static/design3d/design3d.css`, `tests/test_design3d_browser.py`
BKM: deferred - the same rule as FullStackBKM lesson 67 (grid items on both axes, tracks minmax(0)); the details are recorded here and in methodology 58

## PM-65 · 2026-10-27 · A deploy proposed for a change of content

**What happened.** Avi sent his own DE10-Lite photo for the bkm card. I
prepared a data migration to clear the old picture so the seed would
attach the new one on a deploy. Avi: "this should not be a deploy". I then
built a personal API token so the agent could use the app's REST API on
production; Avi dropped it before it shipped and asked for an edit form in
the app, only for him.

**Why.** The habit from the first BKMs (rows by migration, pictures by
seed) was right for day one and wrong for every change after it. The app
had a full API but no screen for its owner, so every change looked like a
job for the agent.

**Rule.** Content has an edit screen in the app for its owner; a deploy is
for code. Asked to change content, point to the screen, or build it.

Here: `docs/building_an_app.md` ("Content is edited in the app"), `bkm/views.py` (bkm_edit), `tests/test_bkm.py`
BKM: 309aba0

## PM-64 · 2026-10-27 · bkm's exhibition: known rules caught known slips

**What happened.** Sprint B.2 of bkm (the exhibition of projects, the
menu fixed on top). Three slips, each caught before the commit by a rule
we already had: (1) the photo field first showed the browser's raw
"Choose File" box; the screenshot caught it (mistake 28). (2) A script
that moved the thread into a partial wrote Windows line endings, which
would have made a 52-line change look like the whole file; `git diff
--stat` caught it (mistake 12). (3) A second Playwright session in the
same test module failed ("Sync API inside the asyncio loop"); one
session per module now hands out both browsers. Separately, Avi saw the
menu scroll away; measured, the sticky bar held in Chromium and WebKit,
so the cause on his device is unknown; the bar is now fixed, the
sturdier way, and a test holds it in both engines.

**Why.** Nothing new: the existing checks did their job.

**Rule.** None new. When a person reports a layout bug we cannot
reproduce, say so, make the sturdier change, and test it in the engine
their device uses.

Here: `tests/test_bkm_browser.py` (one Playwright session, WebKit menu test)
BKM: deferred - no new rule; the slips were caught by mistakes 12 and 28, already in FullStackBKM

## PM-63 · 2026-10-26 · An English app printed Hebrew dates, and a command line pushed the page sideways

**What happened.** Sprint B.1, the whole bkm app. (1) The comment dates
came out as "26 אוק 2026": the site's default language is Hebrew, and the
app never said otherwise. The "every screen is English" test passed,
because the pages it read had no comments, so no date. A screenshot showed
it. (2) The BKM's page slid sideways at every width, by 378px at 320: the
one-column grid track was `1fr`, so it grew to fit the `git clone` line
and the unbroken repository link. The all-widths test caught it; the cause
took a measurement, after two guesses that did not fix it (mistake 11).
(3) The image script named `gpt-image-1`, which the account no longer
serves; the model list said what is there.

**Why.** The English rule was checked on empty pages. The grid lesson
(mistake 29) was written for a strip inside a grid, not for text, and was
not applied to a new grid.

**Rule.** An app in another language than the site's switches its
language on in its own base template, and its language test first puts
every localised value on the page (a date, a number). Grid tracks are
`minmax(0, 1fr)`; long commands scroll in their own box and long links
break. Before naming a paid model in a script, list what the account
serves.

Here: `docs/building_an_app.md` (mistakes 57, 58), `templates/bkm/base.html`, `tests/test_bkm.py`
BKM: 23e85d9

## PM-62 · 2026-10-22 · A card split in two by a grid placed on one axis

**What happened.** cohort, the two material shelves. The card's tags and
its drag handle were both given `grid-row: 1` to share the top line, with
no column. The grid opened a second, implicit column, and the private
card fell apart into two columns. All 27 tests and the browser test
passed; the screenshot at 390px showed it, before the push.

**Why.** Layout is invisible to tests that read markup or drive clicks
(mistake 6). The screenshot step was there and caught it, which is the
system working; the lesson is the CSS one.

**Rule.** A grid item placed explicitly is placed on both axes
(`grid-area: 1 / 1`), never on one.

Here: `docs/building_an_app.md` (mistake 58), `static/cohort/cohort.css`
BKM: 23e85d9

## PM-61 · 2026-10-26 · A middleware placed by habit, and a sweep that did not know its own names

**What happened.** Sprint D.4 of dentist (the mouth, the pilot clinic,
"try as"). (1) The middleware that reads the tried role from the session
was put first in `MIDDLEWARE`, before the session and the user exist, so
it silently did nothing: three tests failed, the page never showed the
tried role. (2) The class-defined sweep (mistake 13) did not know that a
class name can hold an underscore (`dn-seg--root_canal`) and failed on a
class the stylesheet defined. (3) A whole-tooth state painted the button
and none of its five segments: the layout only looked at a surface's own
row. (4) The tap-target check found the teeth crowded on a 320px phone
(eight 34px teeth in a row) and the patient's name link in the heading
short. All four caught by the sprint's own tests and the screen contract
before any screenshot was looked at.

**Why.** The middleware was placed by habit ("ours goes first"), not by
what it reads. The sweep's regex was written for the names that existed
the day it was written. The segment inheritance was a design decision
nobody had made explicit until the chart drew a crown as a white square.

**Rule.** A middleware is placed by what it needs: one that reads the
session or the user goes after `SessionMiddleware` and
`AuthenticationMiddleware`, and its test asserts through a real request
that the state reached the view. A sweep over names matches the same
alphabet the stylesheet allows (letters, digits, `-`, `_`). When a part
can carry state at two levels (a tooth and its surfaces), write down
which wins and draw it from that rule. On a phone a row of tap targets is
sized by the thumb, not by the width: eight teeth do not fit 320px at
44px each, so the row scrolls in its own box rather than shrinking.

Here: `mysite/settings.py` (MIDDLEWARE), `tests/test_spr_d_3.py` (the sweep), `dentist/mouth.py`, `static/dentist/dentist.css`
BKM: 9a2ecf5

## PM-60 · 2026-10-26 · A one-time door refused its own holder, and a second door forgot the mail

**What happened.** Building the dentist app's two doors (an invitation
link for staff, a one-time link for a patient). (1) The patient's link
checked "used or expired" first, so the patient who opened their own link
a second time, which phones do (a tap, a refresh, a back button), was told
"this link has been used". (2) In D.1 the superuser's "create a clinic and
invite its first administrator" created the invitation row and sent no
mail; the mail lived only on the people screen built a sprint later. Both
caught by the sprint's own refusal tests before anyone saw them, which is
the point of writing the refusals first. Two smaller things from the
browser tests: `inner_text` applies CSS `text-transform`, so a check for
"Your next appointment" failed against "YOUR NEXT APPOINTMENT"; and a
screen that lists languages in their own script (עברית, العربية) fails an
"English only" test unless option labels are excluded.

**Why.** A one-time door was written as a gate (valid or not) before it
was written as an owner's door (is this already theirs). And the mail for
the first invitation was never a separate thought because the invitation
model existed before the mail function did; mistake 53 again, from the
other side.

**Rule.** For any one-time link: ask "is this already theirs" before
"is it still valid", so the owner coming back is a no-op success and
never a refusal; test the second visit by the owner and by a stranger
separately. Every path that grants access calls the one function that
also sends the mail, including the first path built, and the test counts
the mails for every such path. In browser tests compare lower-case when
the stylesheet transforms case, and strip `<option>` labels before an
"English only" check.

Here: `dentist/people.py` (`connect`, `invite`), `docs/building_an_app.md` mistake 55, `tests/test_spr_d_2.py`, `tests/test_spr_d_3.py`
BKM: 4a0912b

## PM-59 · 2026-10-26 · The mail bot skipped a mail that came in while it worked

**What happened.** Lital wrote at 11:06 and again at 11:33. The bot's run
for the first mail was still building when the second arrived, and it
replied at 12:32. Its rule was "a mail is new if it is later than the
bot's last reply in the thread", so the 11:33 mail, now older than that
reply, counted as handled. It was answered at 14:29, only because Naomi's
mails started another run that happened to read it. Meanwhile the train's
watchdog mailed Avi "the mail bot has not checked mail for over 40
minutes" while the bot was two hours into a job: its heartbeat was written
only at the start of a run.

**Why.** "Handled" was inferred from time order instead of recorded. The
rule was written when runs were short and mails rare, and nobody asked
what happens to a mail that arrives during a run. The heartbeat had the
same blind spot: it measured "a run started", not "the bot is alive".

**Rule.** Record handled items by id, after the work is done: the bot now
labels each mail `matazim-bot-done` only after its reply is sent, and
"new" means "from Lital or Naomi and not labelled". Mail arriving during a
run is not on that run's list, so the next run takes it. A skipped run
because a job is still going now refreshes the heartbeat with "busy".

Here: `docs/building_an_app.md` (mistake 54); the bot's `check.md`, `run.md`, `run.ps1` in `C:\Users\avisa\.claude\matazim-mail\`
BKM: 384cf4b

## PM-58 · 2026-10-26 · "Sent" for leader mails that never left

**What happened.** Lital wrote that two of her leaders, Liron and Ronit,
never got the mail that gives them leader access. The appoint-by-email
screen (/matazim/staff/leaders/), which the bot had pointed her to the day
before, made people leaders without sending any mail, and left anyone who
had signed up through the open invite still waiting. Separately, both
leader mails used `fail_silently=True` inside a `try` that returned
`True`, so a send the provider refused showed "sent". Fixed in SPR-M.73
(affd71a): one function sends every access mail and reports what the
backend returned, and each leader's page has a "send again" button.

**Why.** Two doors to the same result (the team page and the leaders
page) were built at different times, and only one went through the mail.
The tests checked that a leader was created, not that a mail left, and
nothing tested a refused send. The bot pointed a client at a screen it had
never walked.

**Rule.** "Sent" comes from the backend's answer, and a test forces a
refusal and checks the screen says so. Every way of granting access goes
through the one function that also sends the mail. Before pointing a
person at a screen, walk it as them, to the mail in their inbox.

Here: `docs/building_an_app.md` (mistake 53), `matazim/invite_views.py` (`_mail`), `tests/test_spr_m_73.py`
BKM: 384cf4b

## PM-57 · 2026-10-26 · The first real train: a clean copy is not the developers' copy

**What happened.** The first train with real work aboard (the dentist app,
twelve commits) ran the full suite and refused to ship: 16 failures, 10 of
them "new". Five were other chats' debt that nobody had listed. The other
five were not code at all. The train's clone had a fresh `ruff` (two minor
versions newer, 461 findings the developers' ruff never shows), no
collected static files (a stylesheet test got 404 where the shared tree
had a `staticfiles/` folder from some earlier day), and no
`mysite/settings_local.py`, deliberately, because that file holds real
keys; but three matazim tests render a video library id that lives there
too. The second train died in two seconds: a file copied by hand into the
clone made `git checkout` refuse, and a captured command's output had a
byte Windows' cp1252 cannot decode.

**Why.** The clone was built to be clean, and clean is not the same as
"what the tests were written against". Every developer's tree had grown
things nobody wrote down: a linter version, a built folder, a local config
with secrets and non-secrets mixed in one file. The tests passed there for
years without anyone knowing which of those they leaned on.

**Rule.** The train's environment is derived from the shared tree by
code, never by hand: pin the tools to the shared tree's versions
(`setup()` reads ruff's version from the source env), build what
production builds (`collectstatic` every ride), and copy local config
through a filter that drops every name shaped like a secret and every
multi-line value, so a non-secret setting reaches the tests and a key
never does. The clone owns nothing: hard-reset before every checkout, and
never copy a file into it by hand (the published script reaches it
through the train, like everything else). Decode every captured command
as UTF-8 with replacement. And before the first train, list the failures
already on main with their owners, or the first train blames the
requester for everyone's debt.

Here: `scripts/train.py` (`sync_local_config`, `collect_static`, `setup`, `prepare_clone`), `tests/known_failures.txt`, `docs/procedures/release_train.md`
BKM: 9630c0a

## PM-56 · 2026-10-26 · Review the thing you built as its attacker and its victim

**What happened.** Avi asked for a security review of the release train
before switching it on. Reading it as an attacker and as the mail bot
found two things the 29 tests had not: a conflicted branch was deleted
from origin along with the merged ones, which would have erased the
bot's only copy of a client's work; and the watchdog killed whatever
process held the lock's number, which after a restart can be anything
(PID reuse). Three smaller ones: every secret in the user's environment
reached the test run, not only the one key the code stripped; the
failure mail's body, built from test logs and other people's notes, went
through a model holding a mail tool with no fence around it; and a push
refused because main moved failed the request for good.

**Why.** The tests proved the promises the design made. None asked what
the design forgot to promise: what happens to the branch that did not
merge, what the lock's number means after a restart, what the mail
relay does with text it did not write.

**Rule.** Before switching on anything that deletes, kills, mails or
pushes, walk it once as the thing it acts on (the branch, the process,
the message) and once as somebody feeding it bad input, and write the
test for each gap. The hook is a guard rail for cooperative agents, not
a lock; say so where it is described.

Here: `scripts/train.py`, `tests/test_release_train.py` (the review section), `docs/procedures/release_train.md`
BKM: FullStackBKM, the illustrated page's section 9 (what it cannot do) and the procedure's 'Staying alive'

## PM-55 · 2026-10-26 · Many agents, one main: the release train

**What happened.** Five or more agents work on this repo at once, and any
of them could push, which ships everybody's commits. Ten days produced: a
commit shipped mid-regression by another chat (PM-13), four apps' failures
shipped unnoticed, a three-hour regression from agents competing for the
database and ports, and an app unregistered for three days (PM-26).

**Why.** Publishing was a right every agent held, and checking was
something each did for its own app, if at all.

**Rule.** Only the release train pushes main (a hook refuses everything
else). Agents ship; the train tests what the change touches plus a site
contract, runs the full suite nightly, names each new failure's app, and
is kept alive by a scheduled task, heartbeats and a watchdog. Avi chose
the requester's tests per train and the full suite at night.

Here: `scripts/train.py`, `docs/procedures/release_train.md`, `CLAUDE.md`
BKM: FullStackBKM f7d41d7 (optional skill, for several apps at once only)

## PM-54 · 2026-10-24 · The floating book; a 14px menu shipped the day before

**What happened.** Avi: a tapped book pushed the whole screen down (the row
grew 150px to make room). Rebuilt: the book floats over the page in a fixed
layer with its card beside it; the shelf and its books do not move by a
pixel (a browser test measures every spine and the page height before and
after); it goes back on a second tap, a swipe of the shelf, a page scroll,
a tap elsewhere, Escape, or after ten seconds. While testing it, the
all-widths phone test found the library's offer menu (shipped 2026-10-23)
at 14px, which makes an iPhone zoom in.

**Why our process let it happen.** Yesterday's sprint ran the library's own
screens but not the narrow-phone sweep that enforces the 16px rule.

**Rule.** Mistake 52. Done: the menu is 16px; the floating book and its
test; the card on a friend's shelf no longer says "from your shelf".

Here: docs/building_an_app.md mistake 52; tests/test_books_screens.py
BKM: FullStackBKM 2d1cd7f (lesson 61)

## PM-53 · 2026-10-24 · The security review, and fourteen fixes

**What happened.** Avi asked for a security review of the whole site, then
to fix everything found and to make the catalogue search local. Fourteen
findings (docs/security_review_2026-10-24.md): two stored XSS paths (JSON
in a script tag, members' markdown), uncapped paid scanning with instant
signup, an uncapped anonymous AI search, a public `/media/` holding private
files, no login throttling, a traversal and a plain compare in the course
API, open redirects, a public counter with no throttle, no CSP, and an
enumerating signup message.

**Why our process let it happen.** Each feature had its own tests and
refusals; nobody had swept the site for the cross-cutting patterns. The
`|safe` JSON was copied from one screen to the next for a year. Media
serving was set up for a small site and never revisited as private apps
joined. Caps were added per feature (web lookup, back cover, voice) and
missed the most expensive one (the shelf read).

**Rule.** Mistakes 49, 50, 51: escape JSON for script tags, clean members'
HTML, and run the sweep list at every launch. Done: all fourteen (two by
design, recorded), `tests/test_security_review.py` (15 tests, refusals
first), the search in the browser.

Here: docs/building_an_app.md mistakes 49-51; docs/security_review_2026-10-24.md; tests/test_security_review.py
BKM: FullStackBKM e35480c (lessons 58-60)

## PM-52 · 2026-10-23 · Four boxes where a gate and a menu belonged

**What happened.** Avi, on the library rows just shipped: the pick box by
the title has no meaning, remove it; and instead of four boxes, one
"show" box and, when it is on, a small menu of how the book is offered.

**Why our process let it happen.** He had said "checkboxes" and I drew
checkboxes, without first writing the decision as he makes it: show is a
gate, the way of offering is one choice. The old bulk pick box stayed
because nothing asked whether it still earned its place.

**Rule.** Mistake 48. Done: one box and a menu, saved as touched; the
pick box and the bulk bar are gone from the list (the bulk endpoint
stays for the API).

Here: docs/building_an_app.md mistake 48; tests/test_books_flags.py
BKM: FullStackBKM 2bf668d (lesson 57)

## PM-51 · 2026-10-23 · SPR-G.3, the row switches; a screen test on the network

**What happened.** Sprint end: show / give / lend / sell on every row of
my library, saved by the API as tapped, no reload (browser test: a long
list, the scroll stays, the row's words update). While checking the
library screens, four "add a book" screen checks failed with "database
table is locked": the page searched Google Books for real, got 429, and
its thread was still writing at teardown.

**Why our process let it happen.** Mistake 26 blanks the paid key; this
source needs none. The screens module never stubbed the catalogue lookup.

**Rule.** Mistake 47: a screen-driving module stubs every outside source.
Done in `tests/test_books_screens.py`'s autouse fixture.

Here: docs/building_an_app.md mistake 47; tests/test_books_screens.py, tests/test_books_flags.py
BKM: FullStackBKM aa909e8 (lesson 56)

## PM-50 · 2026-10-23 · SPR-G.2, one tap and the conversation

**What happened.** Sprint end. One tap on a friend's book (the label under
the shelf, and the book's page listing the friends who hold it) opens the
request; the request is a conversation: the book and the person on top,
the one next step, the chat with its composer at the bottom, messages sent
and received without a reload, the rest folded.

**What the process caught.** The screen contract refused the new page
twice: a cover link with no text, then a title link 22px tall; both fixed
before the push. A browser test waited on `**/books/deals/*`, which never
matches a URL ending in a slash; and it asserted `Deal.objects.get()` on a
world that already seeds a deal. Both were the test, not the product.

**Rule.** Nothing new (mistake 1: assert on the thing; here, the glob and
the query were too loose).

Here: tests/test_books_ask.py, tests/test_books_screens.py
BKM: deferred - nothing new; mistake 1 covers it

## PM-49 · 2026-10-23 · SPR-G.1, the rules of giving and the hand-to-hand flow

**What happened.** Sprint end. Built from Avi's brief: a gift as a kind of
offer; the pilot's Pro for everyone with the note; friends first for 48
hours; a free person's four with friends; a friend asks for an unoffered
book; the line of askers; "went to someone else" with where else to find
it; every step and message by email; the terms as a go-between.

**What the process caught.** Four older tests encoded the rules that
changed (a swap needs a named book, "private" means no offers, the plan's
old name, an offer forces public); each was read and rewritten to the new
rule, not silenced. The mail job, started on a thread, locked the test
database under the live-server screen checks; the screens module now runs
jobs inline (mistake 26's rule, applied to a new job).

**Rule.** Nothing new. The friends-first window is a setting
(`BOOKS_FRIENDS_FIRST_HOURS`) so the older hub tests keep their meaning
with it off, the same pattern as the pilot switch.

Here: docs/books/spec.md BK5b, docs/books/data_model.md, tests/test_books_give.py
BKM: deferred - nothing new; mistakes 26 and the setting-switch pattern already cover it

## PM-48 · 2026-10-23 · The friends page rebuilt

**What happened.** Avi found the friends page badly planned and described
what he wanted; a plan was shown first and he said run. Built: a search at
the top that answers from the second letter, anywhere in the name, final
letters the same as ordinary ones, my friends first and everyone else
after; when not searching, one invite button that opens the share, code
and link as a sheet; below it only what needs me (requests waiting, people
who asked for my books, new friends of the last 30 days); the full list one
link away.

**What the process caught.** The plan included "friends whose wishlist has
a book I own". Wishlists are private (they only quietly tell the wisher);
showing them would have exposed a friend's list without their word. Left
out at planning, raised with Avi instead. Rule 7 (personal data: who sees
it?) did its job.

Here: tests/test_books_friends.py, tests/test_books_screens.py
BKM: deferred - nothing new; Rule 7 (personal data) already covers it

## PM-47 · 2026-10-23 · Straightening a photographed cover

**What happened.** Avi: "I always shoot the cover at an angle and it does
not fill the photo; find the book and square it, in proportion." Built on
the phone (rectify.js): edges, straight lines voted by how different the
two sides are, every two across with every two up as candidate shapes,
judged by edges running the same way as each side and by colour inside
against outside, each side refitted to its own edge pixels, the true
proportion from the camera (Zhang and He). On 100 unseen made-up photos,
93 within 2% of the diagonal and the proportion right in all but one of
those. When it is wrong, one tap keeps the photo as it was taken.

**Why our process could have gone wrong.** No real samples; the first
made-up angles were not a real camera's and made correct maths look wrong.
And the "keep as taken" tap first did nothing to the catalogue cover: an
earlier rule (a reader's photo never replaces a good cover) also stopped
me replacing my own photo. A test of that rule caught the first fix, which
would have let anyone replace anyone's.

**Rule.** Mistake 46. Done: made-up photos from a real 3D camera
(tests/_cover_scenes.py), a held-out set, the detector test in the suite,
and the whole flow tested on the reading screen. My own photo can replace
my own earlier photo; someone else's good cover stays.

Here: docs/building_an_app.md mistake 46; tests/test_books_rectify.py, tests/test_books_screens.py, tests/test_books_firstread.py
BKM: FullStackBKM c11373d (lesson 55)

## PM-46 · 2026-10-23 · The streak screen stopped appearing after the heartbeat fix

**What happened.** Found while building Avi's five-minute moment: since
PM-44 the day is counted by the heartbeat while reading, so "done" almost
always found it counted already and home no longer showed the streak
screen. Live since this morning.

**Why our process let it happen.** The moment was decided by "not counted
before this request, counted after". PM-44 changed when the day is
counted and we did not look for who read that change as an event. The
moment's tests end a sitting with no heartbeat in between.

**Rule.** Mistake 45. Done: the moment is defined by the sitting itself
(the day without it was under five minutes) and is skipped when the
reading screen already celebrated it. The reading screen now celebrates
at the moment the five minutes are reached (a ping, fireworks, the
header's flame lights up), and the screen asks "still reading?" after
twenty minutes without a touch; no answer stops the clock where the
question came up; a screen that went silent stops one heartbeat after its
last one. Also from Avi: the book's details from the reading screen, and
"my history", a timeline of the books read.

Here: docs/building_an_app.md mistake 45; tests/test_books_history.py, tests/test_books_screens.py
BKM: FullStackBKM 0a05ad8 (lesson 54)

## PM-45 · 2026-10-23 · A spoken thought written three or four times

**What happened.** On the reading screen, whatever Avi said came back
three or four times in the box. The code added the final results of each
update to a running text; Android Chrome resends finalized results on
every update, and they grow.

**Why our process let it happen.** The fake recognizer in the browser test
sent one clean final result, the case from the spec. Nobody played back
what an Android phone actually sends.

**Rule.** Mistake 44. Done: every update is read whole from the first
result; a phrase that repeats or extends the one before replaces it. The
browser test now plays Android's growing, repeated finals and saves two
thoughts in a row on the same book: each is written once, the list counts 2.

Here: docs/building_an_app.md mistake 44; tests/test_books_screens.py
BKM: FullStackBKM c7b4767 (lesson 53)

## PM-44 · 2026-10-23 · Ten minutes read, nothing saved, no streak

**What happened.** Avi read ten minutes, left the screen without pressing
"done", and the day counted nothing. A sitting's seconds were written only
on "done", and only ended sittings counted toward the day.

**Why our process let it happen.** The reading flow was tested as
start-then-end; the pause on leaving was added later for the clock, not
for the count. No test asked what a sitting left open is worth.

**Rule.** Mistake 43. Done: an open sitting's time counts; it is saved on
every pause and by a heartbeat every 90 seconds; the day is counted from
what is saved; the button reads "that's it for now" with "the time is
saved and counts for today". Also from Avi today: both covers can be
photographed from the reading screen; the back cover's words join an
existing description under their own line.

Here: docs/building_an_app.md mistake 43; tests/test_books_notes.py
BKM: FullStackBKM 52580c8 (lesson 52)

## PM-43 · 2026-10-22 · The invited person's road, a memory restart, slow pictures

**What happened.** Avi walked his own invite as a newcomer and found it
poor: the inviter barely named, a survey in the way, a light shelf where
his is dark, and the friend's shelf looking empty because its pictures
were still coming. Render restarted the web service for memory (the spine
backfill decoding 4000px photos inside the one worker). The pictures were
slow because each streamed through that worker.

**Why our process let it happen.** Each page had tests; the newcomer's
whole road, with a newcomer's defaults, had none. The backfill was built
for correctness and cost, never measured for memory on the host. The
picture endpoint copied the shelf-photo endpoint without asking how many
pictures a page needs.

**Rule.** Mistakes 40, 41, 42. Done: the invited welcome shows the
inviter's shelf from afar under their name plate; sign-in and the form name
the inviter; joining lands on the friend's shelf with "friends now" and
"your turn"; dark is the default for new people and visitors; the friend's
shelf wears the owner's own view; spines show their title until the
picture arrives; on the bucket, spine pictures come by day-signed links
straight from Google; the backfill decodes small, 6 photos a pass. One
browser test walks the whole road.

Here: docs/building_an_app.md mistakes 40-42; tests/test_books_screens.py
BKM: FullStackBKM 570a8ce (lessons 49-51)

## PM-42 · 2026-10-22 · A whole app's suite on every change

**What happened.** For two days I ran the whole Books suite (about 20
minutes) before nearly every push, although Avi's rule (2026-10-10) was:
only the tests for what changed, the full regression when he asks. Avi:
"Stop running full regression on every change. Just check what you done.
Twice a day or when I ask."

**Why our process let it happen.** I read "full regression" as the
site-wide suite and treated one app's whole suite as scoped, and a note of
my own ("run the whole Books suite when the shared base template changes")
overrode his rule.

**Rule.** An app's whole suite is a full regression too: at most twice a
day or on request. After a change: the changed tests, the guards and the
browser checks for the touched screens, then push. Recorded in memory.

Here: memory (full regression only on request)
BKM: FullStackBKM e5b1166 (lesson 48)

## PM-41 · 2026-10-22 · Friends, and a width check the safety net had blinded

**What happened.** Built friends at Avi's word: invite links (mutual
following on joining), follow requests, quiet removal, a friend's library
under a brass plate, scans public by default, "only me" for hidden books.
The screenshot of a friend's long shelf showed the page wider than the
phone, while the phone-width test passed: since the page clips sideways
overflow, its `scrollWidth` check could no longer fail.

**Why our process let it happen.** The safety net and the check were
added together; nobody asked whether the net hid the check.

**Rule.** The check now measures each element against the screen (outside
scrolling shelves), with a 30-book shelf; it was run once against the old
layout and failed, then passed with the fix.

Here: docs/building_an_app.md mistake 39; tests/test_books_screens.py
BKM: FullStackBKM ab5fed2 (lesson 47)

## PM-40 · 2026-10-22 · Avi could not fix a wrong title

**What happened.** Browsing his books, Avi found a wrong title and could
not change it: editing a catalogue record was open to staff and to whoever
added it by hand, and books from shelf photos are added by the system.

**Why our process let it happen.** The edit rule was written for
hand-typed books (BK2) and never revisited when scans became the main way
books arrive.

**Rule.** Whoever holds a copy may edit the book's record (title, authors,
year, language, publisher, pages, description, cover); each change is
logged as an accepted correction with its old value. The edit is a clear
button on the book's page and on the copy's page.

Here: docs/building_an_app.md mistake 38; tests/test_books_editing.py
BKM: FullStackBKM 635df81 (lesson 46)

## PM-39 · 2026-10-22 · The mouse moved the books; the shelf measured every spine image

**What happened.** On a computer, dragging with the mouse moved the books
instead of the shelf (Avi). Separately, the real spines just pushed read each
spine image's size from cloud storage on every home page view: a slow page
waiting to happen, found by reading the code after the push. Avi also
asked whether the spine experiment had run; the backfill runs in the
background and the page did not say so, so it now shows its progress.

**Why our process let it happen.** Shelf tests covered touch, and a mouse
only for picking books up, never for panning. The spine code used Django's
`ImageField.width`, which quietly opens the file.

**Rule.** Test each pointer a widget will meet (finger, mouse drag, wheel);
store image sizes when the image is made and never measure on a page.
Background work a person is waiting for says where it is (mistake 30 in
FullStackBKM, applied again).

Here: docs/building_an_app.md mistakes 36 and 37
BKM: FullStackBKM 8e587c2 (lessons 44 and 45)

## PM-38 · 2026-10-22 · Real spines: a spike first, then the build

**What happened.** Avi asked whether the shelf could show each book as it
was photographed. A spike on four labelled shelves measured it before any
build: boxes from the model looked right on upright books and messy on
leaning ones; asking for four corners and straightening locally, plus
splitting overlaps between neighbours, made every shelf clean. Built that,
re-measured recognition with the new prompt (64/70, better than before),
and Avi set a standing rule on cost: optimise what real users cost in
production; experiments and backfills may cost what they cost.

**Why our process let it happen.** Nothing went wrong; the spike-first
order and the accuracy gate did their job.

**Rule.** Nothing new (recorded in memory: cost is about production).

Here: this file
BKM: deferred - nothing new; spike before build is already practice

## PM-37 · 2026-10-22 · Sprint end: the first time with a book, the spines, "me"

**What happened.** Built at Avi's word: the first time a book is started it
stops at a short screen (its cover from my photo, cut to a book's shape on
the phone; its length; its back cover read once on request, filling only
what is missing and suggesting corrections where it differs); a toggle for
which way the spine titles read and a magnifier to my books beside the
shelf; and "me" as facts with a small edit button each. The guards caught
two things on their own: two unstyled classes, and the new profile fields
without labels for screen readers. Both fixed before the push.

**Why our process let it happen.** Nothing slipped through.

**Rule.** Nothing new.

Here: this file
BKM: deferred - nothing new; the guards did their job

## PM-36 · 2026-10-21 · "Start a book" never asked how many pages

**What happened.** Avi started a new book and was not asked its length,
although he had asked for exactly that. He also asked that a photo of a
single book become its picture, and that voice notes cost no tokens (his
phone did not understand his Hebrew dictation while his tablet did).

**Why our process let it happen.** The question showed only when the
catalogue had no count; enrichment fills counts automatically, so for real
books it almost never showed. The tests used blank books.

**Rule.** Always ask when asked to ask, prefilled; test with filled data.
Done in this sprint: the count is always asked and can be corrected for me
alone; the single-book reading call returns the book's box and the crop
becomes its picture (no extra call); voice uses the phone's own Hebrew
recognition, and paid transcription is off behind a switch. On the phone
dictation: the keyboard's voice typing language decides it; Hebrew must be
added in the keyboard's voice settings.

Here: docs/building_an_app.md mistake 35
BKM: FullStackBKM 31f2bac (lesson 43)

## PM-35 · 2026-10-21 · The page slid sideways on Avi's phone

**What happened.** On Avi's phone every Books page was a little wider than
the screen and moved left and right. The header needed about 380px; every
check ran at 390px, where it fitted.

**Why our process let it happen.** All phone checks used one width, the
one convenient for screenshots. The header grew one item at a time (the
flame was the last), and each addition passed at 390.

**Rule.** Check 320, 360, 375 and 412 too, and the header alone; phone
headers keep three or four items, the rest goes to settings; and the page
clips sideways overflow as a safety net. Measured after the fix: every
main screen fits at every width.

Here: docs/building_an_app.md mistake 34; tests/test_books_screens.py
BKM: FullStackBKM a8f1583 (lesson 42)

## PM-34 · 2026-10-21 · A deploy "missing" for fifteen minutes, and the moment of the streak

**What happened.** Avi asked that "done reading" go straight home, with a
Duolingo-style moment when that sitting makes the day count; built and
tested. Along the way: the deploy check for the candle push reported
"none" for fifteen minutes because the polling loop ran out of GitHub's
anonymous rate limit and read the error as no deployment (another chat
had also pushed on top). And a new test matched "data-streak-moment" in
the page's script instead of the overlay itself (mistake 1 again); it
was caught by the test failing the other way, and fixed to the class
attribute.

**Why our process let it happen.** The deploy loop trusted any answer as a
state; nothing checked the site itself.

**Rule.** Watch deploys by a marker on the live site; check API answers
for errors first. Assert on attributes, never on names that scripts also
use.

Here: docs/building_an_app.md mistake 33
BKM: FullStackBKM 5ffde61 (lesson 41)

## PM-33 · 2026-10-21 · Sprint end: the candle and the breathing button

**What happened.** Avi chose the reading candle and the breathing button.
The candle burns down over an hour of reading and goes out, with smoke,
while the clock is paused; one tap on the button listens, a second tap
returns the words with "save the thought", and typing is a link away.
The whole voice path is now tested in a real browser with the microphone
and the transcription stood in for. The guards caught one thing on their
own: an English template comment counted as hard-coded copy. Avi also
asked who pays for transcription: Books' OpenAI key (about $0.006 a
minute, capped at $1 a day); the free browser recognition was offered.

**Why our process let it happen.** Nothing slipped through; the guard did
its job.

**Rule.** Nothing new.

Here: this file
BKM: deferred - nothing new; mistakes 29 and 40 already cover it

## PM-32 · 2026-10-21 · The reading clock ran in the background, and the keyboard jumped up

**What happened.** Avi read with the timer and found two things: leaving
the reading screen did not stop the count, and opening "what I think"
opened the phone keyboard although he meant to speak. He also asked for a
festive "I finished the book" with fireworks and a summary, fixed top and
bottom bars, and less text on the timer screen; all built in this sprint.

**Why our process let it happen.** The timer was specified as start to
end and built that way; the notes sheet focused its box because that is
what a form usually does. Neither was walked through with a phone in hand,
the way it is used (put down, picked up, spoken to).

**Rule.** Activity clocks pause when their screen is not in front; sheets
never focus a text field on open, and voice comes first when it is there.
The phone task test for the notes sheet now asserts nothing is focused on
open and that saving returns to the timer.

Here: docs/building_an_app.md mistake 32; tests/test_books_screens.py
BKM: FullStackBKM 0f1a318 (lesson 40)

## PM-31 · 2026-10-21 · The dial's book ring was in the page and not on the screen

**What happened.** Avi chose the reading dial and asked how it would know
the book's progress. The inner ring added for it passed its tests (the
element, its percentage, "25% of the book") and was invisible in the
phone screenshot.

**Why our process let it happen.** A radial mask sized by default to the
farthest corner put every stop outside the ring; tests read markup and
numbers, not paint. The screenshot step caught it, as it is meant to.

**Rule.** Radial masks use `closest-side`; new drawn shapes are checked
on a screenshot. Also from Avi in this sprint: the page count is asked
when a book is started, and with no answer 200 is assumed for my progress
only (marked "about", never written to the catalogue, never finishing a
book by itself).

Here: docs/building_an_app.md mistake 31
BKM: FullStackBKM e6cce02 (lesson 39)

## PM-30 · 2026-10-21 · Sprint end: the page wheel ran backwards in Hebrew

**What happened.** The sprint (page wheel, "continue reading", thoughts
while reading, the front door) passed 674 Books tests. The phone
screenshot then showed the wheel's ruler running the wrong way in Hebrew
and "−1" printed as "1−". The screen contract had also caught three real
problems on its own: a 22px link, a 41px button, and ruler ticks hanging
past the screen edge. One more thing went wrong in my own tooling: a
Python script inlined in a shell heredoc failed to parse three times
today (mistake 22 again); every script now goes through a file.

**Why our process let it happen.** The browser test checked values (the
number went up), not which way the ruler moved or how a signed number
renders right to left. Only the screenshot shows that.

**Rule.** Lay out direction widgets from the reader's side, give signed
numbers `dir="ltr"`, and check both on a right-to-left screenshot.

Here: docs/building_an_app.md mistake 30
BKM: FullStackBKM f0092d0 (lesson 38)

## PM-29 · 2026-10-21 · The phone overflow check could never fail

**What happened.** Building the welcome page for visitors, its phone
screenshot came out 536px wide although every screen-contract check had
passed. The demo shelf inside a grid stretched the column past the phone.

**Why our process let it happen.** The overflow check compared elements to
`clientWidth`. On a phone a too-wide page makes the browser zoom out, and
`clientWidth` grows to match, so the check measured the page against
itself. It had been blind on phones since it was written; only reading the
screenshot caught it (mistake 29 in FullStackBKM's list, "read the
screenshot", paid off again).

**Rule.** The check takes the device width and also fails on a wide
`scrollWidth`. The whole screen contract (284 checks) passed again under
the stricter check, so no other page was secretly too wide.

Here: docs/building_an_app.md mistake 29; tests/test_books_screens.py
BKM: FullStackBKM 167cfa3 (lesson 37)

## PM-28 · 2026-10-20 · "Nice, not amazing": detail pages opened every form

**What happened.** Avi asked for a pass over everything built so far: it
worked, but it was "nice". Phone screenshots of every main page showed
the detail pages still opened all their forms (a copy's page, a book's
page), home was a stack of buttons under a big "0", and two pages showed
the browser's raw file box.

**Why our process let it happen.** PM-22 and mistake 25 set the rule for
list screens only; nothing checked detail pages for priority, and no one
walked them on a phone with a critical eye after each sprint.

**Rule.** Detail pages: one main action on top, every other form folded
with its current value in the summary, no raw native file inputs, no bare
zero as a score. Applied to the copy page, the book page, home, scanning
and the scan review cards, plus drawn covers (spine colour, title, author)
for books with no image.

Here: docs/building_an_app.md mistake 28
BKM: FullStackBKM a37b80d (lesson 36)

## PM-27 · 2026-10-20 · Avi could not start reading on his phone

**What happened.** Avi tried "start reading" on his phone: not made for a
phone, a drop-down of all his books with no search, and no Start button
(choosing led to a second screen). The pages had passed the screen
contract; the screenshots had a library of two books.

**Why our process let it happen.** Every check looked at one page at a
time; none did the task (find, start, finish) at phone size with a real
library. Mistake 25 (content first) covered list pages, not flows.

**Rule.** Every new flow: one phone-size browser test that does the whole
job, with realistic data, and a walk-through before shipping. Fixed and
shipped the same hour (0895398): a search box, one list with the books I
am in first, each row opening to the page and a big Start, one match
opening by itself.

Here: docs/building_an_app.md mistake 27; tests/test_books_screens.py
BKM: FullStackBKM 5fbf18d

## PM-26 · 2026-10-20 · The counter app was never registered with the portal

**What happened.** Adding the Books card to babook's portal ran the
portal's own tests, and one was already failing: `counter`, built in this
session on 2026-10-17, was in INSTALLED_APPS but neither in the portal's
registry nor in its "deliberately out" list. The counter's sprint ran its
own tests and never the portal's, so the guard that exists for exactly this
went unrun for three days. Fixed: the counter is recorded as deliberately
off the portal (it is Avi's private dashboard).

**Why.** Scoped test runs (the right default here) ran each app's own
tests; a new app touches babook's registry test too, and nothing said so.

**Rule.** When a sprint adds a Django app, run `tests/test_spr_13_1.py`
(the portal registry) along with the app's own tests. Written into
"Deploy discipline" in docs/building_an_app.md.

Here: docs/building_an_app.md (Deploy discipline)
BKM: deferred - the general rule (one function decides, a sweep test guards it) is already in FullStackBKM; this is babook's own registry

## PM-25 · 2026-10-20 · BK11 sprint end: nothing new

**What happened.** Nothing reached production. Turning the tiers on made
two older tests of the free 1,000-book cap fail, because the shared test
setup now opens every tier so each feature's own tests stay about their
feature; those two now close the tiers explicitly. The BK11 refusal tests
pass only with the tiers closed, which proves their own setup works.

**Rule.** No new rule.

Here: this file
BKM: deferred - no new general lesson

## PM-24 · 2026-10-20 · BK10 sprint end: a real key could reach the tests

**What happened.** Nothing reached production. The screen check caught one
tap target (an exhibition item's title link) and a "database table is
locked" error when two browser runs overlapped; the second was the test
environment, not the product. All ten BK10 tests passed first time; they
were read again for tests that cannot fail (mistake 3) and each one checks
a status, an exact list or a field that would change if the rule broke.
The screenshots were read against the seed and matched.

Then the full screen run found two more: the English home test expects the
test reader's library to be empty, and the new seed gave the reader a
copy (moved to the staff user); and the automatic enrichment sweep, started
from page views, ran a thread that was still writing while the live-server
test tore its database down ("database table is locked", foreign key
errors). The sweep now has a switch (`BOOKS_ENRICH_SWEEP`), off for the
browser tests only; its own tests run it inline.

A second lock then appeared on another page: this machine carries a real
OPENAI_API_KEY in its environment, and Books starts paid work (tagging,
web lookup) whenever a key exists. Test files were each meant to clear it;
not all did. No real call showed in the logs, which was luck.

**Rule.** New: one shared fixture (`tests/conftest.py`) blanks paid keys and
background sweeps for every Books test (mistake 26 here, 34 in
FullStackBKM). Reinforced: do not run two browser test runs on one SQLite
test database at once.

Here: docs/building_an_app.md mistake 26; tests/conftest.py
BKM: FullStackBKM 88c7905

## PM-23 · 2026-10-20 · Enrichment: one duplicate caught by the tests

**What happened.** Nothing reached production. Building the once-per-book
enrichment, its own test found that a web find was also saved as a new
catalogue record, so the ISBN went to that duplicate and not to the book
being enriched. Fixed (enrichment fills its own record and creates
nothing) with a test that the record count does not change.

**Rule.** No new rule: the sprint's tests did their job. Reinforced: a
helper written for one caller (the scan needed a record to offer) is read
again before a second caller uses it.

Here: tests/test_books_enrich.py
BKM: deferred - caught by the sprint's own tests, no new general lesson

## PM-22 · 2026-10-20 · On Avi's phone the options covered the books

**What happened.** Avi, using Books on his phone: buttons across the top
of every screen take the real estate, and in the library the search form
fills the screen and no book is visible. Confirmed with phone screenshots:
the library's first book started at about 740px of an 844px screen; the
club, near you and the catalogue were the same pattern; catalogue rows were
cards of about 96px, four books a screen.

**Why our process let it happen.** The screen contract checks overflow,
contrast, labels and 44px targets, all of which passed. Nothing asked what
the first screen shows; the screenshots were read for bugs, not priority.

**Rule.** On a phone the content comes first and options fold, with a test
that the first list row starts in the top half of the screen. Built: a page
head with one icon action and a "more" menu, search and filters folded
behind one slim line, two-line list rows everywhere, explaining sentences
hidden on phones, a slimmer reminder bar. The library went from 0 to about
9 books on the first screen; the catalogue from 4 to about 10.

Here: docs/building_an_app.md mistake 25; tests/test_books_screens.py
BKM: FullStackBKM f0d5a0b, e7c6ac3 (design-review skill)

## PM-21 · 2026-10-20 · The web lookup's search cap did not cap

**What happened.** Avi asked for a cheap web lookup of every scanned book.
The first estimate to him (about $0.011 a book with one search) assumed a
cap; the code passed `max_tool_calls=2`. One real call before shipping ran
three searches per book at $0.032; asking in the prompt for one search was
obeyed once in three and lost the ISBN. The real figure, about $0.03 a book,
went into the code (a $0.04 reserve) and to Avi before anything shipped.

**Why our process let it happen.** The estimate was arithmetic on a
documented parameter; the tests used a fake client that obeys the code's
assumptions.

**Rule.** A setting that limits cost is not a limit until measured: one
real call, read the bill, budget on that, keep our own hard daily cap.

Here: docs/building_an_app.md mistake 24; books/weblookup.py
BKM: FullStackBKM d1502bd

## PM-20 · 2026-10-20 · BK9 sprint end: a survey too coarse, and two tests that could not fail

**What happened.** Nothing reached production. (1) The taste survey offered
only the six top-level genres; the screenshot, read against the seeded
answers ("fantasy", "classics"), showed they could not be chosen or seen.
(2) All 14 BK9 tests passed first time; reviewing them for mistake 3 found
two that could not fail (an `if ... else True`, and a check on a substring
of the page's script). Both were rewritten, and the stricter one then
caught "checked" inside the page script, mistake 1 again. (3) The
hard-coded-copy guard flagged the survey: a `>` inside a template tag
inside an HTML tag broke its reading; the template now compares sets.

**Why.** Taste was set in code in every test, never through the form; and
a first-time pass was taken as good news rather than as a reason to look.

**Rule.** New: a picker must offer every value the stored data can hold
(mistake 23 here, 31 in FullStackBKM). Reinforced: a test suite that passes
the first time gets read for tests that cannot fail.

Here: docs/building_an_app.md mistake 23; tests/test_books_9.py
BKM: FullStackBKM ff79ff0

## PM-19 · 2026-10-20 · BK8 sprint end: a timezone caught before it shipped

**What happened.** Nothing reached production. While writing the streak,
"today" first used Django's local date; the site runs on UTC, so a reader
in Israel checking in after midnight but before 2 or 3 in the morning would
have been credited to the day before, and the week would have turned on the
wrong night. Caught on writing, by reading `TIME_ZONE` before trusting
`localdate()`. Fixed: play uses Asia/Jerusalem explicitly for the day, the
week and the daily caps. The screenshot read against the seed matched.

**Rule.** No new rule: the site already records that it runs on UTC and
display converts ("Times belong to a place", building_an_app.md). Applied
to streaks.

Here: books/play.py (ISRAEL)
BKM: deferred - "times belong to a place" is already in FullStackBKM

## PM-18 · 2026-10-19 · Avi's scans vanished: a dead thread, no recovery, no sign

**What happened.** Avi photographed several shelves on production. The page
said reading takes a while and he could leave; when he came back nothing
was waiting and nothing said why. The reading ran on a daemon thread in
the web process; the BK6 and BK7 deploys that day restarted the process,
the threads died, and the scans stayed "reading" with no one to pick them
up. Separately, he had to retype the shelf's place on every book because
he forgot it at upload.

**Why our process let it happen.** The jobs module documented that a
scheduler or the token endpoint re-runs dropped jobs, but no scheduler was
ever set up, and no test simulated a restart. The flow was designed around
one photo at a time with the person watching it; nothing reminded anyone of
books waiting.

**Rule.** Background work a person waits on heals itself from page visits
(five minutes, three tries, then a visible failure with "try again"), and
its result keeps reminding until dealt with. Built: back to the camera
after each photo with a live list of shelves, several reading at once, the
bar on every Books page, the bell when a shelf is ready or failed, retry and
remove. One place per batch: the first place typed becomes the default for
the rest and fills books already shelved without one.

Here: docs/building_an_app.md mistake 22; tests/test_books_3_flow.py
BKM: FullStackBKM 0177ddf

## PM-17 · 2026-10-19 · BK7 sprint end: nothing new, one repeat

**What happened.** The community epic shipped with its tests, screen
contract and a read of the screenshots against the seeded world (all the
numbers matched). One slip during the build: a Python patch fed through a
shell heredoc turned a `\n` inside a string into a real newline and broke a
test file until the next run. That is mistake 22 (do not push code through
the shell), already written down and already in FullStackBKM; the fix was
to write the patch to a file, as the rule says.

**Rule.** No new rule. Reinforced: patch scripts are files in the
scratchpad, run by path, never heredocs, whatever their size.

Here: docs/building_an_app.md mistake 22 (unchanged)
BKM: deferred - a repeat of mistake 22, which FullStackBKM already carries

## PM-16 · 2026-10-19 · BK6 sprint end: two wrong numbers only a person saw

**What happened.** The circle page showed "1 members" for a circle of two,
and the owner's circle page said "no books offered" while the owner had
offered two. Both passed every test; both were visible on the sprint-end
screenshots when read against the seeded world. A third item, pilot table
links too small to tap, the screen contract caught by itself.

**Why.** The count came from `filter(members__profile=me)` followed by
`Count("members")`, which share one join; the test circle had one member,
so the wrong number equalled the right one. The empty state did not
distinguish "none" from "only yours". The screen contract checks shape, not
meaning.

**Rule.** Annotate before filtering on the same relation (or filter with a
subquery), and test with at least two rows on it. At sprint end, read every
number and empty state on a screenshot against the seeded data.

Here: docs/building_an_app.md mistakes 20 and 21; tests/test_books_6.py
BKM: FullStackBKM 30029bb

## PM-15 · 2026-10-19 · BK5 sprint end: the bell and the spine colours

**What happened.** Two things the sprint's own tests missed. (1) The new
notification bell in Books' base template crashed the page that follows
deleting a profile; an older Books test found it in the whole-app run. (2)
Two spine colour pairs, made in Python and outside the guarded tokens, were
unreadable as small text on the new "near you" cards (3.6:1); the browser
screen contract found it. Both fixed before any push.

**Why.** The base template is shared by every screen, but the sprint ran
its own tests first; and the contrast guards only covered CSS tokens and
whatever pairs a screen happened to show.

**Rule.** Adding to the shared frame means the whole app's tests, and it
must survive every state of the person. Colour pairs made in code get a
unit test over the whole list. Also closed the drift `bkm_drift.py`
reported: "nothing at import touches the persistent disk" is now in
FullStackBKM.

Here: docs/building_an_app.md mistakes 18 and 19; tests/test_books_5.py
BKM: FullStackBKM 87387dc

## PM-14 · 2026-10-17 · A pipe hid a failure, and an empty pattern ran everything

**What happened.** Registering the Daily news site for counter, the tests
were run as `pytest $(ls tests/x*.py) | tail -1 && git commit`. The pattern
matched no file, so it ran the whole suite (three hours). The pipe's exit
status was `tail`'s, so the commit went ahead although 10 tests had
failed, and the failure names were thrown away. The change itself was
checked afterwards and was clean.

**Rule.** Never chain an action after a piped test run. Write the output to
a file and act on the test command's own exit code; confirm a file pattern
matched something before passing it on.

**Again, 2026-10-26.** Building the release train, a commit was chained
after a test run with `;`, and went ahead with one test failing. Caught
before any push; the commit was redone only after a green run. The
train itself now acts on pytest's own exit code (`run_pytest`), which is
the durable form of this rule: a person forgets, a gate does not.

Here: this file
BKM: FullStackBKM 2458104

## PM-13 · 2026-10-16 · In a shared working copy, a commit is a release

**What happened.** CrashTech's checkpoint sprint was committed, and the full
regression promised before pushing was started. While it ran, other chats
pushed under the "push means everything" rule, and the commit reached
production before the run finished. Four failures from the other chats
(blackjack nav, memz CSS variable, matazim dashboard, counter registry)
shipped the same way.

**Why.** One working copy, several sessions, and any push sweeps up every
commit. The full regression was treated as a step before *my* push, when
any session's push is the real gate.

**Rule.** In a shared working copy, commit only what you would ship now,
after its own tests pass. Whoever pushes runs the full regression first and
owns what it finds, including other sessions' work.

Here: this file; `parallel-chats-deploy-all` memory
BKM: FullStackBKM 30700d4, 87d6004

## PM-12 · 2026-10-16 · Nothing made sure a lesson reached the shared kit

**What happened.** The methodology document here is 627 lines and
FullStackBKM's 198. That looked like months of lessons that never
travelled; it was not. FullStackBKM carries a distilled version, with the
sixteen "mistakes we made" as a compact numbered list. The real gap was
smaller and harder to see: newer sections and every lesson from this
session existed only here, and nothing would have told anybody.

**Why.** Landing a lesson in the shared kit depended on somebody
remembering to. And the first measurement, by line count and then by
heading, overstated the gap, which is its own small lesson: compare the
substance, not the shape.

**Rule.** A lesson is not finished until it is in FullStackBKM and pushed.
A ledger with `BKM: pending`, a drift check that reads both documents'
shapes, and a push guard make the missing step visible and blocking.

Here: `CLAUDE.md` (standing rule), `docs/postmortems.md`, `scripts/bkm_drift.py`
BKM: FullStackBKM bffda95

## PM-11 · 2026-10-16 · Every role, every stage: the review that found what sprints could not

**What happened.** Six CrashTech sprints, each with its own tests, each
passing. A checkpoint that shot every role at every stage side by side on a
phone found seven correctness and privacy bugs and a role-aware home that
routed people correctly while telling them nothing.

**Why.** Every sprint test held one rule still. None asked the journey
question: at this stage, can this role open what its own home sends it to,
and does that screen tell it something true about itself?

**Rule.** Every app with roles gets (1) a test that, for every role at
every stage, opens every link on that role's home and requires a 200, and
(2) at each checkpoint, one contact sheet per stage with every role side by
side at phone width, looked at as an image.

Here: `tests/test_spr_c_6_5.py::test_every_link_on_every_roles_home_opens_for_that_role`
BKM: FullStackBKM bffda95

## PM-10 · 2026-10-16 · Email addresses on permanent public pages

**What happened.** Sign-up asked only for email and password, so people had
no name, and the museum, certificates and published standings fell back to
`first_name|default:email`. Every participant's address would have gone on
a page that is public and permanent by design.

**Why.** `|default:email` looks like a harmless fallback in a template, and
the developer's own account has a name, so the screen looked fine.

**Rule.** No page anyone but an admin can see ever falls back to an email
address. Ask for a display name at sign-up; the fallback is a description
("A participant"), never contact details. Test it with a user who has no
name.

Here: `crashtech/naming.py`
BKM: FullStackBKM bffda95

## PM-9 · 2026-10-16 · A new app silently took routes from an older one

**What happened.** The new CrashTech is mounted before the old site's URLs.
Twice, a route it claimed already belonged to the old app (`/new/`, then the
QR upload `/u/<token>/`) and the old app lost it with no error. Only the old
app's own test, in the full regression, noticed.

**Why.** Django resolves the first match. Claiming an owned path is not an
error, it is a takeover.

**Rule.** When a new app shares a URL prefix with an existing one, one test
walks every existing route and requires it still to resolve to its owner,
with any deliberate takeover listed by name.

Here: `tests/test_spr_c_4.py::test_no_crashtech_route_shadows_the_2026_platform`
BKM: FullStackBKM bffda95

## PM-8 · 2026-10-16 · The isolated app's error pages were the host site's

**What happened.** Every "forbidden" and "not found" inside CrashTech
rendered babook's page, with its look and its Hebrew, since the first
sprint. All the permission tests passed because they checked the status
code, and 403 is 403 whichever page it is.

**Why.** Django's error handlers are project-wide. The isolation pattern
covered templates and links but not errors.

**Rule.** On day one, a new isolated app adds its prefix to the project's
error dispatch, and at least one test asserts on what an error page *says*,
not on its status code.

Here: `crashtech/errors.py`, `mysite/errors.py`
BKM: FullStackBKM bffda95

## PM-7 · 2026-10-16 · Times shown in UTC on a product people plan a night around

**What happened.** The project runs in UTC, so a 10:00 kickoff in Israel
printed as 07:00 or 08:00, and a time typed into a form was read as UTC.
The abbreviation, when added, said "IST", which is India to half the world.

**Why.** UTC is the right storage and the wrong display, and nothing in a
Django template warns you.

**Rule.** Render every page of a thing with a place in its own timezone
(one render wrapper, not per view), read typed times in that zone, and name
the zone by its city.

Here: `crashtech/views.py` (`render`), `crashtech/templatetags/crashtech_tags.py` (`ct_zone`)
BKM: FullStackBKM bffda95

## PM-6 · 2026-10-16 · Two doors to an irreversible action

**What happened.** Publishing results had its own gated screen, and the
generic "advance the lifecycle" button could also do it, skipping two of
the three things publishing must do.

**Rule.** An irreversible act has exactly one code path. Any other route to
it redirects there.

Here: `crashtech/views.py` (`event_advance`)
BKM: FullStackBKM bffda95

## PM-5 · 2026-10-16 · A refusal threw away work the person had already typed

**What happened.** A submission saved inside one transaction and raised on
the first problem, so ticking "it worked" too early rolled back the other
fields typed beside it.

**Rule.** Save what is valid, collect the problems, complain afterwards.
Refusing one thing never costs the person the others.

Here: `crashtech/submissions.py` (`save_submission`)
BKM: FullStackBKM bffda95

## PM-4 · 2026-10-16 · A seed that stops at "already exists" never delivers later additions

**What happened.** The demo event was seeded before challenges existed. The
seed skipped any event already present, so production would never have
received the challenges the demo depends on.

**Rule.** A seed adds what is absent, matched on a natural key, and never
touches what is present. Test it against the state production is actually
in, not a fresh database.

Here: `crashtech/management/commands/seed_crashtech.py`
BKM: FullStackBKM bffda95

## PM-3 · 2026-10-16 · Small web-security slips

**What happened.** Applying to an event happened on a page load (GET), so a
link prefetch could apply somebody; sign-up followed any `?next=` link,
including to another site.

**Rule.** Anything that changes data is POST only. Every redirect taken
from a request parameter goes through `url_has_allowed_host_and_scheme`.

Here: `crashtech/views.py` (`event_apply`), `crashtech/auth_views.py` (`signup`)
BKM: FullStackBKM bffda95

## PM-2 · 2026-10-16 · Screenshots and tests reading stale or contested servers

**What happened.** Screenshots came back identical after a fix because the
dev server was started with `--noreload` and was serving old code. Later, two
browser tests failed in the full regression because dev servers were
holding ports while it ran.

**Rule.** Take screenshots against an auto-reloading server on its own
port; stop your own dev servers before a full regression; when a fix does
not show, suspect the server before the code.

Here: this file
BKM: FullStackBKM bffda95

## PM-1 · 2026-10-16 · Agent tooling on Windows: heredocs and async

**What happened.** Shell heredocs carrying Python or HTML with quotes failed
again and again in Git Bash on Windows. Database calls made inside
Playwright's sync API failed with `SynchronousOnlyOperation`.

**Rule.** Write anything with mixed quotes to a file and run it, rather than
inlining it in the shell. In a screenshot script, do every database write
before entering Playwright, or set `DJANGO_ALLOW_ASYNC_UNSAFE` for that
script only.

Here: this file
BKM: FullStackBKM bffda95
