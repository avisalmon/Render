"""IN-11.1 and IN-5.1: Academia360 read through its API, landed in
industry, and the economy seen from one institution (spec 5.6)."""
from datetime import datetime, timedelta, timezone

import pytest
from django.contrib.auth.models import User

from industry import a360
from industry.harvester import loop
from industry.models import (
    A360Institution,
    AiSkillNeed,
    ComputeRun,
    Finding,
    GapResult,
    Level,
    Member,
    MetricKind,
    Profession,
    ProgramMapping,
    Region,
    Scenario,
    Source,
    StudyField,
)

pytestmark = pytest.mark.django_db

PAYLOAD = {
    "institutions": [{"id": 1, "slug": "technion", "name_he": "הטכניון - מכון טכנולוגי לישראל",
                      "short_name_he": "הטכניון", "kind": "university", "city": "חיפה", "region": "haifa"}],
    "studyprograms": [
        {"id": 10, "name": "הנדסה אזרחית", "field": "engineering", "level": "undergrad", "institution": 1},
        {"id": 11, "name": "תוכנית ללא תחום", "field": "", "level": "undergrad", "institution": 1}],
    "academicyears": [{"id": 3, "gregorian_from": 2024, "gregorian_to": 2025}],
    "studyprogramcounts": [{"id": 7, "study_program": 10, "academic_year": 3, "graduates": 200}],
}


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    Region.objects.create(code="HAIFA", name_he="חיפה")
    Level.objects.create(key="bachelor", name_he="תואר ראשון", order=4)
    eng = StudyField.objects.create(code="engineering", name_he="הנדסה ואדריכלות")
    MetricKind.objects.create(key="graduates", name_he="בוגרים", unit="people")
    share = MetricKind.objects.create(key="field_to_occupation_share", name_he="שיעור", unit="share")
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    src = Source.objects.create(kind="official_statistics", title="מטריצה", tier="A", visibility="members")
    Finding.objects.create(metric=share, study_field=eng, profession=civ, value=0.4, source=src,
                           status=Finding.ACCEPTED)
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    GapResult.objects.create(run=run, profession=civ, scenario=scen, year=2030, demand=13000, supply=12000, gap=1000)
    AiSkillNeed.objects.create(profession=civ, ai_level=2, year=2030, share=0.5, judgement=True, assumption="x")
    return dict(reader=reader, civ=civ, eng=eng)


def test_a_pull_lands_and_is_idempotent(w):
    out = a360.land(PAYLOAD)
    assert out["institutions"] == 1 and out["programs"] == 1 and out["graduates"] == 1 and out["skipped"] == 1
    inst = A360Institution.objects.get()
    assert inst.a360_id == "1" and inst.region.code == "HAIFA" and inst.name == "הטכניון"
    m = ProgramMapping.objects.get()
    assert (m.a360_program, m.a360_institution, m.study_field, m.level.key) == ("10", "1", w["eng"], "bachelor")
    f = Finding.objects.get(metric__key="graduates")
    assert (f.value, f.year_from, f.a360_program, f.source.kind, f.status) == (200, 2025, "10", "academia360", "accepted")
    again = a360.land(PAYLOAD)
    assert again["graduates"] == 0 and again["unchanged"] == 1
    assert Finding.objects.filter(metric__key="graduates").count() == 1 and ProgramMapping.objects.count() == 1


def test_a_pull_never_touches_industrys_own_mapping(w):
    own = ProgramMapping.objects.create(a360_program="10", study_field=w["eng"], profession=w["civ"],
                                        share_entering=0.9, basis="program_outcome")
    a360.land(PAYLOAD)
    own.refresh_from_db()
    assert own.share_entering == 0.9 and ProgramMapping.objects.count() == 2


