# industry: Data model

> **Status: draft for Avi's review, 2026-12-09.** Built on the proposed
> answers in [spec.md](spec.md) chapter 2, on Avi's word to go ahead with
> the data model. Approving this file approves those answers too. This is
> kickoff step 3: the full spec waits for this approval
> ([building_an_app.md](../building_an_app.md), Rule 4 and the kickoff
> sequence).

Six things shape everything here:

1. **Everything is a row.** A source, a claim from it, a profession, a
   staffing rule, a scenario, a forecast number, a plan action: each is a
   model. The reference documents and the international classifications are
   imported once into rows; after that the database is the only truth.
2. **No number without its chain.** A demand number is a `DemandResult`,
   and a `DemandResult` is written only by a computation run, from a demand
   model, from rules and drivers, each of which points to the finding it
   came from, and each finding to its source. Nobody types a total. Where a
   step has no source, it is marked `judgement`, with who judged and why,
   and it is flagged until a source replaces it.
3. **Disagreement is kept, not settled by overwriting.** Two sources that
   say different things are two findings. One is marked preferred, with the
   reason. A finding is never edited in place: it is superseded by a new
   one, and the old one stays.
4. **Time and scenario are columns.** Every forecast, flow and effect has a
   year and a scenario, so a trend is a query and "minimum versus maximum
   investment" or "slow versus fast AI" sit side by side.
5. **Two trees from outside, grown inside.** Professions start from the
   international occupation classification (ISCO-08) and the economy from
   the international industry classification (ISIC Rev. 4). Both are
   imported as the top of a tree; our own nodes grow below them as deep as
   each branch needs.
6. **Academia360 is a source, read through its API.** industry never
   reads Academia360's tables (Rule 2). It pulls programs and graduates
   through Academia360's REST API, keeps Academia360's ids, and records
   each pull as findings from a source of kind `academia360`, so a gap
   computed last month can be reproduced from what was known then.

---

## 0. The map

```
Source ──* Finding ──> MetricKind
ResearchTask ──* ResearchBatch ──* Finding

Profession (tree: ISCO-08, then ours)   Level   Skill ──* ProfessionSkill
EconomyNode (tree: ISIC, then ours)

EconomyNode ──* DemandModel ──* DriverSeries ──* DriverValue
DemandModel ──* StaffingRule ──> Profession, Level, DriverSeries | Profession
DemandModel ──* MixShare (splits a total into professions and levels)
DemandModel ──* DemandModelSource (plan / published: the findings taken as is)

Scenario ──* ScenarioOverride ──> DriverValue | StaffingRule | MixShare | AiEffect | FlowRate

Profession ──* AiEffect (headcount, per scenario and year)
Profession ──* AiSkillNeed (AI literacy / AI in the profession / building AI)

Profession ──* SupplyStock, FlowRate
ProgramMapping: Academia360 program ──> Profession, Level

ComputeRun ──* DemandResult, SupplyResult, GapResult, Flag
Plan ──* PlanAction ──> Profession, Level, Academia360 institution / program

User ──1 Member ; AccessRequest
Everything ──* ChangeLog ; AiUsage
```

How one number climbs, using the KPMG report already in hand:

1. `Source`: the KPMG workforce report on transport infrastructure.
2. `Finding`: "294.44 worker-years per billion ₪ invested in building",
   page and table noted.
3. `StaffingRule` in the top-down model for the transport node: driver
   "investment, billion ₪", people per unit 294.44, from that finding.
4. `DriverValue`: the investment for each year from 2025 to 2040, minimum
   and maximum, each from a finding.
5. `MixShare`: the share of engineers, technicians and workers in that
   total, each from a finding.
6. `ComputeRun` writes `DemandResult` rows per profession, level, year and
   scenario. With supply (`SupplyResult`) it writes `GapResult`.
7. A reader clicks a gap number and walks the same chain back down to the
   page in the report.

---

## 1. Access

Circle: Avi only. One-to-one profile inside the app (Rule 2); the shared
`User` is not touched.

