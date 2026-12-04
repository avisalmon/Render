"""B.6.7 (Avi, 2026-12-03): the assistant sees the pages and reviews them.

Avi's real conversation (27 turns, read through the agent's window) and
the pages it produced, rendered from production data, showed four things
the assistant could not see from the fields: station names that printed
"תחנה 1: תחנה 1:", diagrams drawn with arrows and brackets that the
right-to-left print mangles, the group's working grid written as sentences,
and figures a page away from the words they explain. Asked to review the
products, it found none of them and proposed nothing. Now the pages go to
the model as pictures, the app states these facts, a review request must
end with a proposal, a figure prints where an anchor line puts it, and an
answer's time is recorded."""

import json
import sys
from pathlib import Path

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from breakout import access, ai, kit, lint
from breakout import text as text_tools
from breakout.models import Experience, Figure, Idea, IdeaMessage, Station
from breakout.sheets import figures as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import breakout_chat  # noqa: E402

PASSWORD = "pw-breakout-tests"
PNG = b"\x89PNG\r\n\x1a\n"

PROSE_GRID = """כרטיס תאוריה
[נתון] [נתון] | [בדיקה]
שורה 1: עמודה 1 = 1; עמודה 2 = 0; בדיקת שורה = __.
שורה 2: עמודה 1 = 0; עמודה 2 = 1; בדיקת שורה = __.
שורת בדיקה: עמודה 1 = __; עמודה 2 = __; פינה = __.
[2] + [3] ──> [סכום: 5]
המשימה
1. השלימו.
2. בדקו.
3. רשמו.
4. עוד שורה.
5. ועוד אחת.
6. ועוד.
7. כמעט.
8. סוף."""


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
def maya(db):
    User.objects.create_superuser("avi", "avi@example.com", PASSWORD, first_name="אבי")
    call_command("seed_breakout", verbosity=0)
    return _teacher("maya", creator=True)


def _as(user):
    c = Client()
    c.force_login(user)
    return c


def _grid():
    return F.clean("f_grid", {"rows": [["1", "0", "1"], ["0", "1", "1"]], "split_col": 2, "caption": "דוגמה"})[0]


# ------------------------------------------------------------------ facts


def test_the_lint_states_what_the_pages_show_and_nothing_for_a_clean_station():
    facts = lint.station_facts(2, "תחנה 2: בונים רשת", "", PROSE_GRID, "", 1)
    joined = " ".join(facts)
    assert "prints twice" in joined
    assert "drawn with arrows" in joined and "puzzle_text has 2 line(s)" in joined
    assert "grid as sentences" in joined and "f_grid" in joined
    assert "end of its page" in joined and "[תרשים 1]" in joined
    assert len(facts) == 4
    assert lint.station_facts(1, "המפתח לשידור", "סיפור.", "המשימה\n1. גזרו.\n[תרשים 1]\n2. פענחו.", "", 1) == []
    # Arrows in prose count too: the print turns them around.
    assert lint.drawn_lines("שורה 1: עמודה 1 ← 1; עמודה 2 ← 2.") and not lint.drawn_lines("שורה 1: עמודה 1 נותנת 1.")
    assert lint.drawn_lines("שורה 1:      [0]     [1]")  # columns of spaces
    for f in facts:
        assert lint.hebrew(f)
    assert lint.wants_review("תעבור על התוצרים. אני חושב שיש שגיאות") and lint.wants_review("דף ההוראות לא מוסבר טוב")
    assert not lint.wants_review("תוסיף רמז לתחנה 2")
    assert text_tools.station_name("תחנה 1: המפתח לשידור") == "המפתח לשידור"
    assert text_tools.station_name("תחנה מס' 3 - רצועות") == "רצועות" and text_tools.station_name("המפתח") == "המפתח"


def test_a_build_strips_the_prefix_and_fixes_prose_grids_before_saving(maya, monkeypatch):
    c = _as(maya)
    r = c.post("/breakout/ideas/new/")
    idea = Idea.objects.get(pk=int(r["Location"].rstrip("/").rsplit("/", 1)[1]))
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "הצפנה ותיקון שגיאות"})
    first = json.loads(ai._stub(IdeaMessage.BUILD, [{"role": "user", "content": "x"}]))
    first["stations"][0]["name"] = "תחנה 1: המפתח לשידור"
    first["stations"][1]["puzzle_text"] = PROSE_GRID
    second = json.loads(json.dumps(first))
    second["stations"][0]["name"] = "המפתח לשידור"
    second["stations"][1]["puzzle_text"] = "המשימה\n[תרשים 1]\nהשלימו את התאים הריקים."
    second["stations"][1]["figures"] = [{"key": "f_grid", "rows": [["1", "0", ""], ["0", "1", ""]], "split_col": 2}]
    answers = iter([first, second])
    calls = []

    def fake(kind, model, items):
        calls.append(items[-1]["content"][0]["text"])
        return json.dumps(next(answers), ensure_ascii=False), {"in": 0, "cached": 0, "out": 0}

    monkeypatch.setattr(ai, "_call", fake)
    c.post(f"/breakout/ideas/{idea.pk}/build/")
    idea.refresh_from_db()
    assert len(calls) == 2 and "grid as sentences" in calls[1] and "prints twice" in calls[1]
    names = list(idea.experience.stations.values_list("name", flat=True))
    assert names[0] == "המפתח לשידור"
    assert idea.experience.stations.all()[1].figures.count() == 1
    # Even a name the second answer kept with the prefix is saved without it.
    s = idea.experience.stations.first()
    s.name = "תחנה 1: שם"
    assert s.short_name == "שם"


