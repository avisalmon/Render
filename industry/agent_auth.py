"""The PC's door (spec 3.3): one token, INDUSTRY_AGENT_TOKEN, as
`Authorization: Bearer <token>` or `X-Industry-Token`. It acts as the admin
inside /industry/ only: only this app's API lists this class. Unset means
closed; compared in constant time."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.crypto import constant_time_compare
from rest_framework import authentication, exceptions

HEADER = "X-Industry-Token"


def presented_token(request):
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        return header[7:].strip()
    return request.headers.get(HEADER, "").strip()


def agent_user():
    User = get_user_model()
    name = getattr(settings, "INDUSTRY_AGENT_USER", "") or ""
    if name:
        user = User.objects.filter(username=name).first() or User.objects.filter(email__iexact=name).first()
        if user is not None:
            return user
    return User.objects.filter(is_superuser=True, is_active=True).order_by("pk").first()


class AgentTokenAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        presented = presented_token(request)
        if not presented:
            return None
        expected = getattr(settings, "INDUSTRY_AGENT_TOKEN", "") or ""
        if not expected or not constant_time_compare(presented, expected):
            raise exceptions.AuthenticationFailed("bad token")
        user = agent_user()
        if user is None:
            raise exceptions.AuthenticationFailed("no account for the agent to act as")
        request.industry_agent = True
        request._request.industry_agent = True
        return (user, "agent-token")

    def authenticate_header(self, request):
        return "Bearer"
