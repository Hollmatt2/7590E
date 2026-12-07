"""The app's forms. Django builds the HTML fields and checks the input."""
from pathlib import Path

from django import forms
from django.conf import settings
from django.utils import timezone

from .models import Agreement, AgreementNote, Disposition, Flag, FlagDecision, Provision, Vendor

# PDFs and Word files (what vendors send), plus plain text (the corpus ships that way; brief section 9).
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def squash(text):
    """Collapse every run of spaces and line breaks into one space, so line wrapping does not matter."""
    return " ".join(text.split())


class AgreementForm(forms.ModelForm):
    """Intake: the details of an agreement and the document itself."""

    class Meta:
        model = Agreement
        fields = ["vendor", "agreement_type", "business_unit", "needed_by", "supersedes", "document"]
        widgets = {
            "needed_by": forms.DateInput(attrs={"type": "date"}),  # the browser shows a date picker
            # Type to search: the browser narrows the list in the <datalist> named vendor-list as they type.
            "vendor": forms.TextInput(attrs={"list": "vendor-list", "autocomplete": "off", "placeholder": "Start typing a vendor"}),
        }
        labels = {
            "needed_by": "Needed by (when you need the review finished)",
            "document": "Agreement file",
            "supersedes": "Revised version of an earlier submission (optional)",
        }
        help_texts = {
            "needed_by": "The date by which you need the answer, not the date the agreement is signed.",
            "business_unit": "The part of Calder that wants this agreement, for example Atlanta DC.",
            "document": "A PDF, Word (.docx) or plain-text (.txt) file, up to 20 MB. Scanned pages (pictures of text) cannot be read.",
            "vendor": "Pick from the list. A new vendor has to be added to the vendor list by an administrator first.",
            "supersedes": "Leave blank for a new agreement. If this is a new draft of one you sent before, pick it, "
                          "and reviewers will see the earlier version and its outcome.",
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Staff can link to any agreement; a requester only to their own, so the list never reveals others.
        earlier = Agreement.objects.order_by("-submitted_at")
        if user is not None and user.role not in {"reviewer", "approver", "admin"}:
            earlier = earlier.filter(submitted_by=user)
        self.fields["supersedes"].queryset = earlier
        # An administrator submitting is an exception that must be explained (ambiguity log, question 16).
        self.by_admin = user is not None and user.role == "admin"
        if self.by_admin:
            self.fields["admin_initials"] = forms.CharField(
                label="Your initials", max_length=5, min_length=2,
                help_text="Initials show that you, personally, are vouching for this exception.")
            self.fields["admin_reason"] = forms.CharField(
                label="Why is an administrator submitting this?", min_length=30, widget=forms.Textarea(attrs={"rows": 3}),
                help_text="Say who the agreement is for and why they could not submit it. At least a sentence.")
            self.fields["admin_confirm"] = forms.BooleanField(
                label="I understand a requester should normally submit their own agreements, "
                      "and that this is recorded on the agreement and in its history.")
        # The model allows an empty document (it is deleted later under the retention rule),
        # but a new submission must always have one.
        self.fields["document"].required = True

    def clean_vendor(self):
        """Only a vendor already in the vendor list. The stored name is the list's spelling, not the typed one."""
        typed = " ".join(self.cleaned_data["vendor"].split())
        vendor = Vendor.objects.filter(name__iexact=typed).first()
        if vendor is None:
            raise forms.ValidationError(
                f"\"{typed}\" is not in the vendor list. Choose one from the list, or ask an administrator to add it first.")
        self.vendor_record = vendor
        return vendor.name

    def save(self, commit=True):
        agreement = super().save(commit=False)
        agreement.vendor_ref = self.vendor_record
        if commit:
            agreement.save()
        return agreement

    def clean_needed_by(self):
        """Refuse a date that has already passed."""
        needed_by = self.cleaned_data["needed_by"]
        if needed_by < timezone.localdate():
            raise forms.ValidationError("The needed-by date is already past.")
        return needed_by

    def clean_document(self):
        """Refuse files that are the wrong type, too large, or not really PDFs."""
        document = self.cleaned_data.get("document")
        if not document:
            raise forms.ValidationError("Attach the agreement (a PDF, Word .docx or .txt file).")
        extension = Path(document.name).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise forms.ValidationError("Upload a PDF, a Word (.docx) file or a plain-text (.txt) file. Older Word .doc files: open them in Word and save as .docx first.")
        if document.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            raise forms.ValidationError(f"The file is larger than {settings.MAX_UPLOAD_MB} MB.")
        if extension == ".pdf":
            # Every real PDF starts with the bytes "%PDF". A Word file or image renamed to .pdf does not.
            first_bytes = document.read(5)
            document.seek(0)
            if not first_bytes.startswith(b"%PDF"):
                raise forms.ValidationError("That file is not a readable PDF.")
        if extension == ".docx":
            # A .docx file is a zip archive, which starts with "PK". A renamed file does not.
            first_bytes = document.read(2)
            document.seek(0)
            if first_bytes != b"PK":
                raise forms.ValidationError("That file is not a readable Word .docx file.")
        return document


class FindingForm(forms.ModelForm):
    """Manual identification: one playbook provision found in one clause, with the exact words that show it."""

    class Meta:
        model = Flag
        fields = ["provision", "clause", "source_text", "reason"]
        labels = {
            "source_text": "Supporting text (copy the exact words from the clause)",
            "reason": "Note (optional)",
        }
        widgets = {
            "source_text": forms.Textarea(attrs={"rows": 4}),
            "reason": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, agreement, **kwargs):
        super().__init__(*args, **kwargs)
        # Only the provisions the playbook applies to this agreement's type (ambiguity log, question 3).
        applicable = [p.pk for p in Provision.objects.all() if p.applies_to(agreement.agreement_type)]
        self.fields["provision"].queryset = Provision.objects.filter(pk__in=applicable).order_by("name")
        self.fields["clause"].queryset = agreement.clauses.all()  # only this agreement's clauses
        self.fields["clause"].required = True
        self.fields["clause"].label_from_instance = lambda clause: f"Clause {clause.position}"
        self.fields["source_text"].required = True
        self.fields["reason"].required = False

    def clean(self):
        """Refuse supporting text that is not in the chosen clause (brief, section 5: every finding
        must be traceable to a specific span of source text)."""
        cleaned = super().clean()
        clause, text = cleaned.get("clause"), cleaned.get("source_text")
        if clause and text and squash(text) not in squash(clause.text):
            raise forms.ValidationError(
                "That text does not appear in the chosen clause. Copy it exactly from the clause."
            )
        return cleaned


class DecisionForm(forms.Form):
    """A reviewer's decision on one finding. The reason is required, because the record must say why."""

    action = forms.ChoiceField(choices=FlagDecision.Action.choices, widget=forms.RadioSelect, label="Decision")
    reason = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), label="Reason")

    def __init__(self, *args, flag=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Accepting an auto-renewal finding needs the dates: this is what feeds the renewal calendar.
        self.needs_renewal = flag is not None and flag.provision.cuad_category == "Renewal Term"
        if self.needs_renewal:
            self.fields["contract_end"] = forms.DateField(
                required=False, label="Contract end date (renewal date)", widget=forms.DateInput(attrs={"type": "date"}),
                help_text="Required when you accept this finding. Read it from the contract.")
            self.fields["notice_days"] = forms.IntegerField(
                required=False, min_value=0, max_value=3650, label="Days of notice needed to stop the renewal",
                help_text="Required when you accept this finding. Use the notice period in the contract.")

    def clean(self):
        cleaned = super().clean()
        if self.needs_renewal and cleaned.get("action") == FlagDecision.Action.ACCEPT:
            for name, label in (("contract_end", "the contract end date"), ("notice_days", "the days of notice")):
                if cleaned.get(name) in (None, ""):
                    self.add_error(name, f"Enter {label} to accept an auto-renewal finding.")
        return cleaned


class DispositionForm(forms.Form):
    """The outcome for the whole agreement. Only the outcomes the rules allow right now are offered."""

    outcome = forms.ChoiceField(widget=forms.RadioSelect)
    conditions = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Required when clearing with conditions: what the requester must do or accept.",
    )

    def __init__(self, *args, outcomes, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["outcome"].choices = [(outcome.value, outcome.label) for outcome in outcomes]

    def clean(self):
        cleaned = super().clean()
        conditions = cleaned.get("conditions", "").strip()
        if cleaned.get("outcome") == Disposition.Outcome.CLEARED_WITH_CONDITIONS and not conditions:
            self.add_error("conditions", "Write the conditions the requester must meet.")
        return cleaned


class NoteForm(forms.ModelForm):
    """A reviewer's note about the agreement. Notes are added, never edited."""

    class Meta:
        model = AgreementNote
        fields = ["text"]
        labels = {"text": "Note"}
        widgets = {"text": forms.Textarea(attrs={"rows": 3})}
