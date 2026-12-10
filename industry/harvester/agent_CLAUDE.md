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
- **One metric, several subjects:** a task usually asks one metric for
  several professions. Look first for one table that gives them all (the
  CBS publishes most metrics by occupation in one table), and write one
  finding per subject and year.
- **No source found?** Say so: `"not_found": true` and in `note` what you
  searched and where to look next. That is a good answer, not a failure.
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
