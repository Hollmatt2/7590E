"""The question box on "Ask the data": what reaches the AI, what the database lets a query do, and the record.

The AI is replaced by a stand-in that returns a fixed query, so these tests check the guard, not the model.
The guard tests run on SQLite (the authorizer) and on Postgres (the calder_reader role and function).
"""
import json
from decimal import Decimal
from unittest import mock, skipUnless

from django.db import DatabaseError, connection, transaction
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import questions
from .ai_identify import AIUnavailable, ask_claude
from .models import Agreement, Clause, DataQuestion, Flag, Provision, Severity, User, Vendor

SECRET = "SECRET CONTRACT WORDING"


def ai_writes(sql, explanation="Lists the agreements."):
    return mock.patch("core.questions.ask_claude", return_value=(json.dumps({"sql": sql, "explanation": explanation}), None))


@override_settings(AUTO_IDENTIFY=["rules", "ai"])
class QuestionTests(TestCase):
    def setUp(self):
        requester = User.objects.create_user("req", password="pw", role=User.Role.REQUESTER)
        self.reviewer = User.objects.create_user("rev", password="pw", role=User.Role.REVIEWER)
        Vendor.objects.create(name="Acme")
        agreement = Agreement.objects.create(
            vendor="Acme", agreement_type=Agreement.AgreementType.SERVICES, business_unit="Logistics",
            needed_by=timezone.localdate(), document="agreements/a.pdf", submitted_by=requester,
            status=Agreement.Status.IN_REVIEW)
        clause = Clause.objects.create(agreement=agreement, position=1, text=SECRET)
        Flag.objects.create(agreement=agreement, clause=clause, provision=Provision.objects.create(name="Governing law"),
                            severity=Severity.LOW, source_text=SECRET, reason="Marked.", source=Flag.Source.MANUAL,
                            created_by=self.reviewer)
        self.client.force_login(self.reviewer)

    def ask(self, sql, explanation="Lists the agreements."):
        with ai_writes(sql, explanation):
            response = self.client.post(reverse("ask_the_data"), {"question": "What is there?"})
        record = DataQuestion.objects.first()
        self.assertRedirects(response, f"{reverse('ask_the_data')}?answer={record.pk}")
        return record, self.client.get(response["Location"]).content.decode()

    def test_a_question_is_answered_from_a_view_shown_with_its_sql_and_recorded(self):
        record, page = self.ask("SELECT vendor, business_unit, submitted_by FROM v_agreements ORDER BY vendor;")
        self.assertEqual(record.outcome, DataQuestion.Outcome.ANSWERED)
        self.assertEqual(record.row_count, 1)
        self.assertEqual(record.asked_by, self.reviewer)
        self.assertIn("SELECT vendor, business_unit, submitted_by FROM v_agreements", page)
        self.assertIn("<td>Logistics</td>", page)
        self.assertIn("<td>req</td>", page)

    def test_counting_rows_of_a_view_works(self):
        record, page = self.ask("SELECT provision, COUNT(*) AS findings FROM v_findings GROUP BY provision")
        self.assertEqual(record.outcome, DataQuestion.Outcome.ANSWERED)
        self.assertIn("<td>Governing law</td>", page)

    def test_reading_a_table_is_refused_by_the_database(self):
        record, page = self.ask("SELECT text FROM core_clause")
        self.assertEqual(record.outcome, DataQuestion.Outcome.REFUSED)
        self.assertIn("The database refused the query", record.detail)
        self.assertNotIn(SECRET, page)

    def test_tables_cannot_be_reached_under_a_view_name_or_by_counting(self):
        for sql in ["WITH v_findings AS (SELECT text FROM core_clause) SELECT * FROM v_findings",
                    'WITH "v_findings" AS (SELECT text FROM core_clause) SELECT * FROM "v_findings"',
                    "WITH v_findings AS MATERIALIZED (SELECT text FROM core_clause) SELECT * FROM v_findings",
                    "SELECT * FROM (SELECT text FROM core_clause) AS v_findings",
                    "SELECT COUNT(*) AS n FROM core_clause"]:
            with ai_writes(sql):
                record, _columns, rows, _more = questions.ask("Show the clauses", self.reviewer)
            self.assertEqual(record.outcome, DataQuestion.Outcome.REFUSED, sql)
            self.assertEqual(rows, [], sql)

    def test_a_comment_after_the_query_does_not_break_it(self):
        record, page = self.ask("SELECT vendor FROM v_agreements -- every agreement")
        self.assertEqual(record.outcome, DataQuestion.Outcome.ANSWERED)
        self.assertIn("<td>Acme</td>", page)

    def test_a_semicolon_inside_a_value_is_allowed(self):
        record, _ = self.ask("SELECT vendor FROM v_agreements WHERE vendor <> 'a; b'")
        self.assertEqual(record.outcome, DataQuestion.Outcome.ANSWERED)

    def test_writes_and_second_statements_are_refused(self):
        for sql in ["DELETE FROM core_vendor", "SELECT 1 AS a; DELETE FROM core_vendor",
                    "WITH gone AS (DELETE FROM core_vendor RETURNING id) SELECT * FROM gone"]:
            with ai_writes(sql):
                record, _, _, _ = questions.ask("Delete the vendors", self.reviewer)
            self.assertEqual(record.outcome, DataQuestion.Outcome.REFUSED, sql)
        self.assertEqual(Vendor.objects.count(), 1)

    def test_a_question_the_views_cannot_answer_gets_a_fixed_reply(self):
        record, page = self.ask("", "The views do not hold contract wording.")
        self.assertEqual(record.outcome, DataQuestion.Outcome.NOT_ANSWERABLE)
        self.assertEqual(record.explanation, "The views do not hold contract wording.")  # recorded, not shown
        self.assertIn("The reporting views cannot answer this question.", page)
        self.assertNotIn("The views do not hold contract wording.", page)

    def test_when_the_ai_cannot_be_reached_the_saved_questions_still_work(self):
        with mock.patch("core.questions.ask_claude", side_effect=AIUnavailable("Could not reach the Anthropic API.")):
            response = self.client.post(reverse("ask_the_data"), {"question": "Anything?"}, follow=True)
        self.assertEqual(DataQuestion.objects.get().outcome, DataQuestion.Outcome.AI_UNAVAILABLE)
        self.assertContains(response, "Could not reach the Anthropic API. The saved questions below still work.")
        self.assertContains(response, "Which provisions do reviewers dismiss most?")

    def test_the_model_is_sent_the_view_definitions_and_the_question_and_no_data(self):
        with ai_writes("SELECT 1 AS one") as stand_in:
            questions.ask("How many agreements are in review?", self.reviewer)
        system, user, schema = stand_in.call_args.args
        self.assertEqual(user, "How many agreements are in review?")
        self.assertEqual(stand_in.call_args.kwargs["client_options"], questions.AI_OPTIONS)
        for view in questions.VIEWS:
            self.assertIn(view, system)
        self.assertNotIn("Acme", system)
        self.assertNotIn(SECRET, system)

    def test_a_recent_question_can_be_run_again_from_its_link(self):
        record, _ = self.ask("SELECT vendor FROM v_agreements")
        Vendor.objects.create(name="Beta")  # data changes; the stored SQL runs again on the current data
        page = self.client.get(f"{reverse('ask_the_data')}?answer={record.pk}").content.decode()
        self.assertIn("Recent questions (1)", page)
        self.assertIn("<td>Acme</td>", page)

    def test_the_record_of_questions_cannot_be_changed(self):
        record, _ = self.ask("SELECT vendor FROM v_agreements")
        with self.assertRaises(DatabaseError), transaction.atomic():
            DataQuestion.objects.filter(pk=record.pk).update(question="Something else")

    @override_settings(AUTO_IDENTIFY=["rules"])
    def test_the_box_is_off_when_the_ai_is_switched_off(self):
        page = self.client.get(reverse("ask_the_data")).content.decode()
        self.assertIn("The question box is off because the AI is switched off.", page)
        self.assertNotIn('name="question"', page)
        self.client.post(reverse("ask_the_data"), {"question": "Anything?"})
        self.assertFalse(DataQuestion.objects.exists())

    @skipUnless(connection.vendor == "postgresql", "the calder_reader role exists only on Postgres")
    def test_postgres_refuses_switching_back_to_the_apps_own_role(self):
        record, page = self.ask("SELECT set_config('role', session_user, true) AS r, "
                                "query_to_xml('select text from core_clause', true, true, '') AS x")
        self.assertEqual(record.outcome, DataQuestion.Outcome.REFUSED)
        self.assertIn('cannot set parameter "role"', record.detail)
        self.assertNotIn(SECRET, page)

    @skipUnless(connection.vendor == "postgresql", "the calder_reader role exists only on Postgres")
    def test_postgres_runs_the_query_read_only(self):
        record, _ = self.ask("SELECT lo_create(0) AS lo")
        self.assertEqual(record.outcome, DataQuestion.Outcome.REFUSED)
        self.assertIn("read-only transaction", record.detail)

    @skipUnless(connection.vendor == "postgresql", "the calder_reader role exists only on Postgres")
    def test_a_setting_the_query_changes_does_not_stay_on_the_connection(self):
        record, _ = self.ask("SELECT set_config('default_transaction_read_only', 'on', false) AS changed")
        self.assertEqual(record.outcome, DataQuestion.Outcome.ANSWERED)
        with connection.cursor() as cursor:
            cursor.execute("SHOW default_transaction_read_only")
            self.assertEqual(cursor.fetchone()[0], "off")

    @skipUnless(connection.vendor == "postgresql", "the calder_reader role exists only on Postgres")
    def test_the_answer_function_will_not_run_under_another_owner(self):
        with connection.cursor() as cursor:  # what pg_restore --no-owner would leave behind
            cursor.execute("ALTER FUNCTION calder_reader.answer(text) OWNER TO CURRENT_USER")
        record, _ = self.ask("SELECT vendor FROM v_agreements")
        self.assertEqual(record.outcome, DataQuestion.Outcome.REFUSED)
        self.assertIn("must be owned by the role calder_reader", record.detail)

    def test_a_long_query_is_stopped(self):
        sql = ("WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 100000000) "
               "SELECT COUNT(*) AS c FROM n")
        if connection.vendor == "postgresql":
            sql = "SELECT pg_sleep(5) AS s"
        with mock.patch("core.questions.TIMEOUT_SECONDS", 1), ai_writes(sql):
            record, _, _, _ = questions.ask("Count to a hundred million", self.reviewer)
        self.assertEqual(record.outcome, DataQuestion.Outcome.REFUSED)


