"""IN-9.1: any table to Excel (spec 5.10): CSV with a byte-order mark, its
date, scenario and sources at the top, the same filters as the page, and
a private source still the admin's only."""
import csv
import io

import pytest
from django.contrib.auth.models import User

from industry.models import (
    ComputeRun,
    EconomyNode,
    Finding,
    GapResult,
    Member,
    MetricKind,
    Profession,
    Scenario,
    Source,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    law = Profession.objects.create(code="2611", name_he="עורכי דין", origin="isco")
    expo = MetricKind.objects.create(key="ai_exposure", name_he="חשיפה", unit="index")
    secret = Source.objects.create(kind="consultant", title="דוח סודי", tier="C", visibility="private")
    Finding.objects.create(metric=expo, profession=civ, value=0.3, source=secret, year_from=2024,
                           status=Finding.ACCEPTED, locator="p. 2")
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    EconomyNode.objects.create(code="F", origin="isic", kind="section")
    for p, g in [(civ, 6300), (law, -4000)]:
        GapResult.objects.create(run=run, profession=p, scenario=scen, year=2030, demand=10000 + g, supply=10000,
                                 gap=g)
    return dict(reader=reader)


def read(resp):
    body = resp.content.decode("utf-8")
    assert body.startswith("﻿") and resp["Content-Type"].startswith("text/csv")
    return list(csv.reader(io.StringIO(body.lstrip("﻿"))))


def test_gaps_export(client, w):
    client.force_login(w["reader"])
    rows = read(client.get("/industry/gaps/?year=2030&format=csv"))
    assert rows[0] == ["מפת הפערים"] and rows[1][0] == "הופק"
    assert ["תרחיש", "בסיס"] in rows and ["שנה", "2030"] in rows
    data = rows[rows.index(next(r for r in rows if r and r[0] == "צד")) + 1:]
    assert [r[1] for r in data] == ["2142", "2611"] and data[0][5] == "6300"


def test_profession_export_keeps_a_private_source_private(client, w):
    client.force_login(w["reader"])
    rows = read(client.get("/industry/professions/2142/?format=csv"))
    flat = " ".join(" ".join(r) for r in rows)
    assert "מקור פרטי" in flat and "דוח סודי" not in flat


def test_ai_export_and_the_links(client, w):
    client.force_login(w["reader"])
    rows = read(client.get("/industry/ai/?format=csv"))
    assert any(r and r[0] == "2142" for r in rows)
    for url in ["/industry/gaps/?year=2030", "/industry/ai/", "/industry/professions/2142/"]:
        assert "format=csv" in client.get(url).content.decode(), url


def test_export_is_for_members(client, w):
    assert client.get("/industry/gaps/?format=csv").status_code == 403
