"""The figure library (B.6.3): small drawings that explain, filled with content.

A station's explanation card often needs a picture: a grid of bits with the
check bits marked, a chain of boxes with arrows (plain → shift 3 → cipher),
an alphabet strip with its shift. The model cannot draw, and text made of
arrows and brackets is not a picture. So, like the machines (machines.py),
these are drawn by code and take any content: the teacher or the model fills
the figure's fields, the kit draws it under the station's puzzle, the width
of the text, in the station's colour.

A figure is not a page: it draws into a rectangle (right edge, top, width)
and knows its height, so the kit lays it inline. A `Figure` row on a station
holds the key and the params; the params reach the row only through
`clean`, and `texts()` gives the words it prints for the leak checks.
"""

import re

from .machines import ALPHABET, FINALS, _int, _text, colour_of
from .toolkit import INK, PALETTE, SOFT, WHITE, Pen

TEXT_W = 170.0  # the kit's text width, mm: what a figure is measured at


def _lines(raw):
    """A list field as the model or the API gives it (a list) or as the
    editor's textarea gives it (one item per line)."""
    if isinstance(raw, str):
        return [line.strip() for line in raw.replace("\r\n", "\n").split("\n") if line.strip()]
    if isinstance(raw, (list, tuple)):
        return [" ".join(str(x).split()) for x in raw if str(x).strip()]
    return []


def _slots(raw):
    """A positional list field (a label or note per row or column): blanks
    inside are kept, so an empty slot stays empty; trailing blanks go."""
    if isinstance(raw, str):
        items = [line.strip() for line in raw.replace("\r\n", "\n").split("\n")]
    elif isinstance(raw, (list, tuple)):
        items = [" ".join(str(x).split()) for x in raw]
    else:
        return []
    while items and not items[-1]:
        items.pop()
    return items


class Figure:
    """One drawing with content. `fields` are what the teacher fills (for the
    editor's form and the model); kind: text | int | lines | cells | pairs."""

    key = ""
    label = ""
    summary = ""
    fields = []
    prompt = ""

    def __init__(self, params=None, station=1):
        self.params = params if isinstance(params, dict) else {}
        self.station = station or 1

    @classmethod
    def clean(cls, raw):  # pragma: no cover - abstract
        raise NotImplementedError

    @classmethod
    def describe(cls, params):  # pragma: no cover - abstract
        raise NotImplementedError

    def height(self, width=TEXT_W):  # pragma: no cover - abstract
        raise NotImplementedError

    def draw(self, pen, x_right, y_top, width=TEXT_W):  # pragma: no cover - abstract
        raise NotImplementedError

    @property
    def colours(self):
        return PALETTE[colour_of(self.station)]

    def texts(self, width=TEXT_W):
        pen = Pen()
        self.draw(pen, width, 0.0, width)
        return pen.texts

    def text(self):
        return "\n".join(self.texts())

    def fits(self, width=TEXT_W):
        """True when the drawing stays inside its rectangle (a little slack
        for the glyphs' own sides) and its declared height."""
        pen = Pen()
        self.draw(pen, width, 0.0, width)
        x0, y0, x1, y1 = pen.bounds
        return x0 >= -1.5 and x1 <= width + 1.5 and y0 >= -1.5 and y1 <= self.height(width) + 1.5

    # ------------------------------------------------------- shared pieces

    def caption_height(self, width):
        caption = self.params.get("caption") or ""
        if not caption:
            return 0.0
        return 1.5 + 4.3 * len(Pen().wrap(caption, 8.5, width))

    def caption(self, pen, x_right, y, width):
        caption = self.params.get("caption") or ""
        if caption:
            pen.para(x_right, y + 4.5, width, caption, 8.5, leading=4.3, color=SOFT)


# ----------------------------------------------------------------- the grid


