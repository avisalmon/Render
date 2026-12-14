"""What the economy map (IN-2) and the profession page (IN-3) show. Derived
from the tree, the cells, the accepted findings and the latest computation;
nothing here writes, and nothing calls a model."""

from collections import Counter, defaultdict

from django.db.models import Q, Sum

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


TIER_RANK = {"A": 0, "B": 1, "C": 2, "D": 3}
ADDITIVE_UNITS = {"people", "person_years", "count"}
KNOWN_YEARS = 3
UNIT_HE = {"people": "אנשים", "person_years": "שנות אדם", "ratio": "יחס", "share": "שיעור"}


def reference(findings):
    """The one number to stand on (Avi 2026-12-14): the preferred finding, else
    a sourced one by best tier, else a judgement; the newest of equals."""
    def rank(f):
        tier = TIER_RANK.get(f.source.tier, 9) if (f.source_id and not f.judgement) else 10
        return (not f.preferred, tier, -f.pk)
    return min(findings, key=rank)


def known_table(node, user):
    """IN-1.24, "what is known": for each metric, the sector and its parts
    by year, one reference value each, and whether the parts add up to the
    whole. A part is the highest node below the sector that has a number,
    so no one is counted at two levels of the tree."""
    tree = Tree(EconomyNode)
    under = tree.below(node.pk)
    found = (Finding.objects.filter(status=Finding.ACCEPTED, node_id__in=under, profession=None, study_field=None,
                                    region=None, level=None, population_group=None, skill=None)
             .exclude(year_from=None).select_related("metric", "source", "node"))
    by = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))   # metric -> node -> year -> findings
    metrics = {}
    for f in found:
        by[f.metric_id][f.node_id][f.year_from].append(f)
        metrics[f.metric_id] = f.metric
    out = []
    for mid, nodes in sorted(by.items(), key=lambda kv: metrics[kv[0]].key):
        metric = metrics[mid]
        years = sorted({y for ys in nodes.values() for y in ys})[-KNOWN_YEARS:]
        parts = [n for n in nodes if n != node.pk and not any(
            a in nodes for a in _ancestors_between(tree, n, node.pk))]
        objs = {n.pk: n for n in EconomyNode.objects.filter(pk__in=list(nodes))}
        notes, rows = [], []
        order = ([node.pk] if node.pk in nodes else []) + sorted((n for n in nodes if n != node.pk),
                                                                 key=lambda n: objs[n].code)
        for nid in order:
            cells = []
            for y in years:
                fs = nodes[nid].get(y)
                if not fs:
                    cells.append(None)
                    continue
                ref = reference(fs)
                src = source_of(ref, user)
                cells.append({"value": ref.value, "preferred": ref.preferred, "judgement": ref.judgement,
                              "tier": src["tier"], "others": len(fs) - 1, "id": ref.pk})
                if ref.preferred or ref.judgement or len(fs) > 1:
                    notes.append({"node": objs[nid], "year": y, "value": ref.value, "source": src,
                                  "why": ref.preferred_reason or ref.assumption,
                                  "others": sorted({o.value for o in fs if o.pk != ref.pk})})
            rows.append({"node": objs[nid], "whole": nid == node.pk, "part": nid in parts, "cells": cells,
                         "indent": 0 if nid == node.pk else
                         1 + sum(a in nodes for a in _ancestors_between(tree, nid, node.pk))})
        check = []
        if metric.unit in ADDITIVE_UNITS and node.pk in nodes and len(parts) > 1:
            for i, y in enumerate(years):
                whole = rows[0]["cells"][i]
                vals = [r["cells"][i] for r in rows if r["part"]]
                if whole is None or any(v is None for v in vals):
                    check.append(None)
                    continue
                total = sum(v["value"] for v in vals)
                check.append({"sum": total, "diff_pct": round(100 * (total - whole["value"]) / whole["value"], 1)})
        out.append({"metric": metric, "unit_he": UNIT_HE.get(metric.unit, ""), "years": years, "rows": rows,
                    "check": check,
                    "check_any": any(c is not None for c in check), "notes": notes})
    return out


