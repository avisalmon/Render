"""Numbers as people read them: 21,400, 0.31, -4. The site's locale does no
grouping, so this does it here."""
from django import template

register = template.Library()


@register.filter
def num(value, places=None):
    """Whole numbers with thousands grouped; small numbers keep up to two
    decimals unless places says otherwise."""
    if value in (None, ""):
        return ""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return value
    if places is not None:
        return f"{v:,.{int(places)}f}"
    if abs(v) >= 100 or v == int(v):
        return f"{round(v):,}"
    return f"{v:,.2f}".rstrip("0").rstrip(".")
