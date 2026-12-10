"""IN-4.2: the home is the atlas cover sheet: the survey's state in one line,
the professions map, and a card per section with its live numbers."""
import pytest
from django.contrib.auth.models import User

from industry.models import Member, Profession

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    Profession.objects.create(code="2", name_he="בעלי מקצועות חופשיים", origin="isco")
    return dict(avi=avi, reader=reader)


def test_home_is_the_cover_with_every_section(client, w):
    client.force_login(w["reader"])
    html = client.get("/industry/").content.decode()
    for part in ["הסקר עוד לא התחיל", 'id="parcels"', "/industry/gaps/", "/industry/ai/", "/industry/professions/",
                 "/industry/economy/", "/industry/questions/"]:
        assert part in html, part
    assert "/industry/harvest/" not in html


def test_the_admin_also_sees_the_board_card(client, w):
    client.force_login(w["avi"])
    html = client.get("/industry/").content.decode()
    assert "/industry/harvest/" in html and "שקטה" in html  # the machine's state on the card
