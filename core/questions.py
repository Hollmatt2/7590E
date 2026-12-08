"""Plain-English questions on "Ask the data". The AI writes one SQL query over the reporting views; the page shows
the query next to its result, and every question is recorded (DataQuestion).

It is not a chat over a contract (brief, section 5). The answer is rows from the database plus the SQL that
produced them, so a person can check it. The reporting views hold no contract text and nothing people wrote, and
the model is sent only the question and the view definitions below, never rows from the database.

The database decides what a query may read, not this code:
- Postgres (the live site): the query runs inside calder_reader.answer() (migration 0019), a function that runs
  as the role calder_reader, which may read the six reporting views and nothing else. Postgres refuses SET ROLE
  inside such a function, so the query cannot switch back to the app's own role. The query runs in a read-only
  transaction with a statement timeout, and that transaction is rolled back afterwards, so a setting the query
  changes does not stay on the connection.
- SQLite (laptop and tests): the query runs in a separate in-memory database that holds only copies of the
  reporting views' rows, so the tables with contract text are not there to read. That database is read-only,
  and a progress handler stops long queries.
check() below only gives a clearer message for the common cases.
"""
import json
import sqlite3
import time
from datetime import date, datetime
from decimal import Decimal

import sqlparse
from django.conf import settings
from django.db import DatabaseError, connection, transaction

from .ai_identify import AIUnavailable, ask_claude
from .models import DataQuestion, Provision

MAX_ROWS = 200
TIMEOUT_SECONDS = 5  # for running a query
# For writing one. A web request waits for the answer, and gunicorn stops a request after 120 seconds (start.sh),
# so the AI call is stopped after 60 seconds, retries included.
AI_OPTIONS = {"timeout": 30, "max_retries": 1}
AI_DEADLINE_SECONDS = 60

VIEWS = {
    "v_agreements": (
        "agreement_id, vendor, agreement_type, business_unit, status, needed_by, submitted_at, submitted_by, "
        "outcome, outcome_at, outcome_by",
        "One row per submitted agreement. agreement_type: software, services, licensing, logistics, dpa, other. "
        "status: submitted, processing, read_failed, awaiting_id (waiting for a person to mark provisions), "
        "in_review, cleared, cleared_conditions, escalated. outcome: the latest recorded outcome (cleared, "
        "cleared_conditions, escalated) or empty. submitted_by and outcome_by are usernames."),
    "v_findings": (
        "finding_id, agreement_id, vendor, provision, severity, source, status, confidence, created_at",
        "One row per finding (a playbook provision found in an agreement). severity: low, medium, high. "
        "source: rule, keyword, ai, manual. status: open, accepted, dismissed, escalated, removed. A removed "
        "finding was taken out before review: leave removed findings out unless the question is about them. "
        "confidence: 0 to 1, for AI findings only."),
    "v_decisions": (
        "decision_id, finding_id, agreement_id, vendor, provision, action, decided_by, decided_at",
        "One row per reviewer decision on a finding. action: accept, dismiss, escalate. decided_by is a username."),
    "v_renewal_deadlines": (
        "finding_id, agreement_id, vendor, business_unit, contract_end, notice_days, notice_deadline",
        "One row per accepted auto-renewal finding whose dates a reviewer entered. notice_deadline is the last "
        "day to give notice that Calder will not renew."),
    "v_provision_reliability": (
        "provision_id, provision, method, measured_recall, measured_false_flag_rate, decided, dismissed",
        "One row per playbook provision. method: rules or ai. measured_recall and measured_false_flag_rate are "
        "percentages measured on the 40-contract check set. decided and dismissed count reviewer decisions."),
    "v_agreement_summary": (
        "agreement_id, vendor, status, needed_by, submitted_at, findings, removed_findings",
        "One row per agreement with its number of findings, not counting removed ones, and of removed findings."),
}
SCHEMA = {
    "type": "object",
    "properties": {"sql": {"type": "string"}, "explanation": {"type": "string"}},
    "required": ["sql", "explanation"],
    "additionalProperties": False,
}


class QueryRefused(Exception):
    """The query was not run, or the database stopped it. The message says why, for the page."""


def system_prompt():
    engine = "PostgreSQL 17" if connection.vendor == "postgresql" else "SQLite 3"
    today = "CURRENT_DATE" if connection.vendor == "postgresql" else "date('now')"
    views = "\n".join(f"{name}({columns})\n  {about}" for name, (columns, about) in VIEWS.items())
    provisions = ", ".join(Provision.objects.order_by("name").values_list("name", flat=True))
    return (
        "You write one SQL query that answers a question about Calder Industrial Supply's vendor agreement "
        "reviews. You can use only the reporting views below. Contract text, and anything people wrote (reasons, "
        "notes, conditions), are not in them.\n\n"
        f"The database is {engine}. Write SQL for it. For today's date use {today}.\n\n"
        f"Views:\n{views}\n\nProvision names: {provisions}.\n\n"
        "Rules:\n"
        "- Return exactly one SELECT statement (WITH ... SELECT is fine), with no semicolon and no comments.\n"
        "- Give every column a short, readable, unique name.\n"
        f"- Order the rows so the answer is easy to read, and return at most {MAX_ROWS} rows.\n"
        "- If the views cannot answer the question (for example, it asks what a contract says), return an empty "
        "sql and say why in explanation.\n"
        "- explanation: one plain sentence for a non-technical reader saying what the query lists or counts."
    )


