"""IN-10.1: editions (spec 5.11): freeze a computation, compare it with the
previous one with the reason traced through the chain, and mail members
who follow a moved profession, sector or institution."""
from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.utils import timezone

from industry import editions as E
from industry.models import (
    ComputeRun,
    DemandResult,
    EconomyNode,
    Edition,
    Finding,
    Follow,
    GapResult,
    Member,
    MetricKind,
    Profession,
    Scenario,
    Source,
)

pytestmark = pytest.mark.django_db


def _run(scen, node, rows, ago):
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    ComputeRun.objects.filter(pk=run.pk).update(started_at=timezone.now() - timedelta(days=ago))
    run.refresh_from_db()
    for prof, demand, supply, before in rows:
        GapResult.objects.create(run=run, profession=prof, scenario=scen, year=2030, demand=demand, supply=supply,
                                 gap=demand - supply)
        DemandResult.objects.create(run=run, scenario=scen, profession=prof, node=node, year=2030, before_ai=before,
                                    person_years=demand)
    return run


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    admin = User.objects.create_superuser("a@example.com", "a@example.com", "x")
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    law = Profession.objects.create(code="2611", name_he="עורכי דין", origin="isco")
    node = EconomyNode.objects.create(code="F", origin="isic", kind="section", name_he="בינוי")
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    old = _run(scen, node, [(civ, 13000, 12000, 13000), (law, 9000, 10000, 9000)], ago=30)
    emp = MetricKind.objects.create(key="employed_count", name_he="מספר מועסקים", unit="people")
    src = Source.objects.create(kind="official_statistics", title="סקר", tier="A")
    f = Finding.objects.create(metric=emp, profession=civ, value=11000, source=src, status=Finding.ACCEPTED)
    Finding.objects.filter(pk=f.pk).update(created_at=timezone.now() - timedelta(days=10))
    new = _run(scen, node, [(civ, 14500, 11000, 15000), (law, 9020, 10000, 9020)], ago=1)
    return dict(reader=reader, admin=admin, civ=civ, node=node, scen=scen, old=old, new=new)


def test_compare_traces_the_reason(w):
    moves = E.compare(w["old"], w["new"], w["scen"], 2030)
    assert [m["code"] for m in moves] == ["2142"]  # the lawyers moved 20, under the bar
    m = moves[0]
    assert (m["old"], m["new"], m["delta"]) == (1000, 3500, 2500)
    for s in ["הביקוש עלה ב־1,500", "השפעת AI הורידה 500", "ההיצע ירד ב־1,000", "ממצאים חדשים: מספר מועסקים"]:
        assert s in m["why"], s


def test_freezing_mails_the_followers(client, w):
    Edition.objects.create(run=w["old"], name="רבעון 4, 2026")
    Follow.objects.create(user=w["reader"], node=w["node"])
    other = User.objects.create_user("o@example.com", "o@example.com", "x")
    Member.objects.create(user=other, level=Member.READER)
    Follow.objects.create(user=other, profession=Profession.objects.get(code="2611"))
    client.force_login(w["admin"])
    r = client.post("/industry/editions/freeze/", {"name": "רבעון 1, 2027"})
    ed = Edition.objects.get(name="רבעון 1, 2027")
    assert r.status_code == 302 and ed.run == w["new"] and ed.made_by == w["admin"]
    assert [m.to for m in mail.outbox] == [["r@example.com"]]
    body = mail.outbox[0].body
    assert "בינוי" in body and "מהנדסי בניין" in body and "מ־1,000 ל־3,500" in body and f"/industry/editions/{ed.pk}/" in body
    # one edition per run
    client.post("/industry/editions/freeze/", {"name": "שוב"})
    assert Edition.objects.count() == 2


def test_the_edition_page_and_the_list(client, w):
    Edition.objects.create(run=w["old"], name="רבעון 4, 2026")
    ed = Edition.objects.create(run=w["new"], name="רבעון 1, 2027")
    client.force_login(w["reader"])
    page = client.get(f"/industry/editions/{ed.pk}/?year=2030").content.decode()
    assert "מה זז ב־2030 מאז רבעון 4, 2026" in page and "מהנדסי בניין" in page and "+2,500" in page
    lst = client.get("/industry/editions/").content.decode()
    assert "רבעון 1, 2027" in lst and "להקפיא" not in lst
    first = Edition.objects.get(name="רבעון 4, 2026")
    assert "המהדורה הראשונה" in client.get(f"/industry/editions/{first.pk}/").content.decode()


def test_follow_toggles_and_stays_on_the_site(client, w):
    client.force_login(w["reader"])
    r = client.post("/industry/follow/", {"kind": "profession", "code": "2142", "next": "/industry/professions/2142/"})
    assert r["Location"] == "/industry/professions/2142/" and Follow.objects.filter(user=w["reader"]).count() == 1
    assert "עוקב: הפסק לעקוב" in client.get("/industry/professions/2142/").content.decode()
    r = client.post("/industry/follow/", {"kind": "profession", "code": "2142", "next": "https://evil.example/"})
    assert r["Location"] == "/industry/" and Follow.objects.count() == 0
    assert client.post("/industry/follow/", {"kind": "node", "code": "ZZ"}).status_code == 404


def test_readers_cannot_freeze(client, w):
    client.force_login(w["reader"])
    assert client.post("/industry/editions/freeze/", {"name": "x"}).status_code == 403
    client.logout()
    assert client.get("/industry/editions/").status_code == 403
    assert client.post("/industry/follow/", {"kind": "profession", "code": "2142"}).status_code == 403


def test_outputs_carry_their_edition(client, w):
    """Spec 5.10: every output with its edition once editions exist."""
    import csv
    import io
    Edition.objects.create(run=w["new"], name="רבעון 1, 2027")
    client.force_login(w["reader"])
    body = client.get("/industry/gaps/?year=2030&format=csv").content.decode("utf-8").lstrip("﻿")
    assert ["מהדורה", "רבעון 1, 2027"] in list(csv.reader(io.StringIO(body)))


def test_the_forecast_against_what_was_measured(client, w):
    """IN-10.2: an employed count accepted after the edition, for a year it
    forecast, against the forecast heads of that year."""
    from industry.models import SupplyResult
    ed = Edition.objects.create(run=w["old"], name="רבעון 4, 2026")
    SupplyResult.objects.create(run=w["old"], profession=w["civ"], scenario=w["scen"], year=2026, heads=11500,
                                person_years=11500)
    emp = MetricKind.objects.get(key="employed_count")
    src = Source.objects.get()
    early = Finding.objects.create(metric=emp, profession=w["civ"], value=99999, year_from=2026, source=src,
                                   status=Finding.ACCEPTED)
    Finding.objects.filter(pk=early.pk).update(created_at=w["old"].started_at - timedelta(days=1))  # known before
    Finding.objects.create(metric=emp, profession=w["civ"], value=12500, year_from=2026, source=src,
                           status=Finding.ACCEPTED)
    acc = E.accuracy(ed, w["scen"])
    assert acc["rows"] == [{"code": "2142", "name": "מהנדסי בניין", "year": 2026, "forecast": 11500,
                            "observed": 12500, "error": -8.0}]
    assert acc["mean_error"] == 8.0
    client.force_login(w["reader"])
    page = client.get(f"/industry/editions/{ed.pk}/").content.decode()
    assert "חזתה 11,500 · נמדד 12,500 · -8.0%" in page
