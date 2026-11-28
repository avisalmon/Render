"""The machine library (B.6.2): drawn cut-out sheets that take content.

The flagship's sheets draw one challenge's own content. A machine draws any
challenge's: a cipher wheel for any message, cards to cut and order for any
list, a grid with a cut-out window for any word, a paper combination lock for
any code of 3 to 5 digits. The content is the `Printable` row's `params`; the
drawing is code, the same line language and toolkit as the flagship.

Each machine knows:
- `fields`: what the teacher fills, for the editor's form and the model;
- `clean(raw)`: (params, errors), the only way params reach a row;
- `answer(params)`: what the group reads off the machine when it is solved,
  so the editor and the build can check it against the station's solution;
- `secrets(params)`: the words that must never be printed on the sheet.

The answer is never drawn as one string: the wheel prints the enciphered
message, the cards print their marks one by one and shuffled, the grid hides
the letters among others, and the lock encodes the code in geometry.
"""

import math
import random
import re

from . import Sheet, register
from .toolkit import CUT, INK, PAGE_H, PAGE_W, PALETTE, SAFE, SOFT, WHITE, polar

ALPHABET = "אבגדהוזחטיכלמנסעפצקרשת"  # 22 letters
FINALS = str.maketrans("ךםןףץ", "כמנפצ")


def norm(text):
    """For comparing answers: final letters as regular, no spaces, no marks."""
    text = str(text or "").translate(FINALS).lower()
    return re.sub(r"[\s\"'״׳.,:;!?()\-]+", "", text)


def letters_only(text):
    """Hebrew letters and single spaces, finals turned regular."""
    text = " ".join(str(text or "").translate(FINALS).split())
    return text


def colour_of(station):
    """A station's colour key: the palette's five colours in turn; 0 is the lock."""
    return 0 if not station else (station - 1) % 5 + 1


class Machine(Sheet):
    """A sheet that draws its params. Built by `sheets.for_printable`."""

    machine = True
    label = ""  # what the teacher sees in the picker
    summary = ""  # one line, what it is
    for_lock = False
    fields = []  # [(name, label, kind, help)], kind: text | int | bool | cards
    prompt = ""  # how the model fills it, English

    def __init__(self, params=None, station=1, experience=""):
        self.params = params if isinstance(params, dict) else {}
        self.station = 0 if self.for_lock else (station or 1)
        self.experience = experience or ""

    # The three a subclass writes.
    @classmethod
    def clean(cls, raw):  # pragma: no cover - abstract
        raise NotImplementedError

    @classmethod
    def answer(cls, params):  # pragma: no cover - abstract
        raise NotImplementedError

    @classmethod
    def secrets(cls, params):
        a = cls.answer(params)
        return [a] if a else []

    @classmethod
    def describe(cls, params):
        """The params in one or two lines of Hebrew, for a proposal in the chat."""
        return "; ".join(f"{label}: {params.get(name)}" for name, label, kind, _h in cls.fields
                         if kind != "cards" and params.get(name) not in (None, ""))

    @property
    def color(self):
        return colour_of(self.station)

    def head(self, pen, what):
        name = "המנעול הסופי" if self.for_lock else f"תחנה {self.station}"
        y = pen.header(self.station, name, f"דף עבודה: {what}", color_key=self.color)
        return pen.legend(y, with_glue=self.for_lock)

    def foot(self, pen):
        where = "המנעול הסופי" if self.for_lock else f"תחנה {self.station}"
        bits = ["חדרי בריחה מנייר", self.experience, where, self.label]
        pen.footer(" · ".join(b for b in bits if b))

    def steps(self, pen, y, lines, width=None, x_right=None, size=8.6):
        """Short numbered steps, one line or two each."""
        main = PALETTE[self.color][0]
        x_right = x_right or PAGE_W - SAFE
        width = width or PAGE_W - 2 * SAFE
        for n, line in enumerate(lines, 1):
            pen.circle(x_right - 3, y - 1.1, 2.8, fill=main, stroke=None)
            pen.text(x_right - 3, y + 0.3, str(n), 7.5, bold=True, color=WHITE, align="center")
            y = pen.para(x_right - 8, y, width - 8, line, size) + 1.2
        return y


def _text(raw, limit):
    return " ".join(str(raw or "").split())[:limit]


def _int(raw):
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------- the wheel


