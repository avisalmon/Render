"""counter: Google first and big, the password folded away (Avi, 2026-11-30)."""

import pytest

pytestmark = [pytest.mark.django_db]


def test_google_comes_first_and_the_password_form_is_folded(client):
    html = client.get("/counter/login/?next=/counter/").content.decode()
    google = html.index('href="/accounts/google/login/?process=login&amp;next=/counter/"')
    details = html.index("<details", google)
    form = html.index('<form method="post"', details)
    assert google < details < form < html.index("</details>", form)
    assert '<details class="counter-more" open' not in html


def test_a_wrong_password_opens_the_fold(client):
    html = client.post("/counter/login/", {"username": "nobody", "password": "x"}).content.decode()
    assert '<details class="counter-more" open>' in html
