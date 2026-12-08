"""Automated checks. Run them with:  python manage.py test"""
import io
import shutil
import tempfile
from datetime import timedelta
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image, ImageDraw

from .models import Agreement, AgreementNote, Clause, Configuration, Flag, Provision, Severity, User, Vendor
from .compare import compare_clauses, summarize
from .reading import read_agreement, split_into_clauses

# Tests save uploads in a throwaway folder, never in the real media/ folder.
TEST_MEDIA = tempfile.mkdtemp()

PDF_BYTES = b"%PDF-1.4\n% a tiny stand-in for a real contract\n"

# A short contract used by the reading tests. It should split into 5 clauses: the title joins
# clause 1 because it is short, and the "It renews" line belongs to clause 2.
SAMPLE_LINES = [
    "MASTER SERVICES AGREEMENT",
    "1. Definitions. In this Agreement the following terms have the meanings below.",
    "2. Term. This Agreement begins on the Effective Date and continues for one year.",
    "It renews automatically for one-year terms unless either party gives notice.",
    "3. Limitation of Liability. Neither party is liable for indirect damages.",
    "3.1 The total liability of each party is capped at the fees paid in twelve months.",
    "4. Governing Law. This Agreement is governed by the laws of the State of Georgia.",
]


def make_pdf(lines):
    """Build a small, real, one-page PDF containing these lines, so the tests need no sample files."""
    escaped = [line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in lines]
    stream = ("BT /F1 11 Tf 14 TL 72 760 Td " + " ".join(f"({line}) '" for line in escaped) + " ET").encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref_at = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    pdf += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref_at)
    return bytes(pdf)


