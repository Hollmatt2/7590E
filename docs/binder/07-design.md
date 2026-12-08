# 7. Design

## 7.1 System architecture

The system is one Django web application and one background worker that share a Postgres database. The web app never reads a document itself. Submitting saves the file and a row; the worker does the slow reading and identification afterward (Change Notice 1: submission and analysis cannot share a request).

| Component | What it does | Where |
|---|---|---|
| Browser | Server-rendered HTML pages, no separate front-end app. The manual tagging screen uses a little JavaScript for text selection. | Users' machines |
| Django 6 web app (gunicorn) | Login, roles, intake, queue, review, tagging, reports, document download. Views in `core/views.py`, permission rules in `core/permissions.py`, decision rules in `core/review.py`. Admin screens use Django admin. | `web` container |
| Postgres 17 | All tables in `core/models.py`. Uploaded PDFs are not in the database; they sit on a Docker volume. | `db` container, volume `pgdata` |
| Background worker | `python manage.py process_agreements --watch`. Every 10 seconds it picks up agreements with status "submitted", reads the PDF (`core/reading.py`), splits it into clauses, then runs identification (`core/auto_identify.py`). | Same `web` container as a second process, started by `start.sh` |
| Text rules | Regular-expression rules for categories where text rules measured well, plus administrator keywords (`core/rules.py`). | In-process |
| AI step | Sends clause text and provision definitions to Claude Haiku 4.5 and checks that each returned quote appears in its clause (`core/ai_identify.py`). | Outbound HTTPS to the Anthropic API |
| File storage | Uploaded PDFs, with a retention rule run by `purge_documents`. | Docker volume `media` |
| Hosting | AWS Lightsail instance, Docker Compose (`deploy/lightsail/docker-compose.yml`). The Caddy server already on the box terminates HTTPS and forwards `calder.100-59-211-221.nip.io` to `calder-web:8000`. Secrets are in `/opt/calder/.env`, not in Git. Deploy with `bash deploy/lightsail/deploy.sh`. | Lightsail, since 2026-11-03 |

```mermaid
flowchart LR
    BR["Browser"] -->|"HTTPS"| CD["Caddy<br/>certificate and proxy"]
    CD -->|"calder-web:8000"| WEB
    subgraph LS["AWS Lightsail instance, Docker Compose"]
        subgraph WC["web container"]
            WEB["Django app<br/>gunicorn"]
            WK["Worker<br/>process_agreements --watch"]
        end
        DB[("Postgres 17<br/>volume pgdata")]
        FS[("Uploaded PDFs<br/>volume media")]
        WEB --> DB
        WK --> DB
        WEB --> FS
        WK --> FS
    end
    WK -->|"HTTPS, clause text"| AN["Anthropic API<br/>Claude Haiku 4.5"]
```

Design decisions that shape the architecture:

- **Worker separate from requests.** A large or damaged PDF cannot hang the submit page. An agreement is claimed once, so two workers cannot read the same one (`test_an_agreement_is_only_read_once`).
- **The AI is optional.** If the API fails, the agreement stays "waiting for identification" and a reviewer tags provisions by hand. Remove the AI and the application still works (brief Section 5, architectural test).
- **Every finding quotes the contract.** The AI's quote is checked against the clause; a quote that is not there is dropped.
- **Add-only audit record.** Decisions, dispositions and notes are only added. Database rules (PROTECT) stop deletion of a flag that has a decision.
- **Roles enforced on the server.** Each view is wrapped in `login_required` or `role_required`; the UI hides links, but the check is in the view.

## 7.2 Site map

Built from `config/urls.py` and `core/urls.py`. Solid arrows are links a user follows; the dotted ones are form submissions that redirect back. Access: Public = no login, Any = any signed-in role (requesters see only their own agreements), Staff = reviewer, approver, administrator, Review = reviewer or approver.

```mermaid
flowchart TD
    H["/ Landing page<br/>public"] --> L["/accounts/login/"]
    L --> MY["/agreements/mine/<br/>My submissions<br/>any"]
    MY --> NEW["/agreements/new/<br/>Submit an agreement<br/>requester; admin by exception"]
    NEW -.->|"saved"| MY
    MY --> DET["/agreements/id/<br/>Agreement detail<br/>any, own or staff"]
    DET --> DOC["/agreements/id/document/<br/>file download"]
    L --> Q["/queue/<br/>Work queue<br/>staff"]
    Q --> DET
    DET --> IDF["/agreements/id/identify/<br/>Manual tagging<br/>review roles"]
    IDF -.-> RM["findings/flag/remove/"]
    IDF -.-> FIN["identify/finish/"]
    FIN -.-> DET
    DET --> REV["/agreements/id/review/<br/>Review page<br/>any with access"]
    REV -.-> DEC["findings/flag/decide/"]
    REV -.-> ADD["review/add/"]
    REV -.-> NOTE["review/note/"]
    REV -.-> DISP["review/outcome/"]
    DISP -.-> DET
    Q --> RPT["/reports/<br/>Reports<br/>staff"]
    L --> ADM["/admin/<br/>Provisions, Users, Configuration<br/>administrator"]
```