def encipher(plain, shift):
    out = []
    for ch in letters_only(plain):
        i = ALPHABET.find(ch)
        out.append(ALPHABET[(i + shift) % 22] if i >= 0 else ch)
    return "".join(out)


@register
class CipherWheel(Machine):
    key = "m_wheel"
    title = "גלגל צופן"
    label = "גלגל צופן"
    summary = "שני דיסקים עם האלף-בית. מסובבים לפי מפתח ומפענחים הודעה מוצפנת."
    fields = [
        ("plain", "ההודעה הגלויה (מה שהקבוצה תפענח)", "text", "אותיות עבריות ורווחים, עד 40 אותיות. היא לא מודפסת: מודפסת רק ההודעה המוצפנת."),
        ("shift", "המפתח: בכמה אותיות מזיזים (1 עד 21)", "int", "3 פירושו א הופכת לד, ב לה, וכן הלאה."),
        ("show_key", "להדפיס את המפתח על הדף", "bool", "בלי סימון, החידה היא למצוא את המפתח."),
    ]
    prompt = ('{"key": "m_wheel", "plain": "the Hebrew message the group decodes (letters and spaces, up to 40 letters)", '
              '"shift": 1-21, "show_key": true or false (false when the puzzle is to find the key)}; '
              "the group reads the plain message, so the station's solution is that message")

    @classmethod
    def clean(cls, raw):
        raw = raw if isinstance(raw, dict) else {}
        errors = []
        plain = letters_only(raw.get("plain"))
        if not plain:
            errors.append("חסרה ההודעה הגלויה.")
        elif any(ch != " " and ch not in ALPHABET for ch in plain):
            errors.append("בהודעה הגלויה רק אותיות עבריות ורווחים.")
        elif len(plain.replace(" ", "")) > 40:
            errors.append("ההודעה ארוכה מדי: עד 40 אותיות.")
        shift = _int(raw.get("shift"))
        if shift is None or not 1 <= shift <= 21:
            errors.append("המפתח הוא מספר בין 1 ל-21.")
        show = raw.get("show_key")
        show = show if isinstance(show, bool) else str(show).lower() in ("1", "true", "on", "yes")
        return {"plain": plain, "shift": shift, "show_key": show}, errors

    @classmethod
    def answer(cls, params):
        return letters_only(params.get("plain"))

    @classmethod
    def describe(cls, params):
        key = f"א מול {ALPHABET[params['shift'] % 22]}" if params.get("shift") else ""
        return f"ההודעה: {params.get('plain', '')}; המפתח: {params.get('shift', '')} ({key}); המפתח מודפס: {'כן' if params.get('show_key') else 'לא'}"

    def cipher(self):
        return encipher(self.params.get("plain", ""), self.params.get("shift") or 1)

    def draw(self, pen, page=0):
        main, light = PALETTE[self.color]
        y = self.head(pen, self.label)
        right = PAGE_W - SAFE
        shift = self.params.get("shift") or 1
        key_letter = ALPHABET[shift % 22]
        lines = [
            "גוזרים את שני הדיסקים, מניחים את הקטן על הגדול ונועצים סיכה (או מהדק פתוח) בשתי הנקודות שבמרכז.",
            (f"מסובבים את הדיסק הקטן עד שהאות א שלו עומדת מול האות {key_letter} בטבעת של הדיסק הגדול." if self.params.get("show_key")
             else "המפתח: כמה אותיות להזיז. מוצאים אותו בחידה, ומסובבים את הדיסק הקטן עד שהאות א שלו עומדת מול האות הנכונה."),
            "כל אות בהודעה המוצפנת מוצאים בטבעת הגדולה, וקוראים את האות שמולה על הדיסק הקטן.",
        ]
        y = self.steps(pen, y + 3, lines)
        # The enciphered message, large, on its own band.
        words = self.cipher().split(" ")
        box_top = y + 1
        rows, current = [], ""
        for w in words:
            candidate = f"{current}   {w}" if current else w
            if len(candidate) > 22 and current:
                rows.append(current)
                current = w
            else:
                current = candidate
        rows.append(current)
        box_h = 14 + 10 * len(rows)
        pen.rect(SAFE, box_top, PAGE_W - 2 * SAFE, box_h, fill=light, stroke=None, radius=2.5)
        pen.text(right - 5, box_top + 7, "ההודעה המוצפנת", 9, bold=True, color=main)
        for i, row in enumerate(rows):
            pen.text(PAGE_W / 2, box_top + 16 + i * 10, " ".join(row), 15, bold=True, color=INK, align="center")
        top = box_top + box_h + 5
        # The discs, side by side: the big one on the right (read first).
        big_r, small_r = 54.0, 39.0
        big_cx, small_cx = PAGE_W - SAFE - big_r, SAFE + small_r
        cy = top + big_r
        self.disc(pen, big_cx, cy, big_r, (big_r - 8.5, big_r), "הדיסק הגדול", main)
        self.disc(pen, small_cx, cy, small_r, (small_r - 8.0, small_r), "הדיסק הקטן", main, fill=light)
        self.foot(pen)

    def disc(self, pen, cx, cy, r, ring, name, main, fill=None):
        if fill:
            pen.circle(cx, cy, r, fill=fill, stroke=None)
        pen.cut_circle(cx, cy, r)
        pen.circle(cx, cy, ring[0], stroke=SOFT, width=0.25)
        step = 360.0 / 22
        for i, letter in enumerate(ALPHABET):
            a = i * step
            pen.line(*polar(cx, cy, ring[0], a - step / 2), *polar(cx, cy, r, a - step / 2), width=0.2, color=SOFT)
            lx, ly = polar(cx, cy, (ring[0] + ring[1]) / 2 + 1.4, a)
            pen.text(lx, ly, letter, 11, bold=True, color=main if letter == "א" else INK, align="center", angle=-a)
        pen.circle(cx, cy, 1.4, fill=INK, stroke=None)
        pen.text(cx, cy - 6, name, 8.5, bold=True, color=main, align="center")
        pen.text(cx, cy + 8, "סיכה במרכז", 6.5, color=SOFT, align="center")


