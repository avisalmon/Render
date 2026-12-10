"""
Django settings for mysite project — production-ready for Render.

See render_django_full_guide.md for the full deployment guide.
"""

import os
from datetime import timedelta
from pathlib import Path

# Load .env file for local development (no-op if file not found)
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-insecure-key")
DEBUG = os.environ.get("DEBUG", "True") == "True"

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [u.strip() for u in os.environ.get("CSRF_TRUSTED_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(",") if u.strip()]

INSTALLED_APPS = [
    "axes",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    "django.contrib.sitemaps",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "allauth.socialaccount.providers.github",
    "rest_framework",
    "app",
    "matazim",
    "ustrip",
    "memz",
    "counter",
    "books",
    "sensorlab",
    "exo",
    "blackjack",
    "improv",
    "crashtech",
    "cohort",
    "dentist",
    "bkm",
    "design3d",
    "gallery",
    "academia360",
    "breakout",
    "industry",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "app.middleware.DefaultHebrewMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "axes.middleware.AxesMiddleware",  # failed sign-ins are counted and locked out (security review, 2026-10-24)
    "mysite.headers.SecurityHeadersMiddleware",
    "app.middleware.OnboardingMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    # improv's gate: a 404 for anyone who is not a player, identical to the
    # site's own. Late on purpose, so the refusal has had everything done to it
    # that a real 404 gets. See improv/middleware.py.
    "improv.middleware.GateMiddleware",
    # /gallery/ runs in the reader's language and only /gallery/ (gallery/middleware.py).
    "gallery.middleware.GalleryLanguageMiddleware",
    # Observes /ustrip/ exceptions and mails Avi; acts on no other path,
    # changes no response. See ustrip/middleware.py.
    "ustrip.middleware.UstripErrorNotifier",
    # Runs /sensorlab/ requests in the language that person chose, and only
    # those. This site is Hebrew-first, and SensorLab is bilingual with the
    # choice stored per profile, so without this Django's own strings
    # (validation errors) come out in the site's language whatever the page
    # says it is. Uses translation.override, so nothing leaks to the next
    # request. See sensorlab/middleware.py.
    "sensorlab.middleware.SensorLabLanguageMiddleware",
    # Runs /exo/ requests in the language that person chose, and only
    # those. exo is bilingual (Hebrew default) on a Hebrew-first site, so
    # without this Django's own strings come out in the site's language
    # inside an English exo page. Uses translation.override, so nothing
    # leaks to the next request. Same shape as SensorLab's.
    "exo.middleware.ExoLanguageMiddleware",
    # Runs /books/ requests in the person's language, direction and theme,
    # and only those. Same shape as exo's. See books/middleware.py.
    "books.middleware.BooksMiddleware",
    "dentist.middleware.TryAsMiddleware",  # after auth and session: reads one session key under /dentist/ (spec Rule 3.7)
]

ROOT_URLCONF = "mysite.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "app.context_processors.site_settings",
                "app.context_processors.first_visit",
                "app.context_processors.community_ctx",
                "app.context_processors.breadcrumbs_ctx",
                "app.context_processors.plausible_events_ctx",
                "app.context_processors.portal_apps",
                # The official apps' shared "more on babook" menu (mysite/more_on_babook.py).
                "mysite.more_on_babook.menu",
            ],
        },
    },
]

WSGI_APPLICATION = "mysite.wsgi.application"

# Persistent disk path on Render. Local fallback uses BASE_DIR.
PERSISTENT_ROOT = Path(os.environ.get("PERSISTENT_ROOT", BASE_DIR))
DATA_DIR = PERSISTENT_ROOT / "data"
MEDIA_DIR = PERSISTENT_ROOT / "media"

