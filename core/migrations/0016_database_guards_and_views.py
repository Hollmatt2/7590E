"""Rules and reporting views that live in the database itself.

1. The record of decisions is append-only. Decisions on findings, outcomes and notes can be added but never
   changed or deleted: a trigger refuses, whoever asks (the app, the admin screen, or someone at a SQL prompt).
2. Two reporting views, written in plain SQL, that the "Ask the data" page and the reports read from.

Written twice because Postgres (the live site) and SQLite (laptop and tests) spell triggers differently.
To remove an agreement that has history on purpose, see docs/deployment-runbook.md (it names the trigger to drop).
"""
from django.db import migrations

TABLES = ["core_flagdecision", "core_disposition", "core_agreementnote"]
MESSAGE = "The decision record is append-only: rows cannot be changed or deleted."

VIEWS = {
    "v_provision_reliability": """
        SELECT p.id AS provision_id, p.name AS provision, p.method,
               p.measured_recall, p.measured_false_flag_rate,
               COUNT(f.id) AS decided,
               SUM(CASE WHEN f.status = 'dismissed' THEN 1 ELSE 0 END) AS dismissed
        FROM core_provision p
        LEFT JOIN core_flag f ON f.provision_id = p.id AND f.status NOT IN ('open', 'removed')
        GROUP BY p.id, p.name, p.method, p.measured_recall, p.measured_false_flag_rate
    """,
    "v_agreement_summary": """
        SELECT a.id AS agreement_id, a.vendor, a.status, a.needed_by, a.submitted_at,
               (SELECT COUNT(*) FROM core_flag f WHERE f.agreement_id = a.id AND f.status <> 'removed') AS findings,
               (SELECT COUNT(*) FROM core_flag f WHERE f.agreement_id = a.id AND f.status = 'removed') AS removed_findings
        FROM core_agreement a
    """,
}


def forwards(apps, schema_editor):
    connection = schema_editor.connection
    for name, query in VIEWS.items():
        schema_editor.execute(f"CREATE VIEW {name} AS {query}")
    if connection.vendor == "postgresql":
        schema_editor.execute(
            f"CREATE FUNCTION calder_refuse_change() RETURNS trigger AS $$ "
            f"BEGIN RAISE EXCEPTION '{MESSAGE}'; END; $$ LANGUAGE plpgsql")
        for table in TABLES:
            schema_editor.execute(
                f"CREATE TRIGGER {table}_append_only BEFORE UPDATE OR DELETE ON {table} "
                f"FOR EACH ROW EXECUTE FUNCTION calder_refuse_change()")
    elif connection.vendor == "sqlite":
        for table in TABLES:
            for action in ("UPDATE", "DELETE"):
                schema_editor.execute(
                    f"CREATE TRIGGER {table}_no_{action.lower()} BEFORE {action} ON {table} "
                    f"BEGIN SELECT RAISE(ABORT, '{MESSAGE}'); END")


def backwards(apps, schema_editor):
    connection = schema_editor.connection
    for table in TABLES:
        if connection.vendor == "postgresql":
            schema_editor.execute(f"DROP TRIGGER IF EXISTS {table}_append_only ON {table}")
        else:
            for action in ("update", "delete"):
                schema_editor.execute(f"DROP TRIGGER IF EXISTS {table}_no_{action}")
    if connection.vendor == "postgresql":
        schema_editor.execute("DROP FUNCTION IF EXISTS calder_refuse_change()")
    for name in VIEWS:
        schema_editor.execute(f"DROP VIEW IF EXISTS {name}")


class Migration(migrations.Migration):
    dependencies = [("core", "0015_flag_renewal_dates")]
    operations = [migrations.RunPython(forwards, backwards)]
