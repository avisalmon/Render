"""IN-10.3: an edition's demand against the market that came after it:
employed plus vacancies as the observed demand (no error where the models
covered only part of the profession), and wages as a direction check."""
from datetime import timedelta

import pytest
from django.utils import timezone

from industry import editions as E
from industry.models import Edition, Finding, GapResult, MetricKind, Source
from tests.test_industry_in10_1 import w  # noqa: F401

pytestmark = pytest.mark.django_db


def obs(w, key, prof, value, year, ago=None):  # noqa: F811
    metric, _ = MetricKind.objects.get_or_create(key=key, defaults={"name_he": key, "unit": "people"})
    src = Source.objects.get(title="סקר")
    f = Finding.objects.create(metric=metric, profession=prof, value=value, year_from=year, source=src,
                               status=Finding.ACCEPTED)
    if ago is not None:
        Finding.objects.filter(pk=f.pk).update(created_at=timezone.now() - timedelta(days=ago))
    return f


def test_waiting_for_vacancies(client, w):  # noqa: F811
    ed = Edition.objects.create(run=w["new"], name="מהדורה")
    d = E.demand_accuracy(ed, w["scen"])
    assert d["rows"] == [] and d["mean_error"] is None and d["wages"]["rows"] == []
    client.force_login(w["reader"])
    page = client.get(f"/industry/editions/{ed.pk}/").content.decode()
    assert "data-demand-accuracy" in page and "מחכה לנתוני משרות פנויות" in page and "מחכה לנתוני שכר" in page


def test_demand_against_employed_plus_vacancies(client, w):  # noqa: F811
    ed = Edition.objects.create(run=w["new"], name="מהדורה")
    GapResult.objects.filter(run=w["new"]).update(coverage=1.0)
    obs(w, "employed_count", w["civ"], 12500, 2030)
    obs(w, "vacancies", w["civ"], 1000, 2030)            # observed demand 13,500, forecast 14,500
    d = E.demand_accuracy(ed, w["scen"])
    (r,) = d["rows"]
    assert (r["forecast"], r["observed"], r["vacancies"], r["error"]) == (14500, 13500, 1000, 7.4)
    assert d["mean_error"] == 7.4
    client.force_login(w["reader"])
    page = client.get(f"/industry/editions/{ed.pk}/").content.decode()
    assert "חזתה 14,500 · נמדד 13,500 (מהם 1,000 משרות פנויות) · +7.4%" in page


def test_partial_coverage_has_no_error(w):  # noqa: F811
    ed = Edition.objects.create(run=w["new"], name="מהדורה")
    GapResult.objects.filter(run=w["new"]).update(coverage=0.3)
    obs(w, "employed_count", w["civ"], 40000, 2030)
    obs(w, "vacancies", w["civ"], 1000, 2030)
    d = E.demand_accuracy(ed, w["scen"])
    assert d["rows"][0]["error"] is None and d["rows"][0]["coverage"] == 30 and d["mean_error"] is None


def test_wages_check_the_direction(w):  # noqa: F811
    ed = Edition.objects.create(run=w["new"], name="מהדורה")
    law = w["civ"].__class__.objects.get(code="2611")
    obs(w, "wage", w["civ"], 20000, 2025, ago=60)
    obs(w, "wage", w["civ"], 22050, 2027)                # +5% a year; the forecast says shortage (+3,500)
    obs(w, "wage", law, 15000, 2025, ago=60)
    obs(w, "wage", law, 15300, 2027)                     # about +1% a year; the forecast says surplus
    rows = {r["code"]: r for r in E.wage_check(ed, w["scen"])["rows"]}
    assert rows["2142"]["wage_change"] == 5.0 and rows["2142"]["agrees"] is True
    assert rows["2611"]["agrees"] is True            # wages behind the median, a surplus: agrees
    GapResult.objects.filter(run=w["new"], profession=law).update(gap=2000)
    rows = {r["code"]: r for r in E.wage_check(ed, w["scen"])["rows"]}
    assert rows["2611"]["agrees"] is False
