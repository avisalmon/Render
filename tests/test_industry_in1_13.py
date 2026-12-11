"""IN-1.13: Hebrew names for the trees, by two doors: a harvest batch that
names its source, or the bureau's classification file through a command.
Only empty names are filled; a name a person wrote stays."""
import pytest
from django.contrib.auth.models import User
from django.core.management import call_command

from industry import landing
from industry.models import ChangeLog, EconomyNode, Profession

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    Profession.objects.create(code="2142", origin="isco", name_en="Civil engineers")
    Profession.objects.create(code="2611", origin="isco", name_he="עורכי דין (ידני)")
    EconomyNode.objects.create(code="F", origin="isic", kind="section", name_en="Construction")
    return dict(avi=avi)


def test_a_batch_fills_empty_names_only(w):
    res = landing.land({
        "sources": [{"ref": "s1", "title": "סיווג משלחי יד 2011", "kind": "official_statistics",
                     "url": "https://example.org/isco.pdf"}],
        "names": [
            {"tree": "profession", "code": "2142", "name_he": "מהנדסי בניין", "source": "s1", "locator": "p. 40"},
            {"tree": "profession", "code": "2611", "name_he": "עורכי דין", "source": "s1", "locator": "p. 70"},
            {"tree": "node", "code": "F", "name_he": "בינוי", "source": "s1", "locator": "p. 3"},
            {"tree": "node", "code": "Z", "name_he": "?", "source": "s1", "locator": "p. 3"},
            {"tree": "profession", "code": "2142", "name_he": "x", "source": "s1", "locator": ""},
        ],
    }, w["avi"])
    assert res["names"] == 2 and len(res["rejected"]) == 2
    assert Profession.objects.get(code="2142").name_he == "מהנדסי בניין"
    assert Profession.objects.get(code="2611").name_he == "עורכי דין (ידני)"
    assert EconomyNode.objects.get(code="F").name_he == "בינוי"
    log = ChangeLog.objects.get(model="Profession", field="name_he")
    assert log.new == "מהנדסי בניין" and "סיווג משלחי יד 2011, p. 40" in log.reason


def test_the_command_reads_the_file(w, tmp_path, capsys):
    f = tmp_path / "isco.csv"
    f.write_text("סמל,שם\n2142,מהנדסי בניין\n2611,עורכי דין\n9999,לא קיים\n", encoding="utf-8-sig")
    call_command("industry_names", str(f), tree="profession", source="סיווג משלחי יד 2011", code_col="סמל",
                 name_col="שם", dry_run=True)
    assert "would fill 1, kept 1 named by hand, 1 codes not in the tree" in capsys.readouterr().out
    assert Profession.objects.get(code="2142").name_he == ""
    call_command("industry_names", str(f), tree="profession", source="סיווג משלחי יד 2011", code_col="סמל",
                 name_col="שם")
    assert Profession.objects.get(code="2142").name_he == "מהנדסי בניין"
    assert ChangeLog.objects.get(model="Profession", field="name_he").actor_kind == ChangeLog.IMPORT
