"""breakout B.6.2: the machine library (spec 4a).

The drawn cut-out sheets take content: a cipher wheel for any message, cards
to cut and order for any list, a letter grid with a window card for any word,
and a paper lock for any code of 3 to 5 digits. The content is the
Printable's `params`, cleaned by the machine; what a solved machine shows is
checked against the station (or the lock); nothing a group must find is
printed; the editor, the API, the AI build and the chat all reach it.
"""

import itertools
import json

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from breakout import access, ai, kit, sheets
from breakout.models import Experience, Idea, Printable, Station
from breakout.sheets import machines as M

pytestmark = [pytest.mark.breakout, pytest.mark.django_db]

PASSWORD = "paper-rooms-2211"

WHEEL = {"plain": "השמש היא כוכב", "shift": 3, "show_key": True}
CARDS = {"cards": [{"mark": "ש", "text": "כוכב חמה"}, {"mark": "מ", "text": "נוגה"}, {"mark": "ש", "text": "כדור הארץ"},
                   {"mark": "י", "text": "מאדים"}, {"mark": "ם", "text": "צדק"}], "instruction": "מהקרוב לשמש"}
GRILLE = {"answer": "טלסקופ"}
LOCK = {"code": "37152"}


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


def _flat(texts):
    return " ".join(" ".join(texts).split())


def _clean(key, raw):
    params, errors = M.clean(key, raw)
    assert errors == [], errors
    return params


# ------------------------------------------------------------- the machines


@pytest.mark.parametrize("key, raw", [
    ("m_wheel", {"plain": "hello", "shift": 3}),
    ("m_wheel", {"plain": "שלום", "shift": 0}),
    ("m_wheel", {"plain": "שלום", "shift": 22}),
    ("m_wheel", {"plain": "א" * 41, "shift": 2}),
    ("m_cards", {"cards": [{"mark": "א", "text": "אחד"}, {"mark": "ב", "text": "שניים"}]}),
    ("m_cards", {"cards": [{"mark": "אבג", "text": "x"}] * 3}),
    ("m_cards", {"cards": [{"mark": "א", "text": "י" * 91}] * 3}),
    ("m_cards", {"cards": [{"mark": "ש", "text": "שמש בוקר"}, {"mark": "מ", "text": "ב"}, {"mark": "ש", "text": "ג"}]}),
    ("m_grille", {"answer": "אב"}),
    ("m_grille", {"answer": "abcd"}),
    ("m_lock", {"code": "12"}),
    ("m_lock", {"code": "12a4"}),
    ("m_lock", {"code": "123456"}),
    ("m_nothing", {}),
])
def test_a_machine_refuses_content_it_cannot_draw_right(key, raw):
    _params, errors = M.clean(key, raw)
    assert errors


def test_the_wheel_enciphers_and_the_wheel_rule_deciphers_and_finals_are_regular():
    params = _clean("m_wheel", {"plain": "שלום עולם", "shift": "5", "show_key": "on"})
    assert params == {"plain": "שלומ עולמ", "shift": 5, "show_key": True}
    cipher = M.encipher(params["plain"], 5)
    # The sheet's rule: inner א under the outer letter ALPHABET[shift]; find
    # each letter on the outer ring and read the inner letter under it.
    read = "".join(ch if ch == " " else M.ALPHABET[(M.ALPHABET.index(ch) - 5) % 22] for ch in cipher)
    assert read == params["plain"] and cipher != params["plain"]
    assert M.matches("m_wheel", params, "שלום עולם")
    sheet = sheets.get("m_wheel", params, station=2)
    words = _flat(sheet.texts())
    assert "שלומ" not in words and "עולמ" not in words and "שלום" not in words
    assert "א שלו עומדת מול האות ו" in words  # shift 5: א faces ו
    hidden = sheets.get("m_wheel", {**params, "show_key": False}, station=2)
    assert "מול האות ו" not in _flat(hidden.texts())


