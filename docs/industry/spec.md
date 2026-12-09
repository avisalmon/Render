# industry: Spec

> **Status, 2026-12-09:** chapter 1 (the solution) and chapter 2 (the
> basis of the data structure) approved, with [data_model.md](data_model.md).
> Chapter 3 (harvesting) agreed; chapter 4 (planning and tracking the
> harvest) proposed. Chapter 5 (the epics) with Avi's priorities. Nothing
> is built yet. Reference material: [reference/README.md](reference/README.md).
> Process and rules: [building_an_app.md](../building_an_app.md).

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
forecast. Every forecast belongs to a scenario, and scenarios are compared
side by side.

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
- **to what people must know:** a skill requirement per profession, at two
  levels at least: using AI well inside the profession (working faster and
  better with AI tools) and building AI (training models, research,
  engineering AI systems).

**F. The gap and the plan.** Demand set against supply, per profession,
level and year, per scenario; the mapping from each profession to the
study programs that train for it; and a planning workspace where an
action (open or grow a program, add an AI-skills track, a conversion
route) is recorded with its target, its institution, its timing, and its
expected effect on the gap.

**G. Research and evidence.** The data is filled offline by deep research
and official sources, and loaded into the app after review. Every fact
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
  question) produces a batch of findings; a batch is reviewed before it
  lands; what lands is logged and reversible.
- **Coverage is measured.** For every sector and profession the system
  shows what is known, from what, how recent and how sure, and what is
  still empty, so the next research task is chosen by the gaps in
  knowledge, not by habit.
- **Assumptions are explicit.** Every method states its assumptions
  (a labour key, a retirement rate, an AI effect) as data, so they can be
  challenged, changed per scenario, and re-run.

### 1.6 Who it is for, now and later

- **Now: Avi only, as the full admin.** The app is under construction.
- **Approved people.** Anyone else sees one page: what this is, that it is
  in build, and a request to join (sign in, then ask). Avi approves or
  declines each request. Until approved, a person sees nothing else,
  whether signed in or not.
- **Later: two or more roles**, for example public information and
  committee members. Not defined yet; the approval screen is built so a
  level can be chosen there when the levels exist (methodology mistake 89).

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
- Language: open (chapter 2).

---

## 2. Proposed answers: the basis of the data structure

> **Status: approved by Avi 2026-12-09, with the data model ([data_model.md](data_model.md)).**
> Once approved, these become the frame of [data_model.md](data_model.md).
> Settled already: the scope (the whole economy), the coupling with
> Academia360 (question and answer, the goal is planning), the AI layer
> (headcount and skills), access (Avi only, approval door).

The structure has six layers. Each stands on the one before it, and a
number can only reach the map by climbing them.

### 2.1 Evidence: sources, findings, research

- **Source.** Every document, dataset, index or interview, registered once:
  kind (official statistics, ministry or regulator, consultant report,
  academic paper, international index, company, interview, our own
  research), publisher, date, link or private file, and a reliability tier.
- **Finding.** One claim from one source, tied to what it is about (a
  profession, a sector node, a project, an institution), with its value,
  unit, year, scenario if any, and the page it came from. A finding is
  `proposed`, `accepted`, `rejected` or `superseded`, never silently
  edited.
