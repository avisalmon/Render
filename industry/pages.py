"""What the economy map (IN-2) and the profession page (IN-3) show. Derived
from the tree, the cells, the accepted findings and the latest computation;
nothing here writes, and nothing calls a model."""

from collections import Counter, defaultdict

from django.db.models import Sum

from . import access
from .models import (
    AiEffect,
    Cell,
    ComputeRun,
    DemandModel,
    DemandResult,
    EconomyNode,
    Finding,
    Flag,
    GapResult,
    MetricKind,
    Profession,
    ProgramMapping,
    Scenario,
    SupplyResult,
)

KINDS = {"profession": Profession, "node": EconomyNode}
YEARS = (2025, 2030, 2035, 2040)


class Tree:
    """The parent map of one tree, read once."""

    def __init__(self, model):
        self.model = model
        self.parent = dict(model.objects.values_list("pk", "parent_id"))
        self.children = defaultdict(list)
        for pk, par in self.parent.items():
            self.children[par].append(pk)

    def people(self, pk, employed):
        """A node's own count where it has one; otherwise the sum of its
        children's, so no one is counted twice at two levels."""
        if pk in employed:
            return employed[pk]
        return sum(self.people(c, employed) for c in self.children.get(pk, []))

    def below(self, pk):
        """pk and everything under it."""
        out, stack = [], [pk]
        while stack:
            n = stack.pop()
            out.append(n)
            stack.extend(self.children.get(n, []))
        return out


def parcels(kind, parent=None):
    """The children of parent (or the roots) as parcels: sized by what is
    under them, coloured by the share of their cells that is known."""
    model = KINDS[kind]
    tree = Tree(model)
    field = "profession_id" if kind == "profession" else "node_id"
    state = defaultdict(Counter)
    for subj, st in Cell.objects.exclude(**{field: None}).values_list(field, "state"):
        state[subj][st] += 1
    employed = _employed(kind)
    out = []
    for node in model.objects.filter(parent=parent).order_by("code"):
        under = tree.below(node.pk)
        cells = Counter()
        for pk in under:
            cells.update(state.get(pk, {}))
        total = sum(cells.values())
        known = sum(cells[s] for s in Cell.FILLED)
        people = tree.people(node.pk, employed)
        out.append({"code": node.code, "name": node.name_he or node.name_en or node.code,
                    "size": people or len(under), "people": round(people), "cells": total,
                    "known": round(known / total, 3) if total else 0.0, "leaf": not tree.children.get(node.pk)})
    return sorted(out, key=lambda p: -p["size"])


def _employed(kind):
    """The newest accepted employed count per subject."""
    field = "profession_id" if kind == "profession" else "node_id"
    newest = {}
    for subj, year, value, pref in (Finding.objects.filter(metric__key="employed_count", status=Finding.ACCEPTED)
                                    .exclude(**{field: None})
                                    .values_list(field, "year_from", "value", "preferred")):
        key = (pref, year or 0)
        if subj not in newest or key >= newest[subj][0]:
            newest[subj] = (key, value)
    return {s: v for s, (_, v) in newest.items()}


def latest_run():
    return ComputeRun.objects.filter(status=ComputeRun.DONE).first()


def baseline():
    return Scenario.objects.filter(baseline=True).first()


def source_of(finding, user):
    """What a member may see of a finding's source (spec 1.6: private
    sources are the admin's)."""
    if finding.judgement or finding.source is None:
        return {"title": "הערכה", "url": "", "tier": "", "private": False}
    s = finding.source
    if s.visibility == "private" and not access.is_admin(user):
        return {"title": "מקור פרטי", "url": "", "tier": s.tier, "private": True}
    return {"title": s.title, "url": s.url, "tier": s.tier, "private": False}