def _ancestors_between(tree, pk, top):
    """The nodes strictly between pk and top in the tree."""
    out, cur = [], tree.parent.get(pk)
    while cur is not None and cur != top:
        out.append(cur)
        cur = tree.parent.get(cur)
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
        "known_table": known_table(node, user),
        "known_pct": round(100 * known / cells.count()) if cells.count() else None,
        "flags": Flag.objects.filter(status="open", node_id__in=under).count(), "run": run,
    }


# ---------------------------------------------------------------- IN-3

def profession_series(run, scen, under):
    """Demand, supply and gap by year for a profession and those under it,
    nationally (the profession page and the what-if read the same)."""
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
    return [{"year": y, "demand": round(dem.get(y, 0)), "supply": round(sup.get(y, 0)),
             "gap": round(gap[y]) if y in gap else None} for y in sorted(set(dem) | set(sup))]


def profession_split(run, scen, under, year, by):
    """The year's demand, supply and gap of a profession split by level or
    by region (IN-3.3). By level the scope is national; by region each row
    is the region's own (indicative: people move)."""
    from .models import Level, Region
    field = {"level": "level", "region": "region"}[by]
    nat = {"region": None} if by == "level" else {}
    dem = defaultdict(float)
    q = DemandResult.objects.filter(run=run, scenario=scen, profession_id__in=under, year=year, **nat)
    for k, v in q.exclude(**{field: None}).values_list(field).annotate(s=Sum("person_years")):
        dem[k] = v
    sup = defaultdict(float)
    q = SupplyResult.objects.filter(run=run, scenario=scen, profession_id__in=under, year=year, node=None, **nat)
    for k, v in q.exclude(**{field: None}).values_list(field).annotate(s=Sum("person_years")):
        sup[k] = v
    q = GapResult.objects.filter(run=run, scenario=scen, profession_id__in=under, year=year, node=None, **nat)
    gap = dict(q.exclude(**{field: None}).values_list(field).annotate(s=Sum("gap")))
    keys = set(dem) | set(sup) | set(gap)
    if not keys:
        return []
    model = Level if by == "level" else Region
    names = {o.pk: o for o in model.objects.filter(pk__in=keys)}
    rows = [{"what": names.get(k), "demand": round(dem[k]) if k in dem else None,
             "supply": round(sup[k]) if k in sup else None, "gap": round(gap[k]) if k in gap else None}
            for k in keys]
    order = (lambda r: getattr(r["what"], "order", 0)) if by == "level" else (lambda r: -(r["gap"] or 0))
    return sorted(rows, key=order)


def profession_page(prof, user, year):
    run, scen = latest_run(), baseline()
    tree = Tree(Profession)
    under = tree.below(prof.pk)
    series = []
    sectors = []
    by_level, by_region = [], []
    if run and scen:
        series = profession_series(run, scen, under)
        by_level = profession_split(run, scen, under, year, "level")
        by_region = profession_split(run, scen, under, year, "region")
        sectors = list(DemandResult.objects.filter(run=run, scenario=scen, profession_id__in=under, region=None,
                                                   year=year)
                       .values("node__code", "node__name_he", "node__name_en")
                       .annotate(py=Sum("person_years")).order_by("-py")[:15])
    at = next((s for s in series if s["year"] == year), None)
    exposure = next((e for e in evidence(user, profession=prof) if e["key"] == "ai_exposure"), None)
    return {
        "prof": prof, "trail": list(reversed(prof.ancestors())), "children": parcels("profession", prof),
        "year": year, "years": YEARS, "series": series, "at": at, "sectors": sectors,
        "by_level": by_level if len(by_level) > 1 else [], "by_region": by_region,
        "evidence": [e for e in evidence(user, profession=prof) if e["key"] not in ("ai_exposure", "ai_effect")],
        "exposure": exposure,
        "ai_effects": AiEffect.objects.filter(profession=prof).select_related("finding__source").order_by("year"),
        "programs": ProgramMapping.objects.filter(profession=prof).select_related("study_field"),
        "skills": prof.skills.select_related("skill", "level"),
        "flags": Flag.objects.filter(status="open", profession_id__in=under).order_by("kind")[:20],
        "cells": Cell.objects.filter(profession=prof).select_related("metric", "wave"),
        "run": run, "metrics": MetricKind.objects.count(),
        "managed": _managed_for(prof, year),
    }


