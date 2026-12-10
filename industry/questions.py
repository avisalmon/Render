"""IN-8, asking the data (spec 5.9). The site calls no model (spec 3.3): a
member's question waits in a queue; the PC takes it with a context the site
prepares here (no model: the question's words matched to the trees, and
what the app knows about each match, as that member may see it), Claude
Code answers from that context only, and the answer lands here and is
mailed to the asker."""

import re
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from . import pages
from .models import EconomyNode, HarvestRun, Profession, Question, ResearchTask

MAX_OPEN = 5                      # a member's questions waiting at once
TAKE_MINUTES = 30                 # a take older than this goes back to the queue
MAX_TRIES = 3
PREFIXES = "הובלמשכ"              # Hebrew one-letter prefixes: "והמהנדסים" also finds "מהנדסים"
WORD = re.compile(r"[\w֐-׿]{3,}")


def _words(text):
    out = []
    for w in WORD.findall(text or ""):
        out.append(w)
        while len(w) > 3 and w[0] in PREFIXES:
            w = w[1:]
            out.append(w)
    return list(dict.fromkeys(out))[:30]


def matches(model, text, limit=6):
    words = _words(text)
    if not words:
        return []
    q = Q()
    for w in words:
        q |= Q(name_he__icontains=w) | Q(name_en__icontains=w) | Q(code=w)
    return list(model.objects.filter(q).order_by("-depth", "code")[:limit])


def context(question):
    """What the agent may answer from, as the asker may see it."""
    user = question.asker
    out = {"professions": [], "sectors": [], "overview": None}
    for p in matches(Profession, question.text):
        d = pages.profession_page(p, user, 2030)
        out["professions"].append({
            "code": p.code, "name": p.name_he or p.name_en,
            "findings": d["evidence"] + ([d["exposure"]] if d["exposure"] else []),
            "demand_supply_gap": d["series"],
            "ai_effects": [{"year": e.year, "effect_percent": e.effect, "mode": e.mode,
                            "judgement": e.judgement, "assumption": e.assumption} for e in d["ai_effects"]],
            "sectors_2030": [{"code": s["node__code"], "name": s["node__name_he"] or s["node__name_en"],
                              "person_years": round(s["py"])} for s in d["sectors"]],
        })
    for n in matches(EconomyNode, question.text):
        d = pages.node_page(n, user, 2030)
        out["sectors"].append({"code": n.code, "name": n.name_he or n.name_en, "findings": d["evidence"],
                               "demand_2030": d["demand_total"], "known_percent": d["known_pct"],
                               "professions_2030": [{"code": p["profession__code"],
                                                     "person_years": round(p["py"])} for p in d["professions"]]})
    g = pages.gap_map(user, 2030, limit=10)
    if g["total"]:
        out["overview"] = {"year": 2030, "total": g["total"],
                           "largest_shortages": [{k: s[k] for k in ("code", "name", "gap")} for s in g["shortages"]],
                           "largest_surpluses": [{k: s[k] for k in ("code", "name", "gap")} for s in g["surpluses"]]}
    return out


def open_count(user):
    return Question.objects.filter(asker=user, status__in=[Question.QUEUED, Question.ANSWERING]).count()


@transaction.atomic
def take(now=None):
    """The oldest waiting question, for the PC; a stale take is retried, and
    a question that failed three times is closed as failed."""
    now = now or timezone.now()
    stale = now - timedelta(minutes=TAKE_MINUTES)
    for q in Question.objects.filter(status=Question.ANSWERING, taken_at__lt=stale):
        q.status = Question.FAILED if q.tries >= MAX_TRIES else Question.QUEUED
        q.save(update_fields=["status"])
    q = Question.objects.filter(status=Question.QUEUED).order_by("asked_at").first()
    if q is None:
        return None
    q.status, q.taken_at, q.tries = Question.ANSWERING, now, q.tries + 1
    q.save(update_fields=["status", "taken_at", "tries"])
    return {"task": f"q{q.pk}", "kind": "question", "question": q.text, "asker_language": "he",
            "member_level": getattr(getattr(q.asker, "industry_member", None), "level", "admin"),
            "context": context(q)}


@transaction.atomic
def land(pk, payload, now=None):
    now = now or timezone.now()
    q = Question.objects.select_for_update().filter(pk=pk).first()
    if q is None or q.status not in (Question.ANSWERING, Question.QUEUED):
        return None
    answer = str(payload.get("answer") or "").strip()
    if not answer:
        q.status = Question.FAILED if q.tries >= MAX_TRIES else Question.QUEUED
        q.note = str(payload.get("note") or "no answer")[:2000]
        q.save(update_fields=["status", "note"])
        return q
    q.answer = answer[:20000]
    q.refs = [r for r in (payload.get("refs") or []) if isinstance(r, dict)][:40]
    q.sureness = payload.get("sureness") if payload.get("sureness") in ("high", "medium", "low") else ""
    q.uncovered = bool(payload.get("uncovered"))
    q.status, q.answered_at = Question.ANSWERED, now
    if q.uncovered and q.task is None:
        q.task = ResearchTask.objects.create(question=f"Asked by a member: {q.text[:900]}", channel="agent",
                                             note="a member's question the data does not cover (IN-8)")
    q.save()
    tokens = int(payload.get("tokens") or 0)
    if tokens:
        HarvestRun.objects.create(started=q.taken_at or now, finished=now, window=payload.get("window") or "",
                                  tokens_harvester=tokens, stop_reason="question", note=f"question {q.pk}")
    if q.asker.email:
        send_mail("מפת הצרכים של המשק: התשובה לשאלה שלך",
                  f"שאלת: {q.text[:300]}\n\nהתשובה מחכה כאן:\n{q.link}",
                  settings.DEFAULT_FROM_EMAIL, [q.asker.email], fail_silently=True)
    return q
