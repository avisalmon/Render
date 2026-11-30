"""B.6.5: the picture is where the words are.

Avi's second real session (2026-11-29) applied four figures and said "I
don't see it": the figures were in the PDFs only, and the page the card
links to shows words. Now a figure is a picture on the challenge page, in
the editor, and in the chat's proposal itself; the grid draws bits as
black and white squares with a note per row and column; and the agent's
window reads the challenge, not only the conversation."""

import json
import sys
from pathlib import Path

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from breakout import access, ai
from breakout.models import Experience, Figure, Idea, Station
from breakout.sheets import figures as F
from breakout.sheets import toolkit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import breakout_chat  # noqa: E402

PASSWORD = "pw-breakout-tests"
TOKEN = "window-token-for-tests"
PNG = b"\x89PNG\r\n\x1a\n"

BITS = {"rows": [["1", "0", "1", "0"], ["0", "1", "1", "0"], ["1", "1", "0", "0"], ["0", "0", "0", "0"]],
        "fill_ones": True, "split_col": 3, "split_row": 3, "marks": [[1, 4]],
        "row_notes": ["זוגי", "זוגי", "זוגי", "זוגי"], "col_notes": ["זוגי", "זוגי", "זוגי", "✓"],
        "caption": "סיבית הבדיקה משלימה כל שורה למספר זוגי של ריבועים שחורים"}


@pytest.fixture(autouse=True)
def _no_outside(settings, tmp_path):
    settings.IMAGE_MODERATION_ENABLED = False
    settings.BREAKOUT_PRIVATE_DIR = tmp_path / "breakout_private"
    settings.BREAKOUT_AGENT_TOKEN = TOKEN


def _teacher(username, creator=False):
    user = User.objects.create_user(username, f"{username}@example.com", PASSWORD, first_name=username)
    p = access.profile_for(user)
    p.is_teacher, p.is_creator = True, creator
    p.save()
    return user


@pytest.fixture
def seeded(db):
    User.objects.create_superuser("avi", "avi@example.com", PASSWORD, first_name="אבי")
    call_command("seed_breakout", verbosity=0)


@pytest.fixture
def maya(seeded):
    return _teacher("maya", creator=True)


def _as(user):
    c = Client()
    c.force_login(user)
    return c


def _own(user, status=Experience.DRAFT):
    exp = Experience.objects.create(author=user, title="ההודעה שהשתבשה", slug="garbled", status=status)
    s = Station.objects.create(experience=exp, order=1, name="זוגיות", solution="5", contribution="5", puzzle_text="השלימו.")
    return exp, s


# ------------------------------------------------------------------ bits


def test_the_grid_draws_bits_as_black_and_white_squares_with_notes():
    params, errors = F.clean("f_grid", BITS)
    assert not errors and params["fill_ones"] and params["row_notes"] == ["זוגי"] * 4
    typed, _e = F.clean("f_grid", {"rows": "1 0 | 1\n0 1 | 1", "fill_ones": "on", "row_notes": "זוגי\nזוגי"})
    assert typed["fill_ones"] is True
    assert F.clean("f_grid", {"rows": [["1", "0"]], "row_notes": ["a", "b"]})[1]  # a note per row, or none
    assert F.clean("f_grid", {"rows": [["1", "0"]], "col_notes": ["a"]})[1]
    fig = F.get("f_grid", params, 2)
    assert fig.fits() and fig.height() > 4 * 9.5 + 6  # the notes row adds height
    texts = fig.texts()
    assert "1" not in texts and "0" not in texts  # squares, not digits
    assert texts.count("זוגי") == 7 and "✓" in texts
    assert "ריבועים שחורים ולבנים" in F.Grid.describe(params)
    assert "fill_ones" in F.catalogue_for_prompt() and "black square" in F.catalogue_for_prompt()
    assert "black and white squares are f_grid" in ai.EDIT_SYSTEM


def test_a_figure_renders_to_a_picture_that_is_the_print():
    fig = F.get("f_grid", F.clean("f_grid", BITS)[0], 2)
    png = F.render_png(fig)
    assert png.startswith(PNG) and len(png) > 3000
    small = F.render_png(F.get("f_chain", F.clean("f_chain", {"items": ["א", "ב"]})[0], 1))
    assert small.startswith(PNG)
    assert toolkit.unprintable("✓") == []  # the note's mark prints


# ------------------------------------------------------------- pictures


def test_the_challenge_page_shows_the_figure_as_a_picture_to_whoever_may_see_it(maya):
    exp, s = _own(maya, status=Experience.PUBLISHED)
    row = Figure.objects.create(station=s, key="f_grid", params=F.clean("f_grid", BITS)[0])
    c = _as(maya)
    html = c.get(f"/breakout/x/{exp.slug}/").content.decode()
    assert f'<img class="br-figure" src="/breakout/figures/{row.pk}.png?v={row.stamp}"' in html
    r = c.get(f"/breakout/figures/{row.pk}.png")
    assert r.status_code == 200 and r["Content-Type"] == "image/png" and r.content.startswith(PNG)
    assert "private" in r["Cache-Control"]
    other = _as(_teacher("dana"))
    assert other.get(f"/breakout/figures/{row.pk}.png").status_code == 200  # published: any teacher
    exp.status = Experience.DRAFT
    exp.save()
    assert other.get(f"/breakout/figures/{row.pk}.png").status_code == 404  # a draft: the author's alone
    assert Client().get(f"/breakout/figures/{row.pk}.png").status_code in (302, 403, 404)
    stamp = row.stamp
    row.params = F.clean("f_grid", {"rows": [["1"]]})[0]
    assert row.stamp != stamp  # the picture's URL changes with the content