def _managed_for(prof, year):
    from .models import ManagedProgram
    from .programs import contribution
    return [{"mp": m, "by_year": round(contribution(m, year)), "active": m.status in ManagedProgram.ACTIVE}
            for m in ManagedProgram.objects.filter(profession=prof)]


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


def gap_levels(run):
    """The levels the run computed a gap for (IN-4.3)."""
    from .models import Level
    if run is None:
        return []
    ids = GapResult.objects.filter(run=run).exclude(level=None).values_list("level", flat=True).distinct()
    return list(Level.objects.filter(pk__in=ids).order_by("order"))


def gap_regions(run):
    """The regions the run computed a gap for (IN-4.4)."""
    from .models import Region
    if run is None:
        return []
    ids = GapResult.objects.filter(run=run).exclude(region=None).values_list("region", flat=True).distinct()
    return list(Region.objects.filter(pk__in=ids).order_by("code"))


def gap_map(user, year, scope=None, scenario=None, limit=25, level=None, region=None):
    run = latest_run()
    scen = scenario or baseline()
    if region is not None:
        scope = None    # a regional gap is national in scope: all of the region's people
    out = {"run": run, "scenario": scen, "scenarios": list(scenarios_for(user)), "scopes": gap_scopes(run),
           "scope": scope, "year": year, "years": YEARS, "shortages": [], "surpluses": [], "total": None,
           "levels": gap_levels(run), "level": level, "regions": gap_regions(run), "region": region}
    if run is None or scen is None:
        return out
    base = GapResult.objects.filter(run=run, scenario=scen, region=region, node=scope)
    if level is not None:
        base = base.filter(level=level)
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
    dem = DemandResult.objects.filter(run=run, scenario=scen, region=region, profession_id__in=pids)
    if level is not None:
        dem = dem.filter(level=level)
    if scope is not None:
        dem = dem.filter(node_id__in=Tree(EconomyNode).below(scope.pk))
    first = min(YEARS)
    d_first = dict(dem.filter(year=first).values_list("profession_id").annotate(s=Sum("person_years")))
    ai = defaultdict(float)
    for pid, b, a in dem.filter(year=year).values_list("profession_id", "before_ai", "person_years"):
        ai[pid] += b - a
    retire = defaultdict(float)
    sup = SupplyResult.objects.filter(run=run, scenario=scen, region=region, node=None, profession_id__in=pids,
                                      year__lte=year)
    if level is not None:
        sup = sup.filter(level=level)
    for pid, y, bd in sup.values_list(
            "profession_id", "year", "breakdown"):
        retire[pid] += float((bd or {}).get("out:retirement", 0))
    fields = defaultdict(set)
    for pid, name in ProgramMapping.objects.filter(profession_id__in=pids).values_list(
            "profession_id", "study_field__name_he"):
        fields[pid].add(name)
    flags = Counter(Flag.objects.filter(status="open", profession_id__in=pids).values_list("profession_id",
                                                                                           flat=True))
    from .programs import plan_by_profession
    # a program has no level yet, and its graduates are national
    plan = plan_by_profession(year, pids) if level is None and region is None else {}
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
            "plan": round(plan[pid]) if plan.get(pid) else None,
            "with_plan": round(r["gap"] - plan[pid]) if plan.get(pid) else None,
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


def _ai_needs(year, level=None):
    """{(profession, ai level): share}: per profession and level the need of
    the latest year up to `year`, else the earliest after it (one per pair,
    never summed over years). With an education level (IN-7.3) a need
    researched for that level wins over the profession-wide one."""
    from .models import AiSkillNeed
    best = {}
    qs = AiSkillNeed.objects.filter(level=None) if level is None else AiSkillNeed.objects.filter(
        Q(level=None) | Q(level=level))
    for n in qs:
        k = (n.profession_id, n.ai_level)
        cur = best.get(k)
        rank = (n.level_id is not None, n.year <= year, n.year if n.year <= year else -n.year)
        if cur is None or rank > cur[0]:
            best[k] = (rank, n.share)
    return {k: v for k, (_, v) in best.items()}


def ai_levels(run):
    """The education levels the AI page can be read by: those the run
    computed supply for, and those a skill need was researched for."""
    from .models import AiSkillNeed, Level
    ids = set(AiSkillNeed.objects.exclude(level=None).values_list("level", flat=True))
    if run is not None:
        ids |= set(SupplyResult.objects.filter(run=run).exclude(level=None).values_list("level", flat=True)
                   .distinct())
    return list(Level.objects.filter(pk__in=ids).order_by("order"))