# מט״צים entrance-test uploads (spec §4.10, finding P2). A teenager's model is
# their own work and carries their name more often than not, because school work
# is named after the pupil. MEDIA_ROOT is served with no authentication at all,
# so these live outside it and are handed out only by a view that checks who is
# asking (REQ-M.80).
MATAZIM_PRIVATE_DIR = PERSISTENT_ROOT / "matazim_private"
# cohort (docs/cohort): screenshots and course documents, for approved
# participants only, so never under the public MEDIA_ROOT.
COHORT_PRIVATE_DIR = PERSISTENT_ROOT / "cohort_private"
# Screenshots of participants' sites come from a public screenshot service.
# The cohort tests replace it with a fake and never reach the network.
COHORT_SHOTS_ENABLED = os.environ.get("COHORT_SHOTS_ENABLED", "1") == "1"
# gallery (docs/gallery): card pictures, on the persistent disk in the
# app's own folder. Public like the gallery itself, served by gallery.views.file.
GALLERY_FILES_DIR = PERSISTENT_ROOT / "gallery_files"
# The same public screenshot services as cohort; the gallery tests fake them.
GALLERY_SHOTS_ENABLED = os.environ.get("GALLERY_SHOTS_ENABLED", "1") == "1"
# The skill chat's model and its ceiling per chat (docs/gallery, REQ-G.63).
# gpt-6-luna was measured on 2026-11-09 against 4 good and 9 planted-bad skills
# (3 the plain patterns miss): all right, about $0.0002 a reading.
GALLERY_MODEL = os.environ.get("GALLERY_MODEL", "gpt-6-luna")
GALLERY_CHAT_BUDGET = os.environ.get("GALLERY_CHAT_BUDGET", "0.40")
# Signing up is instant, so a ceiling per chat is not a ceiling on the bill
# (methodology 51): one per person and one for the whole gallery, per 24 hours.
GALLERY_PERSON_DAILY_USD = os.environ.get("GALLERY_PERSON_DAILY_USD", "1.00")
GALLERY_SITE_DAILY_USD = os.environ.get("GALLERY_SITE_DAILY_USD", "5.00")
# Who hears about a person blocked from uploading skills (REQ-G.72).
GALLERY_ADMIN_EMAIL = os.environ.get("GALLERY_ADMIN_EMAIL", "avi.salmon@gmail.com")
# design3d (docs/design3d): sketches, STLs and previews, private to their owners.
DESIGN3D_PRIVATE_DIR = PERSISTENT_ROOT / "design3d_private"
# OpenSCAD: on Render the standalone build that build.sh unpacks; on a Windows
# PC a portable OpenSCAD folder at vendor/openscad-win (sketch-to-stl skill).
DESIGN3D_OPENSCAD = os.environ.get("DESIGN3D_OPENSCAD") or str(
    BASE_DIR / "vendor" / ("openscad-win/openscad.com" if os.name == "nt" else "openscad/AppRun"))
DESIGN3D_MODEL = os.environ.get("DESIGN3D_MODEL", "gpt-6.1-terra")
DESIGN3D_DAILY_LIMIT_USD = float(os.environ.get("DESIGN3D_DAILY_LIMIT_USD", "2"))
DESIGN3D_BUILD_TIMEOUT = int(os.environ.get("DESIGN3D_BUILD_TIMEOUT", "90"))
# Saying a message: the phone's own recognition, free. Paid transcription on
# the server only if switched on (Avi, 2026-10-31: "not openAI, waste of tokens").
DESIGN3D_VOICE_PAID = os.environ.get("DESIGN3D_VOICE_PAID", "0") == "1"
# academia360 (docs/academia360): what the institutions submitted to the
# committee, the committee's reviews and letters. Never under MEDIA_ROOT;
# served only by a view that checks the asker's circle.
ACADEMIA360_PRIVATE_DIR = PERSISTENT_ROOT / "academia360_private"
# breakout (docs/breakout): attached printables and covers, handed out by the
# app's own checking view to signed-in people.
BREAKOUT_PRIVATE_DIR = PERSISTENT_ROOT / "breakout_private"
# The agent's door (spec chapter 3): one token, acting as the admin inside
# this app only. Unset means closed. Rotate by changing it in Render.
ACADEMIA360_AGENT_TOKEN = os.environ.get("ACADEMIA360_AGENT_TOKEN", "")
# The account the token acts as (a username or email). Empty: the first
# superuser. The token never creates this account; it must already exist.
ACADEMIA360_AGENT_USER = os.environ.get("ACADEMIA360_AGENT_USER", "")
# industry (docs/industry): the harvest machine on Avi's PC writes through
# the API with this token, acting as the admin inside /industry/ only.
# Unset means closed.
INDUSTRY_AGENT_TOKEN = os.environ.get("INDUSTRY_AGENT_TOKEN", "")
INDUSTRY_AGENT_USER = os.environ.get("INDUSTRY_AGENT_USER", "")
# The submitted files in production: a private bucket of the app's own (the
# Books pattern), else the private folder on the disk. Unset in dev.
ACADEMIA360_GCS_BUCKET = os.environ.get("ACADEMIA360_GCS_BUCKET", "")
ACADEMIA360_GCS_CREDENTIALS_JSON = os.environ.get("ACADEMIA360_GCS_CREDENTIALS_JSON", "")

