"""The renewal calendar: the SQL view's deadlines, the secret feed address, and the iCalendar text Outlook reads."""
from datetime import date, timedelta

from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from . import calendar_feed
from .models import Agreement, Clause, Flag, Provision, Severity, User


class FoldTests(SimpleTestCase):
    def test_long_lines_fold_at_75_bytes_without_splitting_a_character(self):
        line = "DESCRIPTION:" + "Zürich café, " * 20
        folded = calendar_feed.fold(line)
        physical = folded.split("\r\n")
        self.assertTrue(all(len(part.encode("utf-8")) <= 75 for part in physical))
        self.assertTrue(all(part.startswith(" ") for part in physical[1:]))
        self.assertEqual("".join(part[1:] if n else part for n, part in enumerate(physical)), line)

    def test_text_values_are_escaped(self):
        self.assertEqual(calendar_feed.escape("Smith, Jones; Co\\\nline"), "Smith\\, Jones\\; Co\\\\\\nline")


class CalendarTests(TestCase):
    def setUp(self):
        self.requester = User.objects.create_user("req", password="pw", role=User.Role.REQUESTER)
        self.reviewer = User.objects.create_user("rev", password="pw", role=User.Role.REVIEWER)
        provision = Provision.objects.create(name="Auto-renewal", cuad_category="Renewal Term")
        self.today = timezone.localdate()

        def renewal(vendor, contract_end, notice_days, status=Flag.Status.ACCEPTED):
            agreement = Agreement.objects.create(
                vendor=vendor, agreement_type=Agreement.AgreementType.SERVICES, business_unit="Logistics",
                needed_by=self.today, document="agreements/x.pdf", submitted_by=self.requester,
                status=Agreement.Status.IN_REVIEW)
            clause = Clause.objects.create(agreement=agreement, position=1,
                                           text="This Agreement renews automatically for one-year terms. SECRET-WORDING")
            return Flag.objects.create(
                agreement=agreement, clause=clause, provision=provision, severity=Severity.HIGH,
                source_text="renews automatically", reason="Marked.", source=Flag.Source.MANUAL,
                created_by=self.reviewer, status=status, contract_end=contract_end, notice_days=notice_days)

        self.soon = renewal("Acme, Inc.; West", self.today + timedelta(days=100), 60)  # deadline in 40 days
        self.leap = renewal("Leap Co", date(2028, 3, 30), 30)  # deadline 29 Feb 2028
        self.later = renewal("Later Ltd", self.today + timedelta(days=400), 90)
        renewal("Open Co", self.today + timedelta(days=50), 30, status=Flag.Status.OPEN)  # not accepted: left out
        renewal("No Notice Co", self.today + timedelta(days=50), None)  # no notice days: left out

    def test_the_sql_view_agrees_with_the_python_property(self):
        rows = calendar_feed.renewal_deadlines()
        self.assertEqual({row["finding_id"] for row in rows}, {self.soon.pk, self.leap.pk, self.later.pk})
        for row in rows:
            self.assertEqual(row["notice_deadline"], Flag.objects.get(pk=row["finding_id"]).notice_deadline)
        self.assertEqual(next(r for r in rows if r["finding_id"] == self.leap.pk)["notice_deadline"], date(2028, 2, 29))

    def feed_url(self, user):
        return reverse("renewal_calendar", args=[user.calendar_token])

    def make_address(self, user):
        self.client.force_login(user)
        response = self.client.post(reverse("renewal_calendar_link"))
        user.refresh_from_db()
        return response

    def test_a_reviewer_gets_an_address_and_a_new_one_replaces_it(self):
        response = self.make_address(self.reviewer)
        self.assertRedirects(response, reverse("renewals"))
        self.assertEqual(len(self.reviewer.calendar_token), 32)
        page = self.client.get(reverse("renewals")).content.decode()
        self.assertIn("http://testserver" + self.feed_url(self.reviewer), page)
        self.assertIn("webcal://testserver" + self.feed_url(self.reviewer), page)
        old = self.feed_url(self.reviewer)
        self.client.logout()
        self.assertEqual(self.client.get(old).status_code, 200)
        self.make_address(self.reviewer)
        self.client.logout()
        self.assertEqual(self.client.get(old).status_code, 404)
        self.assertEqual(self.client.get(self.feed_url(self.reviewer)).status_code, 200)

    def test_making_an_address_needs_a_post(self):
        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.get(reverse("renewal_calendar_link")).status_code, 405)

    def test_the_feed_refuses_anyone_who_should_not_see_renewals(self):
        self.assertEqual(self.client.get(reverse("renewal_calendar", args=["not-a-real-address"])).status_code, 404)
        self.requester.calendar_token = "a" * 32  # set by hand: requesters are not offered one
        self.requester.save()
        self.assertEqual(self.client.get(self.feed_url(self.requester)).status_code, 404)
        self.make_address(self.reviewer)
        self.client.logout()
        User.objects.filter(pk=self.reviewer.pk).update(is_active=False)
        self.assertEqual(self.client.get(self.feed_url(self.reviewer)).status_code, 404)

    def test_the_feed_is_icalendar_with_one_event_per_deadline_and_no_contract_text(self):
        self.make_address(self.reviewer)
        self.client.logout()
        response = self.client.get(self.feed_url(self.reviewer))
        self.assertEqual(response["Content-Type"], "text/calendar; charset=utf-8")
        raw = response.content.decode("utf-8")
        self.assertTrue(raw.endswith("\r\n"))
        self.assertNotIn("\n", raw.replace("\r\n", ""))  # every line ends in CRLF
        physical = raw.split("\r\n")[:-1]
        self.assertTrue(all(len(line.encode("utf-8")) <= 75 for line in physical))
        lines = raw.replace("\r\n ", "").split("\r\n")[:-1]  # unfolded
        self.assertEqual((lines[0], lines[-1]), ("BEGIN:VCALENDAR", "END:VCALENDAR"))
        self.assertEqual(lines.count("BEGIN:VEVENT"), 3)
        self.assertEqual(lines.count("BEGIN:VEVENT"), lines.count("END:VEVENT"))
        self.assertIn(f"DTSTART;VALUE=DATE:{self.soon.notice_deadline:%Y%m%d}", lines)
        self.assertIn("DTSTART;VALUE=DATE:20280229", lines)
        self.assertIn("DTEND;VALUE=DATE:20280301", lines)
        self.assertIn("SUMMARY:Last day to give notice: Acme\\, Inc.\\; West", lines)
        self.assertIn(f"URL:http://testserver{reverse('agreement_detail', args=[self.soon.agreement_id])}", lines)
        self.assertNotIn("SECRET-WORDING", raw)
        self.assertNotIn("Open Co", raw)

    def test_the_saved_question_lists_deadlines_in_the_next_90_days(self):
        self.client.force_login(self.reviewer)
        page = self.client.get(reverse("ask_the_data")).content.decode()
        self.assertIn("Which notice deadlines fall in the next 90 days?", page)
        section = page.split("Which notice deadlines fall in the next 90 days?")[1].split("<h2")[0]
        self.assertIn("Acme, Inc.; West", section)
        self.assertNotIn("Later Ltd", section)
