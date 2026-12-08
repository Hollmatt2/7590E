"""The clause library (core/clause_library.py), its matches, and on Postgres the trigram index that searches it.

pg_trgm ships with Postgres; CREATE EXTENSION needs a database owner or superuser, which the app's user is on the
live server. siglen=2024 makes the index's signatures long enough for clause-length text; with the default (12)
nearly every clause looks alike to the index and the search falls back to reading the whole table.
"""

import django.db.models.deletion
from django.db import migrations, models


INDEX = "core_libraryclause_text_trgm"


def add_trigram_index(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
        schema_editor.execute(f"CREATE INDEX {INDEX} ON core_libraryclause USING gist (text gist_trgm_ops(siglen=2024))")


def drop_trigram_index(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(f"DROP INDEX IF EXISTS {INDEX}")  # the extension stays; other things may use it


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0016_database_guards_and_views'),
    ]

    operations = [
        migrations.CreateModel(
            name='ClauseLibraryLoad',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('sha256', models.CharField(max_length=64)),
                ('clauses', models.PositiveIntegerField()),
                ('loaded_at', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='LibraryClause',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('contract', models.CharField(max_length=200)),
                ('position', models.PositiveIntegerField()),
                ('text', models.TextField()),
                ('labels', models.JSONField(default=list)),
            ],
        ),
        migrations.AddField(
            model_name='agreement',
            name='library_twin',
            field=models.CharField(blank=True, max_length=200, null=True),
        ),
        migrations.AddField(
            model_name='flag',
            name='similar_checked_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name='SimilarClause',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('similarity', models.FloatField()),
                ('rank', models.PositiveSmallIntegerField()),
                ('flag', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='similar_clauses', to='core.flag')),
                ('library_clause', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to='core.libraryclause')),
            ],
            options={
                'ordering': ['flag', 'rank'],
            },
        ),
        migrations.RunPython(add_trigram_index, drop_trigram_index),
    ]
