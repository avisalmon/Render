"""IN-9.1: any table to Excel (spec 5.10). CSV with a byte-order mark opens in
Excel with Hebrew intact, so no new library. Every file starts with what it
is, its date, its scenario and where its numbers come from."""

import csv
import io

from django.http import HttpResponse
from django.utils import timezone


def csv_response(filename, title, meta, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([title])
    w.writerow(["הופק", timezone.localtime().strftime("%d.%m.%Y %H:%M")])
    for k, v in meta:
        w.writerow([k, v])
    w.writerow([])
    w.writerow(header)
    for r in rows:
        w.writerow(["" if v is None else v for v in r])
    resp = HttpResponse("﻿" + buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


def edition_of(run):
    """The edition a run was frozen as, if any (IN-10.1)."""
    from .models import Edition
    return Edition.objects.filter(run=run).first() if run else None


def _run_meta(run, scenario):
    ed = edition_of(run)
    return [("חישוב", run.started_at.strftime("%d.%m.%Y") if run else "אין"),
            ("מהדורה", ed.name if ed else "לא הוקפא כמהדורה"),
            ("תרחיש", scenario.name if scenario else ""),
            ("מקור המספרים", "מודלי הביקוש וההיצע של החישוב; לכל מספר המקור שלו בדף המקצוע באתר")]


def gaps(data):
    rows = []
    for side, items in (("מחסור", data["shortages"]), ("עודף", data["surpluses"])):
        for g in items:
            rows.append([side, g["code"], g["name"], g["demand"], g["supply"], g["gap"], g["growth"],
                         g["retirement"], g["ai"], g["coverage"], g["flags"], "; ".join(g["fields"]),
                         g.get("with_plan")])
    scope = data["scope"]
    meta = _run_meta(data["run"], data["scenario"]) + [
        ("שנה", data["year"]), ("היקף", f"{scope.code} {scope.name_he or scope.name_en}" if scope else "המשק כולו"),
        ("רמה", data["level"].name_he if data.get("level") else "כל הרמות")]
    return csv_response(f"industry-gaps-{data['year']}.csv", "מפת הפערים", meta,
                        ["צד", "קוד", "מקצוע", "ביקוש", "היצע", "פער", "גידול בביקוש", "פרישה", "השפעת AI",
                         "כיסוי %", "דגלים", "תחומי לימוד", "פער עם התוכניות"], rows)


def ai(data):
    rows = [[p["code"], p["name"], p["exposure"], p["people"] or None, p["effect"], p["effect_year"], p["mode"],
             "כן" if p["high"] else ""] for p in data["points"]]
    return csv_response(f"industry-ai-{data['year']}.csv", "המשק מול הבינה המלאכותית",
                        [("שנה", data["year"]), ("סף חשיפה גבוהה", data["bar"]),
                         ("מקור המספרים", "מדדי החשיפה וההשפעה המאושרים; המקור של כל אחד בדף המקצוע באתר")],
                        ["קוד", "מקצוע", "חשיפה", "עובדים", "השפעה %", "עד שנה", "אופן", "חשיפה גבוהה"], rows)


def profession(data):
    prof = data["prof"]
    rows = [["חישוב", s["year"], "ביקוש", s["demand"], "", ""] for s in data["series"]]
    rows += [["חישוב", s["year"], "היצע", s["supply"], "", ""] for s in data["series"]]
    rows += [["חישוב", s["year"], "פער", s["gap"], "", ""] for s in data["series"] if s["gap"] is not None]
    for e in data["evidence"] + ([data["exposure"]] if data["exposure"] else []):
        src = "הערכה: " + e["assumption"] if e["judgement"] else e["source"]["title"]
        rows.append(["ממצא", e["year"], e["metric"], e["value"], src, e["locator"]])
    return csv_response(f"industry-{prof.code}.csv", f"{prof.code} {prof.name_he or prof.name_en}",
                        _run_meta(data["run"], None),
                        ["סוג", "שנה", "מדד", "ערך", "מקור", "מיקום במקור"], rows)
