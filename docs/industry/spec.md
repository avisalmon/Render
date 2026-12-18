# industry: Spec

> **Stopped, 2026-12-18 (Avi).** The process described here, the
> automatic harvest machine (chapter 3) and the build-forward-without-review
> order (chapter 6), is not continued. Avi did not like the results and
> will define a new process. The PC tasks `industry-harvest`,
> `industry-review` and `industry-day-budget-restore` are disabled. Do not
> restart them, do not open new sprints from the backlog, and do not build
> on chapters 3, 4 and 6 until the new process is written here. What is
> already live on the site stays as it is.

> **Status: closed, 2026-12-10.** Final at the high level after the
> review (chapter 7) and Avi's decisions of the same day (chapter 8):
> the machine is fully automatic, results are one expected number,
> population groups and eligibility limits are in. The build runs from
> here by the backlog ([backlog.md](backlog.md)); it stops only for Avi to
> choose the visual style. Data structure: [data_model.md](data_model.md).
> Reference material: [reference/README.md](reference/README.md).
> Process and rules: [building_an_app.md](../building_an_app.md).

**Chapters.** 1 what industry is. 2 the data foundation. 3 the harvest
machine. 4 tracking the harvest. 5 the epics. 6 how we build: the order
and where it stops. 7 the review of 2026-12-10. 8 Avi's decisions of
2026-12-10.

---

## 1. What industry is

### 1.1 In one paragraph

industry is a planning system for Israel's skilled workforce. It builds,
and keeps growing, a structured picture of what the whole economy will
need in people over the next 10 to 15 years: which professions, at which
levels, with which skills, how many, and when. It measures how artificial
intelligence changes each profession, both in how many people are needed
and in what they must know. Together with [Academia360](../academia360/spec.md),
which holds what Israel's academic institutions teach and produce, it
shows the gap between need and supply and supports planning the training
that closes it, across every institution.

### 1.2 The question, the answer, and the plan

The system works as one loop:

1. **The question (industry).** What the economy will need: demand per
   profession, per level, per year, per sector, with the skills each
   profession will require.
2. **The answer (Academia360).** What the institutions produce: programs,
   fields, levels, students and graduates per year, and how graduates fare
   in work.
3. **The gap.** Where the answer falls short of the question, or exceeds
   it, by profession, level, year, sector and institution.
4. **The plan.** What to do about it: which programs to open, grow,
   change or add AI skills to, in which institutions, by when, and other
   routes (conversion programs, practical-engineer tracks, immigration),
   with the expected effect on the gap.

The main goal is the plan. Everything before it exists so the plan rests
on numbers that can be traced and trusted.

### 1.3 Where it started

A Technion civil engineering professor's mail of 2026-12-08 and four
documents on the infrastructure workforce (see the reference). They
describe the seed case: national infrastructure needs many thousands of
engineers and practical engineers over 15 years; the demand exists only as
totals; without numbers per specialty, academia cannot act. They also
bring two ways to forecast demand, bottom-up from a project's schedule
(NTA's metro model) and top-down from investment (KPMG's model). The
infrastructure case is where the app starts; the scope is the whole
economy: transport, energy, health, law, education, technology, and every
other sector.

### 1.4 The main capabilities

**A. The map of the economy.** The economy as a tree that is as deep as
each branch needs: sectors, sub-sectors, programs and projects. A branch
we know well goes down to the activities of a single project, the way the
metro is modelled; a branch we know little about may stop at "lawyers, by
specialty". The tree grows as research arrives.

**B. The professions catalogue.** One shared list of professions that every
branch points into, so needs add up across the economy. Each profession
has levels (worker, technician, practical engineer, bachelor's, master's,
doctorate), specialties, and the skills it requires. The list is tied to
the international occupation classification that the Central Bureau of
Statistics and the international AI studies use, and goes finer where that
classification is too coarse (tunnelling, rail systems, infrastructure
systems engineering).

**C. Demand forecasts.** For each profession and level, how many people
are needed per year to the horizon. Demand is computed by a declared
method, never typed in as a bare total: bottom-up from projects (activity,
staffing standard, schedule), top-down from investment (money times a
labour key), from a ministry's own workforce plan, or from a published
forecast. Every forecast belongs to a scenario and gives one expected
number, with the assumption behind it written next to it.

