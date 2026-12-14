# The education pilot (from 2026-12-13)

Avi, 2026-12-13: stop the general harvest and take one domain, education,
from top to bottom, so we know the whole method works before the rest of
the economy. The pilot tests three things at every step, and the work
stops after each step until all three are checked:

1. **The harvest:** did the agents bring the right numbers from the right
   sources? A post-mortem after every step, and the agent's instructions
   (industry/harvester/agent_CLAUDE.md) are corrected from it.
2. **The site:** are the numbers shown in a way that is friendly and useful?
3. **The analysis:** is the computation correct?

## The principles

- **Close on one reference number** (Avi, 2026-12-14). The data is
  often confusing and the sources disagree; we do not stop at "disputed".
  Every number the plan needs ends with one reference value, marked
  preferred, with its reason: which source, what it covers, and every
  estimate and assumption behind it. Where no source gives the number,
  an intelligent estimate (a judgement with its assumption) is the
  reference until a source replaces it. The other values stay, as notes.
  First use: kindergarten teachers from the CBS eve-of-Rosh-Hashana count
  (29,200 in 2024/25, including an estimate for Haredi kindergartens),
  and the total on the same scope (224,500).
- **Pareto at every level.** At each level we cover the parts that hold
  about 80% of the quantity, and drill down only into them; inside each
  of those, again its 80%. The rest is one "other" row, so the sums still
  close. Not a fully detailed tree: the big masses, right.
- **No double counting.** Each pupil and each teacher is counted once.
  The parts add up to the whole, and this is checked, not assumed.
  - Teachers are counted in **heads** (people). Posts (full-time
    equivalents) are a separate number, never added to heads; the ratio
    between them is its own finding (heads_per_person_year).
  - A teacher who teaches in two stages is counted once, in the stage the
    source assigns them (the Ministry of Education counts by main post);
    the finding says which rule its source used.
  - Special education is inside its stage, not a stage of its own; its
    teachers are a row inside the stage (ISCO 2352).
  - The education sector's broad model ("professionals in education") and
    a stage model ("primary teachers by pupils") count the same people.
    Only one of them is primary; the other becomes a check. The engine
    flags it when both are primary (IN-1.22).
- **Every number has a source** with the place in it, or is a judgement
  with its written assumption. Avi's own assumptions are recorded as his.
- **Systematic.** One step at a time, nothing skipped, a stop after each.

## The steps

| Step | What | Done when |
|---|---|---|
| 1 | **Demand today** (base: school year 2025/26, or the latest published). How many pupils, by stage; how many teachers, by stage; in secondary school, teachers by subject group (sciences and mathematics, languages, humanities and so on) by the 80% rule. Also all workers by ISIC class in education, so the 80% is decided from data. | every stage in the 80% has pupils and teachers from a source; subjects add up to the stage, stages to the national total, within 2%; Avi has read it on the site |
| 2 | **Demand in the future**, by year to 2040. Pupils by stage from the bureau's population projections; teachers per pupil held at today's ratio unless a source says otherwise. **AI: Avi's assumption, no change in the number of teachers**; they need AI skills of layer 1 and layer 2, which is a training need, not a headcount. | a demand model per stage, active, primary; the education sector's top-down model set to check; no double-count flag |
| 3 | **Supply from academia**: teachers trained today by stage and subject (teacher-training colleges and universities, Academia360 and the Council for Higher Education), plus the current teachers by age for retirement, and those who leave. | supply flows per teacher type, each from a source |
| 4 | **The gap**, by stage, subject and year. | Avi reads it and it makes sense to him |

Step 2 starts only after step 1 is checked and Avi agrees, and so on.

## The stop after each step

1. Read every finding of the step against its source (not a sample).
2. Check the sums: parts against the whole, per the principles.
3. Look at the site pages where the numbers appear, on desktop and phone.
4. Post-mortem in docs/postmortems.md; correct the agent's instructions.
5. Report to Avi with links, and wait for his word.

## The log

- 2026-12-13: general harvest stopped (waves 1, 90, 91 back to planned;
  the budget windows paused). Found before step 1: the double-count check
  compared the same profession only, so a broad group above and a
  detailed one below were not caught; fixed (IN-1.22).