# ---------------------------------------------------------------- the cards


def shuffled(n, seed):
    """A fixed shuffle of range(n), never the identity."""
    order = list(range(n))
    rng = random.Random(f"cards:{seed}")
    rng.shuffle(order)
    if order == list(range(n)):
        order = order[1:] + order[:1]
    return order


@register
class Cards(Machine):
    key = "m_cards"
    title = "קלפים לגזירה וסידור"
    label = "קלפים לגזירה וסידור"
    summary = "קלפים עם טקסט ואות בפינה, מודפסים מעורבבים. מסדרים נכון, והאותיות בסדר הזה הן התשובה."
    fields = [
        ("cards", "הקלפים, בסדר הנכון, אחד בכל שורה: אות | טקסט", "cards", "3 עד 12 קלפים. האות (או ספרה, עד שני תווים) בפינת הקלף; הטקסט עד 90 תווים. הדף מערבב אותם."),
        ("instruction", "מה מסדרים (שורה על הדף, לא חובה)", "text", "למשל: מהישן לחדש."),
    ]
    prompt = ('{"key": "m_cards", "cards": [{"mark": "one Hebrew letter or a digit", "text": "the card, up to 90 characters"}, ...] '
              "in the CORRECT order (3 to 12; the sheet prints them shuffled), "
              '"instruction": "one line: by what to order them"}; the marks joined in order are the station\'s solution')

    @classmethod
    def clean(cls, raw):
        raw = raw if isinstance(raw, dict) else {}
        errors = []
        cards = []
        given = raw.get("cards")
        if isinstance(given, str):
            given = [dict(zip(("mark", "text"), [p.strip() for p in line.split("|", 1)])) for line in given.splitlines() if line.strip()]
        for c in given if isinstance(given, list) else []:
            if not isinstance(c, dict):
                continue
            mark, text = _text(c.get("mark"), 10), _text(c.get("text"), 400)
            if not mark and not text:
                continue
            if not mark or len(mark) > 2:
                errors.append(f"בכל קלף אות או ספרה אחת או שתיים בפינה (\"{text[:30]}\").")
            if not text:
                errors.append(f"לקלף עם האות {mark} אין טקסט.")
            elif len(text) > 90:
                errors.append(f"הקלף \"{text[:30]}...\" ארוך מ-90 תווים.")
            cards.append({"mark": mark, "text": text})
        if not 3 <= len(cards) <= 12:
            errors.append("צריך בין 3 ל-12 קלפים.")
        params = {"cards": cards, "instruction": _text(raw.get("instruction"), 120)}
        a = cls.answer(params)
        if len(a) >= 2 and any(norm(a) in norm(c["text"]) for c in cards):
            errors.append("התשובה כתובה בתוך אחד הקלפים. שנו את הטקסט או את האותיות.")
        return params, errors

    @classmethod
    def answer(cls, params):
        return "".join(c.get("mark", "") for c in params.get("cards") or [])

    @classmethod
    def describe(cls, params):
        cards = " / ".join(f"{c['mark']}: {c['text']}" for c in params.get("cards") or [])
        line = params.get("instruction")
        return (f"{line}. " if line else "") + cards

    def draw(self, pen, page=0):
        main, light = PALETTE[self.color]
        y = self.head(pen, self.label)
        cards = self.params.get("cards") or []
        lines = ["גוזרים את הקלפים לאורך הקווים.",
                 "מסדרים אותם בשורה, מימין לשמאל, לפי מה שהחידה מבקשת.",
                 "קוראים את האותיות שבפינות, לפי הסדר: זו התשובה."]
        y = self.steps(pen, y + 3, lines)
        if self.params.get("instruction"):
            pen.text(PAGE_W - SAFE, y + 3, self.params["instruction"], 11, bold=True, color=main)
            y += 7
        top = y + 3
        n = max(1, len(cards))
        rows = math.ceil(n / 2)
        gap = 4.0
        w = (PAGE_W - 2 * SAFE - gap) / 2
        h = min(42.0, (PAGE_H - SAFE - 8 - top) / rows - gap)
        order = shuffled(len(cards), "|".join(c["text"] for c in cards))
        for slot, index in enumerate(order):
            c = cards[index]
            row, col = divmod(slot, 2)
            x = PAGE_W - SAFE - (col + 1) * w - col * gap
            cy = top + row * (h + gap)
            pen.rect(x, cy, w, h, fill=WHITE, stroke=None)
            pen.cut_rect(x, cy, w, h, radius=2)
            pen.circle(x + w - 7, cy + 7, 5, fill=light, stroke=main, width=0.6)
            pen.text(x + w - 7, cy + 9.4, c["mark"], 12, bold=True, color=main, align="center")
            body = pen.wrap(c["text"], 11.5, w - 22)
            lead = 5.2
            ty = cy + h / 2 - (len(body) - 1) * lead / 2 + 1.5
            for line in body:
                pen.text(x + w / 2 - 3, ty, line, 11.5, color=INK, align="center")
                ty += lead
        pen.scissors(SAFE + 3, top - 1.5, 4, angle=90)
        self.foot(pen)