def test_the_cards_print_shuffled_and_their_marks_in_order_are_the_answer():
    params = _clean("m_cards", {"cards": "ש | כוכב חמה\nמ | נוגה\nש | כדור הארץ\nי | מאדים\nם | צדק", "instruction": "מהקרוב לשמש"})
    assert M.Cards.answer(params) == "שמשים" and M.matches("m_cards", params, "שמשים")
    order = M.shuffled(5, "|".join(c["text"] for c in params["cards"]))
    assert sorted(order) == list(range(5)) and order != list(range(5))
    # Three cards come out in order one time in six; over 200 seeds the guard must act.
    assert all(M.shuffled(3, str(seed)) != [0, 1, 2] for seed in range(200))
    words = _flat(sheets.get("m_cards", params, station=3).texts())
    assert "שמשים" not in words and "מאדים" in words and "מהקרוב לשמש" in words


def test_the_window_shows_exactly_the_word_and_never_under_the_corner_mark():
    for word in ("טלסקופ", "אבג", "מערכתשמש"):
        grid = M.grid_letters(word)
        assert M.read_through(grid, word) == word
        assert (0, 0) not in M.holes(word) and len(set(M.holes(word))) == len(word)
        assert M.holes(word) == M.holes(word)  # the same sheet every time
    words = sheets.get("m_grille", GRILLE, station=4).texts()
    assert "טלסקופ" not in _flat(words) and all(len(w) == 1 for w in words if w in M.ALPHABET)


@pytest.mark.parametrize("code", ["427", "4326", "37152", "00000", "999"])
def test_the_lock_key_is_whole_at_the_code_and_broken_everywhere_else(code):
    g = M.LockGeometry(code)
    assert g.key_in_frame(code)
    every = ("".join(t) for t in itertools.product("0123456789", repeat=len(code))) if len(code) <= 4 else \
        (f"{i:05d}" for i in range(0, 100000, 7))
    assert [s for s in every if s != code and g.key_in_frame(s)] == []
    words = _flat(sheets.get("m_lock", {"code": code}).texts())
    assert code not in words.replace(" ", "x")


@pytest.mark.parametrize("key, params", [("m_wheel", WHEEL), ("m_cards", CARDS), ("m_grille", GRILLE), ("m_lock", LOCK),
                                         ("m_wheel", {"plain": "א" * 40, "shift": 21, "show_key": False}),
                                         ("m_cards", {"cards": [{"mark": str(i % 10), "text": "מילה " * 17} for i in range(12)]})])
def test_every_machine_fits_the_printable_area_and_renders(key, params):
    params = _clean(key, params)
    sheet = sheets.get(key, params, station=7, experience="אתגר ארוך מאוד עם שם ארוך")
    assert sheet.fits(), sheet.bounds()
    pdf = sheets.render_pdf(sheet)
    assert pdf.startswith(b"%PDF") and kit.page_count(pdf) == 1


# --------------------------------------------------------------- the editor


