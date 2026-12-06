# Breakout room app: spec

> **Status: data model approved 2026-11-26; spec in chapters 1 to 13;
> B.1 (skeleton, library, experience page, API, flagship seed), B.2
> (the printed kit) and B.3 (the editor) built in dev 2026-11-26 and live
> that evening; B.4 (the hands-on flagship, generated sheets) shipped 2026-11-27 (T1127-103925);
> B.5 (the prep page, two prints by paper, the teachers' door) built in dev 2026-11-27, not yet
> shipped.** Working name for the
> app, the URL and this folder: `breakout`. Avi may rename it.
> Data model: [data_model.md](data_model.md). Process:
> [building_an_app.md](../building_an_app.md).

## Chapter 0: the interview so far

What Avi said on 2026-11-26, in his words:

> just a tool to create desk paper and craft breakup experience.
> I will explain later on

Decisions already given:

- Audience: a teacher and teenagers (school / מט״צים setting).
- Access: signed-in babook users only; the shared login is the gate.
- Language: Hebrew only (RTL).

Avi's explanation (2026-11-26, from Hebrew, in short): he has to host a
large group of middle-school students on technology leadership, computers
and programming, with no computers for them. The answer is an escape-room
experience without a room: a rolling riddle built only from cheap office
and craft materials (paper, bristol board, scissors, a printer, safety
pins, staplers, insulating tape; no 3D printing, nothing expensive). From
that came the app: a site that holds such "breakout" experiences, where any
signed-in user can add one and others can download it, run it, comment and
like. A few flagship experiences by Avi seed it. The boundary of the genre
is the materials: anything you can buy cheaply in an office-supply shop.

Refinement (same day): the site is for teachers. A teacher prepares the
breakout and brings it to the class as raw material for groups. Beyond the
fun and playfulness, a stated goal is to take the kids away from screens,
the internet and AI for a while: physical things in the real world, written
riddles, reading comprehension, not through a computer.

Headline for the site's purpose (approved by Avi, 2026-11-26):

**Breakout: escape-room experiences made of paper, scissors and office
supplies. Pick one, print it, run it with your group; or publish your own.**

In Hebrew: חדרי בריחה מנייר: אתגרי חדר בריחה שבנויים מדפים, מספריים וציוד
משרדי. בוחרים, מדפיסים ומריצים עם הקבוצה, או מפרסמים אתגר משלכם.

## Where the open questions landed

1. Who uses the app: **teachers only.** The teenagers never open it; the
   whole point is that their part happens on paper.
2. What it produces: **a printable kit** (player pages, cut-outs, a teacher's
   guide with the answers and the order of play) plus a shopping list of
   materials. Assumed A4 PDF; confirm.
3. AI: **none in the first version** (assumption). The site's stated goal is
   to take the kids away from AI; a writing helper for the teacher may come
   later as its own decision.
4. מט״צים: **standalone.** Nothing of מט״צים is touched or linked.
5. Sharing: **yes, a library.** Every signed-in user can publish; everyone
   can browse, download, like and comment. Avi's flagship experiences seed
   it. A curator (Avi) can hide a published experience.
6. Shape of one experience: **a story, an ordered chain of stations, each a
   puzzle with its materials, answer and hints, and a final lock** that the
   stations' answers open. "המחשב שנכבה" (below) is the model example.

## The style example (Avi: "this is the style, use it for the build")

**"המחשב שנכבה"**: the school's robot crashed; the group is the engineering
team that brings it back. Each part is "repaired" by solving a paper puzzle,
and each solution yields a digit or a word of the final code.

1. Memory: cards of 0/1 sequences decoded to letters with a printed table.
2. Processor: logic gates drawn on bristol board, inputs marked with sticky
   notes, "run" by hand.
3. The bug: a short printed program in plain Hebrew with one wrong line;
   the right line hides a number.
4. Network: a message cut to strips and shuffled, numbered like packets;
   ordered by number it reads an instruction.
5. Algorithm: a pile of weighted cards sorted by written rules; the order
   is the code.
6. Power-up: an envelope closed with a stapler and four paper "locks"; the
   collected code opens it and inside is the message that the robot lives.

---

## 1. What breakout is (the thin intro spec)

### 1.1 In one paragraph

breakout is a library of **escape-room experiences without a room**, built
only from paper, scissors and office supplies, for teachers to run with a
group of teenagers. A teacher picks an experience, prints its kit, buys a few
cheap materials, and runs it in class; or writes their own experience and
publishes it for other teachers to download, run, like and comment on. The
teenagers never touch the app: their whole experience is on paper, at the
desk, in the real world.

Headline: **חדרי בריחה מנייר: אתגרי חדר בריחה שבנויים מדפים, מספריים וציוד
משרדי. בוחרים, מדפיסים ומריצים עם הקבוצה, או מפרסמים אתגר משלכם.**

### 1.2 Why it exists

Avi had to host a large group of middle-school students on technology
leadership, computers and programming, without computers. The answer was a
rolling riddle in the spirit of an escape room, made of what an office has.
The site makes that reusable: one place that holds such experiences, shows
how to build and run each, and grows as teachers add their own.

Two goals, in this order: a genuinely fun and playful experience for the
kids, and a deliberate hour away from screens, the internet and AI, with
written riddles, reading comprehension and physical things to handle.

### 1.3 The boundary of the genre

An experience is in scope only if everything it needs can be bought cheaply
in an office-supply shop or found in a school: paper, bristol board, a
printer, scissors, envelopes, staplers, safety pins, insulating tape, sticky
notes, string, markers. No 3D printing, no electronics, no screens, nothing
expensive. The app enforces this gently: materials are chosen from a shared
catalogue, and a new material is a request, not a free text.

### 1.4 Who is in it

- **A teacher** (any signed-in babook user): browses, downloads kits, runs
  experiences, reports back, likes, comments, and writes and publishes their
  own experiences.
- **A curator** (Avi, and whoever he names): the same, plus hiding an
  experience or a comment that does not belong, and marking flagship
  experiences.
- **The teenagers**: not users. They appear only as the audience an
  experience is written for.

### 1.5 What it is not

Not a digital escape room, not a game the kids play on phones, not a timer
or scoreboard for the session, not part of מט״צים. Hebrew only. No AI in
the first version.

### 1.6 Standing rules that apply

Everything in [building_an_app.md](../building_an_app.md): own base
template and menu, database rows for all real data, a full DRF CRUD API,
one-time seeding of Avi's flagship experiences, every piece of content
editable in the app by its owner, an edit screen for every field a deploy
would otherwise change.

## Next steps (the kickoff sequence)

1. ~~Interview~~ done.
2. ~~Thin intro spec~~ this chapter.
3. ~~[data_model.md](data_model.md)~~ approved 2026-11-26.
4. ~~Full spec in chapters~~ below. Sprints: [backlog.md](backlog.md).

---

## 2. The library

The front page of the app is the library: every published experience as a
card. On a phone the first card starts in the top half of the first screen
(mistake 25); the one main action in the page head is "write an experience",
search and filters fold behind one slim line.

A card shows: title, tagline, ages, duration, difficulty, subjects, how many
teachers ran it, likes, and a flagship mark when it is one of Avi's.

Filters: subject, age range, duration, difficulty, "has runs". Sort: newest,
most run, most liked. Search is a client-side match over the rendered cards
(no AI, costs nothing, leaks nothing; building_an_app.md mistake 51).

## 3. One experience, as a teacher reads it

The experience page is written for a teacher deciding whether to run it.
It opens with what the thing is and one main action: **"להכנה ולהדפסה"**,
which leads to the prep page (chapter 4). Below, folded sections with their
value showing (mistake 28):

1. **The story** the teacher reads to the group.
2. **The chain**: the stations in order, each with its name, mechanic,
   minutes, and what it contributes to the final code. Opening a station
   shows the kids' text, the puzzle, the solution and its explanation, the
   hints in order, the materials with quantities, and the setup notes.
3. **The final lock**: how the code is built, the code, the message inside.
4. **Runs** other teachers reported (chapter 6), **comments**, likes.

The shopping list and the preparation notes moved to the prep page in B.5
(Avi, 2026-11-27, reviewing as a teacher: "it needs to be very simple; not
so many stages"), so the experience page reads and the prep page prepares.

Everything typed by a person renders with `dir="auto"` (mistake 30) and any
text that may carry markup goes through the sanitizer before `|safe`
(mistake 50).

## 4. The kit

**The prep page (B.5).** `/x/<slug>/prep/` is one page with three steps,
in the order a teacher works:

1. **Buy.** The number of groups is asked once, here, and nowhere else. The
   shopping list scales with it and has a tick box per row.
2. **Print.** Two prints, each ONE group's set, opened in the browser so the
   teacher says "4 copies" in the print window (a printer cannot change
   paper in the middle of a job, and nobody wants to download four of
   everything): **the group's pages** on plain paper (each station's page
   followed by its guide sheets) and **the cut-out sheets** on card
   (160 to 200 g). The paper is the printable's kind (`Printable.paper`:
   `cut_out` is card, everything else plain). Each card says the paper, the
   number of pages and the copies, which follow the groups number. A third,
   quiet link opens **the teacher's guide** once (solutions, hints, code,
   the scaled shopping list). "No card? print on plain and glue to a box."
   A fold, "one sheet alone", lists every sheet with its paper for the
   teacher whose wheel got torn. Every print is a `Download` row with its
   `part` and the groups number.
