"""Google first and big, the password folded away (Avi, 2026-11-30)."""

import pytest

pytestmark = [pytest.mark.breakout, pytest.mark.django_db]


def _google_then_folded_form(html):
    google = html.index('href="/accounts/google/login/?process=login')
    details = html.index("<details", google)
    form = html.index('<form method="post"', details)
    assert google < details < form < html.index("</details>", form)


@pytest.mark.parametrize("path", ["/breakout/login/", "/breakout/signup/"])
def test_google_comes_first_and_the_password_form_is_folded(client, path):
    html = client.get(path + "?next=/breakout/teachers/").content.decode()
    _google_then_folded_form(html)
    assert "next=/breakout/teachers/" in html
    assert '<details class="br-more" open' not in html


def test_a_wrong_password_opens_the_fold(client):
    html = client.post("/breakout/login/", {"username": "nobody@example.com", "password": "x"}).content.decode()
    assert '<details class="br-more" open>' in html