def test_a_creator_adds_edits_and_checks_a_machine_on_a_station(maya):
    c = _as(maya)
    exp = _built(c).experience
    station = exp.stations.first()
    page = c.get(f"/breakout/x/{exp.slug}/edit/stations/{station.pk}/").content.decode()
    assert 'id="br-machine-m_wheel"' in page and "גלגל צופן" in page
    form = c.get(f"/breakout/x/{exp.slug}/edit/stations/{station.pk}/machines/new/?key=m_wheel")
    assert form.status_code == 200 and "ההודעה הגלויה" in form.content.decode()
    assert c.get(f"/breakout/x/{exp.slug}/edit/stations/{station.pk}/machines/new/?key=m_lock").status_code == 404
    # Wrong content: the form again with the machine's words, nothing saved.
    r = c.post(f"/breakout/x/{exp.slug}/edit/stations/{station.pk}/machines/new/", {"key": "m_wheel", "plain": "abc", "shift": "40"})
    assert r.status_code == 200 and "רק אותיות עבריות" in r.content.decode() and "בין 1 ל-21" in r.content.decode()
    assert not station.printables.filter(generator="m_wheel").exists()
    r = c.post(f"/breakout/x/{exp.slug}/edit/stations/{station.pk}/machines/new/", {"key": "m_wheel", "plain": "ארבע", "shift": "2"})
    assert r.status_code == 302
    row = station.printables.get(generator="m_wheel")
    assert row.params == {"plain": "ארבע", "shift": 2, "show_key": False} and row.kind == "cut_out"
    # The station's solution is "4", not "ארבע": the page and the checklist say so.
    edit = c.get(f"/breakout/x/{exp.slug}/edit/stations/{station.pk}/machines/{row.pk}/").content.decode()
    assert 'id="br-machine-off"' in edit and f"/breakout/files/{row.pk}/" in edit
    assert "המכונות המצוירות מראות את הפתרון: לא תואם ב" in c.get(f"/breakout/x/{exp.slug}/edit/").content.decode()
    Station.objects.filter(pk=station.pk).update(solution="ארבע")
    assert "מתאים לפתרון" in c.get(f"/breakout/x/{exp.slug}/edit/stations/{station.pk}/machines/{row.pk}/").content.decode()
    # Editing keeps the row; the PDF downloads; delete is the printables' delete.
    c.post(f"/breakout/x/{exp.slug}/edit/stations/{station.pk}/machines/{row.pk}/", {"plain": "ארבע", "shift": "7", "show_key": "on"})
    row.refresh_from_db()
    assert row.params["shift"] == 7 and station.printables.filter(generator="m_wheel").count() == 1
    pdf = c.get(f"/breakout/files/{row.pk}/")
    assert pdf["Content-Type"] == "application/pdf" and pdf.content.startswith(b"%PDF")
    # Someone else's challenge is the app's 404.
    other = _teacher("lee", creator=True)
    assert _as(other).get(f"/breakout/x/{exp.slug}/edit/stations/{station.pk}/machines/{row.pk}/").status_code == 404


def test_the_lock_machine_takes_the_final_code_and_can_go(maya):
    c = _as(maya)
    exp = _built(c).experience  # the stub build gives the lock its machine
    row = exp.printables.get(generator="m_lock")
    assert row.station is None and row.params == {"code": "427"}
    lock_page = c.get(f"/breakout/x/{exp.slug}/edit/lock/").content.decode()
    assert "עריכת המנעול המצויר" in lock_page
    r = c.post(f"/breakout/x/{exp.slug}/edit/lock/machine/", {"code": "12"})
    assert r.status_code == 200 and "3 עד 5 ספרות" in r.content.decode()
    c.post(f"/breakout/x/{exp.slug}/edit/lock/machine/", {"code": "4270"})
    row.refresh_from_db()
    assert row.params == {"code": "4270"}
    assert "לא תואם ב" in c.get(f"/breakout/x/{exp.slug}/edit/").content.decode()
    c.post(f"/breakout/x/{exp.slug}/edit/lock/machine/", {"action": "delete"})
    assert not exp.printables.filter(generator="m_lock").exists()
    assert 'id="br-lock-machine-add"' in c.get(f"/breakout/x/{exp.slug}/edit/lock/").content.decode()
    # A new one starts from the lock's code.
    assert 'value="427"' in c.get(f"/breakout/x/{exp.slug}/edit/lock/machine/").content.decode()


# -------------------------------------------------------- the kit and the API


