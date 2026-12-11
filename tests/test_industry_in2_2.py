"""IN-2.2: depth below ISIC. A harvest batch may add nodes a source names
(a program, a project, a phase), each under an existing parent, with its
source in its description; findings in the same batch may use them."""
import pytest
from django.contrib.auth.models import User

from industry import landing
from industry.models import ChangeLog, EconomyNode, Finding, MetricKind, Region, ResearchBatch

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    MetricKind.objects.create(key="investment_ils", name_he="השקעה", unit="ILS")
    f = EconomyNode.objects.create(code="F", origin="isic", kind="section")
    EconomyNode.objects.create(code="42", parent=f, origin="isic", kind="division")
    Region.objects.create(code="5", name_he="תל אביב")
    return dict(avi=avi)


SOURCE = {"ref": "s1", "title": "תוכנית הרכבות", "kind": "ministry", "url": "https://example.org/plan.pdf"}


def test_a_batch_adds_a_project_and_its_phase_and_a_finding_on_it(w):
    res = landing.land({
        "sources": [SOURCE],
        "nodes": [
            {"code": "42-purple", "parent": "42", "kind": "project", "name_he": "הקו הסגול", "region": "5",
             "start_year": 2025, "end_year": 2032, "source": "s1", "locator": "p. 14"},
            {"code": "42-purple-1", "parent": "42-purple", "kind": "phase", "name_he": "שלב א", "source": "s1",
             "locator": "p. 15"},
        ],
        "findings": [{"metric": "investment_ils", "subject": {"node": "42-purple"}, "value": 1.5e10,
                      "year_from": 2025, "source": "s1", "locator": "p. 14"}],
    }, w["avi"])
    assert res["nodes"] == 2 and res["landed"] == 1 and res["status"] == ResearchBatch.LANDED
    n = EconomyNode.objects.get(code="42-purple")
    assert n.origin == "ours" and n.parent.code == "42" and n.region.code == "5" and n.end_year == 2032
    assert "תוכנית הרכבות, p. 14" in n.description and n.depth == 2
    assert EconomyNode.objects.get(code="42-purple-1").parent == n
    assert Finding.objects.get(node=n).value == 1.5e10
    assert ChangeLog.objects.filter(model="EconomyNode", row=str(n.pk), action="create").exists()


def test_bad_nodes_are_refused_and_existing_ones_left_alone(w):
    res = landing.land({
        "sources": [SOURCE],
        "nodes": [
            {"code": "42", "parent": "F", "kind": "sub_sector", "name_he": "לא", "source": "s1", "locator": "x"},
            {"code": "x1", "parent": "nope", "kind": "project", "name_he": "א", "source": "s1", "locator": "x"},
            {"code": "x2", "parent": "42", "kind": "division", "name_he": "א", "source": "s1", "locator": "x"},
            {"code": "x3", "parent": "42", "kind": "project", "name_he": "א", "source": "s9", "locator": "x"},
            {"code": "x4", "parent": "42", "kind": "project", "name_he": "א", "source": "s1", "locator": ""},
        ],
    }, w["avi"])
    assert "nodes" not in res and len(res["rejected"]) == 4
    assert EconomyNode.objects.get(code="42").kind == "division"          # untouched
    assert not EconomyNode.objects.filter(code__startswith="x").exists()