# ----------------------------------------------------------------- the grid


GRID = 6


def holes(answer):
    """Where the answer's letters sit: fixed cells, in reading order (rows top
    to bottom, each row right to left; column 0 is the rightmost)."""
    # Cell 0 (top right) carries the corner mark, so no window sits under it.
    cells = sorted(random.Random(f"grille:{answer}").sample(range(1, GRID * GRID), len(answer)))
    return [divmod(i, GRID) for i in cells]


def grid_letters(answer):
    rng = random.Random(f"grid:{answer}")
    grid = [[rng.choice(ALPHABET) for _c in range(GRID)] for _r in range(GRID)]
    for (r, c), letter in zip(holes(answer), answer):
        grid[r][c] = letter
    return grid


def read_through(grid, answer):
    """What the window shows when laid on the grid the right way up."""
    return "".join(grid[r][c] for r, c in holes(answer))


@register
class Grille(Machine):
    key = "m_grille"
    title = "רשת אותיות וחלון"
    label = "רשת אותיות וחלון"
    summary = "רשת של 36 אותיות וכרטיס עם חלונות לגזירה. מניחים את הכרטיס על הרשת, ורק אותיות התשובה נראות."
    fields = [
        ("answer", "המילה שמתגלה (3 עד 10 אותיות, בלי רווחים)", "text", "היא מתפזרת בין אותיות אחרות; החלונות מראים רק אותה."),
    ]
    prompt = ('{"key": "m_grille", "answer": "one Hebrew word or two joined, 3 to 10 letters, no spaces"}; '
              "a 6 by 6 letter grid hides it and a window card shows it; the station's solution is that word")

    @classmethod
    def clean(cls, raw):
        raw = raw if isinstance(raw, dict) else {}
        answer = "".join(letters_only(raw.get("answer")).split())
        errors = []
        if not 3 <= len(answer) <= 10:
            errors.append("המילה צריכה 3 עד 10 אותיות.")
        elif any(ch not in ALPHABET for ch in answer):
            errors.append("במילה רק אותיות עבריות.")
        return {"answer": answer}, errors

    @classmethod
    def answer(cls, params):
        return params.get("answer", "")

    def draw(self, pen, page=0):
        main, light = PALETTE[self.color]
        y = self.head(pen, self.label)
        answer = self.params.get("answer", "")
        lines = ["גוזרים את רשת האותיות ואת כרטיס החלונות. מכרטיס החלונות גוזרים החוצה כל ריבוע כהה: אלה החלונות.",
                 "מניחים את הכרטיס על הרשת, המשולש בפינה על המשולש בפינה, בדיוק קצה על קצה.",
                 "קוראים את האותיות שבחלונות, שורה אחרי שורה מלמעלה, וכל שורה מימין לשמאל."]
        y = self.steps(pen, y + 3, lines)
        cell = 15.0
        size = GRID * cell
        top = y + 6
        gx = PAGE_W - SAFE - size  # the grid on the right
        wx = SAFE  # the window card on the left
        grid = grid_letters(answer) if answer else [[""] * GRID for _r in range(GRID)]
        open_cells = set(holes(answer)) if answer else set()
        pen.text(gx + size / 2, top - 1.5, "רשת האותיות", 9, bold=True, color=main, align="center")
        pen.text(wx + size / 2, top - 1.5, "כרטיס החלונות", 9, bold=True, color=main, align="center")
        top += 2
        pen.rect(gx, top, size, size, fill=WHITE, stroke=None)
        pen.rect(wx, top, size, size, fill=light, stroke=None)
        for r in range(GRID):
            for c in range(GRID):
                x = gx + size - (c + 1) * cell
                cy = top + r * cell
                pen.rect(x, cy, cell, cell, fill=None, stroke=SOFT, width=0.25)
                pen.text(x + cell / 2, cy + cell / 2 + 2.4, grid[r][c], 14, bold=True, color=INK, align="center")
                if (r, c) in open_cells:
                    wxc = wx + size - (c + 1) * cell
                    pen.rect(wxc + 2, cy + 2, cell - 4, cell - 4, fill=(0.3, 0.3, 0.3), stroke=CUT, width=0.5)
        for x in (gx, wx):
            pen.cut_rect(x, top, size, size)
            # The corner mark: a triangle in the top-right corner of both.
            pen.polygon([(x + size - 1, top + 1), (x + size - 7, top + 1), (x + size - 1, top + 7)], fill=main, stroke=None)
        pen.text(wx + size / 2, top + size + 6, "גוזרים החוצה את הריבועים הכהים", 7.5, color=SOFT, align="center")
        pen.text(gx + size / 2, top + size + 6, "המשולש למעלה מימין", 7.5, color=SOFT, align="center")
        self.foot(pen)


