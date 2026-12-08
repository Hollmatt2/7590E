"""Read-only ingestion trial: run the app's own reader over every CUAD PDF and compare with CUAD's text.

Usage: .venv/bin/python -I tools/ingestion_trial.py . data/cuad/CUAD_v1 docs/ingestion-trial-2026-12-08.jsonl
Writes nothing to the app's database: it only calls extract_text and split_into_clauses.
"""
import json
import multiprocessing as mp
import os
import signal
import statistics
import sys
import time
from pathlib import Path

REPO, CUAD, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
TIMEOUT = 180


def init():
    sys.path.insert(0, str(REPO))
    os.chdir(REPO)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django
    django.setup()


def alarm(*_):
    raise TimeoutError("took longer than %d s" % TIMEOUT)


def one(pdf):
    from core.reading import ReadError, extract_text, split_into_clauses
    signal.signal(signal.SIGALRM, alarm)
    signal.alarm(TIMEOUT)
    t0 = time.time()
    row = {"file": pdf.name, "folder": pdf.parent.name}
    try:
        with open(pdf, "rb") as f:
            text = extract_text(f, pdf.name)
        row["chars"] = len(text)
        row["clauses"] = len(split_into_clauses(text))
        row["ok"] = True
    except ReadError as e:
        row.update(ok=False, error=str(e))
    except Exception as e:  # anything the reader did not expect
        row.update(ok=False, error="UNCAUGHT %s: %s" % (type(e).__name__, str(e)[:120]))
    finally:
        signal.alarm(0)
    row["seconds"] = round(time.time() - t0, 2)
    txt = CUAD / "full_contract_txt" / (pdf.stem + ".txt")
    if txt.exists():
        row["cuad_chars"] = len(txt.read_text(encoding="utf-8", errors="replace"))
    return row


if __name__ == "__main__":
    pdfs = sorted((CUAD / "full_contract_pdf").rglob("*.pdf")) + sorted((CUAD / "full_contract_pdf").rglob("*.PDF"))
    start = time.time()
    rows = []
    with mp.Pool(12, initializer=init) as pool, open(OUT, "w") as out:
        for row in pool.imap_unordered(one, pdfs):
            rows.append(row)
            out.write(json.dumps(row) + "\n")
    ok = [r for r in rows if r["ok"]]
    bad = [r for r in rows if not r["ok"]]
    clauses = sorted(r["clauses"] for r in ok)
    ratios = sorted(r["chars"] / r["cuad_chars"] for r in ok if r.get("cuad_chars"))
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))]
    print("files", len(rows), "read", len(ok), "failed", len(bad), "wall seconds", round(time.time() - start))
    print("clauses median", statistics.median(clauses), "p10", q(clauses, .1), "p90", q(clauses, .9), "min", clauses[0], "max", clauses[-1])
    print("under 3 clauses", sum(c < 3 for c in clauses), "| over 300 clauses", sum(c > 300 for c in clauses))
    print("text vs CUAD txt: median ratio %.3f, p10 %.3f, p90 %.3f; under 0.8: %d; over 1.25: %d" % (
        statistics.median(ratios), q(ratios, .1), q(ratios, .9), sum(r < .8 for r in ratios), sum(r > 1.25 for r in ratios)))
    secs = sorted(r["seconds"] for r in rows)
    print("seconds per file median", statistics.median(secs), "max", secs[-1])
    reasons = {}
    for r in bad:
        reasons[r["error"][:90]] = reasons.get(r["error"][:90], 0) + 1
    for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]):
        print("  failed:", v, k)
    for r in sorted(bad, key=lambda r: r["file"])[:15]:
        print("   -", r["folder"], r["file"][:70])
