# 8. Development and testing

## What I built

A web application, the Vendor Agreement Review Assistant, for Calder Industrial Supply. It is live at https://calder.100-59-211-221.nip.io (AWS Lightsail, since 2026-11-03) and the code is at github.com/Hollmatt2/7590E.

- Django 6, Python 3.14, Postgres on the live site (SQLite on a laptop).
- Four roles: requester, reviewer, approver, administrator.
- Flow: a requester submits an agreement (PDF, Word .docx or .txt). A background step reads it and splits it into clauses. Text rules and Claude Haiku 4.5 find the playbook provisions. A reviewer decides on every finding (accept, dismiss or escalate, with a reason) and records an outcome: cleared, cleared with conditions, or escalated to the approver.
- The ten playbook provisions are in `seed/playbook.csv`. Two use text rules (insurance, audit rights); eight use the AI step.
- The app works with the AI switched off. The provisions the AI looks for then wait on the manual screen, where a reviewer highlights words in a clause and tags them.
- Findings with AI confidence below 0.9 are marked "check carefully" and listed last. Nothing is hidden.
- Scanned PDFs have no text layer. They are marked "Could not read the document". There is no OCR.
- Reports answer Procurement's questions: agreements waiting by stage, turnaround, and provisions found most often.

How each module was made is in `docs/provenance-log.md`. The file map is `docs/code-walkthrough.md`.

## How I tested it

### 1. Automated tests

`python manage.py test` runs 129 tests (`core/tests.py`, `core/test_review.py`, `core/test_auto.py`, `core/test_library.py`, `core/test_calendar.py`, `core/test_questions.py`). I ran it on 2026-12-08 with the project's virtual environment, once on SQLite and once on a local Postgres 18 database: **129 tests, all passed on both** (78 seconds on SQLite, 84 on Postgres). On SQLite, five tests that need Postgres are skipped. They cover permissions by role, intake checks, reading files (including damaged, password-protected and scanned PDFs), the review rules (decisions, outcomes, the audit record), the text rules, and automatic identification including the AI-unavailable path. The tests added on 8 Dec cover the clause library (10), the renewal calendar feed (8) and the question box (20), including attempts to read contract text through it: a table read, a WITH name that reuses a view's name, a role switch, a write and a second statement.

### 2. Check set of 40 CUAD contracts

CUAD is a public set of contracts with clauses labeled by legal experts. I scored the system against its labels on 40 contracts (`seed/check_set.txt`), chosen so every playbook category has at least 12 contracts with a labeled clause. "Found" is the share of labeled clauses the system flagged. "Wrong" is the share of its flags that matched no labeled clause.

| Provision | Text rules: found / wrong | AI step: found / wrong |
|---|---|---|
| Governing law | 80% / 60% | 90% / 5% |
| Notice period to stop renewal | 47% / 27% | 88% / 24% |
| Auto-renewal (CUAD "Renewal Term") | 67% / 48% | 86% / 25% |
| Assignment restriction | 50% / 40% | 62% / 9% |
| Change of control | 63% / 58% | 60% / 32% |
| Termination for convenience | 33% / 73% | 60% / 44% |
| Cap on liability | no rule | 48% / 28% |
| Uncapped liability | 0% / 100% (keyword experiment) | 26% / 75% |
| Insurance | 41% / 22% | 26% / 13% |
| Audit rights | 32% / 26% | 32% / 24% |

Sources: `docs/evaluation-rules-2026-09-17.md` and `docs/evaluation-ai-2026-09-17.md`. The AI run used 40 contracts, cost about $0.88, and the percentages come from those files. The earlier rules run is `docs/evaluation-rules-2026-09-14.md`. Insurance and audit rights stay on text rules because insurance finds more that way (41% against 26%) and audit rights scores the same.

What the numbers say:
- Reliable enough to act on: governing law, notice period to stop renewal, auto-renewal. Each is defined by what a clause says.
- Useful with checking: assignment, change of control, termination for convenience, cap on liability, insurance, audit rights.
- Not reliable: uncapped liability, one of Calder's two stated problems. The system finds about 1 in 4 (26%), and 3 of every 4 of its flags are wrong (75%). I kept it in the playbook and say so openly (`docs/known-issues.md`).