# REQ-M.84 — the guardian-consent gate, switched off while the site is being
# built. Avi, 2026-09-14: "when sign up, don't force the parents agreement for
# now. We will enable this later. Just have all infrastructure for this but for
# the development of the site ignore it."
#
# Off means off everywhere, this machine and Render alike, because Avi reviews
# in production. What is switched off is the gate and nothing else: the birth
# year, the guardian fields, the consent form, the record of who entered it and
# the policy text all still work, and a consent given today is still stored. The
# only thing that changes is that a member with no consent on file is not
# stopped from joining a leader.
#
# It is one environment variable rather than deleted code precisely so turning
# it back on is not a deploy of new logic, and there is a test that fails if
# anybody deletes the infrastructure while it is off.
MATAZIM_REQUIRE_GUARDIAN_CONSENT = (
    os.environ.get("MATAZIM_REQUIRE_GUARDIAN_CONSENT", "False") == "True"
)
try:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass  # Disk not mounted yet (build phase). Dirs created at runtime.

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": str(DATA_DIR / "db.sqlite3"),
        "OPTIONS": {
            "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA busy_timeout=5000;",
            "transaction_mode": "IMMEDIATE",
        },
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "he"
LANGUAGES = [
    ("he", "Hebrew"),
    ("en", "English"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]
LANGUAGE_COOKIE_NAME = "django_language"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"] if (BASE_DIR / "static").exists() else []

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        # Prod: hashed + compressed (long-cache, cache-busting via manifest).
        # Dev (DEBUG): plain storage so edits to static/ are served live, unhashed,
        # with no collectstatic step or stale-manifest surprises.
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage" if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
}

MEDIA_URL = "/media/"
MEDIA_ROOT = MEDIA_DIR

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 0 if DEBUG else 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

PLAUSIBLE_DOMAIN = os.environ.get("PLAUSIBLE_DOMAIN", "")
WHATSAPP_NUMBER = os.environ.get("WHATSAPP_NUMBER", "")

# ---------------------------------------------------------------------------
# Bunny Stream video CDN (SPR-1.4)
# ---------------------------------------------------------------------------
BUNNY_STREAM_LIBRARY_ID = os.environ.get("BUNNY_STREAM_LIBRARY_ID", "")
BUNNY_STREAM_CDN_HOSTNAME = os.environ.get("BUNNY_STREAM_CDN_HOSTNAME", "iframe.mediadelivery.net")
BUNNY_STREAM_TOKEN_KEY = os.environ.get("BUNNY_STREAM_TOKEN_KEY", "")
BUNNY_API_KEY = os.environ.get("BUNNY_API_KEY", "")
# Account-level API key (bunny.net → Account → API) for billing/bandwidth stats
# (REQ-8.3 live Bunny cost). Distinct from the Stream library key above.
BUNNY_ACCOUNT_API_KEY = os.environ.get("BUNNY_ACCOUNT_API_KEY", "")
# Blended delivery rate $/GB used to cost the real bandwidth pulled from Bunny.
BUNNY_BANDWIDTH_USD_PER_GB = float(os.environ.get("BUNNY_BANDWIDTH_USD_PER_GB", "0.01"))
# GCS Standard storage rate $/GB-month for backups cost (REQ-8.3). Reuses the
# existing GCS_SERVICE_ACCOUNT/GCS_BUCKET env vars to read the real bucket size.
GCS_STORAGE_USD_PER_GB = float(os.environ.get("GCS_STORAGE_USD_PER_GB", "0.020"))