| Model | What it is | Main fields |
| --- | --- | --- |
| **AccessRequest** | A person asking to come in, from the single page everyone else sees | user, reason (free text), asked_at, status: `pending` / `approved` / `declined`, answered_by, answered_at, level granted |
| **Member** | An approved person. Today every member except Avi is `reader`; the levels below are kept as choices so the approval screen can offer them when they exist | user (one-to-one), level: `admin` / `reader` (later: `committee`, `public`), active, since, approved_by |

---

## 2. Evidence: sources, findings, research

| Model | What it is | Main fields |
| --- | --- | --- |
| **Source** | Every document, dataset, index, interview or API, registered once | kind: `official_statistics` / `ministry` / `regulator` / `consultant` / `academic` / `international_index` / `company` / `interview` / `academia360` / `our_research`; title, publisher, published_on, url, private file (kept off the public repo), language, tier: `A` (official statistics, audited) / `B` (ministry, regulator, peer reviewed) / `C` (consultant, company, index) / `D` (interview, our estimate); visibility: `private` / `members` / `public`; notes |
| **MetricKind** | The catalogue of what a finding can measure, so the same thing always has the same unit | key (e.g. `employed_count`, `demand_count`, `labour_key_per_billion`, `staffing_per_unit`, `investment_ils`, `graduates`, `retirement_rate`, `ai_exposure`), name (Hebrew and English), unit, applies to: profession / node / program / institution |
| **Finding** | One claim from one source | source, metric kind, subject (any of: economy node, profession, level, skill, Academia360 institution id, Academia360 program id), value, low, high, year from, year to, scenario as the source names it, locator (page, table, slide), short quote, status: `proposed` / `accepted` / `rejected` / `superseded`, superseded_by, preferred (one per subject, metric and year), preferred_reason, batch, recorded_by, actor_kind: `person` / `agent` / `import`, confidence (computed, never typed: see below) |
| **ResearchTask** | A question with a scope, given to a research agent or a person | question, scope (node and/or profession), status: `open` / `running` / `returned` / `closed`, assigned to (`agent` or a person), opened_at, due |
| **ResearchBatch** | What a task returned: a file of sourced findings, reviewed before it lands | task, file, status: `received` / `reviewed` / `landed` / `undone`, counts (findings, new sources), reviewed_by, landed_at, landed_by. Undoing a landing reverses exactly the rows it wrote (ChangeLog keeps the batch id) |

**Confidence** is computed from the source's tier, the finding's age, and
whether other accepted findings on the same subject agree within a stated
tolerance. It is stored as a cache column that only the computation writes.

**Coverage** is a view, not a model: for each node and profession, which
metric kinds have an accepted finding, from which tier, how old, and what
is empty.

---

## 3. Taxonomy: professions, levels, skills, the economy tree

| Model | What it is | Main fields |
| --- | --- | --- |
| **Profession** | One tree. The top four levels are ISCO-08 (major, sub-major, minor and unit groups), imported. Our finer professions hang below a unit group | parent, code (ISCO code, or the unit group's code plus a suffix for ours, e.g. `2142.03`), origin: `isco` / `ours`, depth, name (Hebrew and English), description, licensed (and the regulator) |
| **Level** | The training level, its own dimension: a nurse at bachelor's and at master's is one profession at two levels | key: `worker` / `technician` / `practical_engineer` (הנדסאי) / `bachelor` / `master` / `doctorate` (more can be added), name, order |
| **Skill** | A catalogue of skills, AI skills first among them | name (Hebrew and English), kind: `ai` / `technical` / `professional` / `general`, ai level 1 to 3 when kind is `ai` |
| **ProfessionSkill** | A profession needs a skill | profession, level (optional), skill, importance: `core` / `useful`, from year, finding |
| **EconomyNode** | One tree for the whole economy. The top levels are ISIC Rev. 4 (section, division, group, class), imported. Our nodes grow below | parent, code, origin: `isic` / `ours`, kind: `section` / `division` / `group` / `class` / `sub_sector` / `program` / `project` / `phase` / `activity`, name (Hebrew and English), description, years (for projects and phases: start and end) |

Example of a branch: section H (transport) > land transport > *our nodes:*
mass transit > metro program > Red Line extension > tunnelling phase.

---

## 4. Demand: models, drivers, rules, scenarios

| Model | What it is | Main fields |
| --- | --- | --- |
| **DemandModel** | One way of computing the workforce a node needs | node, name, method: `bottom_up` / `top_down` / `ratio` / `plan` / `published`, role: `primary` / `alternative` / `check`, horizon from and to, status: `draft` / `active` / `retired`, description, owner |
| **DriverSeries** | What drives the demand: kilometres under construction, stations open, billion ₪ invested, residents, pupils | model, key, name, unit |
| **DriverValue** | The driver's value in a period | series, year, month (optional, for schedules like NTA's), value, finding (or judgement: who and why) |
| **StaffingRule** | How many people a unit of driver needs, per profession and level | model, driver: a driver series *or* another profession (span of control: one supervisor per eight workers), profession (empty means "all", then split by `MixShare`), level, people per unit, shift factor, cover factor (holidays, sickness, training), finding (or judgement) |
| **MixShare** | Splits a model's total into professions and levels (KPMG's key is for all workers together) | model, profession, level, share, finding |
| **DemandModelSource** | For `plan` and `published` models: the accepted findings the model takes as they are | model, finding |
| **Scenario** | A named set of changes to the inputs | name, description, baseline (exactly one scenario is), visibility |
| **ScenarioOverride** | One change: replaces or multiplies one input | scenario, target (one of: driver value, staffing rule, mix share, AI effect, flow rate), mode: `replace` / `multiply`, value, reason, finding (or judgement) |

