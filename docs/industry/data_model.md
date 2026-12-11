# industry: Data model

> **Section 13 added 2026-12-09** from spec chapters 3 to 5 (the harvest
> machine, its tracking, the epics); small fixes from the review of
> 2026-12-10 (spec chapter 7): results carry a range, vacancies and wages
> as metric kinds. Avi's decisions of 2026-12-10 (spec chapter 8): the
> machine activates demand models itself, results are one expected number
> with an assumption, population groups and eligibility limits
> (section 14).
>
> **Status: approved by Avi, 2026-12-09.** Built on the answers in
> [spec.md](spec.md) chapter 2, which his approval of this file approves
> too. His decisions of the same day are built in: region is a dimension,
> the unit is the person-year, two roles (admin, domain expert), private
> figures stay in the production database, flags start at 15 percent and
> five years. The last addition before approval, on his question "how can
> we do it better": graduates reach professions through a measured
> field-to-occupation matrix and licence counts, not a guessed share
> (section 5).

Eight things shape everything here:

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
7. **One unit: the person-year.** Demand, supply and gap are all counted
   in person-years: one person working full time for one year. Staffing
   standards and labour keys already come that way. The labour force
   survey counts heads, so each stock keeps both numbers, heads and
   person-years, and the factor between them is a finding per profession.
   Training is planned in heads (a university graduates people, not
   person-years), so plan actions are in people per year and the
   computation converts.
8. **Place is a dimension.** A project, a stock, a flow, a result and a gap
   can each carry a region. Empty means the whole country.

---

## 0. The map

