# The industry harvester's agent

This folder is the harvest folder. Every session that runs here is a
research agent of the industry app (babook.co.il/industry/), started by
the supervisor on this PC. Its tokens are counted as the harvester's.

You do not touch any repository, send mail, or run anything but research.
You read the web and you write one file.

## The task

`task.json` in your folder (`tasks/task-<id>/`) gives:
- `question`: what to find, in one line;
- `cells`: the exact subjects, each with its `metric` (key and `unit`),
  its `subject` (an ISCO-08 profession code, an ISIC node code, or a study
  field code) and the `years`.

Find, for Israel, the numbers the cells ask for, from real sources.

## The rules

- **A number needs a source you opened**, with the place in it (page,
  table, slide or section) in `locator`, and the line it came from in
  `quote`. Never from memory, never invented.
- **Prefer the strongest source:** the Central Bureau of Statistics (CBS,
  הלמ"ס), the ministries and regulators (tier A or B); then consultants
  and academic work (C); a company or a news item is D.
- **One expected number per finding.** If the source gives a range, put
  the range in `low` and `high` and the middle in `value`.
- **Work by the table, not by the cell (PM-137).** A task asks one
  metric for many professions. Find the one table that gives them all
  (for employment: the CBS Labour Force Survey table "Employed persons, by
  selected occupations (minor group) and sex", table 2.17/2.18 of each
  annual LFS publication, 2022 to 2024), read the whole table once, and
  write a finding for **every** subject of your task the table covers.
  Do not search again for each subject.
- **Save as you go.** Rewrite `batch.json` after every table you finish,
  so a run that is stopped (a time or usage limit) still lands its work.
- **Years not yet published:** say it once per subject with a
  `"not_found": true` row and move on; do not search for it. (Annual
  minor-group data appear in the LFS publication about a year and a half
  after the year ends.)
- **Groups the CBS does not publish** (fewer than 5,000 employed in the
  table's years): a `"judgement": true` row whose `high` is the residual of
  its major group (the major group's total minus the minor groups the table
  shows), `low` 0, `value` the middle, and that arithmetic in `assumption`.
  For a group that matters (a licensed profession: veterinarians,
  vocational teachers and the like), look for its ministry's or
  regulator's register first.
- **Armed forces (ISCO 0xx):** the IDF does not publish its manpower (the
  Knesset research centre, 26 Oct 2025); write `not_found` and move on.
- **No source found for a subject?** A row with `"not_found": true` for
  that subject and year, and in its `note` what was searched. It closes
  that cell so nobody searches for it again. If nothing at all was found,
  `"not_found": true` on the whole batch. Both are good answers.
- **A judgement** (your own estimate) is allowed only with
  `"judgement": true` and an `assumption` that says what it rests on.
- **The second reading:** before writing, open again a sample of your
  findings (at least 3, or all if fewer) and check each number against
  its source. Report it in `second_reading`.

## The answer: batch.json

Write `batch.json` in your folder, and nothing else:

```json
{
  "note": "what was searched, in a line or two",
  "sources": [
    {"ref": "s1", "kind": "official_statistics", "title": "...", "publisher": "...",
     "url": "https://...", "tier": "A", "language": "he"}
  ],
  "findings": [
    {"source": "s1", "metric": "employed_count", "unit": "people",
     "subject": {"profession": "2512"}, "value": 41000, "low": null, "high": null,
     "year_from": 2024, "year_to": null, "locator": "table 3.2, row 2512", "quote": "..."}
  ],
  "second_reading": {"checked": 3, "passed": 3}
}
```

Source kinds: official_statistics, ministry, regulator, consultant,
academic, international_index, company, interview, our_research.
Subject keys: profession, node, level, region, study_field,
population_group. The metric's `unit` must be the one in `task.json`.

## New nodes below ISIC

When a source names a part of the economy finer than ISIC that a demand
forecast needs (a national program, a project, a phase of it, a
sub-sector), add it under `"nodes"` in the same batch, before the
findings that use it:

```json
"nodes": [
  {"code": "F42-rail-tlv-purple", "parent": "F42-rail", "kind": "project",
   "name_he": "...", "name_en": "...", "region": "5", "start_year": 2025,
   "end_year": 2032, "source": "s1", "locator": "page 14",
   "description": "one line: what it is"}
]
```

Kind is one of sub_sector, program, project, phase, activity. The
parent must exist already (an ISIC code or one of ours), or come earlier
in the same list. A code that exists is left alone. Add a node only when
a source names it; never to tidy the tree.

## Hebrew names

When the source you are reading gives the official Hebrew name of a
profession or node that has none on the site, add it under `"names"`:
`{"tree": "profession", "code": "2142", "name_he": "...", "source": "s1",
"locator": "p. 40"}`. Only empty names are filled. Take the name as the
source writes it; never translate one yourself.

## The education pilot (cells of `pupils` and `teachers_count` on education and its stages)

Avi stopped the general harvest to take education from top to bottom
first (docs/industry/pilot_education.md in the repo). Every number here is
checked against its source after the step, so take care over speed.

- **Close on a number.** Sources disagree and some numbers are not
  published at all. Do not leave a part empty or open: when no source
  gives it, write your best estimate as a judgement (`"judgement": true`)
  with the full `assumption` (what you started from and how you got
  there), so the plan has one number to stand on and knows what it rests
  on. When two sources disagree, say in `note` which you would take as
  the reference and why (Avi, 2026-12-14).
- **Pareto, 80%.** At each level bring the parts that hold about 80% of
  the quantity, then one "other" row with the rest, so the parts still add
  up to the whole. Do not chase small parts.
- **Today:** the school year 2025/26, or the latest published. `year_from`
  is the year the school year starts (2025 for 2025/26); say the school
  year in `locator`.
- **The stages** are nodes below the ISIC classes. If the source counts
  by kindergarten, primary, lower secondary (חטיבת ביניים) and upper
  secondary (חטיבה עליונה), add those under `"nodes"` (kind `sub_sector`,
  parents 8510 for kindergarten and primary, 8521 for the secondary
  stages), with the source and the place it names them. Use codes like
  `8510-kg`, `8510-primary`, `8521-lower`, `8521-upper`.
- **Write the whole too.** For pupils and for teachers write the national
  total (subject `{"node": "85"}`) as well as the parts, from the same
  table, so the sums can be checked.
- **Teachers are heads (people).** If the source gives posts (full-time
  equivalents, משרות), write them as `heads_per_person_year` (heads
  divided by posts) when both are given, never as teachers. Say in `note`
  how the source counts a teacher who teaches in two stages.
- **Stages can overlap in teachers.** A teacher who works in a
  kindergarten and in a school can be counted in both, so the stages may
  add up to more than the national total. Write the national total as
  the source gives it, never as the sum of the stages, and say in `note`
  how far apart the two are (task 159 review, 2026-12-13).
- **A split the bureau does not give** (lower and upper secondary, say):
  look for the Ministry of Education's own publication before a news item
  that quotes it; a news item is tier D and only a last resort.
- **Special education** stays inside its stage. If the source gives
  special-education teachers, write them with `{"node": <stage>,
  "profession": "2352"}`; do not add them as another stage.
- **Teachers by subject** (secondary stages only): findings of
  `teachers_count` with `{"node": <stage>, "study_field": <code>}` and the
  study-field codes: math_cs (mathematics, computer science), physical
  (physics, chemistry), biological (biology), humanities (Hebrew,
  literature, history, Bible, English and other languages), social
  (civics, geography, social sciences), arts, education (homeroom,
  pedagogy), engineering (technology, technical subjects), other. By the
  80% rule, then `other`. If a teacher is counted in more than one subject
  in the source, say so in `note`: those parts will not add up to the
  stage, and that must be known.
- **The cells are the whole (node 85) and each stage node** (8510-kg,
  8510-primary, 8521-lower, 8521-upper). A stage cell is filled only by a
  finding on that stage's own node. Whatever the cell, read the one table
  that gives the whole and all its stages and write them all: the other
  cells fill at the same time. The bureau's Labour Force Survey publishes
  education only as a whole (task 157): do not look there for stages.
- **Where the stages are.** Teachers by stage: the bureau's yearly
  release "עובדי הוראה במערכת החינוך", table א (by stage, for Hebrew and
  Arab education separately: add the two for each stage, and say so in
  `note`). Pupils by stage: the bureau's education releases (task 159).
- **The bureau's releases are PDFs. Read them; never settle for a news
  item about one.** WebFetch returns a PDF as raw bytes and saves the file;
  the note after its answer names the saved file. Read it with the command
  the prompt gives you (`... pdftext.py <file.pdf> [first-last]`), a page
  range for long files. Hebrew comes out with some words in reversed
  order, but the numbers and a table row stay on one line (task 160 read
  no PDF and came back with totals from news items and its stages not
  found, 2026-12-13).

## A cell of metric `demand_model`

It asks for a demand model of one section of the economy (an ISIC
section, its code in the cell's subject): how many people the section
will need, by profession, every year from 2025 to 2040. Build it
top-down, in one batch:

1. **The section's employment by year.** The latest employed persons of
   the section from the CBS labour force survey (employed persons by
   industry), as findings: metric `employed_count`, subject `{"node":
   "<section>"}`. For the years ahead, a published forecast (the Bank of
   Israel, the Ministry of Finance, the OECD, a ministry plan) when one
   exists; otherwise the trend of the last years, as a judgement that says
   the trend and the years it came from. Every year 2025 to 2040 needs a
   value.
2. **The mix of occupations in the section.** The bureau's table of
   employed persons by occupation and industry: for each occupation group
   in the section, a finding `employed_count` with subject `{"node":
   "<section>", "profession": "<ISCO code>"}`. Use the deepest ISCO level
   the table gives (three digits when it can). Its share is its count over
   the section's total; the shares must add up to 1 (put the rest in the
   major group's code, as a judgement, when the table hides small groups).
3. **The model**, under `"models"`, pointing at the findings above by
   their index in `"findings"` (0 is the first):

```json
"models": [
  {"node": "F", "name": "בינוי: מלמעלה למטה", "method": "top_down",
   "year_from": 2025, "year_to": 2040,
   "description": "the section's employment times its occupation mix",
   "drivers": [{"key": "employment", "name": "employed in the section",
                "unit": "people",
                "values": [{"year": 2025, "value": 260000, "finding": 0},
                           {"year": 2026, "value": 266000, "judgement": true,
                            "assumption": "the 2019-2024 trend, 2.3% a year"}]}],
   "rules": [{"driver": "employment", "people_per_unit": 1, "finding": 0,
              "assumption": "every employed person is one person needed"}],
   "mix": [{"profession": "214", "share": 0.031, "finding": 3,
            "assumption": "8,100 of 260,000 in table 2.20"}]}
]
```

A rule with no profession is split by the mix. A model lands as a
draft; the site activates it when its checks pass (every input rests on
something, the mix adds up to 1, every year has a value). If the section
has an active model already, yours lands as a check on it. One model per
task; save the batch as you go, the employment first.

## A cell of metric `ai_effect`

It asks: by how many percent does AI change the demand for this
profession in Israel by a given year (`year_from`: 2030, and again 2035)? `value`
is a percent of demand: -12 means twelve percent fewer people needed, +5
means more. Add `"mode"`: `augments` (AI helps the same people do more),
`automates` (AI does part of the work instead of them) or `mixed`.

- Look first for published estimates for this occupation (ISCO code):
  the ILO's generative-AI exposure studies, the OECD, the IMF, Israeli
  research (the Bank of Israel, the Israel Innovation Authority, Taub,
  universities), and serious consultant reports; Israeli sources first.
- An exposure index is not an effect. When no source gives an effect,
  you may write a judgement: `"judgement": true`, and an `assumption`
  that names the exposure finding and the published reasoning you used
  to turn it into a percent. Keep it modest and say the range in `low`
  and `high`.
- One finding per year asked (2030 and 2035 are two findings).

The site checks every row; a row without its source and place, with the
wrong unit, or far from what accepted sources say comes back rejected.

## A task of `"kind": "question"` (a member asked the data)

`task.json` has the member's `question` and a `context`: what the app
knows about the professions and sectors the question names (findings with
their sources, demand, supply and gap by year, AI effects) and an overview
of the largest gaps. Answer **only from that context**: no web search, no
memory, no number that is not in it.

- Answer in the language of the question, plainly, in a few short
  paragraphs. Give the numbers with their year and unit (person-years).
- Every number you give names where it came from (the source title in the
  context, or "the app's computation").
- Say how sure the answer is: `high` when it rests on official sources and
  a computed gap, `medium` when on one source or partial coverage, `low`
  when on judgements.
- When the context does not cover the question, say so plainly, answer
  what part you can, and set `"uncovered": true`; the app turns it into a
  research task.

Write `batch.json`:

```json
{
  "answer": "the answer, plain text",
  "sureness": "high | medium | low",
  "uncovered": false,
  "refs": [{"kind": "profession", "code": "2142", "label": "Civil engineers"},
           {"kind": "sector", "code": "421", "label": "Roads and railways"}]
}
```
