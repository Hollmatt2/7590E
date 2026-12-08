"""Measure how far a reviewer can lean on the similar clauses: for each playbook provision, take every clause
in the 40 check-set contracts that CUAD's lawyers labeled with it, find its closest clauses in the OTHER
contracts, and count how many of those carry the same label.

    python manage.py check_clause_library --out docs/clause-library-check-2026-12-08.md

Run it on Postgres (about 0.1 s a search); on SQLite each search takes seconds.
"""
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.clause_library import KEEP, nearest
from core.models import LibraryClause, Provision


def plain(title):
    return re.sub(r"[^a-z0-9]", "", title.lower())


class Command(BaseCommand):
    help = "Measure how often a labeled clause's closest library clauses carry the same label."

    def add_arguments(self, parser):
        parser.add_argument("--out", help="Write the results table to this Markdown file.")

    def handle(self, *args, out=None, **options):
        check_set = {plain(line) for line in (Path(settings.BASE_DIR) / "seed" / "check_set.txt").read_text().splitlines()
                     if line.strip()}
        library = list(LibraryClause.objects.only("contract", "text", "labels"))
        in_check_set = [clause for clause in library if plain(clause.contract) in check_set]
        total = len(library)
        rows = []
        for provision in Provision.objects.exclude(cuad_category="").order_by("name"):
            label = provision.cuad_category
            base = sum(label in clause.labels for clause in library) / total
            labeled = [clause for clause in in_check_set if label in clause.labels]
            shares, any_hit = [], 0
            for clause in labeled:
                found = nearest(clause.text, count=KEEP, exclude_contract=clause.contract)
                same = sum(label in match.labels for match, _ in found)
                shares.append(same / len(found) if found else 0)
                any_hit += same > 0
            rows.append((provision.name, len(labeled), sum(shares) / len(shares) if shares else 0,
                         any_hit / len(labeled) if labeled else 0, base))
            self.stdout.write(f"{provision.name}: {len(labeled)} labeled clauses checked")
        contracts = len({clause.contract for clause in in_check_set})
        lines = [
            "# Clause library check, " + timezone.localdate().isoformat(), "",
            f"How often the similar clauses on the review page carry the same CUAD label as the clause they were found "
            f"for. For each provision: every clause in the {contracts} check-set contracts that CUAD's lawyers labeled "
            f"with it, its {KEEP} closest clauses by pg_trgm similarity in the other contracts of the library "
            f"({total:,} clauses from 510 contracts), and how many of those {KEEP} carry the same label. The last "
            "column is how common the label is across the whole library, for comparison.",
            "",
            "Produced by `python manage.py check_clause_library` (core/management/commands/check_clause_library.py).",
            "",
            f"| Provision | Labeled clauses checked | Share of the {KEEP} closest with the same label | "
            f"At least one of the {KEEP} has it | Clauses with the label in the whole library |",
            "|---|---|---|---|---|",
        ]
        for name, count, share, hit, base in sorted(rows, key=lambda row: -row[2]):
            lines.append(f"| {name} | {count} | {share:.0%} | {hit:.0%} | {base:.1%} |")
        text = "\n".join(lines) + "\n"
        self.stdout.write(text)
        if out:
            Path(out).write_text(text, encoding="utf-8")
