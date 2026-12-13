"""IN-1.11 (preparation): the harvest plan of spec 3.4 is seeded with the
catalogues, so the machine has work the moment it is switched on. The real
command on the real files, twice; the second run touches nothing."""
import pytest
from django.core.management import call_command

from industry import harvest
from industry.models import Cell, Wave

pytestmark = pytest.mark.django_db


def test_the_plan_is_seeded_and_wave_1_runs():
    call_command("industry_seed_catalogues")
    waves = list(Wave.objects.filter(standing=False).order_by("order"))   # the plan; IN-1.14 adds a standing wave
    assert [w.order for w in waves] == [1, 2, 3, 100]                   # 100: the education pilot, planned
    assert [w.status for w in waves] == [Wave.RUNNING, Wave.PLANNED, Wave.PLANNED, Wave.PLANNED]
    assert Cell.objects.filter(wave=waves[0]).count() == 130 * 5        # ISCO minor groups x five metrics
    assert not Cell.objects.filter(wave=waves[1]).exists()               # a planned wave has no cells yet
    nxt = harvest.next_cells(3)
    assert len(nxt) == 3 and all(c.wave_id == waves[0].pk and c.profession.depth == 2 for c in nxt)


def test_wave_2_is_civil_engineering_groups():
    call_command("industry_seed_catalogues")
    w2 = Wave.objects.get(order=2)
    assert harvest.generate_cells(w2) == 3 * 3
    codes = set(Cell.objects.filter(wave=w2).values_list("node__code", flat=True))
    assert codes == {"421", "422", "429"}


def test_a_second_run_keeps_the_plan_as_it_is_in_the_app():
    call_command("industry_seed_catalogues")
    w1 = Wave.objects.get(order=1)
    w1.name, w1.exit_share = "renamed in the app", 0.7
    w1.save()
    Wave.objects.filter(order=1).update(status=Wave.COMPLETE)
    Wave.objects.filter(order=2).update(status=Wave.RUNNING)
    cells = Cell.objects.count()
    call_command("industry_seed_catalogues")
    assert Wave.objects.count() == 6          # the plan's 3, AI, the demand models (IN-1.20), the education pilot
    w1.refresh_from_db()
    assert w1.name == "renamed in the app" and w1.exit_share == 0.7 and w1.status == Wave.COMPLETE
    assert Cell.objects.count() == cells + 9                              # the running wave 2 got its cells