def evidence(user, **subject):
    """The newest accepted finding per metric for a subject, with its source."""
    best = {}
    for f in (Finding.objects.filter(status=Finding.ACCEPTED, **subject)
              .select_related("metric", "source").order_by("metric__key")):
        k = (f.preferred, f.year_from or 0, f.pk)
        if f.metric_id not in best or k > best[f.metric_id][0]:
            best[f.metric_id] = (k, f)
    out = []
    for _, f in sorted(best.values(), key=lambda x: x[1].metric.key):
        out.append({"metric": f.metric.name_he or f.metric.key, "key": f.metric.key, "unit": f.metric.unit,
                    "value": f.value, "low": f.low, "high": f.high, "year": f.year_from,
                    "locator": f.locator, "quote": f.quote[:300], "judgement": f.judgement,
                    "assumption": f.assumption, "source": source_of(f, user),
                    "others": Finding.objects.filter(status=Finding.ACCEPTED, metric=f.metric, **subject)
                    .exclude(pk=f.pk).count()})
    return out


# ---------------------------------------------------------------- IN-2

def node_page(node, user, year):
    tree = Tree(EconomyNode)
    under = tree.below(node.pk)
    run, scen = latest_run(), baseline()
    demand = DemandResult.objects.none()
    if run and scen:
        demand = DemandResult.objects.filter(run=run, scenario=scen, node_id__in=under, region=None, year=year)
    total = demand.aggregate(s=Sum("person_years"))["s"]
    profs = (demand.values("profession__code", "profession__name_he", "profession__name_en")
             .annotate(py=Sum("person_years"), before=Sum("before_ai")).order_by("-py")[:25])
    children = parcels("node", node)
    rolled = {}
    if run and scen:
        for child in node.children.all():
            rolled[child.code] = DemandResult.objects.filter(
                run=run, scenario=scen, node_id__in=tree.below(child.pk), region=None, year=year
            ).aggregate(s=Sum("person_years"))["s"]
    for c in children:
        c["demand"] = rolled.get(c["code"])
    cells = Cell.objects.filter(node_id__in=under)
    known = cells.filter(state__in=Cell.FILLED).count()
    return {
        "node": node, "trail": list(reversed(node.ancestors())), "children": children, "year": year,
        "years": YEARS, "demand_total": total, "professions": list(profs),
        "models": DemandModel.objects.filter(node_id__in=under).select_related("node").order_by("node__code"),
        "evidence": evidence(user, node=node), "cells": cells.count(), "known": known,
        "known_pct": round(100 * known / cells.count()) if cells.count() else None,
        "flags": Flag.objects.filter(status="open", node_id__in=under).count(), "run": run,
    }


# ---------------------------------------------------------------- IN-3

def profession_page(prof, user, year):
    run, scen = latest_run(), baseline()
    tree = Tree(Profession)
    under = tree.below(prof.pk)
    series = []
    sectors = []
    if run and scen:
        dem = defaultdict(float)
        for y, v in (DemandResult.objects.filter(run=run, scenario=scen, profession_id__in=under, region=None)
                     .values_list("year").annotate(s=Sum("person_years"))):
            dem[y] = v
        sup = defaultdict(float)
        for y, v in (SupplyResult.objects.filter(run=run, scenario=scen, profession_id__in=under, region=None,
                                                 node=None)
                     .values_list("year").annotate(s=Sum("person_years"))):
            sup[y] = v
        gap = dict(GapResult.objects.filter(run=run, scenario=scen, profession_id__in=under, region=None, node=None)
                   .values_list("year").annotate(s=Sum("gap")))
        for y in sorted(set(dem) | set(sup)):
            series.append({"year": y, "demand": round(dem.get(y, 0)), "supply": round(sup.get(y, 0)),
                           "gap": round(gap[y]) if y in gap else None})
        sectors = list(DemandResult.objects.filter(run=run, scenario=scen, profession_id__in=under, region=None,
                                                   year=year)
                       .values("node__code", "node__name_he", "node__name_en")
                       .annotate(py=Sum("person_years")).order_by("-py")[:15])
    at = next((s for s in series if s["year"] == year), None)
    exposure = next((e for e in evidence(user, profession=prof) if e["key"] == "ai_exposure"), None)
    return {
        "prof": prof, "trail": list(reversed(prof.ancestors())), "children": parcels("profession", prof),
        "year": year, "years": YEARS, "series": series, "at": at, "sectors": sectors,
        "evidence": [e for e in evidence(user, profession=prof) if e["key"] not in ("ai_exposure", "ai_effect")],
        "exposure": exposure,
        "ai_effects": AiEffect.objects.filter(profession=prof).select_related("finding__source").order_by("year"),
        "programs": ProgramMapping.objects.filter(profession=prof).select_related("study_field"),
        "skills": prof.skills.select_related("skill", "level"),
        "flags": Flag.objects.filter(status="open", profession_id__in=under).order_by("kind")[:20],
        "cells": Cell.objects.filter(profession=prof).select_related("metric", "wave"),
        "run": run, "metrics": MetricKind.objects.count(),
    }


