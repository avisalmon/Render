"""Academia360 sprint I.3: researchers confirmed from formal sources

Avi, 2026-11-28: "Don't we have a better formal source? ... Figure it out
and get reliable info." Who works where is confirmed from, strongest first,
the university's official research portal, the person's ORCID record, a
staff page on the institution's site. The page says which, with the link
and the date; a person no source confirmed says so plainly.
"""
import json

import pytest
from django.core.management import call_command

from academia360 import affiliation
from academia360.models import AgentRun, ChangeLog, Institution, Researcher

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def research_as_before(monkeypatch):
    """Q.4 (2026-12-13) keeps research for the admin alone. These tests cover
    the research surfaces themselves, so they run with research open, as it
    was built; tests/test_academia360_q4.py covers the closing."""
    from academia360 import access as _access
    from academia360 import models as _models

    for name in ("Researcher", "ResearcherMetric", "ResearcherLink", "Publication", "Grant", "ResearchCenter",
                 "Distinction"):
        monkeypatch.setattr(getattr(_models, name), "CIRCLE", _models.PUBLIC)
    monkeypatch.setattr(_access, "sees_research", lambda user: True)


PORTAL = "https://cris.tau.ac.il/en/persons/abc"
ORCID = "https://orcid.org/0000-0003-4305-6314"


@pytest.fixture
def people(db):
    inst = Institution.objects.create(slug="tau", name_he="אוניברסיטת תל אביב", kind=Institution.UNIVERSITY)
    dana = Researcher.objects.create(institution=inst, slug="dana", name_he="דנה לוי", name_en="Dana Levy")
    hidden = Researcher.objects.create(institution=inst, slug="h", name_he="כותרת", verified=False)
    return {"inst": inst, "dana": dana, "hidden": hidden}


def test_a_stronger_source_wins_and_a_weaker_one_never_downgrades(people):
    dana = people["dana"]
    c = affiliation.confirm([{"pk": dana.pk, "source": "orcid", "url": ORCID}])
    dana.refresh_from_db()
    assert dana.affiliation_source == "orcid" and c["confirmed"] == 1
    affiliation.confirm([{"pk": dana.pk, "source": "portal", "url": PORTAL}])
    affiliation.confirm([{"pk": dana.pk, "source": "orcid", "url": ORCID}])
    dana.refresh_from_db()
    assert dana.affiliation_source == "portal" and dana.affiliation_url == PORTAL
    assert set(dana.links.values_list("kind", flat=True)) == {"portal", "orcid"}  # each link once


def test_a_hidden_row_an_unknown_source_or_no_link_is_rejected(people):
    c = affiliation.confirm([{"pk": people["hidden"].pk, "source": "portal", "url": PORTAL},
                             {"pk": people["dana"].pk, "source": "rumour", "url": PORTAL},
                             {"pk": people["dana"].pk, "source": "portal", "url": ""}])
    assert c["rejected"] == 3 and not Researcher.objects.exclude(affiliation_source="").exists()


def test_the_command_logs_under_one_run_and_a_dry_run_leaves_nothing(people, tmp_path):
    f = tmp_path / "a.json"
    f.write_text(json.dumps([{"pk": people["dana"].pk, "source": "portal", "url": PORTAL}]), encoding="utf-8")
    call_command("confirm_affiliations", str(f), "--dry-run")
    assert not AgentRun.objects.exists() and Researcher.objects.get(pk=people["dana"].pk).affiliation_source == ""
    call_command("confirm_affiliations", str(f))
    assert ChangeLog.objects.filter(run=AgentRun.objects.get(), field="affiliation_source").count() == 1


def test_the_page_says_where_the_affiliation_was_confirmed_or_that_it_was_not(people, client):
    dana = people["dana"]
    url = f"/academia360/researchers/{dana.slug}/"
    assert "עוד לא אומת ממקור רשמי" in client.get(url).content.decode()
    affiliation.confirm([{"pk": dana.pk, "source": "portal", "url": PORTAL, "as_of": "2026-11-28"}])
    page = client.get(url).content.decode()
    assert "פורטל המחקר הרשמי של המוסד" in page and PORTAL in page and "11.2026" in page
