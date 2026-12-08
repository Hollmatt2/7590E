# Known issues

Written honestly, as the brief asks (section 11). Update it whenever something changes.

## Reading documents
- About 5% of clauses are cut by the 3,000-character limit instead of at a heading, mostly in long contracts
  whose headings follow no pattern the splitter knows (`docs/ingestion-trial-2026-09-14.txt`).
- Scanned PDFs have no text layer and cannot be read. The agreement is marked "Could not read document";
  there is no text recognition (OCR).
- An agreement that could not be read cannot be retried in the app. It has to be submitted again.
- One contract's text matched CUAD's own text for only 92% of its words (a Soupman franchise agreement).
  Not investigated.

## Identification
- The text rules miss 20–68% of labeled clauses, and 22–73% of their flags are wrong, depending on the
  category (`docs/evaluation-rules-2026-09-14.md`). They are not reliable on their own.
- The AI step (Claude Haiku 4.5 by default) looks for eight of the ten playbook categories; text rules cover
  insurance and audit rights. Measured on the 40-contract check set on 2026-09-17
  (`docs/evaluation-ai-2026-09-17.md`). Without an API key those eight categories wait for a person.
- The AI's confidence score is its own estimate. How well it predicts correctness has not been measured yet.
- Findings removed on the identification screen are kept with a reason and shown in an audit section (changed
  2026-12-07). They cannot be restored; a reviewer who removes one by mistake adds it again by hand.
- Playbook keywords are only as good as the words chosen. They are searched literally, so a category whose
  clauses share no common phrasing (uncapped liability) gains nothing from them; see `docs/playbook-selection.md`.

- The clause search finds words, not meaning. It is exact about what it is asked for, which makes it a good
  backstop for a specific suspicion and no substitute for identification.

- The system identifies the topic of a clause, not which way the obligation runs. An assignment clause that
  permits free assignment is still flagged as an assignment restriction (`docs/verification.md`, 6.3).

- Tagging works inside one clause at a time. A selection that crosses two clauses is ignored rather than
  split, and there is no whole-document markup view yet (sponsor feedback, 2026-09-17).

## Review and record
- A finished review cannot be reopened.
- A revised contract is linked to the original, and "See what changed" compares the two clause by clause
  (`core/compare.py`). If a revision renumbers its clauses and the numbers have no closing period or bracket
  ("10.6 Term" rather than "10.6. Term"), the renumbered clauses show as changed even when their words are the
  same. Found 2026-12-08; not fixed.
- Reviewer notes cannot be edited or deleted, by design; a correction is another note.
- Nothing runs `purge_documents` on a schedule yet: an administrator runs it, or it is added to the
  deployment once Calder sets a retention period.
- A finding's text and clause cannot be edited after it is added; it can only be dismissed with a reason.
- The similar clauses under each finding come from CUAD's own text, split by the app's splitter. 682 of the 27,557
  library clauses (2.5%) could not be placed in their contract's text, so they show no labels even where the
  lawyers labeled them.
- On SQLite (a laptop, the tests) the similar-clause search runs in Python and takes seconds per finding against
  the full library. The live site uses Postgres and its trigram index, about 0.1 s a search.
- The renewal calendar address works without a login. Anyone who has it sees vendor names and deadline dates
  until its owner makes a new address on the Renewals page.
- Outlook decides how often it checks a subscribed calendar, so a new deadline can take hours to appear there.
  The feed asks for a reminder 14 days ahead; whether a calendar app shows reminders for a subscribed calendar is
  up to the app.

## Question box (added 2026-12-08)
- The AI can write a query that answers a different question from the one asked. The page shows the SQL next to
  the rows and labels the one-sentence description as the AI's, so a reader can check it. Measured on 8 Dec with
  `python manage.py check_questions` on a copy of the live data: 11 of 11 questions with known answers right at
  low effort, the setting the site uses, and all 4 questions about contract wording or reviewers' reasons
  declined. Eleven questions on a demo database of five agreements is a small test.
- Each question is one call to Claude Opus 5.5 while the page waits. The call is stopped after 60 seconds,
  retries included, and gunicorn allows a request 120 seconds. The first question on the live site took 2.9
  seconds and 1,408 tokens, under one cent.
- Each question is billed by tokens; the record of questions (`core_dataquestion`) keeps the counts.
- On SQLite (the laptop) each question copies the six views into a new in-memory database. That is quick at demo
  size and would be slow on a large database. The live site uses Postgres, where the query runs as the
  `calder_reader` role instead.

## Operations
- The website and the reading step run in one container (`calder-web-1` on the Lightsail server). If the
  reading step stops, the whole container restarts.
- The app sends no email notifications.
