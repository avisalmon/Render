"""exo: Google first and big, the password folded away (Avi, 2026-11-30)."""

import pytest

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("path, back", [("/exo/login/", "/exo/concepts/"), ("/exo/join/", "/exo/join/")])
def test_google_comes_first_and_the_password_form_is_folded(client, path, back):
    html = client.get(path).content.decode()
    google = html.index(f'href="/accounts/google/login/?process=login&next={back}"')
    details = html.index("<details", google)
    form = html.index('<form method="post"', details)
    assert google < details < form < html.index("</details>", form)
    assert '<details class="exo-auth-more" open' not in html


def test_a_wrong_password_opens_the_fold(client):
    html = client.post("/exo/login/", {"username": "nobody", "password": "x"}).content.decode()
    assert '<details class="exo-auth-more" open>' in html