# Shared secret the weekly GitHub Actions cron sends in the X-Backup-Token
# header to trigger an in-process backup (REQ-1.2.4). Empty = endpoint disabled.
BACKUP_TRIGGER_TOKEN = os.environ.get("BACKUP_TRIGGER_TOKEN", "")

# Shared secret the daily GitHub Actions cron sends in the X-Capture-Token header
# to refresh all /admin-dashboard/ data in-process (REQ-8.1.4). Falls back to
# BACKUP_TRIGGER_TOKEN so no new secret has to be provisioned.
CAPTURE_TRIGGER_TOKEN = os.environ.get("CAPTURE_TRIGGER_TOKEN", "")

# ---------------------------------------------------------------------------
# Home Security Relay (Chapter 11 / EPIC-12)
# ---------------------------------------------------------------------------
# The house pushes its event log here over a static bearer token; /home shows it
# to a very small allow-list of people. Every default below is the closed one:
# with nothing configured the API answers 503 and the page 404s.

# Machine token for the house. Render env var, sync: false, never in git.
SECURITY_RELAY_TOKEN = os.environ.get("SECURITY_RELAY_TOKEN", "")

# CSRF middleware runs before any view, so without this a POST to /home/... is
# rejected with 403 while every other probe of a non-existent URL gets 404 -
# which confirms the page exists (REQ-11.2.2). Only the /home prefix is
# special-cased; the rest of the site keeps Django's standard CSRF page.
CSRF_FAILURE_VIEW = "app.security_views.csrf_failure"

# Who may read /home. The owner, plus an optional delegated list (REQ-11.2.1).
# Leave SECURITY_VIEWER_EMAILS empty and this is exactly the home system's
# "exactly one human" rule.
SECURITY_OWNER_EMAIL = os.environ.get("SECURITY_OWNER_EMAIL", "").strip().lower()
SECURITY_VIEWER_EMAILS = [
    e.strip().lower()
    for e in os.environ.get("SECURITY_VIEWER_EMAILS", "").split(",")
    if e.strip()
]

# Web Push (REQ-11.6.9). The PRIVATE key is the credential that lets anyone push
# to these devices, so it lives in a Render env var with sync: false and never in
# git. Generate a pair with `python scripts/gen_vapid.py`.
#
# Empty keys are the correct closed default: /home simply does not offer the
# button, the relay keeps accepting events exactly as before, and nothing warns
# about a feature nobody asked for.
VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "").strip()
VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "").strip()
VAPID_CONTACT_EMAIL = (os.environ.get("VAPID_CONTACT_EMAIL", "").strip()
                       or (f"mailto:{SECURITY_OWNER_EMAIL}"
                           if SECURITY_OWNER_EMAIL else ""))

# Snapshots: small JPEG per event (REQ-11.7). Files on the persistent disk,
# deliberately NOT under MEDIA_ROOT, which is served publicly with no auth.
SECURITY_SNAPSHOTS_ENABLED = os.environ.get("SECURITY_SNAPSHOTS_ENABLED", "1") != "0"
SECURITY_SNAPSHOT_MAX_BYTES = int(os.environ.get("SECURITY_SNAPSHOT_MAX_BYTES", "204800"))
SECURITY_SNAPSHOT_DIR = PERSISTENT_ROOT / "security"
# The Render disk is 1 GB and shared with the site's own SQLite database. This
# module is the first thing here that grows continuously, so the budget is not
# optional. Past it, snapshots stop being written and events keep landing.
SECURITY_SNAPSHOT_BUDGET_MB = int(os.environ.get("SECURITY_SNAPSHOT_BUDGET_MB", "300"))

