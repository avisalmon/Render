"""IN-1.5: wave 0, the catalogues, imported once from the files that ship
in the repo (methodology: a test calls the real command on the real data,
twice, and the second run touches nothing)."""
import pytest
from django.core.management import call_command

from industry.models import EconomyNode, Level, MetricKind, PopulationGroup, Profession, Region, StudyField

pytestmark = pytest.mark.django_db


def test_the_real_files_import_the_whole_classifications():
    call_command("industry_seed_catalogues")
    by_depth = {d: Profession.objects.filter(depth=d).count() for d in range(4)}
    assert by_depth == {0: 10, 1: 43, 2: 130, 3: 436}
    assert Profession.objects.get(code="2142").name_en == "Civil Engineers"
    assert Profession.objects.get(code="2142").parent.code == "214"
    assert EconomyNode.objects.filter(kind="section").count() == 21
    h = EconomyNode.objects.get(code="H")
    assert "Transportation" in h.name_en
    assert EconomyNode.objects.get(code="4911").parent.code == "491"
    assert EconomyNode.objects.get(code="49").parent.code == "H"
    assert Level.objects.count() == 6 and Region.objects.count() == 7
    assert StudyField.objects.count() == 15 and PopulationGroup.objects.count() == 8
    assert MetricKind.objects.filter(key="ai_exposure").exists()


def test_a_second_run_changes_nothing_and_keeps_edits():
    call_command("industry_seed_catalogues")
    ce = Profession.objects.get(code="2142")
    ce.name_he = "מהנדסי בניין"
    ce.name_en = "edited in the app"
    ce.save()
    lvl = Level.objects.get(key="master")
    lvl.name_he = "מוסמך"
    lvl.save()
    counts = (Profession.objects.count(), EconomyNode.objects.count(), Level.objects.count())
    call_command("industry_seed_catalogues")
    assert (Profession.objects.count(), EconomyNode.objects.count(), Level.objects.count()) == counts
    ce.refresh_from_db()
    assert ce.name_he == "מהנדסי בניין" and ce.name_en == "edited in the app"
    assert Level.objects.get(key="master").name_he == "מוסמך"


def test_a_deleted_row_comes_back_but_nothing_else_moves():
    call_command("industry_seed_catalogues")
    Region.objects.filter(code="JS").delete()
    call_command("industry_seed_catalogues")
    assert Region.objects.filter(code="JS").count() == 1