def write_sql(question):
    """Ask the AI for (sql, explanation, usage). Raises AIUnavailable."""
    text, usage = ask_claude(system_prompt(), question, SCHEMA, model=settings.AI_QUESTION_MODEL,
                             effort=settings.AI_QUESTION_EFFORT or None, client_options=AI_OPTIONS,
                             deadline_seconds=AI_DEADLINE_SECONDS)
    try:
        answer = json.loads(text)
        return answer["sql"].strip(), answer["explanation"].strip(), usage
    except (ValueError, KeyError, AttributeError) as error:
        raise AIUnavailable("The AI's answer was not in the expected form.") from error


def check(sql):
    """The query without comments or a final semicolon, if it is one SELECT. Raises QueryRefused otherwise.

    Comments go because the query is run inside "SELECT ... FROM (query) AS answer", where a trailing -- comment
    would hide the closing bracket.
    """
    sql = sqlparse.format(sql, strip_comments=True).strip().rstrip(";").strip()
    if not sql:
        raise QueryRefused("The query is empty.")
    if len(sql) > 4000:
        raise QueryRefused("The query is longer than 4,000 characters.")
    statements = [statement for statement in sqlparse.parse(sql) if str(statement).strip()]
    if len(statements) != 1 or statements[0].get_type() != "SELECT":
        raise QueryRefused("Only a single SELECT statement may run.")
    return sql


def run(sql):
    """Run a checked query through the database's own guard. Returns (columns, rows, more_rows)."""
    if connection.vendor == "postgresql":
        return run_on_postgres(sql)
    if connection.vendor == "sqlite":
        return run_on_sqlite(sql)
    raise QueryRefused(f"Questions are not set up for {connection.vendor}.")


def first_line(error):
    return str(error).strip().splitlines()[0] if str(error).strip() else error.__class__.__name__


def run_on_postgres(sql):
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION READ ONLY")
                cursor.execute(f"SET LOCAL statement_timeout = {TIMEOUT_SECONDS * 1000}")
                cursor.execute("SELECT answer FROM calder_reader.answer(%s) AS answer", [sql])
                found = [row[0] for row in cursor.fetchall()]
            transaction.set_rollback(True)  # undo anything the query changed, settings included
    except DatabaseError as error:
        raise QueryRefused(f"The database refused the query: {first_line(error)}") from error
    found = [json.loads(row) if isinstance(row, str) else row for row in found]
    columns = list(found[0]) if found else []
    return columns, [[row.get(column) for column in columns] for row in found[:MAX_ROWS]], len(found) > MAX_ROWS


def plain(value):
    """A value the sqlite3 module stores as text or a number, written the way SQLite's date functions write."""
    if isinstance(value, datetime):
        return str(value)
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def reporting_copy():
    """A new in-memory SQLite database holding only the rows of the reporting views."""
    copy = sqlite3.connect(":memory:")
    with connection.cursor() as cursor:
        for view in VIEWS:
            cursor.execute(f"SELECT * FROM {view}")
            columns = [description[0] for description in cursor.description]
            copy.execute(f"CREATE TABLE {view} ({', '.join(chr(34) + c + chr(34) for c in columns)})")
            copy.executemany(f"INSERT INTO {view} VALUES ({', '.join('?' * len(columns))})",
                             [[plain(value) for value in row] for row in cursor.fetchall()])
    return copy


def sqlite_authorizer(action, *_):
    """Allow reading and functions; refuse everything else (ATTACH, PRAGMA, writes)."""
    allowed = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE)
    return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY


def run_on_sqlite(sql):
    copy = reporting_copy()
    deadline = time.monotonic() + TIMEOUT_SECONDS
    try:
        copy.execute("PRAGMA query_only = ON")
        copy.set_authorizer(sqlite_authorizer)
        copy.set_progress_handler(lambda: int(time.monotonic() > deadline), 10000)
        cursor = copy.execute(f"SELECT * FROM ({sql}) AS answer LIMIT {MAX_ROWS + 1}")
        columns = [description[0] for description in cursor.description]
        found = cursor.fetchall()
    except sqlite3.DatabaseError as error:
        raise QueryRefused(f"The database refused the query: {first_line(error)}") from error
    finally:
        copy.close()
    return columns, [list(row) for row in found[:MAX_ROWS]], len(found) > MAX_ROWS


def tokens(usage):
    """Input tokens (cached ones included) and output tokens (thinking included) of one request."""
    if usage is None:
        return {}
    cached = (getattr(usage, "cache_creation_input_tokens", 0) or 0) + (getattr(usage, "cache_read_input_tokens", 0) or 0)
    return {"input_tokens": usage.input_tokens + cached, "output_tokens": usage.output_tokens}


def ask(question, user):
    """Answer one question and record it. Returns (DataQuestion, columns, rows, more_rows)."""
    record = {"asked_by": user, "question": question, "model": settings.AI_QUESTION_MODEL}
    columns, rows, more = [], [], False
    started = time.monotonic()
    try:
        sql, explanation, usage = write_sql(question)
        record.update(sql=sql, explanation=explanation, ai_seconds=round(time.monotonic() - started, 1),
                      **tokens(usage))
        if not sql:
            record["outcome"] = DataQuestion.Outcome.NOT_ANSWERABLE
        else:
            columns, rows, more = run(check(sql))
            record.update(outcome=DataQuestion.Outcome.ANSWERED, row_count=len(rows))
    except AIUnavailable as error:
        record.update(outcome=DataQuestion.Outcome.AI_UNAVAILABLE, detail=str(error))
    except QueryRefused as error:
        record.update(outcome=DataQuestion.Outcome.REFUSED, detail=str(error))
    return DataQuestion.objects.create(**record), columns, rows, more
