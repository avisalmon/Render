"""
EPIC-5 views: the context-aware registration wall (/join/), and /welcome/,
which only redirects since the post-signup questionnaire was retired.
"""
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Course


def _safe_next(request, value):
    if value and url_has_allowed_host_and_scheme(value, allowed_hosts={request.get_host()}):
        return value
    return ""


# ---------------------------------------------------------------------------
# /join/ - the context-aware wall (REQ-5.4.1, REQ-5.1.2)
# ---------------------------------------------------------------------------

def join_wall(request):
    """Registration wall for anonymous users hitting a gated action.
    Names what they wanted, offers social + email signup, preserves next."""
    if request.user.is_authenticated:
        return redirect(_safe_next(request, request.GET.get("next")) or "/")
    next_url = _safe_next(request, request.GET.get("next"))
    course = None
    slug = request.GET.get("course", "")
    if slug:
        course = Course.objects.filter(slug=slug, is_published=True).first()
    # Name the community action they tried (REQ-6.1.11): inferred from next
    community_intent = ""
    if "/forum/new" in next_url:
        community_intent = "כדי לשאול בפורום הקהילה צריך חשבון - חינם, 10 שניות."
    elif "/answer" in next_url or request.GET.get("do") == "answer":
        community_intent = "כדי לענות בפורום צריך חשבון - חינם, 10 שניות."
    elif "/follow" in next_url:
        community_intent = "כדי לעקוב אחרי חברי קהילה צריך חשבון - חינם, 10 שניות."
    elif "/vote" in next_url:
        community_intent = "כדי להצביע לתשובות צריך חשבון - חינם, 10 שניות."
    elif "/tips" in next_url:
        community_intent = "כדי לשתף טיפ בקהילה צריך חשבון - חינם, 10 שניות."
    elif "/showcase" in next_url:
        community_intent = "כדי להשוויץ בפרויקט שלכם צריך חשבון - חינם, 10 שניות."
    elif "/chat" in next_url:
        community_intent = "כדי לכתוב בצ'אט הקהילה צריך חשבון - חינם, 10 שניות."
    elif "/events" in next_url:
        community_intent = "כדי להירשם לאירוע צריך חשבון - חינם, 10 שניות."
    elif "/community/" in next_url:
        community_intent = "כדי להשתתף בקהילה צריך חשבון - חינם, 10 שניות."
    elif "/class/join/" in next_url:
        community_intent = "כדי להצטרף לכיתה צריך חשבון - חינם, 10 שניות."
    elif "/classes/" in next_url or "/class/" in next_url:
        community_intent = "כדי לבקש להצטרף לכיתה צריך חשבון - חינם, 10 שניות."
    return render(request, "registration/join.html", {
        "course": course,
        "next": next_url,
        "community_intent": community_intent,
    })


# ---------------------------------------------------------------------------
# /welcome/ - retired questionnaire (2026-11-30, Avi)
# ---------------------------------------------------------------------------

def welcome(request):
    """The post-signup questionnaire used to live here (a basics form, then an
    AI welcome chat). Avi retired it on 2026-11-30: nobody is asked anything
    after signing up. Old links and bookmarks land where they were heading."""
    return redirect(_safe_next(request, request.GET.get("next")) or "/")
