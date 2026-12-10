"""IN-6.1: where the analysis becomes action (spec 5.7).

Recommendations are computed from the latest run, with no model: for each
national shortage in the target year, how many graduates a year would close
it, from which first intake, through which study field, and which
institutions already teach that field. The arithmetic is plain and written
into each recommendation's reasoning, so a reader can check it:

    first intake      = next year
    first graduates   = first intake + DEGREE_YEARS, entering after the lag
    cohorts in time   = target year - first entry + 1
    people a year     = gap / cohorts in time   (no attrition assumed)

A managed program is a real program a person took up against a gap; the
national picture sets the targets of the active ones against each gap and
shows which gaps nobody is working on.
"""

from collections import defaultdict

from django.db.models import Sum
from django.utils import timezone

from .models import (
    A360Institution,
    ComputeSettings,
    Finding,
    GapResult,
    ManagedProgram,
    ProgramMapping,
    Recommendation,
)

DEGREE_YEARS = 3       # a first degree; an assumption stated in every recommendation
TARGET_YEAR = 2035     # the default year a gap should close by
TOP = 60               # recommendations kept per run: the largest shortages


def _lag():
    s = ComputeSettings.objects.first()
    return s.graduate_lag_years if s else 1


def timing(target, this_year=None):
    this_year = this_year or timezone.localdate().year
    start = this_year + 1
    first_entry = start + DEGREE_YEARS + _lag()
    return start, first_entry, max(0, target - first_entry + 1)


def _fields_by_profession():
    """{profession: (study field, share)}: the field that feeds it most."""
    best = {}
    for f in (Finding.objects.filter(metric__key="field_to_occupation_share", status=Finding.ACCEPTED)
              .exclude(profession=None).exclude(study_field=None).select_related("study_field")):
        if f.profession_id not in best or f.value > best[f.profession_id][1]:
            best[f.profession_id] = (f.study_field, f.value)
    return best


def _teachers():
    """{study field: [{a360_id, name, graduates}]} from the Academia360 pull."""
    grads = defaultdict(float)
    for f in (Finding.objects.filter(metric__key="graduates", status=Finding.ACCEPTED).exclude(a360_program="")
              .order_by("year_from")):
        grads[f.a360_program] = f.value  # the newest year wins
    names = {i.a360_id: i.name for i in A360Institution.objects.all()}
    per = defaultdict(lambda: defaultdict(float))
    for m in ProgramMapping.objects.filter(profession=None).exclude(a360_institution=""):
        per[m.study_field_id][m.a360_institution] += grads.get(m.a360_program, 0)
    out = {}
    for field, insts in per.items():
        out[field] = [{"a360_id": k, "name": names.get(k, k), "graduates": round(v)}
                      for k, v in sorted(insts.items(), key=lambda kv: -kv[1])[:5]]
    return out


