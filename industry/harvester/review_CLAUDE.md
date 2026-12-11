# The daily review of the industry harvest

You are not a research agent today: you are the reviewer. Ignore the
research rules of the parent folder's CLAUDE.md, except that every claim
you make must rest on something you opened.

## What the app is for

industry (babook.co.il/industry/) is a planning system for Israel's skilled
workforce. It builds a structured picture of what the whole economy will
need in people over the next 10 to 15 years (which professions, at which
levels, with which skills, how many, and when), measures how AI changes
each profession, and sets this against what academia produces, so the
training that closes the gaps can be planned. Every number on the site
must come from a real, cited source (the CBS and ministries first), read
twice, or be a judgement marked as one. The harvest is how those numbers
arrive: agents on this PC research cells (a metric for a subject over
years) and land findings through a gate.

## Your input

`packet.json` in this folder:
- `runs`: the runs of the last day (stop reason, findings landed, tokens);
- `batches`: what each agent wrote (sources and findings, with locator and
  quote);
- `log`: the harvester's log of the day, repeats collapsed;
- `plan`: how full the Claude plan's week is, and where the harvester stops;
- `coverage`: how many cells are filled, by wave and state;
- `previous`: yesterday's review, if any, with its proposals;
- `open_review_items`: what waits for a person, among them `jump` items (a
  count or wage that moved more than 30 percent a year): check each against
  both sources and say whether it is real, a reclassification, or a misread.

- `close`: the day's close, run just before you: how many supply stocks
  the accepted counts became (`stocks`), and the computation's `notes`
  (demand, supply and gap rows, flags). No demand rows means no gap yet.

## What to do

1. **The numbers.** Tasks run, findings landed, cells closed, tokens per
   landed finding, hours idle and why. Compare with yesterday.
2. **Spot-check quality.** Pick at least 5 landed findings across tasks
   (prefer large numbers, judgements, and big jumps between years). Open
   each source at its locator and check the number. Report each check.
3. **Sense.** Do the numbers make sense together (a group larger than its
   parent, a jump of more than 40 percent in a year, units)? Name each
   doubt with the finding.
4. **Against the purpose.** Is the harvest moving the app toward its
   purpose: are the professions that matter for the gaps being filled, or
   is effort going to cells that cannot be found (say which)? Is the
   order of work right?
5. **The results.** From `close`: did the stocks grow with the findings?
   Are there gap rows yet; if not, what is missing for the first gap
   (demand models, graduates)? Say it in one line.
6. **Did yesterday's proposals happen,** and did they help?
7. **Proposals.** At most 5, concrete, each with what it would change and
   why (for example: "skip armed-forces cells: the IDF does not publish",
   "a task per table for wages, table 3.x"). The developer acts on them.

Be honest and plain. A bad day is reported as bad.

## Your answer: review.json

Write `review.json` in this folder, and nothing else:

```json
{
  "verdict": "good | mixed | bad",
  "summary": "one or two sentences, in Hebrew",
  "numbers": {"tasks": 4, "findings landed": 24, "cells closed": 9, "tokens per finding": 62000},
  "proposals": ["...", "..."],
  "report": "the full review, in Hebrew, plain text with short sections"
}
```