The review page refuses the request (a redirect to the starting page with a message, not an error page) unless `can_review` is true: the user is a reviewer or approver (an approver only for escalated agreements), the agreement is in a reviewable status, and the user did not submit it. Requesters see the outcome and conditions on the detail page, not the findings.

## 7.3 Wireframes

I did not draw separate mock-ups. Each entry below describes the layout of the built screen, taken from the templates in `core/templates/`. Every page shares one layout from `base.html`: a header with the site name and the university logo, a navigation bar, the page content, and a footer. The navigation shows "Work queue" and "Reports" for staff, "Submit an agreement" and "My submissions" for everyone signed in, and "Log in" or "Log out".

The screenshots are from a local copy of the app with the demo data, taken 2026-12-01 with headless Chrome. Mossimo was run through identification (text rules and the AI step) so the review page has findings. Long pages are cut at 2,600 pixels.

### Landing and login (`home.html`, `registration/login.html`)
Short heading, "Vendor agreement review", one line saying what the site is, and a "Log in" button. The login page is a username and password form.

![Landing and login](screenshots/01-landing.png)
![Landing and login](screenshots/02-login.png)

### Submit an agreement (`submit.html`)
One form: vendor, agreement type (a list of six types), business unit, needed-by date, and a PDF file picker, then a "Submit" button. A past date or a file that is not a PDF is rejected with a message next to the field. After saving, the user goes to the agreement page and the worker reads the file in the background.

![Submit an agreement](screenshots/03-submit.png)

### My submissions (`my_submissions.html`)
A table with columns Vendor, Type, Needed by, Submitted and Status. The vendor links to the agreement page. A link to "Submit an agreement" sits above the table.

![My submissions](screenshots/04-my-submissions.png)

### Agreement detail (`agreement_detail.html`)
Vendor name as the heading, then a block of facts: status, agreement type, business unit, needed-by date, submitted by, and an "Open the file" link. Staff see links to "Identify provisions in this agreement" and "Review the findings and record the outcome". Below: the outcome (and conditions), a Findings table (provision, severity, clause, supporting text, found by, status), Notes, a History table (when, who, what, reason or conditions), and the clauses with a search box. A requester sees the outcome and conditions but not the findings or notes.

![Agreement detail](screenshots/05-agreement-detail.png)

### Work queue (`queue.html`)
Heading "Work queue", then one section per stage with a count, for example "In review (3)". Each section is a table: vendor, type, business unit, needed by, and how long the agreement has waited. Staff only.

![Work queue](screenshots/06-work-queue.png)

### Review page (`review.html`)
Heading "Review: vendor". A line at the top linking back to the agreement details. Then one card per finding: provision name (marked if low confidence), severity, the supporting text shown highlighted in its clause (the whole clause is shown under the finding, with the supporting words highlighted), the reason, a choice of accept, dismiss or escalate, a reason box and a "Record decision" button. Below the findings: Notes with an "Add note" box, "Add a finding identification missed" (a form to add one by hand), and "Outcome for the agreement" with the allowed outcomes, a conditions box and "Record outcome". The outcome is refused until every finding is decided.
Since 2026-12-08, under each finding's clause, a closed section headed "Similar clauses in 510 real contracts"
lists the five closest library clauses with their CUAD labels (not in the screenshot below).

![Review page](screenshots/07-review.png)

### Manual tagging (`identify.html`)
Heading "Identify provisions: vendor". The left side lists the clauses ("Clauses (n)"). I select words in a clause, and a small panel offers "This is" with a provision list and an "Add finding" button (or "Cancel"). An "Add a finding" form is the fallback without JavaScript. "Findings so far (n)" lists what is marked, each with a "Remove" button. At the bottom, "Finish identification and send to review". Removal is possible only before review starts.

![Manual tagging](screenshots/08-manual-tagging.png)

### Reports (`reports.html`)
Heading "Reports". First table, "Agreements waiting, by stage": stage, agreements, median days waiting, longest wait in days. A turnaround figure (median days from submission to first outcome). Second table, "Provisions found most often": provision, times found, agreements, accepted, dismissed, escalated. Staff only.

![Reports](screenshots/09-reports.png)

### Administration (Django admin at `/admin/`)
Django's built-in admin screens, not custom pages. Provisions: list with a form for name, definition, severity, method, agreement types and keywords. Users: list and form with a role field. Configuration: one form with the AI low-confidence threshold and the document retention period. Agreements and flags can be viewed there; the decision, disposition and note tables are registered for inspection.

