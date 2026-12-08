# Deployment runbook (Railway)

> **Out of date since 2026-11-03.** The Railway project was removed on 10/25 and the site now runs on a
> Lightsail server. The current instructions are in `deploy/lightsail/README.md`. This page is kept as the
> record of the first deployment.

The site runs as one Railway service, with a Postgres database and a volume for uploaded files.
`start.sh` starts it: it applies database changes, gathers static files, loads the demo data, and then
runs the website (gunicorn) and the reading step (`process_agreements --watch`) side by side. Both need
the uploaded files, and a Railway volume attaches to only one service, so they share one service.

## First deployment

1. Push the repository to the project GitHub account.
2. In Railway (project account): New Project, then Deploy from GitHub repo, and choose the repository.
3. Add the database: New, then Database, then PostgreSQL. In the web service's Variables, add
   `DATABASE_URL` as a reference to the Postgres service's `DATABASE_URL`.
4. Add a volume to the web service, mounted at `/data`.
5. Set the web service's variables:
   - `DJANGO_SECRET_KEY`: a long random string, for example from
     `python -c "import secrets; print(secrets.token_urlsafe(50))"`
   - `DJANGO_DEBUG` = `0`
   - `MEDIA_ROOT` = `/data/media`
   - `DEMO_PASSWORD`: the password for the four demo logins
   - `ANTHROPIC_API_KEY`: the Anthropic key for the AI step. Without it, the site still works and the
     provisions the AI looks for wait for a person.
6. In the service's Settings, under Networking, generate a public domain. Railway passes the address to
   the app as `RAILWAY_PUBLIC_DOMAIN`, which the app adds to its allowed hosts. If it does not, set
   `DJANGO_ALLOWED_HOSTS` to the address.
7. Deploy. The start command comes from `Procfile` (`bash start.sh`).

## Check after every deployment

- The home page loads over https at the public address.
- Each demo role can log in.
- The work queue shows the sample agreements, and within a minute of starting they move from
  "Not read yet" to "Waiting for identification".
- A small PDF submitted as `requester` is read within about 10 seconds.
- `/admin/` works for `admin` and is styled (static files are served).
- The start log has a clause library line: "Loaded 27557 library clauses" the first time a new library file
  starts, "Clause library already loaded" after that. A few minutes later every finding's "Similar clauses"
  section lists five clauses.
- On "Ask the data", as `reviewer`, ask "How many agreements are there in each status?". The answer shows its SQL
  and a table, and the question appears under "Recent questions".

## Updating

Push to the main branch, and Railway redeploys. `start.sh` applies database changes (migrations).

## Problems

| What you see | Likely cause |
|---|---|
| "Set DJANGO_SECRET_KEY before running with DEBUG off" | The variable is missing. |
| 400 Bad Request | The address is not an allowed host. Set `DJANGO_ALLOWED_HOSTS`. |
| An agreement with history cannot be deleted | The decision record is guarded by triggers. To remove one on purpose, drop the three `*_append_only` triggers on Postgres (`DROP TRIGGER core_disposition_append_only ON core_disposition;` and the same for `core_flagdecision` and `core_agreementnote`), delete, then run `python manage.py migrate core 0015 && python manage.py migrate core` to put them back. |
| 403 when submitting a form | The https address is not trusted for forms; it comes from the allowed hosts. |
| Agreements stay "Not read yet" | The reading step stopped. The service restarts when either process stops; read the logs. |
| Build fails on Python 3.14 | Change `.python-version` to `3.13`. |
| `permission denied to create extension "pg_trgm"` during migrate | The database user cannot add extensions. Run `CREATE EXTENSION pg_trgm;` once as the database owner or a superuser, then start again. |
| `permission denied to create role` during migrate | Migration 0019 creates the role `calder_reader`, which needs a superuser or CREATEROLE. Run `CREATE ROLE calder_reader NOLOGIN;` once as a superuser, then start again. |
| The question box says the answer function "must be owned by the role calder_reader" | The database was restored with `pg_restore --no-owner`, or into a server without the role. Create the role if it is missing (`CREATE ROLE calder_reader NOLOGIN;`), then `ALTER FUNCTION calder_reader.answer(text) OWNER TO calder_reader;`. |
| The question box says the AI is unavailable | No API key, the API is down, or the call took longer than 60 seconds. The saved questions still work. |

Logs are in the service's Deployments tab.

## Rolling back

In the Deployments tab, pick an earlier deployment and choose Redeploy. Database changes are not undone.

To restore a database dump into a new Postgres server, create the role first (`CREATE ROLE calder_reader
NOLOGIN;`) and restore without `--no-owner`, so `calder_reader.answer()` keeps its owner. The function refuses to
run under any other owner.

## Secrets

Keys live only in Railway variables, never in the repository (brief, section 9). If one is ever committed,
rotate it immediately and record the incident in `docs/risk-log.md`.

## Document retention

The retention period is an administrator setting (`/admin/` → Configuration → Document retention days), and it
starts at 0, which keeps every document. Once Calder sets a period, run

    python manage.py purge_documents --dry-run   # what would go
    python manage.py purge_documents             # delete those files

on the deployed service, or add it to a scheduled job. It deletes the uploaded file only: the agreement, its
findings, decisions and outcome stay, and the agreement page records the date the file went.