**Rules the computation enforces:**

- Only `primary` models are added up. Alternatives and checks are shown
  next to them, and a gap between a primary and its check beyond a stated
  tolerance raises a flag.
- A node and one of its descendants may not both have a primary model
  covering the same profession: that would count people twice. Flagged.
- Results are yearly: average headcount over the year, plus the peak
  month where the driver is monthly (construction peaks matter).

---

## 5. Supply: stock and flows

Supply is national, per profession and level, not per node: a nurse can
move between hospitals, an engineer between projects.

| Model | What it is | Main fields |
| --- | --- | --- |
| **SupplyStock** | How many work in a profession and level in a base year | profession, level, year, people, finding |
| **FlowRate** | A yearly flow in or out | profession, level, direction: `in` / `out`, kind: `graduates` / `conversion` / `immigration` / `returners` / `retirement` / `leaving_profession` / `emigration`, value, unit: `people_per_year` / `share_of_stock`, years from and to, finding (or judgement) |
| **ProgramMapping** | Which Academia360 programs train for which profession and level, and what share of their graduates enter it. Owned by industry | Academia360 program id, Academia360 institution id, program name as read (for display only), profession, level, share entering, finding (or judgement), note |

Graduates for the `graduates` flow come from Academia360 through the
mapping: each pull of Academia360's API lands as findings (source kind
`academia360`, metric `graduates`, per program and year), and the
computation multiplies them by the mapping's share. Practical-engineering
colleges, which are not in Academia360, come in as ordinary findings.

---

## 6. AI impact

Exposure is not a model of its own: it is findings with metric kind
`ai_exposure` (from the ILO's index, Anthropic's Economic Index, OECD and
our research), attached to a profession through its ISCO code.

| Model | What it is | Main fields |
| --- | --- | --- |
| **AiEffect** | What AI does to the headcount a profession needs | profession, level (optional), scenario, year, effect (percent change of demand), mode: `augments` / `automates` / `mixed`, finding (or judgement) |
| **AiSkillNeed** | Which AI level the profession will require, and of how many in it | profession, level (optional), ai level: `1` literacy / `2` AI in the profession / `3` building AI, share of the workforce needing it, by year, finding (or judgement) |

The computation applies `AiEffect` on top of the demand model, and keeps
both numbers in the result: before AI and after AI.

---

## 7. Computation, results and flags

Every row in this section is written only by a computation run. The API
serves them read-only.

