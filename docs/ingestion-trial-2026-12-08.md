# Reading trial on all 510 CUAD PDFs (2026-12-08)

After the technical presentation, the sponsor asked on 17 Sep for the reader to be tested on more PDFs,
including harder ones (change log, entry 4). The first trial (`docs/ingestion-trial-2026-09-14.txt`) used 30. This one runs the same reading
code on every PDF in CUAD's `full_contract_pdf` folder.

## How it was run

- `tools/ingestion_trial.py` calls the app's own `extract_text` and `split_into_clauses` (`core/reading.py`)
  on each file and saves nothing to the database. The result for every file is in
  `docs/ingestion-trial-2026-12-08.jsonl`.
- It ran on my laptop on 8 Dec, 12 files at a time, with a limit of 180 seconds per file. Claude Code ran it
  for me (binder section 14, C5).
- For each contract it also counts the characters in CUAD's own text version (`full_contract_txt`), to see
  whether any text went missing.

## Results

| Measure | Result |
|---|---|
| PDFs | 510 contracts filed with the SEC, 1994 to 2020 (dates from the 483 file names that have one) |
| Read without an error | 510 of 510 |
| Clauses per contract | Median 40. 80% of contracts have between 8 and 140; the fewest is 1 and the most 555. |
| Fewer than 3 clauses | 25 contracts. They are short documents (median 1,862 characters), such as one-page joint filing agreements, so one or two clauses is right for them. |
| More than 300 clauses | 6 contracts. Not checked. |
| Text compared with CUAD's text version | Median 99% of CUAD's character count. 19 files came out under 80%, and in all 19 the difference was spacing: counting only characters that are not spaces, none was under 90%. |
| Time per file | Median 1.3 seconds, slowest 137 seconds. All 510 took 186 seconds. |

## What it does not cover

- Scans. Every CUAD PDF produced text, so none of them tests a scan. The automated test
  `test_a_scanned_pdf_fails_with_a_reason` makes an image-only PDF and checks that the agreement is marked
  "Could not read document" with the reason shown.
- Password-protected PDFs. CUAD has none, so I added `test_a_password_protected_pdf_fails_with_a_reason`
  (file `core/testdata/password-protected.pdf`). It found a fault: the app said a locked PDF was damaged,
  because pdfplumber wraps the password error inside another error and the reader only checked for the
  first kind. Fixed on 8 Dec in `core/reading.py`. The live site gets the fix when it is next deployed.
- Word files. Only PDFs were in this run.
- Where the clauses were split. This trial counts clauses but does not check the split points. The 14 Sep
  trial found about 5% of clauses cut by the length limit instead of at a heading (`docs/known-issues.md`).