**D. Supply.** For each profession and level, the current workforce and
its flows: inflows (graduates, conversions, immigration, returners) and
outflows (retirement, leaving the profession or the country). Graduates
come from Academia360 and from the practical-engineering colleges; the
rest from national statistics and research.

**E. AI impact.** For every profession, how exposed it is to AI and what
that exposure does:
- **to the number of people needed:** AI that makes the work faster or
  replaces parts of it bends the demand curve. The system checks, for
  every forecast, whether its headcount assumption still holds under the
  profession's AI impact, and flags those that do not;
- **to what people must know:** a skill requirement per profession, at
  three levels: AI literacy, using AI well inside the profession (working
  faster and better with AI tools), and building AI (training models,
  research, engineering AI systems).

**F. The gap and the plan.** Demand set against supply, per profession,
level and year, per scenario; the mapping from each profession to the
study programs that train for it; and the management of training
programs against the gaps: recommendations from the analysis, programs
taken up with targets and owners, and their real numbers set against
the gap each was meant to close.

**G. Research and evidence.** The data is harvested continuously, by an
automatic machine that pulls official sources and runs research agents
(chapter 3), and lands after automatic checks. Every fact
carries its source, its date and its confidence. When two sources
disagree, both are kept and the disagreement is visible. Any kind of
source fits: official statistics, a ministry report, a consultant's study,
an international index, an interview, our own research. A fact that
nothing supports does not reach a number on the map.

**H. Views.** The map of needs and gaps across the economy, a page per
sector and per profession, the AI impact across professions, and the gap
by institution for Academia360's side, with the evidence one click under
every number.

**I. A full REST API** for every model (Rule 6), which is also how industry
and Academia360 talk to each other and how research batches are loaded.

### 1.5 Healthy information: the structure enforces the analysis

The data structure is not only storage; it is the method. It is built so
that a final number can only be reached through the steps that make it
trustworthy:

- **Sources, then facts, then numbers.** A source is registered first; a
  fact is a claim from a source; a forecast is computed from facts by a
  declared method. A number on the map always leads back to its sources.
- **Research is a pipeline.** A research task (a sector, a profession, a
  question) produces a batch of findings; a batch is checked before it
  lands; what lands is logged and reversible.
- **Coverage is measured.** For every sector and profession the system
  shows what is known, from what, how recent and how sure, and what is
  still empty, so the next research task is chosen by the gaps in
  knowledge, not by habit.
- **Assumptions are explicit.** Every method states its assumptions
  (a labour key, a retirement rate, an AI effect) as data, so they can be
  challenged, changed per scenario, and re-run.

### 1.6 Who it is for, now and later

- **Now: Avi as admin,** who can do everything, and a few people he
  approves (Arnon first).
- **The door.** Anyone else, signed in or not, sees one page: what this
  is, that it is in build, and a request to join. Avi approves or
  declines; until approved a person sees nothing else.
- **Roles.** `admin` (everything); `domain expert` (judges findings inside
  their own field of the economy or the professions); `reader`. Later
  levels (committee, public) are kept as choices on the approval screen.

### 1.7 What it is not

- Not a job board and not a matching service between people and jobs.
- Not a forecast of one company's hiring; companies are sources, the
  subject is the economy.
- Not a replacement for Academia360: it does not hold the institutions'
  programs or students, it reads them.
- Not a source of truth by itself: it holds what sources say, with their
  disagreements, and the method that turns them into numbers.

### 1.8 Address and language

- Address: `/industry/`.
- Language: Hebrew interface; every profession and sector also keeps
  its English name and international code.

---

## 2. The data foundation

> **Approved by Avi, 2026-12-09.** The full structure, model by model, is
> in [data_model.md](data_model.md). This chapter is its direction in one
> page.

Six layers, each standing on the one before it. A number reaches the map
only by climbing them:

1. **Evidence.** Sources (every document, dataset, index, interview or
   API, with a reliability tier) and findings (one claim from one source,
   with its page). A finding is never edited, only superseded; when
   sources disagree, all are kept and one is marked preferred, with the
   reason. Confidence is computed, never typed.
