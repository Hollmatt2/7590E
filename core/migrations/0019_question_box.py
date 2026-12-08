"""The question box on "Ask the data" (core/questions.py): the record of questions, three more reporting views,
and on Postgres the read-only role and function the AI's queries run through.

The views hold no contract text and nothing people wrote (reasons, notes, conditions). On Postgres the role
calder_reader may read the six reporting views and nothing else, and calder_reader.answer() runs a query as that
role in read-only mode. Creating a role needs a superuser or CREATEROLE; the live server's database user is a
superuser. Roles belong to the whole Postgres server, so the role is created only if it is missing.

The answer function refuses to run unless calder_reader owns it. A dump restored into a new server needs
the role first (CREATE ROLE calder_reader NOLOGIN), or the owner is lost and the question box stops working.

On SQLite, a later migration that rebuilds core_agreement, core_flag, core_user or core_provision has to drop
and recreate the views that read them (see migration 0017's note on library_twin).
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


LATEST_OUTCOME = """(SELECT {column} FROM core_disposition d JOIN core_user du ON du.id = d.decided_by_id
        WHERE d.agreement_id = a.id ORDER BY d.decided_at DESC, d.id DESC LIMIT 1)"""
VIEWS = {
    "v_agreements": f"""
        SELECT a.id AS agreement_id, a.vendor, a.agreement_type, a.business_unit, a.status, a.needed_by,
               a.submitted_at, u.username AS submitted_by,
               {LATEST_OUTCOME.format(column="d.outcome")} AS outcome,
               {LATEST_OUTCOME.format(column="d.decided_at")} AS outcome_at,
               {LATEST_OUTCOME.format(column="du.username")} AS outcome_by
        FROM core_agreement a JOIN core_user u ON u.id = a.submitted_by_id""",
    "v_findings": """
        SELECT f.id AS finding_id, f.agreement_id, a.vendor, p.name AS provision, f.severity, f.source, f.status,
               f.confidence, f.created_at
        FROM core_flag f JOIN core_agreement a ON a.id = f.agreement_id JOIN core_provision p ON p.id = f.provision_id""",
    "v_decisions": """
        SELECT d.id AS decision_id, d.flag_id AS finding_id, f.agreement_id, a.vendor, p.name AS provision, d.action,
               u.username AS decided_by, d.decided_at
        FROM core_flagdecision d JOIN core_flag f ON f.id = d.flag_id JOIN core_agreement a ON a.id = f.agreement_id
        JOIN core_provision p ON p.id = f.provision_id JOIN core_user u ON u.id = d.decided_by_id""",
}
READABLE = [*VIEWS, "v_renewal_deadlines", "v_provision_reliability", "v_agreement_summary"]
TABLE = "core_dataquestion"
MESSAGE = "The record of questions is append-only: rows cannot be changed or deleted."
POSTGRES = [
    "DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'calder_reader') THEN "
    "CREATE ROLE calder_reader NOLOGIN; END IF; END $$",
    "CREATE SCHEMA IF NOT EXISTS calder_reader AUTHORIZATION calder_reader",
    f"GRANT SELECT ON {', '.join(READABLE)} TO calder_reader",
    # STABLE: Postgres runs everything inside it read-only. SECURITY DEFINER: it runs as its owner, calder_reader,
    # and Postgres refuses SET ROLE (and set_config('role', ...)) inside it, so a query cannot switch back.
    "CREATE OR REPLACE FUNCTION calder_reader.answer(query text) RETURNS SETOF json "
    "LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $f$ "
    # It refuses to run unless calder_reader owns it, so a restore that loses the owner (pg_restore --no-owner)
    # cannot leave it running the AI's SQL as a superuser.
    "BEGIN "
    "IF current_user <> 'calder_reader' OR (SELECT rolsuper FROM pg_roles WHERE rolname = current_user) THEN "
    "RAISE EXCEPTION 'calder_reader.answer() must be owned by the role calder_reader, which may not be a superuser'; "
    "END IF; "
    "RETURN QUERY EXECUTE 'SELECT to_json(answer) FROM (' || query || ') AS answer LIMIT 201'; END $f$",
    "ALTER FUNCTION calder_reader.answer(text) OWNER TO calder_reader",
    "REVOKE ALL ON FUNCTION calder_reader.answer(text) FROM PUBLIC",
    "GRANT EXECUTE ON FUNCTION calder_reader.answer(text) TO CURRENT_USER",
    "CREATE FUNCTION calder_refuse_question_change() RETURNS trigger AS $$ "
    f"BEGIN RAISE EXCEPTION '{MESSAGE}'; END; $$ LANGUAGE plpgsql",
    f"CREATE TRIGGER {TABLE}_append_only BEFORE UPDATE OR DELETE ON {TABLE} "
    "FOR EACH ROW EXECUTE FUNCTION calder_refuse_question_change()",
]


def forwards(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    for name, query in VIEWS.items():
        schema_editor.execute(f"CREATE VIEW {name} AS {query}")
    if vendor == "postgresql":
        for statement in POSTGRES:
            schema_editor.execute(statement)
    elif vendor == "sqlite":
        for action in ("UPDATE", "DELETE"):
            schema_editor.execute(f"CREATE TRIGGER {TABLE}_no_{action.lower()} BEFORE {action} ON {TABLE} "
                                  f"BEGIN SELECT RAISE(ABORT, '{MESSAGE}'); END")


def backwards(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    if vendor == "postgresql":
        schema_editor.execute(f"DROP TRIGGER IF EXISTS {TABLE}_append_only ON {TABLE}")
        schema_editor.execute("DROP FUNCTION IF EXISTS calder_refuse_question_change()")
        schema_editor.execute("DROP SCHEMA IF EXISTS calder_reader CASCADE")
        schema_editor.execute("REVOKE SELECT ON v_renewal_deadlines, v_provision_reliability, v_agreement_summary "
                              "FROM calder_reader")
    elif vendor == "sqlite":
        for action in ("update", "delete"):
            schema_editor.execute(f"DROP TRIGGER IF EXISTS {TABLE}_no_{action}")
    for name in VIEWS:
        schema_editor.execute(f"DROP VIEW IF EXISTS {name}")
    # The role stays: other databases on the same server may still use it.


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0018_renewal_calendar'),
    ]

    operations = [
        migrations.CreateModel(
            name='DataQuestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('asked_at', models.DateTimeField(auto_now_add=True)),
                ('question', models.TextField()),
                ('sql', models.TextField(blank=True)),
                ('explanation', models.TextField(blank=True)),
                ('model', models.CharField(blank=True, max_length=60)),
                ('outcome', models.CharField(choices=[('answered', 'Answered'), ('not_answerable', 'Not answerable from the reporting views'), ('refused', 'Query refused'), ('ai_unavailable', 'AI unavailable')], max_length=20)),
                ('row_count', models.PositiveIntegerField(blank=True, null=True)),
                ('detail', models.TextField(blank=True)),
                ('ai_seconds', models.FloatField(blank=True, null=True)),
                ('input_tokens', models.PositiveIntegerField(blank=True, null=True)),
                ('output_tokens', models.PositiveIntegerField(blank=True, null=True)),
                ('asked_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='data_questions', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-asked_at', '-pk'],
            },
        ),
        migrations.RunPython(forwards, backwards),
    ]