def test_the_editor_shows_the_picture_on_the_station_and_the_figure_pages(maya):
    exp, s = _own(maya)
    row = Figure.objects.create(station=s, key="f_strip", params=F.clean("f_strip", {"shift": 3, "marks": "א"})[0])
    c = _as(maya)
    assert f'br-figure--thumb" src="/breakout/figures/{row.pk}.png' in c.get(f"/breakout/x/{exp.slug}/edit/stations/{s.pk}/").content.decode()
    page = c.get(f"/breakout/x/{exp.slug}/edit/stations/{s.pk}/figures/{row.pk}/").content.decode()
    assert 'id="br-figure-img"' in page and 'name="fill_ones"' not in page  # the strip has no bits switch
    new = c.get(f"/breakout/x/{exp.slug}/edit/stations/{s.pk}/figures/new/?key=f_grid").content.decode()
    assert 'name="fill_ones"' in new and 'name="row_notes"' in new
    c.post(f"/breakout/x/{exp.slug}/edit/stations/{s.pk}/figures/new/?key=f_grid",
           {"key": "f_grid", "rows": "1 0 | 1\n0 1 | 1", "fill_ones": "on", "col_notes": "זוגי\nזוגי\n✓", "caption": ""})
    grid = s.figures.get(key="f_grid")
    assert grid.params["fill_ones"] is True and grid.params["col_notes"] == ["זוגי", "זוגי", "✓"]


def test_the_chat_shows_a_proposed_figure_as_a_picture_before_and_after_the_click(maya, monkeypatch):
    c = _as(maya)
    r = c.post("/breakout/ideas/new/")
    idea = Idea.objects.get(pk=int(r["Location"].rstrip("/").rsplit("/", 1)[1]))
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "מסע בזמן"})
    c.post(f"/breakout/ideas/{idea.pk}/build/")
    idea.refresh_from_db()
    proposal = {"message": "הנה", "changes": [
        {"target": "station", "station": 1, "field": "name", "value": "זוגיות"},
        {"target": "figures", "station": 2, "value": [{"key": "f_grid", **BITS}, {"key": "f_chain", "items": ["א", "ב"]}]},
    ]}
    monkeypatch.setattr(ai, "_call", lambda *a: (json.dumps(proposal, ensure_ascii=False), {"in": 0, "cached": 0, "out": 0}))
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "משבצות שחורות ולבנות"})
    msg = idea.messages.filter(role="ai").last()
    html = c.get(f"/breakout/ideas/{idea.pk}/").content.decode()
    first, second = f"/breakout/ideas/{idea.pk}/figures/{msg.pk}/1/0.png", f"/breakout/ideas/{idea.pk}/figures/{msg.pk}/1/1.png"
    assert first in html and second in html
    r = c.get(first)
    assert r.status_code == 200 and r["Content-Type"] == "image/png" and r.content.startswith(PNG)
    assert c.get(f"/breakout/ideas/{idea.pk}/figures/{msg.pk}/0/0.png").status_code == 404  # not a figures change
    assert c.get(f"/breakout/ideas/{idea.pk}/figures/{msg.pk}/1/7.png").status_code == 404
    assert _as(_teacher("dana", creator=True)).get(first).status_code == 404
    c.post(f"/breakout/ideas/{idea.pk}/changes/{msg.pk}/", {"action": "apply"})
    html = c.get(f"/breakout/ideas/{idea.pk}/").content.decode()
    assert first in html and "בדפי ההדפסה" in html  # still shown after the click, with where to look
    assert idea.experience.stations.all()[1].figures.get(key="f_grid").params["fill_ones"] is True


# --------------------------------------------------------------- window


def test_the_window_reads_the_challenge_too_and_still_writes_nothing(maya):
    avi = User.objects.get(username="avi")
    p = access.profile_for(avi)
    p.is_teacher, p.is_creator = True, True
    p.save()
    exp, s = _own(maya, status=Experience.PUBLISHED)
    Figure.objects.create(station=s, key="f_grid", params=F.clean("f_grid", BITS)[0])
    c = Client()
    bearer = {"HTTP_AUTHORIZATION": f"Bearer {TOKEN}"}
    exps = c.get("/breakout/api/experiences/", **bearer)
    assert exps.status_code == 200
    rows = exps.json()["results"] if isinstance(exps.json(), dict) else exps.json()
    assert any(e["slug"] == exp.slug for e in rows)
    stations = c.get("/breakout/api/stations/", **bearer).json()
    stations = stations["results"] if isinstance(stations, dict) else stations
    figs = c.get("/breakout/api/figures/", **bearer).json()
    figs = figs["results"] if isinstance(figs, dict) else figs
    text = breakout_chat.challenge_text(next(e for e in rows if e["slug"] == exp.slug), stations, figs)
    assert "## תחנה 1: זוגיות · פתרון: 5" in text and "[תרשים] f_grid" in text and "fill_ones" in text
    r = c.post("/breakout/api/stations/", json.dumps({"experience": exp.pk, "order": 2, "name": "x"}), content_type="application/json", **bearer)
    assert r.status_code == 403 and exp.stations.count() == 1
    r = c.patch(f"/breakout/api/experiences/{exp.slug}/", json.dumps({"title": "y"}), content_type="application/json", **bearer)
    assert r.status_code == 403
