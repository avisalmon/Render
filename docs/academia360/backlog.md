# Academia360: Backlog

> Sprints and their status. Spec: [spec.md](spec.md). Data model:
> [data_model.md](data_model.md) (approved 2026-11-26). Design:
> [design/README.md](design/README.md). Process:
> [building_an_app.md](../building_an_app.md). Status words: `planned`,
> `in progress`, `built in dev`, `shipped`, `dropped`.

## The order

| Epic | What it delivers | Status |
| --- | --- | --- |
| **D. Design** | One deep direction (Campus IL leads), approved by Avi, rules in spec ch. 5 | in progress |
| **A. Foundation and the public front door** | The app, the data, the API, the agent's door, the import, and the public home and institution pages live on babook.co.il | shipped 2026-11-26, train T1126-191451 (0267727), live on babook.co.il; reviewed 2026-11-26 (style approved, phone pass A.6) |
| B. The rest of the public site | The program page, map and list, researchers, compare, comments and corrections, search (programs by field wait for data, Epic I) | shipped 2026-11-26, train T1126-191451 (0267727), live on babook.co.il; approved by Avi 2026-11-26 ("All ok") |
| C. People | Sign-in in the app's look, requests to join, approval queue, invitations, roles, admin overview | shipped 2026-11-26, train T1126-191451 (0267727), live on babook.co.il; approved by Avi 2026-11-26 ("All ok") |
| D2. Committee file and flow dashboard | Submissions, files, extracts, analysis, review form, dashboard | shipped 2026-11-27 morning, train T1127-073758 (96162b2), live; approved by Avi ("Ok. Push and cont") |
| E. Discussion, decision, letters, notifications | Threads, the chair's decision, letters with shared general sections, sending, the PDF, the bell | shipped 2026-11-27 10:55, train T1127-103925 (7958e06), after Avi's "Push" |
| **P. The institution page, read like a book; the reference in full** | The page rebuilt in Avi's order (status for the committee only, one paragraph, what matters to Academia 360, what they teach and how many, research that stands out, the story folded, compare at the bottom), a rich researcher page, a second reading of the reference (focus, metrics, publications, distinctions, student split, timeline), a coverage list in manage; no new facts for institutions without material | shipped 2026-11-27 18:42 (bc3f738), production replicated |
| F. Leader's workspace | Home, submit, KPIs, budget, 20%, letters | planned |
| G. Committee assistant | Model metadata, read-only queries, document index, super chat | planned |
| H. Leader's assistant | Policies, building the request, readiness view, KPI guidance | planned |
| **I.1 The first research pass** | The 12 empty institutions filled by public research, every fact with its link, landed by `load_research` | LIVE 2026-11-27 22:40 |
| **I.2 The recheck of every institution** | All 36 rechecked against public sources: corrections by row id, removals, more researchers (441 to 780), OpenAlex numbers in one central pass | LIVE 2026-11-28 10:25 (train T1128-101620; 9,183 rows replicated, 649 removed rows mirrored) |
| **I.4 Institutions outside the program** | The 10 institutions the CHE recognizes and ות"ת does not budget (Reichman, Ono, Netanya, Sha'arei Mishpat, Law and Business, Peres, the Israel Academic College, Shalem, Schechter, and the College of Management already here), shown with a red asterisk in the list and a red tag and one sentence on their page; no category of their own (Avi). Home's "who takes part", its count and the door to join list budgeted institutions only | LIVE 2026-11-29 (train T1129-070148; data replicated, production = dev) |
| **I.3 Formal sources for researchers** | Who works where confirmed from the university's official research portal (Pure, by OAI-PMH), the person's ORCID record, or a staff page on the institution's site; the page says which, with the link and date. Numbers from OpenAlex by exact ORCID | LIVE 2026-11-28 (train T1128-161555, production replicated and mirrored): 598 of 772 confirmed (portal 255, ORCID 225, staff page 118), numbers 557 to 618, 2 wrong-person profiles replaced |
| **Q. The leads' frame** (spec ch. 7) | The banner names Avi as a member of the follow-up committee; the bar in the lead's order (360 / events and outputs / institutions / the committee), researchers and search stay, after institutions; every public page education first, research second; "not eligible, not budgeted" wording; every budgeted institution takes part (the lead wins) | planned, after J's setup or beside it |
| **K. Events and outputs** (spec 7.2 #2-3) | The forum's calendar, past and coming; recordings, presentations and summaries attached to each, added by the committee or by the agent from the lead's mail | planned; data model §13 approved 2026-12-09 |
| **L. Teaching data from official sources** (spec 7.2 #5-7) | Re-harvest every institution from the CBS, the CHE's site and its own site, teaching first (students, graduates, fields); graduates' employment from avodata (Ministry of Labor); official wins over old research rows | planned; avodata's terms checked first |
| **M. Initiatives worth learning from** (spec 7.2 #8) | Institutions post or link what they did; browse by theme (practical experience first) | planned, after K and L; data model §13 |
| I. Enrichment at scale | Agent runs as a routine, health view | planned |
| J. Later | Mail bot, scheduler, English, open data | planned |

Every epic ships on its own through the release train and is useful to Avi
from the chat the day it lands.

---

## Epic D. Design (gate 4b, before any screen is coded)

| Sprint | Content | Status |
| --- | --- | --- |
| D.1 | Round 1: three directions on three screens. Rejected by Avi (2026-11-26): stat tiles, same buttons, a template in three colours | done, rejected |
| D.2 | Campus IL language studied, tokens recorded in design/README.md. Avi picked it as the lead (2026-11-26) | done |
| D.3 | **Round 2, one direction built deep:** the public **home page** (the program at a glance, the criteria, the participating institutions, how to find your way) and the public **institution page**, at computer and phone width, real content, no stat tiles, no people illustrations, the 360 motif as the shape language. Four artboards on a private canvas and in `design/round2/`. Avi judges at the epic review | built, awaiting Avi |
| D.4 | Rules that survive the mockup written into spec chapter 5 (tokens, type, radii, shapes, how numbers are shown, the committee room's restraint, RTL rules, the banner). Leader home and committee dashboard drawn in the same family | rules written (spec 5.1 to 5.4); the two private screens are drawn when their epics start |

## Epic A. Foundation and the public front door

Ends with: `https://babook.co.il/academia360/` showing the program home and
32 institution pages from real data, and Avi reading and writing that data
from this chat.

| Sprint | Content | Tests written first | Status |
| --- | --- | --- | --- |
| A.1 Skeleton and circles | Django app `academia360`; claim and edit the shared files through `train.py claim` (settings, urls); own base template with the pilot banner; own 403/404/500 composed into the project's handlers; the permission layer (`public` / `institution` / `committee` circles, roles and attributes from data model §1); models of §1 to §3 (people, program, institution as public knowledge); migrations; DRF viewsets with full CRUD for them, documented schema; portal registry entry; `conftest.py` that blanks the real OpenAI key from the first test | banner on every page; each circle wall crossed and refused; a leader of A cannot read a row of B through the API; anonymous reads public rows only; registry sweep (`tests/test_spr_13_1.py`) | built in dev, committed 1a86ddf (2026-11-26); `tests/test_academia360_a1.py`, 18 tests |
| A.2 Program side and the import | Models of §4 to §10 (participation, submissions, files in private storage, KPIs, budget, review, discussion, decision, letters, public talk-back, AI, audit) plus meetings and requests to join; their API with one write-policy table (`access.WRITE_POLICY`) and chair-only fields; private file views with an access log; `import_reference` one-time command over the reference folder: program, years, the 11 criteria, the review form's questions, mandatory KPIs, guidelines, institutions, participations, submissions and files, contacts, analyses, structured institution data, researchers, KPI sheets, allocations, the letters. Budget sheets are kept as files only (formats differ too much to read blind) | the import runs twice and the second run changes nothing; a row edited in the app survives a re-run; the real reference folder is read when present (skipped, never faked, where it is not); private files are not reachable under the public media URL; the circle walls on every program-side model | in progress; `tests/test_academia360_a2.py` |
| A.3 The agent's door | `ACADEMIA360_AGENT_TOKEN` (fails shut, constant-time; `academia360/agent_auth.py`), the token acts as the admin inside the app only; the narrow role endpoint `api/roles/grant/` (grant / revoke for an existing account, never create, never escalate; chair and reviewer as attributes); `ChangeLog.actor_kind`, `AgentRun` and the `X-A360-Run` / `X-A360-Reason` headers; `scripts/a360.py` CLI against dev and prod | refusals first: unset token, wrong token, no account to act as, the token outside the app, grant to a missing account, escalation fields ignored, a leader without an institution, the endpoint closed to a committee member; the happy path logs as `agent`; the CLI builds the same requests | built in dev; `tests/test_academia360_a3.py`, 11 tests |
| A.4 The public front door | The home page: the program in a few sentences, the five-arc criteria ring, what the program asks, who takes part (not-applied muted), the program's timeline, the three ways in; the institutions page with kind chips and search; the institution page from real rows (identity, the process box that shows steps and never content, what the institution published, researchers with dated metrics and verified links, units and programs, numbers with source, centers, timeline); plain search over institutions, researchers, programs and guidelines; sign-in, "no access" and error pages in the same look. Coded in the round-2 language before Avi's verdict on it (his instruction: finish the epic, review it whole) | screen contract at 320/360/375/390/412 and 1280 (`tests/test_academia360_screens.py`: edge, 16px fields, 44px targets, labels, contrast, banner first, content first on a phone); content and circle on the pages (`tests/test_academia360_a4.py`: who applied, the process box never shows a letter, filters, search, no stat tiles) | built in dev, looked at on real data at 390 and 1280 |
| A.5 Ship | The road for the data: the reference folder never leaves Avi's PC, so `manage.py replicate_to --base https://babook.co.il` pushes the dev rows (Django fixtures, in model order, never the audit, AI or people tables) and the private files through two token-only endpoints (`api/admin/replicate/`, which refuses a target that already holds institutions unless forced); the submitted files' storage is a private bucket when `ACADEMIA360_GCS_BUCKET` is set, else the private folder on the disk; Render env vars declared. Then: full app tests, `manage.py check`, the security sweep for what A created, `train.py ship --app academia360` on Avi's word, verify live, set the token in Render, replicate, and Avi reads prod from the chat with `a360` | endpoints closed to all but token and admin; a full target refuses without force; audit and people tables never travel; a file lands under its row's name and is served by circle; the command round-trips (`tests/test_academia360_a5.py`) | shipped 2026-11-26, train T1126-191451 (0267727), live on babook.co.il; token set in Render (the env-var change needed a deploy by hand, PM-105); 1919 rows and 108 files replicated the same evening |

Open points carried into A (answered as reached): data model §12 (1 to 6);
the admin overview's content (spec 2.6.7); official app or own product for
the "more on babook" menu.

## Epic A, after the review (2026-11-26)

Avi's verdict: the style is right ("הסגנון טוב אז תתקדם"); it did not open
nicely on his phone. A.6 answers that before B begins.

| Sprint | Scope | Tests | Status |
| --- | --- | --- | --- |
| A.6 The phone pass | The bar at phone width is two tidy rows (brand and sign-in, then the tabs); researcher links sit under the name, never across from it, and vanish when empty; the institution's English name, year and site as spaced spans; action pills may wrap; every public page read top to bottom on iPhone SE and Pixel 7 profiles and on the desktop | the screen contract gains the bar rule (PM-99); 7 screen and page tests green | built in dev |

## Epic B. The rest of the public site

Scope: spec 4.1 beyond the front door. Every sprint: desktop first, then
the phone pass of A.6 (both profiles, read top to bottom), then the
contract. What the data does not yet carry (programs by field, campuses,
year series, timelines) is left to Epic I rather than faked.

| Sprint | Scope | Tests | Status |
| --- | --- | --- | --- |
| B.1 The program | `/academia360/program/`: what the program is and its goals (the Program row), the eleven review domains with the five headline criteria in colour, the ten guideline sections readable in place, the five mandatory KPIs with how each is measured, the timeline, the official sources; the home links into it; guideline and criterion text searchable | page open to all; public-circle rows only; every section shows when its rows exist and hides when they do not; the search finds a guideline sentence | built in dev |
| B.2 The map and the list | `/academia360/institutions/` gains a map of the country (Leaflet 1.9.4 from cdnjs, OpenStreetMap tiles toned down by a CSS filter since CARTO's now want a key, markers by kind, a marker's popup links to the page) beside the list on the desktop and behind a "המפה" button on the phone, a region select next to the kind chips (which fold behind "סוג מוסד" on the phone, mistake 84), and the institutions' coordinates (`Institution.lat`, `lng`, `region`, seeded by city in the import; data_model §7 updated) | coordinates seeded idempotently for every city; the region filter; a page with no coordinates still renders; the map is a progressive layer (the list stands without JS) | built in dev |
| B.3 Researchers | `/academia360/researchers/` across institutions (filter by institution and kind, search by name and area, grouped by area words) and `/academia360/researchers/<slug>/` with the profile, dated metrics, links, unit and institution; the institution page links each name | public rows only, `verified` shown, the metric's date and source on the page, an unknown slug is the app's own 404 | built in dev |
| B.4 The institution page, completed | Collaborations and research centers as sections; metrics as sentences with year and source (one year, no chart; the chart arrives with the year series in Epic I); a "compare" link; comments and corrections entry points (B.5) | sections appear only with rows; sources on every number | built in dev |
| B.5 Talk back | Signed-in visitors comment and like on an institution's page and a researcher's page, and propose a correction on any fact (a short form: what is wrong, the right value, the source); `/academia360/me/` lists one's own proposals and their status; anonymous visitors see the comments and a sign-in invitation; the committee's and admin's decisions on corrections stay in the API (C and D2 build their screens) | anonymous cannot post (401/redirect), a signed-in person posts and sees their own status, a chair's decision shows on the proposer's page, every write in the ChangeLog, dir="auto" on typed text | built in dev |
| B.6 Compare | `/academia360/compare/?a=&b=&c=`: two or three institutions side by side on public facts: kind, city, founded, participation, student and faculty numbers with year, units, programs, researchers, collaborations; chosen from the list page | two and three, a missing slug ignored, numbers with their year, nothing from the institution or committee circles | built in dev |
| B.7 Search and the epic's end | Plain search widened to programs, researchers, guideline and criterion text, grouped by kind with counts; then the epic's end: the full app suite, `manage.py check`, the security sweep for what B added, bkm_drift, the review with Avi | search finds each kind; nothing private in results for anonymous; the whole suite green | built in dev; epic end 2026-11-26: 110 tests, check clean, sweep done (PM-100), drift clean |

Data flags for Epic I (seen while building B.3, not fixed by hand; the
rows are the truth and the fix is an enrichment run from the chat):
the reference's researcher import put a person's role into `areas` or into
a `Unit` ("President | Visual Communication", "פרופסור חבר"), and read a few
HTML headings as people ("🎨 אמנות חזותית ואיור" at Bezalel); 39 of 219
researchers carry a metric, 84 a link; `StudyProgram.field` is empty for
all 29 rows; `InstitutionMetric` has one year per key, so no series.

## Epic C. People

Spec 2.2 to 2.6, 4.5 and 4.8. The rule the whole epic stands on (methodology
53 and 55): every path that gives a person access goes through one function
in `academia360/people.py`, which writes the rows, logs the change and sends
the one mail, and a screen says "sent" only from the backend's own count.
The admin's screens live under `/academia360/manage/` (not `/admin/`, which
is Django's). Admin screens are drawn in the committee room's restraint
(spec 5.3): greys, dense rows, flat tables, no arcs.

| Sprint | What it delivers | Tests | Status |
| --- | --- | --- | --- |
| C.1 Ask to join | `/academia360/join/`: a signed-in person asks to be a program leader (their institution and title) or a committee member (who they are), with a message; anonymous visitors sign in first and come back; one open request per kind; the request is mailed to the admin; `/me/` shows the person's roles and requests with their status; the home page's doors and the sign-in page point at it | anonymous redirected and returned; a request lands and one mail leaves; a second open request of the same kind is refused; `/me/` shows status; a stranger's request never shows | built in dev (`tests/test_academia360_c1.py`, 5) |
| C.2 People, one function per act | `people.py`: grant and revoke a role, set and clear chair and reviewer, link a leader to an institution, approve or decline a request; each writes, logs and mails through `mail.py`; `RoleGrantView` and the CLI call the same functions; `POST api/admin/requests/<pk>/decide/` for the chat; a plain PATCH of a request's status through the generic API is refused with the pointer | a mail per path, counted; the backend refusing reads "not sent"; approve grants the role and mails the person; decline mails the word; the API refusals | built in dev (`tests/test_academia360_c2.py`, 8; the role API's a3 tests still pass) |
| C.3 Invitations | Invite by email a person who has no account: an `Invitation` with a token and a 14-day life, mailed with its link; the link page offers Google sign-in or a password account in the app's look (made only from a valid invitation, email fixed to the invited one); ownership first (the person who redeemed it may open it again), validity second; redeeming grants the role through C.2 | owner's second visit is a no-op; a stranger's is refused; expired refused; the account is made with the invited email and no flags; the role lands and the admin is told | built in dev (`tests/test_academia360_c3.py`, 6; migration 0004 adds `accepted_by`, `title`) |
| C.4 The admin's people screen | `/academia360/manage/people/`: the queue of open requests (approve, or decline with a word), everyone with a role grouped (admins; committee members with chair and reviewed institutions; leaders by institution with title), grant by email, invite, revoke, mark chair, assign a reviewer; every form posts to C.2 | admin only (committee and leaders get "no access"); each form through the browser once; the screen contract at every width | built in dev (`tests/test_academia360_c4.py`) |
| C.5 The admin overview | `/academia360/manage/`: people and roles in a sentence, institutions with and without a leader, participations by state, what is waiting on whom (open requests, open corrections, submissions with no review yet), what the public sent in lately with "hide" on a comment, what the agent did lately (`AgentRun`), AI spend today; the bar shows "ניהול" to the admin. Built to spec 4.5 as written; Avi's own words on it were cut off and he confirms or changes it at the epic review | admin only; every number read against the seed; hide works and is logged | built in dev (`tests/test_academia360_c4.py`); the bar shows ניהול to the admin as a yellow tab |
| C.6 The epic's end | The screen contract for every new screen, the whole app suite, `manage.py check`, the security sweep for what C added (forms, mails, the signup door, redirects), bkm_drift, the review with Avi | the whole suite green | done 2026-11-26: 134 app tests green (110 + 24 of Epic C), screen contract at six widths, check clean, sweep clean, drift clean, PM-103 landed (BKM 062c4a2); approved by Avi 2026-11-26 ("All ok"), shipped 2026-11-26, train T1126-191451 (0267727), live on babook.co.il |
| C.7 Find a person; ask from home (Avi, 2026-11-29) | In `/manage/people/`: search any account by name or email, a part of either (every word matches email, username, first or last name, or the comment name); each result shows the roles held, a waiting request, and a form to give a role there (role, institution, title), back to the same search. On the home page, a strip for every signed-in person: ask to be a committee member or a program leader (to `/join/`), or the request waits, or the role is held; admins see none | search by part of name, Hebrew words, comment name, email; admin only; grant from a result returns to the search; strip states per role | LIVE 2026-11-30 (train T1130-034427, `tests/test_academia360_c7.py`, 5) |

## Epic D2. The committee's file and flow dashboard

Spec 4.3 (the flow dashboard, an institution's file, review, the analysis),
4.7 (extraction), 5.3 (the committee room's restraint). Everything under
`/academia360/committee/`, committee only (a leader gets "no access"; the
leader's own workspace is Epic F). Discussion, decision and letters are Epic
E; "compare across institutions" waits for the budget and 20% rows, which
the import did not have (0 `TargetChoice`, 0 `BudgetLine`), and lands with E
or F. The data the room opens on day one: 28 proposals, 81 files, 24
analyses with 362 findings, 27 letters, 34 review questions under 11
criteria, 0 reviews.

Decisions taken while planning (2026-11-26 evening, to raise at the review):
the committee member's door is a teal "הוועדה" tab; the admin keeps the
yellow "ניהול" tab and reaches the room from the overview (six tabs do not
fit a 320px phone). PDF text comes through PyMuPDF: measured on four real
submitted PDFs, pypdf returned one of them with every Hebrew word reversed,
PyMuPDF read all four in order, five to ten times faster. Extraction runs
on the server that holds the files (a token endpoint and `a360 extract`),
never by shipping text from the PC.

| Sprint | What it delivers | Test first | Status |
| --- | --- | --- | --- |
| D2.1 The flow dashboard | `/academia360/committee/`: every institution of the round on one screen, a row each: kind, state, the latest submission and its files, the reviewers, reviews done of expected, the analysis (none / draft / confirmed), the decision, the letter (none / draft / sent, with its link); "waiting for me" first; filter by state, reviewer, kind, mine. A table on a computer, two-line rows on a phone. The "הוועדה" tab for committee members; the admin overview links to the room | closed to the public and to a leader (403), open to a member; a row per applied institution reading the seed; the reviewer's unfinished review counts as waiting for them and for nobody else; each filter narrows; the tab shows for the member and not the leader | built in dev 2026-11-26; `academia360/committee.py: board`, `templates/academia360/committee/board.html`; `tests/test_academia360_d1.py`, 5 tests |
| D2.2 An institution's file | `/academia360/committee/<slug>/`: participation and allocation, contacts, every submission with its files (open in the browser, download, the extracted text), the structured extracts that exist (graduate profile, standard, plan programs, components by criterion, governance, institutional KPIs with their values by year, 20% basis, budget, commitments, community share; an empty part says so), the analysis read by criterion, the reviews and their state, the letter and its file; links to the public page and back to the board | closed to a leader of that very institution; every section renders from the seed; a file link is the private view; the letter file link only when the file exists; a submission without an analysis says "אין ניתוח" and offers to write one | built in dev 2026-11-26; `committee.py: file`, `committee/file.html`; `tests/test_academia360_d2.py`, 4 tests |
| D2.3 Extraction | `academia360/extract.py`: PDF (PyMuPDF), DOCX (its XML), XLSX (`xlsx.py`) into `extracted_text`, with `extracted_at` and a note (pages, sheets, "no text", "unsupported", the error); on upload through the API; `POST api/admin/extract/` (token or admin) takes the files without text, a few at a time; `a360 extract`; `/academia360/files/<pk>/text/` shows the text beside the file for whoever may open the file; the admin overview counts files without text | each format from bytes built in the test; an empty PDF says "no text"; an unknown extension is noted, never raised; the endpoint is closed to a member; the text view follows the file's circle; the CLI builds the call; the overview number reads the seed | built in dev 2026-11-26; `academia360/extract.py`, migration 0005 (`extracted_at`, `extraction_note`), `api.py: ExtractView` and extraction on upload, `a360 extract [--count]`, `/files/<pk>/text/`; ten files per call (a real batch of 81 took 200 s on the PC); in dev 66 of 81 files have text, 14 are scans and one is `.ods`; `tests/test_academia360_d3.py`, 8 tests |
| D2.4 The review form | `/academia360/committee/review/<submission>/`: my review of this submission, created on first open (and the submission moves to "under review"); the form question by question under each criterion: the mark (yes / partly / no / not relevant), main points, notes for improvement, an overall note; save as I go, mark done, reopen; progress on the board; the other reviewers' answers side by side once mine is done, or always for a chair | opening creates one review per member; saving keeps answers; done sets the time and shows on the board; another member's answers are hidden until mine is done and shown to a chair; a leader is refused; every save is logged | built in dev 2026-11-26; `academia360/reviewing.py` (my_review, save_review, others), `committee/review.html`; an answered package ("responded") never waits for a review; `tests/test_academia360_d4.py`, 4 tests |
| D2.5 The analysis | `/academia360/committee/analysis/<submission>/`: the one shared analysis of a submission: summary, and under each criterion the findings, strengths and challenges, one per line, saved back as rows (a removed line removes its row); "confirmed" by a member; an AI draft shows as such (the flag exists for Epic G) | the seed's findings come back as lines; editing one line changes one row; removing a line deletes it; a new criterion block creates rows in order; confirmed and author are kept; logged; a leader refused | built in dev 2026-11-26; `reviewing.py: save_analysis, analysis_blocks`, `committee/analysis.html`; confirming an AI draft drops its flag; `tests/test_academia360_d5.py`, 3 tests |
| D2.6 The epic's end | The screen contract for every new screen at six widths (a member and the admin), the whole app suite, `manage.py check`, the security sweep for what D2 added (the private text view, the token endpoint, forms, the safe filter), bkm_drift, the post-mortem, the review with Avi | the whole suite green | done 2026-11-26 night: 151 app tests green (24 new), screen contract at six widths with seven new screens (three contract findings fixed: the checkbox as a 44px target, links on the room's grey at 5:1, a hidden legend that widened the phone page), check clean, sweep clean, drift clean, PM-106 (BKM a4bc52c); Avi 2026-11-27 morning: "Ok. Push and cont"; the first train (T1127-072834) failed on PyMuPDF missing from the train's own env (PM-107, mistake 82, BKM 72b2fcf; `train.py` now installs changed requirements); shipped by the next train, T1127-073758 (96162b2), live on babook.co.il |

## Epic E. Discussion, decision, letters, notifications

Spec 4.3 (Discuss, Letters, Reviewing the letters), 4.4 (Decide, Send
letters), 4.7 (the letter as a PDF), 4.8 (notifications: mail and a bell).
Started 2026-11-27 morning on Avi's "Push and cont" after Epic D2. Left out
on purpose: meetings and summaries (spec 4.3) wait for the AI summary of
Epic G, which is what makes a meeting row worth a screen; "compare across
institutions" still waits for the budget and 20% rows (Epic F).

Decisions taken while planning (2026-11-27, to raise at the review):

- A decision changes nothing the institution can see: the participation's
  status stays, and only the sending of the letter moves the submission and
  the participation to "responded" (spec 2.6.5: the leader sees the letter
  and nothing else of the result).
- Comments on a letter draft are a committee thread tied to the submission
  under a fixed title, shown inline under the draft; no new table.
- Notifications are a new table, `Notification` (user, kind, title, url,
  actor, read at), the bell of spec 4.8; data_model.md section 10 gets the
  row. Mail goes only where 4.8 lists it; the bell gets everything.
- Mentions are ticked from the list of members under the post, not parsed
  out of the text: Hebrew names have spaces in them.
- The PDF is ReportLab with the Heebo font already in `static/fonts/` and
  python-bidi, the way the breakout kit does it (a reference, not an import;
  rule 2). It is written into the letter's file at sending time unless a
  signed file was uploaded, and can be previewed on the fly before that.
- The specific sections of a letter can be drafted without AI, from the
  analysis's challenges and the done reviews' notes for improvement, one
  section per criterion; the AI first draft of spec 4.3 comes with Epic G
  through the same door.

| Sprint | What it delivers | Test first | Status |
| --- | --- | --- | --- |
| E.1 Notifications | `Notification` model and migration; `academia360/notify.py`: one function per event (a submission arrived: the committee, with the institution's reviewers told a review waits for them; a reviewer assigned to an institution with an open submission; a letter sent: the institution's leaders; a decision recorded: the admin; a correction proposed: the admin and the chairs; mentioned in a discussion; a new post in a thread I am in), each writing bell rows for everyone but the actor and mailing where spec 4.8 says; the bell in the bar for every signed-in person with the unread count; `/academia360/notifications/`: the list, newest first, unread marked; following an item marks it read; "mark all read"; the API route lists one's own only | a row per person, never the actor; the mail count is the backend's; the bell shows the count and nothing when zero; following marks read and redirects inside the app only; another person's rows are hidden from the API; the admin sees all | built in dev 2026-11-27; `academia360/notify.py` (tell + one function per event + the three views), migration 0006, `templates/academia360/notifications.html`, the bell in `base.html`; the arrival fires from the API's create and update of a Submission, the reviewer's from `people.set_attribute`, the correction's from `talk.correct`; `tests/test_academia360_e1.py`, 8 tests |
| E.2 Discussion | `/academia360/committee/discuss/`: the round's threads (about the program, about a submission), newest activity first, a form to open one; `?sub=<pk>` narrows to one submission's threads and opens the form on it; `/committee/discuss/<pk>/`: the thread, its posts as sanitized markdown, reply, edit my own post (stamped), mentions ticked from the members; the file lists each submission's threads | closed to the public and to a leader; a thread with a mention notifies and mails the mentioned; a reply notifies the thread's earlier people and not the author; only the author (or the admin) edits a post; a script in a post is stripped; the file shows the thread | built in dev 2026-11-27; `academia360/discuss.py`, `committee/discuss.html`, `committee/thread.html`, `committee/_mentions.html`; posts render through `text.render_markdown` (nh3); a reply form may say `next` (inside the app) for the letter page; `tests/test_academia360_e2.py`, 5 tests |
| E.3 The chair's decision | `/committee/decide/<submission>/`: the chair's (or the admin's) form: outcome, approved amount, conditions; one decision per submission, re-recorded in place; logged field by field; the admin is told; the board and the file link to it for a chair and show it to everyone | a member is refused, a chair records, the admin records; a second record changes the row and logs the change; the amount accepts "5,000,000"; the admin's bell and mail | built in dev 2026-11-27; `academia360/deciding.py`, `access.chair_only`, `committee/decide.html`; the board's decision cell is the chair's link, the file's row too; `tests/test_academia360_e3.py`, 4 tests |
| E.4 The letter | `/committee/letters/general/`: the round's general sections, written once (title, body, order; add, edit, remove); `/committee/letter/<submission>/`: the draft, made on first open with the addressee from the primary contact and every general section attached: addressee, the general sections ticked on or off, the specific sections (one textarea each, an empty one to add), a closing; "draft from the reviews" fills the specific sections from the analysis's challenges and the done reviews' notes, a section per criterion; the comments thread inline; the history (who changed what, from the ChangeLog); preview as a PDF | a general section edited once changes every draft that uses it; first open makes the draft with the addressee and the general sections; unticking removes a section row; "draft from the reviews" writes a section per criterion that has material and nothing for one that has none; an emptied section is deleted; the history lists the changes; a leader is refused | built in dev 2026-11-27; `academia360/letters.py` (general_sections, save_general, letter_of, drafted_specific, apply_draft, save_letter, compose, history), `academia360/letter_pages.py` (general, draft), `committee/letters_general.html`, `committee/letter.html`; the comments are the submission's thread "הערות על טיוטת המכתב" (discuss.letter_thread); `tests/test_academia360_e4.py`, 6 tests |
| E.5 Sending, the letter page, the PDF | `academia360/letter_pdf.py`: the letter as an A4 PDF (header, date, addressee, subject, sections, closing, the pilot line on every page); "send" for a chair or the admin: sent at, sent by, the PDF into the letter's file unless a signed file is there, the submission and the participation to "responded", the institution's leaders told and mailed with the link; `/academia360/letters/<pk>/`: the letter as a page for the committee always and for the institution's leaders once sent, with an access log row; `/letters/<pk>/pdf/` on the fly under the same rule | a member cannot send; sending stamps, files a PDF that opens, moves the statuses, notifies and mails the leaders; before sending the leader gets "no access" and after it reads the page; a leader of another institution is refused; the PDF holds the addressee and the sections; an uploaded signed file is kept | built in dev 2026-11-27; `academia360/letter_pdf.py` (compose first, draw second; Heebo + python-bidi; the pilot line and the page number on every page), `letters.send`, `letter_pages.page` and `.pdf`, `templates/academia360/letter.html`; `/letters/<pk>/` and `/letters/<pk>/pdf/` follow `access.can_see` (the sent letter opens to the institution through `INSTITUTION_Q`); `tests/test_academia360_e5.py`, 4 tests |
| E.6 The epic's end | The screen contract for every new screen at six widths (a member, a chair, a leader), the whole app suite, `manage.py check`, the security sweep for what E added (posts as markdown, the mention list, the mail bodies, the redirect after "go", the PDF route), bkm_drift, the post-mortem, the review with Avi | the whole suite green | done 2026-11-27 morning: the app suite green (162 collected by `tests/test_academia360_*`, 27 new in E plus one for the child-process readers), the screen contract green at six widths with ten new screens (findings fixed on the way: the bell and the account on one line at 320px, a bell never under 40px, an 18px link out of a heading, two classes the sweep caught), check clean, sweep done (markdown through nh3, mentions validated against the member list, `next` and the bell's redirect through `url_has_allowed_host_and_scheme`, the PDF route behind `can_see` with an access-log row, Notification creation admin-only through the API), drift as before plus the new headings, PM-107 (train requirements), PM-108 (the 502 on extraction, readers in a child), PM-109 (epic end) all landed in FullStackBKM; dev screenshots at 320/412/1280 read; Avi 2026-11-27 10:20: "Push"; the first train (T1127-102056) failed on the bell test, newest-first with two rows in one clock tick (PM-111, mistake 86, BKM 8f511d9; Notification orders by `-created_at, -pk`, migration 0007); shipped by T1127-103925 (7958e06, deploy success, live 10:55 after a second deploy of the same commit from breakout's render.yaml line); production extraction then run by the agent script two files at a time: 81 files, 66 with text, 14 scans without a text layer, one .ods unsupported, no 502 |

## Epics F to J

Written as sprints when their turn comes; their scope is spec chapter 4 and
the order is spec chapter 6.

## Epic P. The institution page, read like a book; the reference in full

Avi, 2026-11-27 noon, after seeing the live page: "when I go into an
institute I want it to be very very clear to read." The order he gave, top
to bottom: the name on the right and the status on the left, the status
for committee members only; one big paragraph (where it is, what it
teaches, what its research is known for); public material that matches
what Academia 360 cares about (graduate image, vision, special programs),
clean, with links; the main professions with student numbers per domain;
research that stands out (prizes, leading researchers) that opens to rich
pages; compare out of the front, into a menu. Two content rules: first,
everything his October 2025 research holds finds its place on the site;
second, nothing is added for an institution we have no material for: it
stays an honest placeholder, and a management list says which institutions
are empty, so that two later jobs (recheck the existing, fill the empty)
have a list to work from. Fresh deep research per institution is a
separate job (Epic I), by me or by someone else.

What the check found before planning (2026-11-27): 24 of 36 institutions
have research pages in the reference (an overview page and a researchers
page each; 5 also have a structured file); 12 have nothing (the music
academy, Achva, Western Galilee, Hadassah, College of Management, Carmel,
Oranim, Kaye, Orot, Gordon, David Yellin, the Hebrew University). The first
import kept researcher names, areas and links and lost focus, h-index,
citations, publications and distinctions (0 of 219 researchers have a
metric in production); the overview pages became 147 short sections, 103 of
them "other"; the timeline matched nothing; one institution has an identity
paragraph. The pages do not share one markup (each was generated on its
own), so the second reading goes by meaning, not by class names.

Decisions taken while planning (to raise at the review):

- The status card shows participation, letter and next step to committee
  members and the admin; the public sees no status at all, not even "took
  part" (Avi: "any other random user just sees public information").
- The one paragraph is written by a model from the institution's own
  reference overview page and nothing else, marked with that source and
  date; an institution without a page gets no paragraph. It is the only
  model call in this epic, one per institution, once.
- New tables: Distinction (a prize or honour, of a researcher or of the
  institution), UnitEnrollment (students per faculty or school, with the
  share), and PublicDocument grows a kind, a summary and the criteria it
  speaks to. Institution grows a tagline and a research status (none /
  imported / rechecked, with a date and a note) for the coverage list.
- Numbers stay in sentences and rows, never tiles (spec 5).
- Pass-1 rows reach production by replication of the public-knowledge
  models only (a `--models` option), after the code ships.
- Found on the way (PM-113): the first import had read the pages by class
  names and kept little; the second reading goes by meaning, with a tag
  walk, and fills only what is empty, so it ran over the first without
  harm. Beit Berl's people page lists research areas, not people, so it
  is the one "partial" institution; 44 area headings the first import had
  taken for researchers are turned off (verified=False), not deleted.
- Researcher gets a `position` field (migration 0009). Publications keep
  their venue and year; a year already inside the venue is not repeated.

| Sprint | Content | Tests written first | Status |
| --- | --- | --- | --- |
| P.1 Data model | Distinction, UnitEnrollment, PublicDocument's kind / summary / criteria / source / verified, Institution.tagline + research_status / research_as_of / research_note, new ProfileSection kinds; migration; API routes and write policy; data_model.md §3 | the API lists and writes the new rows under the same rules as their neighbours |done 2026-11-27 noon: migrations 0008 and 0009 (Researcher.position), 3 tests |
| P.2 The second reading | `import_reference` reads the people pages by meaning (a card is a heading with a title; unit, focus, h-index and citations with ~, bio, publications, links incl. homepage, prizes) and the overview pages (tagline, hero facts as metrics, students per faculty, timeline, section kinds, prize sections); fills only what is empty; `--identity` writes the one paragraph from the page's text through the model | two small pages in two vocabularies parse to the same rows; a second run changes nothing; a filled field is never overwritten; the real folder, when present, yields at least the counts we measured |done 2026-11-27 afternoon: `reference_pages.py` (a tag walk, not a regex; a label is words only; a prize is a badge-like line), `reread.py`, `reread_reference` command; landed in dev: 116 new researchers (291 verified, 44 area headings turned off), 306 publications, 214 metrics, 107 timeline rows, 45 faculty splits, 18 distinctions, 19 taglines, 23 paragraphs for $0.01 (gpt-4o-mini); second run: 0 changes; 6 tests |
| P.3 The page | Avi's order; status for the committee only; one paragraph; "what matters to Academia 360" from PublicDocument (hidden when empty); what they teach and how many (units with their share and count); research that stands out (distinctions, researcher cards); the story folded under "read more"; compare at the bottom and on the list page; an honest line when the institution has no material yet | the public sees no status and a member does; sections hide when empty; the compare link is not in the hero; no stat tiles; the b3/a4 assertions updated |done 2026-11-27 afternoon: `institution.html` rewritten in Avi's order, `<details>` folds for the story, compare in a tools line at the bottom; a4 test turned around; 4 tests |
| P.4 The researcher page | Focus and bio, metrics with dates, publications, distinctions, links, colleagues; a page with nothing says so | a rich page shows all of it; an empty one says what is missing |done 2026-11-27 afternoon: `researcher.html` rewritten; publications and prizes section; 1 test (in p3) |
| P.5 Coverage | `/academia360/manage/coverage/`: a row per institution with what it has (paragraph, sections, researchers, with metrics, publications, split, timeline, documents, distinctions), a state (empty / partial / rich), the research status editable in place, filters; the same through the API for the chat | the list counts right; the admin only; setting a status is logged |done 2026-11-27 afternoon: `coverage.py` (page, set, API view), `manage/coverage.html`; dev: 12 empty, 1 partial (Beit Berl: an areas page, no people), 23 rich; 3 tests |
| P.6 Epic end | `replicate_to --models`; the screen contract for the new screens at six widths; suite, check, sweep, drift, post-mortem; the review with Avi; after his push: replicate the pass-1 rows to production | | done 2026-11-27 evening: `--models` with its test; screen contract green at six widths with four new screens (findings fixed on the way: a document title link too short to tap, the institution tag on the researcher page as a short link, the coverage table past the phone's edge, now a stack of labelled cards under 700px, two dynamic class names); class sweep clean; check clean; drift as before; PM-113 (BKM d03590c, mistake 99); dev screenshots at 390/1280 read; Avi 2026-11-27 18:20: "Ok..push"; carried by the breakout chat's train T1127-181834 (bc3f738, live 18:42 after the second deploy of the same commit); then `replicate_to --models` of the 15 public-knowledge tables, 1,676 rows: production went from 1 rich / 23 partial / 12 empty to 23 rich / 1 partial / 12 empty, 291 researchers, 306 publications, 45 splits, 24 paragraphs; live pages checked |

---

## I.1 The first research pass (the 12 empty institutions)

Avi, 2026-11-27 evening: "do them all and make it rich, correct and
interesting." The second of the two later jobs from Epic P (fill the
empty); recheck of the other 23 is still open.

- Research outside the app: one agent per institution, one brief
  (scratchpad, not committed), one JSON file each with a URL per fact; prose
  in Hebrew, no em dashes; researchers' h-index, citations and top works
  from OpenAlex, matched by affiliation only.
- `academia360/research_load.py` + `manage.py load_research FILE_OR_FOLDER
  [--only] [--dry-run]`: fills only empty fields, adds only missing rows,
  drops what does not fit (unknown kinds, non-http links, years out of
  range, Scholar links), source line "מחקר ציבורי, נובמבר 2026 · domain",
  as_of 2026-11-27, research_status imported with the gaps in the note, an
  AgentRun.
- Review before landing removed: a counted faculty number and a counted
  program number (Western Galilee), a year given to an undated total
  (Kaye), two timeline years inferred from page dates (Orot), a vague
  Turing line and a QS rank that matches no table (Hebrew University), a
  vague 1967 prize (Gordon); Yonath's Nobel line says graduate, Einstein's
  gets 1921.
- Found on the way: Carmel Academic Center was closed by the CHE in 2017
  (its page says so); Hadassah Academic College is called המרכז האקדמי הרב
  תחומי ירושלים since February 2025 (name left for Avi to decide).
- Researcher slugs are unique site-wide now (PM-115); a long prize list
  shows ten and folds the rest; an OpenAlex link reads "OpenAlex".
- Dev result: 1,616 rows; coverage 33 rich, 3 partial, 0 empty (Carmel and
  Gordon have no metrics; Beit Berl as before). OpenAlex's free daily
  budget ran out during the run: publications for Achva, Western Galilee
  and part of Gordon, Oranim, Kaye and Orot wait for a backfill after the
  reset.

| Sprint | Content | Tests written first | Status |
| --- | --- | --- | --- |
| I.1 Load and land | loader + command, review pass, land in dev, render every page | lands with source and drops what does not fit; a second run adds nothing and keeps an admin edit; coverage reads rich and the command records a run; one name at two institutions gets two addresses | built in dev 2026-11-27 evening; 4 tests |
| I.1b OpenAlex backfill | publications and metrics for people the agents could not reach, by stored OpenAlex id or a sure affiliation match | | done inside I.2 (the central OpenAlex pass) |


## I.4 Institutions outside the program

Avi, 2026-11-28: find the academic institutions ות"ת does not budget, like
Reichman; then: "not a category, maybe an asterisk or red, and say it on
the institution page".

- The list: the CHE institutions page marks each "מוסדות לא מתוקצבים"; CHE
  table 8 for 2024/25 lists the same 10 (58,833 students); the Knesset
  Research Center (2022) and Kohelet (2023) count 10 as well.
- Left out on purpose: the 14 colleges of education the Ministry of
  Education budgets (public, not private), foreign branches (the CHE says
  they are not Israeli institutions), and closed or merged ones (Or Yehuda,
  Society and the Arts, Carmel, Lander, WIZO Haifa).
- Each new institution: identity paragraph, tagline, city and map pin
  (approximate), website, founding year (secondary sources), and the
  2024/25 student numbers from CHE table 8 as InstitutionMetric rows.
  The College of Management's numbers brought to 2024/25 too.
- No model change: `Institution.budgeted_by_vatat` already existed.
  Tests: `tests/test_academia360_i4.py`.
- I.4b, filled (Avi, 2026-11-29: "and fill them with content"): one research
  agent per institution on the I.1 brief plus an addendum (never claim the
  program; researchers by ORCID; every researcher on a current staff page).
  Review removed self-reported undated rankings (Peres, Netanya, Ono, Law and
  Business ICC), a bar-exam head count, a newspaper listing and a paragraph
  that rested on sponsored content (Israel Academic College). 1,212 rows
  landed in dev; 83 of 85 researchers confirmed (ORCID 43, staff page 40).
  Sha'arei Mishpat moved to Ra'anana (the college site). On these pages the
  documents heading reads "תעסוקה, הוראה וקהילה, במילים של ..." and the
  committee box never shows. OpenAlex numbers for 28 people wait for the
  daily limit (a backfill by ORCID).

## I.3 Formal sources for researchers

Avi, 2026-11-28: "Don't we have a better formal source? ... Figure it out
and get reliable info."

- Seven universities (Tel Aviv, Technion, Hebrew U, Ben-Gurion, Haifa,
  Bar-Ilan, Ariel) run an official Elsevier Pure portal. Its pages sit
  behind a bot check, but its OAI-PMH endpoint is the machine interface it
  offers for harvesting: the persons set is the official roster with each
  person's profile link. 254 of our 272 university researchers are on it.
  Some rosters are partial (the Technion's lists 595 people), so absence
  proves nothing and hides nobody.
- ORCID (public API, no key): a name search must give exactly one record
  at this institution, or the stored ORCID link is used; then its
  employments must show a current position there (no end year, or one in
  the future).
- A stored staff link on the institution's own domain counts only if the
  page loads now and names the person (certificate checking stays on).
- Numbers: OpenAlex asked by exact ORCID (50 per request). Two profiles an
  earlier name match had taken were another person and were replaced.
- `Researcher.affiliation_source / _url / _as_of` (migration 0010),
  `academia360/affiliation.py`, `manage.py confirm_affiliations`, link
  kind `portal`. A stronger source is never downgraded.
- Not confirmed by any source: 174, mostly at colleges with no portal and
  few ORCID records; listed for review, nothing hidden. Four people whose
  ORCID says the position ended in 2025: for review.

## I.2 The recheck of every institution

Avi, 2026-11-28: "go over all existing institutes and reinvestigate
everything to see that the information that we have is, first of all,
correct... find more interesting professors and researchers for each one."

- Each agent got what the site holds for its institution (every row with
  its id) plus OpenAlex's most-cited authors there as a hint, and wrote
  corrections (one field of one row, quoting the stored value), removals
  and additions. A pilot (Tel Aviv, Kinneret, Tel-Hai) first, then the rest.
- `academia360/research_recheck.py` + `manage.py recheck_research
  FILE_OR_FOLDER [--only] [--dry-run]`: a correction lands only while the
  stored value is the quoted one; plain fields only (no ids, slugs, flags,
  bookkeeping); a person or program may move to a unit of the same
  institution, by name; removals hide where a flag exists and delete
  otherwise; additions through `land`; order corrections, additions, moves,
  removals; every change in the change log under one run; the institution
  reads "rechecked" with a note of counts and gaps.
- OpenAlex centrally, not from the agents: one filtered list per
  institution (1 credit each, a text search costs 10), names matched
  exactly within that list or by a stored id, top five works for people
  with fewer than three. About 600 of the 1,000 free daily credits.
- What the recheck found: most of the October reference import was
  invented. Researchers who do not exist, headings and projects loaded as
  people, academic ranks loaded as faculties, invented prizes, papers,
  datasets, partners and grants, wrong fields for real people, wrong
  founding years and rankings. The 177 h-index and citation numbers from
  the reference were removed (a quarter were far from OpenAlex; the rest
  were rounded guesses).
- Held for Avi: Tel-Hai's new name and university status (from 2026/27),
  Hadassah's new name, Carmel's active flag (closed 2017), Rishon's
  budgeted-by-VATAT flag (the college is not state-funded), one Hebrew
  spelling made by transliteration only (Ariel).
- Dev result: 36 rechecked, 35 rich, 1 partial (Carmel); 780 researchers,
  557 with fresh OpenAlex metrics, 2,771 publications. Prod needs the
  removals mirrored too: replication adds and updates rows, it never
  deletes.

| Sprint | Content | Tests written first | Status |
| --- | --- | --- | --- |
| I.2 Recheck | applier + command, pilot, 21 agents, review and land per file, OpenAlex pass, sweep of old metrics and names | quoted corrections only, locked fields and other institutions out of reach; removal hides or deletes; logged under one run, dry run leaves nothing, a second run changes nothing; a move to a named unit before the wrong unit is removed | LIVE 2026-11-28 (T1128-101620); 4 tests |


## After the leads' meeting (2026-12-08): Q, K, L, M

The program's lead at the CHE and a fellow committee member now set the
direction (spec chapter 7). Order (Avi, 2026-12-09; spec 7.6): the people step (C.3/C.7, live) and the two made committee members; Q (small, on existing data); J, the mail bot for the two of them; K (her first use of the site); L; M. F's reporting form
waits for the committee's decision on the reporting standard (February);
G gains the per-institution AI summary; J's mail bot for the lead comes
after her two rounds of comments on [spec_for_leads_he.md](spec_for_leads_he.md).

| Sprint | Content | Tests written first | Status |
| --- | --- | --- | --- |
| Q.1 Banner | "אתר פיילוט שנבנה על ידי חבר ועדת המעקב, אבי סלמון · אינו אתר רשמי של הממשלה, מל״ג/ות״ת, אינטל או כל מוסד"; the footer line to match | the banner test reads the new text on every page | built 2026-12-09 (the banner wraps to two lines on a phone; accepted) |
| Q.2 The bar | 360 (the program) / events and outputs (a "coming soon" page until K) / institutions / researchers / search / the committee (members) or ניהול (admin) | each role sees its bar in that order; old URLs still answer | built 2026-12-09: "התכנית" is "360" in the bar and footer; events wait for K; also the people search at the top of ניהול (Avi could not find it one click deeper) |
| Q.3 Education first | The institution page: name and status (committee) / one paragraph / what they teach and how many / what matters to Academia 360 / then research (prizes, researchers, centres), open, not hidden; the home page leads with the program's directions and teaching; the non-budgeted line says "not eligible, because not budgeted by ות״ת"; the six budgeted institutions marked as not applied are marked as taking part (logged, the lead as source) and the list's grey legend goes | the order of sections read from the page; the wording on a non-budgeted page and the list; no budgeted institution greyed | built 2026-12-09 (`tests/test_academia360_q.py`, 8; migration 0011 makes every active budgeted institution take part, logged); the lead's sketches may change it |
| J.1 The bot for the lead and the member | Spec 7.5: a scheduled task beside matazim-mail, its own clone and lock, allow-list of the two addresses, subject "אקדמיה 360"/"academia360", label by id, reply as "הבוט של אבי" cc Avi, notice "אקדמיה 360: בוצע"; first mail the Hebrew spec | a dry run on a test mail from Avi's own address added to the allow-list for the test only; the check stage answers NONE with no mail; the label lands only after the reply | set up 2026-12-09: task academia360-mail, welcome mail and the meeting summary sent to both |
| K.1 Events and outputs | `/academia360/events/` (coming, then past; a row per event with its date, kind, place and the kinds of outputs), `/events/<pk>/` (details, the outputs with file or link, add / remove an output, edit or delete the event with a confirm box), files in private storage served with an access log row, per-row "who sees" (everyone / the committee and every institution's leaders, the default / the committee alone), drafts, the API routes `forumevents` and `eventmaterials`; "אירועים" in the bar after 360, the search tab a magnifier on phones so six tabs fit at 320px | who sees what per circle, drafts, a material never wider than its event (perturbed: tests fail when the rule is removed); write is the committee's; file private, served with a log, refused to a stranger; bad file and empty refused kindly; delete removes the file and needs the box; logged; events in the screen contract at every width | built 2026-12-09 (`tests/test_academia360_k1.py`, 10; migration 0012) |
| Q.4 The lead's mail of 2026-12-13 | Spec 7.2 rows 13 to 17: research the admin's alone (a `research` circle, pages 403, bar, search, compare, API); formal wording on the public pages; the follow-up committee on the program page (`FollowUpMember`, admin add/remove, source and date); the program calendar seeded (migration 0014, `month_only`); the login page says how to get in without Google | research closed to the public and the committee on every surface, open to the admin; the roster's order, source and admin-only writes, logged; the seed idempotent and public; month-only events stay "coming" all month; the login help; casual phrases absent from the public pages | built 2026-12-13 (`tests/test_academia360_q4.py`; migrations 0013, 0014) |
| Q.5 The lead's second mail of 2026-12-13 | Spec 7.2 rows 18 to 20: an event with no date yet (`date_unknown`, the form's "המועד" choice: day / month only / not set); the defense industries conference marked so and the coordinators' study day in Jerusalem added (migration 0015); the outputs she attached listed per event for upload by hand | no-date events stay coming whatever the stored date, after the dated ones; the form saves and shows each of the three choices, and a dated event still needs its date; the seed marks and adds once | built 2026-12-13 (`tests/test_academia360_q5.py`, 4; migration 0015) |
| Q.6 Sign-up and a forgotten password | Avi 2026-12-13 (the lead could not get in with her work address): `/signup/` mails a signed link (2 days), the link chooses a password and makes an account with no role, then `/join/` to ask for one; `/password/forgot/` mails a one-time reset link (Django's token, dies with the password); the login page links both. Same answer whether or not an account exists; one mail per address per 5 minutes and 10 per visitor an hour | the account only after the link, no role, no flags; forged and reused links refused; wrong or weak passwords refused; an existing address gets a reset, not a second account; unknown address sends nothing; throttle | built 2026-12-13 (`tests/test_academia360_q6.py`, 12; no migration) |
| Q.7 The lead's mail of 2026-12-14 | Spec 7.2 rows 21 to 23: the launch conference of 8.10.2024 added (migration 0016) and the Intel days described from their invitations; `/events/how-to/`, adding an event or an output step by step, linked from the events page; her files may be public | the seed adds once, public, in the past; a hand-written description is kept; the how-to page has the three steps, the sign-up and join links, the circles and the size, no em dash; it tells a member they may add already; the events page links it; in the screen contract | built 2026-12-14 (`tests/test_academia360_q7.py`, 4; migration 0016) |
| Q.8 The lead could not find where to upload | Spec 7.2 row 24: who cannot add events or outputs sees a note in place of the form, with the reason and the next step (`_door`: sign in / ask for the committee role / the request waits); on the event page for everyone, on the events page for the signed-in | `tests/test_academia360_q8.py`: a visitor, a person with no role, a waiting request, a committee member (form, no note) | built 2026-12-17 |
| Q.9 The lead's mail of 2026-12-20 | Spec 7.2 rows 26 to 28: the forum's first meeting (5.5.2025) added; a new event kind "מפגש מקוון" for online meetings that are not the forum's, and the CBS and engineering-education meetings moved to it (migration 0017); the events list names each output (`EventMaterial.shown_name`) instead of its kind | `tests/test_academia360_q9.py`: the seed adds once, public, past, and never doubles a hand-made meeting on that day; the two rows change kind, a hand-set kind stays; the form saves the new kind; the list shows names, not kinds; a committee-only output's name is refused to the public and a leader | built 2026-12-20 (7 tests; migration 0017) |
| Q.10 A milestone kind | Spec 7.2 row 29: a new event kind "אבן דרך" (`milestone`) in the event form, before the catch-all "אירוע" (migration 0018, choices only) | `tests/test_academia360_q10.py`: the kind exists and "אירוע" stays last; the form offers it, saves it and keeps it selected on edit; the list and the event page say "אבן דרך"; a leader and a visitor cannot add an event | built 2026-12-20 (4 tests; migration 0018) |
| Q.11 The committee's tab | Spec 7.2 rows 30 to 32: the bar is the lead's five tabs (search a magnifier, ניהול for admins); research the site owner's alone (`access.is_owner`, a superuser), not every app admin; `/follow-up-committee/`, public: the members with a short bio (`FollowUpMember.bio`, migration 0019; admin add, edit, remove, logged); the committee's materials (counts of submissions, letters, first reports, letters to them; the committee's meetings; the way into the room) for committee members and admins only; a committee meeting's new output defaults to the committee alone | `tests/test_academia360_q11.py`: the bar's order; researchers refused to a member, an app admin and a leader, open to the owner; the page public with bios; the public and a leader see no count, meeting or room link; a member and an admin see the right counts; only the admin edits, logged, an empty name refused; a bio is text, never markup; the meeting's output default | built 2026-12-20 (13 tests; migration 0019) |
| Q.12 The outputs' password | Spec 7.2 row 33: the board open, the outputs behind one shared password (`MaterialPasscode`, migration 0020, hash only); the admin's fold on the events page; `/events/unlock/` with a cap on wrong tries and a same-site `next`; names without links or files on the event page while locked; the API's outputs empty while locked; the change log keeps a fingerprint of a write-only secret, never its value (`api._snapshot`) | `tests/test_academia360_q12.py`: a visitor sees names, no link or file; nothing opens before a password is set; only the admin sets it, short or mismatched refused, hash only, the log holds neither; right and wrong passwords; a committee-only output stays closed; a new password closes old sessions; committee, admin and leader need none, a plain account does; the API; a plain value is hashed; the try cap; no off-site redirect | built 2026-12-23 (12 tests; migration 0020) |
| K.2 | The lead's answer on who sees the outputs (spec 7.4.1) may add a community role; materials by mail through the bot; a "coming up" line on the home page | | planned |
| L.0 Sources | Read the CBS, CHE and avodata sites and their terms; list what each gives per institution, by year; the harvest plan per source, the interface before scraping (mistake 96) | [sources_teaching.md](sources_teaching.md) | done 2026-12-09 |
| L.1 | Students by degree (CHE table 8, 2, 7, 20) and the accredited programs (CHE institution pages) on the teaching section; committee only until the lead answers on the CHE terms; needs a §13 addition approved first | sources_teaching.md | planned |
| L.2 | Graduates' wage and employment per field (avodata), with its caveats | | planned |
| M.1-M.n | Spec after K and L, and after the institutions are asked | | planned |