2. **Taxonomy.** Two trees from outside, grown inside: professions from
   the international occupation classification (ISCO-08), the economy from
   the international industry classification (ISIC), each going as deep as
   a branch needs. Level (worker to doctorate), region, study field and
   skills are dimensions of their own.
3. **Demand.** Every demand number comes from a model with a declared
   method (bottom-up from activity, top-down from investment, a ratio, a
   ministry's plan, a published forecast), its inputs as rows that point
   to findings, and scenarios as overrides on those inputs.
4. **Supply.** A stock and its yearly flows in and out, nationally and
   per sector. Graduates reach professions by licence counts where a
   licence exists, otherwise by a measured field-to-occupation matrix,
   otherwise by a program's own outcomes; a judgement only as a last
   resort, and flagged.
5. **AI impact.** Per profession: exposure (from the international
   indices), the effect on headcount (per scenario and year), and the AI
   skill level required: 1 literacy, 2 AI in the profession, 3 building
   AI.
5b. **Population groups and eligibility.** Supply can be split by
   population group (Haredi men and women, Arab men and women, the
   periphery, career changers, discharged soldiers of technical units,
   new immigrants), and a part of the economy can carry an eligibility
   limit (a security clearance, army service, work on the Sabbath) that
   says which share of each group can in practice work there, each from a
   source. The defence industry's effective supply is then not the
   country's whole stock of engineers. Groups are also where untapped
   supply sits, so they are a planning answer as well as a limit.
6. **Gap and action.** Demand minus supply, computed per profession,
   level, year, scenario, region, nationally and per sector; never typed.
   Then the action: recommendations and managed training programs.

What holds it together: results are written only by a computation run
that can be reproduced; the computation runs on the website, each night
and after every landing, and costs no tokens; every result is one
expected number, the reasonable value to plan by and to build measures
and statuses on, and where its inputs gave a range, the assumption that
chose the number is written beside it; the unit is the person-year; checks raise flags
(high AI exposure with no AI effect, judgement without a source, stale or
disputed sources, double counting, partial coverage) and a flag shows
next to every number it touches. Academia360 is read only through its
API, and each pull is recorded as findings.

**A check against the present.** A forecast is trusted more when its
first year agrees with what the market shows today. Job vacancies and
wage trends per profession are harvested as findings, and a computed gap
that the market contradicts (a "shortage" with no vacancies and flat
wages, or the opposite) is flagged.

---

## 3. The harvest machine

> **Avi, 2026-12-09 and 2026-12-10.** The data is harvested by a machine
> that runs by itself, all the time, wide first and then deep, and keeps
> growing. People are a last resort, never a step it waits for.

### 3.1 The idea

Avi does not feed the app, and nobody approves its steps. A machine
does it all: it looks at what is missing, decides the next research
tasks, runs them, checks what comes back, lands what passes, builds and
activates the demand models from the evidence, computes, and moves on.
It never finishes: the economy changes and the tree keeps growing. A
branch is complete when the tree has been taken all the way down it and
every cell under it is filled; the harvest then returns to keep it
fresh.

### 3.2 Three channels, one gate

1. **Feeds:** structured data pulled again on a cadence by a script, with
   no person: the statistics bureau's tables, the Labour ministry's data,
   the government's open data portal, the licensing bodies, Academia360's
   API, the international AI indices. Which of these offer what, and in
   what form, is the first research task.
2. **Research agents:** for documents (ministry plans, reports, papers),
   an agent takes one task, reads, and returns a batch of findings, each
   with its source, page and quote.
3. **People:** a domain expert enters findings and judgements inside
   their own field; an interview is a source like any other.

All three return the same batch format and pass the same gate: automatic
checks, a second reading, then landing, logged and reversible.

### 3.3 How it runs by itself

- **The loop.** Each day the harvester asks the app for the weakest cells
  of the running waves (chapter 4), turns them into tasks, runs the
  agents and due feeds, and submits the batches. "Not found" is a result
  and is kept, so nobody looks in the same place twice.
- **Landing without a person.** A batch that passes the automatic checks
  (unit, year, source and page present, no duplicate, no wild outlier)
  and its second reading (a second agent re-reads about one finding in
  ten against the source) lands on its own, and its findings count as
  accepted, under the agent's name. A batch that fails goes back to its
  agent once, then waits for review. A person can reject or supersede any
  finding later; the landing can always be undone.
- **Demand models are built by the machine.** An agent builds a model
  from the evidence (its drivers, rules and shares, every input tied to a
  finding). It is activated automatically when its checks pass: every
  input sourced or marked as an assumption, no double counting, its total
  within the tolerance of any published figure for the same node. A
  model that fails a check stays a draft and the machine tries again from
  other sources.
- **A person only as a last resort.** The machine raises a
  `needs_human` item only for a clear contradiction it cannot settle
  from the sources (two strong sources far apart and nothing to prefer
  one), or a real hole (no source anywhere for something a branch cannot
  do without). These collect in a low-priority queue; the machine never
  waits for them. Until a person answers, it uses its best assumption,
  says so, and carries on with the rest of the tree.
- **Where it runs: on Avi's PC, all of it.** The research agents, the
  feeds and the checks run as Claude Code from this project, as a
  scheduled job (the way the mail bots do), and write to the production
  app through its API with an agent token. The website does no harvesting;
  it receives, computes the results and shows them.
- **The site calls no model, ever.** (Avi, 2026-12-10: "all the agents
  run through here, through these chats and through Claude Code here,
  not through the site mechanism".) Classifying findings, drafting AI
  effects and answering questions (IN-8) are tasks the PC's Claude Code
  picks up from the site's queue, like the research tasks, inside the
  same token supervisor. The site only stores, computes and shows.
  Feeds are plain scripts and use no tokens; only the research agents and
  the second reading do. When the PC is off or asleep the harvest simply
  waits; the dashboard shows it as silent.
- **Limits.** The token supervisor of 3.5, and a stop when the second
  reading's failure rate rises above a threshold. Nothing else stops it.

### 3.4 The order: wide first, then deep

- **Wave 0, catalogues:** professions, economy tree, regions, study
  fields.
- **Wave 1, the whole economy, shallow:** for every profession, at the
  finest level the statistics bureau publishes, from the labour force
  survey (how many, their age, hence retirement), vacancies and wages,
  and the AI exposure index. A first supply and AI map of everything,
  which shows where to dig.
- **Wave 2, transport infrastructure, deep:** the documents in hand, the
  first demand models, the first sector gap, checked against the gap the
  KPMG report published.
- **Wave 3, academia:** Academia360's programs and graduates, the
  licences, the field-to-occupation matrix; the national gap becomes
  computable.
- **Wave 4 onward, sector by sector:** health first (a ministry already
  plans its workforce), then a profession hit hard by AI (law or
  accounting), then the rest of the economy in the order the gap map and
  the coverage suggest.

Waves overlap; the order says what is finished first.

### 3.5 The token supervisor

> **Avi, 2026-12-10:** the harvest runs on his PC with his Claude Code
> tokens; it must never use them all up or get stuck burning them. Loose
> at night, moderate in the day, so he can keep working.

The harvester does not decide for itself how much to spend. A small
supervisor on the PC decides, before every task, whether the task may
start.

- **It measures real use.** Claude Code records the tokens of every
  session on this PC (to be proven in the first sprint of IN-1, before
  anything is built on it; what cannot be read exactly, such as how much
  of the plan is left, is covered by caps set with a margin). The supervisor reads them and counts two things:
  what the harvester used, and what all of Claude Code on the PC used
  (Avi's own chats included), per hour, per window and per week.
- **Two windows, by the clock:**
  - **Night, 23:00 to 09:00: loose.** The harvester runs as much as it
    can, several agents at once, the large tasks (deep sector research)
    saved for the night. One ceiling still holds: by 09:00 it must leave
    enough of the plan's limits for Avi's day.
  - **Day, 09:00 to 23:00: moderate.** One agent at a time, small tasks
    only, under an hourly cap. **Avi comes first:** when his own sessions
    are busy, the harvester waits until they have been quiet for a while.
- **A weekly ceiling:** the harvester's share of the week is capped, so a
  heavy night never leaves Avi short at the end of the week.
- **Before a task, not after:** each task carries an estimate of its
  tokens (learned from earlier tasks of its kind). A task that does not
  fit what is left of the window waits for a window where it does, at
  night if it is big.
- **Never stuck:** every agent run has a time and turn limit and is
  stopped when it passes it. A task that fails three times is parked in
  the review queue, not retried. When Claude Code reports a usage limit,
  the harvester stops until the limit resets; it never retries in a loop.
  A heartbeat shows it is alive; a silent harvester shows as stopped on
  the board and in the mail.
- **Avi stays in control:** one command (and a button on the board)
  pauses or resumes the harvest; the windows and caps are settings he can
  change from the board, also from the phone. The first nights are
  measured, and the caps are set from what was measured, not guessed.
- **Visible:** every run records its tokens and its window; the board
  shows use by day and by night against the caps; the weekly mail says
  how much the harvest used and how much it left.

---

## 4. Tracking the harvest

> **Agreed with Avi, 2026-12-09.**

- **The unit of progress is a cell:** one thing the analysis needs, a
  subject and a metric for some years ("civil engineers, employed,
  2023"). Cells come from the waves' definitions and from what each
  demand model declares it needs; nobody types them.
- **Each cell has a state:** empty, searched and not found, judgement,
  one source, confirmed, disputed; and an age and a tier.
- **A wave has a goal and an exit criterion** (for example 90 percent of
  its cells at one source or better, no dispute in a sector's top ten
  professions). When the criterion is met the wave is complete and the
  machine moves its weight to the next, while it keeps the finished ones
  fresh.
- **The harvest dashboard on the web** (4.1) shows all of it.
- **Keeping Avi informed:** a weekly mail at a high level: each running
  wave's progress in one line, what waits in the review queue, cost, and
  what the machine will do next. A separate mail when a wave completes or
  the machine stops.

### 4.1 The harvest dashboard on the web

> **Avi, 2026-12-10:** the harvest process, its token use, its tracking
> and its status are all on the website, as a visual dashboard he sees.

The harvest runs on the PC, but it is watched on the web: at
`/industry/harvest/`, admin only (later a domain expert sees their own
field). Desktop first, very good on the phone. It shows:

- **Now:** is the machine running, paused, waiting for Avi, or stopped,
  and why; the last heartbeat; the task running at this moment; the
  current window (night or day) and what is left of it.
- **Tokens:** use per hour over the last day and per day over the last
  weeks, the harvester's share against all Claude Code on the PC, set
  against the caps of each window and the weekly ceiling. The pause
  button and the budget settings are here.
- **Progress:** each wave as a bar of its cells by state, its exit
  criterion, and the line of its progress over the days, with a forecast
  of when it completes at the current pace.
- **Coverage map:** the economy tree and the professions tree, coloured by
  how full and how sure each branch is; a click opens a branch's cells
  and findings.
- **Pipeline:** tasks by status, batches landed and sent back (and why),
  feeds with their last and next pull, the review queue with its age.
- **Quality:** the share of results resting on judgement, open flags by
  kind, the tier mix, the age of findings, the second-reading pass rate.
- **History:** the log of runs: when, which window, what was taken, what
  landed, tokens, and why each run ended.

**Where the numbers come from.** Most of it is derived from what the data
model already holds: waves, cells and their states, tasks, batches,
findings, feeds, flags, the review queue and the runs. Three things cannot
be derived on the website, because they happen on the PC or over time, so
they get their own small models ([data_model.md](data_model.md), section
13): a **heartbeat** the PC sends every few minutes (state, current task),
a **usage sample** of tokens it sends with it, and a **daily snapshot** of
each wave's cells by state, so progress can be drawn as a line over time.

---

## 5. The epics

> **Priorities set by Avi, 2026-12-09.** Each epic says what it gives;
> the detail is designed when its turn comes.

### 5.0 The purpose every feature serves

To let universities and colleges, and those who fund and plan them,
understand which professions to train for, see the gaps clearly, and
manage their training programs by the economy's analysis. Three epics
carry it directly: the gap map (IN-4), the institution view (IN-5) and
training program management (IN-6).

### 5.1 At a glance

| Priority | Epic |
| --- | --- |
| **First, the base** | IN-1 Infrastructure and the harvest machine |
| **First** | IN-2 economy map; IN-3 profession page; IN-4 gap map; IN-5 institution view; IN-6 training program management; IN-7 AI dashboard; IN-8 asking the data; IN-9 publishable outputs |
| **Second** | IN-10 changes over time; IN-11 the link with Academia360 |
| **Later** | IN-12 scenarios side by side; IN-13 what-if; IN-14 plan builder |

A screen is built when the cells it shows are full enough to be worth
showing; until then the harvest dashboard is the app.

### 5.2 IN-1: Infrastructure and the harvest machine

The first epic, and the one that proves the idea: the app exists, the
data structure is in place, and a machine fills it by itself.

- the app's skeleton: its own base and design, the approval door,
  members and domain experts, the full REST API;
- the data structure of chapter 2, and the catalogues of wave 0;
- the harvest machine of chapter 3, running on Avi's PC: tasks,
  batches, checks, the second reading, landing and undo, feeds, the daily
  loop, and the token supervisor (loose at night, moderate in the day,
  never stuck);
- the tracking of chapter 4: cells, waves, the harvest dashboard on the
  web (tokens, progress, coverage, pipeline, quality, history), the weekly
  mail;
- the computation: demand, supply and gap results, and the flags;
- done when the machine runs on its own: waves 0 and 1 complete, wave 2
  running with no hand on it, the whole economy with a first supply and
  AI map, and the transport sector with a first gap set against KPMG's.

### 5.3 IN-2: The economy map

The whole economy as a tree to walk down, from a sector to a project's
phase. At every node: the professions it needs, at which levels, how many
each year; how full and how sure the knowledge under it is; its demand
models and sources one click away. Rolled up at every level, saying how
much is not known yet.

### 5.4 IN-3: The profession page

One page per profession, at every level of the tree: demand (from which
sectors, by which method), supply (stock, age, retirement, inflows), the
gap nationally, per sector and per region, AI (exposure, headcount
effect, AI skill level), skills, the programs that train for it, and the
chain of evidence under every number.

### 5.5 IN-4: The gap map

The center of the app. The largest gaps and surpluses, ranked, by year,
level, region, sector or national, and scenario; for each its size,
trend, how sure it is, what drives it (demand, retirement, AI), and which
institutions and fields could close it.

### 5.6 IN-5: The institution view

The economy seen from one university or college: which professions its
graduates enter and the gap in each; where it is strong for a gap the
economy has; gaps in fields it teaches but does not address; the AI skill
levels its graduates will need; its region's gaps.

### 5.7 IN-6: Training program management (the goal)

Where the analysis becomes action, with real programs, not scenarios:
recommendations from the analysis (which gap, how many people a year,
from when, why); a portfolio of programs taken up, with targets, owners
and status; each program's real students and graduates, read from
Academia360 each year, set against its target and its gap; and the
national picture of which gaps someone is working on and which nobody
is.

### 5.8 IN-7: The AI dashboard

The economy through AI: the most exposed professions; which grow and
which shrink because of AI; how many people need each AI skill level,
and so how much training and retraining; and where forecasts still
assume today's headcount despite high exposure.

### 5.9 IN-8: Asking the data

Any approved member asks in plain Hebrew or English and gets a quality
answer: built only from the app's results and findings, every number
linked to its source, saying how sure it is, saying plainly when the data
does not cover the question (and offering it as a research task),
respecting the member's level, kept for review. The question waits in a
queue on the site and Claude Code on the PC answers it (3.3: the site
calls no model), so an answer takes minutes, not seconds; the asker sees
it on the page and gets a mail when it is ready.

### 5.10 IN-9: Publishable outputs

Reports for a sector, profession, region or institution as a page and a
PDF; an explanation page in the style of the overview made for Arnon;
export of any table to Excel; every output with its date, scenario,
sources, and its edition once editions exist (IN-10).

### 5.11 IN-10: Changes over time

Editions frozen at chosen moments (for example quarterly); for each gap
that moved between editions, the reason traced through the chain; the
forecast set against what the statistics later show, so the methods'
accuracy is measured; alerts to members who follow a profession, sector
or institution.

### 5.12 IN-11: The link with Academia360

Both ways, each app on its own side: industry reads Academia360's
programs and graduates through its API; Academia360 shows, on an
institution's page, the gaps its programs serve, read from industry's
API.

### 5.13 Later: IN-12 scenarios side by side, IN-13 what-if, IN-14 plan builder

The same gap under different scenarios in one view; changing one
assumption and seeing the gap move at once; assembling a plan and
computing the gap with and without it.

---

## 6. How we build, and where it stops

> **Avi, 2026-12-10:** run forward. Backlog, sprints, tests and
> regression by the methodology, without waiting for reviews. Stop only
> to let him choose the visual style; stop when he says stop.

The build follows the methodology ([building_an_app.md](../building_an_app.md)):
sprints written test first, each one finished, tested and ready to ship,
shipped by the release train at milestones. It does not stop for
approval. It stops at one point: **the visual style.** Before the first
real screen, two or three look-and-feel directions (for the harvest
dashboard and the profession page) are sent to Avi and he chooses. The
work that does not depend on the look (the data structure, the API, the
computation, the harvest machine, the token supervisor) goes on while he
chooses. Avi gets a short note at each big milestone:

1. the harvest machine and the token supervisor run on the PC;
2. the whole economy's first map (waves 0 and 1) is in;
3. the first sector gap (transport) against KPMG's;
4. the first screens on real data;
5. academia joins: the national gap and the first recommendations.

---

## 7. The review of 2026-12-10

Avi asked for a review of the whole before the backlog. What it found and
what was done:

**Contradictions, fixed.**
- Chapter 1 spoke of two AI skill levels; everywhere else there are
  three. Now three.
- Chapter 1 promised scenarios side by side, which is a later epic. The
  sentence now promises only what is first.
- Outputs (first priority) named an edition, which comes with a second
  priority epic. Now "once editions exist".
- The data model said a finding is `proposed` until accepted, while the
  machine lands by itself. Settled: a landing that passes the checks
  accepts its findings; a person can always reject, supersede or undo.

**Holes, filled.**
- Nobody was named as the builder of demand models. Now: the machine
  builds and activates them (3.3, changed by Avi's decision, chapter 8).
- Nothing said when results are computed. Now: on the website, nightly
  and after each landing (chapter 2).
- How a result treats a range was not said. Now: one expected number,
  with the assumption beside it (chapter 8).
- Nothing tested a forecast against today. Now vacancies and wages are
  harvested and a gap the market contradicts is flagged (chapter 2).
- Token measurement was assumed. Now it is the first thing proven in
  IN-1 (3.5).

**Left open on purpose,** to be decided when their epic is designed:
which regions beyond the bureau's districts; who besides the admin sees
what (the later levels); the model behind "asking the data" and its cost
cap.

**A point of view added on Avi's word:** population groups and
eligibility limits (chapter 2, item 5b; chapter 8).

---

## 8. Avi's decisions of 2026-12-10

1. **Fully automatic.** The machine harvests, builds and activates demand
   models, and computes, without waiting for anyone. A person is asked
   only for a clear contradiction or a real hole, as a low-priority item,
   and the machine carries on with the rest meanwhile (3.3).
2. **Always running, always growing.** Nothing is ever finished; a branch
   is complete when the tree is taken all the way down it (3.1).
3. **One expected number.** Every result is a single number, the
   reasonable expectation, because measures and statuses are built on
   it. Where the inputs gave a range, the range and the reason for the
   chosen number are kept as the result's assumption.
4. **Population groups and eligibility limits** are part of the data
   structure (chapter 2, 5b), for example the defence industry, where a
   security clearance limits which groups can in practice be supply.
5. **Run forward.** The spec is closed; the build runs by the backlog
   with tests and regression, and stops only for the choice of visual
   style, or when Avi says stop (chapter 6).