3. **Run.** What to do on the day, the code for the teacher, the teacher
   notes, and the setup notes per station in a fold.

The whole kit as one file (below) is still built and served at
`/x/<slug>/kit/`, with no button since B.5.

"Print the kit" asks one question, how many groups, and produces one A4 PDF
with three parts, built from the rows every time (data model, principle 2):

1. **Teacher's guide**: story, the chain with solutions, explanations,
   hints, the final lock and code, setup notes per station, prep checklist,
   and the shopping list scaled to the groups.
2. **Player pages**, one stack per group: for each station, a page the
   kids get (station name, story text, the puzzle) and right after it the
   station's **sheets for the players**: the illustrated guide page (what
   to build, numbered steps with a small drawing each, how to use it) and
   the cut-out worksheets (cut lines solid, fold lines dashed, glue areas
   grey, the station's colour throughout). The final lock's two sheets close
   every stack. No solutions anywhere on these pages; a test proves no
   solution string appears in the player part, the sheets' words included.
3. **Attached teacher pages**, appended in order, one copy each, with a
   cover line saying which station each belongs to.

**Generated sheets (B.4, Avi 2026-11-27: "hands-on, and illustrated like a
good textbook; vector, exact, engineering-like").** A sheet is drawn by code
in `breakout/sheets/` (ReportLab vector graphics in millimetres, the station's
colour, a shared legend) and attached as a `Printable` row whose `generator`
names it; the row is the data, the drawing is code. Every sheet records the
words it draws, so the leak test reads them; every sheet is tested to fit
the printable area; the lock's offsets are tested to align only at the code.
The example challenge's stations are built this way: bit tents and a decoder
wheel, three paper gate machines, a flowchart jigsaw with number chips, a
paper chain of packets, four cube nets and a tower, and a paper combination
lock whose four key quarters line up only at the code. The shopping list
counts the printed pages and the per-group tools (scissors, tape, glue, a
split pin).

**The machine library (B.6.2, Avi 2026-11-28: "Go" after B.6).** The
flagship's sheets draw one challenge's content. A **machine** draws any
challenge's: the content is the `Printable` row's `params`, the drawing is
code (`breakout/sheets/machines.py`), one A4 card page each, with its own
three or four numbered steps on the page. Four machines:

- **גלגל צופן** (`m_wheel`): two discs with the 22 letters; the sheet prints
  the message enciphered by a shift of 1 to 21 and, if the teacher wants,
  the setting ("א of the small disc facing ד"). The plain message is never
  printed.
- **קלפים לגזירה וסידור** (`m_cards`): 3 to 12 cards, each a text and a mark
  in the corner, printed in a fixed shuffle (never the right order). In the
  right order the marks spell the answer.
- **רשת אותיות וחלון** (`m_grille`): a 6 by 6 letter grid and a window card;
  laid corner on corner, the windows show the answer's letters and no other.
- **מנעול קומבינציה מנייר** (`m_lock`): the flagship's paper lock for any
  code of 3 to 5 digits; the key's pieces fill its outline only at the code.
  The lock's machine belongs to the whole challenge (no station).

What a solved machine shows is checked against the station's solution (or
its piece of the code) and the lock's against the final code: in the
editor (a tag on the machine's page, an advice line on the review
checklist), in the API (a machine's params pass its own clean, nothing
else takes params), and in the AI build (a machine that does not match goes
back to the model with the findings, and is left out if it still does not).
Each machine refuses content it cannot draw right (too long, not Hebrew
letters, the answer written on a card). The editor adds a machine from the
station's page ("מכונה מצוירת") and the lock's page ("מנעול מצויר"); the
chat proposes a machine like any other change. The sheets go in the card
print with the other cut-outs.

**The figure library (B.6.3, Avi 2026-11-28: "make it shine").** A station
that teaches something needs a picture beside the words, and the model
cannot draw; text made of arrows and brackets is not a picture. A
**figure** is a small drawing that explains, drawn by code
(`breakout/sheets/figures.py`) with the content it is given, under the
station's puzzle, the width of the text, in the station's colour. A
`Figure` row on the station holds the key and the content (`params`),
written only through the figure's `clean`. Three figures:

- **רשת משבצות** (`f_grid`): cells in rows and columns, up to 8 by 8,
  column 1 at the right; some cells marked; a heavier line where the data
  ends and the check bits begin; labels on the columns and rows; a caption.
- **שרשרת חצים** (`f_chain`): 2 to 6 boxes read right to left, an arrow
  between each two and a word on the arrow; a caption.
- **רצועת אלפבית עם הזזה** (`f_strip`): the 22 letters and under them the
  alphabet shifted by 1 to 21, a few plain letters marked with an arrow to
  their cipher letter; a caption.

A figure explains with an example and never gives the station's answer:
a figure whose words contain the solution is an advice line on the review
checklist, is sent back to the model in the build and left out if it
stays, and is dropped from a chat proposal. The editor adds a figure from
the station's page ("תרשים מצויר"), sees it alone as a PDF before it goes
into the prints, and removes it there. The API has `figures` with the
same clean. The kit draws a station's figures right under its puzzle on
every print that has the puzzle: the group's pages, the players' stacks
and the teacher's guide. A line that is only `[תרשים 1]` (or `[תרשים]`,
`[איור 2]`) inside the station's text puts that figure right there,
between the paragraphs, on paper and on the challenge page alike
(B.6.7, `text.with_figures`); figures no line names still follow the
puzzle. The grid takes empty cells (`""` or `-`), so the grid a group
fills in is drawn, not written as sentences.

