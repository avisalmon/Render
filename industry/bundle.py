"""IN-9.4: reports bundled for a meeting (spec 5.10). A member collects
professions, sectors and institutions while reading the site ("add to the
meeting"), names the meeting, and downloads one PDF: a cover with the
contents, then each report as the site prints it, for the same year and the
member's own view of the sources (a private source stays the admin's).

The collection lives in the session: it is a working list, not data.
"""
from __future__ import annotations

import io

from django.utils import timezone

KEY = "industry_bundle"
KINDS = ("profession", "node", "institution")
KIND_HE = {"profession": "מקצוע", "node": "ענף", "institution": "מוסד"}
MAX = 20


def items(session) -> list[dict]:
    return [i for i in session.get(KEY, []) if isinstance(i, dict) and i.get("kind") in KINDS][:MAX]


def add(session, kind, code) -> bool:
    if kind not in KINDS or not code:
        return False
    cur = items(session)
    if any(i["kind"] == kind and i["code"] == code for i in cur) or len(cur) >= MAX:
        return False
    session[KEY] = cur + [{"kind": kind, "code": str(code)[:40]}]
    return True


def remove(session, kind, code):
    session[KEY] = [i for i in items(session) if not (i["kind"] == kind and i["code"] == code)]


def resolve(entries) -> list[dict]:
    """Each entry with its object and name; entries whose object is gone drop out."""
    from .models import A360Institution, EconomyNode, Profession
    model = {"profession": (Profession, "code"), "node": (EconomyNode, "code"),
             "institution": (A360Institution, "a360_id")}
    out = []
    for e in entries:
        cls, field = model[e["kind"]]
        obj = cls.objects.filter(**{field: e["code"]}).first()
        if obj is None:
            continue
        name = getattr(obj, "name_he", "") or getattr(obj, "name_en", "") or getattr(obj, "name", "") or e["code"]
        out.append({**e, "obj": obj, "name": name, "kind_he": KIND_HE[e["kind"]]})
    return out


def report(entry, user, year) -> bytes:
    from . import pages, report_pdf
    obj = entry["obj"]
    if entry["kind"] == "profession":
        data = pages.profession_page(obj, user, year)
        data["chain"] = pages.chain(obj, user, data["year"])
        return report_pdf.profession(data)
    if entry["kind"] == "node":
        data = pages.node_page(obj, user, year)
        return report_pdf.sector(data, pages.gap_map(user, data["year"], scope=obj, limit=12))
    return report_pdf.institution(pages.institution_page(obj, user, year))


def cover(title, year, resolved) -> bytes:
    from .report_pdf import INK, MUTE, _open, _Sheet
    buf, c = _open(title or "industry meeting")
    s = _Sheet(c, title or "פגישה")
    s.text("חבילת דוחות לפגישה", size=10, color=MUTE, after=0)
    s.text(title or "פגישה", size=22, bold=True, after=4, leading=30)
    s.text(f"שנת היעד בכל הדוחות: {year} · הופק {timezone.localdate():%d.%m.%Y}", size=10, color=MUTE, after=14)
    s.text("תוכן", size=13, bold=True, after=6)
    for n, e in enumerate(resolved, 1):
        s.text(f"{n}. {e['kind_he']}: {e['name']}", size=11, color=INK, after=2)
    s.text("כל דוח עומד בפני עצמו, עם המקורות שלו. המספרים מהחישוב האחרון של האתר.", size=9, color=MUTE,
           after=0)
    c.save()
    return buf.getvalue()


def pdf(title, year, entries, user) -> bytes:
    import pymupdf

    resolved = resolve(entries)
    out = pymupdf.open()
    for part in [cover(title, year, resolved)] + [report(e, user, year) for e in resolved]:
        with pymupdf.open(stream=part, filetype="pdf") as doc:
            out.insert_pdf(doc)
    buf = io.BytesIO()
    out.save(buf)
    out.close()
    return buf.getvalue()