class Grid(Figure):
    """Cells in rows and columns, some marked, with a heavier line where the
    data ends and the check bits begin. Column 1 is the rightmost (Hebrew)."""

    key = "f_grid"
    label = "רשת משבצות"
    summary = "טבלה של תאים, עד 8×8: ספרות, או סיביות כריבועים שחורים ולבנים; תאים מסומנים, קו מפריד, הערה לכל שורה ועמודה"
    fields = [
        ("rows", "השורות", "cells", "שורה בכל שורה, התאים מופרדים ברווח; קו | מסמן איפה עובר הקו המפריד. תא ריק: -"),
        ("fill_ones", "סיביות כריבועים", "bool", "1 = ריבוע שחור, 0 = ריבוע לבן, בלי ספרות; לזוגיות ולתיקון שגיאות"),
        ("col_labels", "כותרות העמודות", "lines", "לא חובה, אחת בכל שורה, מימין לשמאל"),
        ("row_labels", "כותרות השורות", "lines", "לא חובה, אחת בכל שורה, מלמעלה למטה"),
        ("row_notes", "הערה בסוף כל שורה", "lines", "לא חובה, למשל זוגי / אי־זוגי או ✓ / ✗"),
        ("col_notes", "הערה מתחת לכל עמודה", "lines", "לא חובה, מימין לשמאל"),
        ("marks", "תאים מסומנים", "pairs", "שורה,עמודה בכל שורה, למשל 1,3; מסומנים במסגרת צבעונית"),
        ("split_row", "קו מפריד אחרי שורה", "int", "0 = בלי"),
        ("caption", "כיתוב", "text", "שורה או שתיים מתחת לתרשים"),
    ]
    prompt = ("f_grid: {\"rows\": [[\"1\",\"0\",\"1\",\"1\"], ...] up to 8x8, column 1 is the rightmost; "
              "\"fill_ones\": true draws every 1 as a black square and every 0 as a white one, no digits (the classic "
              "picture of bits: use it for parity, check bits and error correction), false prints the cells' text; "
              "\"split_col\": 3 and \"split_row\": 3 draw the heavier line after that many data columns/rows (0 = none); "
              "\"marks\": [[row, col], ...] rings cells in the station's colour (1-based), e.g. the flipped bit; "
              "\"row_notes\" / \"col_notes\": optional short note per row / column, e.g. \"זוגי\", \"אי־זוגי\", \"✓\", \"✗\"; "
              "\"col_labels\" / \"row_labels\": optional short labels; \"caption\": one line under it. "
              "A cell is up to 4 characters, \"-\" or \"\" for empty. Two grids side by side in the list make a before and after.")

    @classmethod
    def clean(cls, raw):
        raw = raw if isinstance(raw, dict) else {}
        errors, rows, split_col = [], [], _int(raw.get("split_col")) or 0
        given = raw.get("rows")
        if isinstance(given, str):
            for line in _lines(given):
                if "|" in line:
                    before = line.split("|", 1)[0]
                    split_col = len(before.split())
                    line = line.replace("|", " ")
                rows.append(line.split())
        elif isinstance(given, list):
            rows = [[" ".join(str(c).split()) for c in r] if isinstance(r, (list, tuple)) else str(r).split() for r in given]
        rows = [["" if c == "-" else c[:4] for c in r] for r in rows]
        if not 1 <= len(rows) <= 8:
            errors.append("רשת היא 1 עד 8 שורות")
        cols = len(rows[0]) if rows else 0
        if rows and (not 1 <= cols <= 8 or any(len(r) != cols for r in rows)):
            errors.append("בכל שורה אותו מספר תאים, 1 עד 8")
        col_labels = [_text(x, 12) for x in _slots(raw.get("col_labels"))]
        row_labels = [_text(x, 12) for x in _slots(raw.get("row_labels"))]
        col_notes = [_text(x, 10) for x in _slots(raw.get("col_notes"))]
        row_notes = [_text(x, 10) for x in _slots(raw.get("row_notes"))]
        if col_labels and len(col_labels) != cols:
            errors.append("כותרת לכל עמודה, או בלי כותרות")
        if row_labels and len(row_labels) != len(rows):
            errors.append("כותרת לכל שורה, או בלי כותרות")
        if col_notes and len(col_notes) != cols:
            errors.append("הערה לכל עמודה, או בלי הערות")
        if row_notes and len(row_notes) != len(rows):
            errors.append("הערה לכל שורה, או בלי הערות")
        fill_ones = str(raw.get("fill_ones") or "").strip().lower() in ("1", "true", "on", "yes", "כן")
        marks = []
        pairs = raw.get("marks")
        if isinstance(pairs, str):
            pairs = [p for p in re.split(r"[\n;]+", pairs) if p.strip()]
        for p in pairs if isinstance(pairs, (list, tuple)) else []:
            bits = [_int(b) for b in (p.split(",") if isinstance(p, str) else p)] if isinstance(p, (str, list, tuple)) else []
            if len(bits) == 2 and bits[0] and bits[1] and 1 <= bits[0] <= len(rows) and 1 <= bits[1] <= cols:
                marks.append([bits[0], bits[1]])
            else:
                errors.append("תא מסומן הוא שורה,עמודה בתוך הרשת")
                break
        split_row = _int(raw.get("split_row")) or 0
        if not 0 <= split_col < max(cols, 1) or not 0 <= split_row < max(len(rows), 1):
            errors.append("הקו המפריד עובר בתוך הרשת")
        params = {"rows": rows, "fill_ones": fill_ones, "col_labels": col_labels, "row_labels": row_labels,
                  "row_notes": row_notes, "col_notes": col_notes, "marks": marks[:16],
                  "split_col": split_col, "split_row": split_row, "caption": _text(raw.get("caption"), 200)}
        return params, errors

    @classmethod
    def describe(cls, params):
        rows = params.get("rows") or []
        bits = [f"רשת {len(rows)}×{len(rows[0]) if rows else 0}" + (" של ריבועים שחורים ולבנים" if params.get("fill_ones") else "")]
        if params.get("marks"):
            bits.append(f"{len(params['marks'])} תאים מסומנים")
        if params.get("caption"):
            bits.append(params["caption"])
        return "; ".join(bits)

    def _geometry(self, width):
        rows = self.params.get("rows") or [[]]
        cols = len(rows[0]) if rows else 1
        label_w = 24.0 if self.params.get("row_labels") else 0.0
        notes_w = 18.0 if self.params.get("row_notes") else 0.0
        cell = min(9.5, (width - label_w - notes_w) / max(cols, 1))
        top = 6.0 if self.params.get("col_labels") else 0.0
        bottom = 6.0 if self.params.get("col_notes") else 0.0
        return rows, cols, label_w, cell, top, bottom

    def height(self, width=TEXT_W):
        rows, cols, label_w, cell, top, bottom = self._geometry(width)
        return top + len(rows) * cell + bottom + self.caption_height(width)

    def draw(self, pen, x_right, y_top, width=TEXT_W):
        rows, cols, label_w, cell, top, bottom = self._geometry(width)
        main, light = self.colours
        marks = {tuple(m) for m in self.params.get("marks") or []}
        bits = bool(self.params.get("fill_ones"))
        grid_right = x_right - label_w
        grid_left = grid_right - cols * cell
        size = 10 if cell >= 8 else 8
        row_labels, row_notes = self.params.get("row_labels") or [], self.params.get("row_notes") or []
        for r, row in enumerate(rows, start=1):
            y = y_top + top + (r - 1) * cell
            if r <= len(row_labels) and row_labels[r - 1]:
                pen.text(x_right, y + cell / 2 + 1.4, row_labels[r - 1], 8, color=SOFT)
            if r <= len(row_notes) and row_notes[r - 1]:
                pen.text(grid_left - 2.5, y + cell / 2 + 1.4, row_notes[r - 1], 8, color=main, bold=True)
            for c, value in enumerate(row, start=1):
                x = grid_right - c * cell
                if bits:
                    # The classic picture of bits: a 1 is a black square, a 0 a white one.
                    pen.rect(x, y, cell, cell, fill=INK if value.strip() == "1" else WHITE, stroke=INK, width=0.35)
                else:
                    pen.rect(x, y, cell, cell, fill=light if (r, c) in marks else WHITE, stroke=INK, width=0.35)
                    if value:
                        pen.text(x + cell / 2, y + cell / 2 + size / 7, value, size, bold=(r, c) in marks, align="center")
                if (r, c) in marks:
                    pen.rect(x + 0.7, y + 0.7, cell - 1.4, cell - 1.4, fill=None, stroke=main, width=1.4)
        for c, label in enumerate((self.params.get("col_labels") or [])[:cols], start=1):
            if label:
                pen.text(grid_right - (c - 0.5) * cell, y_top + 4.2, label, 7.5, color=SOFT, align="center")
        h = len(rows) * cell
        for c, note in enumerate((self.params.get("col_notes") or [])[:cols], start=1):
            if note:
                pen.text(grid_right - (c - 0.5) * cell, y_top + top + h + 4.4, note, 8, color=main, bold=True, align="center")
        if self.params.get("split_col"):
            x = grid_right - self.params["split_col"] * cell
            pen.line(x, y_top + top, x, y_top + top + h, width=1.3, color=main)
        if self.params.get("split_row"):
            y = y_top + top + self.params["split_row"] * cell
            pen.line(grid_left, y, grid_right, y, width=1.3, color=main)
        self.caption(pen, x_right, y_top + top + h + bottom, width)


