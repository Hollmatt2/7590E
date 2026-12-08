"""The renewal calendar: a per-person secret address for the calendar feed, and v_renewal_deadlines, the SQL view
that works out each accepted auto-renewal's last day to give notice. The feed, the Renewals saved question on
"Ask the data" and the Renewals page check against it.

Written twice, like migration 0016, because Postgres and SQLite do date arithmetic differently.
"""

from django.db import migrations, models


COLUMNS = """f.id AS finding_id, a.id AS agreement_id, a.vendor, a.business_unit, f.contract_end, f.notice_days"""
SOURCE = """FROM core_flag f JOIN core_agreement a ON a.id = f.agreement_id
        WHERE f.status = 'accepted' AND f.contract_end IS NOT NULL AND f.notice_days IS NOT NULL"""
DEADLINE = {
    "postgresql": "f.contract_end - f.notice_days",  # date minus a whole number of days is a date
    "sqlite": "date(f.contract_end, '-' || f.notice_days || ' days')",
}


def create_view(apps, schema_editor):
    deadline = DEADLINE[schema_editor.connection.vendor]
    schema_editor.execute(f"CREATE VIEW v_renewal_deadlines AS SELECT {COLUMNS}, {deadline} AS notice_deadline {SOURCE}")


def drop_view(apps, schema_editor):
    schema_editor.execute("DROP VIEW IF EXISTS v_renewal_deadlines")


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0017_clause_library'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='calendar_token',
            field=models.CharField(blank=True, max_length=64, null=True, unique=True),
        ),
        migrations.RunPython(create_view, drop_view),
    ]
