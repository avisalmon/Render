"""IN-10.1: changes over time (spec 5.11).

An edition freezes a computation. Comparing two editions lists every
national gap that moved, with the reason traced through the chain: did
demand or supply move, how much of it was the AI effect, and which
findings were accepted for that profession between the two runs. When an
edition is frozen, members who follow a profession, a sector or an
institution get one mail with the moves that touch them.
"""

from collections import defaultdict

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Sum

from .models import DemandResult, Edition, Finding, Follow, GapResult, Profession
from .pages import Tree

MOVE_MIN = 100     # person-years: a smaller change is not a move
MOVE_SHARE = 0.10  # or a tenth of the earlier gap, whichever is larger


def _national(run, scen, year):
    out = {}
    for pid, d, s, g in (GapResult.objects.filter(run=run, scenario=scen, year=year, node=None, region=None)
                         .values_list("profession").annotate(d=Sum("demand"), s=Sum("supply"), g=Sum("gap"))):
        out[pid] = (d, s, g)
    return out


def _ai(run, scen, year):
    out = defaultdict(float)
    for pid, b, a in DemandResult.objects.filter(run=run, scenario=scen, year=year, region=None).values_list(
            "profession", "before_ai", "person_years"):
        out[pid] += b - a
    return out


def moved(old, new):
    return abs(new - old) >= max(MOVE_MIN, MOVE_SHARE * abs(old))


def compare(old_run, new_run, scen, year, professions=None):
    """[move] for each profession whose national gap moved between runs,
    largest first. A profession that is new or gone counts from zero."""
    a, b = _national(old_run, scen, year), _national(new_run, scen, year)
    ai_a, ai_b = _ai(old_run, scen, year), _ai(new_run, scen, year)
    pids = (set(a) | set(b)) if professions is None else (set(a) | set(b)) & set(professions)
    changed = [p for p in pids if moved(a.get(p, (0, 0, 0))[2], b.get(p, (0, 0, 0))[2])]
    names = {p.pk: p for p in Profession.objects.filter(pk__in=changed)}
    inputs = defaultdict(list)
    for f in (Finding.objects.filter(status=Finding.ACCEPTED, profession_id__in=changed,
                                     created_at__gt=old_run.started_at, created_at__lte=new_run.started_at)
              .select_related("metric")):
        inputs[f.profession_id].append(f.metric.name_he or f.metric.key)
    out = []
    for p in changed:
        (d0, s0, g0), (d1, s1, g1) = a.get(p, (0, 0, 0)), b.get(p, (0, 0, 0))
        dd, ds, dai = d1 - d0, s1 - s0, ai_b[p] - ai_a[p]
        why = []
        if abs(dd) >= 1:
            why.append(f"הביקוש {'עלה' if dd > 0 else 'ירד'} ב־{abs(round(dd)):,}"
                       + (f", מזה השפעת AI {'הוסיפה' if dai < 0 else 'הורידה'} {abs(round(dai)):,}" if abs(dai) >= 1
                          else ""))
        if abs(ds) >= 1:
            why.append(f"ההיצע {'עלה' if ds > 0 else 'ירד'} ב־{abs(round(ds)):,}")
        if inputs[p]:
            counts = defaultdict(int)
            for m in inputs[p]:
                counts[m] += 1
            why.append("ממצאים חדשים: " + ", ".join(f"{m} ({n})" if n > 1 else m for m, n in counts.items()))
        elif p not in a:
            why.append("המקצוע נכנס לחישוב")
        elif p not in b:
            why.append("המקצוע יצא מהחישוב")
        else:
            why.append("לא נוסף ממצא למקצוע עצמו: השינוי בא ממודל, מתרחיש או ממקצוע אחר בשרשרת")
        prof = names[p]
        out.append({"code": prof.code, "name": prof.name_he or prof.name_en, "old": round(g0), "new": round(g1),
                    "delta": round(g1 - g0), "why": "; ".join(why) + "."})
    out.sort(key=lambda m: -abs(m["delta"]))
    return out


def previous(edition):
    return Edition.objects.filter(pk__lt=edition.pk).order_by("-pk").first()


