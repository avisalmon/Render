"""SPR-M.103, REQ-M.244 - one name for a person, the same on every screen.

Naomi, 2026-12-27: after a leader corrected a student's name, the list of the
leader's students still showed the email. Each screen spelled its own fallback
(`display_name` or the email), so a student whose account carries a first and
last name (a Google sign-in fills them) but no display name read as an address.
Every leader and staff screen reads the name from here.
"""


def person_name(user):
    """The name a person is called: the display name, else first and last, else the email."""
    if user is None:
        return ""
    profile = getattr(user, "profile", None)
    name = (getattr(profile, "display_name", "") or "").strip()
    if name:
        return name
    full = " ".join(
        part for part in ((user.first_name or "").strip(), (user.last_name or "").strip()) if part
    )
    return full or user.email or user.username or ""