# ------------------------------------------------------------------- eyes


def test_the_edit_turn_sends_the_pages_as_pictures_and_the_facts(maya, monkeypatch):
    c = _as(maya)
    r = c.post("/breakout/ideas/new/")
    idea = Idea.objects.get(pk=int(r["Location"].rstrip("/").rsplit("/", 1)[1]))
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "מסע בזמן"})
    c.post(f"/breakout/ideas/{idea.pk}/build/")
    idea.refresh_from_db()
    s2 = idea.experience.stations.all()[1]
    s2.puzzle_text = PROSE_GRID
    s2.save()
    seen = []

    def fake(kind, model, items):
        seen.append(items)
        return json.dumps({"message": "בסדר", "changes": []}, ensure_ascii=False), {"in": 0, "cached": 0, "out": 0}

    monkeypatch.setattr(ai, "_call", fake)
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "תוסיף רמז לתחנה 1"})
    items = seen[-1]
    system = items[0]["content"]
    assert "Station 2's puzzle_text writes a grid as sentences" in system
    assert "The app checked the pages" in system and "[תרשים 1]" in system
    pages = items[-2]
    assert pages["role"] == "user" and pages["content"][0]["type"] == "input_text"
    images = [p for p in pages["content"] if p["type"] == "input_image"]
    assert len(images) == idea.experience.stations.count()  # one page per station in the stub build
    assert images[0]["image_url"].startswith("data:image/png;base64,")
    assert items[-1]["role"] == "user" and "רמז" in items[-1]["content"][0]["text"]
    pngs = ai.page_images(idea.experience)
    assert all(p.startswith(PNG) for p in pngs)
    answer = idea.messages.filter(role="ai").last()
    assert answer.took_ms >= 0 and answer.state == "done"


def test_a_review_request_ends_with_a_proposal(maya, monkeypatch):
    c = _as(maya)
    r = c.post("/breakout/ideas/new/")
    idea = Idea.objects.get(pk=int(r["Location"].rstrip("/").rsplit("/", 1)[1]))
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "מסע בזמן"})
    c.post(f"/breakout/ideas/{idea.pk}/build/")
    idea.refresh_from_db()
    s1 = idea.experience.stations.first()
    s1.name = "תחנה 1: מצרים"
    s1.save()
    answers = iter([
        {"message": "בדקתי. יש כמה אי־התאמות: 1. השם כפול.", "changes": []},
        {"message": "תיקנתי: השם בלי הקידומת.", "changes": [{"target": "station", "station": 1, "field": "name", "value": "תחנה 1: מצרים העתיקה"}]},
    ])
    prompts = []

    def fake(kind, model, items):
        prompts.append(items[-1]["content"][0]["text"])
        return json.dumps(next(answers), ensure_ascii=False), {"in": 0, "cached": 0, "out": 0}

    monkeypatch.setattr(ai, "_call", fake)
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "תעבור על התוצרים. אני חושב שיש שגיאות"})
    answer = idea.messages.filter(role="ai").last()
    assert len(prompts) == 2 and "asked you to check" in prompts[1] and "prints twice" in prompts[1]
    assert answer.changes_state == "pending" and answer.text.startswith("תיקנתי")
    assert answer.changes[0]["value"] == "מצרים העתיקה"  # the prefix goes even when the model keeps it
    # A request that is not a review, with no changes, is one call.
    prompts.clear()
    answers = iter([{"message": "כן, אפשר.", "changes": []}])
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "אפשר להוסיף תחנה?"})
    assert len(prompts) == 1
    # The stub (a developer's PC) walks the same path.
    monkeypatch.undo()
    stub = json.loads(ai._stub(IdeaMessage.EDIT, [{"role": "user", "content": [{"type": "input_text", "text": "תבדוק את הדפים"}]}]))
    assert stub["changes"][0]["target"] == "figures"


# ---------------------------------------------------------------- anchors