- **Research task and batch.** A task is a question with a scope ("the
  workforce of the health sector to 2040"). It produces a batch of findings
  as a file; the batch is reviewed, then landed; a landing is logged and
  can be undone. This is how Academia360 was filled, and it worked.
- **Confidence** is derived, not typed: from the source's tier, how recent
  it is, and whether other sources agree. When sources disagree, all stay;
  one is marked preferred, with the reason.
- **Coverage** is a view over the findings: for each sector and profession,
  what is known, from what, how old, how sure, and what is empty.

### 2.2 Taxonomy: the economy tree, professions, levels, skills

- **Professions** follow the international occupation classification
  (ISCO-08, which the Central Bureau of Statistics uses) as the backbone,
  and go finer below it where we need to (tunnelling engineer, rail
  signalling engineer, infrastructure systems engineer). Every finer node
  keeps its classification code, so national statistics and international
  AI indices attach to it.
- **Level** is its own dimension, not part of the profession: worker,
  technician, practical engineer (הנדסאי), bachelor's, master's, doctorate,
  and a licensed or certified flag where a profession has one.
- **Skills** are a separate catalogue linked to professions, with the AI
  skills as first-class entries (see 2.5).
- **The economy tree** starts from the international classification of
  industries (ISIC, also used by the statistics bureau) for its top levels,
  then grows our own nodes underneath: sub-sector, program, project,
  phase, activity. A branch is as deep as the knowledge we have.

### 2.3 Demand: models, assumptions, scenarios

- **No bare totals.** Every demand number comes from a demand model with a
  declared method:
  - `bottom_up`: activity times staffing standard times factors (shifts,
    cover), laid on a schedule (NTA's method);
  - `top_down`: investment times a labour key per profession (KPMG's);
  - `ratio`: a ratio to a driver (doctors per 1,000 residents, teachers
    per pupil);
  - `plan`: a ministry's or company's own workforce plan;
  - `published`: a forecast someone else made, taken as is.
- **Assumptions are data.** Every input (a labour key, a staffing standard,
  a growth rate) is a row with its value, unit and the finding behind it.
- **Scenarios** are sets of overrides on assumptions (minimum and maximum
  investment, slow and fast AI adoption). A model is computed per scenario;
  the results are stored per profession, level, sector node, year and
  scenario, with the model and the time they were computed.

### 2.4 Supply: stock and flows

- **Stock:** how many work in a profession and level in a given year, from
  the labour force survey or other sources.
- **Flows per year:** inflows (graduates, conversion programs, immigration,
  returners) and outflows (retirement, leaving the profession, leaving the
  country), each from findings, each per scenario.
- **Graduates** come from Academia360's programs through the mapping in
  2.6, and from the practical-engineering colleges.

### 2.5 AI impact

- **Exposure** of each profession is a set of findings from the
  international indices (the ILO's generative-AI exposure index, Anthropic's
  Economic Index, others) and our own research, attached through the
  classification code.
- **Impact on headcount:** per profession and scenario, an effect on demand
  over the years (a percentage, and whether AI mostly augments or
  automates the work). It enters demand as an assumption like any other.
- **Impact on skills:** per profession, the AI skill level it will require:
  1. AI literacy: understands and uses AI tools safely;
  2. AI in the profession: uses AI effectively to raise the profession's
     own productivity and quality;
  3. building AI: trains models, does AI research, engineers AI systems.
- **The check the structure enforces:** a profession with high exposure
  whose demand model carries no AI assumption is flagged, so no forecast
  assumes today's headcount by accident.

### 2.6 Gap and plan

- **Gap:** demand minus supply per profession, level, year and scenario,
  computed, never typed.
- **Profession-to-program mapping:** which Academia360 study programs train
  for which profession and level, with the share of their graduates that
  enter it, and its source. industry owns this mapping.
- **Plan:** actions with a kind (open a program, grow one, add an AI-skills
  track, a conversion route, a practical-engineer track, immigration), an
  institution, a target number, years, the expected effect on the gap, and
  a status.

### 2.7 The remaining questions, with proposed answers

1. **Profession list:** the international classification as the backbone,
   extended below it (2.2).
2. **The join with Academia360:** read through Academia360's REST API;
   industry stores Academia360's ids and owns the mapping. No direct
   database access, so Rule 2 holds without an exception.
3. **First sectors:** transport infrastructure (documents in hand), health
   (a ministry already plans its doctors), and one profession hit hard by
   AI (law or accounting) to test the AI layer.
4. **First readers:** Avi and the small planning circle around the Council
   for Higher Education and the infrastructure forum; ministries next; the
   public last, through a public view of selected findings.
5. **AI inside the app:** the deep research runs offline, by agents that
   return sourced files (the Academia360 way). Inside the app a model helps
   with classifying findings to the catalogue and drafting AI impact for
   review, under a daily cost cap; chat over the data comes later.
6. **Language:** Hebrew for the interface, because the readers are Israeli
   planners; every profession and sector also keeps its English name and
   code, because the classifications and indices are in English.

---

## 3. Harvesting the data

> **Status: agreed with Avi in conversation, 2026-12-09.** Definition
> only; nothing is built yet.

Harvesting is how the structure fills. Every finding, whatever its
origin, enters through one gate: a research task, then a batch file of
sourced findings, then automatic checks and a review, then a landing that
is logged and can be undone ([data_model.md](data_model.md), section 2).
The channels differ only in where the findings come from.

### 3.1 Three channels

1. **Feeds: structured data, pulled again and again (mostly tier A).**
   Statistical tables, registries and APIs, read by a script that can run
   again every year without a person. Candidates, each to be checked in
   the first research task for what it really offers and in what form:
   - the Central Bureau of Statistics: employed people by occupation,
     industry and district, their age, the field of study of graduates;
   - the Ministry of Labour's data on occupations and wages;
   - the government's open data portal (data.gov.il);
   - the licensing bodies: health professions, the engineers' register,
     the Bar, the accountants' council, teaching licences;
   - Academia360's REST API: programs, students and graduates;
   - the international AI indices: the ILO's exposure index, Anthropic's
     Economic Index, the OECD's.
   Each feed is registered with its source, what it fills, and how often
   it should be pulled again.
2. **Documents: deep-research agents (mostly tiers B and C).** Ministry
   and regulator plans, consultant reports, academic papers, company
   plans. An agent gets one task (one sector node, one question), reads,
   and returns a batch file in a fixed format, every finding with its
   source, page or table, and a short quote. The agents run offline, in a
   chat, the way Academia360 was filled; they cost nothing in production.
3. **People (tier D, until a document replaces it).** A domain expert
   enters findings and judgements inside their own field. An interview is
   a source of kind `interview`, with its date and who was asked.

### 3.2 The batch file

One format for every channel, so one checker and one landing serve all:
per finding, the source (new or existing), the metric kind, the subject
(profession, level, economy node, region, study field, Academia360 id),
the value with low and high where given, the unit, the years, the
scenario as the source names it, the page or table, a quote, and the task
it answers. A batch also carries a short note from whoever made it: what
was looked for, what was not found, and where to look next. "Not found"
is a result too, and it is kept.

### 3.3 The order: wide first, then deep

- **Wave 0, the catalogues (once):** ISCO-08 professions, ISIC economy
  tree, the statistics bureau's districts, the study fields.
- **Wave 1, the whole economy, shallow:** from two sources only, for
  every profession at once: the labour force survey (how many work in it,
  their age, hence who retires when) and the AI exposure index (through
  the ISCO code). The result is a first supply and AI map of the whole
  economy before a single demand model exists, and it shows where to dig.
- **Wave 2, transport infrastructure, deep:** the three documents already
  in hand, the first demand models, the first sector gap, checked against
  the gap the KPMG report published.
- **Wave 3, health:** a sector where a ministry already plans its
  workforce, so the `plan` method is tested.
- **Wave 4, law or accounting:** a profession hit hard by AI, to test the
  AI layer.
- **Wave 5, academia:** the Academia360 pull, the licences, the
  field-to-occupation matrix (a special tabulation from the statistics
  bureau, or built from its public files), so the gap can be computed
  nationally and not only in a sector.

Waves can overlap; the order says what is finished first.

### 3.4 Keeping it healthy without reviewing every row

- **Automatic checks at landing:** the unit matches the metric kind, a
  year is given, the source has a link or a page, no duplicate of a
  finding already landed, no value far outside what other findings on
  the same subject say. A row that fails a check does not land; it comes
  back with the reason.
- **A second reading:** a second agent re-reads a sample of each batch
  (about one finding in ten) against the source and confirms the value
  and the quote. A batch that fails its sample goes back whole.
- **Review by exception:** the admin, or the domain expert of that field,
  sees what was flagged, what disagrees with existing findings, and what
  rests on judgement; not the hundreds of rows that passed.
- **Refresh:** every feed has a cadence (yearly for most statistics);
  a feed past its date shows as due, and its findings start to age toward
  the `stale_source` flag.

### 3.5 Where it runs

From the chat, through a script with an agent token that writes to the
production app through its REST API, the way Academia360's
`scripts/a360.py --prod` works. Feeds are scripts of the same kind.
Inside the app a model helps only with classifying findings to the
catalogue and drafting AI effects for review, under a daily cost cap
(chapter 2.7, item 5).

---

## 4. Planning and tracking the harvest

> **Status: proposed by Claude 2026-12-09.** Definition only. Needs two
> small additions to the approved data model, listed in 4.6.

The harvest is a long project with many hands (agents, feeds, experts).
It needs a plan that says what "full enough" means, and a way to see at a
glance how far we are, what is stuck and what comes next. Both live in
the app as data, not in a document.

### 4.1 The unit of progress: a cell

Progress is not counted in findings landed (a thousand findings on one
profession is not progress on the others). It is counted in **cells**: a
cell is one thing the analysis needs, a subject and a metric kind for a
range of years. For example: "civil engineers, employed count, 2023", or
"metro program, investment per year, 2026 to 2040", or "lawyers, AI
effect, baseline scenario".

Cells are not typed one by one. They come from two places:

- **The wave's definition.** Wave 1 says: for every ISCO unit group,
  employed count, age structure and AI exposure. That is three cells
  times about 430 groups, generated at once.
- **The demand models.** A model declares its drivers, rules and mix
  shares; every input without an accepted finding is an empty cell. So
  writing a model creates its own to-do list.

### 4.2 The state of a cell

1. **Empty:** nothing found yet.
2. **Searched, not found:** a task looked and reported nothing; kept, so
   nobody looks in the same place twice.
3. **Judgement:** filled by a person's judgement, no source yet.
4. **One source:** an accepted finding from one source.
5. **Confirmed:** two or more sources agree within the tolerance, or one
   tier A source.
6. **Disputed:** sources disagree with none marked preferred.

A cell also carries its age (from the newest finding) and its tier.

### 4.3 The plan: waves, tasks, feeds

- **Wave:** a name, a goal in one sentence, the cells it defines, an exit
  criterion (for example "90 percent of its cells at state 4 or better,
  no disputed cell in the sector's top ten professions"), and a status:
  `planned` / `running` / `done`.
- **Research task:** belongs to a wave, names its channel (feed,
  document agent, expert) and the cells it is meant to fill. Its status
  runs `open` > `running` > `returned` > `reviewed` > `landed`, or
  `closed, not found`.
- **Feed:** a registered structured source, its cadence, last pull, next
  due, and the result of its last run.
- **Next tasks are suggested, not invented:** the app lists the empty and
  weakest cells of the running waves, grouped by sector and source, as
  candidate tasks. The admin turns them into tasks.

### 4.4 What the harvest board shows

One screen for the admin, and a domain expert's view of their field:

- **Progress per wave:** its cells by state, as one bar, and the exit
  criterion met or not.
- **Coverage map:** the economy tree and the professions tree, coloured
  by how full and how sure each branch is; a click opens the cells.
- **The pipeline:** tasks by status, batches waiting for review (and for
  how long), batches sent back and why, feeds due or failed.
- **Quality:** the share of numbers in the results that rest on judgement,
  open flags by kind, the tier mix, the average age of findings, the
  sample re-reading pass rate per channel.
- **Since last week:** what landed, how many cells changed state, flags
  opened and closed, what the next tasks are.

### 4.5 The weekly harvest report

Once a week the board's "since last week" is also sent to the admin as a
short mail: progress per wave in one line each, what waits for his
review, and the three most useful next tasks. It is the rhythm of the
project: review the exceptions, approve the next tasks, the agents work.

### 4.6 What this adds to the data model

Two small additions, to go into [data_model.md](data_model.md) on Avi's
approval of this chapter:

- **Wave:** name, goal, order, cell definition, exit criterion, status.
- **Feed:** source, what it fills, cadence, last pulled, next due, last
  result.
- `ResearchTask` gains wave, channel and the cells it targets; cells
  themselves are computed (from waves and models), not stored by hand,
  with a cached state that only the computation writes, like the results.

---

## 5. Features: the epics

> **Status: priorities set by Avi, 2026-12-09.** Definition only; nothing
> is built. Each epic is defined here at the level of what it gives the
> reader; sprints are planned from it later.

### 5.0 The purpose every feature serves

The goal is not a map for its own sake. It is to let universities and
colleges, and those who fund and plan them, **understand which
professions they need to train for, see the gaps clearly, and manage
their training programs according to the economy's analysis.** Every
epic below is judged by how much it moves that. Three of them carry it
directly: the gap map (IN-3), the institution view (IN-4) and training
program management (IN-5).

### 5.1 Priorities at a glance

| Priority | Epics |
| --- | --- |
| **Foundation** (built first, because everything stands on it) | IN-0 access and catalogues; IN-H the harvest machinery and board (chapters 3 and 4) |
| **First** | IN-1 economy map; IN-2 profession page; IN-3 gap map; IN-4 institution view; IN-5 training program management; IN-6 AI dashboard; IN-7 asking the data; IN-8 publishable outputs |
| **Second** | IN-9 changes over time (to be defined, 5.12); IN-10 the link with Academia360 |
| **Later** | IN-11 scenarios side by side; IN-12 what-if; IN-13 plan builder |

Build order follows the data, not only the priority: a screen is built
when the cells it shows are filled well enough to be worth showing.

### 5.2 IN-0: Access and catalogues (foundation)

The approval door (one request page for everyone not approved; admin
approves, sets a level), members and domain experts with their scope, and
the catalogues imported once: professions (ISCO-08), economy tree (ISIC),
regions, levels, study fields, metric kinds.

### 5.3 IN-H: Harvest machinery and board (foundation)

Everything in chapters 3 and 4: sources and findings, research tasks and
batches, the landing checks and the second reading, feeds, waves, cells
and their states, the harvest board and the weekly harvest mail.

### 5.4 IN-1: The economy map (first)

The whole economy as a tree the reader walks down: from a sector to a
sub-sector, a program, a project, a phase. At every node:

- which professions it needs, at which levels, how many in each year,
  as a chart over the horizon and as a table;
- how full and how sure the knowledge under it is (the coverage colours
  of chapter 4);
- its demand models and the sources behind them, one click away;
- by region where the node has one.

Rolled up at every level, so a sector shows the sum of what is known
below it, and says how much is not known yet.

### 5.5 IN-2: The profession page (first)

One page per profession, at every level of the tree (from "engineers" to
"rail signalling engineer"), that says everything we know about it:

- **demand:** how many will be needed each year, from which sectors, with
  which method;
- **supply:** how many work in it today, their age, who retires when,
  where new people come from;
- **the gap,** nationally and per sector, by region;
- **AI:** exposure, the effect on headcount, the AI skill level required
  (1 to 3) and of how many;
- **skills** the profession needs;
- **training:** which programs at which institutions train for it
  (through Academia360), and how many graduates they give;
- **evidence:** every number opens the chain behind it, down to the
  source's page; open flags are shown where they touch.

### 5.6 IN-3: The gap map (first)

The center of the app. The largest gaps, ranked, with the reader choosing:
year (2030, 2035, 2040), level, region, nationally or within one sector,
scenario. For each gap: its size, its trend over the years, how sure it
is (tier and coverage), what drives it (growing demand, retirement, AI),
and which institutions and fields could close it. Surpluses are shown
too: a profession where AI or a shrinking sector means fewer people than
are trained is as important to a planner as a shortage.

### 5.7 IN-4: The institution view (first)

The economy seen from one university or college. For each of its fields
of study and programs (read from Academia360):

- which professions its graduates enter, and the gap in each;
- where the institution is strong for a gap the economy has (it already
  trains for it, and could grow);
- gaps in fields it teaches but no program of its own addresses;
- the AI skill levels its graduates' professions will need, as an input
  to its curriculum;
- its region's gaps, for regional institutions.

### 5.8 IN-5: Training program management (first, the goal)

Where the analysis becomes action. Distinct from the plan builder of
IN-13: this is not computing scenarios, it is managing real programs.

- **Recommendations from the analysis:** for each significant gap, the
  training answers the data supports: grow program X, open a track in
  field Y, add an AI skills track to profession Z, a conversion route, a
  practical-engineer track. Each recommendation says which gap, how many
  people per year it should add, from when, and why (the chain).
- **A portfolio of programs under management:** a recommendation that an
  institution and its funders take up becomes a managed program, with a
  target (people per year, years), an owner, and a status (proposed,
  agreed, funded, running, done, dropped).
- **Tracking against reality:** the program's actual students and
  graduates are read from Academia360 each year and set against its
  target, and against the gap it was meant to close.
- **The national picture:** for each gap, which programs are working on
  it and how much of it they will close; gaps nobody is working on stand
  out.

### 5.9 IN-6: The AI dashboard (first)

The economy through AI's lens: which professions are most exposed; which
are expected to grow and which to shrink because of AI, and by how much;
how many people in each profession will need each AI skill level (1
literacy, 2 AI in the profession, 3 building AI), and so how much
retraining and new training the economy needs; and where the forecasts
still assume today's headcount despite high exposure (the
`high_exposure_no_ai_effect` flag), so the weak spots are visible.

### 5.10 IN-7: Asking the data (first)

A qualified member (any approved member, later per level) asks in plain
Hebrew or English and gets a quality answer. "Which engineering
professions will lack the most people in 2035?" "What does the north need
that its colleges do not train?" "How sure are we about the nursing gap?"

What "quality" means here:

- the answer is built from the app's own results and findings, never from
  the model's general knowledge, and says so;
- every number in it links to its finding or result, and so to its
  source;
- it says how sure it is: the tiers, the coverage, open flags;
- when the data does not cover the question, it says so plainly, and can
  turn the gap into a candidate research task;
- it respects visibility: a member never gets what their level does not
  see;
- every conversation is kept, so the admin can read where answers fell
  short and fix the data or the method;
- it runs under the daily cost cap.

### 5.11 IN-8: Publishable outputs (first)

What leaves the app:

- a report for a sector, a profession, a region or an institution, as a
  designed page and as a PDF;
- an explanation page in the style of the overview made for Arnon,
  generated from the data;
- export of any table to Excel;
- every output carries its date, the scenario, and its sources list.

### 5.12 IN-9: Changes over time (second, to be defined)

The numbers will change as data arrives. A planner needs to know what
changed and why. Proposed, to be settled with Avi:

- **Editions:** at chosen moments (for example each quarter) the admin
  freezes the results as an edition, with a date and a note. Published
  outputs always name the edition they came from.
- **What changed between two editions:** for each gap that moved
  meaningfully, the reason, traced through the chain: a new source, a
  changed assumption, a new demand model, new Academia360 numbers, a new
  AI finding.
- **Forecast against what happened:** as years pass, the forecast for
  that year set against what the statistics then show, so the methods'
  accuracy is measured, not assumed.
- **Alerts:** a member can follow a profession, sector or institution and
  be told when its gap moves.

### 5.13 IN-10: The link with Academia360 (second)

Both ways, each app on its own side (Rule 2): industry reads Academia360's
programs and graduates through its API (already part of the data model);
Academia360 can show, on an institution's page, the gaps its programs
serve, read from industry's API. A reader moves between the two apps by
link.

### 5.14 Later: IN-11 scenarios side by side, IN-12 what-if, IN-13 plan builder

- **IN-11 Scenarios side by side:** the same gap under minimum and
  maximum investment, slow and fast AI, in one view.
- **IN-12 What-if:** change one assumption (a labour key, an AI effect, a
  retirement age) and see the gap change at once, without saving.
- **IN-13 Plan builder:** assemble a plan from actions and compute the
  gap with and without it, as a scenario.

### 5.15 What these epics add to the data model

To go into [data_model.md](data_model.md) with the chapter 4 additions,
on Avi's approval:

- **Recommendation** (IN-5): gap, kind of action, institution and field
  or program, people per year, years, reasoning, status.
- **ManagedProgram** (IN-5): from a recommendation or entered directly,
  Academia360 program id, target per year, owner, status, and its yearly
  actuals as findings from the Academia360 pull. It may replace or absorb
  `PlanAction`; to settle when IN-5 is designed.
- **Edition** (IN-9): a frozen set of results, date, note.
- **Conversation and message** (IN-7): who asked, the question, the
  answer, the findings and results it cited, cost.
- **Follow** (IN-9 alerts): a member, the subject followed.