def refresh(run, scenario, target=TARGET_YEAR, this_year=None):
    """Recompute the recommendations for a run; keep what people decided."""
    if run is None or scenario is None:
        return 0
    start, first_entry, cohorts = timing(target, this_year)
    gaps = dict(GapResult.objects.filter(run=run, scenario=scenario, year=target, node=None, region=None)
                .values_list("profession").annotate(g=Sum("gap")))
    short = sorted(((p, g) for p, g in gaps.items() if g > 0), key=lambda x: -x[1])[:TOP]
    fields, teachers = _fields_by_profession(), _teachers()
    kept = set()
    for pid, gap in short:
        field, share = fields.get(pid, (None, None))
        per_year = gap / cohorts if cohorts else gap
        why = [f"מחסור של {round(gap):,} שנות אדם ב־{target} בתרחיש {scenario.name}."]
        if cohorts:
            why.append(f"מחזור ראשון שיתחיל ב־{start} יסיים תואר בן {DEGREE_YEARS} שנים וייכנס לעבודה ב־{first_entry}, "
                       f"כך שעד {target} נכנסים {cohorts} מחזורים: {round(gap):,} חלקי {cohorts} הם "
                       f"{round(per_year):,} בוגרים בשנה, בלי נשירה.")
        else:
            why.append(f"מחזור שיתחיל ב־{start} לא יספיק להיכנס לעבודה עד {target}; צריך מסלול קצר יותר "
                       "או הסבה, והמספר הוא כל הפער.")
        if field:
            why.append(f"התחום שמזין את המקצוע יותר מכל: {field.name_he} ({share:.0%} מבוגריו נכנסים אליו).")
        else:
            why.append("עוד לא נחקר מאיזה תחום לימוד מגיעים אליו.")
        rec, made = Recommendation.objects.get_or_create(
            scenario=scenario, profession_id=pid, year=target,
            defaults=dict(gap=gap, people_per_year=per_year, start_year=start))
        rec.run, rec.gap, rec.people_per_year, rec.start_year = run, gap, per_year, start
        rec.study_field = field
        rec.candidates = teachers.get(field.pk, []) if field else []
        rec.reasoning = " ".join(why)
        rec.save()
        kept.add(rec.pk)
    Recommendation.objects.filter(scenario=scenario, year=target, status=Recommendation.OPEN).exclude(
        pk__in=kept).delete()
    return len(kept)


def committed():
    """{profession: people a year} that active programs aim at."""
    return dict(ManagedProgram.objects.filter(status__in=ManagedProgram.ACTIVE).values_list("profession")
                .annotate(t=Sum("target_per_year")))


def national(scenario, target=TARGET_YEAR):
    """Each recommended gap against what active programs aim at."""
    have = committed()
    rows = []
    for r in (Recommendation.objects.filter(scenario=scenario, year=target).exclude(status=Recommendation.DISMISSED)
              .select_related("profession", "study_field")):
        c = have.get(r.profession_id, 0)
        state = "nobody" if not c else ("partial" if c < r.people_per_year else "covered")
        rows.append({"rec": r, "committed": round(c), "state": state,
                     "pct": min(100, round(100 * c / r.people_per_year)) if r.people_per_year else None})
    return rows


def actuals(mp):
    """[(year, graduates)] of a managed program from the Academia360 pull."""
    if not mp.a360_program:
        return []
    return list(Finding.objects.filter(metric__key="graduates", status=Finding.ACCEPTED, a360_program=mp.a360_program,
                                       year_from__gte=mp.year_from).order_by("year_from")
                .values_list("year_from", "value"))


def contribution(mp, year):
    """People a program has added to the workforce by a year: its cohorts
    entering from year_from + DEGREE_YEARS + lag, until year_to's cohort."""
    first = mp.year_from + DEGREE_YEARS + _lag()
    last = min(year, (mp.year_to + DEGREE_YEARS + _lag()) if mp.year_to else year)
    return mp.target_per_year * max(0, last - first + 1)


def plan_by_profession(year, profession_ids=None):
    """{profession: people by the year} from the active programs."""
    qs = ManagedProgram.objects.filter(status__in=ManagedProgram.ACTIVE)
    if profession_ids is not None:
        qs = qs.filter(profession_id__in=profession_ids)
    out = defaultdict(float)
    for mp in qs:
        out[mp.profession_id] += contribution(mp, year)
    return out


BEHIND = 0.8  # a year's graduates under this share of the target is behind


def standing(mp):
    """How a program is doing against its target, from its Academia360
    graduates: 'waiting' (no count yet), 'on_track' or 'behind' (the newest
    counted year under BEHIND of the target), with that year and share."""
    acts = actuals(mp)
    if not acts:
        return {"state": "waiting", "year": None, "pct": None}
    year, value = acts[-1]
    pct = round(100 * value / mp.target_per_year) if mp.target_per_year else None
    return {"state": "behind" if value < BEHIND * mp.target_per_year else "on_track", "year": year, "pct": pct}
