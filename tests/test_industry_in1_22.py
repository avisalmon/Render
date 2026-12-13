"""IN-1.22, the education pilot: no double counting between a broad and a detailed model.

A sector model that counts "professionals" and a stage model under it that
counts "primary teachers" count the same people. The flag must catch it even
though the two professions are not the same row. Invented numbers."""
import pytest

from industry import compute
from industry.models import (
    DemandModel,
    DriverSeries,
    DriverValue,
    EconomyNode,
    Finding,
    Flag,
    MetricKind,
    MixShare,
    Profession,
    Source,
    StaffingRule,
)

pytestmark = pytest.mark.django_db


def _model(node, name, fnd):
    m = DemandModel.objects.create(node=node, name=name, method="bottom_up", role=DemandModel.PRIMARY,
                                   year_from=2026, year_to=2026, status=DemandModel.ACTIVE)
    d = DriverSeries.objects.create(model=m, key="n", name="units", unit="u")
    DriverValue.objects.create(series=d, year=2026, value=100, finding=fnd)
    return m, d


def _world():
    src = Source.objects.create(kind="ministry", title="T", tier="B", url="https://example.org")
    people = MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    fnd = Finding.objects.create(metric=people, value=1, source=src, year_from=2025, locator="p",
                                 status=Finding.ACCEPTED)
    p2 = Profession.objects.create(code="2", origin="isco", name_en="Professionals")
    p23 = Profession.objects.create(code="23", parent=p2, origin="isco")
    p234 = Profession.objects.create(code="234", parent=p23, origin="isco")
    primary = Profession.objects.create(code="2341", parent=p234, origin="isco", name_en="Primary teachers")
    p4 = Profession.objects.create(code="4", origin="isco", name_en="Clerks")
    edu = EconomyNode.objects.create(code="85", origin="isic", kind="division")
    stage = EconomyNode.objects.create(code="8510", parent=edu, origin="isic", kind="class")
    return fnd, p2, primary, p4, edu, stage


def test_a_broad_group_above_and_a_detailed_one_below_are_a_double_count():
    fnd, p2, primary, p4, edu, stage = _world()
    sector, d = _model(edu, "education top-down", fnd)
    StaffingRule.objects.create(model=sector, driver=d, people_per_unit=1, finding=fnd)
    MixShare.objects.create(model=sector, profession=p2, share=1, finding=fnd)
    pupils, d2 = _model(stage, "primary by pupils", fnd)
    StaffingRule.objects.create(model=pupils, driver=d2, profession=primary, people_per_unit=0.1, finding=fnd)
    run = compute.compute(2026, 2026)
    assert Flag.objects.filter(run=run, kind="double_count").count() == 1


def test_different_branches_of_the_tree_are_not_a_double_count():
    fnd, p2, primary, p4, edu, stage = _world()
    sector, d = _model(edu, "education clerks", fnd)
    StaffingRule.objects.create(model=sector, driver=d, people_per_unit=1, finding=fnd)
    MixShare.objects.create(model=sector, profession=p4, share=1, finding=fnd)
    pupils, d2 = _model(stage, "primary by pupils", fnd)
    StaffingRule.objects.create(model=pupils, driver=d2, profession=primary, people_per_unit=0.1, finding=fnd)
    run = compute.compute(2026, 2026)
    assert not Flag.objects.filter(run=run, kind="double_count").exists()


def test_the_pilot_wave_is_made_planned_and_its_cells_are_the_education_classes():
    from django.core.management import call_command

    from industry.models import Cell, Wave
    call_command("industry_seed_catalogues")
    w = Wave.objects.get(order=100)
    assert w.status == Wave.PLANNED and not w.standing                 # it waits for Avi's word
    assert {m.key for m in w.metrics.all()} == {"pupils", "teachers_count"}
    from industry.models import EconomyNode
    for parent, code in [("8510", "8510-kg"), ("8521", "8521-upper")]:          # stages found by the agents
        up = EconomyNode.objects.get(code=parent)
        EconomyNode.objects.create(code=code, name_he=code, depth=up.depth + 1, kind="sub_sector", parent=up)
    w.status = Wave.RUNNING
    w.save()
    from industry import harvest
    harvest.generate_cells(w)
    # IN-1.23: the whole and every published part is a cell, so a missing stage shows as missing
    assert set(Cell.objects.filter(wave=w).values_list("node__code", flat=True)) == {"85", "8510-kg", "8521-upper"}
    assert Cell.objects.filter(wave=w).count() == 6


def test_a_wave_changed_by_hand_drops_the_cells_it_no_longer_asks():
    from django.core.management import call_command

    from industry import harvest
    from industry.models import Cell, Wave
    call_command("industry_seed_catalogues")
    w = Wave.objects.get(order=100)
    w.subject_depth, w.subject_filter = 3, ""                              # the first design: ISIC classes
    w.save()
    harvest.generate_cells(w)
    assert Cell.objects.filter(wave=w, node__code="8510").exists()
    w.subject_depth, w.subject_filter = None, "whole_and_parts"
    w.save()
    harvest.generate_cells(w)
    assert set(Cell.objects.filter(wave=w).values_list("node__code", flat=True)) == {"85"}