def _subjects(follow):
    """The professions a follow watches."""
    if follow.profession_id:
        return Tree(Profession).below(follow.profession_id)
    if follow.node_id:
        from .models import EconomyNode
        nodes = Tree(EconomyNode).below(follow.node_id)
        return set(DemandResult.objects.filter(node_id__in=nodes).values_list("profession", flat=True).distinct())
    if follow.a360_institution:
        from .models import ProgramMapping
        fields = ProgramMapping.objects.filter(a360_institution=follow.a360_institution).values_list(
            "study_field", flat=True)
        return set(Finding.objects.filter(metric__key="field_to_occupation_share", status=Finding.ACCEPTED,
                                          study_field__in=fields).exclude(profession=None)
                   .values_list("profession", flat=True))
    return set()


def label(follow):
    if follow.profession_id:
        return follow.profession.name_he or follow.profession.name_en
    if follow.node_id:
        return follow.node.name_he or follow.node.name_en or follow.node.code
    from .models import A360Institution
    inst = A360Institution.objects.filter(a360_id=follow.a360_institution).first()
    return inst.name if inst else follow.a360_institution


def notify(edition, scen, year, link):
    """One mail per follower whose subjects moved since the previous edition."""
    prev = previous(edition)
    if prev is None:
        return 0
    moves = {m["code"]: m for m in compare(prev.run, edition.run, scen, year)}
    if not moves:
        return 0
    codes = dict(Profession.objects.filter(code__in=moves).values_list("pk", "code"))
    per_user = defaultdict(list)
    for f in Follow.objects.select_related("user", "profession", "node"):
        hit = [moves[codes[p]] for p in _subjects(f) if p in codes]
        if hit:
            per_user[f.user].append((label(f), hit))
    for user, items in per_user.items():
        lines = [f"מהדורה חדשה: {edition.name}. מה זז ב־{year} מאז {prev.name}:", ""]
        for title, hit in items:
            lines.append(f"{title}:")
            for m in sorted(hit, key=lambda m: -abs(m["delta"]))[:10]:
                lines.append(f"  {m['name']}: הפער השתנה מ־{m['old']:,} ל־{m['new']:,}. {m['why']}")
            lines.append("")
        lines.append(f"כל השינויים: {link}")
        send_mail(f"מפת הצרכים של המשק: {edition.name}", "\n".join(lines), settings.DEFAULT_FROM_EMAIL,
                  [user.email], fail_silently=True)
    return len(per_user)


def accuracy(edition, scen, user=None):
    """IN-10.2: the edition's forecast set against what the statistics later
    showed. An observation is an accepted employed_count finding for a year
    the edition forecast, recorded after the edition's run; it is set
    against the forecast workforce (heads) of that profession and year."""
    from .models import SupplyResult
    run = edition.run
    obs = {}
    for f in (Finding.objects.filter(metric__key="employed_count", status=Finding.ACCEPTED,
                                     created_at__gt=run.started_at, profession__isnull=False,
                                     year_from__gte=run.year_from, year_from__lte=run.year_to)
              .select_related("profession").order_by("created_at")):
        obs[(f.profession_id, f.year_from)] = f  # the newest observation wins
    if not obs:
        return {"rows": [], "mean_error": None}
    heads = {}
    for pid, y, h in (SupplyResult.objects.filter(run=run, scenario=scen, region=None, node=None,
                                                  profession_id__in={p for p, _ in obs})
                      .values_list("profession", "year").annotate(h=Sum("heads"))):
        heads[(pid, y)] = h
    rows = []
    for (pid, y), f in obs.items():
        if (pid, y) not in heads or not f.value:
            continue
        err = (heads[(pid, y)] - f.value) / f.value
        rows.append({"code": f.profession.code, "name": f.profession.name_he or f.profession.name_en, "year": y,
                     "forecast": round(heads[(pid, y)]), "observed": round(f.value), "error": round(100 * err, 1)})
    rows.sort(key=lambda r: -abs(r["error"]))
    mean = round(sum(abs(r["error"]) for r in rows) / len(rows), 1) if rows else None
    return {"rows": rows, "mean_error": mean}


