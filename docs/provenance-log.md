# Component provenance log

Required by the project brief, section 12.1. One row per module, updated as the project changes.

How each module was made:
- **Framework-generated**: created by a Django or pip command and not changed by hand
- **Predominantly AI-generated**: written by Claude (Claude Code)
- **Substantially modified**: generated code that I then changed in a meaningful way
- **Predominantly hand-written**: written by me

## Code

| Module | What it does | How it was made | Last change |
|---|---|---|---|
| `manage.py` | Command-line entry point for running and managing the project | Framework-generated (`startproject`) | 2026-09-12 |
| `config/settings.py` | Project settings | Framework-generated; AI-edited for the `core` app, the custom user model, uploads, login, environment variables and deployment | 2026-09-14 |
| `config/urls.py` | Maps web addresses to code | Framework-generated; AI-edited to add the login pages and the `core` app | 2026-09-14 |
| `config/asgi.py`, `config/wsgi.py` | How a web host starts the app | Framework-generated (`startproject`) | 2026-09-12 |
| `core/models.py` | Database tables: users and roles, playbook, agreements, clauses, flags, decisions, dispositions, reviewer notes, administrator settings | Predominantly AI-generated; updated for Change Notice 1 | 2026-09-14 |
| `core/admin.py` | Shows the tables in Django's admin screen, including the playbook screen an administrator edits | Predominantly AI-generated | 2026-09-17 |
| `core/migrations/` | Instructions that create and change the tables | Framework-generated (`makemigrations`, from `core/models.py`) | 2026-09-14 |
| `core/urls.py` | The app's web addresses | Predominantly AI-generated | 2026-09-14 |
| `core/views.py` | The pages: intake, submissions, agreement with clause search, identification, review, outcome, queue, reports | Predominantly AI-generated | 2026-09-17 |
| `core/forms.py` | Intake, findings, decision and outcome forms and their input checks | Predominantly AI-generated | 2026-09-14 |
| `core/permissions.py` | Who may see and do what | Predominantly AI-generated | 2026-09-14 |
| `core/review.py` | Review rules: decisions, outcomes, and the agreement's history | Predominantly AI-generated | 2026-09-14 |
| `core/reading.py` | Extracts the text of a PDF or .txt file and splits it into clauses | Predominantly AI-generated | 2026-09-14 |
| `core/rules.py` | Text rules that find some provisions with patterns | Predominantly AI-generated | 2026-09-14 |
| `core/ai_identify.py` | The AI step: asks Claude which provisions an agreement contains, and checks the answer | Predominantly AI-generated | 2026-09-15 |
| `core/auto_identify.py` | Runs automatic identification (rules and the AI) after a document is read | Predominantly AI-generated | 2026-09-15 |
| `core/cuad.py` | Reads CUAD's labels and category descriptions | Predominantly AI-generated | 2026-09-14 |
| `core/evaluation.py` | Scores identification against CUAD's labels and picks the check set | Predominantly AI-generated | 2026-09-14 |
| `core/templates/` | The HTML pages, including the tagging panel on the identification screen | Predominantly AI-generated | 2026-09-17 (UGA header and footer in `base.html`) |
| `core/static/core/site.css` | The site's look: UGA brand colors and typefaces | Predominantly AI-generated | 2026-09-17 |
| `core/static/core/brand/` | University of Georgia logo files | Official files from UGA's brand download center, unchanged (see its README) | 2026-09-17 |
| `core/templatetags/review_extras.py` | Highlights the supporting words inside a clause | Predominantly AI-generated | 2026-09-14 |
| `core/management/commands/seed_demo.py` | Demo logins, playbook and sample agreements | Predominantly AI-generated | 2026-09-14 |
| `core/management/commands/load_playbook.py` | Loads the playbook from `seed/playbook.csv` | Predominantly AI-generated | 2026-09-14 |
| `core/management/commands/process_agreements.py` | The reading worker, outside the web request | Predominantly AI-generated | 2026-09-14 |
| `core/management/commands/try_reading.py` | Tries the reading step on a folder of contracts | Predominantly AI-generated | 2026-09-14 |
| `core/management/commands/count_categories.py` | Counts labeled clauses per CUAD category | Predominantly AI-generated | 2026-09-14 |
| `core/management/commands/evaluate_identification.py` | Scores the rules on the CUAD check set | Predominantly AI-generated | 2026-09-14 |
| `core/management/commands/evaluate_modified.py` | Scores the rules on the modified standard agreements | Predominantly AI-generated | 2026-09-14 |
| `core/tests.py`, `core/test_review.py`, `core/test_auto.py` | Automated checks | Predominantly AI-generated | 2026-09-14 |
| `core/apps.py` | App registration | Framework-generated (`startapp`) | 2026-09-12 |
| `start.sh`, `Procfile`, `.python-version` | How the deployed site starts | Predominantly AI-generated | 2026-09-14 |
| `.gitignore` | Files Git must never save | Predominantly AI-generated | 2026-09-14 |
| `requirements.txt` | Python packages the project needs | Framework-generated (`pip freeze`) | 2026-09-14 |

