"""The clause library: every clause of the 510 CUAD contracts, with the labels CUAD's lawyers gave it.

For each finding, the worker looks up the library clauses whose wording is closest to the finding's clause and
stores them (SimilarClause), so the review page can show how lawyers labeled similar wording in real contracts.
It is reference for the reviewer, not a vote: for uncapped liability most of the closest clauses carry only a
cap label (docs/clause-library-check-2026-12-08.md), so the page never counts labels into a verdict.

Closeness is pg_trgm's similarity: the share of three-letter sequences two texts have in common. On Postgres
the search runs in the database through a GiST trigram index (about 0.1 s against 27,557 clauses). SQLite has
no pg_trgm, so on a laptop and in the tests the same measure is computed in Python, which is much slower.
"""
import heapq
import logging
import re
from collections import Counter

from django.db import connection, transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

KEEP = 5  # library clauses stored for each finding
# Twin detection. A PDF and CUAD's own text break clauses at different places, so a demo agreement's clauses only
# partly match its CUAD twin's (0.5 to 0.9 on the demo agreements). What gives the twin away is that one contract
# is the closest match for most of the agreement's longer clauses.
TWIN_SAMPLE = 8  # how many of the agreement's longest clauses are checked
TWIN_SIMILARITY = 0.5  # a closest match below this does not count towards a twin
WORD = re.compile(r"[^\W_]+")  # pg_trgm's words: runs of letters and digits


def trigrams(text):
    """The trigrams pg_trgm makes from `text`: each lower-case word, padded with two spaces in front and one behind."""
    grams = set()
    for word in WORD.findall(text.lower()):
        padded = f"  {word} "
        grams.update(padded[i:i + 3] for i in range(len(padded) - 2))
    return grams


def similarity(a, b):
    """pg_trgm's similarity() for two trigram sets: shared trigrams divided by all distinct trigrams."""
    if not a or not b:
        return 0.0
    shared = len(a & b)
    return shared / (len(a) + len(b) - shared)


def nearest(text, count=KEEP, exclude_contract=""):
    """The library clauses closest in wording to `text`, best first, as (LibraryClause, similarity) pairs."""
    from .models import LibraryClause

    if connection.vendor == "postgresql":
        # "<->" is pg_trgm's distance (1 - similarity); ordering by it lets the GiST index find the nearest rows.
        rows = LibraryClause.objects.raw(
            "SELECT id, contract, position, text, labels, similarity(text, %s) AS score FROM core_libraryclause "
            "WHERE contract <> %s ORDER BY text <-> %s LIMIT %s",
            [text, exclude_contract, text, count],
        )
        return [(row, row.score) for row in rows]
    wanted = trigrams(text)
    scored = ((similarity(wanted, trigrams(clause.text)), -clause.pk, clause)
              for clause in LibraryClause.objects.exclude(contract=exclude_contract).iterator(chunk_size=2000))
    return [(clause, score) for score, _, clause in heapq.nlargest(count, scored, key=lambda item: item[:2])]


def find_twin(agreement):
    """The CUAD contract `agreement` is a copy of, or "" when it is not one of them."""
    texts = sorted(agreement.clauses.values_list("text", flat=True), key=len, reverse=True)[:TWIN_SAMPLE]
    closest = Counter()
    for text in texts:
        for clause, score in nearest(text, count=1):
            if score >= TWIN_SIMILARITY:
                closest[clause.contract] += 1
    if closest:
        contract, hits = closest.most_common(1)[0]
        if hits >= max(2, (len(texts) + 1) // 2):  # the closest match for at least half of them
            return contract
    return ""


def match_findings(limit=40):
    """Look up similar library clauses for findings not looked up yet. Returns how many findings were done."""
    from .models import Agreement, Flag, LibraryClause, SimilarClause

    if not LibraryClause.objects.exists():
        return 0
    waiting = list(Flag.objects.filter(similar_checked_at__isnull=True).exclude(status=Flag.Status.REMOVED)
                   .select_related("agreement", "clause").order_by("agreement_id", "pk")[:limit])
    twins = {}
    for flag in waiting:
        agreement = flag.agreement
        if agreement.pk not in twins:
            twins[agreement.pk] = find_twin(agreement)
            if twins[agreement.pk] != agreement.library_twin:
                Agreement.objects.filter(pk=agreement.pk).update(library_twin=twins[agreement.pk])
        text = (flag.clause.text if flag.clause else flag.source_text).strip()
        found = nearest(text, exclude_contract=twins[agreement.pk]) if text else []
        with transaction.atomic():
            SimilarClause.objects.filter(flag=flag).delete()
            SimilarClause.objects.bulk_create(
                SimilarClause(flag=flag, library_clause=clause, similarity=round(score, 3), rank=rank)
                for rank, (clause, score) in enumerate(found, start=1)
            )
            Flag.objects.filter(pk=flag.pk).update(similar_checked_at=timezone.now())
    return len(waiting)


def for_review(flags):
    """Give each flag a `similar` list for the review page: the stored matches with their labels spelled out."""
    from .models import Provision, SimilarClause

    names = {p.cuad_category: p.name for p in Provision.objects.exclude(cuad_category="")}
    by_flag = {}
    for match in SimilarClause.objects.filter(flag__in=flags).select_related("library_clause"):
        by_flag.setdefault(match.flag_id, []).append(match)
    for flag in flags:
        flag.similar = [{
            "contract": match.library_clause.contract,
            "similarity": match.similarity,
            "text": match.library_clause.text,
            "labels": [{"name": names.get(label, label), "playbook": label in names,
                        "same": label == flag.provision.cuad_category}
                       for label in match.library_clause.labels],
        } for match in by_flag.get(flag.pk, [])]
    return flags