@override_settings(MEDIA_ROOT=TEST_MEDIA)
class IntakeTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA, ignore_errors=True)

    def setUp(self):
        self.requester = User.objects.create_user("req", password="pw", role=User.Role.REQUESTER)
        self.other = User.objects.create_user("other", password="pw", role=User.Role.REQUESTER)
        self.reviewer = User.objects.create_user("rev", password="pw", role=User.Role.REVIEWER)
        for name in ("Acme Software", "Acme v2"):
            Vendor.objects.create(name=name)

    def form_data(self, **changes):
        """A valid intake form. Pass a field name to replace one value, e.g. form_data(vendor="")."""
        data = {
            "vendor": "Acme Software",
            "agreement_type": Agreement.AgreementType.SOFTWARE,
            "business_unit": "Atlanta DC",
            "needed_by": (timezone.localdate() + timedelta(days=14)).isoformat(),
            "document": SimpleUploadedFile("acme.pdf", PDF_BYTES, content_type="application/pdf"),
        }
        data.update(changes)
        return data

    def submit_as(self, username, **changes):
        self.client.login(username=username, password="pw")
        return self.client.post(reverse("submit_agreement"), self.form_data(**changes))

    def test_landing_page_is_public(self):
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_pages_past_the_landing_page_need_a_login(self):
        response = self.client.get(reverse("submit_agreement"))
        self.assertRedirects(response, reverse("login") + "?next=" + reverse("submit_agreement"))

    def test_submitting_saves_the_agreement_without_reading_it(self):
        response = self.submit_as("req")
        agreement = Agreement.objects.get()
        self.assertRedirects(response, reverse("agreement_detail", args=[agreement.pk]))
        self.assertEqual(agreement.status, Agreement.Status.SUBMITTED)
        self.assertEqual(agreement.submitted_by, self.requester)
        self.assertFalse(agreement.clauses.exists())  # reading happens later, in process_agreements

    def test_a_renamed_file_that_is_not_a_pdf_is_rejected(self):
        fake = SimpleUploadedFile("contract.pdf", b"PK\x03\x04 really a Word file", content_type="application/pdf")
        response = self.submit_as("req", document=fake)
        self.assertContains(response, "not a readable PDF")
        self.assertFalse(Agreement.objects.exists())

    def test_submitting_without_a_file_shows_an_error_instead_of_crashing(self):
        self.client.login(username="req", password="pw")
        data = self.form_data()
        del data["document"]  # the browser sends no file at all
        response = self.client.post(reverse("submit_agreement"), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required")
        self.assertFalse(Agreement.objects.exists())

    def test_a_past_needed_by_date_is_rejected(self):
        yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()
        response = self.submit_as("req", needed_by=yesterday)
        self.assertContains(response, "already past")
        self.assertFalse(Agreement.objects.exists())

    def test_a_refused_page_explains_itself_instead_of_showing_an_error(self):
        self.submit_as("req")
        agreement = Agreement.objects.get()
        self.client.login(username="other", password="pw")
        response = self.client.get(reverse("agreement_detail", args=[agreement.pk]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "submitted by someone else")
        self.assertContains(response, "not a fault")
        self.client.login(username="req", password="pw")
        response = self.client.get(reverse("work_queue"), follow=True)
        self.assertContains(response, "not part of the Requester role")

    def test_the_intake_form_takes_word_files_and_refuses_other_types(self):
        ok = self.submit_as("req", document=SimpleUploadedFile("a.docx", b"PK\x03\x04 stand-in"))
        self.assertEqual(Agreement.objects.count(), 1)
        response = self.submit_as("req", document=SimpleUploadedFile("a.docx", b"not a zip"))
        self.assertContains(response, "not a readable Word")
        response = self.submit_as("req", document=SimpleUploadedFile("a.doc", b"PK old format"))
        self.assertContains(response, "save as .docx")
        self.assertEqual(Agreement.objects.count(), 1)

    def test_only_a_vendor_in_the_list_can_be_submitted_for(self):
        response = self.submit_as("req", vendor="Brand New Co")
        self.assertContains(response, "is not in the vendor list")
        self.assertFalse(Agreement.objects.exists())
        self.submit_as("req", vendor="  acme   software ")  # typed any way: stored as the list's spelling
        agreement = Agreement.objects.get()
        self.assertEqual(agreement.vendor, "Acme Software")
        self.assertEqual(agreement.vendor_ref.name, "Acme Software")
        page = self.client.get(reverse("submit_agreement"))
        self.assertContains(page, '<option value="Acme Software">')

    def test_only_an_administrator_adds_vendors_and_staff_see_the_history(self):
        User.objects.create_user("adm", password="pw", role=User.Role.ADMIN)
        self.client.login(username="rev", password="pw")
        self.assertEqual(self.client.post(reverse("vendors"), {"name": "Nope"}).status_code, 302)
        self.assertFalse(Vendor.objects.filter(name="Nope").exists())
        self.client.login(username="adm", password="pw")
        self.client.post(reverse("vendors"), {"name": "Zed Corp"})
        self.client.post(reverse("vendors"), {"name": "ZED corp"})  # same vendor, different capitals
        self.assertEqual(Vendor.objects.filter(name__iexact="zed corp").count(), 1)
        self.submit_as("req")
        self.client.login(username="rev", password="pw")
        vendor = Vendor.objects.get(name="Acme Software")
        self.assertContains(self.client.get(reverse("vendor_history", args=[vendor.pk])), "Acme Software")

    def test_reviewers_and_approvers_cannot_submit(self):
        User.objects.create_user("app", password="pw", role=User.Role.APPROVER)
        for name in ("rev", "app"):
            response = self.submit_as(name)
            self.assertEqual(response.status_code, 302)
            self.assertFalse(Agreement.objects.exists())

    def test_an_administrator_must_give_initials_a_reason_and_confirm(self):
        User.objects.create_user("adm", password="pw", role=User.Role.ADMIN)
        page = self.client.get(reverse("submit_agreement"))  # not logged in yet: login page
        self.client.login(username="adm", password="pw")
        page = self.client.get(reverse("submit_agreement"))
        self.assertContains(page, "should not normally submit")
        response = self.submit_as("adm")
        self.assertContains(response, "This field is required")
        self.assertFalse(Agreement.objects.exists())
        reason = "The regional manager is travelling and asked me to send the Acme renewal."
        response = self.submit_as("adm", admin_initials="mh", admin_reason=reason, admin_confirm="on")
        agreement = Agreement.objects.get()
        self.assertEqual(agreement.admin_initials, "MH")
        self.assertEqual(agreement.admin_reason, reason)
        self.client.login(username="rev", password="pw")
        page = self.client.get(reverse("agreement_detail", args=[agreement.pk]))
        self.assertContains(page, "Submitted by an administrator as an exception")
        self.assertContains(page, "regional manager is travelling")

    def test_requesters_are_not_asked_for_a_reason(self):
        self.submit_as("req")
        self.assertEqual(Agreement.objects.get().admin_reason, "")

    def test_a_revision_links_to_the_original_and_back(self):
        self.submit_as("req")
        original = Agreement.objects.get()
        response = self.submit_as("req", supersedes=original.pk, vendor="Acme v2")
        revision = Agreement.objects.get(vendor="Acme v2")
        self.assertEqual(revision.supersedes, original)
        page = self.client.get(reverse("agreement_detail", args=[revision.pk]))
        self.assertContains(page, "This is a revised version of")
        page = self.client.get(reverse("agreement_detail", args=[original.pk]))
        self.assertContains(page, "A revised version was submitted")

    def test_a_requester_cannot_link_to_someone_elses_agreement(self):
        self.submit_as("other")
        theirs = Agreement.objects.get()
        response = self.submit_as("req", supersedes=theirs.pk)
        self.assertContains(response, "Select a valid choice")
        self.assertEqual(Agreement.objects.count(), 1)

    def test_requesters_cannot_open_someone_elses_agreement(self):
        self.submit_as("req")
        agreement = Agreement.objects.get()
        self.client.login(username="other", password="pw")
        self.assertEqual(self.client.get(reverse("agreement_detail", args=[agreement.pk])).status_code, 302)  # refused: redirected with a message, not a 403 error
        self.assertEqual(self.client.get(reverse("agreement_document", args=[agreement.pk])).status_code, 302)  # refused: redirected with a message, not a 403 error

    def test_the_identification_page_offers_tagging(self):
        """Clauses carry their id so highlighted words can be tagged without retyping them."""
        self.submit_as("req")
        agreement = Agreement.objects.get()
        agreement.status = Agreement.Status.AWAITING_IDENTIFICATION
        agreement.save(update_fields=["status"])
        clause = Clause.objects.create(agreement=agreement, position=1, text="Supplier shall indemnify the Buyer.")
        Provision.objects.create(name="Uncapped liability", cuad_category="Uncapped Liability")
        self.client.login(username="rev", password="pw")
        page = self.client.get(reverse("identify", args=[agreement.pk]))
        self.assertContains(page, f'data-clause="{clause.pk}"')
        self.assertContains(page, 'id="tagger"')
        self.assertContains(page, "Highlight the words")
        self.assertNotContains(page, "{#")  # no template comment leaks onto the page
        self.assertNotContains(page, "Tagging: highlight")
        self.assertContains(page, 'id="tagger"', count=1)

    def test_searching_an_agreement_shows_only_the_clauses_with_those_words(self):
        """A reviewer can search the contract's own text; the search is exact about words, not meaning."""
        self.submit_as("req")
        agreement = Agreement.objects.get()
        Clause.objects.create(agreement=agreement, position=1, text="Supplier shall indemnify the Buyer.")
        Clause.objects.create(agreement=agreement, position=2, text="Governed by the laws of Georgia.")
        self.client.login(username="rev", password="pw")
        url = reverse("agreement_detail", args=[agreement.pk])

        response = self.client.get(url, {"q": "INDEMNIFY"})  # capitals do not matter
        self.assertContains(response, "1 of 2 clauses")
        self.assertContains(response, "<mark>indemnify</mark>", html=False)
        self.assertNotContains(response, "laws of Georgia")

        empty = self.client.get(url, {"q": "arbitration"})
        self.assertContains(empty, "0 of 2 clauses")

    def test_reviewers_can_open_any_agreement(self):
        self.submit_as("req")
        agreement = Agreement.objects.get()
        self.client.login(username="rev", password="pw")
        self.assertEqual(self.client.get(reverse("agreement_detail", args=[agreement.pk])).status_code, 200)


class CompareTests(TestCase):
    OLD = [(1, "1. Term. One year."), (2, "2. Fees. Payable in thirty days."), (3, "3. Governing Law. Georgia."),
           (4, "4. Notices. In writing.")]
    NEW = [(1, "1. Term. One year."), (2, "2. Fees. Payable in sixty days."), (3, "3. Governing Law. Georgia."),
           (4, "4. Insurance. Each party keeps cover."), (5, "5. Notices. In writing.")]

    def test_it_finds_changed_added_removed_and_unchanged_clauses(self):
        counts = summarize(compare_clauses(self.OLD, self.NEW))
        self.assertEqual(counts, {"same": 3, "changed": 1, "added": 1, "removed": 0})
        counts = summarize(compare_clauses(self.OLD, self.NEW[:3]))
        self.assertEqual(counts["removed"], 1)

    def test_reworded_words_are_marked_and_markup_is_escaped(self):
        rows = compare_clauses([(1, "Pay in <b>thirty</b> days within the term of this agreement.")],
                               [(1, "Pay in <b>sixty</b> days within the term of this agreement.")])
        row = rows[0]
        self.assertEqual(row["kind"], "changed")
        self.assertIn("<del>&lt;b&gt;thirty&lt;/b&gt;</del>", row["old_html"])
        self.assertIn("<ins>&lt;b&gt;sixty&lt;/b&gt;</ins>", row["new_html"])

    def test_the_page_compares_a_revision_with_the_original(self):
        req = User.objects.create_user("req", password="pw", role=User.Role.REQUESTER)
        other = User.objects.create_user("other", password="pw", role=User.Role.REQUESTER)
        def make(text_pairs, **extra):
            a = Agreement.objects.create(vendor="Acme", agreement_type="services", business_unit="HQ",
                                         needed_by=timezone.localdate(), submitted_by=req, **extra)
            for pos, text in text_pairs:
                Clause.objects.create(agreement=a, position=pos, text=text)
            return a
        first = make(self.OLD)
        second = make(self.NEW, supersedes=first)
        self.client.login(username="req", password="pw")
        page = self.client.get(reverse("compare_versions", args=[second.pk]))
        self.assertContains(page, "1 reworded")
        self.assertContains(page, "1 added")
        self.assertContains(page, "<ins>sixty</ins>")
        self.assertContains(self.client.get(reverse("agreement_detail", args=[second.pk])), "See what changed")
        self.client.login(username="other", password="pw")  # someone else's agreements: refused with a message
        self.assertEqual(self.client.get(reverse("compare_versions", args=[second.pk])).status_code, 302)
        self.client.login(username="req", password="pw")
        page = self.client.get(reverse("compare_versions", args=[first.pk]), follow=True)  # not a revision
        self.assertContains(page, "nothing to compare")


class SplittingTests(SimpleTestCase):
    def test_numbered_sections_become_separate_clauses(self):
        clauses = split_into_clauses("\n".join(SAMPLE_LINES))
        self.assertEqual(len(clauses), 5)
        self.assertTrue(clauses[0].startswith("MASTER SERVICES AGREEMENT\n1. Definitions"))
        self.assertIn("renews automatically", clauses[1])
        self.assertTrue(clauses[3].startswith("3.1 The total liability"))

    def test_a_wrapped_line_starting_with_section_does_not_split(self):
        clauses = split_into_clauses("\n".join([
            "1. Term. This Agreement lasts one year from the Effective Date.",
            "2. Assignment. Neither party may assign this Agreement except as permitted under",
            "Section 9 of this Agreement or with the written consent of the other party.",
            "3. Notices. Notices must be in writing and sent to the addresses above.",
        ]))
        self.assertEqual(len(clauses), 3)
        self.assertIn("Section 9 of this Agreement", clauses[1])

    def test_page_numbers_are_removed(self):
        clauses = split_into_clauses("\n".join([
            "1. Term. One year from the Effective Date, renewing yearly after that.",
            "- 1 -",
            "2. Fees. Customer pays the fees in the order form within thirty days.",
            "Page 2 of 3",
            "3. Notices. Notices must be in writing and sent to the addresses above.",
        ]))
        self.assertEqual(len(clauses), 3)
        self.assertNotIn("Page 2", " ".join(clauses))

    def test_text_without_numbered_sections_falls_back_to_paragraphs(self):
        text = "\n\n".join(f"Paragraph {n} says the supplier will deliver the goods on time." for n in range(4))
        self.assertEqual(len(split_into_clauses(text)), 4)

    def test_a_very_long_clause_is_cut_into_pieces(self):
        long_section = " ".join(f"Sentence {n} of a very long section." for n in range(200))
        clauses = split_into_clauses("\n".join([
            "1. Long. " + long_section,
            "2. Payment. Customer pays each invoice within thirty days of receipt.",
            "3. Notices. Notices must be in writing and sent to the addresses above.",
        ]))
        self.assertGreater(len(clauses), 3)
        self.assertTrue(all(len(clause) <= 3000 for clause in clauses))

    def test_capitalized_titles_ending_in_a_full_stop_start_clauses(self):
        clauses = split_into_clauses("\n".join([
            "DUTIES.",
            "The Consultant will provide the services described in Exhibit A to the Company.",
            "CONSULTING SERVICES & COMPENSATION. The Company pays the Consultant monthly.",
            "TERM. This Agreement lasts twelve months from the Effective Date unless ended.",
        ]))
        self.assertEqual(len(clauses), 3)
        self.assertTrue(clauses[1].startswith("CONSULTING SERVICES & COMPENSATION."))

    def test_numbers_with_no_space_after_them_start_clauses(self):
        clauses = split_into_clauses("\n".join([
            "1.DGT shall pay Dolphin for carrying out the beta testing of their bandwidth;",
            "2.Upon completion of the beta testing stage, DGT will guarantee Dolphin work;",
            "3.Dolphin agrees to complete its services within 14 days of receiving photos;",
        ]))
        self.assertEqual(len(clauses), 3)

    def test_roman_and_lettered_sections_start_clauses(self):
        clauses = split_into_clauses("\n".join([
            "I. SERVICES. The Supplier provides the services listed in the order form.",
            "II. FEES. The Customer pays the fees listed in the order form each month.",
            "B. Late payments carry interest at one percent per month until they are paid.",
        ]))
        self.assertEqual(len(clauses), 3)

    def test_a_table_of_contents_stays_together(self):
        clauses = split_into_clauses("\n".join([
            "TABLE OF CONTENTS",
            "1. GRANT OF FRANCHISE 1",
            "1.1 Rights Granted to You 1",
            "1.2 Non-Exclusive Grant 2",
            "2. OPERATION OF THE FRANCHISED BUSINESS 2",
            "3. INITIAL AND EXTENDED TERMS 3",
            "1. GRANT OF FRANCHISE. We grant you the right to operate the franchised business.",
            "2. OPERATION. You must operate the business full time and follow the manuals.",
            "3. TERM. The initial term is ten years from the date of this Agreement.",
        ]))
        self.assertEqual(len(clauses), 4)
        self.assertTrue(clauses[0].startswith("TABLE OF CONTENTS"))
        self.assertIn("Rights Granted to You", clauses[0])
        self.assertTrue(clauses[1].startswith("1. GRANT OF FRANCHISE. We grant"))


@override_settings(MEDIA_ROOT=TEST_MEDIA)
class ReadingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("req", password="pw")

    def make_agreement(self, filename, content):
        return Agreement.objects.create(
            vendor="Acme",
            agreement_type=Agreement.AgreementType.SERVICES,
            business_unit="Corporate",
            needed_by=timezone.localdate(),
            document=SimpleUploadedFile(filename, content),
            submitted_by=self.user,
        )

    def test_a_pdf_is_read_and_split_into_clauses(self):
        agreement = read_agreement(self.make_agreement("msa.pdf", make_pdf(SAMPLE_LINES)).pk)
        self.assertEqual(agreement.status, Agreement.Status.AWAITING_IDENTIFICATION)
        self.assertEqual(list(agreement.clauses.values_list("position", flat=True)), [1, 2, 3, 4, 5])
        self.assertIn("Governing Law", agreement.extracted_text)

    def test_a_text_file_is_read_and_split_into_clauses(self):
        content = "\n".join(SAMPLE_LINES).encode("utf-8")
        agreement = read_agreement(self.make_agreement("msa.txt", content).pk)
        self.assertEqual(agreement.status, Agreement.Status.AWAITING_IDENTIFICATION)
        self.assertEqual(agreement.clauses.count(), 5)

    def test_a_word_file_is_read_including_tables(self):
        import io
        import docx as word
        document = word.Document()
        for line in SAMPLE_LINES[:4]:
            document.add_paragraph(line)
        table = document.add_table(rows=1, cols=2)
        table.rows[0].cells[0].text = "3. Limitation of Liability. Neither party is liable for indirect damages."
        table.rows[0].cells[1].text = "Fees are due in thirty days."
        document.add_paragraph(SAMPLE_LINES[6])
        buffer = io.BytesIO()
        document.save(buffer)
        agreement = read_agreement(self.make_agreement("msa.docx", buffer.getvalue()).pk)
        self.assertEqual(agreement.status, Agreement.Status.AWAITING_IDENTIFICATION)
        self.assertIn("Limitation of Liability", agreement.extracted_text)
        self.assertIn("Governing Law", agreement.extracted_text)

    def test_a_broken_word_file_fails_with_a_reason(self):
        agreement = read_agreement(self.make_agreement("bad.docx", b"PK not really a zip").pk)
        self.assertEqual(agreement.status, Agreement.Status.READ_FAILED)
        self.assertIn("Word file", agreement.read_error)

    def test_a_pdf_with_no_text_fails_with_a_reason(self):
        agreement = read_agreement(self.make_agreement("scan.pdf", make_pdf([])).pk)
        self.assertEqual(agreement.status, Agreement.Status.READ_FAILED)
        self.assertIn("scan", agreement.read_error)
        self.assertFalse(agreement.clauses.exists())

    def test_a_damaged_pdf_fails_with_a_reason(self):
        agreement = read_agreement(self.make_agreement("broken.pdf", b"%PDF-1.4\nnot really a pdf\n").pk)
        self.assertEqual(agreement.status, Agreement.Status.READ_FAILED)
        self.assertIn("damaged", agreement.read_error)

    def test_a_password_protected_pdf_fails_with_a_reason(self):
        # testdata/password-protected.pdf was made with Ghostscript and needs a password to open.
        content = (Path(__file__).parent / "testdata" / "password-protected.pdf").read_bytes()
        agreement = read_agreement(self.make_agreement("locked.pdf", content).pk)
        self.assertEqual(agreement.status, Agreement.Status.READ_FAILED)
        self.assertIn("password-protected", agreement.read_error)

    def test_a_scanned_pdf_fails_with_a_reason(self):
        # A scan is a picture of the pages with no text layer: draw clause text into an image and save it as a PDF.
        page = Image.new("RGB", (1275, 1650), "white")
        draw = ImageDraw.Draw(page)
        for line in range(30):
            draw.text((100, 100 + line * 45), f"12.{line} The Supplier shall maintain insurance.", fill="black")
        scan = io.BytesIO()
        page.save(scan, "PDF", resolution=150)
        agreement = read_agreement(self.make_agreement("scan.pdf", scan.getvalue()).pk)
        self.assertEqual(agreement.status, Agreement.Status.READ_FAILED)
        self.assertIn("scan", agreement.read_error)

    def test_an_agreement_is_only_read_once(self):
        agreement = self.make_agreement("msa.txt", "\n".join(SAMPLE_LINES).encode("utf-8"))
        self.assertIsNotNone(read_agreement(agreement.pk))
        self.assertIsNone(read_agreement(agreement.pk))  # no longer "Submitted", so nothing to do


class IdentificationTests(TestCase):
    """The manual identification screen: a reviewer marks provisions and the exact supporting words."""

    def setUp(self):
        self.requester = User.objects.create_user("req", password="pw", role=User.Role.REQUESTER)
        self.reviewer = User.objects.create_user("rev", password="pw", role=User.Role.REVIEWER)
        self.provision = Provision.objects.create(
            name="Governing law", cuad_category="Governing Law", default_severity=Severity.LOW
        )
        self.agreement = Agreement.objects.create(
            vendor="Acme",
            agreement_type=Agreement.AgreementType.SERVICES,
            business_unit="Corporate",
            needed_by=timezone.localdate(),
            document="agreements/acme.pdf",
            submitted_by=self.requester,
            status=Agreement.Status.AWAITING_IDENTIFICATION,
        )
        self.clause = Clause.objects.create(
            agreement=self.agreement,
            position=1,
            text="1. Governing Law. This Agreement is governed by the laws of\nthe State of Georgia.",
        )
        self.client.login(username="rev", password="pw")

    def add_finding(self, text):
        return self.client.post(
            reverse("identify", args=[self.agreement.pk]),
            {"provision": self.provision.pk, "clause": self.clause.pk, "source_text": text},
        )

    def test_a_reviewer_can_mark_a_provision_with_its_exact_words(self):
        # The words cross a line break in the clause. Spacing may differ; the words may not.
        response = self.add_finding("governed by the laws of the State of Georgia")
        self.assertRedirects(response, reverse("identify", args=[self.agreement.pk]))
        flag = Flag.objects.get()
        self.assertEqual(flag.source, Flag.Source.MANUAL)
        self.assertEqual(flag.kind, Flag.Kind.PRESENT)
        self.assertEqual(flag.severity, Severity.LOW)  # taken from the playbook entry
        self.assertEqual(flag.created_by, self.reviewer)
        self.assertIsNone(flag.confidence)  # a person's finding has no model score

    def test_words_that_are_not_in_the_clause_are_rejected(self):
        response = self.add_finding("governed by the laws of Delaware")
        self.assertContains(response, "does not appear in the chosen clause")
        self.assertFalse(Flag.objects.exists())

    def test_requesters_cannot_identify(self):
        self.client.login(username="req", password="pw")
        self.assertEqual(self.client.get(reverse("identify", args=[self.agreement.pk])).status_code, 302)  # refused: redirected with a message, not a 403 error

    def test_finishing_sends_the_agreement_to_review(self):
        self.add_finding("governed by the laws of the State of Georgia")
        self.client.post(reverse("finish_identification", args=[self.agreement.pk]))
        self.agreement.refresh_from_db()
        self.assertEqual(self.agreement.status, Agreement.Status.IN_REVIEW)
        # After that, the identification screen sends people back to the agreement page.
        response = self.client.get(reverse("identify", args=[self.agreement.pk]))
        self.assertRedirects(response, reverse("agreement_detail", args=[self.agreement.pk]))

    def test_removing_a_finding_needs_a_reason_and_keeps_it_for_audit(self):
        self.add_finding("governed by the laws of the State of Georgia")
        flag = Flag.objects.get()
        url = reverse("remove_finding", args=[self.agreement.pk, flag.pk])
        self.client.post(url, {"reason": ""})
        flag.refresh_from_db()
        self.assertEqual(flag.status, Flag.Status.OPEN)  # no reason, nothing removed
        self.client.post(url, {"reason": "This is a notice clause, not governing law."})
        flag.refresh_from_db()
        self.assertEqual(flag.status, Flag.Status.REMOVED)
        self.assertEqual(flag.removed_by, self.reviewer)
        self.assertIn("notice clause", flag.removed_reason)
        # It is gone from the working list and from review, and present in the audit section and history.
        self.assertNotContains(self.client.get(reverse("identify", args=[self.agreement.pk])), "Findings so far (1)")
        page = self.client.get(reverse("agreement_detail", args=[self.agreement.pk]))
        self.assertContains(page, "Removed before review, for audit (1)")
        self.assertContains(page, "notice clause")
        self.assertNotContains(page, "Findings (1)")
        from .review import audit_history, undecided_count
        self.assertTrue(any("Removed finding before review" in row[2] for row in audit_history(self.agreement)))
        self.assertEqual(undecided_count(self.agreement), 0)

    def test_findings_cannot_be_removed_once_review_starts(self):
        self.add_finding("governed by the laws of the State of Georgia")
        flag = Flag.objects.get()
        Agreement.objects.filter(pk=self.agreement.pk).update(status=Agreement.Status.IN_REVIEW)
        response = self.client.post(reverse("remove_finding", args=[self.agreement.pk, flag.pk]), {"reason": "a test reason"})
        self.assertEqual(response.status_code, 302)  # refused: redirected with a message, not a 403 error
        self.assertTrue(Flag.objects.filter(pk=flag.pk).exists())

    def test_the_work_queue_is_for_staff_only(self):
        self.assertContains(self.client.get(reverse("work_queue")), "Acme")
        self.client.login(username="req", password="pw")
        self.assertEqual(self.client.get(reverse("work_queue")).status_code, 302)  # refused: redirected with a message, not a 403 error

    def test_the_database_refuses_a_confidence_above_one(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Flag.objects.create(
                agreement=self.agreement, provision=self.provision, severity=Severity.LOW,
                reason="test", source=Flag.Source.AI, confidence=1.5,
            )


class AdministratorSettingsTests(TestCase):
    """The threshold and the retention period are settings an administrator changes (brief, section 3)."""

    def setUp(self):
        self.requester = User.objects.create_user("req", password="pw", role=User.Role.REQUESTER)
        self.reviewer = User.objects.create_user("rev", password="pw", role=User.Role.REVIEWER)
        self.provision = Provision.objects.create(name="Cap on liability", cuad_category="Cap On Liability")
        self.agreement = Agreement.objects.create(
            vendor="Acme", agreement_type=Agreement.AgreementType.SERVICES, business_unit="Corporate",
            needed_by=timezone.localdate(), document="agreements/acme.pdf", submitted_by=self.requester,
            status=Agreement.Status.IN_REVIEW,
        )
        self.clause = Clause.objects.create(agreement=self.agreement, position=1, text="Liability is capped.")

    def flag(self, confidence):
        return Flag.objects.create(
            agreement=self.agreement, provision=self.provision, clause=self.clause, severity=Severity.MEDIUM,
            source_text="Liability is capped.", reason="Caps liability.", source=Flag.Source.AI, confidence=confidence,
        )

    def test_the_threshold_comes_from_the_administrator_setting(self):
        flag = self.flag(0.92)
        self.assertFalse(flag.is_low_confidence)  # the default threshold is 0.9
        Configuration.objects.create(ai_low_confidence=0.95)
        self.assertTrue(flag.is_low_confidence)

    def test_a_reviewer_adds_a_note_and_a_requester_never_sees_it(self):
        self.client.login(username="rev", password="pw")
        response = self.client.post(reverse("add_note", args=[self.agreement.pk]),
                                    {"text": "Called the vendor; a revised draft is coming."}, follow=True)
        self.assertContains(response, "Called the vendor")
        self.assertEqual(AgreementNote.objects.get().written_by, self.reviewer)

        self.client.login(username="req", password="pw")
        page = self.client.get(reverse("agreement_detail", args=[self.agreement.pk]))
        self.assertNotContains(page, "Called the vendor")
        self.assertEqual(self.client.post(reverse("add_note", args=[self.agreement.pk]), {"text": "mine"}).status_code, 302)  # refused: redirected with a message, not a 403 error

    def test_the_database_refuses_to_change_or_delete_the_decision_record(self):
        from django.db import DatabaseError, connection
        Disposition = self.agreement.dispositions.model
        disposition = Disposition.objects.create(
            agreement=self.agreement, decided_by=self.reviewer, outcome=Disposition.Outcome.CLEARED)
        note = AgreementNote.objects.create(agreement=self.agreement, written_by=self.reviewer, text="first")
        for change in (lambda: Disposition.objects.filter(pk=disposition.pk).update(conditions="edited"),
                       lambda: Disposition.objects.filter(pk=disposition.pk).delete(),
                       lambda: AgreementNote.objects.filter(pk=note.pk).update(text="edited")):
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    change()
        note.refresh_from_db()
        self.assertEqual(note.text, "first")
        with connection.cursor() as cursor:  # the reporting views exist and answer
            cursor.execute("SELECT COUNT(*) FROM v_agreement_summary")
            self.assertEqual(cursor.fetchone()[0], 1)

    def test_documents_are_deleted_only_after_the_retention_period(self):
        from django.core.management import call_command
        from io import StringIO
        Disposition = self.agreement.dispositions.model
        from unittest import mock
        # Dispositions cannot be updated (a database trigger refuses), so make this one old by creating it "then".
        with mock.patch("django.utils.timezone.now", return_value=timezone.now() - timedelta(days=400)):
            Disposition.objects.create(
                agreement=self.agreement, decided_by=self.reviewer, outcome=Disposition.Outcome.CLEARED,
            )
        self.agreement.status = Agreement.Status.CLEARED
        self.agreement.save(update_fields=["status"])

        call_command("purge_documents", stdout=StringIO())  # retention is 0: keep everything
        self.agreement.refresh_from_db()
        self.assertTrue(self.agreement.document)

        Configuration.objects.create(document_retention_days=365)
        call_command("purge_documents", stdout=StringIO())
        self.agreement.refresh_from_db()
        self.assertFalse(self.agreement.document)
        self.assertIsNotNone(self.agreement.document_removed_at)
        self.client.login(username="rev", password="pw")
        self.assertEqual(self.client.get(reverse("agreement_document", args=[self.agreement.pk])).status_code, 404)
