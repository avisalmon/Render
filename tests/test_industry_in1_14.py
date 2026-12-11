"""IN-1.14: no model on the site (Avi, 2026-12-10). The AI effects that the
spec once had a site model draft are now a standing wave: its cells appear
for every profession whose AI exposure is high, the PC's Claude Code
answers them like any cell, and landing turns an accepted ai_effect finding
into the AiEffect the computation reads."""
import pytest
from django.contrib.auth.models import User
from django.core.management import call_command

from industry import harvest, landing
from industry.models import (
    AiEffect,
    Cell,
    ComputeSettings,
    Finding,
    MetricKind,
    Profession,
    ResearchBatch,
    Source,
    Wave,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    expo = MetricKind.objects.create(key="ai_exposure", name_he="חשיפה", unit="index")
    eff = MetricKind.objects.create(key="ai_effect", name_he="השפעה", unit="percent")
    root = Profession.objects.create(code="4", origin="isco")
    clerks = Profession.objects.create(code="41", parent=root, origin="isco", name_en="Clerks")
    other = Profession.objects.create(code="42", parent=root, origin="isco", name_en="Tellers")
    src = Source.objects.create(kind="international_index", title="ILO exposure", tier="B")
    ai = Wave.objects.create(name="AI", order=90, subject_kind="profession", subject_filter="high_ai_exposure",
                             standing=True, status=Wave.RUNNING, year_from=2030, year_to=2035, exit_share=0.9)
    ai.metrics.set([eff])
    ComputeSettings.get()
    return dict(avi=avi, expo=expo, eff=eff, clerks=clerks, other=other, src=src, ai=ai)


def exposure(w, prof, value, year=2024):
    return Finding.objects.create(metric=w["expo"], profession=prof, value=value, source=w["src"], year_from=year,
                                  status=Finding.ACCEPTED, locator="t1")


def test_cells_appear_only_for_highly_exposed_professions(w):
    assert harvest.generate_cells(w["ai"]) == 0
    exposure(w, w["clerks"], 0.7)
    exposure(w, w["other"], 0.2)
    assert harvest.generate_cells(w["ai"]) == 1
    assert Cell.objects.get(wave=w["ai"]).profession == w["clerks"]


def test_the_newest_exposure_decides(w):
    exposure(w, w["clerks"], 0.7, year=2021)
    exposure(w, w["clerks"], 0.3, year=2024)
    assert harvest.generate_cells(w["ai"]) == 0


def test_standing_wave_never_closes_nor_starts_the_next(w):
    nxt = Wave.objects.create(name="next", order=95, subject_kind="profession", status=Wave.PLANNED)
    harvest.refresh()  # no cells: nothing to meet
    exposure(w, w["clerks"], 0.9)
    harvest.refresh()
    Finding.objects.create(metric=w["eff"], profession=w["clerks"], value=-10, source=w["src"], year_from=2030,
                           status=Finding.ACCEPTED, locator="p. 4")
    harvest.refresh()
    w["ai"].refresh_from_db()
    nxt.refresh_from_db()
    assert w["ai"].status == Wave.RUNNING and nxt.status == Wave.PLANNED


def test_standing_cells_get_their_turn_in_the_next_cells(w):  # IN-1.20: the waves take turns
    plan = Wave.objects.create(name="plan", order=1, subject_kind="profession", subject_depth=1,
                               status=Wave.RUNNING)
    plan.metrics.set([w["expo"]])
    exposure(w, w["clerks"], 0.9)
    harvest.refresh()
    from industry.models import ResearchTask
    mine = harvest.next_cells(limit=1)
    assert mine[0].wave == plan                       # before any task, the plan first
    t = ResearchTask.objects.create(question="q", wave=plan)
    t.cells.set(mine)
    first = harvest.next_cells(limit=1)[0]
    assert first.wave == w["ai"]


def batch(rows):
    return {"note": "n", "sources": [{"ref": "s1", "title": "OECD AI and jobs", "url": "https://example.org/x",
                                      "kind": "international_index", "tier": "B"}],
            "findings": rows, "second_reading": {"checked": 1, "passed": 1}}


def test_a_landed_ai_effect_becomes_the_computations_input(w):
    out = landing.land(batch([{"source": "s1", "metric": "ai_effect", "unit": "percent",
                               "subject": {"profession": "41"}, "value": -12, "low": -20, "high": -5,
                               "year_from": 2035, "mode": "automates", "locator": "table 2",
                               "quote": "..."}]), w["avi"])
    assert out["landed"] == 1
    eff = AiEffect.objects.get()
    assert (eff.profession, eff.year, eff.effect, eff.mode) == (w["clerks"], 2035, -12, "automates")
    assert eff.finding.metric.key == "ai_effect" and not eff.judgement


def test_a_judgement_effect_carries_its_assumption(w):
    landing.land(batch([{"metric": "ai_effect", "unit": "percent", "subject": {"profession": "41"},
                         "value": -5, "year_from": 2030, "judgement": True,
                         "assumption": "exposure 0.7 (ILO) with the OECD's augmentation share"}]), w["avi"])
    eff = AiEffect.objects.get()
    assert eff.judgement and "ILO" in eff.assumption


@pytest.mark.parametrize("row,reason", [
    ({"subject": {"profession": "41"}, "value": -150}, "between -100 and 200"),
    ({"subject": {"profession": "41"}, "value": -5, "mode": "replaces"}, "mode"),
])
def test_bad_ai_effects_are_rejected(w, row, reason):
    row = {"source": "s1", "metric": "ai_effect", "unit": "percent", "year_from": 2030, "locator": "p. 1", **row}
    out = landing.land(batch([row]), w["avi"])
    assert out["landed"] == 0 and reason in out["rejected"][0]["reason"]
    assert not AiEffect.objects.exists()


def test_undo_removes_the_effect_with_its_finding(w):
    out = landing.land(batch([{"source": "s1", "metric": "ai_effect", "unit": "percent",
                               "subject": {"profession": "41"}, "value": -12, "year_from": 2035,
                               "locator": "table 2"}]), w["avi"])
    landing.undo(ResearchBatch.objects.get(pk=out["batch"]), w["avi"])
    assert not AiEffect.objects.exists() and not Finding.objects.filter(metric=w["eff"]).exists()


def test_seed_makes_the_standing_wave_running_without_starting_the_plan_twice(db):
    call_command("industry_seed_catalogues", verbosity=0)
    ai = Wave.objects.get(order=90)
    assert ai.standing and ai.status == Wave.RUNNING and ai.subject_filter == "high_ai_exposure"
    assert Wave.objects.get(order=1).status == Wave.RUNNING
    assert Wave.objects.get(order=2).status == Wave.PLANNED
    assert MetricKind.objects.filter(key="ai_effect", unit="percent").exists()


def test_no_model_is_called_from_industry_code():
    """Avi, 2026-12-10: every agent runs as Claude Code on the PC."""
    import pathlib
    import re
    bad = re.compile(r"\b(openai|anthropic)\b|chat\.completions|messages\.create", re.I)
    root = pathlib.Path(__file__).resolve().parents[1] / "industry"
    hits = [str(p) for p in root.rglob("*.py") if "harvester" not in p.parts and bad.search(p.read_text("utf-8"))]
    assert hits == []
