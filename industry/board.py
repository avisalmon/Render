"""The harvest dashboard's numbers (spec 4.1), all derived from what the
data model holds. Nothing here writes, and nothing calls a model."""

import math
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Avg, Sum
from django.utils import timezone

from . import harvest
from .models import (
    Cell,
    EconomyNode,
    Finding,
    Flag,
    HarvestBudget,
    HarvestRun,
    Heartbeat,
    Profession,
    ResearchBatch,
    ResearchTask,
    ReviewItem,
    UsageSample,
    Wave,
)

IL = ZoneInfo("Asia/Jerusalem")
SILENT_AFTER = timedelta(minutes=15)  # the PC ticks every 5 minutes
STATES = [s for s, _ in Cell.STATES]
STATE_HE = {"empty": "ריק", "not_found": "חיפשנו ולא נמצא", "judgement": "הערכה", "one_source": "מקור אחד",
            "confirmed": "מאושר", "disputed": "שנוי במחלוקת"}
NOW_HE = {"running": "פועלת", "waiting_for_avi": "מחכה שתסיים", "waiting_for_window": "מחכה לחלון",
          "paused": "מושהית", "stopped": "עצרה", "silent": "שקטה"}
WINDOW_HE = {"night": "חלון הלילה", "day": "חלון היום"}
STOP_HE = {"done": "הושלמה", "time_limit": "נגמר הזמן", "turn_limit": "נגמרו הצעדים", "failure": "נכשלה",
           "bad_batch": "המנה נדחתה", "no_batch": "לא החזירה מנה", "usage_limit": "מגבלת שימוש",
           "paused": "הושהתה", "cap": "תקרה"}


def _filled(counts):
    return counts.get(Cell.ONE_SOURCE, 0) + counts.get(Cell.CONFIRMED, 0)


# ------------------------------------------------------------------ waves

def waves(today=None):
    today = today or timezone.localdate()
    out = []
    for wave in Wave.objects.all():
        counts = Counter(dict.fromkeys(STATES, 0))
        counts.update(wave.cells.values_list("state", flat=True))
        total = sum(counts.values())
        filled = _filled(counts)
        snaps = list(wave.snapshots.order_by("date"))
        line = [{"date": s.date.isoformat(), "filled": s.one_source + s.confirmed} for s in snaps]
        days_left = None
        need = wave.exit_share * total - filled
        if need <= 0:
            days_left = 0
        elif len(snaps) >= 2:
            first, last = snaps[0], snaps[-1]
            days = (last.date - first.date).days
            gained = (last.one_source + last.confirmed) - (first.one_source + first.confirmed)
            if days > 0 and gained > 0:
                days_left = math.ceil(need / (gained / days) - 1e-9)
        out.append({
            "id": wave.pk, "name": wave.name, "status": wave.status, "goal": wave.goal,
            "cells": total, "counts": dict(counts),
            "filled_pct": round(100 * filled / total) if total else 0,
            "exit_pct": round(100 * wave.exit_share), "line": line, "days_left": days_left,
        })
    return out


def headline(wave_rows):
    total = sum(w["cells"] for w in wave_rows)
    if not total:
        return "הסקר עוד לא התחיל"
    filled = sum(_filled(w["counts"]) for w in wave_rows)
    if not filled:
        return f"הסקר מתחיל: {total:,} תאים מחכים"
    return f"{round(100 * filled / total)}% מהמפה כבר ממופה"


# ------------------------------------------------------------- coverage

def _top_of(model):
    """Each node's top branch (depth 0), by walking the parent map once."""
    parent = dict(model.objects.values_list("pk", "parent_id"))
    top = {}
    for pk in parent:
        node, seen = pk, 0
        while parent.get(node) is not None and seen < 50:
            node, seen = parent[node], seen + 1
        top[pk] = node
    return top


def coverage(kind="profession"):
    model = Profession if kind == "profession" else EconomyNode
    field = "profession_id" if kind == "profession" else "node_id"
    top = _top_of(model)
    size = Counter(top.values())
    cells, known = Counter(), Counter()
    for subject, state in Cell.objects.exclude(**{field: None}).values_list(field, "state"):
        t = top.get(subject)
        cells[t] += 1
        if state in Cell.FILLED:
            known[t] += 1
    out = []
    for node in model.objects.filter(parent=None):
        n = cells[node.pk]
        out.append({"code": node.code, "name": node.name_he or node.name_en or node.code,
                    "size": size[node.pk], "cells": n, "known": round(known[node.pk] / n, 3) if n else 0.0})
    return sorted(out, key=lambda p: -p["size"])


