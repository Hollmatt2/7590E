"""Read every agreement that is waiting to be read, then run automatic identification on it.

Run once:        python manage.py process_agreements
Keep running:    python manage.py process_agreements --watch

The web app never reads documents itself. Submitting only saves the file, and this command
does the slow part separately, so a large PDF can never make the submit page hang
(Change Notice 1: "submission and analysis cannot live in the same request").

After that it looks up similar clauses in the clause library for any finding that has none yet
(core/clause_library.py), including findings a person added by hand.
"""
import logging
import time

from django.core.management.base import BaseCommand

from core.auto_identify import identify_automatically
from core.clause_library import match_findings
from core.models import Agreement
from core.reading import read_agreement


class Command(BaseCommand):
    help = "Read submitted agreements, split them into clauses, and run automatic identification."

    def add_arguments(self, parser):
        parser.add_argument("--watch", action="store_true", help="Keep checking for new submissions.")
        parser.add_argument("--every", type=int, default=10, help="Seconds between checks when watching.")

    def handle(self, *args, watch, every, **options):
        while True:
            self.process_waiting_agreements()
            self.match_similar_clauses()
            if not watch:
                break
            time.sleep(every)

    def match_similar_clauses(self):
        try:
            done = match_findings()
        except Exception:  # the library is reference material: a failure here must not stop the reading step
            logging.getLogger(__name__).exception("Looking up similar clauses failed")
            return
        if done:
            self.stdout.write(f"Looked up similar clauses for {done} finding{'' if done == 1 else 's'}.")

    def process_waiting_agreements(self):
        waiting = Agreement.objects.filter(status=Agreement.Status.SUBMITTED).order_by("submitted_at")
        for agreement_id in waiting.values_list("pk", flat=True):
            agreement = read_agreement(agreement_id)
            if agreement is None:
                continue  # another worker took it first
            if agreement.status == Agreement.Status.READ_FAILED:
                self.stdout.write(self.style.WARNING(f"{agreement}: could not read. {agreement.read_error}"))
                continue
            note = identify_automatically(agreement)
            found = agreement.flags.count()
            line = (f"{agreement}: {agreement.clauses.count()} clauses, {found} automatic finding{'' if found == 1 else 's'}, "
                    f"now {agreement.get_status_display().lower()}")
            if note.startswith("AI unavailable"):
                self.stdout.write(self.style.WARNING(f"{line}. {note}"))
            else:
                self.stdout.write(line)
