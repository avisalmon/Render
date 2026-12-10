"""IN-9.2: a profession on paper (spec 5.10). One A4 report a person can
hand to someone who will never open the site: the numbers for the chosen
year, demand against supply over the years as a chart, the AI picture,
every number that rests on research with its source, the study fields that
feed the profession, and what is still in doubt.

Drawn with ReportLab and Heebo, the way academia360 draws its letter (a
reference, not an import; rule 2): Hebrew is wrapped on the logical text,
reordered with python-bidi and drawn right-aligned. A private source is
named only to the admin, because the data comes from pages.profession_page
with the asker's user.
"""

import io

from bidi.algorithm import get_display
from django.conf import settings
from django.utils import timezone

FONT_REGULAR = settings.BASE_DIR / "static" / "fonts" / "Heebo_400Regular.ttf"
FONT_BOLD = settings.BASE_DIR / "static" / "fonts" / "Heebo_700Bold.ttf"

PILOT = "אתר פיילוט שנבנה על ידי אבי סלמון · אינו אתר רשמי של הממשלה או של מוסד כלשהו"

# The atlas, on paper.
INK = (0.075, 0.141, 0.180)
MUTE = (0.310, 0.388, 0.439)
BROWN = (0.659, 0.333, 0.106)
MAG = (0.839, 0.071, 0.494)
KNOWN = (0.373, 0.561, 0.243)
LINE = (0.847, 0.827, 0.741)

MODES_HE = {"augments": "מסייע", "automates": "מחליף", "mixed": "מעורב"}


def _fonts():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    if "Heebo" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Heebo", str(FONT_REGULAR)))
        pdfmetrics.registerFont(TTFont("Heebo-Bold", str(FONT_BOLD)))


def _v(text):
    return get_display(str(text or ""), base_dir="R")


def _n(x):
    if x is None:
        return "לא ידוע"
    return f"{round(x):,}"


class _Sheet:
    W, H, M = 595.27, 841.89, 48

    def __init__(self, c, title):
        self.c, self.title, self.page, self.y = c, title, 0, 0
        self.begin()

    @property
    def right(self):
        return self.W - self.M

    @property
    def width(self):
        return self.W - 2 * self.M

    def begin(self):
        c = self.c
        if self.page:
            c.showPage()
        self.page += 1
        c.setStrokeColorRGB(*BROWN)
        c.setLineWidth(2.5)
        c.line(self.M, self.H - self.M + 14, self.right, self.H - self.M + 14)
        c.setFont("Heebo", 8)
        c.setFillColorRGB(*MUTE)
        c.drawRightString(self.right, self.M - 22, _v(PILOT))
        c.drawString(self.M, self.M - 22, f"{self.page}")
        if self.page > 1:
            c.drawRightString(self.right, self.H - self.M + 20, _v(self.title))
        c.setFillColorRGB(*INK)
        self.y = self.H - self.M

    def need(self, h):
        if self.y - h < self.M:
            self.begin()

    def wrap(self, text, font, size, width):
        from reportlab.pdfbase import pdfmetrics

        lines, cur = [], ""
        for word in str(text).split():
            cand = f"{cur} {word}".strip()
            if not cur or pdfmetrics.stringWidth(cand, font, size) <= width:
                cur = cand
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
        return lines

    def text(self, text, size=10.5, bold=False, color=INK, indent=0, after=3, leading=None):
        font = "Heebo-Bold" if bold else "Heebo"
        leading = leading or size * 1.45
        self.c.setFont(font, size)
        self.c.setFillColorRGB(*color)
        for line in self.wrap(text, font, size, self.width - indent):
            self.need(leading)
            self.y -= leading
            self.c.drawRightString(self.right - indent, self.y, _v(line))
        self.y -= after
        self.c.setFillColorRGB(*INK)

    def heading(self, text):
        self.need(40)
        self.y -= 12
        self.text(text, size=13, bold=True, color=BROWN, after=2)
        self.c.setStrokeColorRGB(*LINE)
        self.c.setLineWidth(0.8)
        self.c.line(self.M, self.y, self.right, self.y)
        self.y -= 6

    def table(self, header, rows, widths):
        """Columns from the right; widths are fractions of the line."""
        lead = 15
        xs, x = [], self.right
        for f in widths:
            xs.append(x)
            x -= f * self.width
        for i, row in enumerate([header] + rows):
            self.need(lead + 2)
            self.y -= lead
            self.c.setFont("Heebo-Bold" if i == 0 else "Heebo", 9.5)
            self.c.setFillColorRGB(*(MUTE if i == 0 else INK))
            for cell, xr, f in zip(row, xs, widths):
                s = self.wrap(cell, "Heebo", 9.5, f * self.width - 6)[0]
                self.c.drawRightString(xr - 3, self.y, _v(s))
            if i == 0:
                self.c.setStrokeColorRGB(*LINE)
                self.c.line(self.M, self.y - 4, self.right, self.y - 4)
        self.y -= 6
        self.c.setFillColorRGB(*INK)

    def chart(self, series):
        """Demand and supply over the years, left to right like the site."""
        pts = [s for s in series if s["demand"] or s["supply"]]
        if len(pts) < 2:
            return
        h, c = 150, self.c
        self.need(h + 34)
        top = self.y - 10
        base = top - h
        left, right = self.M + 40, self.right - 10
        top_v = max(max(s["demand"], s["supply"]) for s in pts) or 1
        step = _nice(top_v / 4)
        hi = step * 4 if step * 4 >= top_v else step * 5
        ticks = int(round(hi / step))
        y0, y1 = pts[0]["year"], pts[-1]["year"]

        def px(y):
            return left + (right - left) * (y - y0) / ((y1 - y0) or 1)

        def py(v):
            return base + h * v / hi

        c.setStrokeColorRGB(*LINE)
        c.setLineWidth(0.6)
        c.setFont("Heebo", 8)
        c.setFillColorRGB(*MUTE)
        for k in range(ticks + 1):
            v = step * k
            c.line(left, py(v), right, py(v))
            c.drawRightString(left - 4, py(v) - 3, f"{round(v):,}")
        for s in pts:
            if s["year"] % 5 == 0 or s in (pts[0], pts[-1]):
                c.drawCentredString(px(s["year"]), base - 12, str(s["year"]))
        for key, col in (("supply", KNOWN), ("demand", MAG)):
            c.setStrokeColorRGB(*col)
            c.setLineWidth(2)
            p = c.beginPath()
            p.moveTo(px(pts[0]["year"]), py(pts[0][key]))
            for s in pts[1:]:
                p.lineTo(px(s["year"]), py(s[key]))
            c.drawPath(p, stroke=1, fill=0)
        # legend, right-aligned like the page
        c.setFont("Heebo", 9)
        for i, (label, col) in enumerate((("ביקוש", MAG), ("היצע", KNOWN))):
            x = self.right - i * 70
            c.setFillColorRGB(*col)
            c.rect(x - 10, top + 2, 10, 4, stroke=0, fill=1)
            c.setFillColorRGB(*INK)
            c.drawRightString(x - 14, top, _v(label))
        self.y = base - 26
        c.setFillColorRGB(*INK)