| Model | What it is | Main fields |
| --- | --- | --- |
| **ComputeRun** | One computation, reproducible | started_at, by (person or agent), scenarios, scope (nodes), inputs fingerprint (a hash of every input row it used), status, notes |
| **DemandResult** | Demand per profession, level, node, year and scenario | run, model, node, profession, level, year, scenario, people before AI, AI effect, people, peak |
| **SupplyResult** | Supply per profession, level, year and scenario | run, profession, level, year, scenario, stock, inflow by kind, outflow by kind |
| **GapResult** | Demand minus supply, nationally per profession and level | run, profession, level, year, scenario, demand, supply, gap, with plan (the gap after the plan's actions, see 8) |
| **Flag** | A weakness the computation found, shown next to every number it touches | run, kind (below), subject, message, status: `open` / `accepted_risk` / `resolved`, resolved_by, note |

Flag kinds, the checks that keep the analysis healthy:

- `high_exposure_no_ai_effect`: a profession with high AI exposure whose
  demand carries no `AiEffect` (no forecast assumes today's headcount by
  accident);
- `judgement_without_source`: an input marked judgement;
- `stale_source`: an input whose finding is older than a set age;
- `sources_disagree`: accepted findings on the same subject that differ
  beyond the tolerance, with no preferred one;
- `double_count`: overlapping primary models (section 4);
- `check_disagrees`: a primary and its check model apart beyond the
  tolerance;
- `unmapped_supply`: a profession with demand and no supply stock or no
  mapped programs;
- `empty_coverage`: a node with no primary demand model.

---

## 8. Plan

| Model | What it is | Main fields |
| --- | --- | --- |
| **Plan** | A set of actions meant to close gaps | name, description, scenario, status: `draft` / `proposed` / `agreed`, owner |
| **PlanAction** | One action | plan, kind: `open_program` / `grow_program` / `ai_track` / `conversion_route` / `practical_engineer_track` / `immigration` / `other`, profession, level, Academia360 institution id, Academia360 program id (optional), people per year added, years from and to, status: `idea` / `proposed` / `agreed` / `in_progress` / `done` / `dropped`, cost (optional), note |

A plan's actions enter the computation as extra inflows, so every gap has
two numbers: without the plan and with it.

---

## 9. Audit and AI use

| Model | What it is | Main fields |
| --- | --- | --- |
| **ChangeLog** | Every write to every row above: who, what, from what to what | model, row, field, old, new, by, actor_kind: `person` / `agent` / `import`, batch (when the change came from a landing), at, reason |
| **AiUsage** | Each call to a model inside the app (classifying findings, drafting AI effects for review), so the daily cost cap can hold | at, purpose, model, tokens in and out, cost, by |

---

## 10. API

Every model has a full CRUD endpoint in Django REST Framework (Rule 6),
under `/industry/api/`, admin only for now. Two exceptions: section 7
(results and flags) is read-only, written only by `ComputeRun`; and a
finding cannot be edited after it is accepted, only superseded.

---

## 11. Imported on day one

| From | Into |
| --- | --- |
| ISCO-08 structure (the ILO's published table), with Hebrew names from the Central Bureau of Statistics' occupation classification where its codes match (to check at import) | `Profession` (origin `isco`) |
| ISIC Rev. 4 structure (the UN's published table), with the bureau's Hebrew names where they match (to check at import) | `EconomyNode` (origin `isic`) |
| The four reference documents ([reference/README.md](reference/README.md)) | `Source` (private), and their figures as `Finding` rows, private |
| The KPMG method | The first top-down `DemandModel` on the transport node, its `StaffingRule`, `MixShare` and `DriverValue` rows, and a baseline scenario plus minimum and maximum |
| Academia360's API | `ProgramMapping` is empty at first; graduates arrive as findings on the first pull |

---

## 12. Open questions for Avi

1. **Region.** Supply and demand are national here. Do you want a district
   dimension (the periphery, Jerusalem, the north) from the start, or
   later? Adding it later means a column on results, not a rewrite.
2. **Headcount or full-time equivalent.** I propose headcount for supply
   (that is what the labour force survey counts) and full-time equivalent
   for demand (that is what staffing standards give), with a conversion
   factor per profession. Or one unit for both?
3. **Who may mark a finding preferred.** Today only you. Later, a
   committee member too?
4. **Private figures.** The NTA figures and other private documents live
   only in the production database, visibility `private`, never in the
   repo. Agreed?
5. **Tolerances and ages** for the flags (how far apart two sources may be,
   how old a finding may get). I propose 15 percent and five years to
   start, as settings you can change.
