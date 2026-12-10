"""IN-12.1: the same gaps under every scenario, side by side; a private
scenario is the admin's only."""
import pytest
from django.contrib.auth.models import User

from industry.models import ComputeRun, GapResult, Member, Profession, Scenario

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    admin = User.objects.create_superuser("a@example.com", "a@example.com", "x")
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    law = Profession.objects.create(code="2611", name_he="עורכי דין", origin="isco")
    base = Scenario.objects.create(name="בסיס", baseline=True)
    fast = Scenario.objects.create(name="האצת תשתיות")
    secret = Scenario.objects.create(name="תרחיש פנימי", visibility="private")
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    for scen, c, lw in [(base, 2000, -300), (fast, 5000, -300), (secret, 9000, 100)]:
        GapResult.objects.create(run=run, profession=civ, scenario=scen, year=2030, demand=1, supply=0, gap=c)
        GapResult.objects.create(run=run, profession=law, scenario=scen, year=2030, demand=1, supply=0, gap=lw)
    return dict(reader=reader, admin=admin)


def test_side_by_side(client, w):
    client.force_login(w["reader"])
    page = client.get("/industry/scenarios/?year=2030").content.decode()
    assert "האצת תשתיות" in page and "תרחיש פנימי" not in page
    assert page.index("מהנדסי בניין") < page.index("עורכי דין")  # the larger spread first
    assert "5,000" in page and "3,000" in page and "9,000" not in page
    client.force_login(w["admin"])
    page = client.get("/industry/scenarios/?year=2030").content.decode()
    assert "תרחיש פנימי" in page and "7,000" in page
    assert "/industry/scenarios/" in client.get("/industry/gaps/?year=2030").content.decode()
