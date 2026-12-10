# industry: Backlog

> **Status, 2026-12-10:** spec closed ([spec.md](spec.md), chapters 1 to 8),
> data model approved ([data_model.md](data_model.md)). The build runs
> forward by this backlog without waiting for reviews (spec chapter 6); it
> stops only for Avi to choose the visual style (sprint IN-1.4), and the
> work that does not depend on the look goes on while he chooses.

## How a sprint is run here

- Test first: each sprint's tests are in `tests/test_industry_in1_<n>.py`,
  written before the code, run with `-p no:randomly` scoped to the sprint
  and to the industry tests; the full suite runs nightly for everyone.
- Ready to ship at the end of every sprint (committed, `manage.py check`
  clean, its tests green); shipped by the release train at the big
  milestones of spec chapter 6.
- Post-mortems per the repo's standing rule when something goes wrong.

## Kickoff

| Step | What | Status |
|---|---|---|
| 1 | Interview | done 2026-12-08 |
| 2 | Thin intro spec | done 2026-12-09 |
| 3 | Data model, Avi approves | done 2026-12-09 |
| 4 | Full spec, high-level chapters | done, closed 2026-12-10 |
| 4b | Design directions, Avi chooses | sprint IN-1.4 |
| 5 | Backlog and sprints | running |

## Epic IN-1: Infrastructure and the harvest machine