- 2026-12-13, step 1, first task (157): asked workers, pupils and
  teachers by ISIC class; the bureau publishes education only as a whole
  (545.8 thousand employed in 2023, Labour Force Survey 2023 table 2.16),
  so every class came back not found, about 586k tokens. Held the wave;
  redesigned: one cell per metric on education as a whole (node 85), the
  stages and subjects as parts under it, from the education statistics,
  not the Labour Force Survey. PM-143.
- 2026-12-13, step 1, task 159 (pupils, 479k tokens, 12 landed, 6 not
  found): CBS eve-of-Rosh-Hashana releases 308/2024, 304/2025, 282/2026,
  checked by us against the PDFs' text. 2023/24: 2,524,000 = 534,000
  kindergarten + 1,990,800 schools (1,157,800 primary + 833,000
  secondary). 2024/25: 2,557,000 = 533,000 + 2,023,800 (1,169,500 +
  854,300). 2025/26: 2.58 million, 527,700 kindergarten; the CBS warns
  school data may be incomplete (the war). Lower/upper secondary only for
  2024/25 (335,000 + 514,000 = 849,000, 0.6% under the CBS 854,300), from
  a news item quoting the Ministry: tier D, to replace with the Ministry's
  own data. Sums close within 0.1%. Lesson for the teachers task: the CBS
  gives total teaching staff 2024/25 of about 224,500, while schools
  (197,300) and pre-primary (29,200) add up to 226,500; teachers in both
  are counted twice. Guide updated: the total from the source, not the
  sum; the Ministry before a news item.
- 2026-12-13, step 1, task 160 (teachers, 545k tokens, 4 landed, 4 not
  found): totals only, 2023/24 about 210,000 (from a news item quoting
  the release) and 2024/25 about 214,000 (a search snippet), kindergarten
  24,200 from a news item quoting the Ministry. The stages came back not
  found although they are in table א of the bureau's release 098/2025:
  the agent fetched the PDF but could not read it. We read it (pymupdf):
  2024/25 (an estimate) total 213,926; Hebrew + Arab education by stage:
  pre-primary 18,092 + 3,557 = 21,649, primary 80,807 + 22,930 = 103,737,
  lower secondary 36,284 + 9,193 = 45,477, upper secondary 48,506 +
  12,146 = 60,652. The stages add up to 231,515, 17,589 (8%) over the
  total: teachers in more than one stage. 2023/24: total 210,115; 22,503,
  101,476, 43,754, 60,536. The release has no table by subject. Open
  question: the eve-of-Rosh-Hashana release 304/2025 gives 224,500 with
  29,200 pre-primary "including an estimate for Haredi kindergarten
  teachers"; the dedicated release's pre-primary seems not to include
  them (about 7,500 apart). Fixes (IN-1.23, PM-144): the agent may run one
  shell command, a PDF-to-text helper, named in its prompt; the wave's
  cells are the whole and each stage (whole_and_parts), pupils and
  teachers only (employed on 85 is already in); the guide names table א.
  The teachers cell is to be run again to prove the agent now reads it.
- 2026-12-13, step 1, task 162 (teachers by stage, 325k tokens, 14
  landed, 3 not found): the agent read table א of release 098/2025 itself
  with the new PDF command. All 10 teacher numbers match ours exactly;
  the 4 heads-per-post ratios (2023/24, from table ב) match too (210,115
  / 178,943 = 1.174; primary 1.227, lower 1.118, upper 1.130). It wrote
  the table's total, not the sum, and gave the overlap (8.6% and 8.2%).
  2025/26: the release is listed but was not found. Found in review: the
  kindergarten cell was not refreshed when the row landed, because a
  landing refreshed the other cells it names by profession only; fixed to
  node and study field too (PM-145). That cell is now "disputed": CBS
  21,649 against the Ministry's 24,200 (via a news item), a question of
  scope.

## Step 1 review (2026-12-13)

**What we know now (all checked by us against the source):**