# ---------------------------------------------------------------- IN-4

def scenarios_for(user):
    qs = Scenario.objects.order_by("-baseline", "name")
    return qs if access.is_admin(user) else qs.exclude(visibility="private")


def gap_scopes(run):
    """National, and every sector the run computed a gap for."""
    if run is None:
        return []
    ids = GapResult.objects.filter(run=run).exclude(node=None).values_list("node", flat=True).distinct()
    return list(EconomyNode.objects.filter(pk__in=ids).order_by("code"))


def gap_map(user, year, scope=None, scenario=None, limit=25):
    run = latest_run()
    scen = scenario or baseline()
    out = {"run": run, "scenario": scen, "scenarios": list(scenarios_for(user)), "scopes": gap_scopes(run),
           "scope": scope, "year": year, "years": YEARS, "shortages": [], "surpluses": [], "total": None}
    if run is None or scen is None:
        return out
    base = GapResult.objects.filter(run=run, scenario=scen, region=None, node=scope)
    by_year = defaultdict(lambda: defaultdict(float))
    for pid, y, g in base.values_list("profession_id", "year", "gap"):
        by_year[pid][y] += g
    rows = {}
    for r in (base.filter(year=year).values("profession_id", "profession__code", "profession__name_he",
                                            "profession__name_en")
              .annotate(demand=Sum("demand"), supply=Sum("supply"), gap=Sum("gap"))):
        rows[r["profession_id"]] = r
    if not rows:
        return out
    pids = list(rows)
    cov = defaultdict(list)
    for pid, c in base.filter(year=year, profession_id__in=pids).exclude(coverage=None).values_list(
            "profession_id", "coverage"):
        cov[pid].append(c)
    dem = DemandResult.objects.filter(run=run, scenario=scen, region=None, profession_id__in=pids)
    if scope is not None:
        dem = dem.filter(node_id__in=Tree(EconomyNode).below(scope.pk))
    first = min(YEARS)
    d_first = dict(dem.filter(year=first).values_list("profession_id").annotate(s=Sum("person_years")))
    ai = defaultdict(float)
    for pid, b, a in dem.filter(year=year).values_list("profession_id", "before_ai", "person_years"):
        ai[pid] += b - a
    retire = defaultdict(float)
    for pid, y, bd in SupplyResult.objects.filter(run=run, scenario=scen, region=None, node=None,
                                                  profession_id__in=pids, year__lte=year).values_list(
            "profession_id", "year", "breakdown"):
        retire[pid] += float((bd or {}).get("out:retirement", 0))
    fields = defaultdict(set)
    for pid, name in ProgramMapping.objects.filter(profession_id__in=pids).values_list(
            "profession_id", "study_field__name_he"):
        fields[pid].add(name)
    flags = Counter(Flag.objects.filter(status="open", profession_id__in=pids).values_list("profession_id",
                                                                                           flat=True))
    items = []
    for pid, r in rows.items():
        c = cov.get(pid)
        items.append({
            "code": r["profession__code"], "name": r["profession__name_he"] or r["profession__name_en"],
            "demand": round(r["demand"]), "supply": round(r["supply"]), "gap": round(r["gap"]),
            "trend": [{"year": y, "gap": round(v)} for y, v in sorted(by_year[pid].items())],
            "coverage": round(100 * min(c)) if c else None, "flags": flags.get(pid, 0),
            "growth": round(r["demand"] - d_first[pid]) if pid in d_first else None,
            "retirement": round(retire[pid]), "ai": round(ai[pid]),
            "fields": sorted(f for f in fields[pid] if f),
        })
    out["shortages"] = sorted([i for i in items if i["gap"] > 0], key=lambda i: -i["gap"])[:limit]
    out["surpluses"] = sorted([i for i in items if i["gap"] < 0], key=lambda i: i["gap"])[:limit]
    out["total"] = {"shortage": sum(i["gap"] for i in items if i["gap"] > 0),
                    "surplus": -sum(i["gap"] for i in items if i["gap"] < 0), "professions": len(items)}
    return out


