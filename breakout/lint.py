"""B.6.7: what the printed pages say that the model cannot see in the fields.

The model reads a station's fields; the teacher reads pages. In the first
real conversations (Avi, 2026-11-28 to 2026-12-03) the model "applied"
diagrams made of arrows and brackets that the right-to-left print mangles,
wrote the grid the group fills in as sentences, named stations "תחנה 1: ..."
so the page said it twice, and put its figures a page away from the words
they explain. Asked to review the products, it found none of this.

These checks find such things in the rows and say them as facts, in the
model's language, so an edit turn is told instead of guessing, a review
request ends with a proposal, and a build fixes them before it is saved
(ai.findings). They are deliberately narrow: each one is a thing we saw.
"""

import re

from . import text as text_tools

# Characters a person draws pictures with: box-drawing, arrows, long dashes.
DRAWN = re.compile(r"[─-╿←-⇿⟵-⟿―]|-->|<--|==>|<==|\+-{2,}")
# Brackets standing in for cells: [1] [0] | [1]
FRAMES = re.compile(r"\[[^\]\n]{1,14}\]\s*[|+]?\s*\[")
# Columns made of spaces.
ALIGNED = re.compile(r"\S {3,}\S")
# A grid written as sentences: "שורה 1: עמודה 1 = 1; עמודה 2 = 0; ..."
PROSE_GRID = re.compile(r"^\s*שור[הת]\s*(?:בדיקה|\d+)\s*:.*עמודה\s*\d+\s*=", re.M)

FAR = 14  # lines of text after which a figure at the page's end is away from its words


def drawn_lines(text):
    """The lines of a text that are a picture made of characters."""
    out = []
    for line in (text or "").splitlines():
        s = line.strip()
        if s and (DRAWN.search(s) or FRAMES.search(s) or ALIGNED.search(s)):
            out.append(s)
    return out


def _count(text):
    return sum(1 for line in (text or "").splitlines() if line.strip())


def station_facts(n, name, story, puzzle, explained, figures_n):
    """What is wrong on station n's page, as facts for the model; [] when nothing."""
    out = []
    where = f"Station {n}"
    if name and text_tools.station_name(name) != text_tools.tidy(name, one_line=True):
        out.append(f"{where}'s name starts with 'תחנה {n}:'. The page writes 'תחנה {n}:' itself, so it prints twice; name it without that.")
    for field, text in (("story_text", story), ("puzzle_text", puzzle), ("solution_explained", explained)):
        bad = drawn_lines(text)
        if bad:
            out.append(f"{where}'s {field} has {len(bad)} line(s) drawn with arrows, lines, brackets or columns of spaces, "
                       f"for example {bad[0][:70]!r}. The right-to-left print turns arrows around and the columns collapse. "
                       "Replace them: a picture is a figure, a sequence is words.")
    if len(PROSE_GRID.findall(puzzle or "")) >= 2:
        out.append(f"{where}'s puzzle_text writes a grid as sentences ('שורה 1: עמודה 1 = ...'). The group cannot work on sentences: "
                   "give that grid as an f_grid figure (an empty cell \"\" for what they fill in; fill_ones for bits) "
                   "and keep in the text only what to do with it.")
    lines = _count(story) + _count(puzzle)
    if figures_n and lines >= FAR and not (text_tools.has_anchor(story) or text_tools.has_anchor(puzzle)):
        out.append(f"{where}'s {figures_n} figure(s) print at the end of its page, after {lines} lines of text, away from the "
                   "words they explain. Put a line that is only [תרשים 1] (then [תרשים 2]) in puzzle_text where each belongs.")
    return out


def challenge_facts(exp):
    """Every station's facts, in station order."""
    out = []
    for s in exp.stations.prefetch_related("figures"):
        out += station_facts(s.order, s.name, s.story_text, s.puzzle_text, s.solution_explained, len(s.figures.all()))
    return out


def build_facts(stations):
    """The same checks on a build's JSON, before anything is saved."""
    out = []
    for i, s in enumerate(stations, start=1):
        figs = s.get("figures") if isinstance(s.get("figures"), list) else []
        out += station_facts(i, str(s.get("name") or ""), str(s.get("story_text") or ""), str(s.get("puzzle_text") or ""),
                             str(s.get("solution_explained") or ""), len(figs))
    return out


HEBREW = (
    ("prints twice", "שם תחנה התחיל ב\"תחנה\" והדף כבר כותב את זה"),
    ("drawn with arrows", "היו שורות מצוירות בחצים או בסוגריים, וההדפסה מעוותת אותן"),
    ("grid as sentences", "רשת נכתבה כמשפטים במקום כתרשים"),
    ("end of its page", "תרשים הודפס רחוק מהמילים שהוא מסביר"),
)


def hebrew(fact):
    """The one-line Hebrew of a page fact, or '' for a fact that is not one."""
    for key, line in HEBREW:
        if key in fact:
            return line
    return ""


REVIEW_WORDS = ("תעבור", "תעברו", "עבור על", "עברו על", "תבדוק", "תבדקו", "בדוק", "בדקו", "לבדוק", "שגיא", "טעו",
                "לא נכון", "לא מוסבר", "לא ברור", "review", "check", "wrong", "error", "mistake")


def wants_review(text):
    """True when the teacher asks for a check or says something is wrong
    without saying what: the turn then must end with a proposal."""
    t = (text or "").lower()
    return any(w in t for w in REVIEW_WORDS)
