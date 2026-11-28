"""Confirming that a researcher is at their institution now (sprint I.3).

Avi, 2026-11-28, on where researcher data comes from: "Don't we have a
better formal source? ... Figure it out and get reliable info."

The formal sources, strongest first:

- portal: the university's own research portal (Elsevier Pure), read through
  its OAI-PMH harvesting endpoint; the person has a profile there;
- orcid: the person's ORCID record lists a current employment (no end date)
  at this institution;
- staff: a staff or faculty page on the institution's own website.

A confirmation is never downgraded: a person confirmed by the portal stays
so when ORCID also confirms them. Absence from a source is not evidence
(some portals list only part of their staff), so nothing here hides anyone.
Every change is logged under one agent run.
"""
from datetime import date

from django.db import transaction

from . import research_load as rl
from .models import ChangeLog, Researcher, ResearcherLink

RANK = {Researcher.PORTAL: 3, Researcher.ORCID: 2, Researcher.STAFF: 1, "": 0}
LINK_KIND = {Researcher.PORTAL: "portal", Researcher.ORCID: "orcid"}


def _log(row, field, old, new, reason, run):
    ChangeLog.objects.create(model=f"academia360.{type(row).__name__}", row_id=str(row.pk), field=field,
                             old="" if old is None else str(old), new="" if new is None else str(new),
                             actor_kind=ChangeLog.AGENT, reason=reason[:300], run=run)


def confirm(items, run=None):
    """items: [{"pk", "source", "url", "as_of" (iso, optional), "links": [{"kind", "url"}]}].
    Returns counts: confirmed, upgraded, kept (already as strong), links, rejected."""
    counts = {"confirmed": 0, "upgraded": 0, "kept": 0, "links": 0, "rejected": 0}
    with transaction.atomic():
        for it in items:
            r = Researcher.objects.filter(pk=it.get("pk"), verified=True).first()
            source, link = it.get("source", ""), rl.url(it.get("url", ""))
            if r is None or source not in RANK or not source or not link:
                counts["rejected"] += 1
                continue
            for extra in [{"kind": LINK_KIND.get(source, ""), "url": link}, *(it.get("links") or [])]:
                u, kind = rl.url(extra.get("url", "")), extra.get("kind", "")
                if not u or kind not in dict(ResearcherLink.KINDS) or r.links.filter(url=u).exists():
                    continue
                lk = ResearcherLink.objects.create(researcher=r, kind=kind, url=u, verified_at=date.today())
                _log(lk, "url", "", u, f"affiliation check ({source})", run)
                counts["links"] += 1
            if RANK[source] < RANK[r.affiliation_source]:
                counts["kept"] += 1
                continue
            as_of = date.fromisoformat(it["as_of"][:10]) if it.get("as_of") else date.today()
            old = r.affiliation_source
            if old == source and r.affiliation_url == link:
                counts["kept"] += 1
                continue
            r.affiliation_source, r.affiliation_url, r.affiliation_as_of = source, link, as_of
            r.save(update_fields=["affiliation_source", "affiliation_url", "affiliation_as_of"])
            _log(r, "affiliation_source", old, source, f"{link}", run)
            counts["upgraded" if old else "confirmed"] += 1
    return counts