# ---------------------------------------------------------------- the chain


class Chain(Figure):
    """Boxes read right to left, an arrow between each two, a word on the
    arrow: what goes in, what happens, what comes out."""

    key = "f_chain"
    label = "שרשרת חצים"
    summary = "2 עד 6 תיבות עם חצים ביניהן ומילה על כל חץ; לתהליך, להצפנה ולפענוח, לחישוב"
    fields = [
        ("items", "התיבות", "lines", "תיבה בכל שורה, מימין לשמאל, עד 30 תווים"),
        ("arrows", "המילים על החצים", "lines", "לא חובה, אחת לכל חץ; שורה ריקה = חץ בלי מילה"),
        ("caption", "כיתוב", "text", "שורה או שתיים מתחת לתרשים"),
    ]
    prompt = ("f_chain: {\"items\": [\"א\", \"ד\"] 2 to 6 boxes read right to left, up to 30 characters each; "
              "\"arrows\": [\"הזזה 3\"] one short label per arrow (may be \"\"); \"caption\": one line under it.")

    @classmethod
    def clean(cls, raw):
        raw = raw if isinstance(raw, dict) else {}
        errors = []
        items = [_text(x, 30) for x in _lines(raw.get("items"))]
        if not 2 <= len(items) <= 6:
            errors.append("שרשרת היא 2 עד 6 תיבות")
        arrows = raw.get("arrows")
        if isinstance(arrows, str):
            arrows = [line.strip() for line in arrows.replace("\r\n", "\n").split("\n")]
        arrows = [_text(a, 24) for a in arrows] if isinstance(arrows, (list, tuple)) else []
        arrows = (arrows + [""] * len(items))[:max(len(items) - 1, 0)]
        params = {"items": items, "arrows": arrows, "caption": _text(raw.get("caption"), 200)}
        return params, errors

    @classmethod
    def describe(cls, params):
        return " ← ".join(params.get("items") or []) + (f" ({params['caption']})" if params.get("caption") else "")

    def _geometry(self, width):
        items = self.params.get("items") or ["", ""]
        n = len(items)
        arrow_w = 16.0 if n <= 4 else 11.0
        box_w = (width - (n - 1) * arrow_w) / n
        pen = Pen()
        lines = [pen.wrap(item, 9.5, box_w - 4) for item in items]
        box_h = max(12.0, 5.0 + 4.6 * max(len(ls) for ls in lines))
        labelled = any(self.params.get("arrows") or [])
        return items, n, arrow_w, box_w, lines, box_h, 6.0 if labelled else 0.0

    def height(self, width=TEXT_W):
        _items, _n, _aw, _bw, _lines, box_h, label_h = self._geometry(width)
        return label_h + box_h + self.caption_height(width)

    def draw(self, pen, x_right, y_top, width=TEXT_W):
        items, n, arrow_w, box_w, lines, box_h, label_h = self._geometry(width)
        main, light = self.colours
        arrows = self.params.get("arrows") or []
        y = y_top + label_h
        for i, item_lines in enumerate(lines):
            x1 = x_right - i * (box_w + arrow_w)
            x0 = x1 - box_w
            pen.rect(x0, y, box_w, box_h, fill=light, stroke=main, width=0.6, radius=1.5)
            start = y + box_h / 2 - 4.6 * (len(item_lines) - 1) / 2 + 1.6
            for k, line in enumerate(item_lines):
                pen.text(x0 + box_w / 2, start + k * 4.6, line, 9.5, align="center")
            if i < n - 1:
                ax1, ax0 = x0 - 1.5, x0 - arrow_w + 1.5
                pen.arrow(ax1, y + box_h / 2, ax0, y + box_h / 2, width=0.7, color=main)
                if i < len(arrows) and arrows[i]:
                    pen.text(x0 - arrow_w / 2, y - 1.6, arrows[i], 7, color=main, align="center")
        self.caption(pen, x_right, y + box_h, width)