def _edition(run):
    from .exports import edition_of
    ed = edition_of(run)
    return f" · מהדורה: {ed.name}" if ed else ""


def _nice(x):
    """A round step for the chart's axis: 1, 2 or 5 times a power of ten."""
    import math

    p = 10 ** math.floor(math.log10(x)) if x > 0 else 1
    return next(m * p for m in (1, 2, 5, 10) if m * p >= x)


def _source_line(e):
    if e["judgement"]:
        return "הערכה: " + (e["assumption"] or "")
    src = e["source"] or {}
    return src.get("title") or ""


def _open(title_en):
    from reportlab.pdfgen import canvas as rl_canvas

    _fonts()
    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(_Sheet.W, _Sheet.H))
    c.setTitle(title_en)
    return buf, c


def sector(data, gaps):
    """The PDF bytes of a sector report, from pages.node_page and the gap map
    scoped to the sector (IN-9.3)."""
    node, year, run = data["node"], data["year"], data["run"]
    name = node.name_he or node.name_en or node.code
    buf, c = _open(f"{node.code} {node.name_en or node.code}")
    s = _Sheet(c, f"{node.code} {name}")

    s.text("דוח ענף · ביקוש מול היצע", size=10, color=MUTE, after=0)
    s.text(name, size=22, bold=True, after=0, leading=30)
    trail = " / ".join(a.name_he or a.name_en or a.code for a in data["trail"])
    s.text(f"קוד {node.code}" + (f" · {trail}" if trail else ""), size=10, color=MUTE, after=0)
    computed = run.started_at.strftime("%d.%m.%Y") if run else "עוד לא חושב"
    s.text(f"הופק {timezone.localtime().strftime('%d.%m.%Y')} · חישוב {computed}{_edition(run)} · תרחיש הבסיס",
           size=9, color=MUTE, after=6)

    s.heading(f"בשנת {year}")
    known = f"{data['known_pct']}%" if data["known_pct"] is not None else "לא ידוע"
    s.table(["ביקוש בענף", "ידוע מהמחקר", "ספקות פתוחים"],
            [[_n(data["demand_total"]), known, str(data["flags"])]], [0.34, 0.33, 0.33])
    s.text("ביקוש בשנות אדם, בכל המקצועות שבענף.", size=9, color=MUTE)

    s.heading("המחסור הגדול בענף")
    if gaps["shortages"]:
        s.table(["מקצוע", "ביקוש", "היצע", "מחסור"],
                [[g["name"], _n(g["demand"]), _n(g["supply"]), _n(g["gap"])] for g in gaps["shortages"]],
                [0.46, 0.18, 0.18, 0.18])
    else:
        s.text("אין מחסור מחושב בענף לשנה הזו.", color=MUTE)
    if gaps["surpluses"]:
        s.heading("עודף")
        s.table(["מקצוע", "ביקוש", "היצע", "עודף"],
                [[g["name"], _n(g["demand"]), _n(g["supply"]), _n(-g["gap"])] for g in gaps["surpluses"]],
                [0.46, 0.18, 0.18, 0.18])

    if data["professions"]:
        s.heading("המקצועות הגדולים בענף")
        s.table(["מקצוע", "קוד", "ביקוש"],
                [[p["profession__name_he"] or p["profession__name_en"] or "", p["profession__code"], _n(p["py"])]
                 for p in data["professions"][:15]], [0.56, 0.16, 0.28])

    rows = [[ch["name"], _n(ch.get("demand"))] for ch in data["children"]]
    if rows:
        s.heading("תתי ענפים")
        s.table(["ענף", "ביקוש"], rows, [0.7, 0.3])

    s.heading("על מה המספרים נשענים")
    if data["evidence"]:
        s.table(["מדד", "ערך", "שנה", "מקור"],
                [[e["metric"], _val(e["value"]), str(e["year"] or ""), _source_line(e)] for e in data["evidence"]],
                [0.30, 0.14, 0.10, 0.46])
    else:
        s.text("עוד אין ממצאים מאושרים לענף עצמו. המספרים נשענים על הממצאים של המקצועות שבו.", color=MUTE)

    c.save()
    return buf.getvalue()


