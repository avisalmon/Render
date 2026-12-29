"""
Django management command: backup_db

Full disaster-recovery backup to Google Cloud Storage:
- SQLite database (WAL checkpoint + .backup API)
- Media files (incremental sync)
- The apps' private folders on the disk (incremental sync, under private/;
  the home security snapshots are never copied)
- Bunny Stream video catalog (metadata export for re-download)
- Retention: deletes DB backups older than 30 days
- Requires GCS_SERVICE_ACCOUNT env var (base64-encoded service account JSON)
  and GCS_BUCKET env var (GCS bucket name)
"""
import base64
import json
import os
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

GCS_API = "https://storage.googleapis.com/storage/v1"
GCS_UPLOAD = "https://storage.googleapis.com/upload/storage/v1"


def _get_gcs_session(credentials_json):
    """Build an authorized requests.Session for GCS API."""
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    creds = service_account.Credentials.from_service_account_info(
        credentials_json,
        scopes=["https://www.googleapis.com/auth/devstorage.read_write"],
    )
    return AuthorizedSession(creds)


def _upload_file(session, bucket, filepath, object_name):
    """Upload a file to GCS bucket. Returns object name."""
    with open(filepath, "rb") as f:
        resp = session.post(
            f"{GCS_UPLOAD}/b/{bucket}/o",
            params={"uploadType": "media", "name": object_name},
            data=f,
            headers={"Content-Type": "application/octet-stream"},
        )
    resp.raise_for_status()
    return resp.json().get("name")


def _list_objects(session, bucket, prefix):
    """List every object in the bucket with the given prefix (all pages: GCS
    returns at most 1000 per page, and missing some made unchanged files look new)."""
    items, token = [], None
    while True:
        params = {"prefix": prefix}
        if token:
            params["pageToken"] = token
        resp = session.get(f"{GCS_API}/b/{bucket}/o", params=params)
        resp.raise_for_status()
        data = resp.json()
        items.extend(data.get("items", []))
        token = data.get("nextPageToken")
        if not isinstance(token, str) or not token:
            return items


# The apps' private folders on the disk that the weekly backup copies. The home
# security snapshots are left out on purpose: babook keeps no copy of its own of
# what the house sends (the relay contract), so they are never backed up.
PRIVATE_BACKUP_SETTINGS = (
    "MATAZIM_PRIVATE_DIR", "COHORT_PRIVATE_DIR", "GALLERY_FILES_DIR",
    "DESIGN3D_PRIVATE_DIR", "ACADEMIA360_PRIVATE_DIR", "BREAKOUT_PRIVATE_DIR",
)


def private_backup_dirs():
    """The private folders to back up, from settings (missing settings skipped)."""
    return [getattr(settings, n) for n in PRIVATE_BACKUP_SETTINGS if getattr(settings, n, None)]


def _delete_old_objects(session, bucket, prefix, max_age_days):
    """Delete objects older than max_age_days with given prefix."""
    from urllib.parse import quote

    cutoff = datetime.now(timezone.utc) - timedelta(days=max_age_days)
    objects = _list_objects(session, bucket, prefix)
    deleted = 0
    for obj in objects:
        created = datetime.fromisoformat(obj["timeCreated"].replace("Z", "+00:00"))
        if created < cutoff:
            name_encoded = quote(obj["name"], safe="")
            session.delete(f"{GCS_API}/b/{bucket}/o/{name_encoded}").raise_for_status()
            deleted += 1
    return deleted