### 3. Ten modified agreements

CUAD may be in the AI's training data, so the check set can flatter it. I took ten Bonterms and Common Paper standard agreements and changed each on purpose (a notice period cut, an insurance clause removed, an assignment clause inverted, and so on). `seed/modified_agreements/answer_key.csv` records what each file contains. `python manage.py evaluate_modified` scores the same rules and AI step the app runs. Results: `docs/evaluation-modified-2026-09-17.md`, discussion in `docs/verification.md` section 6.3.

- Provisions defined by their own wording held up (governing law 7 of 7, assignment 5 of 5, termination for convenience 5 of 5).
- Uncapped liability did not hold: 1 of 4 files.
- When a protection was inverted, not removed, the system still flagged the topic. It reads topic, not direction. Every finding shows the exact words so a reviewer can catch this.
- Ten files is a small set, and I made the changes myself. It is a check against memorization, not a second opinion.

### 4. Threshold note

`docs/threshold-note.md` records the confidence threshold decision (brief 6.4). On the check set, AI findings at 0.9 or above were wrong 9% of the time and findings below 0.9 were wrong 76% of the time. I set the line at 0.9 and made it a mark, not a filter. A miss costs Calder more than a wasted reviewer hour, so no finding is suppressed. The administrator can change the threshold in the running site (see chapter 10).

### 5. Other checks
- Reading step trial on 30 CUAD PDFs: `docs/ingestion-trial-2026-09-14.txt`. All 30 were read; median 98% of words matched CUAD's text.
- Reading step trial on all 510 CUAD PDFs, 8 Dec, after the sponsor asked on 17 Sep for more and harder PDFs: `docs/ingestion-trial-2026-12-08.md`. All 510 were read, a median of 40 clauses each. CUAD has no scans or locked files, so two automated tests cover those. The locked-file test found that a password-protected PDF was reported as damaged; fixed on 8 Dec.
- Label spot-check against the CUAD Labeling Handbook (brief 6.1), 8 Dec: six notes in `docs/verification.md`, section 6.1.
- Clause library check, 8 Dec: for each provision, the share of a labeled clause's five closest library clauses
  that carry the same CUAD label. From 73% (governing law) to 19% (change of control); 41% for uncapped liability.
  `docs/clause-library-check-2026-12-08.md`.
- Question box check, 8 Dec, on a temporary copy of the live database: 15 questions, 11 with an answer written
  by hand in SQL and 4 that ask for contract wording or reviewers' reasons. At low effort 11 of 11 right and 4 of 4
  declined; at the default effort 10 of 11 (it listed every provision with a zero count where the hand-written
  answer listed the one with a dismissal) and 4 of 4. Median about 2 seconds a question; about 13 cents for 15.
  The first run marked one right answer wrong because the grader rounded 0.825 down where Postgres rounds it up;
  the grader was fixed and the check run again. `docs/question-box-check-2026-12-08.md`; the first run is in
  `docs/question-box-check-2026-12-08-first-run.md`.
- Migration rehearsal, 8 Dec: the pre-recording dump of the live database restored on the laptop, then migrations
  0017 to 0019 applied (the library loaded in 5 s; similar clauses for all 19 findings in 4.6 s), and on a second
  database rolled back to 0016 and applied again.
- Deployment, 8 Dec, after a backup: the three migrations applied on the live database, the library loaded in
  11 s and the reading step looked up similar clauses for all 19 findings. Checked as `reviewer`: every review
  page lists similar clauses, Renewals has the Outlook section, and the first question asked on the live site
  ("How many agreements are there in each status?") came back with correct SQL and four rows in 2.9 s. A backup
  taken after the deploy was restored twice on the laptop, the second time with `--clean` as a reset does.
- Each deployment is checked from outside with the list in `docs/deployment-runbook.md`.
- Requirement-by-requirement status: `docs/requirements-checklist.md`.

## Not done

- Usability sessions with outside people: not done as of 2026-11-23 (`docs/risk-log.md`, risk 12; `docs/usability-sessions.md`). Role-play testing on 2026-12-06 found two faults, both fixed; it is not a substitute.
- The AI's confidence score as a predictor of correctness has only been checked on the check set, not on reviewer experience.