def test_the_kit_draws_each_machine_with_its_content_and_leaks_nothing(maya):
    c = _as(maya)
    exp = _built(c).experience
    s1, s2, s3 = exp.stations.all()
    for s, solution in ((s1, "השמש היא כוכב"), (s2, "שמשים"), (s3, "טלסקופ")):
        Station.objects.filter(pk=s.pk).update(solution=solution, contribution={"השמש היא כוכב": "4", "שמשים": "2", "טלסקופ": "7"}[solution])
    for s, (key, params) in zip((s1, s2, s3), (("m_wheel", WHEEL), ("m_cards", CARDS), ("m_grille", GRILLE))):
        Printable.objects.create(experience=exp, station=s, generator=key, params=_clean(key, params), kind="cut_out", title=key)
    exp = Experience.objects.get(pk=exp.pk)
    made = kit.compose(exp, 2)
    sheets_in = [b for b in made.part(kit.PLAYERS).blocks if b.kind == "sheet"]
    assert [b.path for b in sheets_in] == ["m_wheel", "m_cards", "m_grille", "m_lock"] * 2
    assert sheets_in[0].sheet.params["plain"] == "השמש היא כוכב" and sheets_in[0].sheet.station == 1
    players = " ".join(made.player_text().split())
    for secret in ("השמש היא כוכב", "שמשים", "טלסקופ", "427"):
        assert secret not in players
    assert M.encipher("השמש היא כוכב", 3).split()[0] in players.replace(" ", "")
    assert kit.page_count(made.pdf()) > 0
    # The card set (what goes in the printer on card) carries them.
    assert kit.page_count(kit.compose_set(exp, "card").pdf()) >= 4
    assert "השמש היא כוכב" in " ".join(made.part(kit.TEACHER).text().split())


def test_the_api_writes_a_machine_only_through_its_clean(maya):
    c = _as(maya)
    exp = _built(c).experience
    station = exp.stations.first()
    url = "/breakout/api/printables/"
    base = {"experience": exp.pk, "station": station.pk, "kind": "cut_out", "title": "גלגל"}
    bad = c.post(url, json.dumps({**base, "generator": "m_wheel", "params": {"plain": "abc", "shift": 3}}), content_type="application/json")
    assert bad.status_code == 400 and "params" in bad.json()
    assert c.post(url, json.dumps({**base, "generator": "no_such"}), content_type="application/json").status_code == 400
    assert c.post(url, json.dumps({**base, "generator": "m_lock", "params": LOCK}), content_type="application/json").status_code == 400
    ok = c.post(url, json.dumps({**base, "generator": "m_wheel", "params": {"plain": "שלום", "shift": "4"}}), content_type="application/json")
    assert ok.status_code == 201, ok.content
    assert ok.json()["params"] == {"plain": "שלומ", "shift": 4, "show_key": False}
    r = c.patch(f"{url}{ok.json()['id']}/", json.dumps({"params": {"plain": "שלום", "shift": 99}}), content_type="application/json")
    assert r.status_code == 400


# --------------------------------------------------------- the AI build and chat


def _with_machines(lock_code="427", wheel_plain="ארבע"):
    return json.dumps({
        "title": "מסע", "tagline": "שורה", "story": "סיפור", "difficulty": "easy", "audience_from": 6, "audience_to": 8,
        "stations": [
            {"name": "גלגל", "puzzle_text": "פענחו", "solution": "ארבע", "contribution": "4", "hints": ["א"],
             "machine": {"key": "m_wheel", "plain": wheel_plain, "shift": 3, "show_key": True}},
            {"name": "קלפים", "puzzle_text": "סדרו", "solution": "שתיים", "contribution": "2", "hints": ["א"],
             "machine": {"key": "m_cards", "cards": [{"mark": "ש", "text": "א"}, {"mark": "ת", "text": "ב"}, {"mark": "י", "text": "ג"},
                                                     {"mark": "י", "text": "ד"}, {"mark": "ם", "text": "ה"}]}},
            {"name": "רשת", "puzzle_text": "חפשו", "solution": "שבע", "contribution": "7", "hints": ["א"],
             "machine": {"key": "m_grille", "answer": "שבע"}},
        ],
        "lock": {"final_code": "427", "code_rule": "לפי הסדר", "machine": {"key": "m_lock", "code": lock_code}},
    }, ensure_ascii=False)