| Sprint | What | Status |
|---|---|---|
| IN-1.1 | **Token measurement, proven.** Read Claude Code's own session records on this PC, count tokens per hour, per window (night 23:00 to 09:00, day) and per week, split the harvester's from everything else, without counting a message twice | done 2026-12-10: proven on the PC's real records (7 days read, every message once) |
| IN-1.2 | **The app's skeleton.** Django app `industry` at `/industry/`; `Member`, `AccessRequest`, `DomainScope`; the approval door (one request page for everyone not approved, admin approves); agent token for the PC; the DRF API frame; a plain placeholder look until R1 | done 2026-12-10 |
| IN-1.3 | **Evidence and taxonomy.** `Source`, `MetricKind`, `Finding`, `ResearchTask`, `ResearchBatch`, `ChangeLog`; `Profession`, `Level`, `Region`, `StudyField`, `Skill`, `ProfessionSkill`, `EconomyNode`, `PopulationGroup`; full CRUD API | done 2026-12-10: findings never edited once accepted, one preferred per subject, domain experts judge inside their scope |
| IN-1.4 | **Design directions (the stop).** Two or three look-and-feel directions for the harvest dashboard and the profession page, sent to Avi; he chooses. Backend sprints continue meanwhile | |
| IN-1.5 | **Wave 0, the catalogues.** One-time imports of ISCO-08, ISIC Rev. 4, the bureau's districts, the study fields, levels, metric kinds, population groups; seeded twice without touching anything the second time | done 2026-12-10: 619 ISCO groups and 766 ISIC rows from the ILO and UN files; runs on every deploy, creates only what is missing; Hebrew names left to the harvest |
| IN-1.6 | **The landing gate.** Batch format, automatic checks, landing that accepts, undo by batch, every write in the ChangeLog | done 2026-12-10: `POST /industry/api/land/`, row checks (metric, unit, year, source and page, subject, duplicate, outlier), second reading below 90% sends the batch back, not-found kept, exact undo |
| IN-1.7 | **Harvest tracking models.** `Wave`, `Cell` and its generation, `Feed`, `HarvestRun`, `HarvestBudget`, `Heartbeat`, `UsageSample`, `WaveSnapshot`, `ReviewItem`; API for the PC | done 2026-12-10: cells from waves, states from findings (confirmed, one source, judgement, disputed, not found), a wave closes itself and starts the next, next cells, heartbeat with token samples, budget with pause |
| IN-1.8 | **The token supervisor and the harvester loop on the PC.** The supervisor decides each task from the measured use and the budget; headless agent runs with time and turn limits; heartbeat and usage samples to the site; pause and resume; the scheduled task | done 2026-12-10: supervisor rules (usage limit, pause, agents per window, Avi first by day, hourly gate, window and weekly caps, the estimate must fit), headless agent with time and turn limits and the prompt on stdin, claim and finish on the site, three failures park a task in the review queue, a usage limit frees the cells and stops until reset, one tick end to end, STOP file; install.ps1 written, run at milestone 1 |
| IN-1.9 | **Demand, supply, AI, eligibility and gap.** The models of data model sections 4 to 7 and 14, and the computation run with flags; one expected number with its assumption | done 2026-12-10: every input rests on a finding or a judgement with its assumption; the machine activates a draft model when its checks pass and writes why when not; demand from drivers (monthly average and peak), mix, span of control, published findings, the AI effect kept beside the number before it; supply carried forward with flows, mapped graduates after the lag, the eligible share per population group; gaps per sector and national at the lowest profession with both sides, with coverage; scenarios override only their own numbers; 11 of the 13 flag kinds; `POST /industry/api/compute/`; results read only. Left for when their data lands (IN-1.11): `market_contradicts` (needs vacancies and wages) and `regional_mobility` (needs regional stocks) |
| IN-1.10 | **The harvest dashboard** in the chosen style | done 2026-12-10: Avi chose B, the atlas. `/industry/harvest/` (admin): the coverage map of both trees (click opens a branch's cells), now and window, the 24-hour token dial and 28 days, the survey route, waves with exit line and forecast, quality, budget settings and pause, the run log. The whole app's base is now the atlas |
| IN-1.13 | **Hebrew names for the trees:** ISCO-08 groups from the CBS occupation classification 2011, ISIC sections from the CBS industry classification 2011, each with its source | blocked 2026-12-10: cbs.gov.il refuses automated fetches from this PC (pages and doclib files); needs the file by another route (Avi from a browser, or a mirror) |
| IN-1.14 | **No model on the site** (Avi, 2026-12-10): classifying findings and drafting AI effects become task kinds the PC's Claude Code takes from the queue, inside the token supervisor | done 2026-12-10: a standing wave (order 90, never closes, its cells first) whose subjects are the professions with high AI exposure; the agent answers metric `ai_effect` (percent of demand, mode) from research or as a judgement with its assumption; landing creates the AiEffect from the accepted finding, undo removes it; a test fails if industry code ever calls a model |
| IN-1.11 | **Wave 1 runs:** the whole economy, shallow (labour force survey, vacancies and wages, AI exposure) | prepared 2026-12-10: the plan of spec 3.4 is seeded on deploy (wave 1 running: 130 ISCO minor groups x 5 metrics = 650 cells; wave 2 civil engineering 421/422/429; wave 3 graduates by field), keyed by order so edits in the app stay. Runs from milestone 1: deploy, `INDUSTRY_AGENT_TOKEN` on Render, `install.ps1` on the PC |
| IN-1.12 | **Wave 2 runs:** transport infrastructure, the first sector gap against KPMG's | |

## Later epics (spec chapter 5)

| Epic | What | Priority |
|---|---|---|
| IN-2 | Economy map | IN-2.1 done 2026-12-10: `/industry/economy/` and a page per node: children as atlas parcels (sized by people, green by what is known), demand rolled up per year, the professions it needs, its demand models, its findings with sources; next IN-2.2: depth below ISIC (programs, projects) as the harvest adds them |
| IN-3 | Profession page | IN-3.1 done 2026-12-10: `/industry/professions/` and a page per profession: demand, supply and gap for 2025 to 2040 (chart and figures), AI exposure and effects, who needs it by sector, what trains for it, skills, open flags, the newest finding per metric with its source (a private source is the admin's only); next IN-3.2: by level and region, the chain of evidence under every number |
| IN-4 | Gap map | IN-4.1 done 2026-12-10: `/industry/gaps/` for members: totals, the 25 largest shortages and surpluses as diverging bars, and a ranked table with each gap's trend, drivers (demand growth, retirement, AI), coverage and flags, and the fields that train for it; by year, scope (national or a sector) and scenario (a private one only for the admin); IN-4.2 done 2026-12-10: the home is the atlas cover sheet (the survey's state, the professions map, a card per section with live numbers); next IN-4.3: by level and region |
| IN-5 | Institution view | IN-5.1 done 2026-12-10: `/industry/institutions/` (by kind, programs and graduates) and a page per institution: its programs by field with graduates, where its graduates go through the field-to-occupation matrix with the gap in each, the shortages its fields feed, the AI skill levels its graduates will need, its region's shortages; honest emptiness until the matrix and the counts land; next IN-5.2: where it is strong against the national share, and a PDF |
| IN-6 | Training program management | IN-6.1 done 2026-12-10: `/industry/programs/`: a recommendation per national shortage in 2035, computed without a model (people a year from the gap and the cohorts that can still arrive, the field that feeds the profession most, the institutions teaching it), with its arithmetic in words; the admin takes one into a managed program (target, years, owner, status, institution and Academia360 program) or dismisses it, and a rerun keeps the decision; the national picture marks each gap nobody, partly or covered by active programs; each program shows its graduates from Academia360 against its target; IN-6.2 done 2026-12-10: an active program's cohorts (from its first intake, a three-year degree and the lag, until its last intake) lower the gap the gap map shows ("with the programs", also in the Excel file), and the profession and institution pages list the programs against them; computed live from the programs, so a new program shows at once without a rerun; IN-6.3 done 2026-12-10: each program's standing from its Academia360 graduates (waiting for a count, on track, or behind when the newest counted year is under 80% of the target) on the programs list and the program page; next IN-6.4: the institution's own people (a domain expert) propose programs, the admin agrees |
| IN-7 | AI dashboard | IN-7.1 done 2026-12-10: `/industry/ai/` for members: every profession by exposure and size, coloured by its AI effect (hollow where none yet), the high-exposure threshold, who shrinks and grows because of AI in the latest computation, people per AI skill level, and the highly exposed professions with no effect yet (the standing wave fills them); next IN-7.2: by level and sector, skill gaps as training numbers |
| IN-8 | Asking the data | IN-8.1 done 2026-12-10: `/industry/questions/`: a member asks; the question waits (Question model); the PC's harvester takes it first, with a context the site builds without a model (the question's words matched to both trees, Hebrew prefixes too, and what the app knows about each match as that member may see it); Claude Code answers from that context only, with sources, sureness and refs; the asker gets a mail; an uncovered question becomes a research task; three failed tries close it |
| IN-9 | Publishable outputs | IN-9.1 done 2026-12-10: Excel downloads of the gap map, the AI dashboard and every profession page (CSV with a byte-order mark, so no new library), each with its date, scenario and sources at the top and the page's filters; a private source stays the admin's; IN-9.2 done 2026-12-10: every profession as an A4 PDF in the atlas colours (the year's numbers, demand and supply as a chart and a table, AI exposure and effects, the evidence with its sources, the study fields, open doubts), from the same data as the page so a private source stays the admin's; IN-9.3 done 2026-12-10: the same paper for a sector (its total, its largest shortages and surpluses from the gap map scoped to it, its largest professions, its sub-sectors, its own evidence); next IN-9.4: a page that bundles several reports for a meeting |
| IN-10 | Changes over time | second |
| IN-11 | The link with Academia360 | IN-11.1 done 2026-12-10 (pulled ahead for IN-5): the PC reads Academia360's public API once a day and posts it; institutions, program-to-field mappings and graduates land as findings from an `academia360` source; field-level mappings now feed supply through the matrix; next IN-11.2: send the gaps back for Academia360's pages |
| IN-12 to IN-14 | Scenarios side by side, what-if, plan builder | later |
