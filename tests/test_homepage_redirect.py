"""babook.co.il/homepage opens Avi's homepage on GitHub Pages (Avi, 2026-12-06)."""

import pytest

pytestmark = pytest.mark.django_db

TARGET = "https://avisalmon.github.io/homepage/"


@pytest.mark.parametrize("path", ["/homepage", "/homepage/"])
def test_homepage_redirects_to_github(client, path):
    r = client.get(path)
    assert r.status_code == 302 and r["Location"] == TARGET
