# industry: Spec

> **Status: kickoff, step 2 done (chapter 1, the solution at the top level),
> 2026-12-09.** Next: Avi reads chapter 1; then the data model in
> [data_model.md](data_model.md), which waits for his approval before the
> full spec. Reference material: [reference/README.md](reference/README.md).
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

> **Status: proposed by Claude 2026-12-09; built into [data_model.md](data_model.md) on Avi's word the same day. Approving the data model approves these.**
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