def ai_page(user, year, scope=None, level=None):
    from .models import ComputeSettings
    bar = ComputeSettings.get().high_exposure
    exposure = _newest("ai_exposure")
    employed = _newest("employed_count")
    effects = {}
    for e in AiEffect.objects.filter(scenario=None, level=None).order_by("year"):
        if e.year <= year or e.profession_id not in effects:
            effects[e.profession_id] = e
    if level is not None:   # an effect researched for the level replaces the profession-wide one
        own = {}
        for e in AiEffect.objects.filter(scenario=None, level=level).order_by("year"):
            if e.year <= year or e.profession_id not in own:
                own[e.profession_id] = e
        effects.update(own)
    run, scen = latest_run(), baseline()
    in_scope = None
    if scope is not None and run and scen:
        sd = DemandResult.objects.filter(run=run, scenario=scen, region=None, year=year,
                                         node_id__in=Tree(EconomyNode).below(scope.pk))
        if level is not None:
            sd = sd.filter(level=level)
        in_scope = dict(sd.values_list("profession_id").annotate(s=Sum("person_years")))
        exposure = {p: x for p, x in exposure.items() if p in in_scope}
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
    movers = []
    if run and scen:
        dq = DemandResult.objects.filter(run=run, scenario=scen, region=None, year=year)
        if scope is not None:
            dq = dq.filter(node_id__in=Tree(EconomyNode).below(scope.pk))
        if level is not None:
            dq = dq.filter(level=level)
        for r in (dq.values("profession__code", "profession__name_he", "profession__name_en")
                  .annotate(before=Sum("before_ai"), after=Sum("person_years"))):
            change = r["after"] - r["before"]
            if abs(change) >= 0.5:
                movers.append({"code": r["profession__code"],
                               "name": r["profession__name_he"] or r["profession__name_en"],
                               "before": round(r["before"]), "after": round(r["after"]), "change": round(change)})
    movers.sort(key=lambda m: m["change"])
    skills, entrants = defaultdict(float), defaultdict(float)
    if run and scen:
        sq = SupplyResult.objects.filter(run=run, scenario=scen, region=None, node=None, year=year)
        if level is not None:
            sq = sq.filter(level=level)
        stock = dict(sq.values_list("profession_id").annotate(s=Sum("heads")))
        inflow = dict(sq.values_list("profession_id").annotate(s=Sum("inflow")))
        if in_scope is not None:
            stock, inflow = in_scope, {}  # a sector has its demand, not its own supply flows
        for (pid, lv), share in _ai_needs(year, level).items():
            skills[lv] += share * stock.get(pid, 0)
            entrants[lv] += share * inflow.get(pid, 0)
    missing = [p for p in points if p["high"] and p["effect"] is None]
    return {"year": year, "years": YEARS, "bar": bar, "points": points, "high": [p for p in points if p["high"]],
            "missing": missing, "shrink": [m for m in movers if m["change"] < 0][:15],
            "grow": [m for m in reversed(movers) if m["change"] > 0][:15],
            "skills": [{"level": lv, "name": n, "people": round(skills.get(lv, 0)),
                        "entrants": round(entrants[lv]) if in_scope is None and lv in entrants else None,
                        "retrain": round(skills.get(lv, 0) - entrants.get(lv, 0)) if in_scope is None else None}
                       for lv, n in [(1, "אוריינות AI"), (2, "AI בתוך המקצוע"), (3, "בניית AI")]],
            "run": run, "scope": scope, "scopes": gap_scopes(run), "level": level, "levels": ai_levels(run)}


# ---------------------------------------------------------------- IN-5

KINDS_HE = {"university": "אוניברסיטאות", "academic_college": "מכללות אקדמיות", "teacher_training": "מכללות לחינוך",
            "research_institute": "מכוני מחקר"}


def _graduates_by_program():
    """{a360 program id: (year, graduates)}: the newest accepted count."""
    out = {}
    for f in (Finding.objects.filter(metric__key="graduates", status=Finding.ACCEPTED).exclude(a360_program="")
              .order_by("year_from")):
        out[f.a360_program] = (f.year_from, f.value)
    return out


