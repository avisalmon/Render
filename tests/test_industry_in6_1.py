"""IN-6.1: from the gap to the program (spec 5.7): recommendations computed
from the latest run without a model, programs taken up against them, the
national picture of who works on which gap, and actuals from Academia360."""
import pytest
from django.contrib.auth.models import User

from industry import programs as P
from industry.models import (
    A360Institution,
    ComputeRun,
    Finding,
    GapResult,
    ManagedProgram,
    Member,
    MetricKind,
    Profession,
    ProgramMapping,
    Recommendation,
    Scenario,
    Source,
    StudyField,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    admin = User.objects.create_superuser("a@example.com", "a@example.com", "x")
    eng = StudyField.objects.create(code="engineering", name_he="הנדסה ואדריכלות")
    share = MetricKind.objects.create(key="field_to_occupation_share", name_he="שיעור", unit="share")
    grads = MetricKind.objects.create(key="graduates", name_he="בוגרים", unit="people")
    civ = Profession.objects.create(code="2142", name_he="מהנדסי בניין", origin="isco")
    law = Profession.objects.create(code="2611", name_he="עורכי דין", origin="isco")
    src = Source.objects.create(kind="official_statistics", title="מטריצה", tier="A", visibility="members")
    Finding.objects.create(metric=share, study_field=eng, profession=civ, value=0.4, source=src,
                           status=Finding.ACCEPTED)
    A360Institution.objects.create(a360_id="1", name_he="הטכניון", pulled_at="2026-12-10T00:00Z")
    ProgramMapping.objects.create(a360_program="10", a360_institution="1", study_field=eng)
    Finding.objects.create(metric=grads, a360_program="10", study_field=eng, value=300, year_from=2025,
                           source=src, status=Finding.ACCEPTED)
    scen = Scenario.objects.create(name="בסיס", baseline=True)
    run = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    GapResult.objects.create(run=run, profession=civ, scenario=scen, year=2035, demand=13000, supply=10000, gap=3000)
    GapResult.objects.create(run=run, profession=law, scenario=scen, year=2035, demand=9000, supply=10000, gap=-1000)
    return dict(reader=reader, admin=admin, civ=civ, run=run, scen=scen, grads=grads, src=src)


def test_the_arithmetic_is_plain_and_stated(w):
    # 2026: first intake 2027, a three-year degree, one year's lag: entering from 2031, five cohorts by 2035
    assert P.timing(2035, this_year=2026) == (2027, 2031, 5)
    assert P.refresh(w["run"], w["scen"], this_year=2026) == 1
    rec = Recommendation.objects.get()
    assert rec.profession == w["civ"] and rec.gap == 3000 and rec.people_per_year == 600 and rec.start_year == 2027
    assert rec.study_field.code == "engineering" and rec.candidates == [{"a360_id": "1", "name": "הטכניון",
                                                                         "graduates": 300}]
    for s in ["3,000", "600", "2027", "2031", "5 מחזורים", "הנדסה ואדריכלות", "40%"]:
        assert s in rec.reasoning, s


def test_a_rerun_keeps_what_people_decided(w):
    P.refresh(w["run"], w["scen"], this_year=2026)
    Recommendation.objects.update(status=Recommendation.DISMISSED, note="יש כבר תוכנית ממשלתית")
    run2 = ComputeRun.objects.create(year_from=2025, year_to=2040, status=ComputeRun.DONE)
    GapResult.objects.create(run=run2, profession=w["civ"], scenario=w["scen"], year=2035, demand=1, supply=0,
                             gap=2500)
    P.refresh(run2, w["scen"], this_year=2026)
    rec = Recommendation.objects.get()
    assert rec.status == "dismissed" and rec.note and rec.gap == 2500 and rec.run == run2


def test_the_national_picture(w):
    P.refresh(w["run"], w["scen"], this_year=2026)
    assert [r["state"] for r in P.national(w["scen"])] == ["nobody"]
    ManagedProgram.objects.create(profession=w["civ"], name="הנדסה אזרחית בצפון", target_per_year=200,
                                  year_from=2027, status="funded")
    row = P.national(w["scen"])[0]
    assert (row["state"], row["committed"], row["pct"]) == ("partial", 200, 33)
    ManagedProgram.objects.create(profession=w["civ"], name="עוד", target_per_year=500, year_from=2027,
                                  status="proposed")
    assert P.national(w["scen"])[0]["committed"] == 200  # only active programs count


def test_the_admin_takes_a_recommendation(client, w):
    P.refresh(w["run"], w["scen"], this_year=2026)
    rec = Recommendation.objects.get()
    client.force_login(w["admin"])
    page = client.get(f"/industry/programs/new/?rec={rec.pk}").content.decode()
    assert 'value="600"' in page and "הטכניון" in page
    r = client.post("/industry/programs/new/", {"rec": rec.pk, "name": "הנדסה אזרחית", "target_per_year": "250",
                                                "year_from": "2027", "status": "agreed", "a360_institution": "1",
                                                "a360_program": "10"})
    mp = ManagedProgram.objects.get()
    assert r.status_code == 302 and r["Location"] == f"/industry/programs/{mp.pk}/"
    rec.refresh_from_db()
    assert rec.status == "taken" and mp.recommendation == rec and mp.created_by == w["admin"]
    Finding.objects.create(metric=w["grads"], a360_program="10", value=200, year_from=2028, source=w["src"],
                           status=Finding.ACCEPTED)
    page = client.get(f"/industry/programs/{mp.pk}/").content.decode()
    assert "200 בוגרים" in page and "80% מהיעד" in page and "2025" not in page.split("בפועל מול היעד")[1][:200]


def test_bad_input_is_refused_and_readers_only_read(client, w):
    P.refresh(w["run"], w["scen"], this_year=2026)
    rec = Recommendation.objects.get()
    client.force_login(w["admin"])
    page = client.post("/industry/programs/new/", {"rec": rec.pk, "name": "x", "target_per_year": "-5",
                                                   "year_from": "2027"}).content.decode()
    assert ManagedProgram.objects.count() == 0 and "יעד חיובי" in page
    mp = ManagedProgram.objects.create(profession=w["civ"], name="קיימת", target_per_year=100, year_from=2027)
    client.force_login(w["reader"])
    page = client.get("/industry/programs/").content.decode()
    assert "מהנדסי בניין" in page and "לקחת לתוכנית" not in page and "קיימת" in page
    assert client.post(f"/industry/programs/{mp.pk}/", {"name": "שונה"}).status_code == 403
    assert client.get("/industry/programs/new/?rec=1").status_code == 403
    assert client.post(f"/industry/recommendations/{rec.pk}/status/", {"status": "dismissed"}).status_code == 403


def test_the_page_refreshes_on_a_new_run_and_dismissing(client, w):
    client.force_login(w["admin"])
    page = client.get("/industry/programs/").content.decode()
    assert "מהנדסי בניין" in page and "אף אחד לא עובד עליו" in page
    rec = Recommendation.objects.get()
    client.post(f"/industry/recommendations/{rec.pk}/status/", {"status": "dismissed"})
    assert "מהנדסי בניין" not in client.get("/industry/programs/").content.decode().split("המלצות")[1]
    assert client.get("/industry/programs/").status_code == 200
    client.logout()
    assert client.get("/industry/programs/").status_code == 403


def test_programs_reach_the_gap_map_and_the_pages(client, w):
    """IN-6.2: an active program's cohorts lower the gap shown, and the
    profession and institution pages list it."""
    lag_entry = 2027 + P.DEGREE_YEARS + 1  # 2031
    mp = ManagedProgram.objects.create(profession=w["civ"], name="הנדסה אזרחית בצפון", target_per_year=200,
                                       year_from=2027, status="running", a360_institution="1")
    assert P.contribution(mp, 2035) == 200 * (2035 - lag_entry + 1)
    assert P.contribution(mp, 2030) == 0
    mp.year_to = 2028
    assert P.contribution(mp, 2035) == 400  # two cohorts
    mp.save()
    client.force_login(w["reader"])
    page = client.get("/industry/gaps/?year=2035").content.decode()
    assert "עם התוכניות: 2,600" in page
    assert "הנדסה אזרחית בצפון" in client.get("/industry/professions/2142/?year=2035").content.decode()
    assert "הנדסה אזרחית בצפון" in client.get("/industry/institutions/1/").content.decode()
    ManagedProgram.objects.update(status="proposed")
    assert "עם התוכניות" not in client.get("/industry/gaps/?year=2035").content.decode()


def test_a_program_behind_its_target_says_so(client, w):
    """IN-6.3: the newest counted year under 80% of the target is behind."""
    mp = ManagedProgram.objects.create(profession=w["civ"], name="מסלול", target_per_year=250, year_from=2025,
                                       status="running", a360_program="10")
    assert P.standing(mp) == {"state": "on_track", "year": 2025, "pct": 120}
    Finding.objects.create(metric=w["grads"], a360_program="10", value=150, year_from=2026, source=w["src"],
                           status=Finding.ACCEPTED)
    assert P.standing(mp) == {"state": "behind", "year": 2026, "pct": 60}
    client.force_login(w["reader"])
    assert "בפיגור: 60% ב־2026" in client.get("/industry/programs/").content.decode()
    assert "בפיגור: ב־2026 סיימו 60% מהיעד" in client.get(f"/industry/programs/{mp.pk}/").content.decode()
    mp.a360_program = ""
    mp.save()
    assert P.standing(mp)["state"] == "waiting"


def test_a_domain_expert_proposes_the_admin_decides(client, w):
    """IN-6.4."""
    from django.core import mail
    expert = User.objects.create_user("e@example.com", "e@example.com", "x")
    Member.objects.create(user=expert, level=Member.DOMAIN_EXPERT)
    P.refresh(w["run"], w["scen"], this_year=2026)
    rec = Recommendation.objects.get()
    client.force_login(expert)
    page = client.get("/industry/programs/").content.decode()
    assert "להציע תוכנית" in page and "לא רלוונטי" not in page
    form = client.get(f"/industry/programs/new/?rec={rec.pk}").content.decode()
    assert 'name="status"' not in form and "נשלחת למנהל" in form
    client.post("/industry/programs/new/", {"rec": rec.pk, "name": "מסלול הנדסאים", "target_per_year": "120",
                                            "year_from": "2027", "status": "funded"})
    mp = ManagedProgram.objects.get()
    rec.refresh_from_db()
    assert mp.status == "proposed" and rec.status == "open"
    assert mail.outbox and "a@example.com" in mail.outbox[0].to and "מסלול הנדסאים" in mail.outbox[0].body
    assert client.post(f"/industry/programs/{mp.pk}/", {"name": "x", "target_per_year": "1", "year_from": "2027",
                                                        "status": "funded"}).status_code == 403
    client.force_login(w["reader"])
    assert client.get(f"/industry/programs/new/?rec={rec.pk}").status_code == 403