# How stale the last /state may get before /home shouts about it (REQ-11.6.1).
SECURITY_STALE_MINUTES = int(os.environ.get("SECURITY_STALE_MINUTES", "15"))
# The house is in Israel; TIME_ZONE above is UTC, so display converts.
SECURITY_DISPLAY_TZ = os.environ.get("SECURITY_DISPLAY_TZ", "Asia/Jerusalem")

# Contract limits (relay_api.md §5.1). Over either → 413.
SECURITY_MAX_EVENTS_PER_REQUEST = 200
SECURITY_MAX_BODY_BYTES = 10 * 1024 * 1024

# Django's 2.5 MB default would reject the contract's legitimate 10 MB batch
# before any view ran, and the house would read that as "drop it forever"
# (REQ-11.8.3). Raised just enough to let a full snapshot batch through.
DATA_UPLOAD_MAX_MEMORY_SIZE = 11 * 1024 * 1024

# ---------------------------------------------------------------------------
# GitHub Copilot seat management (SPR-1.6)
# ---------------------------------------------------------------------------
GITHUB_ORG = os.environ.get("GITHUB_ORG", "")
GITHUB_PAT = os.environ.get("GITHUB_PAT", "")
COPILOT_MAX_SEATS = int(os.environ.get("COPILOT_MAX_SEATS", "5"))
COPILOT_GRACE_PERIOD_DAYS = 14
COPILOT_INACTIVITY_WARN_DAYS = 30
COPILOT_INACTIVITY_RECLAIM_DAYS = 60

# ---------------------------------------------------------------------------
# AI Chat / OpenAI (SPR-1.8)
# ---------------------------------------------------------------------------
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
# Admin key (sk-admin-…) with the api.usage.read scope — lets the cost dashboard
# pull real org-wide monthly spend via OpenAI's Costs API. The project key above
# can't read billing. Optional: without it the dashboard shows app-only usage.
OPENAI_ADMIN_KEY = os.environ.get("OPENAI_ADMIN_KEY", "")
OPENAI_DEFAULT_MODEL = os.environ.get("OPENAI_DEFAULT_MODEL", "gpt-4o-mini")

# ---------------------------------------------------------------------------
# Imgflip (memz ACT-Z.5): classic meme templates, via their own captioning
# API rather than memz downloading and re-hosting their template library.
# Empty by default -- memz/imgflip_templates.py runs in "unavailable" mode
# without both set, same shape as OPENAI_API_KEY's stub mode above.
# ---------------------------------------------------------------------------
IMGFLIP_USERNAME = os.environ.get("IMGFLIP_USERNAME", "")
IMGFLIP_PASSWORD = os.environ.get("IMGFLIP_PASSWORD", "")
OPENAI_PREMIUM_MODEL = os.environ.get("OPENAI_PREMIUM_MODEL", "gpt-4o")
# Tiny, cheap model for semantic search (catalog now; site-wide later). gpt-4o-mini
# is already ~$0.15/1M input; swap to gpt-4.1-nano via env to spend even less.
OPENAI_SEARCH_MODEL = os.environ.get("OPENAI_SEARCH_MODEL", "gpt-4o-mini")
OPENAI_DAILY_TOKEN_LIMITS = {
    "member": int(os.environ.get("OPENAI_DAILY_TOKENS_MEMBER", "10000")),
    "base": int(os.environ.get("OPENAI_DAILY_TOKENS_BASE", "50000")),
    "master": int(os.environ.get("OPENAI_DAILY_TOKENS_MASTER", "200000")),
}
OPENAI_MONTHLY_COST_CAP_USD = float(os.environ.get("OPENAI_MONTHLY_COST_CAP_USD", "20.0"))
CHAT_SESSION_TIMEOUT_MINUTES = 30