def institutions():
    from .models import A360Institution, ProgramMapping
    grads = _graduates_by_program()
    progs = defaultdict(list)
    for m in ProgramMapping.objects.filter(profession=None).exclude(a360_institution=""):
        progs[m.a360_institution].append(m.a360_program)
    groups = defaultdict(list)
    for i in A360Institution.objects.filter(active=True).select_related("region"):
        ids = progs.get(i.a360_id, [])
        g = [grads[p][1] for p in ids if p in grads]
        groups[i.kind].append({"inst": i, "programs": len(ids), "graduates": round(sum(g)) if g else None})
    order = list(KINDS_HE)
    return [{"kind": k, "label": KINDS_HE.get(k, k or "אחר"), "items": v}
            for k, v in sorted(groups.items(), key=lambda kv: order.index(kv[0]) if kv[0] in order else 99)]


def strength(inst, grads=None):
    """Where an institution is strong (IN-5.3): per study field, its share of
    the country's graduates in the field against its share of all graduates.
    A ratio above 1 means the field weighs more here than its weight in the
    institution overall. Empty until Academia360 has graduate counts."""
    from .models import ProgramMapping
    grads = grads if grads is not None else _graduates_by_program()
    by_field = defaultdict(float)       # national graduates per field
    here = defaultdict(float)           # this institution's graduates per field
    names = {}
    for m in ProgramMapping.objects.filter(profession=None).exclude(a360_program="").select_related("study_field"):
        g = grads.get(m.a360_program)
        if not g:
            continue
        by_field[m.study_field_id] += g[1]
        names[m.study_field_id] = m.study_field
        if m.a360_institution == inst.a360_id:
            here[m.study_field_id] += g[1]
    all_n, all_here = sum(by_field.values()), sum(here.values())
    if not all_here or not all_n:
        return {"rows": [], "waiting": True}
    overall = all_here / all_n
    rows = []
    for fid, h in here.items():
        share = h / by_field[fid]
        rows.append({"field": names[fid], "graduates": round(h), "national": round(by_field[fid]),
                     "share": round(100 * share, 1), "ratio": round(share / overall, 2)})
    rows.sort(key=lambda r: (-r["ratio"], -r["graduates"]))
    return {"rows": rows, "waiting": False, "overall": round(100 * overall, 1)}