def _observed(metric, run):
    """{(profession, year): finding}: accepted after the run, for a year it covered; the newest wins."""
    out = {}
    for f in (Finding.objects.filter(metric__key=metric, status=Finding.ACCEPTED, created_at__gt=run.started_at,
                                     profession__isnull=False, year_from__gte=run.year_from,
                                     year_from__lte=run.year_to)
              .select_related("profession").order_by("created_at")):
        out[(f.profession_id, f.year_from)] = f
    return out


def demand_accuracy(edition, scen, full=0.9):
    """IN-10.3: the edition's demand against the market that came after.
    Observed demand for a profession and year is the employed plus the open
    vacancies, both accepted after the run. Where the demand models covered
    less than `full` of where the profession works, the forecast counts only
    part of the demand: the row is shown without an error and not averaged.
    Wages are the direction check: a forecast shortage with wages rising
    faster than the median of the professions measured agrees; one with
    wages falling behind it does not."""
    run = edition.run
    emp, vac = _observed("employed_count", run), _observed("vacancies", run)
    keys = [k for k in vac if k in emp]
    rows = []
    if keys:
        pids = {p for p, _ in keys}
        dem = {(p, y): v for p, y, v in DemandResult.objects.filter(
            run=run, scenario=scen, region=None, profession_id__in=pids)
            .values_list("profession", "year").annotate(v=Sum("person_years"))}
        cov = {(p, y): c for p, y, c in GapResult.objects.filter(
            run=run, scenario=scen, region=None, node=None, profession_id__in=pids)
            .values_list("profession", "year", "coverage")}
        for k in keys:
            if k not in dem:
                continue
            observed = emp[k].value + vac[k].value
            c = cov.get(k)
            partial = c is not None and c < full
            err = None if partial or not observed else round(100 * (dem[k] - observed) / observed, 1)
            prof = emp[k].profession
            rows.append({"code": prof.code, "name": prof.name_he or prof.name_en, "year": k[1],
                         "forecast": round(dem[k]), "observed": round(observed), "vacancies": round(vac[k].value),
                         "error": err, "coverage": round(100 * c) if c is not None else None})
    rows.sort(key=lambda r: (r["error"] is None, -abs(r["error"] or 0)))
    scored = [r for r in rows if r["error"] is not None]
    mean = round(sum(abs(r["error"]) for r in scored) / len(scored), 1) if scored else None
    return {"rows": rows, "mean_error": mean, "wages": wage_check(edition, scen)}


def wage_check(edition, scen):
    """A forecast shortage or surplus against the wage trend measured after
    the edition: the yearly change of a profession's wage between its two
    newest accepted findings, set against the median change of all
    professions measured."""
    from statistics import median

    run = edition.run
    series = defaultdict(dict)
    for f in (Finding.objects.filter(metric__key="wage", status=Finding.ACCEPTED, profession__isnull=False)
              .exclude(year_from=None).select_related("profession").order_by("created_at")):
        series[f.profession_id][f.year_from] = f
    change = {}
    for pid, by_year in series.items():
        ys = sorted(by_year)
        if len(ys) < 2 or by_year[ys[-1]].created_at <= run.started_at or not by_year[ys[-2]].value:
            continue
        a, b = by_year[ys[-2]], by_year[ys[-1]]
        change[pid] = ((b.value / a.value) ** (1 / (ys[-1] - ys[-2])) - 1, b)
    if not change:
        return {"rows": [], "median": None}
    mid = median(c for c, _ in change.values())
    gaps = {}
    for pid, y, g in (GapResult.objects.filter(run=run, scenario=scen, region=None, node=None,
                                               profession_id__in=list(change))
                      .values_list("profession", "year", "gap")):
        target = change[pid][1].year_from
        if pid not in gaps or abs(y - target) < abs(gaps[pid][0] - target):
            gaps[pid] = (y, g)
    rows = []
    for pid, (c, f) in change.items():
        if pid not in gaps:
            continue
        g = gaps[pid][1]
        rising = c > mid
        agrees = None if abs(g) < 1 else (g > 0) == rising
        rows.append({"code": f.profession.code, "name": f.profession.name_he or f.profession.name_en,
                     "wage_change": round(100 * c, 1), "gap": round(g), "gap_year": gaps[pid][0], "agrees": agrees})
    rows.sort(key=lambda r: (r["agrees"] is not False, r["code"]))
    return {"rows": rows, "median": round(100 * mid, 1)}