# ---------------------------------------------------------------------------
# Content safety (app/safety.py) - kill-switches, default on. Both fail OPEN.
# ---------------------------------------------------------------------------
# Image uploads run through OpenAI's FREE omni-moderation endpoint (sexual /
# violence / hate / self-harm). Set to "0" to disable (e.g. to debug uploads).
IMAGE_MODERATION_ENABLED = os.environ.get("IMAGE_MODERATION_ENABLED", "1") != "0"
# Chat/upload text runs through a cheap relevance classifier for the categories
# the free moderation API misses (political, off-topic). Costs a few tokens of
# OPENAI_SEARCH_MODEL per *unique* message (cached). Set "0" to disable.
CONTENT_RELEVANCE_ENABLED = os.environ.get("CONTENT_RELEVANCE_ENABLED", "1") != "0"

# ---------------------------------------------------------------------------
# Course Management API (SPR-2.3)
# ---------------------------------------------------------------------------
# Set this to a strong random secret on production (Render env var).
# Set it in settings_local.py for local dev.
COURSE_MGMT_API_KEY = os.environ.get("COURSE_MGMT_API_KEY", "")

# ---------------------------------------------------------------------------
# Email / Resend (SPR-1.9)
# ---------------------------------------------------------------------------
RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
if RESEND_API_KEY:
    # Use django-anymail's Resend backend (the package actually pinned in
    # requirements.txt). The previous "django_resend.EmailBackend" referenced a
    # package that is NOT installed, so prod email sending would have crashed.
    MAIL_GUARD_INNER_BACKEND = "anymail.backends.resend.EmailBackend"
    ANYMAIL = {
        "RESEND_API_KEY": RESEND_API_KEY,
        "REQUESTS_TIMEOUT": 30,
    }
else:
    MAIL_GUARD_INNER_BACKEND = "django.core.mail.backends.console.EmailBackend"
# Everything outbound goes through the guard: it logs what we send (so the
# Render log can name whatever is burning the Resend quota) and caps how often
# one address can be mailed in a day, which is what a send-loop looks like.
# Set MAIL_PER_RECIPIENT_DAILY_CAP=0 to disable the cap and keep the logging.
EMAIL_BACKEND = "app.mail_guard.GuardedEmailBackend"
# Raised from 10 to 20 (Avi, 2026-09-11). The cap exists to stop a loop, not to
# ration legitimate mail, and מט״צים now sends invitations a site admin may
# reasonably re-send a few times to the same teacher.
MAIL_PER_RECIPIENT_DAILY_CAP = int(os.environ.get("MAIL_PER_RECIPIENT_DAILY_CAP", "20"))
# Verification mail sent from /register/ is capped per client IP: a signup
# burst from one address is a bot spraying, not a class registering.
REGISTER_VERIFY_MAIL_PER_IP_HOUR = int(os.environ.get("REGISTER_VERIFY_MAIL_PER_IP_HOUR", "20"))
REGISTER_VERIFY_MAIL_PER_IP_DAY = int(os.environ.get("REGISTER_VERIFY_MAIL_PER_IP_DAY", "50"))
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "noreply@babook.co.il")
# Where user contact / privacy / support enquiries are delivered (REQ-7.6.1).
# ACT-Avi: set this env var to Avi's real inbox so nothing is lost.
CONTACT_NOTIFY_EMAIL = os.environ.get("CONTACT_NOTIFY_EMAIL", DEFAULT_FROM_EMAIL)
# Where the weekly "backup succeeded" email is delivered (REQ-1.2.4). Defaults to
# the contact inbox; set BACKUP_NOTIFY_EMAIL to Avi's real inbox to receive them.
BACKUP_NOTIFY_EMAIL = os.environ.get("BACKUP_NOTIFY_EMAIL", CONTACT_NOTIFY_EMAIL)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}

