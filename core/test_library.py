"""The clause library: the trigram measure, the closest-wording search, twin detection, the worker step,
the loader, and the review page section. They run on SQLite (the Python measure) and on Postgres (pg_trgm)."""
import gzip
import json
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock, skipUnless

from django.core.management import call_command
from django.db import connection
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from . import clause_library
from .models import Agreement, Clause, ClauseLibraryLoad, Flag, LibraryClause, Provision, Severity, SimilarClause, User

CAP = ("In no event shall either party's liability under this Agreement exceed the fees paid in the twelve months "
       "before the claim.")
LAW = "This Agreement shall be governed by and construed in accordance with the laws of the State of Georgia."
OTHER = "The Supplier shall deliver the goods to the warehouse named in each purchase order within ten days."


class TrigramTests(SimpleTestCase):
    def test_trigrams_match_pg_trgm(self):
        # The examples in the PostgreSQL pg_trgm documentation.
        self.assertEqual(clause_library.trigrams("word"), {"  w", " wo", "wor", "ord", "rd "})
        self.assertAlmostEqual(
            clause_library.similarity(clause_library.trigrams("word"), clause_library.trigrams("two words")), 4 / 11)

    def test_case_and_punctuation_do_not_count(self):
        self.assertEqual(clause_library.trigrams("Governing LAW."), clause_library.trigrams("governing law"))


class LibraryTests(TestCase):
    def setUp(self):
        self.reviewer = User.objects.create_user("rev", password="pw", role=User.Role.REVIEWER)
        requester = User.objects.create_user("req", password="pw", role=User.Role.REQUESTER)
        self.cap_provision = Provision.objects.create(name="Cap on liability", cuad_category="Cap On Liability")
        self.uncapped = Provision.objects.create(name="Uncapped liability", cuad_category="Uncapped Liability")
        rows = [
            ("ACME_SUPPLY", 1, CAP.replace("twelve", "six"), ["Cap On Liability"]),
            ("ACME_SUPPLY", 2, LAW.replace("Georgia", "Delaware"), ["Governing Law"]),
            ("BETA_LICENSE", 1, OTHER, []),
            # The agreement under review is itself a library contract: three of its clauses are here word for word.
            ("TWIN_CONTRACT", 1, CAP, ["Cap On Liability", "Uncapped Liability"]),
            ("TWIN_CONTRACT", 2, LAW, ["Governing Law"]),
            ("TWIN_CONTRACT", 3, OTHER + " Late deliveries are credited.", []),
        ]
        for contract, position, text, labels in rows:
            LibraryClause.objects.create(contract=contract, position=position, text=text, labels=labels)
        self.agreement = Agreement.objects.create(
            vendor="Acme", agreement_type=Agreement.AgreementType.SERVICES, business_unit="Corporate",
            needed_by=timezone.localdate(), document="agreements/acme.pdf", submitted_by=requester,
            status=Agreement.Status.IN_REVIEW)
        clauses = [Clause.objects.create(agreement=self.agreement, position=n, text=text)
                   for n, text in enumerate([CAP, LAW, OTHER + " Late deliveries are credited."], start=1)]
        self.flag = Flag.objects.create(
            agreement=self.agreement, clause=clauses[0], provision=self.cap_provision, severity=Severity.HIGH,
            source_text="liability", reason="Marked present.", source=Flag.Source.MANUAL, created_by=self.reviewer)

    def test_nearest_puts_the_closest_wording_first(self):
        found = clause_library.nearest(CAP, count=2, exclude_contract="TWIN_CONTRACT")
        self.assertEqual((found[0][0].contract, found[0][0].position), ("ACME_SUPPLY", 1))
        self.assertGreater(found[0][1], found[1][1])
        self.assertNotIn("TWIN_CONTRACT", {clause.contract for clause, _ in found})

    def test_an_agreement_that_is_a_library_contract_is_recognised(self):
        self.assertEqual(clause_library.find_twin(self.agreement), "TWIN_CONTRACT")
        Clause.objects.filter(agreement=self.agreement, position__gte=2).update(text="Something else entirely.")
        self.assertEqual(clause_library.find_twin(self.agreement), "")  # one clause of three is not enough

    def test_the_worker_stores_matches_without_the_agreements_own_clauses(self):
        self.assertEqual(clause_library.match_findings(), 1)
        self.flag.refresh_from_db()
        self.agreement.refresh_from_db()
        self.assertIsNotNone(self.flag.similar_checked_at)
        self.assertEqual(self.agreement.library_twin, "TWIN_CONTRACT")
        matches = list(SimilarClause.objects.filter(flag=self.flag).select_related("library_clause"))
        self.assertEqual(len(matches), 3)  # every library clause outside the twin
        self.assertEqual([m.rank for m in matches], [1, 2, 3])
        self.assertNotIn("TWIN_CONTRACT", {m.library_clause.contract for m in matches})
        self.assertEqual(clause_library.match_findings(), 0)  # nothing left to look up

    def test_removed_findings_are_not_looked_up(self):
        Flag.objects.filter(pk=self.flag.pk).update(status=Flag.Status.REMOVED)
        self.assertEqual(clause_library.match_findings(), 0)

    def test_the_review_page_shows_labels_in_playbook_words_and_no_vote(self):
        clause_library.match_findings()
        self.client.force_login(self.reviewer)
        page = self.client.get(reverse("review", args=[self.agreement.pk])).content.decode()
        self.assertIn("Similar clauses in 510 real contracts (3)", page)
        self.assertIn('<span class="label label-same">Cap on liability</span>', page)
        self.assertIn("No CUAD label", page)
        self.assertIn("one of the CUAD contracts (TWIN_CONTRACT)", page)
        self.assertNotIn("read its exceptions", page)  # the uncapped warning is only for uncapped findings
        Flag.objects.filter(pk=self.flag.pk).update(provision=self.uncapped)
        page = self.client.get(reverse("review", args=[self.agreement.pk])).content.decode()
        self.assertIn("read its exceptions", page)

    def test_a_finding_not_looked_up_yet_says_so(self):
        self.client.force_login(self.reviewer)
        page = self.client.get(reverse("review", args=[self.agreement.pk])).content.decode()
        self.assertIn("Not looked up yet", page)

    @skipUnless(connection.vendor == "postgresql", "pg_trgm runs only on Postgres")
    def test_postgres_and_python_agree_on_the_order(self):
        in_database = clause_library.nearest(LAW, count=6)
        wanted = clause_library.trigrams(LAW)
        by_hand = sorted(LibraryClause.objects.all(), reverse=True,
                         key=lambda c: clause_library.similarity(wanted, clause_library.trigrams(c.text)))
        self.assertEqual([c.pk for c, _ in in_database][:3], [c.pk for c in by_hand][:3])
        for clause, score in in_database:
            self.assertAlmostEqual(score, clause_library.similarity(wanted, clause_library.trigrams(clause.text)),
                                   places=4)


