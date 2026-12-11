"""IN-11.2: the gaps go back to Academia360. A JSON feed per institution:
the shortages its fields feed, where its graduates go with the gap, where
it is strong. Closed (404) unless a token is set and presented."""
import pytest

from industry.models import ComputeRun, Finding, GapResult, MetricKind, Profession, Scenario, Source
from tests.test_industry_in5_3 import program, w  # noqa: F401

pytestmark = pytest.mark.django_db
URL = "/industry/api/a360/institutions/1/gaps/"


@pytest.fixture
def gapped(w):  # noqa: F811
    program(w, w["a"], w["eng"], "p1", 600)
    program(w, w["b"], w["eng"], "p3", 400)
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    share = MetricKind.objects.create(key="field_to_occupation_share", name_he="שיעור", unit="share")
    src = Source.objects.create(kind="official_statistics", title="פנימי", tier="A", visibility="private")
    Finding.objects.create(metric=share, study_field=w["eng"], profession=civ, value=0.4, source=src,
                           status=Finding.ACCEPTED)
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    GapResult.objects.create(run=run, profession=civ, scenario=scen, year=2030, demand=13000, supply=12000, gap=1000)
    return w


def test_closed_without_a_token(client, settings, gapped):
    settings.INDUSTRY_A360_TOKEN = ""
    settings.INDUSTRY_AGENT_TOKEN = ""
    assert client.get(URL).status_code == 404
    assert client.get(URL, HTTP_AUTHORIZATION="Bearer anything").status_code == 404
    settings.INDUSTRY_A360_TOKEN = "a360-token-0123456789"
    assert client.get(URL).status_code == 404
    assert client.get(URL, HTTP_AUTHORIZATION="Bearer wrong").status_code == 404


def test_the_feed(client, settings, gapped):
    settings.INDUSTRY_A360_TOKEN = "a360-token-0123456789"
    r = client.get(URL, HTTP_AUTHORIZATION="Bearer a360-token-0123456789")
    assert r.status_code == 200
    d = r.json()
    assert d["institution"] == "1" and d["year"] == 2030 and d["scenario"] == "בסיס"
    (short,) = d["shortages"]
    assert short["code"] == "2142" and short["gap"] == 1000 and short["graduates_to_it"] == 240   # 600 x 0.4
    assert d["strength"][0]["field"] == "engineering" and d["strength"][0]["share_pct"] == 60.0
    assert "פנימי" not in r.content.decode()      # no source names travel
    assert client.get("/industry/api/a360/institutions/999/gaps/",
                      HTTP_AUTHORIZATION="Bearer a360-token-0123456789").status_code == 404
