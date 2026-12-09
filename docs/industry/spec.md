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

## 2. Open questions

Settled on 2026-12-09: the scope (the whole economy), the coupling with
Academia360 (the question and the answer, the goal is planning), the AI
layer (headcount and skills), access (Avi only, approval door).

Still open:

1. **The profession catalogue.** Start from the international occupation
   classification and extend it, or build our own list and map it to the
   codes. (Recommended: start from the classification, because the
   national statistics and the international AI indices both use it.)
2. **The join with Academia360.** How tight in code: through Academia360's
   REST API (recommended, keeps Rule 2) or a recorded exception. And who
   owns the mapping from a profession to study programs.
3. **The first sectors** to test the structure on. Proposed: transport
   infrastructure (documents in hand), health (a ministry already plans
   its doctors), and one profession hit hard by AI (law or accounting).
4. **Who reads the map first:** the Council for Higher Education, the
   infrastructure forum, ministries, the public.
5. **AI inside the app:** which parts a model does (reading reports into
   findings, classifying roles to the catalogue, drafting the AI impact,
   chat over the data), and the budget.
6. **Language:** Hebrew, English, or both.
