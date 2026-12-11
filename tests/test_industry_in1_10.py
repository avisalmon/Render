"""IN-1.10: the harvest dashboard (spec 4.1) in the atlas style (design B).

What it shows is derived from the tracking models (waves, cells, tasks,
batches, findings, flags, runs) and the three the PC sends (heartbeat, usage
samples, snapshots). Admin only. The pause button and the budget settings
change the HarvestBudget rows the PC reads before every task."""
from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from industry import board, harvest
from industry.models import (
    EconomyNode,
    Finding,
    HarvestBudget,
    HarvestRun,
    Heartbeat,
    Member,
    MetricKind,
    Profession,
    ResearchBatch,
    ResearchTask,
    ReviewItem,
    Source,
    UsageSample,
    Wave,
    WaveSnapshot,
)

pytestmark = pytest.mark.django_db
IL = ZoneInfo("Asia/Jerusalem")


@pytest.fixture
def w(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    emp = MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    p2 = Profession.objects.create(code="2", name_he="בעלי מקצועות חופשיים", origin="isco")
    p21 = Profession.objects.create(code="21", parent=p2, origin="isco", name_he="מדע והנדסה")
    p3 = Profession.objects.create(code="3", name_he="טכנאים", origin="isco")
    p31 = Profession.objects.create(code="31", parent=p3, origin="isco", name_he="טכנאי מדע")
    wave = Wave.objects.create(name="גל 1", order=1, subject_kind="profession", subject_depth=1,
                               status=Wave.RUNNING, exit_share=0.8)
    wave.metrics.set([emp])
    harvest.generate_cells(wave)
    src = Source.objects.create(kind="official_statistics", title="LFS", tier="A")
    Finding.objects.create(metric=emp, profession=p21, value=1000, source=src, year_from=2023,
                           status=Finding.ACCEPTED)
    harvest.refresh()
    return dict(avi=avi, emp=emp, p2=p2, p3=p3, p21=p21, p31=p31, wave=wave, src=src)


def test_waves_show_cells_by_state_and_the_share_toward_exit(w):
    (row,) = board.waves()
    assert row["cells"] == 2
    assert row["counts"]["confirmed"] == 1 and row["counts"]["empty"] == 1
    assert row["filled_pct"] == 50 and row["exit_pct"] == 80


def test_wave_forecast_from_the_pace_of_its_snapshots(w):
    today = timezone.localdate()
    WaveSnapshot.objects.filter(wave=w["wave"]).delete()
    WaveSnapshot.objects.create(wave=w["wave"], date=today - timedelta(days=4), empty=2)
    WaveSnapshot.objects.create(wave=w["wave"], date=today, empty=1, confirmed=1)
    (row,) = board.waves()
    # one cell in 4 days; 0.6 cell still needed to reach 80 percent of 2
    assert row["days_left"] == 3
    assert [p["filled"] for p in row["line"]] == [0, 1]


def test_coverage_map_colours_each_top_branch_by_how_much_is_known(w):
    parcels = {p["code"]: p for p in board.coverage("profession")}
    assert parcels["2"]["known"] == 1.0 and parcels["3"]["known"] == 0.0
    assert parcels["2"]["cells"] == 1 and parcels["2"]["name"] == "בעלי מקצועות חופשיים"
    assert all(p["size"] > 0 for p in parcels.values())


def test_coverage_of_the_economy_tree_is_blank_land_until_a_wave_reaches_it(w):
    EconomyNode.objects.create(code="F", name_he="בנייה", origin="isic", kind="section")
    (parcel,) = board.coverage("node")
    assert parcel["cells"] == 0 and parcel["known"] == 0.0


def test_now_reads_the_heartbeat_and_calls_a_quiet_pc_silent(w):
    now = timezone.now()
    assert board.now_state(now)["state"] == "silent"  # never heard from
    hb = Heartbeat.objects.create(state="running", reason="task 4", window="night")
    s = board.now_state(timezone.now())
    assert s["state"] == "running" and s["reason"] == "task 4"
    Heartbeat.objects.filter(pk=hb.pk).update(at=now - timedelta(minutes=40))
    assert board.now_state(now)["state"] == "silent"


def test_paused_budget_wins_over_the_heartbeat(w):
    harvest.budgets()
    Heartbeat.objects.create(state="running", window="day")
    HarvestBudget.objects.update(paused=True)
    assert board.now_state(timezone.now())["state"] == "paused"


def test_window_is_israeli_time_and_says_what_is_left(w):
    harvest.budgets()
    at = timezone.datetime(2026, 12, 10, 22, 0, tzinfo=IL)  # one hour before the night opens
    win = board.window(at)
    assert win["name"] == "day" and win["minutes_left"] == 60
    win = board.window(timezone.datetime(2026, 12, 11, 2, 30, tzinfo=IL))
    assert win["name"] == "night" and win["minutes_left"] == 6 * 60 + 30


def test_tokens_by_hour_split_the_machine_from_everything_else(w):
    now = timezone.datetime(2026, 12, 10, 12, 30, tzinfo=IL)
    start = timezone.datetime(2026, 12, 10, 3, 0, tzinfo=IL)
    UsageSample.objects.create(start=start, end=start + timedelta(hours=1), window="night",
                               harvester=400_000, all_tokens=500_000)
    hours = board.tokens_by_hour(now)
    assert len(hours) == 24
    three = next(h for h in hours if h["h"] == 3)
    assert three["machine"] == 400_000 and three["other"] == 100_000


def test_tokens_of_the_week_and_the_machines_share(w):
    now = timezone.now()
    UsageSample.objects.create(start=now - timedelta(days=2), end=now - timedelta(days=2) + timedelta(hours=1),
                               window="night", harvester=200, all_tokens=1000)
    week = board.week(now)
    assert week["machine"] == 200 and week["all"] == 1000 and week["share_pct"] == 20
    assert week["limit_pct"] == 60


def test_pipeline_counts_each_station(w):
    t = ResearchTask.objects.create(question="q", status=ResearchTask.RUNNING, assigned_to=harvest.PC)
    ResearchTask.objects.create(question="q2")
    ResearchTask.objects.create(question="q3", assigned_to=harvest.PARKED)
    ResearchBatch.objects.create(task=t, status=ResearchBatch.FAILED)
    ResearchBatch.objects.create(task=t, status=ResearchBatch.LANDED, findings_count=7,
                                 landed_at=timezone.now(), second_reading_pass=0.9)
    ReviewItem.objects.create(kind="hole", subject="x")
    p = board.pipeline(timezone.now())
    assert p["open"] == 1 and p["running"] == 1 and p["parked"] == 1
    assert p["sent_back"] == 1 and p["landed_findings"] == 7 and p["review"] == 1


def test_quality_reports_judgement_share_and_tiers(w):
    Finding.objects.create(metric=w["emp"], profession=w["p31"], value=5, judgement=True, assumption="a guess",
                           status=Finding.ACCEPTED)
    q = board.quality()
    assert q["judgement_pct"] == 50
    assert q["tiers"] == {"A": 1}


def test_headline_says_how_much_is_mapped(w):
    assert "50%" in board.headline(board.waves())


# ---------------------------------------------------------------- the page

def test_page_is_admin_only(client, w):
    assert client.get("/industry/harvest/").status_code == 403  # the door
    u = User.objects.create_user("ex@example.com", "ex@example.com", "x")
    Member.objects.create(user=u, level=Member.DOMAIN_EXPERT)
    client.force_login(u)
    assert client.get("/industry/harvest/").status_code == 403


def test_page_draws_the_atlas(client, w):
    HarvestRun.objects.create(started=timezone.now(), window="night", landed=3, tokens_harvester=120_000,
                              stop_reason="done")
    client.force_login(w["avi"])
    r = client.get("/industry/harvest/")
    assert r.status_code == 200
    html = r.content.decode()
    for part in ['id="map"', 'id="dial"', 'id="route"', 'id="waves"', 'id="runs"', "IBM Plex Sans Hebrew",
                 "גל 1", 'id="board-data"']:
        assert part in html, part
    assert "120" in html  # the run's tokens, in thousands


def test_pause_and_resume_from_the_board(client, w):
    client.force_login(w["avi"])
    harvest.budgets()
    r = client.post("/industry/harvest/pause/", {"paused": "1"})
    assert r.status_code == 302
    assert all(HarvestBudget.objects.values_list("paused", flat=True))
    client.post("/industry/harvest/pause/", {"paused": "0"})
    assert not any(HarvestBudget.objects.values_list("paused", flat=True))


def test_budget_settings_change_from_the_board_and_are_checked(client, w):
    client.force_login(w["avi"])
    harvest.budgets()
    night = HarvestBudget.objects.get(window="night")
    r = client.post("/industry/harvest/budget/", {"window": "night", "cap_per_hour": "900000",
                                                  "cap_per_window": "7000000", "agents_at_once": "3",
                                                  "weekly_share": "40", "quiet_minutes": "0"})
    assert r.status_code == 302
    night.refresh_from_db()
    assert (night.cap_per_hour, night.cap_per_window, night.agents_at_once) == (900_000, 7_000_000, 3)
    assert night.weekly_share == pytest.approx(0.40)
    r = client.post("/industry/harvest/budget/", {"window": "night", "cap_per_hour": "-5",
                                                  "cap_per_window": "1", "agents_at_once": "1",
                                                  "weekly_share": "30", "quiet_minutes": "0"})
    assert r.status_code == 400
    night.refresh_from_db()
    assert night.cap_per_hour == 900_000


def test_branch_page_lists_the_cells_under_a_parcel(client, w):
    client.force_login(w["avi"])
    r = client.get("/industry/harvest/branch/profession/2/")
    assert r.status_code == 200
    html = r.content.decode()
    assert "מדע והנדסה" in html and "confirmed" in html or "מאושר" in html
    assert client.get("/industry/harvest/branch/profession/99/").status_code == 404


def test_home_leads_the_admin_to_the_board(client, w):
    client.force_login(w["avi"])
    assert "/industry/harvest/" in client.get("/industry/").content.decode()