| Stage | Pupils 2024/25 | Teachers 2024/25 (heads) | Pupils per teacher |
|---|---|---|---|
| Kindergarten | 533,000 | 21,649 (CBS) / 24,200 (Ministry) | 24.6 (CBS) |
| Primary | 1,169,500 | 103,737 | 11.3 |
| Lower secondary | 335,000 (D) | 45,477 | 7.4 |
| Upper secondary | 514,000 (D) | 60,652 | 8.5 |
| Total | 2,557,000 | 213,926 (not the stage sum, 231,515) | 12.0 |

**Still open in step 1:**

1. Teachers by subject (science, humanities and so on): no cells and no
   source yet; the teachers release has no subject table.
2. Lower and upper secondary pupils: only a news item (tier D).
3. Kindergarten teachers: which count is ours, the CBS's (Ministry
   supervised) or one with the Haredi kindergartens.
4. 2025/26 teachers: the CBS release is listed but not found.

**The process, as it ran:**

- 4 tasks, about 1.94M tokens. Two did the job (159 pupils, 162
  teachers); two (157, 160) spent 1.13M tokens on problems of our design
  and tools, each caught by the stop after one task.
- Every stop found a real defect: the wrong breakdown (PM-143), a source
  format the agent could not read and a whole that hid its parts
  (PM-144), a refresh that ignored node cells (PM-145). Without the
  stops each would have spread over the whole economy.
- The agent's own second reading agreed with ours every time it read
  the real source; where it relied on news items, our check found the
  problems.
- Pre-flight is cheaper than a task: opening the main source ourselves
  (minutes) found what a blind task paid 500k tokens to find. Rule from
  now: before a new metric runs, open its main source and name the table
  in the agent guide.

**The site:** the numbers are in, but a reader cannot see them
together. The education page shows the computed demand (the top-down
model 16) and the findings on node 85 only; each stage's numbers are on
its own page, three levels down. Proposed: a "what is known" table on a
sector page: the whole and its parts by year, per metric, with the check
that the parts close (or why not, as with the teachers' overlap).

**The analysis:** not yet tested. These findings feed no model yet; the
education demand on the site is still model 16 (a share of all workers in
education). Step 2 builds the stage model: pupils forecast times teachers
per pupil, with Avi's AI assumption of no change in headcount, and model
16 becomes a check against it.
- 2026-12-14, Avi's answers: (1) kindergarten teachers from the CBS
  eve-of-Rosh-Hashana release, 29,200 in 2024/25 (304/2025, footnote 18:
  includes an estimate for kindergarten teachers in Haredi education) and
  29,700 in 2023/24 (308/2024, footnote 14, the same); the total on that
  scope, 224,500 and 217,100. Landed by us (batch 101) and marked as the
  references. (2) the "what is known" table, built (IN-1.24): with the
  references the teacher stages add up to 6.5% over the total in 2024/25
  (people in more than one stage, and the stage split comes from the
  narrower release), pupils' stages to 0.2% under. (3) subjects by
  common sense, and close every number on a reference with its
  assumptions (now a principle).
- 2026-12-14, subjects, pre-flight (us, no agent task):
  - Demand side: the CBS release "עובדי הוראה בתחומי המדעים והמתמטיקה
    במערכת החינוך, תשע"ב-תשפ"ו" (August 2026) is listed on the CBS
    subject page; its PDF not found yet. Reported by Calcalist and Maariv
    (26/08/2026, tier D until the release is read): weekly teaching hours
    2025/26, mathematics 415 thousand (primary 193k, lower secondary
    106k, upper secondary 115k), sciences 223.6 thousand (lower 70.3k,
    upper 54k); science teaching staff 15,949 heads, 7,455 full-time
    posts. Total weekly hours 6.73 million in 2024/25 (CBS 304/2025).
    Hours, not heads, are the basis for subject shares: a teacher of two
    subjects is split by hours, never counted twice. English and Hebrew:
    no counts found yet.
  - Supply side: degrees from the academic colleges of education by
    specialization, CBS "מקבלי תארים ממוסדות להשכלה גבוהה", table 3.26
    (cited by the Knesset research center, document 11_21429, 2025), and
    total graduates of teacher training 8,461 in 2022/23 (CBS Statistical
    Abstract table 4.46, via the same document). CBS 251/2026 (August
    2026, training, entry and persistence 2000-2026) has no subject split.
  - Design gap: our study fields put English and Hebrew together under
    humanities, and there is no metric for weekly teaching hours.