LOGIN_REDIRECT_URL = "/babook/"  # the domain opens Books; babook's own sign-in returns here
LOGOUT_REDIRECT_URL = "/babook/"

# Django REST Framework (docs/building_an_app.md Rule 6: every app gets a
# full, documented CRUD API on DRF). Session auth only — this site has no
# API clients outside the browser session; the browsable API (default
# renderer) is the "documented" part, no separate schema generator needed
# for a five-person app. Deny by default; each app's viewsets set their own
# permission (e.g. ustrip's IsFamilyMember).
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    # memz's rate limits on its no-login surfaces (docs/memz/spec.md Rule
    # 12.3.3.7). Scoped throttle classes, not the global anon/user rates,
    # so nothing else on the site is affected.
    "DEFAULT_THROTTLE_RATES": {
        "memz_meme_create_anon": "60/hour",
        "memz_meme_create_user": "60/hour",
        "memz_report": "5/hour",
        "memz_session_create": "10/hour",
        "memz_join_attempt": "30/minute",
    },
}

# ustrip: where an unhandled /ustrip/ error is mailed (ustrip/middleware.py).
# No fallback to DEFAULT_FROM_EMAIL/CONTACT_NOTIFY_EMAIL on purpose — see the
# comment on _recipient() in that file. Unset means no mail is sent, which is
# correct in dev and in any environment nobody has configured this for.
USTRIP_ERROR_NOTIFY = os.environ.get("USTRIP_ERROR_NOTIFY", "")

# ustrip: the shared secret for /ustrip/api/family/, which is the one job that
# could not be done from a chat (granting a family member access). Unset means
# closed — the endpoint then answers only a logged-in superuser. Scoped by the
# code to adding and removing the `family` group and nothing else; see
# ustrip/family_api.py for what it deliberately cannot do. Rotate by changing
# this value in Render; nothing else needs redeploying.
USTRIP_ADMIN_TOKEN = os.environ.get("USTRIP_ADMIN_TOKEN", "")

# מט״צים: the shared secret for /matazim/internal/requests/, which is the one
# job the improvement loop could not do from a chat. נעמי writes requests on the
# site and Avi approves them; the sprint then happens in a conversation that is
# nowhere near a database. Unset means closed — the endpoint then answers only a
# logged-in superuser. Scoped by the code to `Request` rows and three verbs,
# read, decide and record-what-was-built, and to nothing about a student, a
# leader or a user account; see matazim/requests_api.py for the full list of
# what it deliberately cannot do. Rotate by changing this value in Render.
MATAZIM_ADMIN_TOKEN = os.environ.get("MATAZIM_ADMIN_TOKEN", "")

# django-allauth
SITE_ID = 1
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",  # first: it refuses a locked-out attempt before any password check
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]
SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APP": {
            "client_id": os.environ.get("GOOGLE_CLIENT_ID", ""),
            "secret": os.environ.get("GOOGLE_CLIENT_SECRET", ""),
        },
        "SCOPE": ["profile", "email"],
        "AUTH_PARAMS": {"access_type": "online"},
    }
}
SOCIALACCOUNT_LOGIN_ON_GET = True
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*"]
ACCOUNT_EMAIL_VERIFICATION = "none"
# Do not mail addresses we have no account for. allauth's enumeration guard
# otherwise answers every login/reset attempt with an "unknown account" email,
# so a bot posting random addresses makes us mail strangers on demand - that
# burned the whole Resend daily quota (~700 such emails in a week, Jul 2026).
# The redirects are unchanged, so enumeration is still prevented; only the
# outbound mail to non-existent accounts stops.
ACCOUNT_EMAIL_UNKNOWN_ACCOUNTS = False

# Local overrides — not committed, not deployed
try:
    from .settings_local import *  # noqa: F401 F403
except ImportError:
    pass

