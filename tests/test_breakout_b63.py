"""B.6.3: the chat does what it says, or says what it cannot.

- Arrows, box lines and marks print (a symbols font fills what Heebo lacks);
  what no font has is named, in the build's findings and the editor's checklist.
- The figure library: drawings that explain, filled with content, drawn under
  a station's puzzle; cleaned on every door (editor, API, build, chat), never
  giving the station's answer away.
- The chat knows its limits and its own last proposal; proposals read short
  with the full text behind a tap; an applied one says where to look.
"""

import io
import json

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from breakout import access, ai, kit
from breakout.edit_views import checklist
from breakout.models import Experience, Figure, Idea, Station
from breakout.sheets import figures as F
from breakout.sheets import toolkit

PASSWORD = "pw-breakout-tests"
UNPRINTABLE = "漢"  # a CJK character: in neither print font


@pytest.fixture(autouse=True)
def _no_outside(settings, tmp_path):
    settings.IMAGE_MODERATION_ENABLED = False
    settings.BREAKOUT_PRIVATE_DIR = tmp_path / "breakout_private"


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


def _built(c):
    r = c.post("/breakout/ideas/new/")
    idea = Idea.objects.get(pk=int(r["Location"].rstrip("/").rsplit("/", 1)[1]))
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "מסע בזמן"})
    c.post(f"/breakout/ideas/{idea.pk}/build/")
    idea.refresh_from_db()
    return idea


def _own(user, **station):
    exp = Experience.objects.create(author=user, title="הודעה שהשתבשה", slug="garbled", status=Experience.DRAFT)
    s = Station.objects.create(experience=exp, order=1, name="זוגיות", contribution="5", solution=station.pop("solution", "5"),
                               puzzle_text=station.pop("puzzle_text", "השלימו את סיביות הבדיקה."), **station)
    return exp, s


GRID = {"rows": [["1", "0", "1", "1"], ["1", "1", "1", "1"], ["0", "1", "0", "1"], ["0", "0", "0", "1"]],
        "split_col": 3, "split_row": 3, "marks": [[1, 4], [2, 4]], "col_labels": ["1", "2", "3", "בדיקה"],
        "caption": "סיביות הבדיקה מסומנות"}
CHAIN = {"items": ["א גלויה", "הזזה קדימה", "ד מוצפנת"], "arrows": ["3 צעדים", ""], "caption": "הצפנה"}
STRIP = {"shift": 3, "marks": "אב", "caption": "המפתח הוא 3"}


# ------------------------------------------------------------------ fonts


def test_arrows_and_box_lines_print_through_the_symbols_font_and_the_rest_is_named(db):
    assert [f for f, _s in toolkit.runs("א ← ב")] == ["Heebo", "Symbols", "Heebo"]
    assert toolkit.string_width("←", 10) > 0 and toolkit.string_width("──>", 10) > toolkit.string_width("─", 10)
    assert toolkit.unprintable(f"שלום {UNPRINTABLE} ← {UNPRINTABLE}") == [UNPRINTABLE]
    assert toolkit.runs(UNPRINTABLE) == []
    from reportlab.pdfgen import canvas as pdf_canvas

    buffer = io.BytesIO()
    c = pdf_canvas.Canvas(buffer)
    toolkit.Pen(c).text(100, 20, "[א] ──> [ד]", 10)
    c.showPage()
    c.save()
    assert b"DejaVuSans" in buffer.getvalue()


