"""IN-9.4: reports bundled for a meeting: collect while reading, download one
PDF with a cover and each report for the same year (spec 5.10)."""
# ruff: noqa: F811  (pytest passes the imported fixture `w` by its name)
import pymupdf
import pytest

from tests.test_industry_in9_2 import has, w  # noqa: F401  (the reports' fixture)

pytestmark = pytest.mark.django_db


def add(client, kind, code, nxt="/industry/professions/2142/"):
    return client.post("/industry/meeting/", {"action": "add", "kind": kind, "code": code, "next": nxt})


def test_collect_while_reading_and_download_one_pdf(client, w):
    client.force_login(w["reader"])
    page = client.get("/industry/professions/2142/").content.decode()
    assert "להוסיף לפגישה" in page
    r = add(client, "profession", "2142")
    assert r.status_code == 302 and r["Location"] == "/industry/professions/2142/"
    add(client, "node", "F")
    add(client, "profession", "2142")                         # twice is once
    add(client, "institution", "no-such")                     # gone objects drop out
    page = client.get("/industry/meeting/").content.decode()
    assert "מקצוע: <b>מהנדסי בניין</b>" in page and "ענף:" in page and "לפגישה (3)" in page
    r = client.post("/industry/meeting/", {"action": "pdf", "title": "ועדת תכנון", "year": "2035"})
    assert r["Content-Type"] == "application/pdf"
    doc = pymupdf.open(stream=r.content, filetype="pdf")
    first = doc[0].get_text()
    assert has(first, "חבילת דוחות לפגישה") and has(first, "ועדת תכנון") and has(first, "2035")
    assert doc.page_count >= 3
    allt = " ".join(p.get_text() for p in doc)
    assert has(allt, "מהנדסי בניין") and "דוח סודי" not in allt   # the reader's own view of sources


def test_remove_clear_and_members_only(client, w):
    client.force_login(w["reader"])
    add(client, "profession", "2142")
    add(client, "node", "F")
    client.post("/industry/meeting/", {"action": "remove", "kind": "node", "code": "F"})
    assert "ענף:" not in client.get("/industry/meeting/").content.decode()
    client.post("/industry/meeting/", {"action": "clear"})
    assert "הרשימה ריקה" in client.get("/industry/meeting/").content.decode()
    r = add(client, "profession", "2142", nxt="https://evil.example/")
    assert r["Location"] == "/industry/meeting/"
    client.logout()
    assert client.get("/industry/meeting/").status_code in (302, 403, 404)
