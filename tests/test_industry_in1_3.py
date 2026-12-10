"""IN-1.3: evidence and taxonomy (data model sections 2, 3, 14).

The two trees, the dimensions, sources and findings, with the rules that
keep findings honest: a source or a stated judgement; never edited once
accepted, only superseded; one preferred per subject; a domain expert
judges inside their field only."""
import pytest
from django.contrib.auth.models import User

from industry.models import (ChangeLog, DomainScope, EconomyNode, Finding, Level, Member, MetricKind,
                             Profession, Source)

pytestmark = pytest.mark.django_db
J = "application/json"


@pytest.fixture
def w(db):
    avi = User.objects.create_user("avi@example.com", "avi@example.com", "x", is_superuser=True)
    expert = User.objects.create_user("e@example.com", "e@example.com", "x")
    reader = User.objects.create_user("r@example.com", "r@example.com", "x")
    em = Member.objects.create(user=expert, level=Member.DOMAIN_EXPERT)
    Member.objects.create(user=reader, level=Member.READER)
    p2 = Profession.objects.create(code="2", name_en="Professionals", origin="isco")
    p21 = Profession.objects.create(code="21", parent=p2, name_en="Science and engineering professionals", origin="isco")
    p2142 = Profession.objects.create(code="2142", parent=p21, name_en="Civil engineers", origin="isco")
    tunnel = Profession.objects.create(code="2142.01", parent=p2142, name_he="מהנדס מנהור")
    p22 = Profession.objects.create(code="22", parent=p2, name_en="Health professionals", origin="isco")
    h = EconomyNode.objects.create(code="H", name_en="Transportation and storage", origin="isic", kind="section")
    metro = EconomyNode.objects.create(code="H.metro", parent=h, name_he="מטרו", kind="program")
    q = EconomyNode.objects.create(code="Q", name_en="Health", origin="isic", kind="section")
    DomainScope.objects.create(member=em, node=h)
    src = Source.objects.create(kind="consultant", title="KPMG report", tier="C")
    emp = MetricKind.objects.create(key="employed_count", name_he="מועסקים", unit="people")
    return dict(avi=avi, expert=expert, reader=reader, tunnel=tunnel, p2142=p2142, p2=p2, p22=p22,
                h=h, metro=metro, q=q, src=src, emp=emp)


def test_tree_depth_and_within(w):
    assert w["tunnel"].depth == 3
    assert w["tunnel"].is_within(w["p2"])
    assert not w["p22"].is_within(w["p2142"])
    assert w["metro"].is_within(w["h"])


def test_profession_codes_are_unique(w):
    from django.db import IntegrityError
    with pytest.raises(IntegrityError):
        Profession.objects.create(code="2142")


def test_every_model_has_its_api(client, w):
    client.force_login(w["avi"])
    for name in ["professions", "nodes", "findings", "levels", "regions", "study-fields", "skills",
                 "population-groups", "sources", "metric-kinds", "tasks", "batches", "profession-skills"]:
        r = client.get(f"/industry/api/{name}/")
        assert r.status_code == 200, name


def test_tree_api_filters_by_parent_and_code(client, w):
    client.force_login(w["reader"])
    roots = client.get("/industry/api/professions/?parent=root").json()
    assert [p["code"] for p in roots] == ["2"]
    kids = client.get(f"/industry/api/professions/?parent={w['p2'].pk}").json()
    assert sorted(p["code"] for p in kids) == ["21", "22"]
    assert client.get("/industry/api/professions/?code=2142").json()[0]["name_en"] == "Civil engineers"


def test_a_node_cannot_move_under_itself(client, w):
    client.force_login(w["avi"])
    r = client.patch(f"/industry/api/nodes/{w['h'].pk}/", {"parent": w["metro"].pk}, content_type=J)
    assert r.status_code == 400


def _finding(w, **kw):
    d = {"metric": w["emp"].pk, "profession": w["p2142"].pk, "node": w["h"].pk, "value": 1200,
         "year_from": 2023, "source": w["src"].pk, "locator": "p. 21"}
    d.update(kw)
    return d


def test_a_finding_needs_a_source_or_a_stated_judgement(client, w):
    client.force_login(w["avi"])
    r = client.post("/industry/api/findings/", _finding(w, source=None), content_type=J)
    assert r.status_code == 400
    r = client.post("/industry/api/findings/", _finding(w, source=None, judgement=True), content_type=J)
    assert r.status_code == 400
    r = client.post("/industry/api/findings/", _finding(w, source=None, judgement=True,
                                                        assumption="like the metro in Tel Aviv"), content_type=J)
    assert r.status_code == 201


def test_accepted_finding_is_never_edited_only_judged(client, w):
    client.force_login(w["avi"])
    pk = client.post("/industry/api/findings/", _finding(w, status="accepted"), content_type=J).json()["id"]
    r = client.patch(f"/industry/api/findings/{pk}/", {"value": 999}, content_type=J)
    assert r.status_code == 400
    assert Finding.objects.get(pk=pk).value == 1200
    new = client.post("/industry/api/findings/", _finding(w, value=1300, status="accepted"), content_type=J).json()["id"]
    r = client.patch(f"/industry/api/findings/{pk}/", {"status": "superseded", "superseded_by": new}, content_type=J)
    assert r.status_code == 200
    assert Finding.objects.get(pk=pk).superseded_by_id == new


def test_one_preferred_per_subject(client, w):
    client.force_login(w["avi"])
    a = client.post("/industry/api/findings/", _finding(w, preferred=True), content_type=J).json()["id"]
    b = client.post("/industry/api/findings/", _finding(w, value=1500, preferred=True,
                                                        preferred_reason="newer"), content_type=J).json()["id"]
    assert not Finding.objects.get(pk=a).preferred
    assert Finding.objects.get(pk=b).preferred


def test_domain_expert_judges_inside_their_field_only(client, w):
    client.force_login(w["expert"])
    r = client.post("/industry/api/findings/", _finding(w, node=w["metro"].pk), content_type=J)
    assert r.status_code == 201
    r = client.post("/industry/api/findings/", _finding(w, node=w["q"].pk), content_type=J)
    assert r.status_code == 403
    out = Finding.objects.create(metric=w["emp"], node=w["q"], value=5, source=w["src"])
    assert client.patch(f"/industry/api/findings/{out.pk}/", {"status": "rejected"}, content_type=J).status_code == 403
    # and nothing else is theirs to write
    assert client.post("/industry/api/sources/", {"kind": "academic", "title": "x"}, content_type=J).status_code == 403


def test_reader_reads_only(client, w):
    client.force_login(w["reader"])
    assert client.get("/industry/api/findings/").status_code == 200
    assert client.post("/industry/api/findings/", _finding(w), content_type=J).status_code == 403


def test_finding_writes_are_logged_with_the_actor(client, w):
    client.force_login(w["avi"])
    pk = client.post("/industry/api/findings/", _finding(w), content_type=J).json()["id"]
    f = Finding.objects.get(pk=pk)
    assert f.recorded_by == w["avi"] and f.actor_kind == ChangeLog.PERSON
    assert ChangeLog.objects.filter(model="Finding", row=str(pk), action="create").exists()


def test_levels_are_ordered(w):
    Level.objects.create(key="master", name_he="תואר שני", order=5)
    Level.objects.create(key="worker", name_he="עובד", order=1)
    assert [l.key for l in Level.objects.all()] == ["worker", "master"]
