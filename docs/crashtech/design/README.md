# CrashTech design

## Round 1 (2026-12-13): three directions, Avi chooses

CrashTech went live (C.1 to C.6.5) without a design round; the dark navy
look in `crashtech.css` was never chosen. This round fixes that before the
Technion 2027 event. The same three screens in three directions that differ
in idea, not only in colour:

1. the public event page (desktop), what a student sees when the event is
   announced;
2. a team's phone during the 24 hours (spec Rule 11.2: one primary action,
   the clock, the next step);
3. the live standings on the hall's big screen, with one measured
   challenge's bar and podium (data model §10.1).

- **A, the bench** ([A_bench.html](round1/A_bench.html)): the event as a
  lab instrument. Graphite panel, amber readouts, the bar as a threshold
  line on a scope. Closest to what is live.
- **B, race control** ([B_race.html](round1/B_race.html)): the event as a
  race. Black and signal yellow, condensed type, a timing tower, the bar as
  the cut line, purple for the fastest.
- **C, the datasheet** ([C_datasheet.html](round1/C_datasheet.html)): the
  event as a component datasheet. Warm white paper, black ink, one red,
  title blocks, numbered tables and figures.

All data is sample (`round1/sample.js`); the challenge names are invented,
because the real 2027 challenges are sealed (Rule 7.8).

Decision (Avi, 2026-12-14): **B, race control.** Its rules (palette,
type, grid, components) are written in
[spec.md section 11.9](../spec.md) (2026-12-21).