# ---------------------------------------------------------------- IN-7

def _newest(metric_key):
    """{profession_id: newest accepted value} for one metric."""
    newest = {}
    for pid, year, value, pref in (Finding.objects.filter(metric__key=metric_key, status=Finding.ACCEPTED,
                                                          profession__isnull=False)
                                   .values_list("profession_id", "year_from", "value", "preferred")):
        k = (pref, year or 0)
        if pid not in newest or k >= newest[pid][0]:
            newest[pid] = (k, value)
    return {p: v for p, (_, v) in newest.items()}


def ai_page(user, year):
    from .models import AiSkillNeed, ComputeSettings
    bar = ComputeSettings.get().high_exposure
    exposure = _newest("ai_exposure")
    employed = _newest("employed_count")
    effects = {}
    for e in AiEffect.objects.filter(scenario=None, level=None).order_by("year"):
        if e.year <= year or e.profession_id not in effects:
            effects[e.profession_id] = e
    names = {p.pk: p for p in Profession.objects.filter(pk__in=set(exposure) | set(effects))}
    points = []
    for pid, x in exposure.items():
        p = names[pid]
        e = effects.get(pid)
        points.append({"code": p.code, "name": p.name_he or p.name_en, "exposure": round(x, 3),
                       "people": round(employed.get(pid, 0)), "effect": e.effect if e else None,
                       "mode": e.mode if e else "", "effect_year": e.year if e else None,
                       "high": x >= bar})
    points.sort(key=lambda r: (-r["exposure"], -r["people"]))
    run, scen = latest_run(), baseline()
    movers = []
    if run and scen:
        for r in (DemandResult.objects.filter(run=run, scenario=scen, region=None, year=year)
                  .values("profession__code", "profession__name_he", "profession__name_en")
                  .annotate(before=Sum("before_ai"), after=Sum("person_years"))):
            change = r["after"] - r["before"]
            if abs(change) >= 0.5:
                movers.append({"code": r["profession__code"],
                               "name": r["profession__name_he"] or r["profession__name_en"],
                               "before": round(r["before"]), "after": round(r["after"]), "change": round(change)})
    movers.sort(key=lambda m: m["change"])
    skills = defaultdict(float)
    if run and scen:
        stock = dict(SupplyResult.objects.filter(run=run, scenario=scen, region=None, node=None, year=year)
                     .values_list("profession_id").annotate(s=Sum("heads")))
        for n in AiSkillNeed.objects.filter(year__lte=year):
            skills[n.ai_level] += n.share * stock.get(n.profession_id, 0)
    missing = [p for p in points if p["high"] and p["effect"] is None]
    return {"year": year, "years": YEARS, "bar": bar, "points": points, "high": [p for p in points if p["high"]],
            "missing": missing, "shrink": [m for m in movers if m["change"] < 0][:15],
            "grow": [m for m in reversed(movers) if m["change"] > 0][:15],
            "skills": [{"level": lv, "name": n, "people": round(skills.get(lv, 0))}
                       for lv, n in [(1, "אוריינות AI"), (2, "AI בתוך המקצוע"), (3, "בניית AI")]],
            "run": run}
