"""The admin dashboard measures the Render disk and warns before it fills (2026-12-11).

The disk holds SQLite plus every app's files. The dashboard used to show only the
database and media/, so the private folders (design3d, matazim, gallery...) were
invisible. Now: total / used / % of the disk, every top-level folder on it, and an
alert at 50%.
"""

import pytest
from django.contrib.auth.models import User
from django.test import override_settings


def _fill(path, nbytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * nbytes)


@pytest.fixture
def own_disk(tmp_path):
    """A PERSISTENT_ROOT that is not the repo: what Render's /var/data looks like."""
    root = tmp_path / "var_data"
    _fill(root / "data" / "db.sqlite3", 5000)
    _fill(root / "media" / "avatars" / "a.png", 2000)
    _fill(root / "design3d_private" / "u1" / "part.stl", 9000)
    # a folder no setting names: a future app's. It must still be counted.
    _fill(root / "newapp_files" / "f.bin", 3000)
    with override_settings(PERSISTENT_ROOT=root, MEDIA_ROOT=root / "media"):
        yield root


def test_every_folder_on_the_disk_is_listed_largest_first(own_disk):
    from app.dashboard.metrics import disk_usage

    d = disk_usage()
    assert d["disk_folders"] == [
        ("design3d_private", 9000),
        ("data", 5000),
        ("newapp_files", 3000),
        ("media", 2000),
    ]
    assert d["disk_total_bytes"] and d["disk_used_bytes"]
    assert 0 < d["disk_used_pct"] <= 100


def test_in_dev_the_drive_is_not_reported_as_the_disk(settings):
    from app.dashboard.metrics import disk_usage

    settings.PERSISTENT_ROOT = settings.BASE_DIR
    d = disk_usage()
    assert d["disk_used_pct"] is None
    assert d["disk_total_bytes"] is None
    # only the known folders, never a walk of the whole repo
    assert all(name != "env" and name != ".git" for name, _ in d["disk_folders"])


@pytest.mark.django_db
def test_disk_alert_fires_at_half_full_and_says_what_to_do(monkeypatch):
    from app.dashboard import alerts
    from app.models import AlertEvent

    User.objects.create_superuser("boss", "boss@example.com", "pw")
    monkeypatch.setattr(alerts, "_disk_used_pct", lambda: 61.0)
    created = alerts.evaluate_alerts(spend_total=0, engagement={"open_reports": 0})
    disk = [e for e in created if e.rule_key == "disk_used_pct"]
    assert len(disk) == 1
    assert disk[0].threshold == 50.0
    assert "61% full" in disk[0].message and "sizeGB" in disk[0].message
    assert AlertEvent.objects.filter(rule_key="disk_used_pct", dismissed_at__isnull=True).count() == 1


@pytest.mark.django_db
def test_disk_alert_is_quiet_below_half(monkeypatch):
    from app.dashboard import alerts

    monkeypatch.setattr(alerts, "_disk_used_pct", lambda: 49.9)
    created = alerts.evaluate_alerts(spend_total=0, engagement={"open_reports": 0},
                                     notify_admins=False)
    assert not [e for e in created if e.rule_key == "disk_used_pct"]


@pytest.mark.django_db
def test_dashboard_shows_the_disk_card_with_its_folders(client, own_disk):
    boss = User.objects.create_superuser("boss", "boss@example.com", "pw")
    client.force_login(boss)
    r = client.get("/admin-dashboard/")
    assert r.status_code == 200
    html = r.content.decode()
    start = html.index("data-disk>")
    card = html[start:html.index("</section>", start)]
    assert "הדיסק של Render" in html[html.rindex("<div", 0, start):start + 400]
    for name in ("design3d_private", "data", "newapp_files", "media"):
        assert f"<code dir=\"ltr\">{name}</code>" in card
    assert "%)" in card  # "X of Y (Z%)" on the server's own disk
