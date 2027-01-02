# Building an App on This Site

This is a living notes file. It is not a spec and not a process contract
like [the_manager.md](the_manager.md). It exists so the next app built on
this site (after ustrip, after matazim) starts from what we already learned
instead of relearning it. Avi adds to this as we go: "add this to the
methodology file" during any build means a new entry here, in whatever
section it fits, or a new section if it does not fit one yet.

Each entry should say what we learned and why it mattered, not just state a
rule. A rule without the failure behind it gets ignored the next time
someone is in a hurry.

---

## Core rules (strong defaults)

These are the standing defaults for every app on this site. A default
means: this is what we do unless a specific case is identified that needs
something else, and that exception gets written down when it happens, not
assumed silently.

**Rule 1: Every app is built on a database data model. We do not manage
things with text or JSON files.**

Every piece of real data is a row in the database, an instance of a proper
data model, not a fact sitting in a text file or a JSON file that the app
reads. This is the strong default. If a build ever uses a text or JSON
file to hold real data instead of a model, that is the exception, and it
needs a specific reason, stated at the time, for why the database was not
the right place for it. Silence on this means the database model is what
was used. (See "Data: everything real becomes a model" below for the
actual incident that taught us this, on ustrip's trip data.)

**Rule 2: An app is fully encapsulated. It never touches another app's
data, models, or views. If it needs something about the user beyond the
shared account, it builds its own profile model, not changes to the main
site's user.**

Building an app never means reaching into another app's tables, models, or
views to read or change something. Everything the app owns lives inside
the app. The one thing every app is allowed to share is the site's user
accounts, for login, and even there the sharing stops at the account
itself: if an app needs to store something about a user that is specific
to that app (a preference, a role, anything that is not "who is this
person"), it creates its own model with a one-to-one link to the shared
user, inside the app. It does not add fields to the main site's `User`
model and does not add app-specific logic to another app's models or
views.

The test for whether an app is properly encapsulated: could this whole app
be lifted out, folder and all, and dropped into a different site with a
different set of other apps around it, and still work with no changes
except the one shared login. If touching or changing something outside
the app's own folder was required to build a feature, that is a sign the
boundary was crossed and the design needs a second look, not that it is
fine this once.

**Rule 3: An app has its own base template and its own menu. It never uses
the main site's base template, and it does not link back to the main site
unless explicitly told to.**

The app's header, footer, and navigation are built inside the app, in its
own base HTML file, styled however that app needs. It never extends the
main site's `base.html` and never reuses the main site's menu. By default
an app also does not put a link back to the main site anywhere in its
pages: no nav entry, no footer link, nothing pointing out of the app,
unless explicitly asked for. This is the same encapsulation idea as Rules
1 and 2, applied to the interface: a visitor inside the app should not be
able to tell, or need to know, that the main site exists at all, unless
that is specifically wanted.

**Official apps share one "more on babook" menu (Avi, 2026-11-11).** Avi
names which apps are official; the list lives in one place,
`mysite/more_on_babook.py` (`OFFICIAL`). Every official app's own base
template draws "more on babook" from it (the `more_on_babook` context
variable, already without the app it is in), in the app's own look and
language; that menu is the app's one sanctioned way out. When Avi makes an
app official: one line in `OFFICIAL`, the menu in that app's base template,
and its page in `tests/test_more_on_babook.py`, which fails while any
official app lacks the menu. An app that is not official (מט״צים, by
Avi's decision, being its own product) shows no menu and is not listed.
babook itself (courses) is listed but draws no menu: its drawer already lists
the apps from the portal registry, and its rules keep that the one list there.
An app's own no-link-out test strips the `data-more-on-babook` block and
checks the rest as before.

**Rule 4: An app has its own docs directory, encapsulated the same way the
code is. Inside it: a spec, a backlog, a dashboard, and a separate data
model document.**

Documentation follows the same boundary as everything else. Each app gets
its own directory under `docs/` (for example `docs/ustrip/`), holding:

- **spec.md** — what the app is and the decisions behind it.
- **backlog.md** — sprints and their status.
- **dashboard** — a live progress view for the app, the same idea as the
  main site's `docs/dashboard.html`, scoped to this app.
- **A data model document, separate from the spec** — its own markdown
  file describing the models, their fields, and the relationships between
  them. This is not the same document as the spec: the spec explains what
  the app does and why; the data model document exists purely to describe
  the data structure on its own, so the shape of the database can be read
  and reasoned about without wading through the rest of the spec.

Nothing about another app's docs directory is touched when building a new
app, same as the code.

**Rule 5: Migrating and deploying is scoped to the app being worked on.
Other apps are not touched or redeployed as a side effect.**

Work on one app should migrate and deploy that app, not sweep in changes
to others. In practice, on this site's current setup (one Django project,
one repo, one Render service), this means being deliberate about it rather
than assuming it for free: run `manage.py migrate <app_label>` to apply
only that app's pending migrations instead of a blanket `migrate`, and
know that a `git push` deploys the whole service either way, since there
is one shared deploy pipeline. Being scoped means not bundling unrelated
apps' changes into the same commit or migration run, and not letting one
app's deploy become an excuse to also push half-finished work sitting in
another app's folder. If the site ever moves to genuinely separate deploys
per app, this rule is the reason why.

**Rule 6: Every app gets a full, documented RESTful API, built on Django
REST Framework, with complete CRUD for its models. This is standard
infrastructure, not an add-on for apps that happen to need it.**

Django REST Framework (DRF) gets installed and used on every app going
forward. Every module has a real REST API underneath it: create, read,
update, and delete, for the things that make sense to expose that way, not
just the couple of actions a particular screen happens to need today. The
API is documented (DRF's browsable API and/or a schema, so it can be read
and used without reading the view code first). Views and pages are built
on top of that API, not instead of it: the API is the infrastructure, the
page is one consumer of it.

This **supersedes** the "Interactivity" section below, which was written
for ustrip using plain hand-rolled `JsonResponse` views with no DRF and no
full CRUD on every model (Flight and RentalCar, for example, only got
edit, deliberately, not delete). That was the right call under the old
default; under this rule it is the old default, described for the record,
not the pattern to repeat. ustrip itself has not been retrofitted to DRF
as of this rule being written; that is a known gap, not an oversight, and
only gets closed if and when it is actually asked for.

**Rule 7: Files and media go to the shared Google Cloud Storage bucket, not
the Render disk (Avi, 2026-12-11).**

Any file a person uploads or the app makes (pictures, PDFs, STLs, videos,
exports, generated images) is stored in **the site's one shared GCS bucket,
under the app's own prefix** (`<app>/...`), never under `MEDIA_ROOT` or a
`*_PRIVATE_DIR` on the persistent disk. The disk is small (4 GB since 2026-12-11), shared with the
SQLite database, and it is the database's place; every new app that writes
files there takes room from every other app. A bucket costs cents, grows
without a resize, and lets the browser fetch files straight from Google
(see mistake 42) instead of through the one web worker.

- **One bucket, one prefix per app.** Encapsulation still holds: an app
  reads and writes only under its own prefix and never lists another's.
- **Private by default.** Files are served by short-lived signed links,
  checked against the app's own permissions; a public file is a deliberate,
  written exception.
- **The disk stays a dev fallback only.** Unset bucket settings mean the
  local folder in dev, and a logged warning in production, never a silent
  fallback (the Books pattern, `books/storage.py`).
- **Nothing at import time** touches the bucket or the disk (mistake 17).
- The data model document names every file field and its prefix.

Apps built before this rule keep their files where they are (on the disk or
their own bucket); that is a recorded gap, moved only if the disk gets
tight or Avi asks. Books and academia360 already follow the idea with
buckets of their own; ustrip uses Google Drive (`app/drive.py`).

---

## Starting a new app: the kickoff sequence

This is the order every new app follows at the start, before any of the
normal backlog/sprint/TDD flow begins. Each step waits for Avi before the
next one starts; this is not a checklist to rush through in one pass.

1. **Interview first.** Before writing anything, have a conversation to
   understand what the app is actually for. This means asking questions,
   not assuming, until the shape of the thing is clear: who it is for,
   what problem it solves, what it is not trying to be.
2. **A very first, thin spec.** Just an introductory chapter, written from
   that conversation: what the app is, in plain terms. Not the full spec
   yet, not chapters of decisions, just enough to say "this is the app we
   are talking about."
3. **The data model, on its own, next.** This is the most important early
   step. A separate file describing the data: the main classes, the main
   modules, and how they relate to each other. It does not need to be
   complete or final, but it needs to give real understanding of what the
   app will do from the data's point of view. This waits for Avi's
   approval before moving on. Getting the shape of the data right early is
   what the rest of the app gets built on; getting it wrong here is
   expensive to unwind later.
4. **Then the full spec, in high-level chapters.** Once the data model is
   approved, write the spec properly: what the app will be able to do,
   chapter by chapter, at a high level.
4b. **Then the design, before any screen is coded (Avi, 2026-11-26).** A
   few distinct look-and-feel directions, each as a mockup of the same two
   or three key screens in `docs/<app>/design/` (sensorlab's `*.dc.html`
   canvas is the pattern), shown to Avi; one is chosen and the rules that
   survive the mockup (palette, type, grid, components, RTL rules) go into
   the spec's design chapter. The bar: it must look like a professional
   site made by people who make such sites, never like a generated one.
   Said on Academia360, where it was missing from this list although
   sensorlab had already done it.
5. **Then the normal flow.** Backlog, sprints, test-driven development,
   everything else already established in this file and in
   [the_manager.md](the_manager.md), scaled to the size of the app (see
   "Process weight scales to the app's size" below).

---

## The isolated-app pattern

Every new feature area on this site (matazim, ustrip, and whatever comes
next) is its own Django app, not a folder bolted onto `app/`. The rule of
thumb: babook is the engine room, the new app is the building, and the
engine room has no door onto the street.

What that means concretely:

- New Django app, own `models.py`, `views.py`, `urls.py`, own migration
  chain starting at `0001`.
- Own templates under `templates/<appname>/`, own static files under
  `static/<appname>/`. It does not extend the main site's `base.html` and
  does not inherit its nav, header, or footer.
- Own `handler403/404/500` composed into the project's single set of error
  handlers (Django allows only one project-wide handler, so this has to be
  merged, not just added).
- Mounted in `mysite/urls.py` before the catch-all `app.urls` include.
- The only things actually shared: the Django project, the database, the
  deploy pipeline, and the `User` model / auth backend. A person uses the
  account they already have on the main site. Nothing else crosses the
  wall in either direction: no link from the new app back to the main
  site's nav, and no link from the main site into the new app.

Why this matters: it means a bug or a design decision in the new app can
never leak into the main site's look or navigation, and the main site's
complexity (its own nav, its own Hebrew/RTL layout, its own auth flows)
never has to be worked around inside the new app.

## Data: everything real becomes a model, seeding is one-time only

The costliest mistake so far, twice in one build (ustrip):

1. Reference content pulled from an external source (a hand-maintained
   JSON file harvested from another site) had fields that were never
   turned into real models. They sat there as text a human could read in
   the file, but the app itself had no idea they existed: not in the
   database, not on any page, not editable, not deletable. If a person
   cannot see it, act on it, or query it through the app, it is not data,
   it is documentation.
2. Worse: the seed command that imports that JSON was wired to run on
   *every deploy* (this is the standard pattern on this site,
   `render.yaml`'s startCommand runs every `seed_*` command every push) and
   it was wholesale-deleting and recreating rows from the JSON each time.
   The moment the app let a real person add or edit something in that same
   table, every deploy after that would have silently destroyed their
   edit and replaced it with the stale snapshot from the day the JSON was
   written.

The fix, and the rule going forward: a seed command that imports from a
static file is a **one-time import**. Check whether the data already
exists before creating it; if it does, leave it alone and log that you
left it alone. The database, once populated, is the only source of truth.
The JSON (or whatever the reference format is) is scaffolding for day one,
never a thing the app keeps syncing against. Write a test that calls the
actual seed command twice in a row and asserts nothing the app itself
could have created or changed gets touched the second time. A test that
only checks the first run passing will not catch this.

## Every item is a real object: add, edit, delete, reorder

A list in the app (itinerary items, packing items, journal posts, whatever
the next app's version of this is) is not finished when you can only add
to it. The bar is: every row is an object a person can edit, delete, and
move, not a one-way append log. This does not mean every entity needs
every verb: a singleton fact like "our flight" does not need a delete
button, since deleting it serves no purpose, but it still needs edit. The
question to ask before calling a feature done is "can someone fix a
mistake in this without going to `/admin/`."

## Access control: a real Group, closed by default, one deliberate exception

The pattern that worked for ustrip's private "family" access, and is
reusable for the next access-gated app:

- A plain Django auth Group, created by a migration
  (`Group.objects.get_or_create(...)`) so it exists the moment the app
  deploys, no manual step required.
- The check is one function, used everywhere: authenticated AND in the
  group. No email pattern, no domain check, no "is staff" shortcut.
- A superuser bypass is fine, but it is a deliberate, explicitly named
  exception written into the spec, not an accident of how the check
  happens to be coded. State why: usually "so the site admin is not locked
  out of their own app."
- Non-members see a plain access-denied page, not a 404, unless the app
  specifically needs to hide that it exists at all (compare `/home`, which
  does want to hide, versus ustrip, which does not).

## Auth: reuse the User model, but a lighter front door is fine

The shared `User` model and auth backend are not optional; a new app does
not get its own signup/login database. But the *flow* around that shared
model can be lighter than the main site's: the main site's public signup
sends a verification email because it is open to the whole internet; a
five-person invite-only app does not need that ceremony; the account
should just work immediately; access is still gated by the Group above.
Build the login/signup/logout pages inside the new app's own look (not the
main site's branded pages) so a visitor never sees the wrong app's chrome
mid-flow, but log them in against the one shared `User` table underneath.

**Google first, every door (Avi, 2026-11-30).** Every sign-in and sign-up
page shows one big "Continue with Google" button first
(`/accounts/google/login/?process=login&next=<where they were going>`). The
email and password form sits below it inside a quiet `<details>` ("use an
email and password instead"), opened only by the person or by a form error.
We want people on Google, not on passwords. A test per page holds the order:
the Google link comes before the fold, and every password field is inside it.

**No questionnaire after signing up.** A new account goes straight to where
it was heading. No interview, no "tell us about yourself" step, in any app;
the site-wide one was retired the same day because it bothered people and
gave nothing back. If an app truly needs one fact (Books needs the reading
language), it asks for that one fact on one short screen, and only that.

## Interactivity: a JSON API and fetch, not full-page form posts

> **Superseded by Rule 6 above** (full DRF-based CRUD API is now the
> standard). Kept below as the record of what ustrip actually did and why,
> under the default that applied at the time.

Any add/edit/delete/toggle action goes through a small JSON endpoint under
`/<appname>/api/...`, called with `fetch()`, and the page updates the DOM
from the response. No new framework, no DRF: plain `JsonResponse` views,
the same convention already used elsewhere in this repo. A five-person app
does not need a build step or a client-side framework; it needs the page
to not reload every time someone taps a checkbox. A tiny shared JS helper
(one file, a handful of lines: read the CSRF token off a `data-csrf`
attribute on `<body>`, wrap `fetch`, throw on a non-2xx response) covers
every page in the app.

## Testing: exercise the real thing, not just fixtures

Fixture-built tests (creating a `Trip`/`Day`/`Item` directly in the test)
are fine for testing view logic, but they cannot catch a bug in the
*import* logic itself, like the destructive-reseed bug above. At least one
test per app should call the actual management command against the actual
data file that ships in the repo, not a fixture standing in for it. That
is the only test that would have caught the flights/rental-car data never
being modeled, and the only kind that catches "the seed command deletes
things it should not."

## Process weight scales to the app's size

The main site's process (`the_manager.md`, REQ-IDs, a full screen-contract
catalogue) exists because it is a multi-sprint product with strangers as
users, and that process paid for itself in defects caught. A small app for
five family members does not need REQ-ID bookkeeping or a separate
test_plan.md. What it keeps: a spec.md and a backlog.md as the two sources
of truth, updated together; tests for whatever can actually break
silently; informal sprints in the backlog, no heavier ceremony than that.
Decide this explicitly per app rather than defaulting either way.

## Deploy discipline

Dev first, always: build and test against the local dev server, never push
because a step "should" work. Before pushing: run the app's test suite,
run `manage.py check`, and smoke-test the actual pages against real seeded
data, not just unit-level assertions. After pushing: verify the live site
actually picked up the new code before declaring it done. A homepage that
loads is not proof; check for something the old build could not have
(a new CSS class, a new page) and do it with a request that is not served
from a 15-minute cache. A transient 502 right after a push is usually the
new instance still starting, not a broken build, but do not assume that
either way without checking again.

A sprint that adds a Django app also runs `tests/test_spr_13_1.py`, the
portal's registry sweep: every installed app must be in `app/portal.py` or
in its "deliberately out" list. Scoped runs skip it otherwise (PM-26: the
counter app went three days unregistered).

---

## BKM: giving an agent a key, without giving it the house

**The problem this solves.** Every app ends up with one or two jobs that
cannot be done from a chat, because they are writes to production that the
app's own UI deliberately does not expose. In ustrip it was granting a family
member access: everything else could be built and checked remotely, but
letting Yotam in stopped dead at "open `/admin/auth/user/` on your phone and
tick a box." That is a bad place for a job to live when the person is on a
phone, four days before a trip, running three chats.

The tempting fix is an admin API key. Do not build that. An app on this site
shares a database with every other app, so a general admin key is a skeleton
key to other people's accounts, and it will end up pasted into a chat
transcript, because that is how it reaches the agent that needs it.

**Build a key that is boring to steal instead.** The scope is fenced by the
code, so the worst case is bounded by what the endpoint *can* express, not by
who holds the secret:

1. **One job per key.** ustrip's manages the `family` group. Nothing else.
2. **Name the privileged thing in code, never in the request.** The group name
   is hardcoded. A caller passing `{"group": "staff"}` gets `family` anyway,
   because there is no parameter to abuse. Test that.
3. **Never create the principal.** The endpoint grants access to accounts that
   already exist and refuses anything else. Otherwise the key is a way to
   manufacture users on a site that is not only yours.
4. **Never escalate.** No `is_staff`, no `is_superuser`, no password, no email,
   no deleting the account. Revoking access takes away *this app* and leaves
   the person's account alone.
5. **Fail shut.** An unset environment variable must mean closed. The classic
   bug is an empty expected value comparing equal to an empty header, and the
   door standing open in exactly the environment where nobody configured it.
6. **Constant-time compare.** `==` on a secret leaks its length and prefix
   through timing. Django ships `constant_time_compare`; `hmac.compare_digest`
   does the same job.
7. **Log every use, with who and how.** "Who let this person in" deserves an
   answer.
8. **Allow a superuser session as well as the token**, so the endpoint is
   usable from DRF's browsable API while signed in, and still works if the
   env var was never set.

**Write the tests for the refusals first.** In ustrip's suite the refusals
outnumber the happy paths roughly two to one, and that ratio is the point: the
tests are what make it safe to hand the token over, because they are what stop
tomorrow's edit from quietly widening the scope.

**Say the quiet part to whoever holds it.** The token has to travel to the
agent, which means it will sit in a transcript. Treat it as burnable: one
environment variable, rotated by changing it, no redeploy of logic. And be
honest about the blast radius rather than implying there is none — for ustrip
it is "somebody could add themselves to a private family trip planner," which
is annoying and is not a breach of anything else on the site. That sentence
is only true because of rules 1 to 4; if you cannot write an equally boring
sentence about your own endpoint, the scope is still too wide.

Reference implementation: `ustrip/family_api.py`, tests in
`tests/test_ustrip_family_api.py`, and the older convention it follows in
`app/security_api.py`.

### Content is edited in the app, by its owner, never by a deploy (Avi, 2026-10-27)

Replacing one card's photo in bkm was about to take a data migration and a
deploy. Avi: "this should not be a deploy". A personal API token for the
agent was built the same morning and dropped by Avi before it shipped, in
favour of the simpler answer: the app gives its owner a screen.

**The rule.** Every piece of content an app shows has an edit screen in
the app for whoever owns it (for content only Avi owns, a form only Avi
sees), covering every field, the picture included. A deploy is for code;
a migration seeds day one and never changes content after it. When Claude
is asked to change content, it points Avi to that screen, or builds the
screen if it is missing; it does not reach for a migration.

---

## Mistakes we actually made, and the rules that came out of them

Avi, 2026-10-02: "document all your mistakes and add them to the process to
prevent them in the future."

Everything below happened while building blackjack and מט״צים over two days.
Each entry is the incident first and the rule second, because a rule without
the failure behind it gets ignored the next time someone is in a hurry. Several
of these happened **more than once**, which is the strongest argument for
writing them down: knowing the principle did not stop me repeating it.

### 1. A substring is not an assertion

Four times in two days, a test passed because the string it searched for
appeared somewhere innocent:

- `assert "/home/" not in body` failed on `/static/img/home/`, an image folder,
  and would have passed just as happily if the real link were present.
- `assert "bj-state-shaky" in html` passed while every tile was painted solid,
  because the **legend** at the bottom of the page carries those class names.
- `assert "0/4" in html` passed while the tile showed the wrong number, because
  the `title` attribute carried the right one.
- `assert str(other.pk) not in prompt` compared against the digit `2`, which
  matched inside "25 hands". That one can never be made to work.

**The rule.** Assert on the thing, not on text that happens to contain it.
Check a link as `href="/home/"`, not `/home/`. Scope the search to the region
you mean, usually by extracting the `<tbody>` or the component first. Before
writing `assert X in html`, ask where else `X` could legitimately appear on
that page: a legend, a tooltip, an attribute, an asset path, another number.
If the answer is "somewhere", the assertion is already broken.

### 2. Test the surface a person actually touches

- A test clicked a **disabled** button three times to prove a double-tap counts
  once. Clicking a disabled button dispatches no event at all, so the test was
  proving the `disabled` attribute and never reached the guard it was named
  after. Rewritten through the keyboard, which has no `disabled` to hide
  behind, it reached the real path.
- A tap-target test flagged a 22px checkbox that sits inside a 48px clickable
  `<label>`. The target a thumb hits is 48px. The test would have pushed a
  pointless change to a control that was already correct.
- A deal-order test sorted by `parseInt(getComputedStyle(el).animationDelay)`.
  That reads back as `"0.16s"`, and `parseInt` of it is `0`, so every card
  looked simultaneous and the sort silently kept DOM order. It passed for the
  wrong reason until it failed for the right one.

**The rule.** Measure the effective thing: the clickable ancestor, not the
input; the visible text, not the attribute; the real event path, not a
programmatic call that skips it. And when you read a computed style, check its
units before parsing it.

### 3. A test that cannot fail is worse than no test

A test meant to prove that a drill prefers recently-missed cells 40% of the
time mirrored the contract in Python and counted `random.random()` calls. It
measured Python's random number generator. Nothing it did could have failed if
the real code were wrong, and it read like coverage in the suite listing.

**The rule.** A test must execute the code it is named after. If the logic
lives in the browser, drive it in a browser; do not reimplement its contract
next to it. Before keeping a green test, ask what change to the product would
make it fail. If there isn't one, delete it.

### 4. Perturb the property, not the line

The discipline is to break each guard and confirm a test catches it. Five
times, breaking one line changed nothing, and it was not because the test was
weak:

- `read_only` on a serializer field **plus** `perform_create` passing its own
  value. Either alone still holds. (Hit twice: מט״צים's leader ownership,
  blackjack's `is_correct`.)
- An `answered` flag **plus** the buttons being disabled.
- A coupon's `code` read-only **plus** `mint()` generating it.
- A context processor's auth check **plus** `visible_apps` refusing anonymous.

**The rule.** When a perturbation changes nothing, do not shrug and move on,
and do not assume the test is weak. Find out which other thing is also holding
the property. Then either break both and confirm the test fails, or say plainly
that two independent things hold it. "Two things hold this" is a more useful
sentence than a false "one guard, one test".

### 5. When a perturbation proves nothing, suspect the perturbation

- Deleting `partial_update = update` from a viewset changed nothing, because
  DRF's `partial_update` delegates to `update` anyway. The override was still
  there.
- A hardcoded `<a>` added **inside** a `{% for %}` loop cannot render when the
  loop is empty, so the test that empties the registry still passed.
- Breaking a `return False` that no current input can reach changed nothing,
  because it was unreachable: every app used one of the three known branches.

**The rule.** A perturbation that leaves the suite green is a claim about your
perturbation first and the test second. Confirm the defect you introduced is
actually reachable. The unreachable-branch case is worth its own note: if a
guard cannot be reached by any current input, write the test that constructs
the input, because the branch exists for the day somebody adds a fourth case.

### 6. Screenshot what you build, at least once

`.bj-card` was both the drill's playing card (64×90, fixed) and the front
page's section card. The playing-card rule came later in the stylesheet and
won. The front page rendered with 64px tiles and text spilling across the hero
**for four sprints**, and I shipped it to production twice.

Nothing caught it. The measurement pass checks sideways scroll and tap targets,
and a 64px box overflows nothing and has no small tap target. Every other test
reads HTML, where a collapsed layout and a correct one are identical markup.

The same week, a screenshot caught RTL bidi mangling every coupon URL into
`/http://babook.co.il/blackjack/redeem/ABCD2345`. The `href` was correct; what
was broken was what a person sees before deciding to send it.

**The rule.** Look at every screen you build, as an image, once. HTML-reading
tests cannot see layout, and layout is most of what a person experiences. Then
write the general guard rather than the specific one: *every tile is a real
share of its container and its own text fits inside it* catches this collision
and the next one, whatever the class names are.

### 7. Namespace component classes, or they will collide

Same incident, different lesson. `.bj-card` was a reasonable name twice.

**The rule.** Name a class after the component, not the concept:
`.bj-playing-card` and `.bj-tile`, never two meanings of `.bj-card`. A
collision in CSS is silent, order-dependent, and survives every test that reads
markup.

### 8. A page that POSTs needs a CSRF cookie

The drill recorded every hand through `fetch`, and the page never rendered a
form, so Django never set a `csrftoken` cookie. Every POST was refused. The
offline queue then correctly dropped them as unfixable 4xx. A person would have
drilled happily while **nothing was recorded**, and no HTML test could see it.

**The rule.** A page that posts without rendering a form needs
`@ensure_csrf_cookie`. And a retry queue that drops 4xx must be paired with a
test that something actually arrives, because "drop what will never succeed" is
right for one bad row and catastrophic for a systemic refusal.

### 9. Do not run a formatter across a shared tree

`ruff check --fix tests/` rewrote 55 test files belonging to other sprints and
two other sessions' in-progress work. Undoing it precisely took longer than the
original task, and one file had to be rebuilt from `HEAD` plus a hand-applied
hunk.

**The rule.** Scope every automatic fix to the files you are editing. On this
repo, where two or three sessions share one working tree, check
`git status --short` before and after anything that writes more than one file,
and stage only your own paths.

### 10. Keep status honest, including about yourself

Three separate times, a document said OPEN about something already decided: two
מט״צים backlog rows, and blackjack's Q1 and Q4 which Avi answered in the same
message that settled them. He reads those lists to decide where to spend an
evening.

And once, I ended a turn saying "starting now" having built nothing, which read
as progress.

**The rule.** When a decision lands, update the status in the same commit that
acts on it, not in a tidy-up later. Never report intent as progress: say what
exists, and if nothing exists yet, say that.

### 11. Say "pre-existing" only after measuring

I attributed a 242px horizontal overflow to the site's nav drawer because the
drawer appeared in the offender list. It was not: the drawer appears on pages
that do not overflow. The real cause was `A.training-hero` rendering 1440px
inside a 1116px column, found by comparing the same page signed in and signed
out.

**The rule.** "That was already broken" is a claim like any other. Prove it by
removing your change, or by finding the same symptom somewhere your change
never touched. Then record the numbers, not the theory: the first theory for
that overflow (`min-width: 0` on flex children) was wrong, and a wrong theory
in a backlog gets tried, fails, and teaches the next person to distrust the
report.

### 12. Watch your line endings when scripting edits

A Python script rewrote `spec.md` with different line endings, turning a
one-line change into a 1,959-line diff that buried the actual edit. It had to be
normalised and the commit amended.

**The rule.** When editing files from a script, read with `newline=""`, detect
the file's existing ending, and write it back the same way. Check
`git diff --stat` before committing: a one-line change that reports hundreds of
lines is a line-ending flip, not a change you made.


### 13. A class that styles nothing is silence, not an error

Building blackjack's sharing screen I wrote `class="bj-btn-quiet"` to make a
second-rank button quieter, and `class="bj-lede"` to set an intro paragraph.
Neither existed in the stylesheet. Three gold buttons shouted equally on that
screen and one of them closes a shared link for good. Nothing failed, because
an undefined class is not an error in CSS, it is nothing at all, and every test
that reads HTML sees the same markup either way.

This is the `.bj-card` collision's quieter sibling: CSS fails silently in both
directions, by colliding and by not existing.

**The rule.** Guard it structurally: every class the markup uses is a class the
stylesheet defines, with the deliberate exceptions listed by name so leaving
one unstyled is a decision somebody wrote down. The test is twenty lines and it
caught its first real orphan on the run it was written.

### 14. Scope an assertion to the element, not the page, including the title

Methodology entry 1 again, with a new hiding place. A test proved a shared link
was frozen by searching the page for `"100%"`. Under perturbation the page
showed `25%` and the test still passed, because the `<title>` carries the
frozen headline and the headline still said 100.

**The rule.** The list of innocent places a string can hide now reads: a
legend, a tooltip, an attribute, an asset path, another number, **and the page
title**. Extract the element you mean and assert on that.

### 15. Show the thing where the moment happens

The blackjack spec promised a note every twenty hands. It was written at the
twentieth hand, stored, and shown on the history page. Nobody opens the history
page mid-drill, so the feature the spec described at the table was never seen
at the table. Every test passed, because every test checked that the note
existed.

**The rule.** When a feature is "after X, the person gets Y", the test is that
Y appears on the screen where X happened, driven through that screen. A note
that exists and is shown somewhere else is a feature on paper. The walk-through
that found this was the first time anyone had played twenty hands as a user
rather than posted twenty attempts as a test.

### 16. A rule applied to the case that prompted it is not yet a rule

"Five columns is a thumb" was written for the hard table, which is the widest
and the one a beginner reads most, and the hard table was split. The soft,
pairs and doubles views stayed ten columns wide for five sprints, with the 8,
9, 10 and A columns off the left edge of a phone behind a scrollbar hidden on
purpose. The spec stated the principle and the code applied it once.

**The rule.** When a principle lands, grep for every place it applies before
closing the sprint, and write the test over the principle, not the instance:
*no cell on any view sits outside a 390px viewport*, not *the hard table has
five columns*. The first catches the next view somebody adds; the second
passed while three views were broken.

### 17. Nothing that runs at import may touch the persistent disk

Books' storage helper created `media/books/` the moment it was built, and a
model's `ImageField(storage=...)` made Django build it while the models
loaded. Locally that is harmless. On Render the models load during
`collectstatic`, in the build, before `/var/data` is mounted, and the deploy
failed in forty seconds with nothing in the app's own tests to show for it.
The sprint before had the same helper and deployed fine, because nothing
referenced it yet.

**The rule.** Code that runs at import time (module level, model field
arguments, app `ready()`) may read settings and nothing else: no `mkdir`, no
file open, no network, no database. Create folders on first write, which is
what Django's storages already do. And when a deploy fails fast, read the
GitHub Deployments API for the service (`/repos/<owner>/<repo>/deployments`,
then `/statuses`): a failure forty seconds in is the build, not the app.

### 18. Something added to the shared frame needs the whole app's tests

Books' notification bell went into the base template, so every page counted
the person's unread notifications. On the one request that deletes a
person's Books profile, the page that follows rendered with a profile that
no longer existed, and crashed. BK5's own tests never deleted anyone; a BK1
test did, and only the whole Books suite ran it.

**The rule.** Anything in an app's base template must survive every state of
the person: signed out, not onboarded, just deleted on this request. Adding
to the base template means running every test of that app before the
sprint is called done, not only the sprint's own.

### 19. Colours made in code escape the colour checks

The `--bk-*` tokens are guarded, but the spine palette lives in
`books/shelf.py` as data. As tall spines it looked fine; when "near you"
used the same pairs for 15px text, two gold pairs measured 3.6:1. The screen
contract caught it only because that screen happened to show those pairs.

**The rule.** Every colour pair the code generates gets a unit test over the
whole list (Books: `test_every_spine_colour_pair_is_readable_as_body_text`),
not only the pairs a screen happens to render.

### 20. A count after a filter on the same relation counts the filtered rows

`Circle.objects.filter(members__profile=me).annotate(n=Count("members"))`
showed "1 members" for a circle of three: the filter and the count share one
join, so the count is of the rows the filter kept (me). The tests built a
circle of one and were happy. A screenshot of a two-person circle was not.

**The rule.** Annotate counts before filtering on the same relation, or
filter with a subquery (`pk__in=...`), and write the test with at least two
rows on the relation so the wrong number can appear.

### 21. Read the numbers on the screenshot against the data you seeded

The screen contract checks tap targets, contrast and labels; it does not
know that the club you seeded has two members and three books. Two wrong
numbers (the member count above, and "no books offered" on a page whose
owner had offered two) were visible only to a person comparing the picture
with the seed. That comparison is cheap and is now part of looking at the
screens at sprint end.

**The rule.** When you look at a screenshot, read every number and empty
state on it against what you know the seeded world contains.

### 22. Background work a person waits on must heal itself and always say where it is

Books read shelf photos on a daemon thread in the web process. Two deploys
on 2026-10-19 restarted the process mid-read; the threads died and the scans
sat as "reading" for good. `run_pending()` existed, but nothing was
scheduled to call it, and the page said nothing. Avi found it by using the
app: "it disappeared and nothing is waiting for me".

**The rule.** A job a person waits for is recovered from the person's own
page visits (Books: `shelf.heal`, five minutes, three tries), always ends in
a state the person sees (including "failed, try again" with the same
input), and leaves its result where it keeps reminding them (Books: the bar
on every page, and the bell). Every deploy is a restart: test what happens
to work in flight.

### 23. A picker must offer every value the stored data can hold

The Books taste survey built its list from the genre tree but filtered to the
top level: six headings, while records, recommendations and saved answers
used the forty genres under them. A saved "fantasy" could neither be chosen
nor seen. The tests set taste in code, never through the form; the
screenshot, read against the seed, showed it.

**The rule.** For every choice list, a test that it offers every value the
stored data can hold, and that a saved answer shows as chosen
(`test_the_survey_offers_every_genre_and_shows_my_answers`).

### 24. A setting that limits cost is not a limit until you have measured it

Books' web lookup is priced per search (about one cent each), so the code
passed OpenAI's `max_tool_calls=2` and budgeted on two. One real call ran
three searches anyway; asking for one search in the prompt was obeyed once
in three and then lost the ISBN. The unit tests used a fake client, which
obeys whatever the code assumes.

**The rule.** Before a cost estimate goes to Avi, one real call, and read
the actual count and bill from the response. Budget on the measured number
(Books: $0.04 reserved a book), and keep a hard daily cap in our own code
(`BOOKS_WEB_DAILY_USD`), never the vendor's knob alone.

### 25. On a phone, the content comes first; options fold

Avi, 2026-10-20, on his phone: "most of the area of the screen is a search
button, and I don't see the books." Every Books list screen opened with a
title, an explaining sentence, five buttons and a four-field filter form;
on the library not one book showed without scrolling. The screen contract
passed: nothing overflowed and every target was 44px. It measured fit, not
priority.

**The rule.** On a phone the first row of a list screen starts in the top
half of the first screen, and a test measures it
(`test_on_a_phone_the_list_comes_first`). The pattern, for every app: one
main action as an icon in the page head, the rest in a "more" menu
(`bk-pagehead`, `bk-menu`); search and filters behind one slim line that
opens on tap and stays open when a filter is active (`bk-filterbox`); list
rows of two lines, not cards; explaining sentences hidden under 700px
(`bk-intro`).

### 26. A real key in the developer's environment reaches the tests

This machine has a real `OPENAI_API_KEY` in its environment, and Books
turns its paid features on whenever a key exists. Each Books test file was
meant to clear it; the ones that did not could make real, billed calls, and
the threads those features start outlived live-server tests and locked the
test database (found at BK10's sprint end). No real call was found in the
logs, which was luck.

**The rule.** One shared fixture (`tests/conftest.py`) blanks the key and
switches off background sweeps for every `test_books_*` test; a test that
needs a key sets a fake one and replaces the client.

It happened again in gallery (2026-11-09): the upload tests were written
before the upload called a model, and the sprint that added the call made
them reach the real key. The guard was added to the new chat tests only.
**So:** every app's test files blank the key from the app's very first
test, before any AI feature exists, because a later sprint will put a model
behind a path an old test already walks.

### 27. Test the task on a phone, not only the pages

Books' "start reading" passed the screen contract on every page. Avi tried
it on his phone and could not use it: his books in a long drop-down, no
search, and a second screen before any Start button. No test had done the
job itself, and the screenshots had two books where his library has
dozens.

**The rule.** Every new flow gets one browser test at phone size that does
the person's job start to finish
(`test_on_a_phone_a_reader_can_find_a_book_start_and_finish`), with a
realistic amount of data, and the builder walks it once before shipping.

### 28. Detail pages: one main action on top, the rest folds with its value showing

Avi, 2026-10-20: "it's nice, not amazing." Mistake 25 had fixed the list
screens; the detail pages still opened every form at once. A copy's page
was one long form (place, condition, notes, three offers, rarity, twice),
a book's page had the review and correction forms open, home stacked five
big buttons and a large "0", and photo uploads showed the browser's raw
"Choose File" box.

**The rule.** A detail page opens with what the thing is and its one main
action ("Start reading"). Every other form folds into a `bk-filterbox`
whose summary shows the current value (where it is, what is offered), and
opens by itself when it has an error or something active. Never show a
raw file input: a big labelled button, with the input over it, sends on
choose. Zero is not a score: an empty streak says how to start one.

### 29. On a phone, a too-wide page hides from an overflow check

The new welcome page passed the screen contract on a phone, and its
screenshot came out 536px wide on a 390px phone: the demo shelf stretched
its grid column. A mobile browser zooms out to fit a page that is too wide,
and then `clientWidth` grows with it, so a check that compares every
element against `clientWidth` can never fail on a phone.

**The rule.** The overflow check takes the device's width as an argument
and also fails when `document.documentElement.scrollWidth` is larger
(`OVERFLOW_JS` in `tests/test_books_screens.py`). A grid that holds a
scrolling strip gets `minmax(0, 1fr)` columns and `min-width: 0` children.

### 30. In Hebrew, check anything with a direction or a sign by eye

The page wheel passed its browser tests (a drag forward raised the number,
a drag back stopped at the first page) and still looked wrong on the
screenshot: its ruler put the pages ahead on the right, so a forward flick
pulled the next page away from the middle, and the "−1" button read "1−".
A test reads values; it does not see which way things move or where a
minus sign lands in right-to-left text.

**The rule.** Any widget with a direction (a ruler, a slider, a carousel,
a page turn) is laid out from the reader's side: in Hebrew what is ahead
comes from the left. A label that is a signed number or a range (−1, +10,
3-5) gets `dir="ltr"`. Both are checked on a right-to-left screenshot
before shipping, not only by the tests.

Text people type is the same problem (gallery, 2026-11-09): the card
"BKM: GitHub Pages מאפס" read backwards on a Hebrew page, and a Hebrew
blurb lost its full stop to the wrong side on the English page. Every
element that shows typed text (titles, names, descriptions, comments) gets
`dir="auto"` from the first template, and CSS aligns it with the page so a
card does not zigzag.

### 31. A ring drawn with a radial mask needs `closest-side`

The reading dial's inner ring (how far into the book) passed every test and
was invisible on the screenshot. `radial-gradient(circle, ...)` sizes the
circle to the box's farthest corner, about 1.41 times the radius, so a
mask stop at 90% falls outside the box and hides the whole ring. The tests
saw the element and its numbers; only the picture showed nothing drawn.

**The rule.** Rings and donuts made with a radial mask use
`radial-gradient(circle closest-side, ...)`, so the percentages are of the
real radius; and any new drawn shape is checked on a screenshot.

### 32. A timer counts only while its screen is in front; a sheet opens without the keyboard

Avi, 2026-10-21, using the reading timer: it kept counting after he left
the screen, and opening "what I think" popped the phone keyboard although
he meant to speak. Both were built to the letter of the request (a
timer from start to end; a box to write in) and missed how the phone is
held.

**The rule.** A clock that measures a person's activity pauses when its
screen is hidden or left (`visibilitychange`, `pagehide`, a beacon to the
server) and resumes on return; the server subtracts pauses. A sheet or
dialog never focuses a text field on open (on a phone that opens the
keyboard); focus goes to the likely first action, and when voice is
offered, the microphone comes first.

### 33. Watch a deploy on the site, not by hammering the API

After the candle push the deploy check said "none" for fifteen minutes.
The loop polled the GitHub Deployments API every 20 seconds without a
token, ran out of GitHub's 60 anonymous requests an hour, and read the
rate-limit answer as "no deployment". Meanwhile another chat had pushed
on top, so the deployment to watch had a different commit anyway.

**The rule.** Confirm a deploy by asking the live site for something only
the new code has (a class in the CSS, a string in a script), every 20 to
30 seconds. Use the API at most once to find the deployment, and check
an API answer for an error before reading it as a state.

### 34. Test at the narrowest phones, not one convenient width

Avi, 2026-10-21, on his phone: the page is a little wider than the screen
and slides left and right. Every check ran at 390px, where the header
(wordmark, language, the new streak flame, the bell, the name, sign out)
just fitted; it needs about 380px, so on 360px and 375px phones, most
Android phones and many iPhones, the whole page grew wider. The header had
gained one item at a time, each passing at 390.

**The rule.** Phone checks run at 320, 360, 375 and 412 as well as 390
(`test_on_every_phone_width_the_page_never_slides_sideways`), and measure
the header on its own. A phone header holds three or four items at most;
the rest (language, sign out) lives in settings. As a safety net,
`html, body { overflow-x: clip }`, which does not break sticky bars.

### 35. A question that hides when the data is known never shows once automation fills the data

Avi asked to be asked how many pages a book has when he starts it. The
question was built to appear only when the catalogue did not know; the
automatic enrichment had already filled a count for his book, so he was
never asked, and had no way to correct a wrong count. Tests passed because
their books had no count.

**The rule.** When the person asks to be asked, always ask, filled in with
what is known, and let the answer stand for them alone when it differs
from shared data. Test the question with data the automation would have
filled, not only with blanks.

### 36. Every way of pointing: a finger, a mouse, a wheel

Avi, 2026-10-22, on a computer: the mouse moved the books and not the
shelf. On a phone a swipe is the browser's own scrolling and a long press
picks a book up; a mouse has no swipe, so a drag either did nothing or, in
the living view, grabbed a book at once. Every shelf test used a phone or a
mouse that picked books up; none panned with a mouse.

**The rule.** A widget that scrolls or drags is tested with each pointer
it will meet: a finger on a phone, a mouse drag and the wheel on a
computer. With a mouse, a drag pans and holding still picks up, the same
gesture as a long press (`test_on_a_computer_the_mouse_pans_the_shelf_...`).

### 37. Never measure an image while drawing a page

The first build of real spines read each spine's width and height from the
image file while building the shelf. On Render the files live in cloud
storage, so every visit to the home page fetched every spine image just to
measure it. Found by reading the code after the push, before anyone felt
it.

**The rule.** Keep an image's width and height in the database when it is
made (`ScanItem.spine_w`, `spine_h`), and never touch `ImageField.width` or
`.height` on a page; a test makes that access fail.

### 38. Whoever sees a mistake in shared data needs a way to fix it

Avi found a wrong title on a book and could not change it. Direct edits
were open to staff and to whoever had typed the book in by hand; books from
shelf photos are created by the system, so almost nobody could fix them,
only file a suggestion that waits for a curator.

**The rule.** The people closest to a shared record (here, whoever holds a
copy of the book) can fix it directly, and every direct change is kept with
its old value as an accepted correction, so curators can see it and put it
back. Gate by trail, not by permission, when the people are trusted and the
change is reversible.

### 39. A safety net can blind the check it backs up

After the page was set to clip sideways overflow (mistake 34's safety net),
the phone-width test still measured `document.documentElement.scrollWidth`,
which the clip keeps equal to the screen. A new friend's-library page then
stretched past the screen on a long shelf and the test passed; the
screenshot caught it (the shelf inside a grid column, mistake 37 again).

**The rule.** When a safety net hides a failure, move the check to where
the net cannot reach: here every element's own position against the screen
width, outside shelves that scroll on purpose, with enough content (a long
shelf) to push. Prove the check by running it once against the bug.

### 40. Walk the newcomer's road as the newcomer, from the link to the first screen that pays off

Avi, 2026-10-22, after sharing his invite: "the experience of an invited
user is not good." Every page of friends had its tests, and the invited
person's road through them had none: the welcome page barely said who
invited them, sign-in and the form said nothing, the taste survey stood
between joining and the friend's shelf, the shelf arrived light while the
inviter's was dark, and the spine pictures were still loading so the shelf
looked empty.

**The rule.** For every way a new person can arrive (an invite link, a
share, search), one browser test walks the whole road as that person,
with a fresh account and the defaults a newcomer gets, from the link to
the first screen that pays off; and that screen is checked with its data
actually loaded (here: the picture class appears only once the image has
arrived). Build the road so each step names the reason to go on.

### 41. Image work inside the web process: decode small, a few at a time, let go

Render restarted the web service for exceeding 512MB. The background job
that re-read old shelf photos decoded each 4000px photo two or three times
at once (about 180MB at the peak) inside the one gunicorn worker, 25
photos in a row, while pages were served.

**The rule.** Image work that runs inside the web process decodes at the
size it needs (JPEG draft mode), closes what it opens, collects garbage
after each item, and takes a few items per pass. One API client per
process, not a new connection pool per call. Watch the host's memory
graph after shipping such a job.

### 42. Many small private images go to the browser from storage, not through the one web worker

Avi: "the spine pictures load slowly." Each of twenty pictures was streamed
from the bucket through the single sync worker, one after another, on
every visit.

**The rule.** Serve many small private images with links signed for the
day (same link all day, so the browser caches them), straight from the
bucket, in parallel; keep the app's own endpoint as the fallback for the
disk. And while a picture loads, show the text it will replace.

### 43. Count what a person did as they do it, not when they close it

Avi read for ten minutes, left the screen, and got neither the time nor
the streak day: a sitting's time was written only when "done" was pressed,
and the day was counted only then. What people do is leave: lock the
phone, switch apps, put the book down.

**The rule.** Progress a person earns over time is saved as it accrues
(a heartbeat every minute or two, and the moment the screen is left) and
counted from what is saved, so closing the app, a dead battery or a
forgotten button never loses it. And the button that ends a sitting says
it is only a break ("that's it for now"), with the reassurance that the
time is kept, so nobody avoids pressing it or thinks they finished.

### 44. A browser API is tested with the events the real device sends, not the ones the spec describes

Avi recorded a thought on his phone and got it three or four times. The
voice notes added every "final" result of each update to what was already
heard. That is right by the spec, and wrong on Android Chrome, which sends
results it already finalized again on every update, growing ("I think",
"I think this", "I think this book"). Our fake recognizer sent one clean
result, so the test passed.

**The rule.** A fake for a device API plays back what the real device
sends, the worst one we support (here Android), not the tidy case. And
code reading a stream of updates rebuilds the whole from each update
rather than adding to a running total.

### 45. When a fact starts being written earlier, find everyone who read "it was not there yet" as an event

The streak screen on home showed when "done" found the day not yet counted
before it and counted after it. Mistake 43 moved the counting earlier (a
heartbeat while reading), so by the time "done" was pressed the day was
almost always counted already, and the streak screen quietly stopped
appearing. No test failed: the tests for the moment ended a sitting
without a heartbeat in between.

**The rule.** When a change makes something get written sooner or more
often, search for every place that inferred an event from its absence
("was it there before this?") and give that event its own definition
(here: the day without this sitting was under five minutes, and the screen
did not already celebrate it). Test the event along the new path too.

### 46. Build an image feature against made-up photos with known answers, from a real camera

Avi asked for the cover photo to be found and straightened on the phone.
There were no angled cover photos to test with, so photos were made up:
covers on wood, plain, dark and cloth tables, with a hand on the edge in
some. The first made-up angles were not a real camera's (a turn plus a
shear), and the proportion formula, which is right for a real camera,
looked wrong on them. With a true 3D camera the same formula was right in
nearly every case. Tuned on 60 photos, it was then judged on 100 it had
never seen: 93 within 2%.

**The rule.** For an image feature without real samples, generate photos
whose true answer is known, with the physics of the real thing (a real
camera projection, real-looking surfaces, a hand in the way), measure every
change on the same set, keep a second set aside for the verdict, and put a
small version of the set in the test suite. Look at the failures as
pictures, with the true answer drawn over the guess, before changing
anything.

### 47. A screen test stubs every outside source, keyless ones too

The library's "add a book" screen test searched Google Books for real on
every run: no key is needed, so mistake 26's guard (blank the paid key) did
not catch it. One day Google answered 429, the lookup's thread was still
writing when the test ended, and four screen tests failed with "database
table is locked" in the middle of an unrelated sprint. Proved pre-existing
by stashing the sprint's changes and running the same test (mistake 11).

**The rule.** A module that drives real pages stubs every outside source
(`catalog.lookup`, and whatever the next app's equivalent is) in its
autouse fixture, keyed or not; a test of the source itself replaces the
stub with its own fake.

### 48. The control follows the shape of the decision, not the word the person used

Avi asked for "checkboxes" on every row of his library: show, give, lend,
sell. Four boxes went in, side by side. He looked and said: the box by the
title means nothing, take it out; and the real shape is one box, show or
not, and under it one small menu of how the book is offered. The data had
said so all along: "show" is a gate, and the ways of offering are one
choice at a time.

**The rule.** Before drawing a row of controls, write the decision down as
the person makes it: which parts are a gate (yes or no), which are one
choice among several, which are many at once. A gate is a box; one choice
among several is a menu or radios; only "many at once" is a row of boxes.
And a control that already sits on the row for another reason (here, a
bulk pick box) is removed when the row's job changes, not left to confuse.

### 49. JSON inside a script tag is HTML too

The shelf's books went into the page as `{{ books_json|safe }}` inside a
`<script type="application/json">`. `json.dumps` escapes quotes, not `<`,
so a book called `</script><img onerror=...>` closed the block and ran in
every viewer's browser: the owner's, every friend's, and anonymous visitors'
through the invite link. The same pattern sat in blackjack, the dashboard
and the analytics queue.

**The rule.** JSON that lands inside a `<script>` is written with `<`, `>`
and `&` as JSON escapes (`\u003c`...), through one helper per app
(`script_json`), or Django's `json_script`. `|safe` on anything that came
from a person is a finding until proven otherwise. The test puts
`</script>` in a title and reads the page.

### 50. Members' markdown is cleaned after rendering, not trusted

Forum threads, posts, project stories and comments were rendered with
python-markdown and `|safe`. Markdown passes raw HTML through, so a
`<script>` or an `onerror=` ran for every reader, staff included.

**The rule.** HTML made from a person's text goes through a sanitizer with
an allowlist (`nh3.clean`) before `|safe`. Author-only content (lessons,
blog) may keep its HTML, and that exception is written down.

### 51. The security sweep: patterns to grep for before saying "secure"

The 2026-10-24 review found its issues with a short list of searches, not
with insight. Keep the list and run it at every launch:

- `|safe`, `mark_safe`, `autoescape off`: who wrote the text behind each?
- `json.dumps` rendered into a page: is `<` escaped?
- `csrf_exempt`, `AllowAny`: what gate replaces the one removed?
- `redirect(request.(POST|GET).get("next")`: validated against the host?
- `== expected`, `!= expected` on a secret: constant-time compare, and
  fail shut when the setting is empty.
- `fields = "__all__"` and generic serializers: is any field a credential
  (a token, a code, a key)? It is write-only, for every role (mistake 125),
  and the change log keeps only a fingerprint of it (mistake 134).
- A `hidden`, `published` or `active` flag: is the hidden row filtered out
  of the public API too, not only out of the page? And can the row's owner
  write the flag back through the API (mistake 126)?
- Every writable foreign key in the API, listed by introspection (fields
  that are not read-only and are related fields): does it route the row (to
  whom it goes, who decides it)? Then the server sets it. Does it point at
  another row? Then that row is checked to be in the writer's scope
  (mistake 143).
- Every `perform_create` beside its `perform_update`: each check the create
  makes on a field (a foreign key, a slug, a key) is made again when an update
  changes that field. A PATCH test per checked field (mistake 144).
- Every row someone decides on (approved, returned, signed): the decision
  freezes it, and its author's update is refused once decided, in the API as
  on the screen (mistake 145). "Decided" is wherever the decision is written,
  not only a status on the row itself: a request a leader answered on the
  person's own record is decided too (mistake 146).
- A model whose circle narrowed (hidden, owner-only): every
  `get_object_or_404(Model, slug=...)`, every form that takes its id and
  every foreign key to it asks the same check as its own page (mistake 130).
- `serve(`, `MEDIA_URL`: what lives under the public folder, and is any of
  it private? Private files get their own folder and a checking view.
- Every paid call site (`OpenAI(`, `responses.create`, `transcriptions`):
  who can reach it, from how many accounts, with what daily cap, per person
  and for the whole site. Instant signup plus an uncapped paid call is a
  bill with no ceiling.
- Every login form: is a failure counted and locked (django-axes covers
  all of `django.contrib.auth` and /admin/ at once)?
- Public write endpoints (counters, hits): a per-address throttle.
- Every guess counter (`cache.incr` on a key built from
  `HTTP_X_FORWARDED_FOR`): the first entry is the visitor's to write, so a
  cap on a typed secret also has a site-wide count (mistake 135). So does
  any abuse cap (mails sent, paid calls, public writes) whose every key
  the visitor can choose; grep every `cache.incr`, not only the one you
  fixed (mistake 136).
- Headers: CSP (at least `object-src`, `base-uri`, `form-action`,
  `frame-ancestors`), `nosniff`, `X-Frame-Options`.
- Secrets: grep the tree for key shapes; a local settings file with real
  keys is one `cat` away from a transcript. Keep them in `.env`.

Run each item in the sprint that creates its subject, not only at launch
(gallery, 2026-11-09): the skill chat shipped in SPR-G.6 with a ceiling per
chat and no daily cap, and the cohort look was copied in SPR-G.1 with text the
contrast check fails; both waited for the final sweep, by when they were in
every screen and every test. The sprint that adds a paid call checks its caps;
the sprint that copies a look runs the screen contract on the copy.

And when the person says "the search uses AI?", the right answer may be to
stop using it: a client-side match over the rendered cards costs nothing,
leaks nothing and cannot be abused.

### 52. A new form control runs the narrowest-phone test the day it ships

The library rows' offer menu went out with 14px text. On an iPhone a field
under 16px makes the page zoom in when touched, then slide sideways: the
exact failure mistake 34 had already closed. The sprint ran its own tests
and the library screens, not the all-widths phone test, which would have
named the menu at once; it did, a day later, in another sprint's run.

**The rule.** Any sprint that adds a field, a select or a text box runs
`test_on_every_phone_width_the_page_never_slides_sideways` before it ships,
whatever else it runs. A rule that a sweep enforces is only enforced when
the sweep runs.

### 53. "Sent" is what the mail backend said, not what the code hoped

מטצים told the program manager "sent" for leader mails that never left.
Both mails called `send_mail(..., fail_silently=True)` inside a `try` that
returned `True`, so a refused send read as success; and the
appoint-by-email screen made a leader in silence, with no mail at all. The
mail bot had pointed the client at that screen the day before without
walking it. She found out from two leaders who never got access.

**The rule.** A screen says "sent" only from the backend's own answer
(`send_mail` returns the number sent: use it, and drop `fail_silently`
inside a `try` that already catches). A test sends with the backend
refusing and asserts the screen says "not sent". Every path that gives
someone access sends the same mail through one function, so a second door
cannot forget it. And before pointing a person at a screen, walk it once
as them, end to end, to the mail in their inbox.

### 54. Mark each item handled by its id; never infer "handled" from time

The mail bot treated a client mail as new only if it was later than the
bot's last reply in that thread. A mail that arrived while the bot was
still working on the previous one was older than the reply the bot then
sent, so it was skipped. It was answered three hours later, only because
another mail started a run. The same day the bot's heartbeat went stale
during a two-hour job (it was written only at the start of a run), and the
watchdog mailed "silent" about a bot that was busy.

**The rule.** A worker that consumes a queue writes down the ids it is
taking at the start, and marks each one done (a Gmail label, a status
column) only after it is really done. "New" means "not marked", never
"later than my last action". A heartbeat beats while busy, not only when a
run starts, or the watchdog cries wolf and the real alarm gets ignored.
The bot's rules live in `C:\Users\avisa\.claude\matazim-mail\check.md` and
`run.md`, outside this repo.

### 55. A one-time door lets its own holder back in; every door mails

dentist's patient link checked "used or expired" before "is this already
theirs", so a patient who opened their own link twice (a refresh, a back
button) was refused. And the first invitation path built (the superuser
creating a clinic) made the invitation row and sent no mail, because the
mail function came a sprint later. Both caught by the refusal tests
written first (postmortems PM-60).

**The rule.** For a one-time link, ownership first, validity second: the
owner coming back is a no-op success, and the second visit is tested for
the owner and for a stranger separately. Every path that grants access,
including the first one built, goes through the one function that also
sends the mail, and a test counts the mails per path. Two browser-test
notes from the same sprint: `inner_text` applies `text-transform`, so
compare lower-case; and strip `<option>` labels before an "English only"
check, because a language named in its own script is not the UI's
language.

### 56. A middleware is placed by what it reads, and a sweep knows its own alphabet

dentist's middleware for the tried role was put first in `MIDDLEWARE`
out of habit, before the session and the user exist, and silently did
nothing until three tests said so. The same sprint, the class-defined
sweep (mistake 13) failed on `dn-seg--root_canal` because its regex did
not allow an underscore (postmortems PM-61).

**The rule.** A middleware that reads the session or the user goes after
`SessionMiddleware` and `AuthenticationMiddleware`, and one test asserts
through a real request that the state reached the view. A sweep over
names matches the alphabet the stylesheet allows (letters, digits, `-`,
`_`). And a row of tap targets on a phone is sized by the thumb: when
eight do not fit the width at 44px, the row scrolls in its own box
rather than shrinking.

### 57. A page in another language than the site prints its dates in the site's

bkm is English on a site whose default language is Hebrew. Comment dates
came out with Hebrew month names, and the "every screen is English" test
passed, because the pages it read had no comments on them (PM-63).

**The rule.** An app whose language is not the site's switches it on in
its own base template for the whole page (`{% language "en" %}` around
everything), and its language test first puts every localised value on
the page: a date, a number, a plural. An empty page proves nothing.

### 58. A grid item needs both axes, and a track needs `minmax(0, ...)`

Twice in a week a grid passed every test and broke on the screenshot.
cohort's card gave two items `grid-row: 1` and no column, so the grid
opened a second column (PM-62). bkm's one-column track was `1fr`, so it
grew to a `git clone` line and a long link and the page slid sideways at
every width (PM-63).

**The rule.** Place a grid item on both axes (`grid-area: 1 / 1`) or not
at all. Size tracks with `minmax(0, 1fr)`, give children `min-width: 0`,
let commands scroll in their own box and links break
(`overflow-wrap: anywhere`).

A third time, design3d (PM-66): the rule went on the outer grid and not on the
grid inside it, whose one column a text box sized with its default 20
columns. Every grid or flex container that holds a form control gets
`minmax(0, 1fr)` columns, and the control `flex: 1 1 0; width: 0;
min-width: 0`. Put `white-space: pre-wrap` only on the element that holds
the person's text, never on a wrapper the template indents.


### 59. A heavy outside program gets a whole-group kill, a memory ceiling and a recipe

design3d runs OpenSCAD on the model's code (PM-68). An ordinary request,
"fillet the edges", made the model round a part that already had a hole:
159 s on a fast PC, minutes on the server. The time limit killed only the
launcher, not OpenSCAD under it, and nothing capped its memory on a 512 MB
server, where running out restarts the service and loses every running turn.

**The rule.** Start the program in its own process group, kill the whole
group at the time limit, and set a memory ceiling well below the server's;
a test proves a child of the program dies too. Time the heavy common
request, not only the simple one. A model told "avoid X" also gets the
fast way to do what X does. A long job keeps a trail the person can open:
each step, when, and what failed.

### 60. A live update moves everything that depends on it

design3d's page redrew the part, its sizes and its versions when a new part
was built, but not the download buttons, which still pointed at the old
part until a reload (PM-69).

**The rule.** When a page updates something live, list every control that
depends on it and update them all. The browser test uses that control after
the live update, not after a reload, and checks that no id is used twice.

### 61. A test that needs the real function keeps it before the fixtures stub it

design3d's test file replaces the build with a fixed cube for every test;
a new test of the real build silently got the cube (PM-70).

**The rule.** Keep a reference to the real function at import time and call
that in the tests that need it. A cached lookup never keeps an empty answer.

### 62. A new program for the server is proven on the server

design3d's faster OpenSCAD passed every test on the PC and could not start
on Render, which lacked the libraries it needs; every build failed in
production until another session fixed it (PM-71).

**The rule.** The deploy runs a real job with the new program (not
`--version`) and falls back to the last version that worked. The work is
done when that job has passed on the server, not on the PC.

### 63. A checker runs over real outputs before people see it

design3d's print checks passed their hand-made test shapes and still raised
three kinds of false alarm on real parts; running them over the 60 parts of
the engine evaluation found all three before anyone saw them (PM-72).

**The rule.** A heuristic that judges a person's work runs over a corpus of
real outputs first, and every alarm there is looked at. An uncertain
finding is a note, not a warning.

### 64. A hand-off is tested through its reader's channel

design3d's chat email carried everything as attachments, and the reader it
was built for (Claude, through a Gmail connection) could not open any of
them (PM-74).

**The rule.** Test a hand-off through the reader's own channel before calling
it done. Write code with escape sequences with the file editor, not through a
shell heredoc.

### 65. A multi-file edit checks every anchor before it changes anything

A patch script for design3d's several-parts sprint wrote three edits, then
failed on the fourth, leaving the tree half changed (PM-76).

**The rule.** Check that every anchor matches first; write only when all do.

### 66. A commit is gated on the test result, not on its output

A design3d commit went in with a failing browser test, because the command
was `pytest | grep && git commit` and grep succeeded (PM-78).

**The rule.** Gate a commit on the tests' exit code or on "failed" in the
summary, never on a pipe that prints the result. A test that failed once
and then passed is written down.

### 67. Test a control in the state people use it in

design3d's Home test waited for the view to settle before tapping Home, so
the glide after a drag, which Home did not stop, never showed (PM-79). And
an invitation form asked for an email the owner never wanted to type: he
sends links himself, by WhatsApp.

**The rule.** Test a control right after the action people do before it,
not only once everything has settled. When the owner is the one who sends
something, ask how he sends it before building the sending.

### 68. A phone photo is turned upright before anything else

The tour's example photo was prepared outside the app without the phone's
rotation marker and showed on its side (PM-80); the app's own uploads were
right because they apply it.

**The rule.** Every script that reads a phone photo applies the rotation
marker first (`ImageOps.exif_transpose`). Look at screens as pictures at a
phone, a tablet and a computer width.

### 69. Stand-ins take **kwargs; typed values skip range inputs

Adding one keyword to a function broke every test that replaced it with a
fixed-shape lambda; and a measured size sent through a range input was
clamped to the slider's maximum (PM-82).

**The rule.** Test stand-ins accept `**kwargs`. A value a person typed is
sent as typed, never through a range input.

### 70. Model the object first; send "cannot be right" findings back; say the limits

design3d built cases around boards it never modelled, deferred every
decision and re-asked every question; a ray test grazed a vertical face
(PM-83).

**The rule.** A builder models the thing it builds around first, in one
frame, and derives the rest. Findings that mean "cannot be right" go back
to the model before the answer. A ray test starts a hair off the point. The
product says early what it does not do well and where to finish instead.

### 71. A self-check is a speaker too: mark it, give it the history, let it see

design3d's self-check note became the "latest message" and turned Hebrew
chats into English; it saw only the newest request and a one-colour
picture, so it lost the red and could not see the letters; a new kind of
part (a colour region) was not run through the old fit check (PM-85).

**The rule.** An automatic step that speaks as the user says it is the
system and which message sets the language. A checker gets the history in
short form and a view where what it checks is visible. Run a new kind of
thing through every existing check. Test with a follow-up turn in another
language.

### 72. The device first, and a sibling app's decision stands

design3d paid OpenAI to transcribe speech while Books, in the same repo,
had already decided the phone's own recognition does it for free and the
paid model stays off (PM-87).

**The rule.** Before paying a service for a capability, check what the
device does for free and what a sibling app already decided on the same
question; that decision stands unless the owner says otherwise. A paid
path, if kept, is a fallback behind a switch that is off.

### 73. A test run owns the tree it reads

Academia360's Epic A ran a ten-minute suite in the background (the real
import of the reference) while the next sprint went on in the same tree. A
view was added to `urls.py` before its class existed in `api.py`; Django
loads the URLconf on the first request, which came after the edit, and 38
tests failed with an ImportError that was not theirs (PM-98).

**The rule.** While a suite runs, edit nothing it imports or renders: the
app's code, its templates, its static files. Meanwhile work on docs, on the
next sprint's new files that nothing imports yet, or on another app. If a
file it reads must change, stop the run and start it again after. And a
multi-line code patch is made with the file editor, never a shell heredoc
(PM-1 said so; it was skipped because the patch looked small, and it
mangled a regex into a control byte).

### 74. Look at the phone page before calling a screen done; make what you find measurable

Academia360's Epic A passed its screen contract at five phone widths and
the first thing Avi said was that it did not open nicely on his phone: the
bar wrapped into three ragged rows with the sign-in button alone on one,
links drifted to the far side of the names, empty boxes left gaps (PM-99).
The contract measured overflow, field sizes, tap targets and contrast; it
cannot measure ugly.

**The rule.** Before a screen is done: a full-page screenshot on a real
phone profile at a narrow width (320 or 375) and a common one (390 or 412),
and one on the desktop, opened and read top to bottom for wrapped bars,
controls that drifted away from their text, empty boxes and lonely buttons.
Every flaw found that way is turned into a line in the screen contract (the
bar is at most two rows on a phone; brand and sign-in share a line), so the
same flaw cannot come back unseen. Desktop is the priority; the phone is how
Avi reviews from away, so both are looked at, not only measured.

### 75. Escape through the framework, open the third-party URL first, and no backslash through a heredoc

Academia360's Epic B put the map's rows into the page with `json.dumps(...)|safe`
(a `<` in a name would have closed the script tag), built the map on a free
basemap that had started demanding an API key, and twice mangled a patch by
sending it through a shell heredoc (PM-100).

**The rule.** Data rendered into a page goes through the framework's escaping
helper (`json_script` in Django), never `json.dumps|safe`, and the sprint that
adds it greps `|safe` and `mark_safe` before its own tests. A third-party
endpoint is opened in the browser or fetched before code depends on it. A
patch with a backslash in it goes through the file editor, never a heredoc.

### 76. Line breaks come from one place; a class sweep reads the calls, not the strings

breakout's puzzle text was double-spaced: the template made paragraphs with
`linebreaks` and the stylesheet kept the blank lines again with
`white-space: pre-line`. Only the screenshot showed it. The same sprint's
"every class is defined" sweep failed on element ids, because it matched
every string with the class prefix in the script (PM-101).

**The rule.** A text field gets its line breaks from exactly one place, the
template filter or the stylesheet. A class sweep over a script matches the
calls that apply a class (`classList.add/remove/toggle`), never every
string that starts with the prefix.

### 77. Compose a document before you draw it; a secret is at least a word; ignore the private folder the day you name it

breakout's printed kit promises that no solution reaches the player pages.
The kit is composed into text blocks first (`breakout/kit.py: compose`) and
drawn second, so the promise is tested on the blocks: the PDF holds Hebrew
in visual order and parsing it proves little. The first run of that test
failed on a seeded solution that was the single character "2", present in
every puzzle; the seed was changed to a sentence, not the test loosened.
B.1 had also added `BREAKOUT_PRIVATE_DIR` without its `.gitignore` line
(PM-102).

**The rule.** A generated document (PDF, printout, export) is built as
content first and drawn second, and every promise about what it says is a
test on the content. A secret that must stay off a page is at least a word.
The sprint that adds a private-files setting adds the folder to
`.gitignore` the same day, not when the first upload arrives.

### 78. A control is declared by the shape of the answer; a generic input rule stops at the boxes; a file knows its parent before it is named

breakout's editor drew the one-line hint as a textarea because the model
column is a `TextField`; the stylesheet's rule for text inputs also sized
the radios and boxes of the first choice field, which only the screenshot
showed; the printable's file was named after an experience the instance
did not yet know, so it landed in `printables/None/`; and two tests used
the superuser as "a stranger", who as a curator sees drafts by design
(PM-104).

**The rule.** A model form names a widget for every field whose shape
differs from its column (one line: `TextInput`). The day a choice field
appears, the generic input rule is scoped away from radios and boxes and
the page runs the phone screenshot. A file named after its parent is saved
through a form whose instance already carries the parent. The test's
stranger is a plain account, never the superuser.

### 79. A template fallback is resolved whether or not it is needed

Academia360's admin overview chose between two relations with
`{{ a.institution.name|default:a.researcher.name }}`. Django resolves the
filter's argument first, so a row whose `researcher` is None raised inside
the template and the page failed; the line had sat in another page since the
epic before, where no test rendered both shapes of row at once (PM-103).

**The rule.** Choose between two relations with an explicit `{% if %}`, never
with `default`'s argument. A page that lists rows of mixed shapes is tested
with every shape on it at once. And Hebrew into a Django shell on Windows
goes as a script file run with `-X utf8` or as `shell -c` with escapes, never
through the shell's stdin, which mangles it.

### 80. A secret set on the host is proven in the running service before anything leans on it

After Academia360's first train, the agent token was written to the host's
environment through its API; a months-old note said that change redeploys the
service. It did not: the process kept its old environment and answered "bad
token". A one-request probe run before the data replication caught it, a
deploy was started by hand, and only then did the rows travel (PM-105).

**The rule.** After setting a secret or a variable on the host, send one
request that needs it and read the answer before any step depends on it. A
note about a host's side effects is a hint to verify, not a step to skip; when
it proves wrong, the note is corrected the same hour.

### 81. A shared helper reads what both requests carry; a hidden legend is not hidden; a screenshot proves itself

Academia360's committee room (D2) reused the API's change logger from page
views; it read DRF's `query_params` and crashed every form page until the
sprint's tests ran. A visually hidden `<legend>` sat outside the page and
made the phone 32px wider; after the fix a dev server started with
`--noreload` kept serving the old template, so the next screenshots still
showed the bug. A Decimal printed with `:g` read "12.00", and a reviewer of
an already-answered institution was shown as "waiting" (PM-106).

**The rule.** A helper shared by pages and the API reads only what both
request types carry (`request.GET`, `request.headers`), and a page test
drives it once. A hidden group label is an `aria-label` on the group, never
a visually hidden legend. A screenshot proves itself: the server was started
after the last edit, and the picture shows something only the new code has.
Numbers for people come from a normalized Decimal. A "waiting for you" rule
names the states in which the thing can still wait.

### 82. The environment that runs the tests installs the candidate's requirements first

Epic D2 added a PDF library to `requirements.txt`. The developer's tree had
it and 151 tests passed; the release train, which tests in its own clone with
its own virtualenv, failed ten of them with "No module named ...", and the
next chat's train was queued to fail the same way on a package it never
touched. The train's setup had installed the requirements once, and nothing
installed into that environment afterwards (PM-107).

**The rule.** A new requirement is a change to the environment, not only to
the code, and the process that ships it owns both. Any environment that
runs tests on a candidate (a train, a nightly, a CI job, a bot's clone)
installs the candidate's requirement files before anything imports them,
cheaply: a hash of the files against the one last installed, pip only when
they differ, and a refused install fails the run and says why before any
test starts. "Requirements changed, run everything" is only half the rule.

### 83. A reader of other people's files runs in a child with a cap; a batch job's first production run is one item

The first production run of Academia360's text extraction answered 502 on
every call: one 2.8 MB spreadsheet, parsed as a whole XML tree inside the
single web worker, took the starter instance's memory, the worker was
killed, and each retry began with the same file. In dev the same 81 files
had taken 200 seconds on a PC with memory to spare (PM-108).

**The rule.** Anything that parses uploaded files (PDF, spreadsheets, Word,
images) runs in a child process with a time limit and, where the platform
allows, a memory cap; a crash or a timeout is a note on the row, the web
worker lives, and the queue moves past the bad file instead of retrying it
forever. Parsers of uploaded XML stream and drop what they have read. The
first production run of a batch job is one item, watched, before the batch.
A measurement in dev tells you speed on the PC, not whether the reader fits
the production instance.

### 84. A cleanup on a shared database names its rows

Turning off the screenshot accounts after an epic, one blanket update on
"every account ending in the test domain" caught 54 demo accounts that
other apps keep on the shared dev database. The count gave it away and the
rows were restored within the minute (PM-109).

**The rule.** On a database other work shares, a cleanup names its rows (an
explicit list of accounts or ids) and prints the count before it writes. A
pattern that can match more than the rows you made is a bug, not a
shortcut, and a count that surprises you is read before anything else
runs. The class sweep that found two undefined classes at the same epic's
end runs with each sprint's tests from now on, not only at the end.

### 85. Generated pages are read as pictures; bidi is decided per string; the pen records what it draws; seeded content is rewritten only by name

breakout's hands-on sheets (vector drawings by code) printed a bit pattern
backwards (bidi laid its spaced digit runs right to left), drew boxes for
two glyphs Heebo does not have, and overlapped a label with its own arrow;
only reading every page as a picture found them. The first kit then showed
an empty cover page before the final lock's sheets, because the new kind of
attachment took one of two paths. The flagship also had to be rewritten in
production for the first time (PM-110).

**The rule.** A string without a right-to-left letter skips the bidi pass. A
glyph outside the shipped font is drawn as a shape or left out. A document
generator records the words it draws through the pen it draws with, so the
content tests (no secret on a player page) read generated pages too; the
geometry that encodes an answer is tested right at the answer and wrong
everywhere else; and every generated page is rendered to a picture and read
before the sprint is called done, because bounds checks cannot see overlap.
A new kind of attachment runs through every path that handles attachments
before its first render. Seeded content that already exists in production is
rewritten only by an explicit flag that names the slug, on the owner's word,
through a deploy line removed on the next ship; it keeps the row and bumps
the version.

### 86. "Newest first" is a tiebreak away from a coin toss

Academia360's notifications order by `-created_at`, and the bell test
creates two in a row and asserts the second is first. On the dev PC the two
timestamps differed and the test passed; on the release train they were
created in the same clock tick, tied, and the database handed back the older
one first. The train failed on a test that had been green in every local run
(PM-111).

**The rule.** Every ordering by a timestamp carries the primary key as its
tiebreak (`["-created_at", "-pk"]`), in the model's Meta and in every
`order_by` that promises an order to a screen. A timestamp is not unique:
Windows hands out the same value for several milliseconds, a fixture creates
rows faster than the clock moves, and a bulk insert gives them all one
instant. A test that asserts order must pass when every row shares a
timestamp; if it cannot, the order it tests is not the order the code
promises.

### 87. Walk the job as the role, with the printer in the room

breakout's kit shipped exact and tested, and the first look as a teacher
found it hard to use: one PDF mixed plain paper with card and multiplied
itself by the number of groups, so the teacher could neither load card for
the cut-outs nor say "4 copies" at the printer; the one question was asked
twice; the page had seven folds and no order of work; and the solutions
were open to anyone signed in, students included. Nothing was broken. The
spec was written from the data outward, not from the teacher's day inward
(PM-112).

**The rule.** Before a screen for a role ships, walk that role's job start
to finish with the physical world in it: what they hold, which machine they
use and what it cannot do, who else is in the room. One question is asked
once. A document people print is split the way the printer needs it (by
paper, by copies), not the way the data is grouped. "Who may see this" is
asked per page against the people the page is for, never inherited from the
site's sign-in. A flow test proves the flow completes; only the walk proves
it is the right flow.

### 88. Generated pages are read by meaning, with a tag walk, and a parser ships with its count

Academia360's first import read 24 research pages, each generated on its
own with its own class names, by one page's class names: it kept names and
links, dropped metrics, publications and prizes, and took 44 area headings
for people. Its test, "runs twice and changes nothing", was true of a parser
that read nothing (PM-113).

**The rule.** Pages generated separately are read by what they say (a
person is a name with a title, a metric is a number beside its word, a
prize is a badge-like line that starts with the word), with a real tag walk
and never a regex that stops at the first closing tag. A parser over a
corpus ships with a count test against the real corpus and a sample test
that pins known rows exactly, and the builder reads a few parsed rows next
to their source before landing them. An import fills only what is empty, so
a better reading can run over a worse one. Idempotence proves nothing about
coverage.

### 89. A gate hands out rights, so ask the approver what they hand out

breakout's teachers' door went up as a yes/no question (may this person
come in?) and the owner asked the next morning for two levels behind it,
view-and-print and create, because the next epic was for the second kind
only. The backlog already said so; the gate and the epic were never read
together (PM-114).

**The rule.** When one person approves others, ask at design time what the
approver hands out with the approval: which rights, how many levels, and
whether a level changes later. Read the next epic's audience against the
gate's audience before the gate ships. The level is chosen on the approval
screen in the same click and changed on the same screen later; a yes/no
door with rights on a second screen costs the approver a second visit per
person.

### 90. Research by agents lands through a review, and a page address is unique where the page looks

Academia360 filled 12 institutions by twelve research agents writing sourced
JSON files. Rendering every new page found two people with one slug at two
places (the URL reads the slug alone); reviewing the files found counted,
inferred and vague facts; and the agents shared one free API budget (PM-115).

**The rule.** The field a URL resolves by is unique over the URL's whole
scope, and every new row's page is rendered after a bulk landing. Agent
research is a file per subject with a URL per fact, landed by a loader that
fills only empty fields, after a review that reads every number, year and
prize and drops what was counted, inferred or vague. Parallel agents share
the network's quotas, so one agent does the rate-limited API work or a
backfill runs after the reset.

### 91. One Count per to-many relation per query

Academia360's coverage list annotated eight related Counts on one queryset.
On thin data it was instant; once the institutions were filled the joins
multiplied to millions of rows and production answered 502 (PM-116).

**The rule.** Count each to-many relation in its own grouped query
(`values(fk).annotate(Count)`) and merge in Python; never stack Counts over
different relations on one queryset. A summary screen gets a query-count
test, and after a bulk landing every screen that aggregates the new rows
is timed.

### 92. A markdown field renders as markdown everywhere, and third parties are checked live

Academia360 showed `**` inside section text (a markdown field shown through
`|linebreaks`) and a map of "Access blocked" tiles (no Referer sent to
OpenStreetMap). Avi found both on the live site (PM-117).

**The rule.** A field declared as markdown goes through the app's one
renderer wherever it is shown, with a test that puts markdown in and finds
no raw markup on the page. Screenshots are read for stray markup too. A page
that loads a third party (tiles, fonts, embeds) is opened live after a
deploy, and its requests carry what that party's usage policy asks for.

### 93. Imported knowledge is unverified until each fact is checked

Academia360's reference import (a document written with an AI) put
invented researchers, prizes, papers, partners and numbers on the public
site, and the source line made them look checked. A recheck found it
(PM-118).

**The rule.** A document that is not itself a primary source is not a
source: each fact it brings is checked against a page that states it
before the public sees it, or is shown as unchecked. Rechecks return
corrections by row id quoting the current value, and the applier changes a
field only while it still holds that value, hides before it deletes, and
logs every change.

### 94. A step that saves through its own copy leaves the caller's copy stale

A build step loaded a conversation fresh, wrote a draft and marked it
built. The caller still held its old copy, so its next message was sent
as the wrong kind. The views never saw it, because they reload on every
request; a screenshot did (PM-119).

**The rule.** A function that saves through a copy it loaded itself
refreshes the caller's object before it returns, or takes only an id and
returns the fresh object. A test that holds the object across two calls
is the test for it. Read a screenshot against what that state should
show, not only for breakage.

### 95. Something that only attaches to a record never creates the record

A recheck added a prize for a person whose stored name was still
misspelt, and a metrics pass matched people by name while the source
spelt them differently. Each made a second copy of the person on the
public site (PM-120).

**The rule.** Match by a stable id before a name. An entry that only
attaches data (a prize, numbers, a link) to someone not found is reported
as unmatched, never made into a new record. After a load that adds
people, look for empty rows and same-id pairs before publishing.

### 96. Look for the harvesting interface before scraping, and let a partial list confirm only

Academia360's universities block automated page reads, but each publishes
an OAI-PMH endpoint with its official roster; ORCID's public API gives
employments with years (PM-121).

**The rule.** Use the machine interface a site publishes for harvesting
before reading its pages. A partial official list confirms presence and
never proves absence. Match records about a person by a registry id when
one exists, and show which source confirmed the fact and when.

### 97. A guard for a rare case is tested where the case happens

breakout's cards print shuffled, with a guard against the shuffle landing
in the right order. Its test used one seed per card count; none landed in
order, so removing the guard left the test green. Only breaking the rule
on purpose showed it (PM-122).

**The rule.** Test a guard for a rare case (a random result that must not
happen, a collision, an empty pick) with inputs where the case does
happen: many seeds, or an input built to force it. Then remove the guard
once and watch the test fail.

### 98. An AI that changes things is told its limits and its last action

breakout's writing chat can change only text. Asked for graphic examples,
the model wrote "diagrams" out of arrows and brackets and said done; told
"I don't see it", it invented a cause and re-proposed the same text,
because nothing in its prompt said what it can change or what happened to
its last proposal (PM-123).

**The rule.** The prompt of an AI that changes things names exactly what
it can change and says nothing else exists; a request outside that gets a
plain sentence and the nearest thing it can do, never a substitute handed
over as the thing asked for. Every turn carries the state of its last
action (applied, waiting, declined, and what it was), so "it didn't
happen" is answered from facts. A question the user does not answer is
not asked again. And the first real session of a new AI feature is read
turn by turn, looking for the request it could not meet.

### 99. Text that lands in another renderer is checked for what it can show

The model's arrows and box lines went into the prints, and the print font
had no such glyphs: the applied change printed as blank lines, and every
test stayed green because the tests read words, never glyphs (PM-123).

**The rule.** When text written in one place is rendered in another (a
PDF font, a terminal, a label printer, an e-ink screen), check in code
what that renderer can show: a coverage check against the font, a
fallback for what is common (a symbols font, run by run), a named
warning for what remains, and a test that renders the awkward
characters and reads the result back.

### 100. A process-wide registry is tested with the neighbours already there

breakout registered its symbols font inside "if Heebo is not registered
yet". Alone, green; on the train's full run exo had registered Heebo
first, the symbols font never got in, six tests failed (PM-124).

**The rule.** Code that writes to a registry shared by the whole process
(fonts, signal handlers, codecs, module-level caches) registers each item
on its own, never behind "if the first one is missing", and has a test
that fills the registry the way a neighbour would before calling it. A
sprint that touches such a global runs the neighbours' tests before the
train does.

### 101. A new kind of content is shown everywhere its parent is shown

breakout's drawn figures were rendered in the printed kit only. The
challenge page, the editor and the chat showed the station's words
without them, so the teacher applied four figures and said "I don't see
it" (PM-125).

**The rule.** When a sprint adds a new kind of content under an existing
thing, list every screen that shows that thing and put the new content
on each of them in the same sprint, as a picture when it is a picture.
"It is in the PDF" is not shown. Design the content from the user's side
(what the picture of the idea looks like in their world), not from the
generator's (what the fields can hold).

### 102. Insert above the decorator, not above the def

A new view was inserted above breakout's file download with the edit
anchored on `def printable_file`. The download's `@access.signed_in`
stayed where it was, now decorating the new function, and the download
opened to anonymous visitors. The earlier sprints' door tests caught it
in the full run (PM-125).

**The rule.** When inserting code above a decorated function, anchor the
edit on the decorator line (or the blank lines above it), never on the
`def`; then read the diff for a decorator that moved. Every route that
serves a file or a private page keeps a test that an anonymous visitor
is turned away, so a moved decorator fails loudly.

### 103. A change to the shared shell runs the test of every screen

Academia360's door and sticky menu each broke the browser test that walks
every screen; only the feature's own tests had run (PM-125).

**The rule.** When a change touches what every page shares (base
template, menu, sign-in, shared CSS), run the app's whole-screen browser
test before committing, even when it is the slow one.

### 104. A new CSS class name is searched for before it is used

Academia360's admin search reused two class names that already meant
something else in the same stylesheet (a researcher card, a search hit).
The later rule won, so the admin's rows were drawn as cards, a bug that
had sat in the committee list unseen; only the screenshot showed it
(PM-126).

**The rule.** Before giving an element a new class, grep the app's
stylesheet for that name. If it exists, pick another name, or scope the
rule under the screen's own class. And look at the screenshot of every
new screen at desktop and phone width before calling it done.

### 105. A committed change runs the app's whole-app checks first

Academia360 C.7 used a status class with no rule in the stylesheet. The
app has a test that every class used is defined, but only the tests near
the change were run, and the commit stopped another app's train (PM-127).

**The rule.** A commit here is ready to ship the moment it lands, so any
train may carry it. Before committing a template or CSS change, run the
app's whole-app checks (the class contract, the screens test) along with
the feature's own tests.

### 106. An AI that changes things sees its output the way the user does

Breakout's writing assistant read the stations' fields; the teacher read
printed pages. It "applied" diagrams of arrows that the right-to-left
print turned around, wrote the group's working grid as sentences, named
stations so the page said "תחנה 1" twice, and put its figures a page from
their words, all while saying "done" in good faith. Our own transcript
reading missed it too, until the pages were rendered (PM-129).

**The rule.** When a model edits something a person will see rendered
(a page, a print, a drawing), the rendered thing goes back into every
turn as pictures, next to deterministic facts about it written in the
model's language (what is doubled, what is drawn with characters, what
is prose that should be a figure). The same checks run before a build is
saved. And when we read a real session, we render what the user got, not
only the transcript.

### 107. A vague complaint audits the product and ends with a proposal

Asked "go over the products, I think there are errors", the assistant
audited its own earlier sentences and listed four observations with no
changes; asked "the instructions are not well explained", it asked which
station before looking (PM-129).

**The rule.** "Check this", "something is wrong", "it is not clear" are
answered by looking at the product with the checks in hand and ending
the same turn with the proposal that fixes what was found; an answer with
no changes while problems are known is sent back once with the facts, and
a question back before looking is wrong. Anything the user must still
approve (a pending proposal) is pinned where they look, not mentioned
only when asked.

### 108. The admin's task sits on the page the admin lands on

Academia360's person search (C.7) was live, one click inside ניהול; Avi
opened ניהול, saw no search and asked if it was in production. *Rule:* the
first control of each admin task (a search box, the main button) sits on
the landing page, above the summaries, and a test says so.

### 109. See another program's real output once before code depends on it

industry's harvester parses the result of a headless Claude Code run (turn
limit, usage limit, error) and was first tested only against fakes written
from memory. One tiny real call (haiku, one turn, about half a cent)
confirmed the fields (`subtype: error_max_turns`, `is_error`, exit code 1)
before the loop was trusted. *Rule:* before parsing code is trusted, make
one cheap real call for each outcome it branches on that can be produced
cheaply, and make the fakes match it; the prompt goes on stdin (the mail
bots hung for an hour when claude waited for input).

### 110. Do a setup step the way a sibling app already did it

To switch on industry's harvest, Avi was asked to make an agent token and
set it on Render; he answered "just do it like every other app". Two apps
had already set their tokens through the Render API from the PC. *Rule:*
before asking about a setup step (token, env var, scheduled task, deploy),
look for an app in the repo that did it, and do it the same way; ask only
for a decision that is really his.

### 111. New data is done only when its consumer uses it

industry's Academia360 pull mapped programs to study fields, a shape the
computation skipped; it would have landed hundreds of rows and moved no
number. *Rule:* when an import feeds an existing calculation, read the
consuming code and add one test where the import's own output changes the
calculation's result.

### 112. Rows with a year are added up one year at a time

industry's AI dashboard summed a per-year skill-need table over every year
up to the chosen one, so a profession researched twice counted twice; the
test had one year per profession. *Rule:* reduce rows that carry a year to
one year per subject before adding them up, and give the test two years
for one subject.

### 113. An agent pipeline is ready after one real run

industry's harvester was tested in parts: the landing gate on hand-written
batches, the picker on a hand-made queue. The first real task wrote "not
found" per row, which the gate rejected, and held one cell because the real
queue is ordered by metric. *Rule:* before calling an agent pipeline ready,
run one real task end to end on production, and keep what the agent wrote
as a fixture for the gate's tests.

### 114. Size an agent's research task by its source, not by its cells

industry's harvester gave each agent 5 cells; each agent spent most of its
tokens finding the one table that held all 130 rows, and read 5. The night's
caps were guesses that left the PC idle for eight hours, and a stopped run
lost everything it had found. *Rule:* a research task reads a whole source
for every subject it covers; the agent saves its answer as it goes; limits
are measured on the first real night and set to the owner's split (what may
run while he sleeps, what may run beside him).

### 115. Before adding a model, read what the data model says about it

industry's plan builder got a Plan model of its own while the approved data
model already defined Plan and PlanAction; the sprint started from the
spec's one-line summary and the existing code. *Rule:* before adding a
model, search the app's data model document for its name and build what it
says; every backlog row names the data model section it builds.

### 116. A field that was always empty is a contract

industry's results had a region field the computation never filled; every
national page read "empty" as "national". Filling it on the existing rows
would have dropped that demand from all of them. *Rule:* before filling a
field that has always been empty, list every reader of the model and what
it assumes; prefer extra rows or a new value over changing what existing
rows mean.

### 117. A pipeline is done when its output reaches the user's page

industry's harvest ran two days, tuned and reviewed, while nothing turned
its findings into the computation's inputs: every result page stayed
empty until Avi asked where the numbers were. *Rule:* after a pipeline's
first real run, follow one item from its source to the page the user
reads; the daily check judges the end result, not only the stage's own
counters. And a subquery used with `NOT IN` excludes NULLs, or one empty
row matches nothing.
### 118. Prove a data pipeline on one domain before running it wide

industry's harvest ran over the whole economy and reached most sectors,
but the first domain taken to the end (education) showed demand and
supply at different levels of the tree, no check that parts add up to
the whole, and a double-count check that compared equal ids only.
*Rule:* take one domain end to end on real data first; at each level
cover the parts that hold about 80% and an "other" row so sums close;
check parts against the whole; stop after every step for a review and a
correction of the agents' instructions; and compare overlaps along the
tree (an ancestor and its descendant count the same people).

### 119. Ask the source at the breakdown it publishes

industry's education pilot asked for numbers by ISIC class; the bureau
publishes education only as a whole, and the first agent task spent its
budget proving it. *Rule:* before designing a harvest, open the main
source and see its breakdown; ask at that level, and let finer parts come
as nodes under a whole the source gives.

### 120. Test the agent's tools on its main source; every part asked is a cell

industry's teachers task fetched the bureau's PDF but could not read it,
reported the stages as not found, and the cell looked done because the
total was in. *Rule:* before a harvest, read one file of the main source
with the agent's own tools and give it a narrow tool for any format it
cannot read; tell "could not read" apart from "not published"; make each
part you need a cell, not only the whole.

### 121. A key that gains a new kind: check every reader

industry's cells could be by profession only; the pilot added cells by
sector, and the landing still refreshed profession cells only. *Rule:*
when a field can hold a new kind of value, search every place that reads
it and test each with the new kind.

### 122. Model the recurrence, not the occasion

crashtech's data model §10 was written "for the Technion 2027 event", and
the next event would have been typed in from nothing. Avi: the system
needs to repeat events. *Rule:* when an app runs things that happen more
than once (events, cohorts, seasons), its data model says how they group
into a series and how the next one starts as a copy of the last, listing
what is copied and what never is.

### 123. A bot that writes in a right-to-left language sends HTML

The matazim and Academia 360 mail bots sent their Hebrew replies as plain
text, and Gmail showed them left-aligned; Avi: hard to read. *Rule:* an
unattended agent that mails people in Hebrew (or any right-to-left
language) sends every mail with an htmlBody wrapped in dir="rtl" and
text-align:right, plus the same text as the plain body for fallback;
the prompt shows the exact HTML shape and one mail is sent to the owner
to check it before the bot's next run.

### 124. A bot that ships runs every gate a person would

The two mail bots wrote spec, sprint and tests and shipped through the
train, but their prompts had no screenshot step (one of them), no review
of their own diff, no security check and no post-mortem. Nobody had
compared the prompts with this file since they were written. *Rule:* an
unattended agent that builds and publishes runs the same gates as an
interactive chat: screenshots at desktop and phone widths, read as
pictures (rules 6, 21, 74), on every screen it touches; a review of its
own whole diff against the request, the allowed folders, these rules and
the rule 51 list, before it commits; a daily security sweep of what the
bots changed, by a separate run with fresh eyes, that proves each finding
with a failing test before fixing it; and a post-mortem only when it
taught something (a check caught a miss, a rule was missing or wrong,
nothing could ship), never for a clean run, so the record stays readable.
When this file gains a gate, the bot prompts are checked against it the
same day.

### 125. A row filter is not a field filter: a credential is write-only in every API

Academia360's API served every field of every row the person's circle
could see. Invitations sat in the committee's circle, and an invitation's
token is the whole credential, so any committee member could read an admin
invitation's link and become admin; hidden comments were served to anyone
too. matazim's two upload forms took files of any size (PM-149). *Rule:* a
field that is a credential (an invitation token, a reset code, a key) is
write-only in every API, for every role, and a test logs in as the lowest
role that sees the row and asserts the token is absent. A flag that hides a
row (`hidden`, unpublished) filters the public API as well as the page.
Every upload is capped by size, with a test that a bigger file is refused
and nothing is stored.

### 126. Owning a row is not owning every field: moderation flags are the moderator's

Academia360's API lets a person edit their own comment, and checked only
that the row was theirs. The `hidden` flag the admin sets to moderate a
comment is a field of that same row, so the author could PATCH it back to
false, or post a comment already hidden from the moderation queue
(PM-150). The day before, the sweep had filtered hidden rows out of the
public read and stopped there. *Rule:* on every model its owner may write,
list the fields someone else decides (moderation, approval, status,
verified, a decision's outcome) and guard them by role on create and on
update, not only by row; a test writes each guarded field as the owner and
expects a refusal with the row unchanged. When a fix closes the read side
of a flag, check the write side in the same change.


### 127. A green test run says how many tests ran

The academia360 mail bot ran its own STEP 4 command,
`pytest tests/test_academia360_*.py`, from PowerShell. PowerShell does not
expand `*` for a native program, so pytest got the pattern as a name,
reported "no tests ran" and exited 0; the bot nearly read that as a pass
(PM-151). *Rule:* a test gate passes only on a count: the output says "N
passed" with N above zero and no "failed", never on the exit code alone. On
Windows run a command with a file pattern from Bash (Git Bash expands it),
or expand it yourself (`(Get-ChildItem tests\test_x_*.py).FullName`). A
prompt or script that names a pattern says which shell runs it.


### 128. Check the commit before you ship the branch

The academia360 mail bot committed with an inline here-string message that
held double quotes; Windows PowerShell 5.1 split it at the quotes, git
refused the commit, and the push after `;` still ran, so the train branch
went up equal to main (PM-152). *Rule:* a multi-line commit message on
Windows goes through a file, `git commit -F msg.txt`; a push runs only
after its commit succeeded (`if ($?) { git push ... }`, never `;`); and
before a branch goes to the train, `git rev-parse origin/<branch>` equals
`git rev-parse HEAD` and differs from `origin/main`. A branch with nothing
new on it gives the train nothing to ship, and the requester may never
notice.
### 129. An app records its own dated activity from the first sprint

Asked whether anybody used מטצים, nothing on the site could answer over
time: the screens show standing, the rows keep dates nobody asked, and
the one moment with no row at all (opening a lesson) lived only in
Render's seven-day request logs, read by hand. *Rule:* every app keeps a
small activity-event table of its own from sprint one (who, what kind,
which object, when; never content), written by the views that matter and
never raising; and has one staff screen that reads the dated rows over a
chosen period against the period before, with a chart per question and
the table under each chart. Time is bucketed in the place's own timezone
(rule: times belong to a place). Logs are not the record: they expire
and may be closed to the agent on the day they are needed.

### 130. Closing a model closes every door that looks it up, not only its own pages

Academia360 hid its researchers (Q.4, then the site owner's alone in Q.11)
through the one read filter and the researchers' own pages. The talk-back
forms (comment, like, propose a correction) found a researcher by slug with
no check, and the person's own page then printed the researcher's name and
the value read from the hidden row; the API took a comment pointed at any
researcher id the same way. Sign-up is open, so anyone could read them
(PM-154). *Rule:* when a model's circle narrows, grep the model's name and
every foreign key to it across views, forms and serializers; every lookup
by slug or id, and every row that links to it, passes the same check as the
model's own page, with a test per door that the closed reader gets 404 and
nothing of the row.

### 131. A new count of something already counted uses the same definition, and a test says so

A snapshot report counted "students" as every profile in reach and "finished"
as a certificate of any course, while the schools page beside it counted
enrolled students and the student's own path counted a course done by its
lessons (the certificate waits on a hand-in). The owner saw at once that the
numbers were wrong (PM-155). *Rule:* before writing a new count, find the
screen that already shows that number and call its function rather than the
nearest similar one; "finished" is what the person sees on their own page. A
test builds one fixture and asserts the new report and the existing screen
give the same number. When the request is ambiguous, read the product's own
plan before asking back.


### 132. A job that keeps things alive is kept alive itself; an alarm nobody reads is not an alarm

The release train's scheduled task vanished on 2026-11-02 (cause unknown:
the PC's Task Scheduler history was off) and stayed gone seven weeks. No
nightly regression ran in that time. The watchdogs saw it and mailed Avi
about 200 times, twice a day, every mail unread, and the board said it to
every chat that read it. *Rule:* every scheduled job the site depends on
keeps its saved definition, and a watchdog that runs often registers a
missing one again by itself and logs it. An alert that has repeated for
a day without an answer is a failed channel: it changes channel (a chat
that starts work and reads the board fixes or raises it first, before its
own task) rather than repeating louder (PM-156).

### 133. "Blocked" is not "nothing to do"; history is trimmed by time

The release train hit a conflict merging the shared tree, found no change
left, and said "nothing to ship"; then its history trimmed the request the
moment it finished (a waiting request sits first in the list, and the trim
kept the last 100 by position), so `ship --wait` printed `null`. *Rule:* a
tool that does nothing because something stopped it names that as its
result; history is trimmed by time, never by position, with a test that a
just-finished record can be read while the history is full (PM-157).

### 134. A secret is hidden from the change log too, not only from the API

A shared password was added as a model whose hash the API never reads back
(`API_WRITE_ONLY`, mistake 125). Reviewing the diff showed that the change
log, written from a snapshot of every field, would have stored the hash on
every change, and the same snapshot would have stored an invitation's token
in plain had one ever changed: the audit trail is a read path the API rule
did not cover. *Rule:* a field the model names as a secret is written to
every log and snapshot as a short fingerprint (a change still shows, the
value never does), and a test reads the log after a change. Also, on a
screen of this sprint: `flex: 1 1 220px` on a field inside a form that is a
*column* flex box made the field 220 px tall; a row of field and button needs
`flex-direction: row` on its own container. The screenshot caught it, a
test did not (PM-158).

### 135. A cap on guesses is keyed on something the guesser cannot rewrite

The shared password for the events' outputs shipped with eight wrong tries
per visitor, the visitor being the first entry of `X-Forwarded-For`. The
client writes that entry; the proxy only appends after it. So a made-up
address per request gave a fresh eight every time, and the cap never closed
(security sweep, 2026-12-24). *Rule:* a guess counter for a secret a person
types (a shared password, a code that is not long and random) also counts
every wrong guess toward one cap for the whole site, which no header
changes; the per-visitor cap is the friendly one, the site-wide cap is the
lock. A test sends many wrong guesses, each with a different
`X-Forwarded-For`, and asserts the right one is then refused (PM-159).

### 136. Every throttle keyed on the visitor gets the site-wide lock, not only the guess counters

The day after mistake 135 was fixed, the sign-up and forgotten-password
forms of the same app still capped mail at ten per visitor an hour, keyed
the same way. The second key, one mail per address per five minutes, looked
like it held, but the person posting chooses the address too: a made-up
header and a new address per post sent the site's mail to any number of
strangers (60 of 60 in the test), burning the sender's quota and its
reputation (security sweep, 2026-12-25). *Rule:* any cap meant to stop
abuse (guesses, mails sent, paid calls, public writes) whose keys the
visitor can all vary also keeps one count for the whole site. A second key
only holds if the visitor cannot choose it. When a sweep fixes one counter,
it greps every `cache.incr` in the repo and checks each the same day. A
test posts with a different `X-Forwarded-For` and a different target each
time and asserts the site-wide cap stops it (PM-160).

### 137. A finish button leaves a finished state on the item's own page

A lesson had a `סיימתי את השיעור` button that posted by script and then
moved to the next lesson without a word; opening the lesson again showed
nothing, and the lesson list ticked any visit while the path used a
stricter rule. Students reported that finishing showed nothing, and asked
for the button that already existed (PM-161). *Rule:* a "finished" or
"mark as done" control is a plain server form (it works without a script),
returns to the same item, and that item shows its done state whenever it
is opened, or says what is still missing. Every list that ticks the item
reads the same definition of done as the reports (rule 131). The test
presses it, opens the item again and asserts the done state, and asserts
the list tick and the report count agree.

### 138. An editable value shown on many screens has one reader, and its test opens every list

A leader corrected a student's name on the student's page; the list of the
leader's students still showed the email. Every screen had its own fallback
from the display name straight to the email, which skipped the first and
last name a Google sign-in fills, and the rename's tests never opened a list
(PM-162). *Rule:* a value a person can edit and many screens show (a name, a
title) is read through one function, whose fallback goes to the next real
value before a technical one (an email, an id). The edit's test changes it
and opens every screen that lists it. Pages that list such values send
no-store (`never_cache`) and reload on `pageshow` when `event.persisted`, so
Back never shows the old value.

### 139. One label, one destination

A school filter's reset was named `כל בתי הספר` on a page whose bottom
already had a `כל בתי הספר` button to another page (PM-163). *Rule:* on one
screen the same words always lead to the same place; a reset says what it
does (`ניקוי הסינון`), never the name of another page. When reading the
screenshots (rule 74), list every button and link text and check each has one
destination; the screen's test asserts the reset's words.


### 140. A migration that renames list rows renames the test world too

A one-time migration renamed a school on the seeded list; the sprint's own
tests passed, and the full app run then failed 19 older tests, because the
test database is built by the migrations and the new name now absorbed the
invented school most tests shared (PM-164). *Rule:* before running a
migration that renames, merges or seeds rows that other code matches by name,
search the tests for the old name and for every name the new one would now
match, and run the whole app's tests before calling it done. Test worlds use
invented names that sit near no real list entry.
### 141. A new item on a shared list is checked for every kind of person who sees it

A tenth step on the year path linked to the hand-in page; the sprint's tests
passed, and the full run then failed older tests that counted the steps, and
caught a member with no leader being sent to a hand-in with nobody to read it
(PM-165). *Rule:* before adding an item to a list many screens show, search
the tests for counts and lists of it, and check every link or button on the
new item for each kind of person who sees it, including the one who cannot
use it yet (no leader, not approved, signed out). A heading that shows a name
someone typed wraps anywhere, so a long name cannot push a phone screen
sideways.
### 142. A jump to a section lands below the sticky menu, on a phone too

A table row linked to a section on another page (`#id`); the tests passed, and
the screenshots showed the heading hidden under the sticky menu, which on a
320 phone is far taller than on a desktop (PM-166). *Rule:* the target of a
link to a section gets `scroll-margin-top` at least as tall as the sticky menu
at the narrowest phone width, and a browser test opens the link on a fresh
page and checks the heading's top is below the menu's bottom. A full-page
screenshot moves the scroll, so a shot taken after it says nothing about where
a jump lands.

### 143. Fixing one field of a serializer means reading all its writable fields

The daily sweep closed `task_key` on matazim's hand-in serializer under mistake
126. The next day's sweep found two more writable fields on the same serializer:
`leader`, which decides who sees the work and approves it, and `answers`, which
could point at another child's hand-in and show its title back. Listing every
writable foreign key in the API then found three more: a student could write
their own `leader` and skip the leader's acceptance, a leader could hand a
child or a class to another network's leader, and a post's shared work could
be pointed at any child's hand-in after it was posted (PM-167). *Rule:*
when a fix touches one field of a serializer, list every writable field of it
in the same change and ask of each who decides it. A foreign key that routes
the row (to whom it is sent, who decides it) is set by the server, read-only in
the API. A foreign key that points at another row is checked to be in the
writer's own scope, the same check the page's form makes. A test writes each
one as the owner. Rule 51 now also says: list writable foreign keys by
introspection (`serializer().fields`, not read_only, RelatedField) and walk the
list.

### 144. A check made on create is made again on update, for every kind of field

The sweep after PM-167 walked the writable foreign keys and found two more holes
of one shape. A graduate's attendance checked on create that the meeting is the
leader's own network's, and a PATCH could move it to another network's meeting.
A course approval checked on create that the graduate finished the הדרכה, and a
PATCH could rename it to one they never did; that field is a slug, so the
foreign-key list never showed it (PM-168). *Rule:* read each `perform_create`
beside its `perform_update`. Every check the create makes on a field is made
again when an update changes that field, whatever its type: one helper both call,
not two copies. A test PATCHes each checked field to a value the create would
refuse, and one PATCHes it to an allowed value, which still works.

### 145. A row someone decided on is frozen to the one it was about

The sweep after PM-168 read the hand-in viewset's update once more. It checked
that the work is the student's own and nothing else, so a student could PATCH
the title, the words or the link of work the leader had approved, and the
community feed, which takes approved work only, showed words no leader read. A
returned piece could be overwritten the same way, though the spec says a new
version is a new row. The screens never edit a hand-in; a test from an earlier
sweep even pinned editing approved work as allowed (PM-169). *Rule:* when a row
waits for someone's decision (approve, return, sign), the decision freezes it:
after the decision the author's update and the author's content fields are
refused, in the API as on the screen, and a change is a new row that waits
again. Rule 51 now asks of every model with a decision: what may its author
still change once decided? A test PATCHes each content field of a decided row.

### 146. A decision written on another row still freezes the row it was about

The sweep after PM-169 ran mistake 145 over every model, not only those with a
status. A child's join request has none: the leader's answer is written on the
student. Its API update checked only ownership, so a student could rewrite the
words a leader had accepted, or move the request (`asked`) to a leader in
another network, who could then read it (PM-170). *Rule:* list every row a
decider reads before deciding, and find where the decision is recorded (the
row, its parent, the person). That row is frozen once the decision exists,
and the field that says who decides is set by the server and never moved. A
test answers the request, then PATCHes each field.