# Re-wrap last, so the guard is outermost no matter what set EMAIL_BACKEND -
# this block, or a local override file that assigns a backend directly.
if EMAIL_BACKEND != "app.mail_guard.GuardedEmailBackend":
    MAIL_GUARD_INNER_BACKEND = EMAIL_BACKEND
    EMAIL_BACKEND = "app.mail_guard.GuardedEmailBackend"

# counter: the origin printed into the snippet a static site pastes. Always the
# live site, even when generated on a dev server, so a copied snippet never
# points at localhost (docs/counter/spec.md).
COUNTER_PUBLIC_ORIGIN = os.environ.get("COUNTER_PUBLIC_ORIGIN", "https://babook.co.il")

# Books (docs/books/spec.md BK1 §1.6). Images go to Books' own private Google
# Cloud Storage bucket when these are set (ACT-BK.6); unset means the local
# media/books/ folder, which is the dev fallback and is logged as such in prod.
BOOKS_GCS_BUCKET = os.environ.get("BOOKS_GCS_BUCKET", "")
BOOKS_GCS_CREDENTIALS_JSON = os.environ.get("BOOKS_GCS_CREDENTIALS_JSON", "")
# Background jobs run on a thread; this token lets a scheduler re-run anything
# a restart dropped (books/jobs.py). Unset means that endpoint is closed.
BOOKS_JOBS_TOKEN = os.environ.get("BOOKS_JOBS_TOKEN", "")
BOOKS_JOBS_INLINE = False
# Catalogue sources (BK2). Open Library wants a contact in the User-Agent;
# Google Books and the National Library of Israel take optional keys.
BOOKS_CONTACT_EMAIL = os.environ.get("BOOKS_CONTACT_EMAIL", "avi.salmon@gmail.com")
BOOKS_GOOGLE_BOOKS_KEY = os.environ.get("BOOKS_GOOGLE_BOOKS_KEY", "")
BOOKS_NLI_API_KEY = os.environ.get("BOOKS_NLI_API_KEY", "")
# Books: "1" opens every tier's features to everyone (the BK5 pilot). Off since
# BK11 (Avi, 2026-10-20): tiers are enforced; the code "helpavi" opens Plus for 90 days.
BOOKS_PILOT_EVERYONE_ASKS = os.environ.get("BOOKS_PILOT_EVERYONE_ASKS", "0") == "1"
# The pilot's gift (Avi, 2026-10-23): everyone on Pro, until Avi switches it off.
BOOKS_PILOT_GIFT = os.environ.get("BOOKS_PILOT_GIFT", "1") == "1"
BOOKS_BASE_URL = os.environ.get("BOOKS_BASE_URL", "https://babook.co.il")
# Books: find unmatched books on the web as part of a scan, at most this much a day (Avi, 2026-10-20).
BOOKS_WEB_LOOKUP = os.environ.get("BOOKS_WEB_LOOKUP", "1") == "1"
BOOKS_WEB_DAILY_USD = os.environ.get("BOOKS_WEB_DAILY_USD", "2")
# Paid voice transcription for reading notes; off: the phone's own recognition is used (Avi, 2026-10-21).
BOOKS_VOICE_PAID = os.environ.get("BOOKS_VOICE_PAID", "0") == "1"


# ---------------------------------------------------------------------------
# Sign-in brute force (security review, 2026-10-24): ten failed attempts from
# one address for one username lock that pair out for fifteen minutes. Every
# password form on the site goes through django.contrib.auth, so this covers
# the apps' own login pages and /admin/ alike. Tests switch it off (conftest).
# ---------------------------------------------------------------------------
AXES_ENABLED = os.environ.get("AXES_ENABLED", "1") == "1"
AXES_FAILURE_LIMIT = 10
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = [["ip_address", "username"]]
AXES_RESET_ON_SUCCESS = True
AXES_IPWARE_PROXY_COUNT = 1  # Render's proxy sets X-Forwarded-For
AXES_IPWARE_META_PRECEDENCE_ORDER = ["HTTP_X_FORWARDED_FOR", "REMOTE_ADDR"]
