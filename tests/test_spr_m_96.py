"""SPR-M.96 - Lital, 2026-12-14 (C58): a grade 9 student reported no video.

"תלמיד כיתה ט כתב שאין סרטון פעיל תוכל לבדוק מה קרה"

The lesson in her photo is Scratch lesson 4, "איך לשתף פרויקט", which is
explanation-only on purpose (app migration 0048). The page showed a big empty
player saying "השיעור הזה עדיין בלי וידאו", which reads as broken. A written
lesson now says it is a reading lesson and points to the text below it.
"""

from django.urls import reverse

from tests.test_spr_m_29 import _lesson, _member


def _page(client, order):
    client.force_login(_member())
    return client.get(reverse("matazim:learn_lesson", args=["scratch", order])).content.decode()


def test_a_written_lesson_says_it_is_written_and_points_to_the_text(client, db):
    _lesson(bunny_video_id="", notes_markdown="## איך לשתף פרויקט\n\n1. לחצו על **שיתוף**.")
    html = _page(client, 1)

    assert 'data-lesson-kind="text"' in html
    assert "זה שיעור קריאה" in html
    assert 'href="#mzLessonText"' in html
    assert 'id="mzLessonText"' in html
    assert "עדיין בלי וידאו" not in html
    assert "mz-player-empty" not in html
    assert "<strong>שיתוף</strong>" in html


def test_a_lesson_with_neither_video_nor_text_still_says_so(client, db):
    _lesson(bunny_video_id="", notes_markdown="")
    html = _page(client, 1)

    assert "השיעור הזה עדיין בלי וידאו." in html
    assert 'data-lesson-kind="text"' not in html


def test_a_lesson_with_a_video_shows_the_player_not_the_reading_line(client, db, settings):
    settings.BUNNY_STREAM_LIBRARY_ID = "12345"
    _lesson()
    html = _page(client, 1)

    assert 'class="mz-player mz-player-idle"' in html
    assert 'data-lesson-kind="text"' not in html
