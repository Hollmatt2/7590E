"""Build seed/clause_library.jsonl.gz from CUAD: every clause of the 510 contracts, with the CUAD labels in it.

Run on a laptop that has the CUAD download in data/ (see docs/evaluation-method.md). The live server never
runs this; it loads the file this writes (python manage.py load_clause_library, run by start.sh).

Each contract's text is split with the same splitter the app uses on uploads, so a library clause looks like
an uploaded clause. A clause carries a CUAD category when one of the lawyers' labeled spans for that category
overlaps it.
"""
import gzip
import hashlib
import json
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from core.cuad import load_contracts
from core.reading import split_into_clauses

OUTPUT = Path(settings.BASE_DIR) / "seed" / "clause_library.jsonl.gz"
EDGE_WORDS = 6  # words matched at each end of a clause to find where it sits in the contract text


def find_from(words, text, start):
    """The character range of `words` in `text` at or after `start`, allowing any spacing, or None."""
    pieces = words.split()
    if not pieces:
        return None
    match = re.compile(r"\s+".join(re.escape(piece) for piece in pieces)).search(text, start)
    return match.span() if match else None


def clause_ranges(text, clauses):
    """Where each clause sits in `text`, found from its first and last few words. None when it cannot be found."""
    ranges, cursor = [], 0
    for clause in clauses:
        words = clause.split()
        head = find_from(" ".join(words[:EDGE_WORDS]), text, cursor)
        tail = find_from(" ".join(words[-EDGE_WORDS:]), text, head[0]) if head else None
        if head and tail:
            ranges.append((head[0], tail[1]))
            cursor = tail[1]
        else:
            ranges.append(None)
    return ranges


class Command(BaseCommand):
    help = "Build the clause library file from the CUAD download."

    def handle(self, *args, **options):
        lines, located, total, labeled = [], 0, 0, 0
        for contract in load_contracts():
            clauses = split_into_clauses(contract["text"])
            for position, (clause, where) in enumerate(zip(clauses, clause_ranges(contract["text"], clauses)), 1):
                total += 1
                categories = []
                if where:
                    located += 1
                    categories = sorted(category for category, spans in contract["labels"].items()
                                        if any(start < where[1] and where[0] < end for start, end, _ in spans))
                labeled += bool(categories)
                lines.append(json.dumps({"contract": contract["title"].strip(), "position": position,
                                         "text": clause, "labels": categories}, ensure_ascii=False))
        body = "\n".join(lines).encode("utf-8")
        header = json.dumps({"clauses": len(lines), "sha256": hashlib.sha256(body).hexdigest()[:16]})
        with gzip.open(OUTPUT, "wb", compresslevel=9) as out:
            out.write(header.encode("utf-8") + b"\n" + body + b"\n")
        self.stdout.write(f"{total} clauses from CUAD; {located} placed in their contract's text; "
                          f"{labeled} carry at least one label. Wrote {OUTPUT} ({OUTPUT.stat().st_size:,} bytes).")