class DeadlineTests(SimpleTestCase):
    def test_a_streamed_answer_is_stopped_at_the_deadline(self):
        stream = mock.MagicMock()
        stream.__iter__.return_value = iter(["ping", "ping", "ping"])  # each event would restart a read timeout
        client = mock.MagicMock()
        client.with_options.return_value.beta.messages.stream.return_value.__enter__.return_value = stream
        clock = [0, 10, 70, 80, 90, 100]  # deadline set at 0; events arrive at 10 s and 70 s
        with mock.patch("core.ai_identify.anthropic.Anthropic", return_value=client), \
                mock.patch("core.ai_identify.time.monotonic", side_effect=clock):
            with self.assertRaisesMessage(AIUnavailable, "The AI took longer than 60 seconds."):
                ask_claude("system", "question", {"type": "object"}, model="claude-opus-5-5",
                           client_options={"timeout": 30, "max_retries": 1}, deadline_seconds=60)
        stream.get_final_message.assert_not_called()


class CheckGradingTests(SimpleTestCase):
    def test_rounding_and_extra_columns_do_not_fail_a_right_answer(self):
        from .management.commands.check_questions import same_answer
        expected = [("Cap on liability", 0.825), ("Audit rights", 0.9)]
        got = [["Audit rights", 0.9, 3], ["Cap on liability", Decimal("0.83"), 2]]  # rounded by Postgres, plus a count
        self.assertTrue(same_answer(expected, got))
        self.assertFalse(same_answer(expected, got[:1]))  # a missing row
        self.assertFalse(same_answer([("Cap on liability", 0.825)], [["Cap on liability", 0.84]]))  # a wrong number
        self.assertFalse(same_answer([("Cap on liability", 1)], [["Cap on liability", 2]]))  # a wrong count
