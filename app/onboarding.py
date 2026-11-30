"""
First-time experience (EPIC-5, REQ-5.2 / 5.6).

First-touch intent capture for anonymous visitors, entry classification,
signup attribution, and the deterministic taxonomy recommender (DEC-32).

The post-signup questionnaire (/welcome/: basics form + AI welcome chat) was
retired on 2026-11-30 at Avi's word: a person who signs up or signs in, in
any app, goes straight to where they were heading. /welcome/ only redirects.
"""
import re

from django.utils import timezone

from .taxonomy import TRAINING_TAXONOMY, build_catalog

FIRST_TOUCH_KEY = "first_touch"
ENTRY_EVENT_KEY = "entry_event_pending"

UTM_KEYS = ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term")

# Paths that never count as a "first touch" page
_SKIP_PREFIXES = (
    "/static/", "/media/", "/api/", "/admin/", "/healthz", "/favicon",
    "/robots", "/sitemap", "/accounts/", "/join/", "/welcome/", "/stripe/",
)

_COURSE_DETAIL_RE = re.compile(r"^/courses/(?!topic/)([\w-]+)/$")
_LESSON_RE = re.compile(r"^/courses?/([\w-]+)/lesson/\d+/$")


def classify_entry(path):
    """REQ-5.2.2: (entry_type, course_slug). Types:
    home / course / lesson_locked / corporate / other."""
    if path == "/" or path == "/courses/" or path.startswith("/courses/topic/"):
        return "home", ""
    if path.startswith("/corporate/"):
        return "corporate", ""
    m = _LESSON_RE.match(path)
    if m:
        return "lesson_locked", m.group(1)
    m = _COURSE_DETAIL_RE.match(path)
    if m:
        return "course", m.group(1)
    return "other", ""


def capture_first_touch(request):
    """REQ-5.2.1: record the visitor's first request once per session.
    Anonymous page-like GETs only; never overwritten."""
    if request.method != "GET" or request.user.is_authenticated:
        return
    path = request.path
    if any(path.startswith(p) for p in _SKIP_PREFIXES):
        return
    if FIRST_TOUCH_KEY in request.session:
        return
    entry_type, course_slug = classify_entry(path)
    request.session[FIRST_TOUCH_KEY] = {
        "entry_path": path,
        "entry_type": entry_type,
        "entry_course": course_slug,
        "referrer": request.META.get("HTTP_REFERER", "")[:500],
        "utm": {k: request.GET.get(k, "")[:100] for k in UTM_KEYS if request.GET.get(k)},
        "first_seen_at": timezone.now().isoformat(),
    }
    request.session[ENTRY_EVENT_KEY] = True  # one Plausible 'entry' event (REQ-5.7.1)


def attach_attribution(user, request):
    """REQ-5.4.4: persist the session first-touch onto the LearnerProfile at signup."""
    from .models import LearnerProfile
    ft = request.session.get(FIRST_TOUCH_KEY, {})
    profile, _ = LearnerProfile.objects.get_or_create(user=user)
    profile.source_entry_path = ft.get("entry_path", "")
    profile.source_entry_type = ft.get("entry_type", "")
    profile.source_course = ft.get("entry_course", "")
    profile.source_referrer = ft.get("referrer", "")
    profile.source_utm = ft.get("utm", {})
    profile.save()
    return profile


def handle_social_signup(request, user, **kwargs):
    """allauth user_signed_up receiver: social signups (Google/GitHub) get the
    same attribution as email signups (REQ-5.4.4), and nothing else: no
    questionnaire, the person lands where allauth's `next` sends them.
    Connected in app.apps.AppConfig.ready()."""
    try:
        attach_attribution(user, request)
        from .analytics import flash_event
        flash_event(request, "registered")  # the funnel count (REQ-5.7.1)
        # Social signups are trusted (email verified by the provider) - REQ-7.2.1
        profile = getattr(user, "profile", None)
        if profile is not None and not profile.email_verified:
            profile.email_verified = True
            profile.save(update_fields=["email_verified"])
    except Exception:  # attribution must never break a signup
        pass


# ---------------------------------------------------------------------------
# Recommendation (REQ-5.6.2, DEC-32): deterministic taxonomy mapper, no ML.
# ---------------------------------------------------------------------------

# For the AI domain the level decides the track; other domains use track order.
_AI_LEVEL_TRACK = {"beginner": "ai-l1", "intermediate": "ai-l2", "advanced": "ai-l3"}


def recommend(interests, experience_level="", entry_course=None):
    """Map interests + level + entry intent to (track_key, course).

    entry_course (a Course) wins outright - the visitor told us what they
    came for (REQ-5.2.3). Otherwise the first interest domain picks a track
    (level-aware for AI) and the track's intro/first published course.
    Returns (track_key, course_or_None).
    """
    from .models import Course
    if entry_course is not None and entry_course.is_published:
        return entry_course.track or "", entry_course

    domain_key = next((d for d in (interests or []) if d in TRAINING_TAXONOMY), None)
    if domain_key is None:
        domain_key = "ai"  # sensible default for an AI-training site
    dmeta = TRAINING_TAXONOMY[domain_key]

    if domain_key == "ai":
        track_key = _AI_LEVEL_TRACK.get(experience_level, "ai-l1")
    else:
        track_key = min(dmeta["tracks"], key=lambda k: dmeta["tracks"][k]["order"])

    domains, _ = build_catalog(Course.objects.filter(is_published=True))
    for d in domains:
        if d["key"] != domain_key:
            continue
        for t in d["tracks"]:
            if t["key"] == track_key:
                course = t["intro"] or (t["courses"][0] if t["courses"] else None)
                return track_key, course
    return track_key, None


def first_lesson_url(course):
    """The activation hand-off target (REQ-5.6.4)."""
    if course is None:
        return "/courses/"
    first = course.videos.order_by("lesson_order").first()
    if first:
        return f"/courses/{course.slug}/lesson/{first.lesson_order}/"
    return f"/courses/{course.slug}/"


def build_recommendations(learner):
    """The 'recommended for you' rail (REQ-5.6.3): the recommended course
    first (deep-linked to its first lesson) + up to 2 more from its domain."""
    from .models import Course
    _, course = recommend(
        learner.interests, learner.experience_level, learner.recommended_course
    )
    if course is None:
        return []
    recs = [{"course": course, "url": first_lesson_url(course)}]
    extra = Course.objects.filter(
        is_published=True, domain=course.domain
    ).exclude(pk=course.pk)[:2]
    recs += [{"course": c, "url": f"/courses/{c.slug}/"} for c in extra]
    return recs