**Bits as squares (B.6.5; Avi, 2026-11-29: "משבצות לבנות ושחורות").** The
grid has a bits style, `fill_ones`: every 1 is a black square, every 0 a
white one, no digits, the classic picture of parity and error correction;
marked cells are ringed in the station's colour (the flipped bit, the
check bits); a short note can sit at the end of each row and under each
column ("זוגי", "אי־זוגי", "✓", "✗"); two grids in one proposal make a
before and after.

**The picture is where the words are (B.6.5).** Avi's second session
applied four figures and said "I don't see it": they were in the PDFs
only, and the page the card links to shows words. A figure is now
rendered as a picture (`figures.render_png`, the figure's own PDF through
PyMuPDF, so the screen shows exactly what prints) and appears everywhere
its station's words appear: under the puzzle on the challenge page
(`/breakout/figures/<pk>.png`, to whoever may see the challenge), as a
thumbnail on the station's editor page and in full on the figure's page,
and inside the chat's proposal itself before and after the click
(`/breakout/ideas/<pk>/figures/<msg>/<change>/<n>.png`, the author's
alone). The URL carries a stamp of the content, so a changed figure is
never a cached old picture.

Hebrew PDF is made the way exo makes its download (ReportLab, the Heebo font
from `static/fonts/`, python-bidi for shaping), in the app's own module
(`breakout/kit.py`); exo's code is the reference, not an import (Rule 2).
Heebo has no arrows, box lines or check marks; a second font (DejaVu Sans,
`static/fonts/DejaVuSans.ttf`, its licence beside it) fills those glyphs
run by run (B.6.3), so a text with "←" or "│" prints as written. What
neither font has (an emoji, a rare symbol) prints as nothing, so the
editor's checklist names such characters and the build sends them back.
Each print is recorded as a Download row with the group count.