class Command(BaseCommand):
    help = "Back up database, media, and video catalog to Google Cloud Storage"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be done without actually uploading",
        )
        parser.add_argument(
            "--retention-days",
            type=int,
            default=30,
            help="Delete DB backups older than N days (default 30)",
        )
        parser.add_argument(
            "--skip-media",
            action="store_true",
            help="Skip media file sync",
        )
        parser.add_argument(
            "--skip-videos",
            action="store_true",
            help="Skip Bunny video catalog export",
        )

    def _get_session(self):
        """Get authenticated GCS session from env var."""
        creds_b64 = os.environ.get("GCS_SERVICE_ACCOUNT", "")
        if not creds_b64:
            raise CommandError(
                "GCS_SERVICE_ACCOUNT env var not set. "
                "Base64-encode the service account JSON key and set it."
            )
        creds_json = json.loads(base64.b64decode(creds_b64))
        return _get_gcs_session(creds_json)

    def _get_bucket(self):
        """Get target GCS bucket name from env var."""
        bucket = os.environ.get("GCS_BUCKET", "")
        if not bucket:
            raise CommandError("GCS_BUCKET env var not set.")
        return bucket

    def _backup_database(self, db_path, tmpdir, session, bucket, dry_run, retention_days):
        """Back up SQLite database with WAL checkpoint."""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"db_backup_{timestamp}.sqlite3"
        backup_path = Path(tmpdir) / backup_filename

        self.stdout.write(f"Creating DB backup: {backup_filename}")
        conn = sqlite3.connect(db_path)
        try:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            backup_conn = sqlite3.connect(str(backup_path))
            conn.backup(backup_conn)
            backup_conn.close()
        finally:
            conn.close()

        backup_size = backup_path.stat().st_size
        self.stdout.write(f"  Database size: {backup_size:,} bytes")

        if dry_run:
            self.stdout.write(self.style.SUCCESS(
                f"  [DRY RUN] Would upload {backup_filename}"
            ))
            return

        _upload_file(session, bucket, backup_path, f"db/{backup_filename}")
        self.stdout.write(self.style.SUCCESS(f"  Uploaded db/{backup_filename}"))

        # Permanent monthly snapshot: keep exactly one per calendar month under a
        # separate prefix that retention never touches (REQ-1.2.4). The first
        # backup of each month creates it; later runs that month leave it alone.
        ym = f"{timestamp[:4]}-{timestamp[4:6]}"
        monthly_name = f"monthly/db_{ym}.sqlite3"
        monthly_new = False
        if _list_objects(session, bucket, monthly_name):
            self.stdout.write(f"  Monthly snapshot already kept for {ym} ({monthly_name})")
        else:
            _upload_file(session, bucket, backup_path, monthly_name)
            self.stdout.write(self.style.SUCCESS(
                f"  Saved permanent monthly snapshot {monthly_name}"))
            monthly_new = True

        # Retention - only prunes the rolling db/db_backup_* objects, never monthly/.
        deleted = _delete_old_objects(session, bucket, "db/db_backup_", retention_days)
        if deleted:
            self.stdout.write(f"  Deleted {deleted} old rolling backup(s)")
        return {"object": f"db/{backup_filename}", "size": backup_size,
                "monthly_name": monthly_name, "monthly_new": monthly_new}

    def _sync_dir(self, root, prefix, session, bucket, dry_run):
        """Incrementally sync one folder to GCS under `prefix/` - only upload files
        that are new or whose size changed since the last backup (REQ-1.2.4).
        Unchanged objects are left in place, so a weekly run only ships the delta."""
        root = Path(root)
        if not root.exists():
            self.stdout.write(f"  {prefix}: folder does not exist, skipping")
            return None

        files = [f for f in root.rglob("*") if f.is_file()]

        # {object_name: size} already in the bucket, so we skip unchanged files
        # instead of re-uploading everything every run.
        existing = {}
        if not dry_run:
            for obj in _list_objects(session, bucket, f"{prefix}/"):
                existing[obj["name"]] = int(obj.get("size") or 0)

        to_upload = []
        for f in files:
            object_name = f"{prefix}/{f.relative_to(root).as_posix()}"
            if existing.get(object_name) == f.stat().st_size:
                continue  # already backed up, unchanged
            to_upload.append((f, object_name))

        skipped = len(files) - len(to_upload)
        self.stdout.write(
            f"  {prefix}: {len(files)} files, {len(to_upload)} new or changed, {skipped} unchanged")
        if dry_run:
            return {"uploaded": 0, "skipped": skipped, "found": len(files)}

        for f, object_name in to_upload:
            _upload_file(session, bucket, f, object_name)
        return {"uploaded": len(to_upload), "skipped": skipped, "found": len(files)}

    def _backup_media(self, session, bucket, dry_run):
        """The public media/ folder."""
        return self._sync_dir(settings.MEDIA_ROOT, "media", session, bucket, dry_run)

    def _backup_private(self, session, bucket, dry_run):
        """The apps' private folders on the disk, each under its own folder name
        in the bucket (private/<folder>/...). The bucket is private, like them."""
        result = {}
        for root in private_backup_dirs():
            name = Path(root).name
            r = self._sync_dir(root, f"private/{name}", session, bucket, dry_run)
            if r is not None:
                result[name] = r
        return result

    def _backup_video_catalog(self, tmpdir, session, bucket, dry_run):
        """Export Bunny video catalog (metadata for disaster recovery)."""
        from app.models import Course

        catalog = {
            "exported_at": datetime.utcnow().isoformat(),
            "bunny_library_id": settings.BUNNY_STREAM_LIBRARY_ID,
            "bunny_cdn_hostname": settings.BUNNY_STREAM_CDN_HOSTNAME,
            "courses": [],
        }

        for course in Course.objects.prefetch_related("videos").all():
            course_data = {
                "title": course.title,
                "slug": course.slug,
                "videos": [],
            }
            for video in course.videos.order_by("lesson_order"):
                course_data["videos"].append({
                    "title": video.title,
                    "bunny_video_id": video.bunny_video_id,
                    "lesson_order": video.lesson_order,
                    "is_free_preview": video.is_free_preview,
                })
            catalog["courses"].append(course_data)

        catalog_path = Path(tmpdir) / "video_catalog.json"
        catalog_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False))

        video_count = sum(len(c["videos"]) for c in catalog["courses"])
        self.stdout.write(f"  Video catalog: {len(catalog['courses'])} courses, {video_count} videos")

        if dry_run:
            self.stdout.write(self.style.SUCCESS(
                "  [DRY RUN] Would upload video_catalog.json"
            ))
            return

        _upload_file(session, bucket, catalog_path, "video_catalog.json")
        self.stdout.write(self.style.SUCCESS("  Video catalog uploaded"))
        return {"courses": len(catalog["courses"]), "videos": video_count}

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        retention_days = options["retention_days"]
        skip_media = options["skip_media"]
        skip_videos = options["skip_videos"]

        db_path = settings.DATABASES["default"]["NAME"]
        if not Path(db_path).exists():
            raise CommandError(f"Database not found: {db_path}")

        session = None
        bucket = None
        if not dry_run:
            session = self._get_session()
            bucket = self._get_bucket()

        summary = {}
        with tempfile.TemporaryDirectory() as tmpdir:
            # 1. Database backup
            self.stdout.write(self.style.MIGRATE_HEADING("=== Database backup ==="))
            summary["db"] = self._backup_database(
                db_path, tmpdir, session, bucket, dry_run, retention_days)

            # 2. Media files
            if not skip_media:
                self.stdout.write(self.style.MIGRATE_HEADING("=== Media files ==="))
                summary["media"] = self._backup_media(session, bucket, dry_run)
                self.stdout.write(self.style.MIGRATE_HEADING("=== Private app folders ==="))
                summary["private"] = self._backup_private(session, bucket, dry_run)

            # 3. Video catalog
            if not skip_videos:
                self.stdout.write(self.style.MIGRATE_HEADING("=== Video catalog ==="))
                summary["catalog"] = self._backup_video_catalog(tmpdir, session, bucket, dry_run)

            if not dry_run:
                self._write_marker()
                self._send_success_email(summary, bucket)
            self.stdout.write(self.style.SUCCESS("\nBackup complete."))

    def _write_marker(self):
        """Record this successful backup so the dashboard's 'backup age' works
        (read by app.dashboard.metrics._last_backup_marker)."""
        marker = os.path.join(os.path.dirname(str(settings.MEDIA_ROOT)), ".last_backup")
        try:
            with open(marker, "w", encoding="utf-8") as fh:
                fh.write(datetime.now(timezone.utc).isoformat())
        except OSError as exc:
            self.stdout.write(self.style.WARNING(f"  Could not write backup marker: {exc}"))

    def _send_success_email(self, summary, bucket):
        """Email a 'backup succeeded' summary with links to the bucket (REQ-1.2.4).

        Recipient is BACKUP_NOTIFY_EMAIL (falls back to CONTACT_NOTIFY_EMAIL /
        DEFAULT_FROM_EMAIL). Never raises - a mail hiccup must not fail a good
        backup. Failures are already covered by the GitHub Actions run going red.
        """
        from django.core.mail import send_mail

        recipient = (
            getattr(settings, "BACKUP_NOTIFY_EMAIL", "")
            or getattr(settings, "CONTACT_NOTIFY_EMAIL", "")
            or getattr(settings, "DEFAULT_FROM_EMAIL", "")
        )
        if not recipient:
            self.stdout.write("  No BACKUP_NOTIFY_EMAIL set - skipping success email")
            return

        console = f"https://console.cloud.google.com/storage/browser/{bucket}"
        db = summary.get("db") or {}
        media = summary.get("media") or {}
        cat = summary.get("catalog") or {}
        db_mb = (db.get("size", 0) or 0) / (1024 ** 2)
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

        monthly_name = db.get("monthly_name")
        monthly_line = None
        if monthly_name:
            tag = "new this run" if db.get("monthly_new") else "already kept"
            monthly_line = f"  Monthly:   {monthly_name}  (permanent, {tag})"

        lines = [
            f"The babook backup completed successfully at {ts}.",
            "",
            f"  Database:  {db.get('object', '(skipped)')}  ({db_mb:.1f} MB)",
            monthly_line,
            f"  Media:     {media.get('uploaded', 0)} uploaded, {media.get('skipped', 0)} unchanged",
            *[f"  Private:   {name}: {r['uploaded']} uploaded, {r['skipped']} unchanged"
              for name, r in (summary.get("private") or {}).items()],
            f"  Catalog:   {cat.get('courses', 0)} courses, {cat.get('videos', 0)} videos",
            "",
            "View / download the backups (sign in with the project's Google account):",
            f"  All files:  {console}",
            f"  Databases:  {console}/db",
            f"  Monthly:    {console}/monthly",
            "",
            "Rolling backups older than 30 days are pruned automatically; the",
            "monthly snapshot under monthly/ is kept permanently.",
            "",
            "- babook backup",
        ]
        body = "\n".join(line for line in lines if line is not None)
        try:
            send_mail(
                f"✅ babook backup succeeded - {ts}",
                body,
                getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@babook.co.il"),
                [recipient],
                fail_silently=False,
            )
            self.stdout.write(self.style.SUCCESS(f"  Success email sent to {recipient}"))
        except Exception as exc:  # noqa: BLE001 - email must not fail a good backup
            self.stdout.write(self.style.WARNING(f"  Could not send success email: {exc}"))
