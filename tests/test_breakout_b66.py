"""B.6.6 (Avi, 2026-12-03): the top menu stays while the page scrolls, and
the chat page has a way to jump to the start and to the end."""

from pathlib import Path

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from breakout import access
from breakout.models import Idea

CSS = Path(__file__).resolve().parents[1] / "static" / "breakout" / "breakout.css"


@pytest.fixture
def maya(db):
    User.objects.create_superuser("avi", "avi@example.com", "pw", first_name="אבי")
    call_command("seed_breakout", verbosity=0)
    user = User.objects.create_user("maya", "maya@example.com", "pw", first_name="maya")
    p = access.profile_for(user)
    p.is_teacher, p.is_creator = True, True
    p.save()
    return user


def test_the_top_bar_sticks_and_anchors_land_under_it():
    css = CSS.read_text(encoding="utf-8")
    bar = css[css.index(".br-bar {"):]
    bar = bar[:bar.index("}")]
    assert "position: sticky" in bar and "top: 0" in bar and "z-index" in bar
    assert "scroll-padding-top" in css


def test_the_chat_page_jumps_to_its_start_and_its_end(maya):
    c = Client()
    c.force_login(maya)
    idea = Idea.objects.create(author=maya, title="x")
    html = c.get(f"/breakout/ideas/{idea.pk}/").content.decode()
    assert 'id="br-chat-start"' in html and 'id="br-chat-end"' in html
    assert 'class="br-jump"' in html and 'href="#br-chat-start"' in html and 'href="#br-chat-end"' in html
    assert 'aria-label="לתחילת השיחה"' in html and 'aria-label="לסוף השיחה"' in html
    assert html.index('id="br-chat-start"') < html.index('id="br-msgs"') < html.index('id="br-chat-end"')
    # The library page has the sticky bar and no jump buttons: they belong to the chat.
    home = c.get("/breakout/").content.decode()
    assert 'class="br-bar"' in home and 'class="br-jump"' not in home
