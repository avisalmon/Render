"""The agent's window (B.6.4; Avi, 2026-11-29: "I want you, here in the
chat, to be able to look at the conversations in production and learn").

One token, `BREAKOUT_AGENT_TOKEN` (a setting, else the environment),
presented as `Authorization: Bearer <token>`. It authenticates the request
**as the account named by `BREAKOUT_AGENT_USER`** (else the first
superuser, Avi's) and only on the two viewsets that list it: the ideas and
their messages. Those are already scoped to the author, so the token sees
Avi's own conversations with the writing assistant and nothing else; and
`AgentReadsOnly` keeps it to GET, so it can read and never write.

The pattern is Academia 360's agent door (academia360/agent_auth.py,
building_an_app.md "giving an agent a key, without giving it the house"),
narrowed: no writes at all.

- Unset token: closed. An empty header never equals an empty setting.
- Constant-time compare.
"""

import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.crypto import constant_time_compare
from rest_framework import authentication, exceptions, permissions

AGENT = "breakout-agent-token"


def expected_token():
    return getattr(settings, "BREAKOUT_AGENT_TOKEN", None) or os.environ.get("BREAKOUT_AGENT_TOKEN", "") or ""


def presented_token(request):
    header = request.headers.get("Authorization", "")
    return header[7:].strip() if header.startswith("Bearer ") else ""


def agent_user():
    """The account the agent reads as: the one named in settings or the
    environment, else the first superuser. None closes the door."""
    User = get_user_model()
    name = getattr(settings, "BREAKOUT_AGENT_USER", None) or os.environ.get("BREAKOUT_AGENT_USER", "") or ""
    if name:
        user = User.objects.filter(username=name).first() or User.objects.filter(email__iexact=name).first()
        if user is not None:
            return user
    return User.objects.filter(is_superuser=True, is_active=True).order_by("pk").first()


class AgentTokenAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        presented = presented_token(request)
        if not presented:
            return None  # not for us; the session may still authenticate
        expected = expected_token()
        if not expected or not constant_time_compare(presented, expected):
            raise exceptions.AuthenticationFailed("bad token")
        user = agent_user()
        if user is None:
            raise exceptions.AuthenticationFailed("no account for the agent to read as")
        return (user, AGENT)

    def authenticate_header(self, request):
        return "Bearer"


class AgentReadsOnly(permissions.BasePermission):
    """The token reads. Everything that changes a conversation stays with
    the signed-in person."""

    message = "The agent's token only reads."

    def has_permission(self, request, view):
        return request.auth != AGENT or request.method in permissions.SAFE_METHODS
