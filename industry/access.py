"""Who may see and do what (spec 1.6). One function each, used everywhere.

Named exception: a site superuser counts as the admin, so the site's owner
is never locked out of his own app.
"""
from .models import Member


def member_of(user):
    if not getattr(user, "is_authenticated", False):
        return None
    try:
        m = user.industry_member
    except Member.DoesNotExist:
        return None
    return m if m.active else None


def is_admin(user):
    if not getattr(user, "is_authenticated", False):
        return False
    if user.is_superuser:
        return True
    m = member_of(user)
    return bool(m and m.level == Member.ADMIN)


def is_member(user):
    return is_admin(user) or member_of(user) is not None


def can_write(user):
    """Today the admin only; a domain expert's writes inside a scope come with
    the evidence models (IN-1.3)."""
    return is_admin(user)


def scopes_of(user):
    m = member_of(user)
    if not m or m.level != Member.DOMAIN_EXPERT:
        return []
    return list(m.scopes.select_related("node", "profession"))


def can_judge(user, node=None, profession=None):
    """May this person accept, reject or prefer a finding about this subject?
    The admin anywhere; a domain expert inside one of their scopes."""
    if is_admin(user):
        return True
    for s in scopes_of(user):
        node_ok = s.node is None or (node is not None and node.is_within(s.node))
        prof_ok = s.profession is None or (profession is not None and profession.is_within(s.profession))
        if (s.node or s.profession) and node_ok and prof_ok:
            return True
    return False


def can_propose(user):
    """IN-6.4: a domain expert may propose a program against a gap; only the
    admin agrees, funds or changes it after."""
    m = member_of(user)
    return is_admin(user) or bool(m and m.level == Member.DOMAIN_EXPERT)