def institution_page(inst, user, year):
    """The economy seen from one institution (spec 5.6): its programs by
    field with their graduates, the professions those fields lead to with
    the gap in each, the shortages it feeds, the AI skill levels its
    graduates will need, and its region's gaps."""
    from .models import AiSkillNeed, ManagedProgram, ProgramMapping
    run, scen = latest_run(), baseline()
    grads = _graduates_by_program()
    maps = list(ProgramMapping.objects.filter(a360_institution=inst.a360_id, profession=None)
                .select_related("study_field", "level").order_by("study_field__code", "program_name"))
    fields = {}
    for m in maps:
        row = fields.setdefault(m.study_field_id, {"field": m.study_field, "programs": [], "graduates": 0.0,
                                                  "counted": 0})
        g = grads.get(m.a360_program)
        row["programs"].append({"name": m.program_name, "level": m.level, "graduates": round(g[1]) if g else None,
                                "year": g[0] if g else None})
        if g:
            row["graduates"] += g[1]
            row["counted"] += 1
    field_rows = sorted(fields.values(), key=lambda r: (-r["graduates"], r["field"].code))
    for r in field_rows:
        r["graduates"] = round(r["graduates"]) if r["counted"] else None

    # where its fields lead: the field-to-occupation matrix, each share times the field's graduates here
    enter = defaultdict(lambda: {"people": 0.0, "fields": set(), "share": 0.0})
    for f in Finding.objects.filter(metric__key="field_to_occupation_share", status=Finding.ACCEPTED,
                                    study_field_id__in=list(fields)).select_related("profession", "study_field"):
        if f.profession_id is None:
            continue
        e = enter[f.profession_id]
        e["prof"] = f.profession
        e["fields"].add(f.study_field.name_he)
        e["share"] = max(e["share"], f.value)
        e["people"] += (fields[f.study_field_id]["graduates"] or 0) * f.value
    gaps = {}
    if run and scen and enter:
        for pid, g in (GapResult.objects.filter(run=run, scenario=scen, year=year, node=None, region=None,
                                                profession_id__in=list(enter)).values_list("profession", "gap")):
            gaps[pid] = g
    professions = []
    for pid, e in enter.items():
        professions.append({"code": e["prof"].code, "name": e["prof"].name_he or e["prof"].name_en,
                            "people": round(e["people"]) if e["people"] else None, "share": e["share"],
                            "fields": sorted(e["fields"]), "gap": round(gaps[pid]) if pid in gaps else None})
    professions.sort(key=lambda p: (-(p["people"] or 0), -p["share"]))
    shortages = sorted([p for p in professions if (p["gap"] or 0) > 0], key=lambda p: -p["gap"])

    ai = defaultdict(float)
    weight = {pid: e["people"] for pid, e in enter.items() if e["people"]}
    if weight:
        best = {}
        for n in AiSkillNeed.objects.filter(profession_id__in=list(weight)):
            k = (n.profession_id, n.ai_level)
            if k not in best or abs(n.year - year) < abs(best[k].year - year):
                best[k] = n
        for (pid, lv), n in best.items():
            ai[lv] += weight[pid] * n.share
    total_w = sum(weight.values()) or None
    ai_rows = [{"level": lv, "people": round(v), "pct": round(100 * v / total_w) if total_w else None}
               for lv, v in sorted(ai.items())]

    region_gaps = []
    if run and scen and inst.region_id:
        region_gaps = list(GapResult.objects.filter(run=run, scenario=scen, year=year, region=inst.region,
                                                    node=None, gap__gt=0)
                           .select_related("profession").order_by("-gap")[:10])
    return {"inst": inst, "year": year, "years": YEARS, "fields": field_rows, "programs": len(maps),
            "graduates": sum(r["graduates"] or 0 for r in field_rows) or None,
            "professions": professions[:30], "shortages": shortages[:15], "ai": ai_rows,
            "region_gaps": region_gaps, "run": run, "strength": strength(inst, grads),
            "managed": list(ManagedProgram.objects.filter(a360_institution=inst.a360_id).select_related("profession")),
            "evidence": evidence(user, a360_institution=inst.a360_id)}


# ---------------------------------------------------------------- IN-3.2

FLOW_HE = {"graduates": "בוגרים", "graduates_mapped": "בוגרים (Academia360)", "licences": "רישיונות",
           "conversion": "הסבה", "immigration": "עלייה", "returners": "חוזרים למקצוע", "retirement": "פרישה",
           "leaving_profession": "עזיבת המקצוע", "emigration": "הגירה"}


METHOD_HE = {"bottom_up": "מלמטה למעלה", "top_down": "מלמעלה למטה", "ratio": "לפי יחס", "plan": "לפי תוכנית",
             "published": "תחזית שפורסמה"}


def _source_line(obj, user):
    """Where an evidenced input comes from, as the member may see it."""
    if obj.finding_id:
        s = source_of(obj.finding, user)
        return s["title"] + (f", {obj.finding.locator}" if obj.finding.locator else "")
    if obj.judgement:
        return "הערכה: " + (obj.assumption or "")
    return ""


