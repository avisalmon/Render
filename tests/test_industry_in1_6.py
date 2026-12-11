"""IN-1.6: the landing gate (spec 3.2 to 3.4, data model section 2).

One batch format for every channel. Automatic checks per row; a row that
fails does not land and comes back with its reason; a batch whose second
reading fails goes back whole; what lands is accepted under the agent's
name, logged with the batch, and can be undone exactly."""
import pytest
from django.contrib.auth.models import User

from industry.models import (
    ChangeLog,
    EconomyNode,
    Finding,
    Level,
    MetricKind,
    Profession,
    ResearchBatch,
    ResearchTask,
    Source,
)

pytestmark = pytest.mark.django_db
J = "application/json"
TOKEN = "t-land-0123456789"


@pytest.fixture
def w(db, settings, client):
    settings.INDUSTRY_AGENT_TOKEN = TOKEN
    User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    MetricKind.objects.create(key="labour_key_per_billion", name_he="מפתח", unit="person-years per billion ILS")
    p = Profession.objects.create(code="2142", name_en="Civil Engineers", origin="isco")
    n = EconomyNode.objects.create(code="H", name_en="Transportation", origin="isic", kind="section")
    Level.objects.create(key="bachelor", name_he="תואר ראשון", order=4)
    task = ResearchTask.objects.create(question="how many civil engineers")
    return dict(p=p, n=n, task=task)


def post(client, body):
    return client.post("/industry/api/land/", body, content_type=J, HTTP_AUTHORIZATION=f"Bearer {TOKEN}")


def batch(w, findings, sources=None, **kw):
    b = {"task": w["task"].pk, "note": "looked in the LFS tables",
         "sources": sources if sources is not None else [
             {"ref": "lfs", "kind": "official_statistics", "title": "Labour force survey 2023", "publisher": "CBS",
              "url": "https://www.cbs.gov.il/x", "tier": "A"}],
         "findings": findings, "second_reading": {"checked": 2, "passed": 2}}
    b.update(kw)
    return b


def good(**kw):
    f = {"source": "lfs", "metric": "employed_count", "subject": {"profession": "2142", "level": "bachelor"},
         "value": 19800, "unit": "people", "year_from": 2023, "locator": "table 4.2", "quote": "19.8 thousand"}
    f.update(kw)
    return f


def test_a_clean_batch_lands_accepted_under_the_agent(client, w):
    r = post(client, batch(w, [good(), good(value=21000, year_from=2024, quote="21 thousand")]))
    assert r.status_code == 201, r.content
    out = r.json()
    assert out["landed"] == 2 and out["rejected"] == [] and out["status"] == "landed"
    b = ResearchBatch.objects.get(pk=out["batch"])
    assert b.status == ResearchBatch.LANDED and b.findings_count == 2 and b.sources_count == 1
    assert b.second_reading_pass == 1.0
    fs = Finding.objects.filter(batch=b)
    assert {f.status for f in fs} == {Finding.ACCEPTED}
    assert {f.actor_kind for f in fs} == {ChangeLog.AGENT}
    assert fs.first().profession == w["p"] and fs.first().source.title == "Labour force survey 2023"
    assert ChangeLog.objects.filter(batch=str(b.pk), model="Finding").count() == 2
    w["task"].refresh_from_db()
    assert w["task"].status == ResearchTask.RETURNED


@pytest.mark.parametrize("bad, reason", [
    ({"metric": "no_such_metric"}, "metric"),
    ({"unit": "dollars"}, "unit"),
    ({"year_from": None}, "year"),
    ({"locator": ""}, "page"),
    ({"subject": {"profession": "9999"}}, "subject"),
    ({"subject": {}}, "subject"),
    ({"source": "nowhere"}, "source"),
])
def test_a_row_that_fails_a_check_comes_back_with_its_reason(client, w, bad, reason):
    r = post(client, batch(w, [good(), good(**bad)]))
    out = r.json()
    assert out["landed"] == 1
    assert len(out["rejected"]) == 1 and out["rejected"][0]["index"] == 1
    assert reason in out["rejected"][0]["reason"]


def test_a_judgement_needs_its_assumption_and_no_source(client, w):
    out = post(client, batch(w, [good(source=None, judgement=True, locator="")])).json()
    assert out["landed"] == 0 and "assumption" in out["rejected"][0]["reason"]
    out = post(client, batch(w, [good(source=None, judgement=True, locator="", assumption="like 2022 plus growth")])).json()
    assert out["landed"] == 1
    assert Finding.objects.get(batch_id=out["batch"]).judgement


def test_duplicates_are_skipped_not_rejected(client, w):
    post(client, batch(w, [good()]))
    out = post(client, batch(w, [good()])).json()
    assert out["landed"] == 0 and out["duplicates"] == 1 and out["rejected"] == []
    assert Finding.objects.count() == 1
    assert Source.objects.count() == 1  # the same source by title and publisher is reused


def test_a_wild_outlier_is_rejected(client, w):
    post(client, batch(w, [good(), good(value=20500, quote="20.5k", locator="t2")]))
    out = post(client, batch(w, [good(value=900000, quote="900k", locator="t3")])).json()
    assert out["landed"] == 0 and "outlier" in out["rejected"][0]["reason"]