# ----------------------------------------------------------------- the lock


class LockGeometry:
    """The flagship's paper lock (sheets/lock.py), for any code of 3 to 5
    digits: each strip carries a piece of a key at an offset set by that
    column's digit, so the pieces fill the key's outline only at the code."""

    PITCH, DIGIT0, READ_Y, KEY_DY, KEY_H = 12.0, 10.0, 60.0, 70.0, 16.0
    BOARD_W, BOARD_H, STRIP_H, GAP = 95.0, 175.0, 170.0, 2.0
    BAND_H, BAND_GLUE = 12.0, 4.5
    BAND_DY = (-30.0, 18.0)

    def __init__(self, code):
        self.code = code
        self.n = len(code)
        self.col_w = 20.0 if self.n <= 4 else 16.0
        self.strip_w = self.col_w - 1

    def column_x(self, i):
        inner = self.n * self.col_w + (self.n - 1) * self.GAP
        return (self.BOARD_W - inner) / 2 + i * (self.col_w + self.GAP)

    def digit_y(self, d):
        return self.DIGIT0 + d * self.PITCH

    def key_y(self, i):
        """Top of piece i on its strip, from the strip's top."""
        return self.digit_y(int(self.code[i])) + self.KEY_DY - self.KEY_H / 2

    def key_in_frame(self, shown):
        """True when, with the board showing `shown`, every piece sits in the
        outline (relative to the read line): only at the code."""
        target = round(self.KEY_DY - self.KEY_H / 2, 3)
        return all(round(-self.digit_y(int(s)) + self.key_y(i), 3) == target for i, s in enumerate(shown))