def branch(kind, code):
    """The cells under one top branch, for the click on a parcel."""
    model = Profession if kind == "profession" else EconomyNode
    root = model.objects.filter(code=code).first()
    if root is None:
        return None, []
    field = "profession" if kind == "profession" else "node"
    top = _top_of(model)
    ids = [pk for pk, t in top.items() if t == root.pk]
    rows = (Cell.objects.filter(**{f"{field}_id__in": ids})
            .select_related("metric", "wave", field).order_by(f"{field}__code", "metric__key"))
    return root, rows


# ------------------------------------------------------------ now, window

def window(at=None):
    at = (at or timezone.now()).astimezone(IL)
    for b in harvest.budgets():
        s, e = b.start_hour, b.end_hour
        inside = (s <= at.hour < e) if s < e else (at.hour >= s or at.hour < e)
        if inside:
            end = at.replace(hour=e, minute=0, second=0, microsecond=0)
            if end <= at:
                end += timedelta(days=1)
            start = end - timedelta(hours=(e - s) % 24)
            return {"name": b.window, "name_he": WINDOW_HE.get(b.window, b.window), "until": end.strftime("%H:%M"),
                    "minutes_left": int((end - at).total_seconds() // 60), "start": start, "budget": b}
    return {"name": "", "name_he": "", "until": "", "minutes_left": 0, "start": at, "budget": None}


def now_state(at=None):
    at = at or timezone.now()
    hb = Heartbeat.objects.select_related("task").first()
    paused = HarvestBudget.objects.filter(paused=True).exists()
    if paused:
        state, reason = "paused", "הושהתה מהלוח"
    elif hb is None or at - hb.at > SILENT_AFTER:
        state, reason = "silent", ("לא שמענו מהמחשב מעולם" if hb is None else "לא שמענו מהמחשב מאז "
                                   + hb.at.astimezone(IL).strftime("%d.%m %H:%M"))
    else:
        state, reason = hb.state, hb.reason
    return {"state": state, "state_he": NOW_HE.get(state, state), "reason": reason,
            "last": hb.at.astimezone(IL).strftime("%d.%m %H:%M") if hb else "",
            "task": (hb.task.question[:140] if hb and hb.task else ""), "paused": paused}


# ----------------------------------------------------------------- tokens

def tokens_by_hour(at=None):
    at = (at or timezone.now()).astimezone(IL)
    since = at - timedelta(hours=24)
    hours = {h: {"h": h, "machine": 0, "other": 0} for h in range(24)}
    for s in UsageSample.objects.filter(start__gte=since, start__lte=at):
        h = hours[s.start.astimezone(IL).hour]
        h["machine"] += s.harvester
        h["other"] += max(s.all_tokens - s.harvester, 0)
    return [hours[h] for h in range(24)]


def tokens_by_day(at=None, days=28):
    at = (at or timezone.now()).astimezone(IL)
    first = (at - timedelta(days=days - 1)).date()
    out = {first + timedelta(days=i): {"date": (first + timedelta(days=i)).isoformat(), "machine": 0, "other": 0}
           for i in range(days)}
    start = datetime.combine(first, datetime.min.time(), tzinfo=IL)
    for s in UsageSample.objects.filter(start__gte=start):
        d = out.get(s.start.astimezone(IL).date())
        if d:
            d["machine"] += s.harvester
            d["other"] += max(s.all_tokens - s.harvester, 0)
    return list(out.values())


def week(at=None):
    at = at or timezone.now()
    agg = UsageSample.objects.filter(start__gte=at - timedelta(days=7)).aggregate(m=Sum("harvester"),
                                                                                    a=Sum("all_tokens"))
    m, a = agg["m"] or 0, agg["a"] or 0
    share = max((b.weekly_share for b in harvest.budgets()), default=0.35)
    hb = Heartbeat.objects.filter(plan__isnull=False).order_by("-at").first()
    return {"machine": m, "all": a, "share_pct": round(100 * m / a) if a else 0, "limit_pct": round(100 * share),
            "plan": hb.plan if hb else None, "plan_at": hb.at if hb else None}


def in_window(win):
    if not win["start"]:
        return 0
    return UsageSample.objects.filter(start__gte=win["start"]).aggregate(m=Sum("harvester"))["m"] or 0


# --------------------------------------------------------------- pipeline

def pipeline(at=None):
    at = at or timezone.now()
    since = at - timedelta(days=7)
    tasks = ResearchTask.objects
    batches = ResearchBatch.objects.filter(received_at__gte=since)
    return {
        "open": tasks.filter(status=ResearchTask.OPEN).exclude(assigned_to=harvest.PARKED).count(),
        "running": tasks.filter(status=ResearchTask.RUNNING).count(),
        "parked": tasks.filter(assigned_to=harvest.PARKED).count(),
        "checking": batches.filter(status__in=[ResearchBatch.RECEIVED, ResearchBatch.CHECKED]).count(),
        "sent_back": batches.filter(status=ResearchBatch.FAILED).count(),
        "landed_batches": batches.filter(status=ResearchBatch.LANDED).count(),
        "landed_findings": batches.filter(status=ResearchBatch.LANDED).aggregate(n=Sum("findings_count"))["n"] or 0,
        "review": ReviewItem.objects.filter(status="open").count(),
        "oldest_review": (ReviewItem.objects.filter(status="open").order_by("opened_at")
                          .values_list("opened_at", flat=True).first()),
    }


def quality():
    acc = Finding.objects.filter(status=Finding.ACCEPTED)
    total = acc.count()
    judged = acc.filter(judgement=True).count()
    tiers = Counter(acc.filter(judgement=False).exclude(source=None).values_list("source__tier", flat=True))
    flags = Counter(Flag.objects.filter(status="open").values_list("kind", flat=True))
    second = ResearchBatch.objects.exclude(second_reading_pass=None).aggregate(p=Avg("second_reading_pass"))["p"]
    years = [y for y in acc.values_list("year_from", flat=True) if y]
    return {"findings": total, "judgement_pct": round(100 * judged / total) if total else 0,
            "tiers": dict(sorted(tiers.items())), "flags": dict(flags.most_common()),
            "second_pct": round(100 * second) if second is not None else None,
            "newest_year": max(years) if years else None, "oldest_year": min(years) if years else None}


def runs(limit=25):
    out = []
    for r in HarvestRun.objects.select_related("task")[:limit]:
        out.append({"at": r.started.astimezone(IL).strftime("%d.%m %H:%M"), "window": WINDOW_HE.get(r.window, r.window),
                    "task": r.task.question[:110] if r.task else "", "landed": r.landed,
                    "k": round(r.tokens_harvester / 1000), "stop": STOP_HE.get(r.stop_reason, r.stop_reason),
                    "minutes": round((r.finished - r.started).total_seconds() / 60) if r.finished else None})
    return out


def everything(at=None):
    at = at or timezone.now()
    wv = waves()
    win = window(at)
    return {
        "headline": headline(wv), "now": now_state(at), "window": {k: v for k, v in win.items()
                                                                  if k not in ("start", "budget")},
        "window_used_fmt": f"{in_window(win):,}",
        "window_cap_fmt": f"{win['budget'].cap_per_window if win['budget'] else 0:,}",
        "week": week(at), "waves": wv, "coverage": {"profession": coverage("profession"), "node": coverage("node")},
        "hours": tokens_by_hour(at), "days": tokens_by_day(at), "pipeline": pipeline(at), "quality": quality(),
        "runs": runs(), "budgets": harvest.budgets(),
    }


def results():
    """What the harvest already knows, as numbers (the board's "what is
    known" row): the supply stocks the accepted counts became, the latest
    computation, and what the first gap still waits for."""
    from django.db.models import Max, Sum

    from .models import ComputeRun, DemandModel, GapResult, SupplyStock
    nat = SupplyStock.objects.filter(node=None, region=None, population_group=None, level=None)
    year = nat.aggregate(y=Max("year"))["y"]
    out = {"stocks": SupplyStock.objects.count(), "year": year, "professions": 0, "employed": None, "top": [],
           "run": ComputeRun.objects.filter(status=ComputeRun.DONE).order_by("-started_at").first(),
           "models": DemandModel.objects.filter(status=DemandModel.ACTIVE).count(), "gaps": 0, "waiting": []}
    if year:
        at = nat.filter(year=year)
        out["professions"] = at.values("profession").distinct().count()
        out["employed"] = round(at.aggregate(s=Sum("heads"))["s"] or 0)
        out["top"] = [{"code": s.profession.code, "name": s.profession.name_he or s.profession.name_en,
                       "heads": round(s.heads)} for s in at.select_related("profession").order_by("-heads")[:8]]
    if out["run"]:
        out["gaps"] = GapResult.objects.filter(run=out["run"], node=None, region=None).values(
            "profession").distinct().count()
    if not out["models"]:
        out["waiting"].append("מודלי ביקוש: אין עדיין אף מודל פעיל, ולכן אין ביקוש ואין פער")
    if not out["stocks"]:
        out["waiting"].append("מספרי מועסקים: עוד לא נחתו")
    return out
