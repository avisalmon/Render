"""IN-1.23: the harvest agent can read a PDF that WebFetch saved as bytes."""
from __future__ import annotations

import pymupdf

from industry.harvester import pdftext, runner


def _pdf(tmp_path, pages):
    doc = pymupdf.open()
    for text in pages:
        doc.new_page().insert_text((72, 72), text)
    path = tmp_path / "release.pdf"
    doc.save(path)
    return path


def test_prints_every_page_and_a_range(tmp_path):
    path = _pdf(tmp_path, ["total 213,926", "kindergarten 18,092", "primary 80,807"])
    out = pdftext.text_of(path)
    assert "[release.pdf: 3 pages]" in out and "213,926" in out and "80,807" in out
    part = pdftext.text_of(path, "2-2")
    assert "18,092" in part and "213,926" not in part


def test_long_text_is_cut_with_the_next_range(tmp_path):
    path = _pdf(tmp_path, ["a" * 50, "b" * 50, "c" * 50])
    out = pdftext.text_of(path, max_chars=100)
    assert "[cut at page 2: ask again with a page range, for example 2-3]" in out


def test_refuses_anything_but_a_pdf(tmp_path, capsys):
    other = tmp_path / "notes.txt"
    other.write_text("x")
    assert pdftext.main([str(other)]) == 2
    assert pdftext.main([str(tmp_path / "missing.pdf")]) == 2


def test_agent_may_run_only_the_pdf_command(tmp_path):
    seen = {}

    def fake_run(cmd, folder, limit, prompt):
        seen["cmd"], seen["prompt"] = cmd, prompt
        return 0, "{}", ""

    runner.run_agent({"task": 1}, tmp_path, run=fake_run, claude="claude")
    allowed = seen["cmd"][seen["cmd"].index("--allowedTools") + 1]
    assert allowed.count("Bash(") == 1
    assert f"Bash({runner.pdf_command()}:*)" in allowed
    assert "pdftext.py" in runner.pdf_command() and " -I " in runner.pdf_command()
    assert runner.pdf_command() in seen["prompt"]


def test_a_landing_refreshes_the_node_cells_its_rows_name(db):
    """Task 162: the kindergarten row landed beside the asked stages, and its cell was not refreshed."""
    from django.core.management import call_command

    from industry import harvest
    from industry.models import Cell, EconomyNode, Wave
    call_command("industry_seed_catalogues")
    up = EconomyNode.objects.get(code="8510")
    EconomyNode.objects.create(code="8510-kg", name_he="גנים", depth=up.depth + 1, kind="sub_sector", parent=up)
    w = Wave.objects.get(order=100)
    w.status = Wave.RUNNING
    w.save()
    harvest.generate_cells(w)
    rows = [{"metric": "teachers_count", "subject": {"node": "8510-kg"}},
            {"metric": "teachers_count", "subject": {"node": "85"}},
            {"metric": "nope", "subject": {"node": "85"}}]
    named = {(c.metric.key, c.node.code) for c in harvest.cells_named(rows)}
    assert named == {("teachers_count", "8510-kg"), ("teachers_count", "85")}
    assert Cell.objects.filter(wave=w, metric__key="pupils", node__code="8510-kg").exists()   # not named, not taken