# ---------------------------------------------------------------- the strip


class Strip(Figure):
    """The alphabet twice, the lower row shifted: the plain letter above its
    cipher letter. A few letters marked, with an arrow down."""

    key = "f_strip"
    label = "רצועת אלפבית עם הזזה"
    summary = "22 האותיות ומתחתן האלפבית המוזז, עם חצים על כמה אותיות; לצופן הזזה"
    fields = [
        ("shift", "ההזזה", "int", "1 עד 21"),
        ("marks", "אותיות מסומנות", "text", "עד 4 אותיות גלויות שמראים עם חץ, למשל: אב"),
        ("caption", "כיתוב", "text", "שורה או שתיים מתחת לתרשים"),
    ]
    prompt = ("f_strip: {\"shift\": 3, \"marks\": \"אב\" (up to 4 plain letters shown with an arrow), "
              "\"caption\": \"...\"}: the 22 letters and under them the alphabet shifted; use it with a shift cipher.")

    @classmethod
    def clean(cls, raw):
        raw = raw if isinstance(raw, dict) else {}
        errors = []
        shift = _int(raw.get("shift"))
        if shift is None or not 1 <= shift <= 21:
            errors.append("ההזזה היא 1 עד 21")
            shift = 0
        marks = "".join(ch for ch in str(raw.get("marks") or "").translate(FINALS) if ch in ALPHABET)
        marks = "".join(dict.fromkeys(marks))[:4]
        params = {"shift": shift, "marks": marks, "caption": _text(raw.get("caption"), 200)}
        return params, errors

    @classmethod
    def describe(cls, params):
        bits = [f"הזזה {params.get('shift')}"]
        if params.get("marks"):
            bits.append("מסומנות: " + " ".join(params["marks"]))
        if params.get("caption"):
            bits.append(params["caption"])
        return "; ".join(bits)

    LABEL_W = 14.0
    ROW_H = 8.0
    GAP = 6.0

    def height(self, width=TEXT_W):
        return 2 * self.ROW_H + self.GAP + self.caption_height(width)

    def draw(self, pen, x_right, y_top, width=TEXT_W):
        main, light = self.colours
        shift = self.params.get("shift") or 0
        marks = self.params.get("marks") or ""
        col = (width - self.LABEL_W) / 22
        right = x_right - self.LABEL_W
        y_plain, y_cipher = y_top, y_top + self.ROW_H + self.GAP
        pen.text(x_right, y_plain + self.ROW_H / 2 + 1.3, "גלוי", 7.5, color=SOFT)
        pen.text(x_right, y_cipher + self.ROW_H / 2 + 1.3, "מוצפן", 7.5, color=SOFT)
        for i, letter in enumerate(ALPHABET):
            x = right - (i + 1) * col
            marked = letter in marks
            pen.rect(x, y_plain, col, self.ROW_H, fill=light if marked else WHITE, stroke=INK, width=0.3)
            pen.text(x + col / 2, y_plain + self.ROW_H / 2 + 1.6, letter, 9, bold=marked, align="center")
            pen.rect(x, y_cipher, col, self.ROW_H, fill=light if marked else WHITE, stroke=main, width=0.5)
            pen.text(x + col / 2, y_cipher + self.ROW_H / 2 + 1.6, ALPHABET[(i + shift) % 22], 9, bold=marked,
                     color=main, align="center")
            if marked:
                pen.arrow(x + col / 2, y_plain + self.ROW_H + 0.6, x + col / 2, y_cipher - 0.6, width=0.7, color=main, head=1.6)
        self.caption(pen, x_right, y_cipher + self.ROW_H, width)