## 5. Writing an experience

> Wording (Avi, 2026-11-27): the thing is called **אתגר** (masculine) in every string a person reads; "experience" stays the name in code, URLs and these docs.


**Who writes (B.5.1; Avi, 2026-11-27).** Two kinds of teacher pass the
door: a **viewer**, who reads, prepares and prints, and a **creator**, who
also writes challenges (by hand here, and with AI from B.6). The curator
picks the level when approving and may change it at any time
(`Profile.is_creator`, `creator_since`, `creator_by`). Writing is one
question, `access.may_write`: a creator or a curator. (Before that, from
2026-11-26, only curators wrote.) The editor is a sequence of screens, each a
real object a person can add, edit, delete and reorder (methodology: "every
item is a real object"):

1. **About**: title, tagline, ages, group size, duration, prep time,
   difficulty, subjects, cover.
2. **Story**: the opening text and the teacher notes.
3. **Stations**: a list to add to and reorder by arrows; each station is
   its own form with the kids' text, puzzle, solution, explanation,
   contribution, mechanic, minutes, setup notes, hints (a list), materials
   (pick from the catalogue, quantity, note), printables (upload with a big
   labelled button, never a raw file input; mistake 28).
4. **Final lock**: description, code rule, code, message, setup.
5. **Review and publish**: a read-through of the whole thing as the
   teacher page will show it, a checklist of what is still empty (no
   stations, a station without a solution, no final lock, no materials),
   and the publish button. Publishing is immediate; `version` bumps on every
   later published edit, and the kit's footer prints the version.

A draft is visible to its author only. A published experience is edited in
place; the author may unpublish back to draft. A material not in the
catalogue is a request (data model 3), and until a curator approves it the
station names it in its note.

## 6. Community

- **Like**: one tap, one per person, undone by a second tap.
- **Comment**: flat, under the experience; the author of the comment edits
  and deletes their own; a curator hides.
- **Run**: "I ran this": date, groups, kids, actual minutes, a 1 to 5
  rating, what worked, what to change, public or private to me. Public runs
  show on the experience page and their count on the card. This is the
  signal the library is ranked by, more than likes.
- **Report**: a small "report" link on an experience and on a comment,
  with a reason; lands in the curator's queue (chapter 7).

Counts are annotated before filtering (mistake 20) and the tests build two
of everything so a wrong count can appear.

## 7. Curation

A curator (Profile.is_curator; superusers included, written down here) has
one extra screen, the curator's desk: open reports, open material requests,
and the list of experiences with hide / unhide and flagship on / off.
Hiding keeps the row and records who and why; the author sees "hidden by a
curator, because ..." on their own page and can edit and ask again by
republishing. A curator never edits another person's text.

Making a teacher a curator is a tick on their Profile in the curator's desk
(not in /admin/), recorded with who did it.

**The teachers' page (B.5, the desk's first corner).** `/curators/teachers/`
lists who asked to come in (name, email, school, what they teach, their
note, when) with **approve as a viewer**, **approve as a creator** and
decline, and who is in, each with their level (viewer, creator, curator) and
a button to promote to creator or return to viewer (B.5.1); the nav shows
the curators a count of people waiting. Approving records who and when and
opens the whole site to that person at once; declining clears the ask so
they may ask again. Curators only; anyone else gets a 404. The level is read
through the API (`is_teacher`, `is_creator`) and set only here.

