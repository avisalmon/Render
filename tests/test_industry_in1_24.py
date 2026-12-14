"""IN-1.24, "what is known" on a sector page (education pilot, Avi 2026-12-14):
the whole and its parts by year, one reference number per cell, and whether
the parts add up to the whole."""
import pytest
from django.contrib.auth.models import User

from industry import pages
from industry.models import EconomyNode, Finding, Member, MetricKind, Source

pytestmark = pytest.mark.django_db


@pytest.fixture
def edu(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    t = MetricKind.objects.create(key="teachers_count", name_he="מורים", unit="people")
    ratio = MetricKind.objects.create(key="heads_per_person_year", name_he="ראשים למשרה", unit="ratio")
    p = EconomyNode.objects.create(code="P", name_he="חינוך", origin="isic", kind="section", depth=1)
    g = EconomyNode.objects.create(code="851", parent=p, name_he="יסודי", origin="isic", kind="group", depth=2)
    kg = EconomyNode.objects.create(code="851-kg", parent=g, name_he="גנים", kind="sub_sector", depth=3)
    pr = EconomyNode.objects.create(code="851-pr", parent=g, name_he="יסודי", kind="sub_sector", depth=3)
    a = Source.objects.create(kind="official_statistics", title="הלמ״ס", url="https://www.cbs.gov.il/a", tier="A",
                              visibility="members")
    d = Source.objects.create(kind="company", title="כתבה", url="https://news.example/x", tier="D",
                              visibility="members")

    def f(node, value, year, src, metric=t, **kw):
        return Finding.objects.create(metric=metric, node=node, value=value, year_from=year, source=src,
                                      status=Finding.ACCEPTED, **kw)
    f(p, 100, 2024, a)
    f(p, 110, 2024, a, preferred=True, preferred_reason="covers the same scope as the pupils")
    f(kg, 30, 2024, d)
    f(kg, 25, 2024, a)
    f(pr, 85, 2024, a)
    f(p, 95, 2023, a)
    f(kg, 28, 2023, a)
    f(p, 1.2, 2024, a, metric=ratio)
    Finding.objects.create(metric=t, node=p, value=999, year_from=2024, source=a, status=Finding.PROPOSED)
    return reader, p


def test_one_reference_per_cell_and_the_parts_checked(edu):
    reader, p = edu
    tables = {t["metric"].key: t for t in pages.known_table(p, reader)}
    t = tables["teachers_count"]
    assert t["years"] == [2023, 2024]
    whole, kg, pr = t["rows"]
    assert whole["whole"] and [r["node"].code for r in (kg, pr)] == ["851-kg", "851-pr"]
    assert whole["cells"][1]["value"] == 110 and whole["cells"][1]["preferred"]     # preferred wins
    assert kg["cells"][1]["value"] == 25 and kg["cells"][1]["others"] == 1          # tier A over tier D
    assert t["check"][0] is None                                                   # 2023: primary missing
    assert t["check"][1] == {"sum": 110, "diff_pct": 0.0}
    why = [n for n in t["notes"] if n["node"].code == "P" and n["year"] == 2024][0]
    assert why["why"] == "covers the same scope as the pupils" and why["others"] == [100]
    assert not tables["heads_per_person_year"]["check_any"]                        # a ratio is not summed


def test_the_node_page_shows_it(edu, client):
    reader, p = edu
    client.force_login(reader)
    html = client.get("/industry/economy/P/").content.decode()
    assert "מה ידוע: השלם וחלקיו" in html and "סכום החלקים" in html and "ייחוס" in html
    assert "999" not in html                                                       # only accepted findings
