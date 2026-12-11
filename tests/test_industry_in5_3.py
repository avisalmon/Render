"""IN-5.3: where an institution is strong: per field, its share of the
country's graduates in the field against its share of all graduates; it
waits honestly until Academia360 has counts."""
import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from industry import pages
from industry.models import (
    A360Institution,
    Finding,
    Member,
    MetricKind,
    ProgramMapping,
    Source,
    StudyField,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    Member.objects.create(user=reader, level=Member.READER)
    a = A360Institution.objects.create(a360_id="1", slug="tech", name_he="הטכניון", kind="university", active=True,
                                     pulled_at=timezone.now())
    b = A360Institution.objects.create(a360_id="2", slug="other", name_he="אחרת", kind="university", active=True,
                                     pulled_at=timezone.now())
    eng = StudyField.objects.create(code="engineering", name_he="הנדסה ואדריכלות")
    law = StudyField.objects.create(code="law", name_he="משפטים")
    return dict(reader=reader, a=a, b=b, eng=eng, law=law)


def program(w, inst, field, pid, graduates=None):
    ProgramMapping.objects.create(a360_institution=inst.a360_id, a360_program=pid, study_field=field,
                                  program_name=pid, judgement=True, assumption="field")
    if graduates is not None:
        metric, _ = MetricKind.objects.get_or_create(key="graduates", defaults={"name_he": "בוגרים",
                                                                                 "unit": "people"})
        src, _ = Source.objects.get_or_create(title="Academia360", defaults={"kind": "academia360", "tier": "A"})
        Finding.objects.create(metric=metric, a360_program=pid, value=graduates, source=src, year_from=2024,
                               status=Finding.ACCEPTED, locator="api")


def test_waiting_until_there_are_counts(client, w):
    program(w, w["a"], w["eng"], "p1")
    assert pages.strength(w["a"])["waiting"] is True
    client.force_login(w["reader"])
    page = client.get("/industry/institutions/1/").content.decode()
    assert "data-strength" in page and "מחכה למספרי בוגרים" in page


def test_the_share_of_each_field_against_the_share_of_all(client, w):
    program(w, w["a"], w["eng"], "p1", 600)      # here: 600 engineers, 100 lawyers
    program(w, w["a"], w["law"], "p2", 100)
    program(w, w["b"], w["eng"], "p3", 400)      # elsewhere: 400 engineers, 900 lawyers
    program(w, w["b"], w["law"], "p4", 900)
    s = pages.strength(w["a"])
    assert s["overall"] == 35.0                  # 700 of 2,000
    eng, law = s["rows"]
    assert (eng["field"].code, eng["share"], eng["ratio"]) == ("engineering", 60.0, 1.71)
    assert (law["field"].code, law["share"], law["ratio"]) == ("law", 10.0, 0.29)
    client.force_login(w["reader"])
    page = client.get("/industry/institutions/1/").content.decode()
    assert "1.71" in page and "35.0%" in page