class LoaderTests(TestCase):
    def write_library(self, folder, rows):
        path = Path(folder) / "library.jsonl.gz"
        body = "\n".join(json.dumps(row) for row in rows)
        with gzip.open(path, "wt", encoding="utf-8") as out:
            out.write(json.dumps({"clauses": len(rows), "sha256": str(hash(body))}) + "\n" + body + "\n")
        return path

    def test_loading_is_safe_to_repeat_and_a_new_file_replaces_the_old(self):
        rows = [{"contract": "A", "position": n, "text": f"Clause {n} text.", "labels": []} for n in (1, 2)]
        with tempfile.TemporaryDirectory() as folder:
            path = self.write_library(folder, rows)
            with mock.patch("core.management.commands.load_clause_library.LIBRARY_FILE", path):
                call_command("load_clause_library", stdout=StringIO())
                out = StringIO()
                call_command("load_clause_library", stdout=out)
                self.assertIn("already loaded", out.getvalue())
                self.assertEqual(LibraryClause.objects.count(), 2)
                path = self.write_library(folder, rows + [{"contract": "B", "position": 1, "text": "New.",
                                                           "labels": ["Governing Law"]}])
                call_command("load_clause_library", stdout=StringIO())
        self.assertEqual(LibraryClause.objects.count(), 3)
        self.assertEqual(ClauseLibraryLoad.objects.count(), 2)