def test_a_figure_prints_where_its_anchor_is_on_paper_and_on_screen(maya):
    exp = Experience.objects.create(author=maya, title="עוגן", slug="anchor", status=Experience.PUBLISHED)
    s = Station.objects.create(experience=exp, order=1, name="תחנה 1: זוגיות", solution="5", contribution="5",
                               story_text="הגעתם.", puzzle_text="כרטיס תאוריה\n[תרשים 1]\nהמשימה\n1. השלימו.")
    Figure.objects.create(station=s, key="f_grid", params=_grid(), order=1)
    Figure.objects.create(station=s, key="f_chain", params=F.clean("f_chain", {"items": ["א", "ב"]})[0], order=2)
    part = kit.compose_set(exp, kit.PLAIN).parts[0]
    kinds = [(b.kind, b.text) for b in part.blocks if b.kind in ("title", "kids", "kidsmono", "figure")]
    assert kinds[0] == ("title", "תחנה 1: זוגיות")  # the prefix is not doubled
    order = [k for k, _t in kinds]
    assert order == ["title", "kids", "kidsmono", "figure", "kidsmono", "kidsmono", "figure"]
    assert "[תרשים 1]" not in part.text()
    texts = [t for k, t in kinds if k == "kidsmono"]
    assert texts == ["כרטיס תאוריה", "המשימה", "1. השלימו."]
    # The teacher's guide keeps its headings once, around the anchored figure.
    guide = kit.compose_set(exp, kit.TEACHER).parts[0]
    heads = [b.text for b in guide.blocks if b.kind == "h4"]
    assert heads.count("החידה") == 1 and heads.index("מה הקבוצה קוראת") < heads.index("החידה")
    # On screen, the same order.
    html = _as(maya).get(f"/breakout/x/{exp.slug}/").content.decode()
    theory, task, img = html.index("כרטיס תאוריה"), html.index("המשימה"), html.index('class="br-figure"')
    assert theory < img < task and html.count("<h3 class=\"br-h3\">החידה</h3>") == 1
    assert "תחנה 1: זוגיות" not in html and 'class="br-station-name" dir="auto">זוגיות<' in html
    # Without an anchor, as before: the figures follow the puzzle; an anchor with no figure just goes.
    s.puzzle_text = "המשימה\n[תרשים 3]\n1. השלימו."
    s.save()
    part = kit.compose_set(exp, kit.PLAIN).parts[0]
    order = [b.kind for b in part.blocks if b.kind in ("kids", "kidsmono", "figure")]
    assert order == ["kids", "kidsmono", "kidsmono", "figure", "figure"] and "[תרשים 3]" not in part.text()


def test_with_figures_places_by_number_or_next():
    rows = ["A", "B"]
    out = text_tools.with_figures([("story", "x\n[תרשים 2]\ny"), ("puzzle", "[תרשים]\nz")], rows)
    assert out == [("story", "x"), ("figure", "B"), ("story", "y"), ("figure", "A"), ("puzzle", "z")]
    out = text_tools.with_figures([("story", ""), ("puzzle", "z")], rows)
    assert out == [("puzzle", "z"), ("figure", "A"), ("figure", "B")]
    assert text_tools.with_figures([("puzzle", "[איור 1]\n[תרשים 1]")], rows) == [("figure", "A"), ("figure", "B")]


# ------------------------------------------------------------------- chat


def test_the_chat_pins_a_pending_proposal_and_the_window_shows_the_seconds(maya, monkeypatch, settings):
    settings.BREAKOUT_AGENT_TOKEN = "window-token-for-tests"
    c = _as(maya)
    r = c.post("/breakout/ideas/new/")
    idea = Idea.objects.get(pk=int(r["Location"].rstrip("/").rsplit("/", 1)[1]))
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "מסע בזמן"})
    c.post(f"/breakout/ideas/{idea.pk}/build/")
    assert 'id="br-pending"' not in c.get(f"/breakout/ideas/{idea.pk}/").content.decode()
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "תשנה את המשפט לכרטיס"})
    msg = idea.messages.filter(role="ai").last()
    html = c.get(f"/breakout/ideas/{idea.pk}/").content.decode()
    assert 'id="br-pending"' in html and f'href="#br-msg-{msg.pk}"' in html
    assert html.index('id="br-pending"') < html.index('id="br-msgs"')
    c.post(f"/breakout/ideas/{idea.pk}/changes/{msg.pk}/", {"action": "apply"})
    assert 'id="br-pending"' not in c.get(f"/breakout/ideas/{idea.pk}/").content.decode()
    avi = User.objects.get(username="avi")
    p = access.profile_for(avi)
    p.is_teacher, p.is_creator = True, True
    p.save()
    IdeaMessage.objects.filter(pk=msg.pk).update(took_ms=12400)
    idea.author = avi
    idea.save()
    rows = Client().get(f"/breakout/api/idea-messages/?idea={idea.pk}", HTTP_AUTHORIZATION="Bearer window-token-for-tests").json()
    rows = rows["results"] if isinstance(rows, dict) else rows
    assert any(m["took_ms"] == 12400 for m in rows)
    text = breakout_chat.transcript({"id": idea.pk, "title": "x"}, rows)
    assert "12 שנ׳" in text