def test_a_failed_second_reading_sends_the_whole_batch_back(client, w):
    out = post(client, batch(w, [good()], second_reading={"checked": 10, "passed": 7})).json()
    assert out["status"] == "failed" and out["landed"] == 0
    assert Finding.objects.count() == 0
    assert ResearchBatch.objects.get(pk=out["batch"]).status == ResearchBatch.FAILED


def test_not_found_is_kept(client, w):
    out = post(client, batch(w, [], sources=[], not_found=True, note="no table for this in the LFS")).json()
    assert out["status"] == "not_found"
    w["task"].refresh_from_db()
    assert w["task"].status == ResearchTask.NOT_FOUND and "no table" in w["task"].note


def test_undo_reverses_exactly_what_the_batch_wrote(client, w):
    first = post(client, batch(w, [good()])).json()
    second = post(client, batch(w, [good(value=21000, year_from=2024, quote="21k")], sources=[
        {"ref": "lfs", "kind": "official_statistics", "title": "Labour force survey 2023", "publisher": "CBS", "tier": "A",
         "url": "https://www.cbs.gov.il/x"},
        {"ref": "x", "kind": "academic", "title": "Unused paper", "tier": "B", "url": "https://example.org"}])).json()
    r = client.post(f"/industry/api/batches/{second['batch']}/undo/", HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    assert r.status_code == 200
    assert Finding.objects.count() == 1 and Finding.objects.get().batch_id == first["batch"]
    assert not Source.objects.filter(title="Unused paper").exists()
    assert Source.objects.filter(title="Labour force survey 2023").exists()
    assert ResearchBatch.objects.get(pk=second["batch"]).status == ResearchBatch.UNDONE


def test_landing_is_closed_to_readers(client, w):
    u = User.objects.create_user("r@example.com", "r@example.com", "x")
    from industry.models import Member
    Member.objects.create(user=u, level=Member.READER)
    client.force_login(u)
    assert client.post("/industry/api/land/", batch(w, [good()]), content_type=J).status_code == 403


def test_every_row_not_found_is_a_not_found_batch(client, w):
    """The agent may say "not found" on each row instead of on the batch."""
    rows = [good(value=None, not_found=True, year_from=y) for y in (2022, 2023)]
    out = post(client, batch(w, rows)).json()
    assert out["status"] == "not_found" and out["rejected"] == []
    w["task"].refresh_from_db()
    assert w["task"].status == ResearchTask.NOT_FOUND


def test_a_not_found_row_beside_real_ones_is_skipped_not_rejected(client, w):
    out = post(client, batch(w, [good(), good(value=None, not_found=True, year_from=2024)])).json()
    assert out["landed"] == 1 and out["rejected"] == [] and out["not_found_rows"] == 1


def test_the_agents_first_real_batch_lands(client, w):
    """PM-136: what the agent really wrote on production, kept as a fixture."""
    import json
    from pathlib import Path
    Profession.objects.create(code="011", name_en="Commissioned Armed Forces Officers", origin="isco")
    real = json.loads((Path(__file__).parent / "fixtures" / "industry_real_batch_not_found.json").read_text("utf-8"))
    real["task"] = w["task"].pk
    out = post(client, real).json()
    assert out["status"] == "not_found" and out["rejected"] == []


def test_a_jump_between_years_lands_and_opens_a_review(client, w):
    """PM-137: sales managers went 31,500 -> 23,300 -> 15,700; a move over 30 percent a year is checked."""
    from industry.models import ReviewItem
    out = post(client, batch(w, [good(value=23300, year_from=2023, quote="23.3"),
                                 good(value=15700, year_from=2024, quote="15.7", locator="table 2.17")])).json()
    assert out["landed"] == 2 and out["jumps"] == 1
    item = ReviewItem.objects.get(kind="jump")
    assert item.finding.value == 15700 and "-33%" in item.note and item.status == "open"
    assert item.finding.status == Finding.ACCEPTED        # in use meanwhile


def test_a_small_move_or_a_share_is_not_a_jump(client, w):
    from industry.models import ReviewItem
    post(client, batch(w, [good(value=19800, year_from=2023), good(value=21000, year_from=2024, quote="21")]))
    MetricKind.objects.create(key="retirement_rate", name_he="פרישה", unit="share per year")
    post(client, batch(w, [good(metric="retirement_rate", unit="share per year", value=0.02, year_from=2023),
                           good(metric="retirement_rate", unit="share per year", value=0.05, year_from=2024)]))
    assert not ReviewItem.objects.filter(kind="jump").exists()


def test_old_findings_are_checked_for_jumps_once(client, w):
    from industry import landing
    from industry.models import ReviewItem
    post(client, batch(w, [good(value=23300, year_from=2023, quote="23.3"),
                           good(value=15700, year_from=2024, quote="15.7")]))
    ReviewItem.objects.all().delete()                     # as if they landed before the rule
    assert landing.flag_old_jumps() == 1 and landing.flag_old_jumps() == 0
