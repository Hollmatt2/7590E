"""Load seed/clause_library.jsonl.gz into the database, unless that same file is already loaded.

start.sh runs this on every start, so it has to be safe to repeat: it compares the file's checksum with the
newest ClauseLibraryLoad row and does nothing when they match. When the file changes, it replaces the whole
library, drops the stored matches (they pointed at the old rows) and lets the worker look them up again.
"""
import gzip
import json
import time

from django.core.management.base import BaseCommand
from django.db import connection, transaction

from core.management.commands.build_clause_library import OUTPUT as LIBRARY_FILE
from core.models import ClauseLibraryLoad, Flag, LibraryClause

BATCH = 2000


class Command(BaseCommand):
    help = "Load the CUAD clause library file into the database (safe to repeat)."

    def handle(self, *args, **options):
        if not LIBRARY_FILE.exists():
            self.stdout.write(f"No clause library file at {LIBRARY_FILE}; skipped.")
            return
        with gzip.open(LIBRARY_FILE, "rt", encoding="utf-8") as lines:
            header = json.loads(next(lines))
            latest = ClauseLibraryLoad.objects.order_by("-loaded_at", "-pk").first()
            if latest and latest.sha256 == header["sha256"] and LibraryClause.objects.count() == header["clauses"]:
                self.stdout.write(f"Clause library already loaded ({header['clauses']} clauses).")
                return
            started = time.monotonic()
            with transaction.atomic():
                with connection.cursor() as cursor:  # plain SQL: deleting 27,000 rows through the ORM is slow
                    cursor.execute("DELETE FROM core_similarclause")
                    cursor.execute("DELETE FROM core_libraryclause")
                Flag.objects.update(similar_checked_at=None)
                batch = []
                for line in lines:
                    if line.strip():
                        batch.append(LibraryClause(**json.loads(line)))
                    if len(batch) == BATCH:
                        LibraryClause.objects.bulk_create(batch)
                        batch = []
                LibraryClause.objects.bulk_create(batch)
                ClauseLibraryLoad.objects.create(sha256=header["sha256"], clauses=header["clauses"])
        self.stdout.write(f"Loaded {header['clauses']} library clauses in {time.monotonic() - started:.0f} s.")