## 8. Look, language, device

Hebrew only, RTL, the app's own base template, header and footer (Rule 3).
Every class is named after its component with a `br-` prefix (mistake 7); a
test checks every class in the markup is defined in the stylesheet (mistake
13). Teachers browse on phones and print from computers, so: phone-first
list and detail screens, checked at 320, 360, 375, 390 and 412 (mistakes 34,
52); the editor is comfortable on a computer and usable on a phone.

breakout is not an official app yet, so it shows no "more on babook" menu;
when Avi makes it official: one line in `mysite/more_on_babook.py`, the menu
in its base template, and its page in the shared test.

## 9. Access and safety

**The site is for teachers (B.5; Avi, 2026-11-27: "students have no access
to the site, and that is that").** The solutions, hints and codes are on the
pages, so being signed in is not enough. A signed-in person who is not an
approved teacher is sent from every page, file and API route to one page,
`/welcome/`: "the site is for teachers, tell us about yourself" (school,
what they teach, a note), stored on their Profile with `asked_at`. A curator
approves them (chapter 7); `Profile.is_teacher`, `teacher_since`,
`teacher_by`, and at the same time or later the level: viewer, or creator
(`is_creator`; chapter 5). A curator is a teacher and a creator; a superuser
is a curator. A new sign-up
lands on `/welcome/`. All of this is one decorator (`access.signed_in`) and
one DRF permission (`IsTeacher`), so the screens and the API cannot drift.
The challenge's answers stay static (Avi: no per-teacher randomisation, so a
teacher can reuse printed sheets); the door is what keeps them from kids.