def institution(data):
    """The PDF bytes of an institution report, from pages.institution_page (IN-5.2)."""
    inst, year = data["inst"], data["year"]
    buf, c = _open(f"{inst.name_en or inst.a360_id}")
    s = _Sheet(c, inst.name_he)

    s.text("דוח מוסד · המשק מנקודת המבט שלו", size=10, color=MUTE, after=0)
    s.text(inst.name_he, size=22, bold=True, after=0, leading=30)
    where = " · ".join(x for x in [inst.city, inst.region.name_he if inst.region else ""] if x)
    s.text(where or " ", size=10, color=MUTE, after=0)
    s.text(f"הופק {timezone.localtime().strftime('%d.%m.%Y')} · נקרא מ־Academia360 "
           f"{inst.pulled_at.strftime('%d.%m.%Y')}", size=9, color=MUTE, after=6)

    s.heading(f"בשנת {year}")
    s.table(["תוכניות לימוד", "בוגרים בשנה", "מחסורים שהתחומים שלו מזינים"],
            [[str(data["programs"]), _n(data["graduates"]) if data["graduates"] else "עוד לא נספרו",
              str(len(data["shortages"]))]], [0.3, 0.3, 0.4])

    s.heading("לאן הבוגרים הולכים")
    if data["professions"]:
        s.table(["מקצוע", "בוגרים בשנה", "הפער"],
                [[p["name"], _n(p["people"]) if p["people"] else f"{p['share']:.0%} מהתחום",
                  ("מחסור " + _n(p["gap"])) if (p["gap"] or 0) > 0 else ("עודף" if (p["gap"] or 0) < 0 else
                                                                         ("לא מחושב" if p["gap"] is None else "איזון"))]
                 for p in data["professions"][:20]], [0.56, 0.2, 0.24])
    else:
        s.text("עוד לא נחקר לאן בוגרי התחומים שלו הולכים.", color=MUTE)

    if data["shortages"]:
        s.heading("מחסורים שהוא יכול לתת להם מענה")
        s.table(["מקצוע", "מחסור"], [[p["name"], _n(p["gap"])] for p in data["shortages"]], [0.7, 0.3])

    if data["ai"]:
        s.heading("רמות AI שהבוגרים יצטרכו")
        names = {1: "אוריינות AI", 2: "AI במקצוע", 3: "בונים AI"}
        s.table(["רמה", "בוגרים", "שיעור"], [[names.get(a["level"], str(a["level"])), _n(a["people"]),
                                             f"{a['pct']}%" if a["pct"] is not None else ""] for a in data["ai"]],
                [0.5, 0.25, 0.25])

    if data["managed"]:
        s.heading("תוכניות שנלקחו כאן מול פערים")
        s.table(["תוכנית", "מקצוע", "יעד בשנה", "מצב"],
                [[m.name, m.profession.name_he or m.profession.name_en, _n(m.target_per_year), m.get_status_display()]
                 for m in data["managed"]], [0.36, 0.3, 0.14, 0.2])

    s.heading("התוכניות לפי תחום")
    if data["fields"]:
        s.table(["תחום", "תוכניות", "בוגרים"],
                [[f["field"].name_he, str(len(f["programs"])), _n(f["graduates"]) if f["graduates"] else ""]
                 for f in data["fields"]], [0.6, 0.15, 0.25])
    else:
        s.text("עוד לא נקראו תוכניות של המוסד הזה.", color=MUTE)
    c.save()
    return buf.getvalue()