def test_the_symbols_font_gets_in_even_when_another_app_registered_heebo_first(db):
    """The font registry is one per process; exo and academia360 register
    "Heebo" themselves. The train's full run had them first, and the
    symbols font was never registered (T1128-190926)."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    pdfmetrics._fonts.pop("Symbols", None)
    toolkit._COVERAGE.clear()
    if "Heebo" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Heebo", str(toolkit.FONT_REGULAR)))
    assert "Symbols" not in pdfmetrics.getRegisteredFontNames()
    assert [f for f, _s in toolkit.runs("א ← ב")] == ["Heebo", "Symbols", "Heebo"]
    assert "Symbols" in pdfmetrics.getRegisteredFontNames()


def test_a_station_text_made_of_arrows_prints_them_and_the_checklist_names_what_cannot_print(maya):
    exp, s = _own(maya, puzzle_text="[א גלויה] ── 3 צעדים קדימה ──> [ד מוצפנת]\n│ 1 │ 0 │")
    pdf = kit.compose(exp, 1).pdf()
    assert b"DejaVuSans" in pdf
    assert not any("ההדפסה לא יכולה" in i["text"] for i in checklist(exp)[0])
    s.puzzle_text += f"\nסימן: {UNPRINTABLE}"
    s.save()
    items = checklist(exp)[0]
    assert any("ההדפסה לא יכולה להציג" in i["text"] and UNPRINTABLE in i["text"] and not i["ok"] and not i["blocking"] for i in items)


# ---------------------------------------------------------------- figures


@pytest.mark.parametrize("key, raw", [
    ("f_grid", {"rows": [["1"]] * 9}),
    ("f_grid", {"rows": [["1", "0"], ["1"]]}),
    ("f_grid", {"rows": [["1", "0"]], "marks": [[2, 1]]}),
    ("f_grid", {"rows": [["1", "0"]], "split_col": 2}),
    ("f_grid", {"rows": [["1", "0"]], "col_labels": ["a"]}),
    ("f_chain", {"items": ["לבד"]}),
    ("f_chain", {"items": list("אבגדהוז")}),
    ("f_strip", {"shift": 0}),
    ("f_strip", {"shift": 22}),
])
def test_a_figure_refuses_content_it_cannot_draw_right(key, raw):
    _params, errors = F.clean(key, raw)
    assert errors
    assert F.clean("f_nothing", {})[1]


def test_a_figure_cleans_the_editor_text_the_same_as_the_models_json():
    typed, errors = F.clean("f_grid", {"rows": "1 0 1 | 1\n1 1 1 | 1\n0 1 0 | 1\n- 0 0 | 1", "marks": "1,4\n2,4",
                                       "split_row": "3", "col_labels": "1\n2\n3\nבדיקה", "caption": "x"})
    assert not errors
    assert typed["split_col"] == 3 and typed["split_row"] == 3 and typed["marks"] == [[1, 4], [2, 4]]
    assert typed["rows"][3] == ["", "0", "0", "1"] and typed["col_labels"] == ["1", "2", "3", "בדיקה"]
    given, _e = F.clean("f_grid", GRID)
    assert given["rows"] == GRID["rows"] and given["marks"] == GRID["marks"]
    chain, _e = F.clean("f_chain", {"items": "א\nב\nג", "arrows": "קדימה"})
    assert chain["arrows"] == ["קדימה", ""]
    strip, _e = F.clean("f_strip", {"shift": "3", "marks": "אךא12"})
    assert strip["marks"] == "אכ"


@pytest.mark.parametrize("key, params, station", [("f_grid", GRID, 1), ("f_chain", CHAIN, 2), ("f_strip", STRIP, 3),
                                                  ("f_grid", {"rows": [["אב"] * 8] * 8, "row_labels": ["שורה"] * 8}, 4),
                                                  ("f_chain", {"items": ["מילה ארוכה מאוד שנשברת"] * 6}, 5)])
def test_every_figure_fits_its_rectangle_declares_its_height_and_renders(key, params, station):
    params, errors = F.clean(key, params)
    assert not errors
    fig = F.get(key, params, station)
    assert fig.fits() and fig.height() > 0
    pdf = F.render_pdf(fig)
    assert pdf.startswith(b"%PDF")
    if params.get("caption"):
        assert params["caption"] in fig.texts()


def test_the_grid_puts_column_one_at_the_right_and_the_strip_shifts_the_alphabet():
    grid = F.get("f_grid", F.clean("f_grid", {"rows": [["ימין", "שמאל"]]})[0])
    pen = toolkit.Pen()
    grid.draw(pen, 170, 0, 170)
    assert pen.texts == ["ימין", "שמאל"]  # column 1 first, drawn at the right edge
    strip = F.get("f_strip", F.clean("f_strip", {"shift": 3})[0])
    texts = strip.texts()
    assert texts[2:4] == ["א", "ד"] and texts[-2:] == ["ת", "ג"]  # plain above its cipher, ת wraps to ג


# ----------------------------------------------------------------- editor


def test_a_creator_adds_sees_edits_and_removes_a_figure_on_a_station(maya):
    exp, s = _own(maya)
    c = _as(maya)
    page = c.get(f"/breakout/x/{exp.slug}/edit/stations/{s.pk}/").content.decode()
    assert 'id="br-figure-f_grid"' in page and 'id="br-figure-f_chain"' in page and 'id="br-figure-f_strip"' in page
    new = f"/breakout/x/{exp.slug}/edit/stations/{s.pk}/figures/new/?key=f_grid"
    assert c.get(new).status_code == 200
    assert c.get(f"/breakout/x/{exp.slug}/edit/stations/{s.pk}/figures/new/?key=f_nope").status_code == 404
    bad = c.post(new, {"key": "f_grid", "rows": "1 0\n1", "caption": ""})
    assert bad.status_code == 200 and "בכל שורה אותו מספר תאים" in bad.content.decode() and not s.figures.exists()
    r = c.post(new, {"key": "f_grid", "rows": "1 0 1 | 1\n1 1 1 | 1\n0 1 0 | 1\n0 0 0 | 1", "marks": "1,4\n2,4",
                     "split_row": "3", "caption": "סיביות הבדיקה"})
    assert r.status_code == 302
    row = s.figures.get()
    assert row.key == "f_grid" and row.params["split_col"] == 3 and row.params["marks"] == [[1, 4], [2, 4]]
    page = c.get(f"/breakout/x/{exp.slug}/edit/stations/{s.pk}/").content.decode()
    assert "רשת 4×4" in page and "2 תאים מסומנים" in page
    edit = f"/breakout/x/{exp.slug}/edit/stations/{s.pk}/figures/{row.pk}/"
    html = c.get(edit).content.decode()
    assert 'id="br-figure-pdf"' in html and "1 0 1 | 1" in html and "1,4" in html  # the form shows what was typed
    pdf = c.get(f"{edit}pdf/")
    assert pdf.status_code == 200 and pdf["Content-Type"] == "application/pdf"
    c.post(edit, {"key": "f_grid", "rows": "1 0 | 1", "caption": "קטן"})
    row.refresh_from_db()
    assert row.params["rows"] == [["1", "0", "1"]] and row.params["split_col"] == 2
    # Not the author: no door.
    other = _as(_teacher("dana", creator=True))
    assert other.get(edit).status_code == 404 and other.get(f"{edit}pdf/").status_code == 404
    c.post(edit, {"action": "delete"})
    assert not s.figures.exists()


def test_the_kit_draws_a_stations_figures_under_its_puzzle_on_every_print(maya):
    exp, s = _own(maya)
    Figure.objects.create(station=s, key="f_grid", params=F.clean("f_grid", GRID)[0], order=1)
    Figure.objects.create(station=s, key="f_chain", params=F.clean("f_chain", CHAIN)[0], order=2)
    k = kit.compose(exp, 2)
    for key in (kit.PLAYERS, kit.TEACHER):
        blocks = k.part(key).blocks
        kinds = [b.kind for b in blocks]
        assert kinds.count("figure") == (4 if key == kit.PLAYERS else 2)  # per group in the players' stacks
        i = kinds.index("figure")
        assert blocks[i - 1].kind in ("kidsmono", "mono") and blocks[i + 1].kind == "figure"  # right under the puzzle
        assert "סיביות הבדיקה מסומנות" in k.part(key).text() and "הצפנה" in k.part(key).text()
    plain = kit.compose_set(exp, kit.PLAIN)
    assert [b.kind for b in plain.part(kit.PLAIN).blocks].count("figure") == 2
    assert k.pdf().startswith(b"%PDF") and plain.pdf().startswith(b"%PDF")


def test_a_figure_that_spells_the_solution_is_flagged_in_the_checklist(maya):
    exp, s = _own(maya, solution="טלסקופ")
    Figure.objects.create(station=s, key="f_chain", params=F.clean("f_chain", {"items": ["עדשה", "טלסקופ"]})[0])
    assert any("מסגיר את הפתרון" in i["text"] and "זוגיות" in i["text"] for i in checklist(exp)[0])
    s.figures.all().delete()
    assert not any("מסגיר" in i["text"] for i in checklist(exp)[0])


# -------------------------------------------------------------------- API


def test_the_api_writes_a_figure_only_through_its_clean(maya):
    exp, s = _own(maya)
    c = _as(maya)
    r = c.post("/breakout/api/figures/", json.dumps({"station": s.pk, "key": "f_nope", "params": {}}), content_type="application/json")
    assert r.status_code == 400 and "key" in r.json()
    r = c.post("/breakout/api/figures/", json.dumps({"station": s.pk, "key": "f_strip", "params": {"shift": 40}}), content_type="application/json")
    assert r.status_code == 400 and "params" in r.json()
    r = c.post("/breakout/api/figures/", json.dumps({"station": s.pk, "key": "f_grid",
                                                      "params": {"rows": "1 0 | 1\n0 1 | 1", "caption": "דרך ה-API"}}), content_type="application/json")
    assert r.status_code == 201, r.content
    pk = r.json()["id"]
    assert r.json()["params"]["split_col"] == 2 and r.json()["params"]["rows"] == [["1", "0", "1"], ["0", "1", "1"]]
    r = c.patch(f"/breakout/api/figures/{pk}/", json.dumps({"params": {"rows": [["1"]], "caption": "שונה"}}), content_type="application/json")
    assert r.status_code == 200 and Figure.objects.get(pk=pk).params["caption"] == "שונה"
    other = _as(_teacher("dana", creator=True))
    assert other.patch(f"/breakout/api/figures/{pk}/", json.dumps({"params": {"rows": [["0"]]}}), content_type="application/json").status_code in (403, 404)
    assert other.post("/breakout/api/figures/", json.dumps({"station": s.pk, "key": "f_strip", "params": {"shift": 1}}), content_type="application/json").status_code == 403


# --------------------------------------------------------------------- AI


def _build_answer(**over):
    data = json.loads(ai._stub(ai.IdeaMessage.BUILD, [{"role": "user", "content": [{"type": "input_text", "text": "x"}]}]))
    data["stations"][0]["figures"] = [{"key": "f_grid", **GRID}, {"key": "f_chain", "items": ["ארבע", "4"], "caption": "הפתרון"}]
    data["stations"][1]["figures"] = [{"key": "f_nothing"}, {"key": "f_strip", "shift": 99}]
    data["stations"][2]["puzzle_text"] = f"החידה: {UNPRINTABLE} מה הספרה?"
    data.update(over)
    return json.dumps(data, ensure_ascii=False)


def test_the_build_keeps_clean_figures_sends_back_the_rest_and_names_what_cannot_print(maya, monkeypatch):
    c = _as(maya)
    r = c.post("/breakout/ideas/new/")
    idea = Idea.objects.get(pk=int(r["Location"].rstrip("/").rsplit("/", 1)[1]))
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "שלוש תחנות"})
    calls = []

    def fake(kind, model, items):
        calls.append(items)
        return _build_answer(), {"in": 0, "cached": 0, "out": 0}

    monkeypatch.setattr(ai, "_call", fake)
    c.post(f"/breakout/ideas/{idea.pk}/build/")
    system = calls[0][0]["content"]
    assert "f_grid" in system and "f_strip" in system and "never shows the station's answer" in system
    assert "no arrows, box-drawing characters" in system
    sent_back = calls[1][-1]["content"][0]["text"]
    assert "Station 1's figure (f_chain) shows the solution '4'" not in sent_back  # a one-character answer is not a leak
    assert "Station 2's figure (f_nothing)" in sent_back and "Station 2's figure (f_strip)" in sent_back
    assert f"Station 3's text has characters the print cannot show: {UNPRINTABLE}" in sent_back
    idea.refresh_from_db()
    stations = list(idea.experience.stations.all())
    assert [f.key for f in stations[0].figures.all()] == ["f_grid", "f_chain"]
    assert not stations[1].figures.exists()
    text = idea.messages.get(kind="build", role="ai").text
    assert "תרשים מצויר לא היה תקין" in text and "היו תווים שההדפסה לא מציגה" in text


def test_a_build_figure_that_spells_a_longer_solution_is_left_out(maya, monkeypatch):
    idea = Idea.objects.create(author=maya, theme="x", stations_plan="a\nb\nc", station_count=3)
    data = json.loads(_build_answer())
    data["stations"][0]["solution"] = "ארבע"
    data["stations"][0]["figures"] = [{"key": "f_chain", "items": ["התשובה", "ארבע"]}, {"key": "f_strip", "shift": 2}]
    monkeypatch.setattr(ai, "_call", lambda *a: (json.dumps(data, ensure_ascii=False), {"in": 0, "cached": 0, "out": 0}))
    _as(maya).post(f"/breakout/ideas/{idea.pk}/build/")
    idea.refresh_from_db()
    assert [f.key for f in idea.experience.stations.first().figures.all()] == ["f_strip"]


def test_the_stub_build_draws_a_figure_so_dev_shows_one(maya):
    idea = _built(_as(maya))
    first = idea.experience.stations.first()
    assert first.figures.get().key == "f_chain"
    assert "כך הודעה הופכת לצופן" in kit.compose(idea.experience, 1).player_text()


def test_the_chat_knows_its_limits_its_last_proposal_and_proposes_figures_whole(maya, monkeypatch):
    c = _as(maya)
    idea = _built(c)
    exp = idea.experience
    s1 = exp.stations.first()
    seen = []
    proposal = {"message": "הנה", "changes": [
        {"target": "figures", "station": 1, "value": [{"key": "f_grid", **GRID}, {"key": "f_nothing"}]},
        {"target": "figures", "station": 2, "value": [{"key": "f_chain", "items": ["שתיים", "2"]}]},  # "2" is one char: allowed
        {"target": "figures", "station": 3, "value": [{"key": "f_strip", "shift": 50}]},  # nothing clean: dropped
        {"target": "station", "station": 1, "field": "puzzle_text", "value": s1.puzzle_text + "\nשורה חדשה עם הסבר.\nועוד אחת."},
    ]}

    def fake(kind, model, items):
        seen.append(items)
        return json.dumps(proposal, ensure_ascii=False), {"in": 0, "cached": 0, "out": 0}

    monkeypatch.setattr(ai, "_call", fake)
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "תרשים של זוגיות בתחנה 1"})
    system = seen[0][0]["content"]
    assert "Never hand over a substitute" in system and "do not guess" in system and "f_grid" in system
    assert '"figures": [{"key": "f_chain"' in system  # the stub's figure is in the current challenge
    assert "Your last proposal: none yet." in system
    msg = idea.messages.filter(role="ai").last()
    labels = [ch["label"] for ch in msg.changes]
    assert labels == ["תחנה 1: תרשימים מצוירים", "תחנה 2: תרשימים מצוירים", "תחנה 1: החידה"]
    assert msg.changes[0]["value"] == [{"key": "f_grid", **F.clean("f_grid", GRID)[0]}]
    assert msg.changes[0]["shown"].startswith("רשת משבצות: רשת 4×4")
    assert msg.changes[2]["summary"].startswith("2 שורות חדשות · שורה חדשה עם הסבר.")
    html = c.get(f"/breakout/ideas/{idea.pk}/").content.decode()
    assert '<details class="br-change">' in html and "הטקסט המלא" in html and "2 שורות חדשות" in html
    assert "בדפי ההדפסה" not in html  # not applied yet
    c.post(f"/breakout/ideas/{idea.pk}/changes/{msg.pk}/", {"action": "apply"})
    assert [f.key for f in s1.figures.all()] == ["f_grid"]  # the stub's chain replaced, whole
    assert exp.stations.all()[1].figures.get().key == "f_chain"
    html = c.get(f"/breakout/ideas/{idea.pk}/").content.decode()
    assert "בדפי ההדפסה" in html and f"/breakout/x/{exp.slug}/prep/" in html
    # The next turn: the model is told what happened to its proposal.
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "אני לא רואה את השינוי"})
    system = seen[1][0]["content"]
    assert "Your last proposal: APPLIED by the teacher" in system and "תחנה 1: תרשימים מצוירים" in system
    # Removing: [] on a station that has figures is a proposal; on one without, nothing.
    proposal["changes"] = [{"target": "figures", "station": 1, "value": []}, {"target": "figures", "station": 3, "value": []}]
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "בלי התרשים"})
    msg = idea.messages.filter(role="ai").last()
    assert [ch["shown"] for ch in msg.changes] == ["להסיר את התרשימים"]
    c.post(f"/breakout/ideas/{idea.pk}/changes/{msg.pk}/", {"action": "apply"})
    assert not s1.figures.exists()


def test_the_chat_asks_once_and_the_stub_proposes_a_figure_when_asked_for_a_drawing(maya):
    assert "Ask a question once" in ai.CHAT_SYSTEM
    c = _as(maya)
    idea = _built(c)
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "אפשר תרשים?"})
    msg = idea.messages.filter(role="ai").last()
    assert msg.changes[0]["target"] == "figures" and msg.changes_state == "pending"