Every page except sign-in requires a signed-in babook user; the sign-in and
sign-up pages are rendered in the app's own look against the shared `User`
table. No kid data anywhere (data model 6). Uploaded files live under the
app's own media folder, served through a checking view, not `MEDIA_URL`.
The security sweep (mistake 51) runs in the sprint that creates each
subject: `|safe` and uploads in B.3, the reporting and hiding paths in B.4
and B.5. No paid calls exist in this version, and the app's very first test
file blanks `OPENAI_API_KEY` anyway (mistake 26).

## 10. The API

Django REST Framework, under `/breakout/api/`, full CRUD for every model in
the data model (Rule 6), browsable, with these permissions: read for any
signed-in user on published experiences and their children; write on an
experience and its children for its author; Like, Comment, Run, Download,
Report create for any signed-in user, edit and delete for their author;
hide, flagship, material-request decisions and report resolution for
curators. Read-only owner fields are also enforced in `perform_create`, and
the test breaks both (mistake 4).

## 11. Seeding and content

Avi's flagship experiences are seeded by a management command from a file
in `breakout/seed_assets/`, once: the command checks each experience by
slug and leaves existing rows alone; a test runs it twice and proves the
second run changes nothing (methodology, "seeding is one-time only"). After
day one, flagship content is edited in the app like any other (Avi is its
author), never by a migration or a deploy.

The first flagship experience is **"המחשב שנכבה"**, written in full: six
stations with real puzzles, real solutions, hints, materials and a final
lock, so that the kit printed from it can be run in a class as is. Avi
reviews its text in the app before it is published.

## 12. Process weight

A medium app: spec.md and backlog.md as the two sources of truth, a
dashboard.html, one test file per sprint plus the app-wide guards (class
defined, phone widths, no link out, Hebrew only, CSRF cookie on pages that
post). No REQ-IDs. Each sprint ends with the screenshots read against the
seeded world (mistake 21), a post-mortem entry if anything was learned, and
the train ships it when Avi says so.

## 13. Later, by Avi's decision only

**Decided 2026-11-27: AI generation of challenges (B.6)**, written up in
chapter 14 and built from it.

Still later: share links for kits without an account; a versions table; an
English UI. Declined 2026-11-27: randomising the codes per teacher (static
answers let a teacher reuse the printed sheets).

## 14. Writing a challenge with AI (B.6)

Avi, 2026-11-27: "a chat session guided by AI: the teacher explains,
suggests, the AI gives proposals, the teacher can upload sketches of ideas
until they conclude the idea; then the AI generates it, and the teacher can
edit either in the forms or by asking the chat." For creators only
(chapter 5); the kids still never see a screen, the AI helps the teacher.

**One screen, three phases.** `/breakout/ideas/` lists a creator's
conversations ("שיחות רעיון") and opens a new one; `/breakout/ideas/<n>/` is
the conversation.

1. **Talking about the idea.** The teacher writes and may attach a sketch
   or a photo (PNG or JPG). The AI asks one or two questions at a time and
   offers concrete proposals. Beside the chat (above it on a phone, folded)
   a card, **"הרעיון שלנו"**, shows what is agreed so far: a working title,
   the theme, grades, number of stations, length, the story in a line, one
   line per station, and what is still open. The model rewrites the card
   on every turn, so the conversation never sprawls: the card is the
   agreement.