```
Source ──* Finding ──> MetricKind
ResearchTask ──* ResearchBatch ──* Finding

Profession (tree: ISCO-08, then ours)   Level   Region   StudyField   Skill ──* ProfessionSkill
EconomyNode (tree: ISIC, then ours)

EconomyNode ──* DemandModel ──* DriverSeries ──* DriverValue
DemandModel ──* StaffingRule ──> Profession, Level, DriverSeries | Profession
DemandModel ──* MixShare (splits a total into professions and levels)
DemandModel ──* DemandModelSource (plan / published: the findings taken as is)

Scenario ──* ScenarioOverride ──> DriverValue | StaffingRule | MixShare | AiEffect | FlowRate

Profession ──* AiEffect (headcount, per scenario and year)
Profession ──* AiSkillNeed (AI literacy / AI in the profession / building AI)

Profession ──* SupplyStock, FlowRate
StudyField ──* (findings: field-to-occupation shares) ──> Profession
ProgramMapping: Academia360 program ──> StudyField, and optionally ──> Profession

ComputeRun ──* DemandResult, SupplyResult, GapResult, Flag
Plan ──* PlanAction ──> Profession, Level, Academia360 institution / program

User ──1 Member ──* DomainScope ; AccessRequest
Everything ──* ChangeLog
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

One-to-one profile inside the app (Rule 2); the shared `User` is not
touched. Two working roles (Avi, 2026-12-09): the **admin** (Avi) can do
everything; a **domain expert** judges inside their own field. A reader
only reads.

| Model | What it is | Main fields |
| --- | --- | --- |
| **AccessRequest** | A person asking to come in, from the single page everyone else sees | user, reason (free text), asked_at, status: `pending` / `approved` / `declined`, answered_by, answered_at, level granted |
| **Member** | An approved person | user (one-to-one), level: `admin` / `domain_expert` / `reader` (later: `committee`, `public`), active, since, approved_by |
| **DomainScope** | The field a domain expert may judge: a branch of the economy tree, a branch of the professions tree, or both. Inside it the expert may accept or reject findings, mark one preferred, and enter a judgement where a source is missing; everything else stays the admin's. Every such act is in the ChangeLog under their name | member, economy node (and everything below it), profession (and everything below it), granted_by, since |

---

## 2. Evidence: sources, findings, research

| Model | What it is | Main fields |
| --- | --- | --- |
| **Source** | Every document, dataset, index, interview or API, registered once | kind: `official_statistics` / `ministry` / `regulator` / `consultant` / `academic` / `international_index` / `company` / `interview` / `academia360` / `our_research`; title, publisher, published_on, url, private file (kept off the public repo), language, tier: `A` (official statistics, audited) / `B` (ministry, regulator, peer reviewed) / `C` (consultant, company, index) / `D` (interview, our estimate); visibility: `private` / `members` / `public`; notes |
| **MetricKind** | The catalogue of what a finding can measure, so the same thing always has the same unit | key (e.g. `employed_count`, `demand_count`, `labour_key_per_billion`, `staffing_per_unit`, `investment_ils`, `graduates`, `retirement_rate`, `ai_exposure`, `vacancies`, `wage`), name (Hebrew and English), unit, applies to: profession / node / program / institution |
| **Finding** | One claim from one source | source, metric kind, subject (any of: economy node, profession, level, skill, region, study field, Academia360 institution id, Academia360 program id), value, low, high, year from, year to, scenario as the source names it, locator (page, table, slide), short quote, status: `proposed` / `accepted` / `rejected` / `superseded` (a batch that lands by the machine's checks accepts its findings; a person's own entry starts as proposed unless they may judge the field), superseded_by, preferred (one per subject, metric and year), preferred_reason, batch, recorded_by, actor_kind: `person` / `agent` / `import`, confidence (computed, never typed: see below) |
| **ResearchTask** | A question with a scope, given to a research agent or a person | question, scope (node and/or profession), status: `open` / `running` / `returned` / `closed`, assigned to (`agent` or a person), opened_at, due |
| **ResearchBatch** | What a task returned: a file of sourced findings, checked before it lands (automatically, with a second reading; a person only when it fails, spec 3.3) | task, file, status: `received` / `checked` / `failed` / `landed` / `undone`, counts (findings, new sources), check results, second-reading pass rate, reviewed_by (when a person did), landed_at, landed_by. Undoing a landing reverses exactly the rows it wrote (ChangeLog keeps the batch id) |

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
| **Region** | Where. The Central Bureau of Statistics' districts, imported, so the bureau's regional figures attach; finer areas can be added below a district | parent, code, name (Hebrew and English) |
| **StudyField** | The field of study, the bridge between academia and work. The 15 fields of the statistics bureau that Academia360 uses, each with its international code (ISCED-F, the classification the labour force survey and the OECD use for field of study) | code, ISCED-F code, name (Hebrew and English) |
| **Skill** | A catalogue of skills, AI skills first among them | name (Hebrew and English), kind: `ai` / `technical` / `professional` / `general`, ai level 1 to 3 when kind is `ai` |
| **ProfessionSkill** | A profession needs a skill | profession, level (optional), skill, importance: `core` / `useful`, from year, finding |
| **EconomyNode** | One tree for the whole economy. The top levels are ISIC Rev. 4 (section, division, group, class), imported. Our nodes grow below | parent, code, origin: `isic` / `ours`, kind: `section` / `division` / `group` / `class` / `sub_sector` / `program` / `project` / `phase` / `activity`, name (Hebrew and English), description, region (optional: where a project or a plant is), years (for projects and phases: start and end) |

Example of a branch: section H (transport) > land transport > *our nodes:*
mass transit > metro program > Red Line extension > tunnelling phase.

---

## 4. Demand: models, drivers, rules, scenarios

| Model | What it is | Main fields |
| --- | --- | --- |
| **DemandModel** | One way of computing the workforce a node needs | node, name, method: `bottom_up` / `top_down` / `ratio` / `plan` / `published`, role: `primary` / `alternative` / `check`, horizon from and to, status: `draft` / `active` / `retired` (the machine activates a model when its checks pass, spec 3.3; a draft computes but is not added up; a person can retire or override), drafted_by, activated_by (the machine or a person), checks passed, description, owner |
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

Supply is counted in two scopes, because the two questions differ:

- **National:** everyone in a profession and level, wherever they work. A
  nurse can move between hospitals, an engineer between sectors. This is
  the scope for planning academia.
- **In a sector:** those of the profession who work in one branch of the
  economy tree (the bureau's table of occupation by industry). This is how
  the KPMG report measures its gap, and it is the only honest comparison
  while most of the economy has no demand model yet.

Either scope can also carry a region.

| Model | What it is | Main fields |
| --- | --- | --- |
| **SupplyStock** | How many work in a profession and level in a base year | profession, level, economy node (empty: the whole economy), region (empty: the whole country), year, heads, person-years, finding |
| **FlowRate** | A yearly flow in or out | profession, level, economy node (optional), region (optional), direction: `in` / `out`, kind: `graduates` / `licences` / `conversion` / `immigration` / `returners` / `retirement` / `leaving_profession` / `emigration`, value, unit: `people_per_year` / `share_of_stock` / `share_from_other_sectors`, years from and to, finding (or judgement) |
| **ProgramMapping** | Ties an Academia360 program to its study field, and, where the program is narrower than its field (a nursing program, a civil engineering program), straight to a profession with its own share. Owned by industry | Academia360 program id, Academia360 institution id, program name as read (for display only), study field, profession (optional), level, share entering (optional, overrides the field's shares), basis: `field_matrix` / `program_outcome` / `judgement`, finding, note |

**How graduates become professionals: measured, in three tiers.** The
share of graduates who enter a profession is the weakest number in the
structure if it is guessed, so it is not guessed where it can be measured:

1. **Licensed professions: count the licences.** Where a licence is
   needed to work (doctors, nurses, pharmacists, lawyers, accountants,
   registered engineers, teachers), the licences issued each year are the
   inflow itself, a `FlowRate` of kind `licences`, from the licensing
   body's figures. No share is needed, and graduates from abroad are
   counted too.
2. **Everyone else: the field-to-occupation matrix.** The labour force
   survey records each person's field of study and occupation, so the
   statistics bureau can tabulate, for graduates of each field and level,
   the share working in each occupation ([the Bank of Israel's study](https://boi.org.il/en/economic-roles/research-and-publications/discussion-paper-series-research-department/over-education-and-mismatch-between-occupation-and-major-subject-among-university-and-college-graduates/) of
   field-occupation mismatch, which found about 40 percent of graduates
   working outside their field, is built on such data). These shares are
   findings with metric `field_to_occupation_share`, subject a study field,
   a level and a profession. A program inherits its field's shares unless
   it has its own.
3. **Program-specific outcomes**, where they exist (Academia360's graduate
   outcomes as they are added), override the field's shares for that
   program, with basis `program_outcome`.

Judgement is the last resort, flagged as everywhere else. The computation
then multiplies Academia360's graduates per program and year (each pull
landed as findings, source kind `academia360`) by the shares, with a lag
for the years between graduation and work, and places them in the
institution's region. Practical-engineering colleges, which are not in
Academia360, come in as ordinary findings by field.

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
| **DemandResult** | Demand per profession, level, node, year and scenario | run, model, node, region, profession, level, year, scenario, person-years before AI, AI effect, person-years (the one expected number), assumption (where inputs gave a range: the range and why this number), peak |
| **SupplyResult** | Supply per profession, level, year and scenario | run, profession, level, node (empty: national), region, year, scenario, stock (heads and person-years), inflow by kind, outflow by kind |
| **GapResult** | Demand minus supply, at a scope: national or one sector, the country or one region | run, profession (the level of the tree the gap was computed at, see below), level, node (empty: national), region, year, scenario, demand, supply, gap (one expected number), assumption, with plan (the gap after managed programs and, later, a plan's actions), coverage (the share of the profession's employment that sits under a demand model) |
| **Flag** | A weakness the computation found, shown next to every number it touches | run, kind (below), subject, message, status: `open` / `accepted_risk` / `resolved`, resolved_by, note |

**Where a gap is computed.** Demand can be finer than supply: we can
forecast tunnelling engineers, but the labour force survey only counts
civil engineers. A gap is computed at the lowest profession in the tree
where both sides have numbers, and the finer demand below it is shown as
its breakdown. Likewise a national gap is only as good as its coverage: if
demand models cover a fifth of where a profession works, the national gap
says so and is flagged; the sector gap does not have that problem.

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
- `shares_exceed_one`: a study field's shares across professions add up to
  more than all its graduates;
- `double_inflow`: a licensed profession counted both by licences and by
  graduates;
- `unmapped_supply`: a profession with demand and no supply stock or no
  mapped programs;
- `empty_coverage`: a node with no primary demand model;
- `partial_coverage`: a national gap whose demand models cover only part
  of the profession's employment;
- `market_contradicts`: a computed gap for the present that vacancies and
  wage trends do not support, or a market shortage the computation does
  not show;
- `regional_mobility`: a regional gap for a profession people readily
  move or commute for (shown as indicative only).

The tolerance (15 percent to start) and the age (five years to start) are
settings the admin can change.

---

## 8. Plan

| Model | What it is | Main fields |
| --- | --- | --- |
| **Plan** | A set of actions meant to close gaps | name, description, scenario, status: `draft` / `proposed` / `agreed`, owner |
| **PlanAction** | One action | plan, kind: `open_program` / `grow_program` / `ai_track` / `conversion_route` / `practical_engineer_track` / `immigration` / `other`, profession, level, Academia360 institution id, Academia360 program id (optional), region (from the institution), people per year added (heads; converted to person-years by the computation), years from and to, status: `idea` / `proposed` / `agreed` / `in_progress` / `done` / `dropped`, cost (optional), note |

A plan's actions enter the computation as extra inflows, so every gap has
two numbers: without the plan and with it.

---

## 9. Audit and AI use

| Model | What it is | Main fields |
| --- | --- | --- |
| **ChangeLog** | Every write to every row above: who, what, from what to what | model, row, field, old, new, by, actor_kind: `person` / `agent` / `import`, batch (when the change came from a landing), at, reason |

---

## 10. API

Every model has a full CRUD endpoint in Django REST Framework (Rule 6),
under `/industry/api/`. Writes are the admin's, and a domain expert's
inside their scope. Two exceptions: section 7
(results and flags) is read-only, written only by `ComputeRun`; and a
finding cannot be edited after it is accepted, only superseded.

---

## 11. Imported on day one

| From | Into |
| --- | --- |
| ISCO-08 structure (the ILO's published table), with Hebrew names from the Central Bureau of Statistics' occupation classification where its codes match (to check at import) | `Profession` (origin `isco`) |
| The Central Bureau of Statistics' districts | `Region` |
| ISIC Rev. 4 structure (the UN's published table), with the bureau's Hebrew names where they match (to check at import) | `EconomyNode` (origin `isic`) |
| The four reference documents ([reference/README.md](reference/README.md)) | `Source` (private), and their figures as `Finding` rows, private |
| The KPMG method | The first top-down `DemandModel` on the transport node, its `StaffingRule`, `MixShare` and `DriverValue` rows, and a baseline scenario plus minimum and maximum |
| Academia360's API | `ProgramMapping` is empty at first; graduates arrive as findings on the first pull |

---

## 12. Decided, and what is still open

Decided by Avi, 2026-12-09:

1. **Region** is in the structure from the start (principle 8, `Region`).
2. **Unit:** the person-year, with heads kept next to it for supply and
   for training (principle 7).
3. **Roles:** the admin does everything; a domain expert judges inside
   their field (`DomainScope`).
4. **Private figures** live only in the production database, never in the
   repo.
5. **Flags** start at 15 percent and five years.

Still open, none of them changes the structure:

1. **Which regions.** I propose the statistics bureau's districts, because
   its figures come that way. A different cut (for example the periphery
   as the planning bodies define it) can be added as a second set later.
2. **The first slice** is settled in the spec (3.4): the whole economy
   shallow first, then the transport report end to end, checked against
   its published gap.
3. **Graduates to professions** is answered in section 5: licences, then
   the field-to-occupation matrix, then program outcomes. The matrix is a
   special tabulation to request from the statistics bureau, or to build
   from its public-use files; which of the two is a research task, not a
   structure question.

---

## 13. Added with spec chapters 3 to 5, 2026-12-09

> Avi agreed the chapters and asked to go on without approving each step;
> these follow from them.

| Model | What it is | Main fields |
| --- | --- | --- |
| **Wave** | One stage of the harvest plan (spec 3.4) | name, goal, order, cell definition (which subjects and metric kinds, which years), exit criterion, status: `planned` / `running` / `complete`, completed_at |
| **Cell** | One thing the analysis needs. Generated from waves and from what demand models declare, never typed; its state is a cache only the computation writes | wave (or demand model), subject, metric kind, years, state: `empty` / `not_found` / `judgement` / `one_source` / `confirmed` / `disputed`, newest finding's age, best tier |
| **Feed** | A structured source pulled again on a cadence | source, what it fills (metric kinds, subjects), cadence, last pulled, next due, last result |
| **HarvestRun** | One run of the harvest machine on Avi's PC (spec 3.3, 3.5) | started, finished, window: `night` / `day`, tasks taken, batches submitted and landed, tokens used (by the harvester), tokens used by all Claude Code on the PC in the same time, stop reason if it stopped (cap, usage limit, time limit, paused, failure rate) |
| **HarvestBudget** | The token supervisor's settings, changed by Avi from the board; the PC reads them before each task | window name, start and end time, cap per hour, cap per window, agents at once, weekly ceiling (share), quiet minutes to wait for Avi in the day, paused (yes / no) |
| **Heartbeat** | The PC's sign of life, sent every few minutes and on every change of state; the latest one is the dashboard's "now" (spec 4.1) | at, state: `running` / `waiting_for_avi` / `waiting_for_window` / `paused` / `stopped`, reason, current task, current run, window |
| **UsageSample** | Tokens measured on the PC over a short interval, sent with the heartbeat; the dashboard's token charts are sums of these | from, to, harvester tokens (input, output, cache), all Claude Code tokens on the PC, window |
| **WaveSnapshot** | Once a day, each wave's cells counted by state, so progress is a line over time and the completion date can be forecast | wave, date, count per state, exit criterion met (yes / no) |
| **ReviewItem** | Something the machine leaves for a person, as a last resort and at low priority (spec 3.3): `needs_human` for a contradiction it cannot settle or a real hole; the machine carries on with its best assumption meanwhile | kind, subject, batch or finding, opened_at, assigned to (admin or a domain expert by scope), status, resolution |
| **Recommendation** | A training answer the analysis supports for a gap (IN-6) | gap (profession, level, region, scenario), kind of action, institution and field or Academia360 program, people per year, from year, reasoning (the chain), status |
| **ManagedProgram** | A program taken up against a gap (IN-6); its yearly actuals come in as findings from the Academia360 pull. Absorbs `PlanAction` for real programs; `Plan` stays for the later plan builder | recommendation (optional), Academia360 institution and program id, target people per year, years, owner, status: `proposed` / `agreed` / `funded` / `running` / `done` / `dropped` |
| **Edition** | A frozen set of results at a moment (IN-10) | date, note, compute run, made_by |
| **Conversation**, **Message** | Asking the data (IN-8) | member, question, answer, the findings and results cited, cost, at |
| **Follow** | A member follows a subject for alerts (IN-10) | member, profession, economy node or Academia360 institution id |

`ResearchTask` gains: wave, channel (`feed` / `agent` / `expert`), the
cells it targets, and `not_found` as an outcome.

---

## 14. Population groups and eligibility (Avi, 2026-12-10)

| Model | What it is | Main fields |
| --- | --- | --- |
| **PopulationGroup** | A group that supply can be split by, and where untapped supply sits | key, name (Hebrew and English), definition as the statistics bureau uses it (for example Haredi men, Arab women, the periphery, discharged soldiers of technical units, new immigrants, career changers) |
| **EligibilityLimit** | A condition of work in a part of the economy or a profession that not everyone meets | economy node and/or profession, kind: `security_clearance` / `army_service` / `sabbath_work` / `citizenship` / `language` / `other`, description, finding |
| **GroupEligibility** | For one limit, the share of a group that can in practice meet it | limit, population group, share eligible (0 to 1), finding (or assumption) |

`SupplyStock` and `FlowRate` gain an optional population group. The
computation applies the limits when it computes supply for a node that
has them: the effective supply of the defence industry is the stock of
each group times its eligible share, not the whole country's stock. A
group with low participation in a profession and a high eligible share
is shown as untapped supply, a planning answer next to training.

---

## 15. Built in IN-1.9 (2026-12-10)

- **Every input of the computation** (driver values, staffing rules, mix
  shares, overrides, stocks, flows, program mappings, AI effects and skill
  needs, eligibility limits and group shares) carries the same three
  fields: the finding it rests on, or `judgement` with its `assumption`.
  A judgement is allowed and always flagged.
- **ComputeSettings**, one row the admin edits: tolerance (0.15), the age
  that makes a source stale (5 years), the AI exposure counted as high
  (0.5), the lag between graduation and work (1 year).
- **DemandModel** keeps `checks_note`: what the machine found missing when
  it left a model as a draft.
- **SupplyResult** keeps its inflow and outflow by kind in `breakdown`, a
  computed field written only by a run.
- A gap is **demand minus supply** in person-years: positive is a shortage.
- Section 8 (Plan) and the IN-6 models (Recommendation, ManagedProgram)
  come with their epics.

## 16. Standing waves (IN-1.14)

`Wave` has two more fields. `standing`: the wave runs beside the plan, never
closes, never starts the next one, and its cells come first. `subject_filter`:
subjects chosen by what is known; `high_ai_exposure` = the professions whose
newest accepted AI exposure is at or above `ComputeSettings.high_exposure`.
The one standing wave today asks metric `ai_effect` (percent of demand, with
a mode) for 2030 and 2035; landing turns each accepted `ai_effect` finding into
an `AiEffect` that rests on it. The site calls no model (spec 3.3).

## 17. Questions (IN-8)

`Question`: asker, text, status (queued, answering, answered, failed), when
asked, taken and answered, the answer, its refs (the professions, sectors
or sources it rests on), sureness (high, medium, low), uncovered (the data
does not cover it; then `task` points to the research task it became), the
page link for the mail, and tries. The site never answers: the PC takes the
question with a context and lands the answer (spec 3.3, 5.9).

## 18. Academia360 read through its API (IN-11.1, IN-5.1)

| Class | Purpose | Main fields |
|---|---|---|
| **A360Institution** | What industry keeps of an Academia360 institution: a copy for names and the region, overwritten by every pull. Academia360 stays the owner | a360_id (unique), slug, name_he, short_name_he, name_en, kind, city, region (Region, from Academia360's region key), active, pulled_at |

How a pull lands (`industry/a360.py`):

- The PC's harvester reads Academia360's public routes (institutions,
  study programs, program counts, academic years) once a day and posts them
  to `POST /industry/api/harvest/a360/`. Rule 2 holds: no import of
  Academia360's code or tables.
- Each study program becomes a `ProgramMapping` to its study field
  (profession empty, basis `field_matrix`), keyed by the program's id. A
  mapping straight to a profession is industry's own and a pull never
  touches it.
- Each program's graduates in a year become one accepted finding of metric
  `graduates` from one source of kind `academia360` (tier B, members),
  year = the academic year's end. The same payload twice changes nothing.
- The computation now spreads a field-level mapping's graduates over the
  field-to-occupation matrix (at the program's level, or a matrix row with
  no level); a profession the program is mapped to itself wins.

## 19. From the gap to the program (IN-6.1)

`Recommendation` and `ManagedProgram` of section 13 are built, with these
choices:

- **Recommendation** is one per scenario, profession and target year (2035
  by default), computed by `industry/programs.py` from the latest run when
  the programs page first sees that run. A rerun updates gap, people a year,
  field and candidates, and keeps the status (`open` / `taken` /
  `dismissed`) and note a person gave it; an open one whose shortage is gone
  is removed. Instead of one institution it keeps `candidates`: up to five
  institutions teaching the field, by graduates. The arithmetic (first
  intake next year, a three-year degree, the graduate lag, cohorts in time,
  no attrition) is written into `reasoning`.
- **ManagedProgram** has profession, name, Academia360 institution and
  program ids, target per year, years, owner, status, note and created_by.
  Only `agreed`, `funded` and `running` count toward a gap. Actuals are the
  `graduates` findings of its Academia360 program from its first year.

## 20. Editions and follows (IN-10.1)

- **Edition**: one per compute run (run, name, note, made_at, made_by),
  frozen by the admin from `/industry/editions/`. The previous edition is
  the one made before it. Comparing two editions lists every national gap
  that moved by at least 100 person-years or a tenth of the earlier gap,
  with the reason in words: demand and supply moves, the AI effect's part,
  and the findings accepted for that profession between the two runs.
- **Follow**: a member and one subject (profession, economy node or
  Academia360 institution id). Freezing an edition mails each follower once
  with the moves in their subjects: a profession and what is below it, the
  professions a sector's demand includes, the professions an institution's
  fields lead to.

## 21. The plan's week and the daily review (IN-1.15, IN-1.16)

**Heartbeat.plan** (JSON, may be empty): the Claude plan's week as the PC
sees it at that tick: `pct` (percent used), `how` (`read` from Avi's status
line, `estimated` from this PC's tokens and the last calibration, or
`unknown`), `stop_at` (70: the harvester stops there, the rest is Avi's),
`week_tokens`, `five_pct`. The board shows the newest.

**HarvestReview**: the daily post-mortem of the harvest, one per `date`
(unique): `verdict` (good, mixed, bad), `summary`, `report` (the full text),
`proposals` (a list, at most five), `numbers` (tasks, findings landed,
cells closed, tokens per finding and the like). Written each morning by a
reviewer agent on the PC through `api/harvest/review/`; read at
`/industry/harvest/reviews/` (admin) and in the API (`harvest-reviews`).

## 22. Plans (IN-14): built as section 8 says

Plan and PlanAction are built as section 8 defines them (first shipped on
2026-12-11 as a basket of links and corrected the same day, PM-139). Two
additions to PlanAction, as traces only: `managed_program` and
`recommendation`, set when an action is added from one of them. When an
action starts to count: a degree program after the degree (3 years) and the
graduate lag; a practical engineers' track after 2 years and the lag; an AI
track or a conversion route after one year; immigration and other at once;
a dropped action counts for nothing. The totals never let a surplus in one
profession cancel a shortage in another. Members read; a domain expert or
the admin builds. API: `plans`, `plan-actions`.

What-if (IN-13) has no table of its own: it builds a scenario with its
overrides and computes it inside a transaction that is rolled back.

## 23. Regions in the results (IN-4.4, IN-3.3)

No new model. A demand model's demand sits in the region of its node, or
of the nearest node above it that names one. The computation writes the
national demand rows as before (region empty) and, for a placed model, a
second copy of each row with the region set. Every national reading
filters on an empty region, so the copies never count twice; a regional
reading filters on its region. A regional gap is demand placed in the
region against the region's own stock (a `SupplyStock` with that region),
at the nearest profession up the tree where the region has a stock. Every
regional gap carries the `regional_mobility` flag and an assumption that
says it is indicative.

Nodes below ISIC come from the harvest (IN-2.2): a batch's `nodes`, each
with its source and locator in its description and the change log.
Hebrew names (IN-1.13) are filled only where empty, from a batch's `names`
or the bureau's file through `industry_names`; the change log keeps where
each came from.

## 24. From the harvest to the inputs (IN-1.19, IN-1.20)

No new model. The harvest lands findings; two bridges turn them into the
computation's inputs, by the machine:

- **Stocks.** Every accepted `employed_count` with a profession becomes a
  `SupplyStock` for its year and scope (level, node, region, group as the
  finding names them), resting on that finding. One finding per stock:
  preferred, then sourced over judgement, then tier, then newest. Only the
  deepest profession with a number in a scope gets a stock. A stock with no
  finding, or one resting on another metric, is a person's and is kept.
- **Demand models.** A batch may draft `DemandModel`s whose drivers, rules,
  mix and taken findings rest on findings of the same batch. They land as
  `draft` with `drafted_by: agent`; `activate_ready_models` makes them
  active when `check_model` passes. A cell of metric `demand_model` (unit
  `model`, about a node) is answered by a model on its node, not by a
  finding.

The day's close (`POST api/harvest/close/`, called by the PC before the
daily review) syncs the stocks and runs one computation.
