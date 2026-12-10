"""IN-4.3: the gap map by level: a filter appears when the run computed
more than one level, and it narrows the gaps, the drivers and the Excel."""
import pytest
from django.contrib.auth.models import User

from industry.models import ComputeRun, GapResult, Level, Member, Profession, Scenario

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    pe = Level.objects.create(key="practical_engineer", name_he="הנדסאי", order=3)
    ba = Level.objects.create(key="bachelor", name_he="תואר ראשון", order=4)
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    GapResult.objects.create(run=run, profession=civ, level=pe, scenario=scen, year=2030, demand=5000, supply=3000,
                             gap=2000)
    GapResult.objects.create(run=run, profession=civ, level=ba, scenario=scen, year=2030, demand=8000, supply=8500,
                             gap=-500)
    return dict(reader=reader)


def test_the_level_filter(client, w):
    client.force_login(w["reader"])
    page = client.get("/industry/gaps/?year=2030").content.decode()
    assert 'name="level"' in page and "הנדסאי" in page and "1,500" in page  # all levels: 2,000 - 500
    page = client.get("/industry/gaps/?year=2030&level=practical_engineer").content.decode()
    assert "2,000" in page and "1,500" not in page
    page = client.get("/industry/gaps/?year=2030&level=bachelor").content.decode()
    assert "עודף" in page and "500" in page
    body = client.get("/industry/gaps/?year=2030&level=practical_engineer&format=csv").content.decode("utf-8")
    assert "רמה,הנדסאי" in body
