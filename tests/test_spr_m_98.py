"""SPR-M.98 - Lital, 2026-12-16 (mail, 09:28), C62.

Her words: "תוסיף בבקשה למסלול השנתי לכל אחד 2 הדרכות לבחירה לחודש מרץ".
Every student's year path gets a step of two more elective הדרכות, in March,
after the good-instruction day and before the practicums. The leader approves it
like every other step (SPR-M.97).
"""

from datetime import date

from tests.test_spr_m_83 import _cert, _panel, world  # noqa: F401  (fixture)

MARCH = "2 הדרכות לבחירה נוספות, לחודש מרץ"


def _steps(world, today=date(2027, 3, 2)):
    from matazim.track import path_steps

    return path_steps(world["kid"], world["student"], {}, [], today=today)


def test_march_electives_sit_after_the_good_day_and_before_the_practicums(world):
    keys = [s["key"] for s in _steps(world)]
    assert keys.index("good") < keys.index("electives_march") < keys.index("practicum")
    step = {s["key"]: s for s in _steps(world)}["electives_march"]
    assert step["title"] == MARCH and step["month"] == "מרץ 2027"
    assert step["word"] == "0 מתוך 2" and step["status"] == "todo"


def test_the_third_and_fourth_elective_count_for_march(world):
    kid = world["kid"]
    for slug in ("python", "fusion360"):
        _cert(kid, slug)
    steps = {s["key"]: s for s in _steps(world)}
    assert steps["electives"]["ready"] and steps["electives_march"]["word"] == "0 מתוך 2"

    _cert(kid, "arduino")
    steps = {s["key"]: s for s in _steps(world)}
    assert steps["electives_march"]["status"] == "doing"
    assert steps["electives_march"]["word"] == "1 מתוך 2"

    for slug in ("micropython-thonny", "robotics"):
        _cert(kid, slug)
    steps = {s["key"]: s for s in _steps(world)}
    assert steps["electives_march"]["ready"]
    assert steps["electives_march"]["word"].startswith("2 מתוך 2, ועוד 1 לבחירה")


def test_the_student_and_the_leader_both_see_it(client, world):
    client.force_login(world["kid"])
    panel = _panel(client.get("/matazim/my-path/").content.decode(), "mzTrainingPath")
    assert MARCH in panel and "מרץ 2027" in panel
    assert panel.index("הדרכה טובה") < panel.index(MARCH) < panel.index("2 פרקטיקומים")

    client.force_login(world["leader"].user)
    html = client.get(f"/matazim/leader/students/{world['student'].pk}/").content.decode()
    assert MARCH in _panel(html, "mzStudentPath")
    assert 'id="mzApprove-electives_march"' in html


def test_the_leader_approves_the_march_step(client, world):
    from matazim.models import PathStepApproval

    client.force_login(world["leader"].user)
    resp = client.post(f"/matazim/leader/students/{world['student'].pk}/",
                       {"action": "approve_step", "step": "electives_march"})
    assert resp.status_code == 302
    assert PathStepApproval.objects.get().step_key == "electives_march"
    step = {s["key"]: s for s in _steps(world)}["electives_march"]
    assert step["approved"] and step["status"] == "done"

    resp = client.post("/matazim/api/path-approvals/",
                       {"student": world["student"].pk, "step_key": "electives_march"})
    assert resp.status_code in (201, 400)  # the key is accepted; a second row is a duplicate
