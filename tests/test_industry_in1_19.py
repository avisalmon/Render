"""IN-1.19: from the harvest to the numbers. Accepted employed counts become
supply stocks by the machine (one finding each, the deepest profession only,
a person's stock untouched); the day's close builds them and runs one
computation; the harvest board says what is already known."""
import pytest
from django.contrib.auth.models import User

from industry import inputs
from industry.models import (
    ComputeRun,
    Finding,
    MetricKind,
    Profession,
    Source,
    SupplyResult,
    SupplyStock,
)

pytestmark = pytest.mark.django_db
TOKEN = "t-close-0123456789"


@pytest.fixture
def w(db, settings):
    settings.INDUSTRY_AGENT_TOKEN = TOKEN
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    emp = MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    a = Source.objects.create(kind="official_statistics", title="LFS 2.18", tier="A", url="https://example.org/a")
    c = Source.objects.create(kind="consultant", title="report", tier="C", url="https://example.org/c")
    p2 = Profession.objects.create(code="2", origin="isco", name_he="אקדמאים")
    p21 = Profession.objects.create(code="21", parent=p2, origin="isco")
    p214 = Profession.objects.create(code="214", parent=p21, origin="isco", name_he="מהנדסים")
    p215 = Profession.objects.create(code="215", parent=p21, origin="isco", name_he="מהנדסי חשמל")

    def f(prof, value, src, year=2024, **kw):
        return Finding.objects.create(metric=emp, profession=prof, value=value, source=src, year_from=year,
                                      status=kw.pop("status", Finding.ACCEPTED), locator="t", **kw)
    return dict(avi=avi, p2=p2, p21=p21, p214=p214, p215=p215, a=a, c=c, f=f)


def test_counts_become_stocks_at_the_deepest_profession_with_the_best_finding(w):
    f = w["f"]
    f(w["p21"], 90000, w["a"])                      # a parent: its children have numbers, so no stock
    best = f(w["p214"], 41000, w["a"])
    f(w["p214"], 45000, w["c"])                     # a weaker source for the same year
    f(w["p215"], 20000, w["c"])
    f(w["p215"], 99999, w["a"], status=Finding.REJECTED)
    res = inputs.sync_stocks()
    assert res["made"] == 2 and res["stocks"] == 2
    s = SupplyStock.objects.get(profession=w["p214"])
    assert (s.heads, s.finding_id, s.year) == (41000, best.pk, 2024)
    assert not SupplyStock.objects.filter(profession=w["p21"]).exists()
    assert inputs.sync_stocks()["made"] == 0          # idempotent

    pref = f(w["p214"], 43000, w["c"], preferred=True)
    best.status = Finding.SUPERSEDED
    best.save()
    assert inputs.sync_stocks()["updated"] == 1
    assert SupplyStock.objects.get(profession=w["p214"]).finding == pref


def test_a_stock_a_person_typed_is_kept(w):
    w["f"](w["p214"], 41000, w["a"])
    SupplyStock.objects.create(profession=w["p214"], year=2024, heads=50000, judgement=True,
                               assumption="the union's own count")
    res = inputs.sync_stocks()
    assert res["kept_by_hand"] == 1 and res["made"] == 0
    assert SupplyStock.objects.get(profession=w["p214"]).heads == 50000


def test_the_close_builds_stocks_and_computes_and_the_board_shows_it(client, w):
    w["f"](w["p214"], 41000, w["a"])
    w["f"](w["p215"], 20000, w["a"])
    r = client.post("/industry/api/harvest/close/", {}, content_type="application/json",
                    HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    assert r.status_code == 201 and r.json()["stocks"]["made"] == 2
    run = ComputeRun.objects.get(pk=r.json()["run"])
    assert SupplyResult.objects.filter(run=run, profession=w["p214"], node=None, region=None).exists()
    client.force_login(w["avi"])
    page = client.get("/industry/harvest/").content.decode()
    assert "data-known" in page and "61,000" in page and "מהנדסים" in page
    assert "מחכה למודלי ביקוש" in page
    client.logout()
    assert client.post("/industry/api/harvest/close/", {}, content_type="application/json").status_code in (401, 403)
