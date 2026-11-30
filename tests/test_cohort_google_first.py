"""Google first and big, the password folded away (Avi, 2026-11-30)."""

import pytest

pytestmark = [pytest.mark.cohort, pytest.mark.django_db]


@pytest.fixture(autouse=True)
def private_dir(settings, tmp_path):
    settings.COHORT_PRIVATE_DIR = tmp_path
    settings.COHORT_SHOTS_ENABLED = False


def _google_then_folded_form(html):
    google = html.index('href="/accounts/google/login/?process=login&amp;next=/cohort/"')
    details = html.index("<details", google)
    form = html.index('<form method="post"', details)
    assert google < details < form < html.index("</details>", form)


@pytest.mark.parametrize("path", ["/cohort/login/", "/cohort/signup/"])
def test_google_comes_first_and_the_password_form_is_folded(client, path):
    html = client.get(path).content.decode()
    _google_then_folded_form(html)
    assert '<details class="cb-more" open' not in html


def test_a_wrong_password_opens_the_fold(client):
    html = client.post("/cohort/login/", {"username": "nobody@example.com", "password": "x"}).content.decode()
    assert '<details class="cb-more" open>' in html


def test_the_door_offers_google_before_the_password_ways(client):
    html = client.get("/cohort/").content.decode()
    html = html[html.index('class="cb-door"'):]  # the header has its own sign-in link
    google = html.index('href="/accounts/google/login/')
    assert google < html.index('href="/cohort/login/"') and google < html.index('href="/cohort/signup/"')
