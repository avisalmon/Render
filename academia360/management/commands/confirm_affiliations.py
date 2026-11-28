import json

from django.core.management.base import BaseCommand
from django.db import transaction

from academia360 import affiliation
from academia360.models import AgentRun


class Command(BaseCommand):
    help = "Confirm researchers' affiliations from a JSON list (I.3). --dry-run rolls back."

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        with open(opts["file"], encoding="utf-8") as fh:
            items = json.load(fh)
        with transaction.atomic():
            run = AgentRun.objects.create(purpose="confirm_affiliations (formal sources: portal, ORCID, staff page)")
            counts = affiliation.confirm(items, run)
            run.rows_touched = counts["confirmed"] + counts["upgraded"] + counts["links"]
            run.save(update_fields=["rows_touched"])
            self.stdout.write(json.dumps(counts))
            if opts["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write("dry run, rolled back")