def test_the_build_attaches_machines_that_match_and_sends_back_those_that_do_not(maya, monkeypatch):
    c = _as(maya)
    r = c.post("/breakout/ideas/new/")
    idea = Idea.objects.get(pk=int(r["Location"].rstrip("/").rsplit("/", 1)[1]))
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "שלוש תחנות"})
    calls = []
    answers = [_with_machines(lock_code="111", wheel_plain="חמש"), _with_machines()]

    def fake(kind, model, items):
        calls.append(items)
        return answers[min(len(calls), 2) - 1], {"in": 0, "cached": 0, "out": 0}

    monkeypatch.setattr(ai, "_call", fake)
    c.post(f"/breakout/ideas/{idea.pk}/build/")
    assert "m_wheel" in calls[0][0]["content"] and "m_lock" in calls[0][0]["content"]  # the library is in the prompt
    sent_back = calls[1][-1]["content"][0]["text"]
    assert "Station 1's machine (m_wheel) shows 'חמש'" in sent_back and "The lock's machine (m_lock) shows '111'" in sent_back
    idea.refresh_from_db()
    exp = idea.experience
    assert sorted(exp.printables.values_list("generator", flat=True)) == ["m_cards", "m_grille", "m_lock", "m_wheel"]
    assert exp.printables.get(generator="m_grille").station.order == 3
    # Still wrong on the second try: built without the wrong machine, and said.
    other = Idea.objects.create(author=maya, theme="x", stations_plan="a\nb\nc", station_count=3)
    monkeypatch.setattr(ai, "_call", lambda *a: (_with_machines(wheel_plain="חמש"), {"in": 0, "cached": 0, "out": 0}))
    c.post(f"/breakout/ideas/{other.pk}/build/")
    other.refresh_from_db()
    assert not other.experience.printables.filter(generator="m_wheel").exists()
    assert other.experience.printables.filter(generator="m_cards").exists()
    assert "מכונה מצוירת לא מראה בדיוק את הפתרון" in other.messages.get(kind="build", role="ai").text


def test_a_machine_changed_in_the_chat_is_a_proposal_and_replaces_on_a_click(maya, monkeypatch):
    c = _as(maya)
    idea = _built(c)
    exp = idea.experience
    proposal = {"message": "הנה", "changes": [
        {"target": "machine", "station": 1, "value": {"key": "m_grille", "answer": "ארבע"}},
        {"target": "machine", "station": 0, "value": None},
        {"target": "machine", "station": 2, "value": {"key": "m_lock", "code": "123"}},  # not a station machine: dropped
        {"target": "machine", "station": 3, "value": {"key": "m_grille", "answer": "x"}},  # not clean: dropped
    ]}
    seen = []

    def fake(kind, model, items):
        seen.append(items)
        return json.dumps(proposal, ensure_ascii=False), {"in": 0, "cached": 0, "out": 0}

    monkeypatch.setattr(ai, "_call", fake)
    c.post(f"/breakout/ideas/{idea.pk}/say/", {"text": "רשת אותיות בתחנה 1, ובלי מנעול מצויר"})
    current = seen[0][0]["content"]
    assert '"machine": {"key": "m_lock", "code": "427"}' in current and "m_grille" in current
    msg = idea.messages.filter(role="ai").last()
    assert [ch["label"] for ch in msg.changes] == ["תחנה 1: מכונה מצוירת: רשת אותיות וחלון", "המנעול: מנעול מצויר"]
    html = c.get(f"/breakout/ideas/{idea.pk}/").content.decode()
    assert "להסיר את המכונה" in html and "ארבע" in html and "קוד: 427" not in html
    assert exp.printables.filter(generator="m_lock").exists()  # nothing yet
    c.post(f"/breakout/ideas/{idea.pk}/changes/{msg.pk}/", {"action": "apply"})
    assert list(exp.printables.values_list("generator", "params")) == [("m_grille", {"answer": "ארבע"})]
    assert exp.printables.get().station.order == 1