@register
class PaperLock(Machine):
    key = "m_lock"
    title = "מנעול קומבינציה מנייר"
    label = "מנעול קומבינציה מנייר"
    summary = "לוח, רצועות ספרות ושני פסים. רק בקוד הנכון חלקי המפתח שעל הרצועות מתחברים למפתח שלם."
    for_lock = True
    fields = [
        ("code", "הקוד (3 עד 5 ספרות)", "text", "הקוד לא מודפס על הדף: הוא מקודד במיקום חלקי המפתח."),
    ]
    prompt = '{"key": "m_lock", "code": "the final code, 3 to 5 digits"} for the final lock, only when the final code is 3 to 5 digits'

    @classmethod
    def clean(cls, raw):
        raw = raw if isinstance(raw, dict) else {}
        code = "".join(str(raw.get("code") or "").split())
        errors = [] if re.fullmatch(r"\d{3,5}", code) else ["הקוד הוא 3 עד 5 ספרות."]
        return {"code": code}, errors

    @classmethod
    def answer(cls, params):
        return params.get("code", "")

    def draw(self, pen, page=0):
        main, light = PALETTE[0]
        code = self.params.get("code") or "000"
        g = LockGeometry(code)
        y0 = self.head(pen, self.label)
        bx, by = 12.0, y0 + 2
        self.board(pen, g, bx, by, main, light)
        for i in range(g.n):
            self.strip(pen, g, 110 + i * (g.strip_w + 2), by, i, main, light)
        band_y = by + g.BOARD_H + 6
        for n in (1, 2):
            yb = band_y + (n - 1) * (g.BAND_H + 4)
            pen.cut_rect(bx, yb, g.BOARD_W, g.BAND_H)
            pen.glue(bx, yb, g.BAND_GLUE, g.BAND_H, label="", size=5)
            pen.glue(bx + g.BOARD_W - g.BAND_GLUE, yb, g.BAND_GLUE, g.BAND_H, label="", size=5)
            pen.text(bx + g.BOARD_W / 2, yb + g.BAND_H / 2 + 2.2, f"פס {n}: סרט הדבקה רק על הקצוות", 6.5, color=INK, align="center")
        lines = ["גוזרים את הלוח, את הרצועות ואת שני הפסים.",
                 "מדביקים את הפסים על הלוח במקומות המסומנים, רק בקצוות האפורים.",
                 "משחילים כל רצועה מתחת לפסים, בעמודה שלה.",
                 f"מכוונים {g.n} ספרות על הקו האדום. כשהמפתח שלם וממלא את הצללית, קוראים למורה."]
        self.steps(pen, by + g.STRIP_H + 8, lines, width=PAGE_W - SAFE - 110 + 2, size=7.8)
        self.foot(pen)

    def piece(self, pen, g, x, y, i, outline=False):
        """Piece i of the key in a strip-wide box: the bow, the shaft, the bit."""
        w, cy = g.strip_w, y + g.KEY_H / 2
        color = (0.75, 0.68, 0.45) if outline else PALETTE[0][0]
        kw = dict(fill=None, stroke=color, width=0.35, dash=(1, 0.8)) if outline else dict(fill=color, stroke=None)
        if i == 0:
            if outline:
                pen.circle(x + w / 2, cy, 5.0, **kw)
            else:
                pen.circle(x + w / 2, cy, 5.0, fill=PALETTE[0][1], stroke=color, width=1.2)
                pen.circle(x + w / 2, cy, 1.9, fill=WHITE, stroke=color, width=0.6)
            pen.rect(x + w / 2 + 5, cy - 1.6, w / 2 - 5, 3.2, **kw)
        elif i == g.n - 1:
            pen.rect(x, cy - 1.6, w * 0.8, 3.2, **kw)
            pen.rect(x + w * 0.3, cy + 1.6, 3, 4, **kw)
            pen.rect(x + w * 0.6, cy + 1.6, 3, 2.8, **kw)
        else:
            pen.rect(x, cy - 1.6, w, 3.2, **kw)

    def strip(self, pen, g, x, y, i, main, light):
        pen.cut_rect(x, y, g.strip_w, g.STRIP_H)
        pen.text(x + g.strip_w / 2, y + 4.5, f"מקום {i + 1}", 6, color=SOFT, align="center")
        for d in range(10):
            cy = y + g.digit_y(d)
            pen.line(x, cy - g.PITCH / 2, x + g.strip_w, cy - g.PITCH / 2, width=0.2, color=SOFT)
            pen.text(x + g.strip_w / 2, cy + 3.8, str(d), 14, bold=True, color=INK, align="center")
        self.piece(pen, g, x, y + g.key_y(i), i)
        pen.text(x + g.strip_w / 2, y + g.STRIP_H - 3, "משכו", 6, color=SOFT, align="center")

    def board(self, pen, g, x, y, main, light):
        pen.cut_rect(x, y, g.BOARD_W, g.BOARD_H)
        pen.rect(x, y, g.BOARD_W, 14, fill=main, stroke=None)
        pen.text(x + g.BOARD_W / 2, y + 9.5, "המנעול", 11, bold=True, color=WHITE, align="center")
        for i in range(g.n):
            cx = x + g.column_x(i)
            pen.rect(cx, y + 16, g.col_w, g.BOARD_H - 20, fill=light, stroke=None, radius=1.5)
            pen.text(cx + g.col_w / 2, y + 22, f"מקום {i + 1}", 6.5, bold=True, color=main, align="center")
        for n, dy in enumerate(g.BAND_DY, 1):
            yb = y + g.READ_Y + dy
            pen.rect(x, yb, g.BOARD_W, g.BAND_H, fill=None, stroke=SOFT, width=0.3, dash=(1, 1))
            pen.rect(x, yb, g.BAND_GLUE, g.BAND_H, fill=(0.8, 0.8, 0.78), stroke=None)
            pen.rect(x + g.BOARD_W - g.BAND_GLUE, yb, g.BAND_GLUE, g.BAND_H, fill=(0.8, 0.8, 0.78), stroke=None)
            pen.text(x + g.BOARD_W / 2, yb + g.BAND_H / 2 + 2, f"פס {n} כאן", 6, color=SOFT, align="center")
        red = (0.8, 0.2, 0.2)
        ry = y + g.READ_Y
        pen.line(x, ry, x + g.BOARD_W, ry, width=0.9, color=red)
        pen.polygon([(x, ry - 2.5), (x + 4, ry), (x, ry + 2.5)], fill=red, stroke=None)
        pen.polygon([(x + g.BOARD_W, ry - 2.5), (x + g.BOARD_W - 4, ry), (x + g.BOARD_W, ry + 2.5)], fill=red, stroke=None)
        pen.text(x + g.BOARD_W / 2, ry - 2, "הקוד נקרא על הקו האדום", 6, color=red, align="center")
        kz = ry + g.KEY_DY - g.KEY_H / 2
        pen.rect(x + 3, kz - 1, g.BOARD_W - 6, g.KEY_H + 2, fill=None, stroke=main, width=0.5, dash=(1.5, 1))
        for i in range(g.n):
            self.piece(pen, g, x + g.column_x(i) + (g.col_w - g.strip_w) / 2, kz, i, outline=True)
        pen.text(x + g.BOARD_W / 2, kz + g.KEY_H + 7, "כשהקוד נכון, המפתח ממלא את הצללית", 6.5, bold=True, color=main, align="center")
        pen.text(x + g.BOARD_W / 2, y + g.BOARD_H - 4, "מראים למורה. המורה פותח את המעטפה.", 6.5, color=SOFT, align="center")


MACHINES = {cls.key: cls for cls in (CipherWheel, Cards, Grille, PaperLock)}
STATION_MACHINES = [k for k, cls in MACHINES.items() if not cls.for_lock]


def clean(key, raw):
    """(params, errors) for a machine key; an unknown key is an error."""
    cls = MACHINES.get(key)
    if cls is None:
        return {}, ["אין מכונה כזאת."]
    return cls.clean(raw)


def matches(key, params, *expected):
    """True when the machine's answer is what the station (or lock) expects:
    equal to one of them, or written inside the solution."""
    cls = MACHINES.get(key)
    if cls is None:
        return False
    a = norm(cls.answer(params))
    if not a:
        return False
    return any(a == norm(e) or (len(a) >= 3 and a in norm(e)) for e in expected if e)


def catalogue_for_prompt():
    return "\n".join(f"- {cls.key}: {cls.title}. {cls.prompt}" for cls in MACHINES.values())
