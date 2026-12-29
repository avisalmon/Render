"""The weekly backup copies the apps' private disk folders, never the house snapshots.

Run: pytest tests/test_backup_private_dirs.py -q
"""
import base64
import sqlite3
from io import StringIO
from unittest.mock import patch

import pytest
from django.core.management import call_command

from app.management.commands import backup_db

pytestmark = pytest.mark.django_db

CMD = "app.management.commands.backup_db"


@pytest.fixture()
def disk(tmp_path, settings, monkeypatch):
    """A fake persistent disk: a DB, media, two private folders, house snapshots."""
    db_file = tmp_path / "data" / "db.sqlite3"
    db_file.parent.mkdir()
    conn = sqlite3.connect(str(db_file))
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY)")
    conn.close()
    settings.DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3",
                                      "NAME": str(db_file)}}
    settings.MEDIA_ROOT = str(tmp_path / "media")
    (tmp_path / "media").mkdir()
    for name in backup_db.PRIVATE_BACKUP_SETTINGS:
        setattr(settings, name, tmp_path / name.lower())
    (tmp_path / "design3d_private_dir" / "u1").mkdir(parents=True)
    (tmp_path / "design3d_private_dir" / "u1" / "part.stl").write_bytes(b"solid x")
    (tmp_path / "matazim_private_dir").mkdir()
    (tmp_path / "matazim_private_dir" / "photo.jpg").write_bytes(b"\xff\xd8jpg")
    settings.SECURITY_SNAPSHOT_DIR = tmp_path / "security"
    (tmp_path / "security").mkdir()
    (tmp_path / "security" / "door.jpg").write_bytes(b"\xff\xd8house")
    monkeypatch.setenv("GCS_SERVICE_ACCOUNT", base64.b64encode(b"{}").decode())
    monkeypatch.setenv("GCS_BUCKET", "bk")
    return tmp_path


def _run(existing=None):
    uploads = []
    existing = existing or []

    def fake_upload(session, bucket, path, name):
        uploads.append(name)

    with patch(f"{CMD}._get_gcs_session"), \
         patch(f"{CMD}._delete_old_objects", return_value=0), \
         patch(f"{CMD}._list_objects", side_effect=lambda s, b, prefix: [
             o for o in existing if o["name"].startswith(prefix)]), \
         patch(f"{CMD}._upload_file", side_effect=fake_upload), \
         patch(f"{CMD}.Command._send_success_email"):
        call_command("backup_db", "--skip-videos", stdout=StringIO())
    return uploads


def test_private_folders_are_copied_under_their_own_name(disk):
    uploads = _run()
    assert "private/design3d_private_dir/u1/part.stl" in uploads
    assert "private/matazim_private_dir/photo.jpg" in uploads


def test_house_snapshots_are_never_copied(disk):
    uploads = _run()
    assert not [u for u in uploads if "security" in u or "door.jpg" in u]
    assert "SECURITY_SNAPSHOT_DIR" not in backup_db.PRIVATE_BACKUP_SETTINGS


def test_unchanged_private_files_are_not_uploaded_again(disk):
    existing = [{"name": "private/design3d_private_dir/u1/part.stl", "size": "7"},
                {"name": "private/matazim_private_dir/photo.jpg", "size": "5"}]
    assert not [u for u in _run(existing) if u.startswith("private/")]


def test_listing_reads_every_page():
    pages = [{"items": [{"name": "a"}], "nextPageToken": "p2"}, {"items": [{"name": "b"}]}]

    class Resp:
        def __init__(self, d): self.d = d
        def raise_for_status(self): pass
        def json(self): return self.d

    class Session:
        def __init__(self): self.seen = []
        def get(self, url, params=None):
            self.seen.append(params.get("pageToken"))
            return Resp(pages[len(self.seen) - 1])

    s = Session()
    assert [o["name"] for o in backup_db._list_objects(s, "bk", "media/")] == ["a", "b"]
    assert s.seen == [None, "p2"]
