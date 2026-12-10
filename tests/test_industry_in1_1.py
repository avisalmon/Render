"""IN-1.1: token measurement on the PC, proven (spec 3.5).

The supervisor reads Claude Code's own session records and counts tokens.
These tests build small session files with known numbers and check every
rule the counting depends on.
"""
import json
import os
import time
from datetime import datetime, timedelta, timezone

import pytest

from industry.harvester import usage


def _line(msg_id, ts, cwd, inp=0, out=0, cc=0, cr=0, kind="assistant"):
    return json.dumps({
        "type": kind,
        "timestamp": ts,
        "cwd": cwd,
        "sessionId": "s1",
        "message": {
            "id": msg_id,
            "role": "assistant",
            "usage": {
                "input_tokens": inp,
                "output_tokens": out,
                "cache_creation_input_tokens": cc,
                "cache_read_input_tokens": cr,
            },
        },
    })


def _write(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # the records are dated 2026-12-10; the file must look written after
    # them whatever the clock of the machine running the test says
    later = datetime(2026, 12, 11, tzinfo=timezone.utc).timestamp()
    later = max(later, time.time())
    os.utime(path, (later, later))


HARVEST = r"C:\Projects\Render-harvest"
AVI = r"c:\Projects\Render"


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "projects"
    _write(r / "c--Projects-Render" / "a.jsonl", [
        # one message written as two lines (two content blocks): counted once
        _line("m1", "2026-12-10T08:10:00Z", AVI, inp=10, out=100, cc=1000, cr=5000),
        _line("m1", "2026-12-10T08:10:00Z", AVI, inp=10, out=100, cc=1000, cr=5000),
        _line("m2", "2026-12-10T08:40:00Z", AVI, inp=5, out=50),
        "this line is broken {",
        json.dumps({"type": "user", "timestamp": "2026-12-10T08:41:00Z", "message": {"role": "user", "content": "hi"}}),
    ])
    # a subagent's record, inside a session folder: counted too
    _write(r / "c--Projects-Render" / "sess" / "subagents" / "x.jsonl", [
        _line("m3", "2026-12-10T09:05:00Z", AVI, out=20),
    ])
    _write(r / "C--Projects-Render-harvest" / "h.jsonl", [
        _line("h1", "2026-12-09T22:30:00Z", HARVEST, inp=1, out=300, cc=2000, cr=10000),
    ])
    return r


def test_each_message_counted_once_and_broken_lines_skipped(root):
    recs = usage.read_records(root)
    ids = sorted(r.message_id for r in recs)
    assert ids == ["h1", "m1", "m2", "m3"]


def test_tokens_kept_by_component(root):
    m1 = next(r for r in usage.read_records(root) if r.message_id == "m1")
    assert (m1.input, m1.output, m1.cache_write, m1.cache_read) == (10, 100, 1000, 5000)


def test_weighted_cache_reads_count_a_tenth(root):
    m1 = next(r for r in usage.read_records(root) if r.message_id == "m1")
    # input + output + cache writes + a tenth of cache reads
    assert m1.weighted() == 10 + 100 + 1000 + 500


def test_harvester_split_by_working_folder(root):
    recs = usage.read_records(root)
    harvest = [r.message_id for r in recs if usage.is_harvester(r, [HARVEST])]
    assert harvest == ["h1"]


def test_harvester_folder_match_ignores_case_and_slashes():
    r = usage.Record("x", datetime(2026, 12, 10, tzinfo=timezone.utc), "c:/projects/render-harvest/sub", 0, 0, 0, 0)
    assert usage.is_harvester(r, [HARVEST])
    other = usage.Record("y", datetime(2026, 12, 10, tzinfo=timezone.utc), "c:/projects/render-harvester-not", 0, 0, 0, 0)
    assert not usage.is_harvester(other, [HARVEST])


def test_since_filter_by_time(root):
    since = datetime(2026, 12, 10, 8, 30, tzinfo=timezone.utc)
    ids = sorted(r.message_id for r in usage.read_records(root, since=since))
    assert ids == ["m2", "m3"]


def test_files_untouched_since_are_not_opened(root, tmp_path):
    old = root / "old" / "o.jsonl"
    _write(old, [_line("o1", "2026-12-10T08:50:00Z", AVI, out=7)])
    past = time.time() - 3 * 86400
    os.utime(old, (past, past))
    since = datetime.now(timezone.utc) - timedelta(days=1)
    # o1's own timestamp is not checked when the file is older than since
    assert "o1" not in [r.message_id for r in usage.read_records(root, since=since)]


def test_window_by_israel_clock():
    tz = usage.ISRAEL
    assert usage.window_of(datetime(2026, 12, 10, 23, 0, tzinfo=tz)) == "night"
    assert usage.window_of(datetime(2026, 12, 10, 3, 0, tzinfo=tz)) == "night"
    assert usage.window_of(datetime(2026, 12, 10, 8, 59, tzinfo=tz)) == "night"
    assert usage.window_of(datetime(2026, 12, 10, 9, 0, tzinfo=tz)) == "day"
    assert usage.window_of(datetime(2026, 12, 10, 22, 59, tzinfo=tz)) == "day"
    # a UTC time is judged by the Israeli clock: 21:30Z is 23:30 in winter
    assert usage.window_of(datetime(2026, 12, 10, 21, 30, tzinfo=timezone.utc)) == "night"


def test_hourly_buckets_split_harvester_and_all(root):
    recs = usage.read_records(root)
    rows = usage.hourly(recs, [HARVEST])
    by_hour = {r["hour"]: r for r in rows}
    # 08:00Z is 10:00 in Israel (winter); m1 + m2
    h = by_hour["2026-12-10T10:00+02:00"]
    assert h["all"] == (10 + 100 + 1000 + 500) + (5 + 50)
    assert h["harvester"] == 0
    assert h["window"] == "day"
    n = by_hour["2026-12-10T00:00+02:00"]
    assert n["harvester"] == n["all"] == 1 + 300 + 2000 + 1000
    assert n["window"] == "night"


def test_summary_per_window_and_week(root):
    recs = usage.read_records(root)
    now = datetime(2026, 12, 10, 12, 0, tzinfo=usage.ISRAEL)
    s = usage.summary(recs, [HARVEST], now=now)
    assert s["window"] == "day"
    # the current day window started at 09:00 today
    assert s["this_window"]["all"] == (10 + 100 + 1000 + 500) + (5 + 50) + 20
    assert s["this_window"]["harvester"] == 0
    assert s["last_7_days"]["harvester"] == 1 + 300 + 2000 + 1000


@pytest.mark.skipif(not usage.DEFAULT_ROOT.exists(), reason="no Claude Code records on this machine")
def test_real_records_on_this_pc_can_be_read():
    since = datetime.now(timezone.utc) - timedelta(days=2)
    recs = usage.read_records(usage.DEFAULT_ROOT, since=since)
    assert recs, "Claude Code wrote nothing readable in two days"
    assert all(r.weighted() >= 0 for r in recs)
    assert len({r.message_id for r in recs}) == len(recs)