# ---------------------------------------------------------------- registry

FIGURES = {cls.key: cls for cls in (Grid, Chain, Strip)}


def clean(key, raw):
    cls = FIGURES.get(key)
    if cls is None:
        return {}, [f"אין תרשים {key!r}"]
    return cls.clean(raw)


def get(key, params=None, station=1):
    cls = FIGURES.get(key)
    return cls(params, station=station) if cls else None


def for_row(row):
    """The figure a `Figure` model row stands for, in its station's colour."""
    return get(row.key, row.params, station=row.station.order)


def catalogue_for_prompt():
    return "\n".join(f"    - {cls.prompt}" for cls in FIGURES.values())


PREVIEW_RIGHT, PREVIEW_TOP = 190.0, 32.0  # where the preview page puts the figure, mm


def render_pdf(figure, title=""):
    """The figure alone on an A4 page (the editor's preview)."""
    import io

    from reportlab.pdfgen import canvas as pdf_canvas

    from .toolkit import MM, PAGE_H, PAGE_W, register_fonts

    register_fonts()
    buffer = io.BytesIO()
    c = pdf_canvas.Canvas(buffer, pagesize=(PAGE_W * MM, PAGE_H * MM))
    c.setTitle(title or figure.label)
    c.setAuthor("חדרי בריחה מנייר")
    pen = Pen(c)
    pen.text(PREVIEW_RIGHT, PREVIEW_TOP - 10, title or figure.label, 12, bold=True)
    figure.draw(pen, PREVIEW_RIGHT, PREVIEW_TOP, TEXT_W)
    c.showPage()
    c.save()
    return buffer.getvalue()


def render_png(figure, dpi=170):
    """The figure as a picture (B.6.5): the same drawing, rendered from its
    PDF, so the screen shows exactly what the print will. Used by the
    experience page, the editor and the chat's proposals."""
    import pymupdf

    from .toolkit import MM

    pad = 2.0
    x1, y0 = PREVIEW_RIGHT + pad, PREVIEW_TOP - pad
    x0, y1 = PREVIEW_RIGHT - TEXT_W - pad, PREVIEW_TOP + figure.height(TEXT_W) + pad
    doc = pymupdf.open(stream=render_pdf(figure), filetype="pdf")
    try:
        pix = doc[0].get_pixmap(dpi=dpi, clip=pymupdf.Rect(x0 * MM, y0 * MM, x1 * MM, y1 * MM))
        return pix.tobytes("png")
    finally:
        doc.close()
