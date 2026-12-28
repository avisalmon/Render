"""One school, one name (SPR-M.106, REQ-M.247).

Lital, 2026-12-27 22:46, on the school box of תמונת מצב: "יש כפילות לבתי ספר
תוכל לסדר את זה?"

A student's school comes from their class first (`StudyClass.school_name`, free
text the leader typed) and only then from the school they chose at sign-up
(`School`, Lital's list). So the same school reached the reports under two
names: "סאג'ור" from a class and "עתיד סאג'ור" from the list, or one name with a
different geresh, and every grouping by name showed it twice.

`canonical(name, schools)` gives the list's name for a typed one when exactly
one school on the list matches it; otherwise the typed name, tidied. It is
applied where every class is written (`StudyClass.save`), so each page that
groups by name sees one name without knowing about this.

A match, after tidying (geresh and quotes unified, punctuation and bidi marks
dropped) and leaving out the words every school shares (עתיד, תיכון, בית ספר):
the same words, or one name's words all inside the other's ("חנה סנש" and
"עתיד חנה סנש ירושלים"). Two schools matching is no match: never guess.
"""

import re

# Words that say "a school of the network", not which one.
COMMON = {"עתיד", "תיכון", "בית", "ספר", "ביס", "ביהס", "בס", "רשת", "מקיף", "עש"}

_GERESH = str.maketrans({"׳": "'", "’": "'", "‘": "'", "`": "'", "´": "'",
                         "״": "", '"': "", "”": "", "“": ""})
_BIDI = re.compile("[\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_PUNCT = re.compile(r"[\-\u2010-\u2015,.;:()\[\]/\\|]+")


def tidy(name):
    """The name as a person meant it: no bidi marks, single spaces."""
    return " ".join(_BIDI.sub("", name or "").split())


def words(name):
    """The words that tell this school apart from the others."""
    text = _PUNCT.sub(" ", tidy(name).translate(_GERESH).lower())
    out = set()
    for word in text.split():
        bare = word.replace("'", "")
        if bare and bare not in COMMON:
            out.add(word)
    return frozenset(out)


def canonical(name, schools, aliases=None):
    """The list's name for `name`, if exactly one of `schools` matches it.

    `aliases` (SPR-M.107, REQ-M.248) is `{other name: school's name}`: a name
    with the same words as one of them is that school, before any guessing.
    """
    name = tidy(name)
    if not name:
        return ""
    mine = words(name)
    if not mine:
        return name
    if aliases:
        hits = {tidy(school) for other, school in aliases.items()
                if words(other) == mine or words(school) == mine}
        if len(hits) == 1:
            return hits.pop()
    keyed = [(s, words(s)) for s in schools if tidy(s)]
    same = {tidy(s) for s, w in keyed if w == mine}
    if len(same) == 1:
        return same.pop()
    if same:
        return name
    near = {tidy(s) for s, w in keyed if w and (w <= mine or mine <= w)}
    return near.pop() if len(near) == 1 else name


def school_list():
    """Every school on the list, its name only."""
    from .models import School

    return list(School.objects.values_list("name", flat=True))


def alias_map():
    """`{other name: school's name}` for every `SchoolAlias` (SPR-M.107)."""
    from .models import SchoolAlias

    return dict(SchoolAlias.objects.values_list("name", "school__name"))