2. **"בנו את האתגר".** One button, open once the card has a theme and a
   station plan. A stronger model writes the whole challenge as a draft in
   the existing editor: title, tagline, story, teacher notes, grades,
   length, difficulty, subjects, every station (story, puzzle, solution,
   how one gets there, its piece of the code, mechanic, minutes, setup,
   two or three hints from gentle to nearly the answer, materials from the
   catalogue) and the final lock (code rule, code, message). It is the
   creator's draft like any other: nothing reaches the library until they
   publish.
3. **Changing it.** In the editor's forms, as today, or in the same chat
   ("make station 3 harder"). A chat request comes back as **a proposal**:
   a list of exactly what would change (field, before, after). The teacher
   applies it or declines it. The AI never writes into the challenge
   without that click. The editor's review page links back to the chat.

**Checks before a draft is saved.** Every station has a puzzle and a
solution; the number of stations is the one agreed; the lock's code is
built from the stations' pieces, in order. A finding that "cannot be
right" goes back to the model once with the findings (methodology 70);
what is still wrong after that is saved and said plainly in the chat.
Materials are matched to the catalogue by exact name; any other is
listed in the chat, to be asked for through the material request.

**Sketches are inspiration, not printouts.** The AI reads a sketch to
understand the idea. The printed sheets are the station pages the kit
already composes, plus the drawn machines the build chooses (B.6.2,
chapter 4): the model gets the machine library in its prompt, may give a
station one machine and the lock the paper lock, and its content is
checked like the code chain.

**The chat does what it says, or says what it cannot (B.6.3).** Avi's
first real session after B.6 asked for graphic examples on the theory
cards. The model wrote "diagrams" out of arrows and box characters and
called it done; the print font had no such glyphs, so the applied change
printed as blank lines; told "I don't see it", the model invented a cause
and re-proposed the same text. Three rules now stand, in the prompt and
in the code:

- **Its limits are written down.** The edit prompt says exactly what the
  model can change (the targets) and that nothing else exists; a request
  outside them gets a plain sentence and the nearest thing it can do,
  never a substitute handed over as the thing asked for. Pictures are
  figures (chapter 4), drawn for real.
- **It knows what happened to its last proposal.** Every edit turn carries
  the state of the model's previous proposal (applied, waiting, declined)
  and what it changed, so "I don't see it" is answered with facts: where
  the change is (station, field, which print) or that it is not there,
  and never with a guess or a repeat.
- **Ask once.** A question the teacher does not answer is not asked again;
  the model picks a sensible default, writes it into the brief and moves
  on. (That session was asked "how much time" five turns in a row.)

The proposal itself reads short: one line per change (what came and went,
and the first new line; a figure or machine described in words), the
full text behind a tap. An applied proposal says where to look, with
links to the prints and the editor.

**Reading a long conversation (B.6.6; Avi, 2026-12-03).** The app's top
bar is sticky on every page, so the menu is always a tap away, and
anchors land under it rather than behind it. The chat page carries two
fixed round buttons at the bottom corner: to the start of the
conversation and to its end (the composer).

**The assistant sees the pages and reviews them (B.6.7; Avi,
2026-12-03: "it is not smart and responsive enough").** The 27-turn
conversation, read through the window, and its pages, rendered from the
production rows, showed what the model could not see from the fields:
station names that printed "תחנה 1: תחנה 1:", diagrams of arrows and
brackets that the right-to-left print turns around, the group's working
grid written as "שורה 1: עמודה 1 = 1; ...", figures a page away from the
words they explain, and a proposal left pending for days. Asked "go over
the products, I think there are errors", it audited its own earlier
sentences and proposed nothing. Four things now hold:

- **Eyes.** Every edit turn carries the group's pages as they print now,
  one picture per page (`ai.page_images`: the kit's own PDF through
  PyMuPDF at 90 dpi, at most twelve pages, about a cent a turn), placed
  right before the teacher's last message. The prompt says to read them
  as the teacher does and to name the page when pointing at something.
