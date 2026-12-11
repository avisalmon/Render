"""IN-1.13: Hebrew names for the trees from a classification file.

    manage.py industry_names <file.csv> --tree profession --source "<title>" --url <link>

The file is a CSV (save the bureau's Excel as CSV, UTF-8) with a column
for the code and one for the Hebrew name; the column names are given with
--code-col and --name-col (defaults: code, name_he). Only empty names are
filled; a name a person wrote is never replaced. Every name filled is in
the change log with the file it came from. --dry-run counts without
writing."""
import csv

from django.core.management.base import BaseCommand, CommandError

from industry import changelog
from industry.models import ChangeLog, EconomyNode, Profession

TREES = {"profession": Profession, "node": EconomyNode}


def fill(rows, tree, source, by=None, dry_run=False):
    """{code: name_he} into the tree; returns (filled, kept, unknown)."""
    model = TREES[tree]
    have = {o.code: o for o in model.objects.filter(code__in=list(rows))}
    filled = kept = 0
    for code, he in rows.items():
        obj = have.get(code)
        if obj is None or not he:
            continue
        if obj.name_he:
            kept += 1
            continue
        filled += 1
        if dry_run:
            continue
        before = changelog.snapshot(obj)
        obj.name_he = he[:300]
        obj.save(update_fields=["name_he"])
        changelog.record(obj, "update", by, ChangeLog.IMPORT, before=before, reason=source[:300])
    return filled, kept, len([c for c in rows if c not in have])


class Command(BaseCommand):
    help = "Fill empty Hebrew names of professions or economy nodes from a CSV classification file."

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument("--tree", choices=sorted(TREES), required=True)
        parser.add_argument("--source", required=True, help="the file's title, as the bureau names it")
        parser.add_argument("--url", default="")
        parser.add_argument("--code-col", default="code")
        parser.add_argument("--name-col", default="name_he")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **o):
        try:
            with open(o["file"], encoding="utf-8-sig", newline="") as fh:
                reader = csv.DictReader(fh)
                if o["code_col"] not in (reader.fieldnames or []) or o["name_col"] not in reader.fieldnames:
                    raise CommandError(f"columns {o['code_col']!r} and {o['name_col']!r} are needed; "
                                       f"the file has {reader.fieldnames}")
                rows = {(r[o["code_col"]] or "").strip(): (r[o["name_col"]] or "").strip() for r in reader}
        except OSError as exc:
            raise CommandError(str(exc))
        source = f"{o['source']} {o['url']}".strip()
        filled, kept, unknown = fill(rows, o["tree"], source, dry_run=o["dry_run"])
        self.stdout.write(f"{'would fill' if o['dry_run'] else 'filled'} {filled}, kept {kept} named by hand, "
                          f"{unknown} codes not in the tree")