def _val(v):
    if isinstance(v, (int, float)) and abs(v) >= 100:
        return f"{v:,.0f}"
    return f"{v:g}" if isinstance(v, (int, float)) else str(v)


def profession(data):
    """The PDF bytes of a profession report, from pages.profession_page."""
    prof, year, at, run = data["prof"], data["year"], data["at"], data["run"]
    name = prof.name_he or prof.name_en
    buf, c = _open(f"{prof.code} {prof.name_en or prof.code}")
    s = _Sheet(c, f"{prof.code} {name}")

    s.text("דוח מקצוע · ביקוש מול היצע", size=10, color=MUTE, after=0)
    s.text(name, size=22, bold=True, after=0, leading=30)
    trail = " / ".join(a.name_he or a.name_en or a.code for a in data["trail"])
    s.text(f"קוד {prof.code}" + (f" · {trail}" if trail else ""), size=10, color=MUTE, after=0)
    made = timezone.localtime().strftime("%d.%m.%Y")
    computed = run.started_at.strftime("%d.%m.%Y") if run else "עוד לא חושב"
    s.text(f"הופק {made} · חישוב {computed}{_edition(run)} · תרחיש הבסיס", size=9, color=MUTE, after=6)

    s.heading(f"בשנת {year}")
    if at:
        gap = at["gap"]
        if gap is None:
            side = "עוד לא מחושב"
        else:
            side = "מחסור" if gap > 0 else ("עודף" if gap < 0 else "איזון")
        s.table(["ביקוש", "היצע", "פער", "מה זה אומר"],
                [[_n(at["demand"]), _n(at["supply"]), _n(abs(gap) if gap is not None else None), side]],
                [0.22, 0.22, 0.22, 0.34])
        s.text("ביקוש והיצע בשנות אדם. פער חיובי הוא מחסור: יותר משרות מאנשים שמתאימים להן.",
               size=9, color=MUTE)
    else:
        s.text("לשנה הזו עוד אין חישוב למקצוע הזה. המספרים יגיעו כשהמחקר יכסה אותו.", color=MUTE)

    if data["series"]:
        s.heading("לאורך השנים")
        s.chart(data["series"])
        rows = [[str(r["year"]), _n(r["demand"]), _n(r["supply"]), _n(r["gap"])]
                for r in data["series"] if r["year"] in data["years"]]
        if rows:
            s.table(["שנה", "ביקוש", "היצע", "פער"], rows, [0.16, 0.28, 0.28, 0.28])

    s.heading("בינה מלאכותית")
    exp = data["exposure"]
    if exp:
        s.text(f"מדד חשיפה {exp['value']:.2f} (מקור: {_source_line(exp)})")
    effects = list(data["ai_effects"])
    for a in effects:
        way = "עלייה" if a.effect > 0 else "ירידה"
        s.text(f"עד {a.year}: {way} של {abs(a.effect):g}% בביקוש ({MODES_HE.get(a.mode, a.mode)})", indent=10)
    if not exp and not effects:
        s.text("עוד לא נחקר.", color=MUTE)

    s.heading("על מה המספרים נשענים")
    if data["evidence"]:
        rows = []
        for e in data["evidence"]:
            rows.append([e["metric"], _val(e["value"]), str(e["year"] or ""), _source_line(e)])
        s.table(["מדד", "ערך", "שנה", "מקור"], rows, [0.30, 0.14, 0.10, 0.46])
    else:
        s.text("עוד אין ממצאים מאושרים למקצוע הזה.", color=MUTE)

    programs = list(data["programs"])
    if programs:
        s.heading("מאיפה מגיעים אליו")
        seen = []
        for p in programs:
            label = p.study_field.name_he or p.study_field.name_en
            if label not in seen:
                seen.append(label)
        s.text(" · ".join(seen))

    flags = list(data["flags"])
    if flags:
        s.heading("מה עוד בספק")
        for f in flags:
            s.text("• " + f.message, size=9.5, indent=6)

    c.save()
    return buf.getvalue()