- **Facts.** `breakout/lint.py` states, in the model's language, what is
  wrong on the pages: a name with the "תחנה N:" prefix, lines drawn with
  arrows, box characters, bracket frames or columns of spaces, a grid
  written as sentences, figures printing after fourteen or more lines of
  text with no anchor. The facts go into the edit prompt every turn ("fix
  a station's problems when you touch it"), and into the build's
  send-back, so a build is corrected before it is saved.
- **A review ends with a proposal.** When the teacher asks for a check
  (תעבור, תבדוק, שגיאות, לא ברור, review...) and the answer proposes
  nothing while facts exist, the app sends the answer back once with the
  facts and asks for the JSON again with the changes; the prompt says a
  list of problems without changes, or a question back before looking,
  is wrong.
- **Working material is drawn.** Build and edit prompts: whatever the
  group works on is a figure or a machine, never sentences (a grid to
  fill in is an f_grid with empty cells; cards to order are m_cards); a
  figure prints where its words are, through the `[תרשים N]` anchor line
  (chapter 4); a station's name is a name, the page adds "תחנה N:" itself,
  and the app strips the prefix on every door (`text.station_name`,
  `Station.short_name`).

Two small things with it: the chat pins a "יש הצעה שממתינה לאישור" strip
under the bar while a proposal waits, with a link to it; and every answer
records how long it took (`IdeaMessage.took_ms`), shown in the API and in
the window's transcript, so "responsive" is a number.

**The agent's window (B.6.4; Avi, 2026-11-29).** "I want you, here in
the chat, to be able to look at the conversations in production and
learn from them what does not work in the communication between us."
One token, `BREAKOUT_AGENT_TOKEN` (set in Render; unset means closed),
presented as a Bearer header, authenticates a request as the admin's
account on exactly two API viewsets, the ideas and their messages
(`breakout/agent_auth.py`, the Academia 360 door narrowed to reading).
Those are scoped to the author already, so the token sees Avi's own
conversations and no other teacher's, and `AgentReadsOnly` refuses every
write. `scripts/breakout_chat.py --prod list | show <id> | last` prints
a conversation as a transcript (who, what kind of turn, the words, each
proposal's changes and what became of them, the model's cost), and
`challenge <id or slug>` prints a built challenge's stations with their
words and figures (B.6.5: the token also reads the experiences and their
children, still writing nothing). The
standing habit (methodology 98): after each of Avi's real sessions, read
the transcript turn by turn, find the request the assistant could not
meet or met badly, and fix that. Transcripts are a teacher's words: read
here, never committed or pasted elsewhere.

**Models and cost.** A fast model for the conversation
(`BREAKOUT_CHAT_MODEL`, default `gpt-6.1-terra`) and a stronger one for
the build (`BREAKOUT_BUILD_MODEL`, default `gpt-6.1-sol`), both read from
the environment. Every model answer is an `IdeaMessage` row with its
model, tokens and cost. Caps in our own code (methodology 24): per creator
per day (`BREAKOUT_AI_DAILY_USD`, default $2) and for the whole app per
month (`BREAKOUT_AI_MONTHLY_USD`, default $40); over a cap the chat says
so and makes no call. The curators' teachers page shows each creator's
spend this month. Without a key (a developer's PC, every test) the app
answers from a fixed stub, so every screen works without a bill.

Measured 2026-11-27, one real session on the dev database (a solar-system
challenge for grade 7, four stations): a chat turn 12 to 15 seconds and
less than half a cent; the build 2 minutes 15 seconds and 8 cents (7,700
tokens out); a change request 16 seconds and about one cent. A whole
session of talk, build and a few changes is about 10 to 15 cents, so the
daily cap of $2 is about fifteen challenges a day per creator. The puzzles
came out complete and solvable, with the code chain right on the first
try.

**Safety.** Creators are approved teachers, so there is no relevance gate
on the text; the system prompt keeps the AI on classroom challenges. Every
picture passes the app's upload check (type, size, turned upright,
downscaled to 1600px) and the site's image moderation
(`app.safety.image_is_safe`, fails open), and is served only to its
author. A conversation is its author's alone: other creators and curators
get a 404, on the screens and in the API.

**Language.** The AI speaks Hebrew to the teacher, in the plural like the
rest of the site, and calls the thing **אתגר**.