## Data

| File | What it is | How it was made | Last change |
|---|---|---|---|
| `seed/playbook.csv` | The playbook categories, severities and definitions | Placeholder of the brief's suggested categories, written by Claude; definitions copied from CUAD; the final choice is mine | 2026-09-14 |
| `seed/check_set.txt` | The CUAD contracts used for evaluation | Generated by `evaluate_identification --make-check-set`; mine to change | 2026-09-14 |
| `seed/sample_contracts/` | Demo contracts | Copied unchanged from CUAD (CC BY 4.0) | 2026-09-14 |
| `seed/modified_agreements/` | Modified standard agreements and their answer key | Instructions by Claude; the agreements and answer key are mine to make | 2026-09-14 |

## Documents

Whether this log also covers binder documents, or AI-written text needs the syllabus's prompt-and-response
appendix, is an open question for Dr. Srinivasan.

| Document | How it was made | Last change |
|---|---|---|
| `README.md`, `docs/deployment-runbook.md`, `docs/known-issues.md`, `docs/playbook-maintenance.md`, `docs/code-walkthrough.md`, `docs/technical-presentation-notes.md` | Predominantly AI-generated | 2026-09-14 |
| `docs/study-guide-1-web-app.md`, `docs/study-guide-2-pipeline.md` | Predominantly AI-generated: explanations of the code written for me to study from and be quizzed on | 2026-09-16 |
| `docs/change-log.md` | Predominantly AI-generated (drafted by Claude from Change Notice 1) | 2026-09-14 |
| `docs/ambiguity-log.md`, `docs/risk-log.md`, `docs/threshold-note.md`, `docs/verification.md`, `docs/usability-sessions.md` | Templates and factual entries by Claude; decisions, ratings and reasoning are mine | 2026-09-14 |
| `docs/cuad-category-counts.md`, `docs/evaluation-*.md`, `docs/ingestion-trial-*.txt` | Generated by the project's commands | 2026-09-14 |
| `deploy/lightsail/` (Dockerfile, docker-compose.yml, deploy.sh, README.md) | Predominantly AI-generated (written by Claude when hosting moved from Railway to Lightsail) | 2026-11-03 |
| `docs/final-practice-outline.md`, `docs/final-practice-slides.html` | Predominantly AI-generated (drafted by Claude from the project's own docs and numbers); I present them | 2026-11-18 |
| `docs/managerial-presentation-script.md` (rewritten to follow the final-practice slides) | Predominantly AI-generated (drafted by Claude); I put it in my own words before recording | 2026-11-23 |
| `docs/binder/` (sections 1–13 draft) | Predominantly AI-generated (drafted by Claude from the brief, the change notice, the syllabus outline, the repo docs, the code and git history); I review, correct the [CONFIRM] items and edit before submitting | 2026-11-23 |
| `docs/binder/screenshots/` (11 screens for section 7.3) | Captured by Claude with headless Chrome from a local copy of the app and demo data | 2026-12-01 |
| `docs/final-video-script.md` | Predominantly AI-generated (drafted by Claude from the final-practice slides and the binder); I put it in my own words before recording | 2026-11-30 |
| Uncapped liability figures in the binder, verification, slides and scripts | Corrected by Claude to the re-scored 9/17 run (26% found, 75% wrong; cap on liability 48%) | 2026-12-01 |
| `docs/provenance-log.md` | This log | Predominantly AI-generated | 2026-09-14 |
| `core/forms.py` (2026-12-06 change) | Intake document now required; needed-by and file help text | Predominantly AI-generated | 2026-12-06 |
| `core/tests.py`, `core/test_review.py` (2026-12-06 change) | New tests: missing file, no stray template comment, Decided list, approver nav, status help | Predominantly AI-generated | 2026-12-06 |
| `core/views.py`, `core/urls.py` (2026-12-06 change) | New Decided page (`decided`); clearer submit message | Predominantly AI-generated | 2026-12-06 |
| `core/models.py` (2026-12-06 change) | Plain-words status help (`STATUS_HELP`, `status_help`); no database change | Predominantly AI-generated | 2026-12-06 |
| `core/templates/core/decided.html` | The Decided list | Predominantly AI-generated | 2026-12-06 |
| `core/templates/core/identify.html` (2026-12-06 change) | Removed a duplicated block and a visible template comment | Predominantly AI-generated | 2026-12-06 |
| `core/templates/base.html`, `registration/login.html`, `core/agreement_detail.html`, `core/my_submissions.html`, `core/queue.html`, `core/review.html` (2026-12-06 changes) | Nav (Decided link, approver nav), login hint, status help, review definitions, queue note | Predominantly AI-generated | 2026-12-06 |
| `core/middleware.py` | Friendly refusal: message and redirect instead of 403 | Predominantly AI-generated | 2026-12-07 |
| `core/models.py`, `core/forms.py`, `core/views.py`, `core/templates/core/agreement_detail.html`, `core/migrations/0009_agreement_supersedes.py` (2026-12-07 changes) | Revision link (`supersedes`), form field, detail-page text, refusal messages | Predominantly AI-generated | 2026-12-07 |
| `core/tests.py`, `core/test_review.py` (2026-12-07 changes) | Refusal tests expect a redirect; new tests for the message and the revision link | Predominantly AI-generated | 2026-12-07 |
| `core/permissions.py`, `core/forms.py`, `core/views.py`, `core/review.py`, `core/models.py`, `core/templates/`, `core/migrations/0010_agreement_admin_submission.py` (2026-12-07 submit-role change) | `SUBMIT_ROLES`, administrator exception fields, warning, history row | Predominantly AI-generated | 2026-12-07 |
| `core/models.py`, `core/views.py`, `core/review.py`, `core/templates/core/identify.html`, `agreement_detail.html`, `core/migrations/0011_flag_removal_audit.py` (2026-12-07 removal-audit change) | Removed status, reason fields, audit section, history rows | Predominantly AI-generated | 2026-12-07 |
| `core/reading.py`, `core/forms.py`, `requirements.txt`, `core/tests.py` (2026-12-07 Word support) | `docx_text`, .docx checks, python-docx dependency, tests | Predominantly AI-generated | 2026-12-07 |
| `core/compare.py`, `core/views.py`, `core/urls.py`, `core/templates/core/compare.html`, `review.html`, `core/models.py`, `load_playbook.py`, `seed/playbook.csv`, `core/migrations/0012_provision_measured_reliability.py` (2026-12-07 extras) | Revision comparison and per-finding reliability line | Predominantly AI-generated | 2026-12-07 |
| `core/views.py` `reliability`, `core/urls.py`, `core/templates/core/reliability.html`, `base.html`, `core/test_review.py` (2026-12-07 reliability page) | Reliability page: measured versus live dismissed share | Predominantly AI-generated | 2026-12-07 |
| `core/models.py` (Vendor, renewal fields), `core/views.py` (vendors, renewals, triage, summary, digest, ask_the_data, search), `core/forms.py`, `core/templates/core/` (vendors, vendor_history, renewals, summary, digest, ask_the_data), `core/migrations/0013` to `0016`, `core/management/commands/seed_demo.py`, `config/settings.py` (2026-12-07) | Vendor list, renewal calendar, triage, printable record, weekly page, database triggers and views, full-text search, Ask the data | Predominantly AI-generated | 2026-12-07 |
| `core/clause_library.py`, `core/models.py` (LibraryClause, SimilarClause, ClauseLibraryLoad), `core/templates/core/_similar_clauses.html`, commands `build_clause_library`, `load_clause_library` and `check_clause_library`, `core/test_library.py`, migration 0017 | The clause library: the CUAD clauses with their labels, the trigram search, and the similar clauses under each finding | Predominantly AI-generated | 2026-12-08 |
| `core/calendar_feed.py`, `core/views.py` (renewal_calendar, renewal_calendar_link, the 90-day saved question), `core/templates/core/renewals.html` (Outlook section), `core/test_calendar.py`, migration 0018 | The renewal deadline view and the calendar feed Outlook subscribes to | Predominantly AI-generated | 2026-12-08 |
| `core/questions.py`, `core/views.py` (`ask_the_data`), `core/templates/core/ask_the_data.html`, `core/models.py` (DataQuestion), migration 0019, `core/ai_identify.py` (model, effort and timeout options), `check_questions`, `core/test_questions.py`, `start.sh` (gunicorn workers and timeout) | The question box: plain-English questions answered by AI-written SQL over the reporting views, run as a read-only database role | Predominantly AI-generated | 2026-12-08 |