![Administration, Provisions list](screenshots/10-admin-provisions.png)
![Administration, Configuration](screenshots/11-admin-configuration.png)


## Database design (added 2026-12-07)

The live site runs on Postgres 17; the laptop and the tests use SQLite. The diagram below was generated from the
Django models, so it matches the code.

```mermaid
erDiagram
    USER {
        bigauto id PK
        char password
        datetime last_login
        boolean is_superuser
        char username
        char first_name
        char last_name
        char email
        boolean is_staff
        boolean is_active
        datetime date_joined
        char role
    }
    PROVISION {
        bigauto id PK
        char name
        char cuad_category
        text definition
        positivesmallinteger measured_recall
        positivesmallinteger measured_false_flag_rate
        char default_severity
        char method
        char agreement_types
        text keywords
        text standard_position
        boolean required
    }
    CONFIGURATION {
        bigauto id PK
        float ai_low_confidence
        positiveinteger document_retention_days
        datetime updated_at
    }
    VENDOR {
        bigauto id PK
        char name
        foreignkey added_by FK
        datetime added_at
    }
    AGREEMENT {
        bigauto id PK
        char vendor
        foreignkey vendor_ref FK
        char agreement_type
        char business_unit
        date needed_by
        file document
        datetime document_removed_at
        text extracted_text
        text read_error
        char status
        foreignkey submitted_by FK
        datetime submitted_at
        char admin_initials
        text admin_reason
        foreignkey supersedes FK
        char library_twin
    }
    CLAUSE {
        bigauto id PK
        foreignkey agreement FK
        positiveinteger position
        text text
    }
    FLAG {
        bigauto id PK
        foreignkey agreement FK
        foreignkey provision FK
        foreignkey clause FK
        char kind
        char severity
        text source_text
        text reason
        float confidence
        char source
        char status
        foreignkey created_by FK
        datetime created_at
        foreignkey removed_by FK
        datetime removed_at
        text removed_reason
        date contract_end
        positivesmallinteger notice_days
        datetime similar_checked_at
    }
    FLAGDECISION {
        bigauto id PK
        foreignkey flag FK
        foreignkey decided_by FK
        char action
        text reason
        datetime decided_at
    }
    DISPOSITION {
        bigauto id PK
        foreignkey agreement FK
        foreignkey decided_by FK
        char outcome
        text conditions
        datetime decided_at
    }
    AGREEMENTNOTE {
        bigauto id PK
        foreignkey agreement FK
        foreignkey written_by FK
        text text
        datetime written_at
    }
    CLAUSELIBRARYLOAD {
        bigauto id PK
        char sha256
        positiveinteger clauses
        datetime loaded_at
    }
    LIBRARYCLAUSE {
        bigauto id PK
        char contract
        positiveinteger position
        text text
        json labels
    }
    SIMILARCLAUSE {
        bigauto id PK
        foreignkey flag FK
        foreignkey library_clause FK
        float similarity
        positivesmallinteger rank
    }
    AGREEMENT ||--o{ AGREEMENT : "supersedes"
    AGREEMENT ||--o{ AGREEMENTNOTE : "agreement"
    AGREEMENT ||--o{ CLAUSE : "agreement"
    AGREEMENT ||--o{ DISPOSITION : "agreement"
    AGREEMENT ||--o{ FLAG : "agreement"
    CLAUSE ||--o{ FLAG : "clause"
    FLAG ||--o{ FLAGDECISION : "flag"
    FLAG ||--o{ SIMILARCLAUSE : "flag"
    LIBRARYCLAUSE ||--o{ SIMILARCLAUSE : "library_clause"
    PROVISION ||--o{ FLAG : "provision"
    USER ||--o{ AGREEMENT : "submitted_by"
    USER ||--o{ AGREEMENTNOTE : "written_by"
    USER ||--o{ DISPOSITION : "decided_by"
    USER ||--o{ FLAG : "created_by"
    USER ||--o{ FLAG : "removed_by"
    USER ||--o{ FLAGDECISION : "decided_by"
    USER ||--o{ VENDOR : "added_by"
    VENDOR ||--o{ AGREEMENT : "vendor_ref"
```


Decisions about the database, each with its cost:

- **The decision record cannot be changed.** Decisions on findings (`core_flagdecision`), outcomes
  (`core_disposition`) and notes (`core_agreementnote`) are guarded by database triggers that refuse any update
  or delete, whoever asks. The application never edited them anyway; the trigger makes that a property of the
  data and not a habit of the code. The cost: an agreement that has history cannot be deleted without
  deliberately dropping the trigger (documented in the runbook). Checked on the live database: an `UPDATE` on
  `core_disposition` returns "The decision record is append-only".