def chain(prof, user, year):
    """How the year's numbers of a profession were made (spec 1.5): demand per
    model with its AI part, its sources and assumptions; supply with its
    stock, its flows and theirs; the gap as their difference."""
    from .models import DemandModelSource, FlowRate, SupplyStock
    run, scen = latest_run(), baseline()
    out = {"demand": [], "supply": None, "stocks": [], "flows": [], "year": year}
    if not (run and scen):
        return out
    under = Tree(Profession).below(prof.pk)
    rows = (DemandResult.objects.filter(run=run, scenario=scen, year=year, region=None, profession_id__in=under)
            .select_related("model", "node", "level"))
    by_model = {}
    for r in rows:
        k = r.model_id or 0
        d = by_model.setdefault(k, {"model": r.model, "node": r.node, "before": 0.0, "after": 0.0, "notes": set()})
        d["before"] += r.before_ai
        d["after"] += r.person_years
        if r.assumption:
            d["notes"].update(x.strip() for x in r.assumption.split(";") if x.strip())
    sources = defaultdict(list)
    for t in DemandModelSource.objects.filter(model_id__in=[k for k in by_model if k]).select_related(
            "finding__source", "finding__metric"):
        sources[t.model_id].append(f"{t.finding.metric.name_he or t.finding.metric.key}: "
                                   f"{source_of(t.finding, user)['title']}")
    for k, d in sorted(by_model.items(), key=lambda kv: -kv[1]["after"]):
        out["demand"].append({"name": d["model"].name if d["model"] else "", "node": d["node"],
                              "method": METHOD_HE.get(d["model"].method, d["model"].method) if d["model"] else "",
                              "active": bool(d["model"] and d["model"].status == "active"
                                             and d["model"].role == "primary"),
                              "before": round(d["before"]), "after": round(d["after"]),
                              "ai": round(d["after"] - d["before"]), "notes": sorted(d["notes"]),
                              "sources": sources.get(k, [])})
    sup = SupplyResult.objects.filter(run=run, scenario=scen, year=year, region=None, node=None,
                                      profession_id__in=under)
    if sup.exists():
        agg = sup.aggregate(heads=Sum("heads"), py=Sum("person_years"), i=Sum("inflow"), o=Sum("outflow"))
        parts = defaultdict(float)
        notes = set()
        for bd, note in sup.values_list("breakdown", "assumption"):
            for key, v in (bd or {}).items():
                parts[key] += float(v)
            if note:
                notes.update(x.strip() for x in note.split(";") if x.strip())
        out["supply"] = {"heads": round(agg["heads"] or 0), "person_years": round(agg["py"] or 0),
                         "inflow": round(agg["i"] or 0), "outflow": round(agg["o"] or 0), "notes": sorted(notes),
                         "parts": [{"dir": key.split(":")[0], "name": FLOW_HE.get(key.split(":")[-1], key),
                                    "people": round(v)} for key, v in sorted(parts.items(), key=lambda kv: -kv[1])
                                   if abs(v) >= 0.5]}
    for s in SupplyStock.objects.filter(profession_id__in=under).select_related("finding__source", "level"):
        out["stocks"].append({"year": s.year, "heads": round(s.heads), "level": s.level, "from": _source_line(s, user)})
    for f in FlowRate.objects.filter(profession_id__in=under).select_related("finding__source"):
        unit = {"people_per_year": "בשנה", "share_of_stock": "מהמלאי בשנה",
                "share_from_other_sectors": "מענפים אחרים"}.get(f.unit, f.unit)
        val = f"{f.value:.1%}" if f.unit != "people_per_year" else f"{round(f.value):,}"
        out["flows"].append({"name": FLOW_HE.get(f.kind, f.kind), "dir": f.direction, "value": f"{val} {unit}",
                             "years": f"{f.year_from}–{f.year_to}" if f.year_to else f"מ־{f.year_from}",
                             "from": _source_line(f, user)})
    return out


# ---------------------------------------------------------------- IN-12.1

def scenarios_side_by_side(user, year, limit=30):
    """The national gap of each profession under every scenario the member
    may see, in one table, largest spread first (spec 5.13)."""
    run = latest_run()
    scens = list(scenarios_for(user))
    out = {"run": run, "scenarios": scens, "year": year, "years": YEARS, "rows": []}
    if run is None or not scens:
        return out
    gaps = defaultdict(dict)
    for pid, sid, g in (GapResult.objects.filter(run=run, year=year, node=None, region=None,
                                                 scenario__in=scens)
                        .values_list("profession", "scenario").annotate(g=Sum("gap"))):
        gaps[pid][sid] = g
    names = {p.pk: p for p in Profession.objects.filter(pk__in=list(gaps))}
    rows = []
    for pid, by in gaps.items():
        vals = [by.get(s.pk) for s in scens]
        known = [v for v in vals if v is not None]
        rows.append({"code": names[pid].code, "name": names[pid].name_he or names[pid].name_en,
                     "gaps": [round(v) if v is not None else None for v in vals],
                     "spread": round(max(known) - min(known)) if len(known) > 1 else 0,
                     "base": round(by[scens[0].pk]) if scens[0].pk in by else None})
    rows.sort(key=lambda r: (-r["spread"], -abs(r["base"] or 0)))
    out["rows"] = rows[:limit]
    return out
