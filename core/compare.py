"""Compare two versions of an agreement clause by clause, for the "what changed" page.

A revised agreement is linked to the one it replaces (ambiguity log, question 14). This shows a reviewer what
is new, what is gone and what was reworded, so they do not have to read both from the top.
"""
import re
from difflib import SequenceMatcher

from django.utils.html import escape
from django.utils.safestring import mark_safe

SIMILAR = 0.5  # two clauses at least this alike (by words) are treated as the old and new wording of one clause


# A clause's own number ("4.", "4.2", "(b)", "Section 5") is not part of its wording: when a clause is inserted,
# every later clause is renumbered, and that alone must not make them look changed.
NUMBER = re.compile(r"^\s*(?:section\s+|article\s+)?\(?(?:\d+(?:\.\d+)*|[ivxlc]+|[a-z])[.)]\s+", re.IGNORECASE)


def squash(text):
    """The clause's wording with spacing collapsed and its leading number removed."""
    return NUMBER.sub("", " ".join(text.split()), count=1)


def word_diff(old, new):
    """The old and new text as HTML, with removed words in <del> and added words in <ins>. Text is escaped."""
    a, b = old.split(), new.split()
    old_parts, new_parts = [], []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        old_words, new_words = escape(" ".join(a[i1:i2])), escape(" ".join(b[j1:j2]))
        if tag == "equal":
            old_parts.append(old_words)
            new_parts.append(new_words)
            continue
        if old_words:
            old_parts.append(f"<del>{old_words}</del>")
        if new_words:
            new_parts.append(f"<ins>{new_words}</ins>")
    return mark_safe(" ".join(old_parts)), mark_safe(" ".join(new_parts))


def ratio(old, new):
    return SequenceMatcher(None, old.split(), new.split(), autojunk=False).ratio()


def compare_clauses(old_clauses, new_clauses):
    """Compare two lists of (position, text). Returns rows in reading order of the new version.

    Each row is a dict with kind ("same", "changed", "added" or "removed"), the old and new clause numbers
    (None when there is no such clause) and the text. A changed row also carries both texts with the
    differing words marked.
    """
    old = [(pos, squash(text)) for pos, text in old_clauses]
    new = [(pos, squash(text)) for pos, text in new_clauses]
    rows = []
    matcher = SequenceMatcher(None, [t for _, t in old], [t for _, t in new], autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            rows += [{"kind": "same", "old_pos": old[i][0], "new_pos": new[j][0], "text": new[j][1]}
                     for i, j in zip(range(i1, i2), range(j1, j2))]
            continue
        # A block that differs: pair each new clause with the most similar old one that comes after the last pairing.
        cursor = i1
        for j in range(j1, j2):
            best, best_ratio = None, SIMILAR
            for i in range(cursor, i2):
                r = ratio(old[i][1], new[j][1])
                if r >= best_ratio:
                    best, best_ratio = i, r
            if best is None:
                rows.append({"kind": "added", "old_pos": None, "new_pos": new[j][0], "text": new[j][1]})
                continue
            rows += [{"kind": "removed", "old_pos": old[i][0], "new_pos": None, "text": old[i][1]}
                     for i in range(cursor, best)]
            before, after = word_diff(old[best][1], new[j][1])
            rows.append({"kind": "changed", "old_pos": old[best][0], "new_pos": new[j][0],
                         "old_html": before, "new_html": after})
            cursor = best + 1
        rows += [{"kind": "removed", "old_pos": old[i][0], "new_pos": None, "text": old[i][1]}
                 for i in range(cursor, i2)]
    return rows


def summarize(rows):
    counts = {"same": 0, "changed": 0, "added": 0, "removed": 0}
    for row in rows:
        counts[row["kind"]] += 1
    return counts