- **Six reporting views in plain SQL:** `v_provision_reliability` and `v_agreement_summary` (migration 0016),
  `v_renewal_deadlines` (0018), and `v_agreements`, `v_findings` and `v_decisions` (0019). The Reliability
  numbers, the renewal calendar and the "Ask the data" page read from them, so the reporting logic is visible as
  SQL. None of them holds contract text, reasons or notes.
- **"Ask the data"** has seven fixed, read-only queries shown with their SQL and, since 2026-12-08, a box for a
  question in plain English (REQ-59). There is still no box for typing SQL, because the tables hold contract text.
  For a typed question the AI (Claude Opus 5.5) writes one SQL query over the six reporting views, and the page
  shows that SQL with the rows the database returned for it. The answer is those rows, so it traces to the data,
  and a reader can check the query; the AI's one-sentence description of the query is labeled as the AI's. The
  model is sent the question and the view definitions, never rows. Every question is recorded in
  `core_dataquestion` with its SQL, its outcome, the AI's time and its token counts, and a trigger makes that table
  append-only like the decision record. The database enforces the limit. On Postgres the query runs inside
  `calder_reader.answer()`, a function that runs as the role `calder_reader`, which can read the six views and
  nothing else, in a read-only transaction with a 5-second timeout that is rolled back afterwards. Postgres
  refuses `SET ROLE` inside such a function, so a query cannot switch back to the application's own role, and the
  function refuses to run unless `calder_reader` owns it. On SQLite (laptop and tests) the query runs in a
  separate in-memory database holding only copies of the views' rows. With the AI switched off the box is hidden
  and the fixed queries still work. Measured on a copy of the live data (`docs/question-box-check-2026-12-08.md`):
  at low effort the AI answered all 11 questions with known answers correctly and declined all 4 that ask for
  contract wording or reviewers' reasons, in a median of 1.8 seconds and under one cent a question. At the
  default effort it answered 10 of 11. The site uses low effort.
- **Clause search uses Postgres full-text search** (word endings ignored, best match first) on the live database,
  and falls back to exact-word matching on SQLite or if the database feature fails. No index was added: with 135
  clauses `EXPLAIN` shows a sequential scan, which is the right plan at this size. An index would be worth
  adding at tens of thousands of clauses.
- **A clause library with trigram search (added 2026-12-08).** `core_libraryclause` holds all 27,557 clauses of
  the 510 CUAD contracts, split with the app's own splitter, and the CUAD categories labeled in each. Under each
  finding, the review page lists the five library clauses with the closest wording, found by pg_trgm similarity
  through a GiST trigram index. With the index a search takes about 0.1 s; without it, 2.5 to 5 s. The index uses
  `siglen=2024`, because the default 12-byte signature gave no speed-up on clause-length text. The background
  worker runs the searches and stores the results (`core_similarclause`), so the page never waits for them. When
  the agreement is itself one of the 510 contracts, as the demo agreements are, its own clauses are left out. The
  page shows each clause's labels without counting them into a verdict: across the check set, the share of the
  five closest clauses carrying the same label ran from 73% for governing law down to 19% for change of control,
  and was 41% for uncapped liability (`docs/clause-library-check-2026-12-08.md`). The cost: 75 MB of table and
  index on the server (52 MB of it the index), a 7.4 MB file in the repository, and on SQLite the search runs in
  Python and takes seconds.
- **A renewal deadline view and a calendar feed (added 2026-12-08).** `v_renewal_deadlines` works out each
  accepted auto-renewal's last day to give notice in SQL, contract end minus notice days. It is written once for
  Postgres and once for SQLite, because the two do date arithmetic differently, and a test checks it against the
  Python property the Renewals page uses, 29 February included. A saved question on "Ask the data" lists the
  deadlines in the next 90 days. The same view feeds a calendar address that Outlook subscribes to, with one
  all-day event per deadline. Outlook fetches the address from Microsoft's servers, which cannot log in, so the
  address carries a 32-character secret for each person. It answers only while it is that person's latest
  address, their account is active and their role can see renewals. The cost: it is the one address not behind a
  login. It returns the vendor, the business unit, the dates and a link to the agreement page, which still needs a
  login; no contract text and nothing a reviewer wrote.
- **Vendors are a table.** Intake only accepts a vendor already in the list; an administrator adds new ones first.
  Names are unique ignoring capitals, which a database constraint enforces.
- **Backup and restore tested** on the live database on 2026-12-07: a `pg_dump` restored into a scratch database
  had the same row counts as the live one (agreements 5, findings 19, decisions 6, outcomes 2, clauses 135,
  vendors 5), then the scratch database was dropped. Server snapshots also exist.