def test_graduates_of_a_field_level_mapping_reach_supply(w):
    from industry import compute
    from industry.models import ComputeSettings
    a360.land(PAYLOAD)
    s = ComputeSettings.objects.first() or ComputeSettings.objects.create()
    g = compute._graduate_inflows(s)
    lvl = Level.objects.get(key="bachelor")
    assert g[(w["civ"].pk, lvl.pk, 2025 + s.graduate_lag_years)] == pytest.approx(80)
    # a program mapped to the profession itself wins over the matrix
    ProgramMapping.objects.create(a360_program="10", study_field=w["eng"], profession=w["civ"], level=lvl,
                                  share_entering=0.9)
    g = compute._graduate_inflows(s)
    assert g[(w["civ"].pk, lvl.pk, 2025 + s.graduate_lag_years)] == pytest.approx(180)


def test_the_institution_page(client, w):
    a360.land(PAYLOAD)
    client.force_login(w["reader"])
    page = client.get("/industry/institutions/").content.decode()
    assert "הטכניון - מכון טכנולוגי לישראל" in page and "1 תוכניות" in page and "200 בוגרים" in page
    page = client.get("/industry/institutions/1/?year=2030").content.decode()
    for s in ["הנדסה אזרחית", "מהנדסי בניין", "80 בשנה", "מחסור 1,000", "AI במקצוע", "50%", "הנדסה ואדריכלות"]:
        assert s in page, s


def test_an_empty_start_reads_honestly(client, w):
    client.force_login(w["reader"])
    assert "עוד לא נקראו מוסדות" in client.get("/industry/institutions/").content.decode()
    assert client.get("/industry/institutions/99/").status_code == 404


def test_members_only_and_the_api(client, w):
    assert client.get("/industry/institutions/").status_code == 403
    admin = User.objects.create_superuser("a@example.com", "a@example.com", "x")
    client.force_login(admin)
    plan = client.get("/industry/api/harvest/a360/").json()
    assert plan["routes"] == list(a360.ROUTES) and plan["last"] is None
    r = client.post("/industry/api/harvest/a360/", PAYLOAD, content_type="application/json")
    assert r.status_code == 201 and r.json()["graduates"] == 1
    assert client.get("/industry/api/a360-institutions/").json()


class _Client:
    def __init__(self):
        self.posted = []

    def get(self, path):
        return {"routes": ["institutions"], "last": None}

    def post(self, path, body):
        self.posted.append((path, body))
        return {"institutions": 1}


def test_the_harvester_pulls_once_a_day(tmp_path):
    state = loop.State(tmp_path)
    c, read = _Client(), []
    now = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
    fake = lambda url: read.append(url) or [{"id": 1}]  # noqa: E731
    assert loop.pull_a360({"base": "https://example.org"}, c, state, now, read=fake) == {"institutions": 1}
    assert read == ["https://example.org/academia360/api/institutions/?format=json"]
    assert c.posted == [("harvest/a360/", {"institutions": [{"id": 1}]})]
    assert loop.pull_a360({"base": "https://example.org"}, c, state, now + timedelta(hours=2), read=fake) is None
    assert loop.pull_a360({"base": "https://example.org"}, c, state, now + timedelta(hours=25), read=fake)


def test_the_institution_report(client, w):
    """IN-5.2: the institution on paper."""
    import pymupdf
    from bidi.algorithm import get_display
    a360.land(PAYLOAD)
    client.force_login(w["reader"])
    resp = client.get("/industry/institutions/1/?year=2030&format=pdf")
    assert resp["Content-Type"] == "application/pdf" and "institution-1-2030.pdf" in resp["Content-Disposition"]
    t = " ".join(p.get_text() for p in pymupdf.open(stream=resp.content, filetype="pdf"))
    for s in ["הטכניון", "מהנדסי", "בניין", "1,000", "הנדסה", "ואדריכלות", "200"]:
        assert s in t or get_display(s, base_dir="R") in t, s
    assert "format=pdf" in client.get("/industry/institutions/1/").content.decode()
