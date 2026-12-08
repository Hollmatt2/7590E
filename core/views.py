"""Views: each function receives a web request and returns the page to show."""
from statistics import median

import re
import secrets

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.db import connection
from django.db.models import Count, Min, Q
from django.http import FileResponse, Http404, HttpResponse
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .compare import compare_clauses, summarize
from .forms import AgreementForm, DecisionForm, DispositionForm, FindingForm, NoteForm
from .models import Agreement, DataQuestion, Disposition, Flag, Provision, User, Vendor
from . import calendar_feed, clause_library, questions
from .permissions import REVIEW_ROLES, STAFF_ROLES, SUBMIT_ROLES, can_review, can_view_agreement, role_required
from .review import (
    ReviewError, allowed_outcomes, audit_history, record_decision, record_disposition, undecided_count,
)

# Said when someone cannot review an agreement right now: wrong role, wrong stage, or their own submission.
REVIEW_REFUSAL = ("You cannot review that agreement. Review is for reviewers and approvers, only while the agreement "
                  "is in review (escalated ones: approvers only), and never for the person who submitted it.")

# The work queue's sections, in order: a heading, and the statuses listed under it.
QUEUE_SECTIONS = [
    ("Waiting for identification", [Agreement.Status.AWAITING_IDENTIFICATION]),
    ("In review", [Agreement.Status.IN_REVIEW]),
    ("Escalated", [Agreement.Status.ESCALATED]),
    ("Could not read the document", [Agreement.Status.READ_FAILED]),
    ("Not read yet", [Agreement.Status.SUBMITTED, Agreement.Status.PROCESSING]),
]


def home(request):
    """The public landing page. Logged-in users go straight to their starting page."""
    if request.user.is_authenticated:
        return redirect("work_queue" if request.user.role in STAFF_ROLES else "my_submissions")
    return render(request, "core/home.html")


@role_required(*SUBMIT_ROLES)
def submit_agreement(request):
    """Intake, workflow stage 1: the agreement's details and the document itself."""
    if request.method == "POST":
        form = AgreementForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            agreement = form.save(commit=False)
            agreement.submitted_by = request.user
            if request.user.role == "admin":
                agreement.admin_initials = form.cleaned_data["admin_initials"].upper()
                agreement.admin_reason = form.cleaned_data["admin_reason"]
            agreement.save()
            # The document is read later, outside this request (Change Notice 1). It starts as "Submitted".
            messages.success(request, f"Submitted {agreement.vendor}. The system will read it, then a reviewer will check it. "
                f"No email is sent: look at My submissions for its status.")
            return redirect("agreement_detail", pk=agreement.pk)
    else:
        form = AgreementForm(user=request.user)
    return render(request, "core/submit.html", {
        "form": form, "as_admin": request.user.role == "admin", "vendors": Vendor.objects.all(),
    })


@login_required
def my_submissions(request):
    """Every agreement this user has submitted, newest first, with its status."""
    agreements = Agreement.objects.filter(submitted_by=request.user).order_by("-submitted_at")
    return render(request, "core/my_submissions.html", {"agreements": agreements})


@login_required
def agreement_detail(request, pk):
    """One agreement: details, outcome, findings, history and clauses. Requesters can open only their own."""
    agreement = get_object_or_404(Agreement, pk=pk)
    if not can_view_agreement(request.user, agreement):
        raise PermissionDenied("That agreement was submitted by someone else, so it is not in your list.")
    # Requesters see the status and the outcome, not the findings. This is a default; see the ambiguity log.
    show_findings = request.user.role in STAFF_ROLES
    # Searching the clauses: exact words, any spacing, capitals ignored. A reviewer uses it to check a
    # provision the automatic methods are weak at, and to answer "is that word anywhere in here?".
    search = request.GET.get("q", "").strip()
    clauses = list(agreement.clauses.all())
    search_mode = "exact"
    if search:
        matches = None
        if connection.vendor == "postgresql":
            # Postgres full-text search: word endings are ignored ("renew" finds "renewal"), best match first.
            try:
                query = SearchQuery(search, config="english", search_type="websearch")
                found = agreement.clauses.annotate(rank=SearchRank(SearchVector("text", config="english"), query)).filter(
                    rank__gt=0).order_by("-rank", "position")
                matches, search_mode = list(found), "ranked"
            except Exception:  # never lose the search because of the database feature
                matches = None
        if matches is None:
            pattern = re.compile(r"\s+".join(re.escape(piece) for piece in search.split()), re.IGNORECASE)
            matches = [clause for clause in clauses if pattern.search(clause.text)]
    else:
        matches = clauses
    return render(request, "core/agreement_detail.html", {
        "agreement": agreement,
        "search": search,
        "search_mode": search_mode,
        "clauses": matches,
        "clause_total": len(clauses),
        "show_findings": show_findings,
        "can_see_earlier": bool(agreement.supersedes) and can_view_agreement(request.user, agreement.supersedes),
        "later_versions": [a for a in agreement.revisions.all() if can_view_agreement(request.user, a)],
        # Reviewer notes are internal: a requester sees the outcome, not the deliberation (ambiguity log, question 6).
        "notes": agreement.notes.select_related("written_by") if show_findings else [],
        "history": audit_history(agreement) if show_findings else [],
        "can_identify": (
            request.user.role in REVIEW_ROLES and agreement.status == Agreement.Status.AWAITING_IDENTIFICATION
        ),
        "can_review": can_review(request.user, agreement),
    })


@login_required
def compare_versions(request, pk):
    """What changed between a revised agreement and the earlier one it replaces, clause by clause."""
    agreement = get_object_or_404(Agreement, pk=pk)
    earlier = agreement.supersedes
    if earlier is None:
        messages.info(request, "That agreement is not a revision of an earlier one, so there is nothing to compare.")
        return redirect("agreement_detail", pk=pk)
    if not (can_view_agreement(request.user, agreement) and can_view_agreement(request.user, earlier)):
        raise PermissionDenied("You can compare versions only of agreements you are allowed to open.")
    rows = compare_clauses(
        [(c.position, c.text) for c in earlier.clauses.all()],
        [(c.position, c.text) for c in agreement.clauses.all()],
    )
    return render(request, "core/compare.html", {
        "agreement": agreement, "earlier": earlier, "rows": rows, "counts": summarize(rows),
        "unread": not earlier.clauses.exists() or not agreement.clauses.exists(),
    })


@login_required
def agreement_document(request, pk):
    """Send the uploaded file after the same permission check. Documents are never public (brief, section 3)."""
    agreement = get_object_or_404(Agreement, pk=pk)
    if not can_view_agreement(request.user, agreement):
        raise PermissionDenied("That agreement was submitted by someone else, so it is not in your list.")
    if not agreement.document:
        raise Http404("The document was deleted under the retention rule; the review record remains.")
    filename = agreement.document.name.rsplit("/", 1)[-1]
    return FileResponse(agreement.document.open("rb"), filename=filename)


def triage(agreement):
    """A plain, written-out rule for which agreement a reviewer should open first. Returns (rank, reason).

    No scores and no AI. "No findings" ranks above lower-severity findings on purpose: the system misses most
    uncapped-liability clauses, so an agreement with nothing flagged still needs a person to read it.
    """
    flags = list(agreement.live_flags)
    if any(flag.status == Flag.Status.ESCALATED for flag in flags):
        return 4, "An escalated finding"
    high = [flag for flag in flags if flag.severity == "high"]
    if high:
        return 3, f"{len(high)} high-severity finding{'s' if len(high) != 1 else ''}"
    if not flags and agreement.status in (Agreement.Status.AWAITING_IDENTIFICATION, Agreement.Status.IN_REVIEW):
        return 2, "No findings, which does not mean safe: read it for uncapped liability"
    return 1, "Lower-severity findings only" if flags else "Not read yet"


@role_required(*STAFF_ROLES)
def work_queue(request):
    """Every agreement that still needs someone, grouped by what it is waiting for, most urgent first."""
    statuses = [status for _, group in QUEUE_SECTIONS for status in group]
    open_agreements = list(Agreement.objects.filter(status__in=statuses).order_by("needed_by"))
    for agreement in open_agreements:
        agreement.triage_rank, agreement.triage_reason = triage(agreement)
    # Within each section: escalated findings first, then high severity, then no findings, then the rest;
    # ties go to the earliest needed-by date (the list is already in that order and the sort is stable).
    open_agreements.sort(key=lambda agreement: -agreement.triage_rank)
    sections = [
        (heading, [agreement for agreement in open_agreements if agreement.status in group])
        for heading, group in QUEUE_SECTIONS
    ]
    return render(request, "core/queue.html", {"sections": sections})


@role_required(*STAFF_ROLES)
def decided(request):
    """Agreements that already have an outcome (cleared, or cleared with conditions), newest first.
    The work queue shows only open ones, so this is where a finished agreement can be found."""
    statuses = [Agreement.Status.CLEARED, Agreement.Status.CLEARED_WITH_CONDITIONS]
    agreements = []
    for agreement in Agreement.objects.filter(status__in=statuses).prefetch_related("dispositions__decided_by"):
        agreements.append((agreement, agreement.dispositions.last()))
    agreements.sort(key=lambda row: row[1].decided_at if row[1] else row[0].submitted_at, reverse=True)
    return render(request, "core/decided.html", {"agreements": agreements})


def save_manual_finding(form, agreement, user, default_reason):
    """Save a finding a person entered: marked present by that person, severity from the playbook entry."""
    flag = form.save(commit=False)
    flag.agreement = agreement
    flag.kind = Flag.Kind.PRESENT
    flag.source = Flag.Source.MANUAL
    flag.severity = flag.provision.default_severity
    flag.reason = flag.reason or default_reason
    flag.created_by = user
    flag.save()
    return flag


@role_required(*REVIEW_ROLES)
def identify(request, pk):
    """Manual identification, workflow stage 3: a reviewer marks which playbook provisions the
    agreement contains and pastes the words that show each one. Automatic findings are listed too."""
    agreement = get_object_or_404(Agreement, pk=pk)
    if agreement.status != Agreement.Status.AWAITING_IDENTIFICATION:
        messages.error(request, "This agreement is not waiting for identification.")
        return redirect("agreement_detail", pk=pk)

    form = FindingForm(request.POST or None, agreement=agreement)
    if request.method == "POST" and form.is_valid():
        flag = save_manual_finding(form, agreement, request.user, f"Marked present by {request.user.username}.")
        messages.success(request, f"Added {flag.provision} (clause {flag.clause.position}).")
        return redirect("identify", pk=pk)

    return render(request, "core/identify.html", {
        "agreement": agreement,
        "form": form,
        "clauses": agreement.clauses.all(),
        "findings": agreement.live_flags.select_related("provision", "clause"),
        "removed": agreement.removed_flags,
    })


@require_POST
@role_required(*REVIEW_ROLES)
def remove_finding(request, pk, flag_pk):
    """Undo a finding added by mistake. Only allowed before review starts."""
    flag = get_object_or_404(Flag, pk=flag_pk, agreement_id=pk)
    if flag.agreement.status != Agreement.Status.AWAITING_IDENTIFICATION:
        raise PermissionDenied("Findings cannot be removed once review has started; they are part of the record.")
    reason = " ".join(request.POST.get("reason", "").split())
    if len(reason) < 5:
        messages.error(request, "Say why you are removing this finding (a few words at least). Nothing was removed.")
        return redirect("identify", pk=pk)
    # The finding is kept, marked removed, with who, when and why, so the audit section can show it.
    flag.status = Flag.Status.REMOVED
    flag.removed_by = request.user
    flag.removed_at = timezone.now()
    flag.removed_reason = reason
    flag.save()
    messages.success(request, f"Removed {flag.provision}. It stays in the agreement's audit record.")
    return redirect("identify", pk=pk)


@require_POST
@role_required(*REVIEW_ROLES)
def finish_identification(request, pk):
    """Send the agreement to review. From here on its findings are part of the record."""
    finished = Agreement.objects.filter(pk=pk, status=Agreement.Status.AWAITING_IDENTIFICATION).update(
        status=Agreement.Status.IN_REVIEW
    )
    if finished:
        messages.success(request, "Identification finished. The agreement is now in review.")
    return redirect("agreement_detail", pk=pk)


@login_required
def review(request, pk):
    """Review, workflow stages 7 and 8: decide each finding, then record the agreement's outcome."""
    agreement = get_object_or_404(Agreement, pk=pk)
    if not can_review(request.user, agreement):
        raise PermissionDenied(REVIEW_REFUSAL)
    return render_review(request, agreement)


def render_review(request, agreement, bound_forms=None, disposition_form=None, finding_form=None, note_form=None):
    """Show the review page. Forms that failed their checks are passed in, so their errors show."""
    bound_forms = bound_forms or {}
    flags = agreement.live_flags.select_related("provision", "clause", "created_by").prefetch_related(
        "decisions__decided_by"
    )
    # Low-confidence AI findings are listed last (and marked in the page): the app's low-confidence behavior.
    flags = sorted(flags, key=lambda flag: flag.is_low_confidence)
    items = [(flag, bound_forms.get(flag.pk) or DecisionForm(prefix=f"flag{flag.pk}", flag=flag)) for flag in flags]
    clause_library.for_review([flag for flag, _ in items])  # similar clauses from the CUAD contracts
    return render(request, "core/review.html", {
        "agreement": agreement,
        "items": items,
        "undecided": undecided_count(agreement),
        "disposition_form": disposition_form or DispositionForm(outcomes=allowed_outcomes(agreement)),
        "finding_form": finding_form or FindingForm(agreement=agreement),
        "note_form": note_form or NoteForm(),
        "notes": agreement.notes.select_related("written_by"),
    })


@require_POST
@login_required
def decide_flag(request, pk, flag_pk):
    """Record one decision (accept, dismiss or escalate) on one finding, with its reason."""
    flag = get_object_or_404(Flag.objects.select_related("agreement", "provision"), pk=flag_pk, agreement_id=pk)
    if not can_review(request.user, flag.agreement):
        raise PermissionDenied(REVIEW_REFUSAL)
    form = DecisionForm(request.POST, prefix=f"flag{flag.pk}", flag=flag)
    if not form.is_valid():
        return render_review(request, flag.agreement, bound_forms={flag.pk: form})
    record_decision(flag, request.user, form.cleaned_data["action"], form.cleaned_data["reason"],
                    form.cleaned_data.get("contract_end"), form.cleaned_data.get("notice_days"))
    messages.success(request, f"Recorded: {flag.provision}, {flag.get_status_display().lower()}.")
    return redirect("review", pk=pk)


@require_POST
@login_required
def add_missed_finding(request, pk):
    """During review, add a provision that identification missed. It starts open, like every other finding."""
    agreement = get_object_or_404(Agreement, pk=pk)
    if not can_review(request.user, agreement):
        raise PermissionDenied(REVIEW_REFUSAL)
    form = FindingForm(request.POST, agreement=agreement)
    if not form.is_valid():
        return render_review(request, agreement, finding_form=form)
    flag = save_manual_finding(
        form, agreement, request.user, f"Added during review by {request.user.username}; identification missed it."
    )
    messages.success(request, f"Added {flag.provision}. Decide it like the other findings.")
    return redirect("review", pk=pk)


@require_POST
@login_required
def dispose(request, pk):
    """Record the outcome for the whole agreement: cleared, cleared with conditions, or escalated."""
    agreement = get_object_or_404(Agreement, pk=pk)
    if not can_review(request.user, agreement):
        raise PermissionDenied(REVIEW_REFUSAL)
    form = DispositionForm(request.POST, outcomes=allowed_outcomes(agreement))
    if not form.is_valid():
        return render_review(request, agreement, disposition_form=form)
    try:
        disposition = record_disposition(
            agreement, request.user, form.cleaned_data["outcome"], form.cleaned_data["conditions"]
        )
    except ReviewError as error:
        messages.error(request, str(error))
        return redirect("review", pk=pk)
    messages.success(request, f"Recorded the outcome: {disposition.get_outcome_display()}.")
    return redirect("agreement_detail", pk=pk)


@role_required(*STAFF_ROLES)
def reports(request):
    """Reporting, workflow stage 10. Procurement's three questions (brief section 2, as amended by
    Change Notice 1): how many agreements are in review, how long they have waited, and which
    provisions come up most often."""
    now = timezone.now()
    waiting = []
    for heading, statuses in QUEUE_SECTIONS:
        days = [
            (now - submitted).days
            for submitted in Agreement.objects.filter(status__in=statuses).values_list("submitted_at", flat=True)
        ]
        waiting.append({
            "stage": heading,
            "count": len(days),
            "median": median(days) if days else None,
            "longest": max(days) if days else None,
        })

    # Turnaround: days from submission to the first recorded outcome, for agreements that have one.
    finished = Agreement.objects.annotate(first_outcome=Min("dispositions__decided_at")).exclude(first_outcome=None)
    turnaround = [(agreement.first_outcome - agreement.submitted_at).days for agreement in finished]

    provisions = Provision.objects.annotate(
        found=Count("flags", filter=~Q(flags__status=Flag.Status.REMOVED)),
        agreements=Count("flags__agreement", filter=~Q(flags__status=Flag.Status.REMOVED), distinct=True),
        accepted=Count("flags", filter=Q(flags__status=Flag.Status.ACCEPTED)),
        dismissed=Count("flags", filter=Q(flags__status=Flag.Status.DISMISSED)),
        escalated=Count("flags", filter=Q(flags__status=Flag.Status.ESCALATED)),
    ).order_by("-found", "name")

    return render(request, "core/reports.html", {
        "waiting": waiting,
        "finished": len(turnaround),
        "median_turnaround": median(turnaround) if turnaround else None,
        "provisions": provisions,
    })


@login_required
def agreement_summary(request, pk):
    """A one-page printable record of an agreement for Legal: findings, decisions, outcome and audit."""
    agreement = get_object_or_404(Agreement, pk=pk)
    if request.user.role not in STAFF_ROLES:
        raise PermissionDenied("The printable review record is for reviewers and approvers.")
    return render(request, "core/summary.html", {
        "agreement": agreement,
        "outcome": agreement.dispositions.last(),
        "flags": agreement.live_flags.select_related("provision", "clause").prefetch_related("decisions__decided_by"),
        "removed": agreement.removed_flags,
        "notes": agreement.notes.select_related("written_by"),
        "history": audit_history(agreement),
        "printed": timezone.now(),
    })


@role_required(*STAFF_ROLES)
def digest(request):
    """A one-screen summary of the week: what is waiting, what is late, what was decided, what renewals are due."""
    today = timezone.localdate()
    week_ago = timezone.now() - timezone.timedelta(days=7)
    open_statuses = [status for _, group in QUEUE_SECTIONS for status in group]
    open_agreements = Agreement.objects.filter(status__in=open_statuses)
    decided = Disposition.objects.filter(decided_at__gte=week_ago)
    soon = [r for r in Flag.objects.filter(status=Flag.Status.ACCEPTED, contract_end__isnull=False, notice_days__isnull=False)
            .select_related("agreement") if 0 <= (r.notice_deadline - today).days <= 30]
    return render(request, "core/digest.html", {
        "waiting": [(heading, open_agreements.filter(status__in=group).count()) for heading, group in QUEUE_SECTIONS],
        "overdue": open_agreements.filter(needed_by__lt=today).order_by("needed_by"),
        "due_soon": open_agreements.filter(needed_by__gte=today, needed_by__lte=today + timezone.timedelta(days=7)).order_by("needed_by"),
        "decided_week": [(label, decided.filter(outcome=value).count()) for value, label in Disposition.Outcome.choices],
        "renewals_soon": sorted(soon, key=lambda f: f.notice_deadline),
        "today": today,
    })


# Saved questions for the "Ask the data" page. Each is fixed SQL written here, run as a read-only query.
# There is no box for typing SQL, because the tables hold contract text. The plain-English question box is
# different: the AI writes the SQL, only over the reporting views, and the database runs it as a role that can
# read nothing else (core/questions.py). (title, plain question, SQL, parameter name or names)
ASK_THE_DATA = [
    ("Which provisions do reviewers dismiss most?",
     "A high count means that kind of finding is often wrong in practice.",
     "SELECT provision, decided, dismissed FROM v_provision_reliability WHERE decided > 0 ORDER BY dismissed DESC, provision",
     None),
    ("Which agreements have waited more than 7 days?",
     "Agreements still open a week after they were submitted.",
     "SELECT vendor, status, needed_by FROM v_agreement_summary WHERE submitted_at < %s AND status IN "
     "('submitted', 'processing', 'read_failed', 'awaiting_id', 'in_review', 'escalated') ORDER BY needed_by",
     "week_ago"),
    ("How many decisions has each person made?",
     "Reviewer and approver workload, counted from the add-only decision record.",
     "SELECT u.username, COUNT(*) AS decisions FROM core_flagdecision d JOIN core_user u ON u.id = d.decided_by_id "
     "GROUP BY u.username ORDER BY decisions DESC",
     None),
    ("Which vendors have more than one agreement?",
     "Vendors with a history worth reading before the next review.",
     "SELECT v.name, COUNT(*) AS agreements FROM core_vendor v JOIN core_agreement a ON a.vendor_ref_id = v.id "
     "GROUP BY v.name HAVING COUNT(*) > 1 ORDER BY agreements DESC",
     None),
    ("What was removed before review, and why?",
     "Findings taken out during identification, kept for audit.",
     "SELECT a.vendor, p.name AS provision, f.removed_reason FROM core_flag f JOIN core_agreement a ON a.id = f.agreement_id "
     "JOIN core_provision p ON p.id = f.provision_id WHERE f.status = 'removed' ORDER BY f.removed_at DESC",
     None),
    ("Which notice deadlines fall in the next 90 days?",
     "From the renewal view, which works out each deadline in SQL: contract end minus notice days.",
     "SELECT vendor, business_unit, notice_deadline, contract_end, notice_days FROM v_renewal_deadlines "
     "WHERE notice_deadline BETWEEN %s AND %s ORDER BY notice_deadline",
     ("today", "in_90_days")),
    ("How many findings does each agreement have?",
     "From the agreement summary view; removed findings are counted separately.",
     "SELECT vendor, status, findings, removed_findings FROM v_agreement_summary ORDER BY findings DESC, vendor",
     None),
]


@role_required(*STAFF_ROLES)
def ask_the_data(request):
    """Run the saved questions and show each one's SQL beside its result.

    Staff can also ask their own question in plain English (core/questions.py). Asking records the question and
    redirects to ?answer=<id>, which runs the recorded SQL again, so a recent question can be rerun from its link.
    The box is off when the AI is switched off.
    """
    question_box = "ai" in settings.AUTO_IDENTIFY
    if request.method == "POST":
        if not question_box:
            raise PermissionDenied("The AI is switched off, so the question box is off too.")
        text = request.POST.get("question", "").strip()[:500]
        if not text:
            return redirect("ask_the_data")
        record, _columns, _rows, _more = questions.ask(text, request.user)
        return redirect(f"{reverse('ask_the_data')}?answer={record.pk}")
    asked = None
    if request.GET.get("answer", "").isdigit():
        record = get_object_or_404(DataQuestion.objects.select_related("asked_by"), pk=request.GET["answer"])
        asked = {"record": record, "columns": [], "rows": [], "more": False, "error": ""}
        if record.outcome == DataQuestion.Outcome.ANSWERED:
            try:
                asked["columns"], asked["rows"], asked["more"] = questions.run(questions.check(record.sql))
            except questions.QueryRefused as error:
                asked["error"] = str(error)
    today = timezone.localdate()
    parameters = {"week_ago": timezone.now() - timezone.timedelta(days=7), "today": today,
                  "in_90_days": today + timezone.timedelta(days=90)}
    results = []
    with connection.cursor() as cursor:
        for title, question, sql, parameter in ASK_THE_DATA:
            names = (parameter,) if isinstance(parameter, str) else parameter or ()
            cursor.execute(sql, [parameters[name] for name in names] or None)
            columns = [column[0] for column in cursor.description]
            results.append({"title": title, "question": question, "sql": sql, "columns": columns,
                            "rows": cursor.fetchall()})
    return render(request, "core/ask_the_data.html", {
        "results": results, "engine": connection.vendor, "question_box": question_box, "asked": asked,
        "question_model": settings.AI_QUESTION_MODEL,
        "recent": DataQuestion.objects.select_related("asked_by")[:10],
    })


@role_required(*STAFF_ROLES)
def renewals(request):
    """The renewal calendar: for every accepted auto-renewal finding, the last day to give notice."""
    today = timezone.localdate()
    flags = (Flag.objects.filter(status=Flag.Status.ACCEPTED, contract_end__isnull=False, notice_days__isnull=False)
             .select_related("agreement", "provision"))
    rows = []
    for flag in flags:
        deadline = flag.notice_deadline
        days_left = (deadline - today).days
        state = "passed" if days_left < 0 else "soon" if days_left <= 30 else "later"
        rows.append({"flag": flag, "deadline": deadline, "days_left": days_left, "state": state})
    rows.sort(key=lambda row: row["deadline"])
    calendar_url = None
    if request.user.calendar_token:
        calendar_url = request.build_absolute_uri(reverse("renewal_calendar", args=[request.user.calendar_token]))
    return render(request, "core/renewals.html", {
        "rows": rows, "today": today, "calendar_url": calendar_url,
        "webcal_url": calendar_url and "webcal://" + calendar_url.split("://", 1)[1],
    })


@role_required(*STAFF_ROLES)
@require_POST
def renewal_calendar_link(request):
    """Give this person a new secret calendar address. Any address they had before stops working."""
    request.user.calendar_token = secrets.token_urlsafe(24)
    request.user.save(update_fields=["calendar_token"])
    messages.success(request, "Your calendar address is below. Any address you had before no longer works.")
    return redirect("renewals")


def renewal_calendar(request, token):
    """The renewal deadlines as an iCalendar feed for Outlook. No login: the secret address is the key.

    It answers only while the address is the person's current one, their account is active, and their role can
    see the Renewals page. Anything else gets the same "not found", so the answer gives nothing away.
    """
    user = User.objects.filter(calendar_token=token, is_active=True).first() if len(token) <= 64 else None
    if user is None or user.role not in STAFF_ROLES:
        raise Http404("No such calendar.")
    text = calendar_feed.calendar(
        calendar_feed.renewal_deadlines(),
        link_for=lambda pk: request.build_absolute_uri(reverse("agreement_detail", args=[pk])),
        host=request.get_host().split(":")[0],
        stamp=timezone.now(),
    )
    response = HttpResponse(text, content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = 'inline; filename="calder-renewals.ics"'
    response["Cache-Control"] = "private, max-age=0"
    return response


@role_required(*STAFF_ROLES)
def vendors(request):
    """The vendor list, with how many agreements each has. Administrators add new vendors here."""
    if request.method == "POST":
        if request.user.role != "admin":
            raise PermissionDenied("Only an administrator can add a vendor.")
        name = " ".join(request.POST.get("name", "").split())
        if not name:
            messages.error(request, "Type the vendor's name.")
        elif Vendor.objects.filter(name__iexact=name).exists():
            messages.error(request, f"{name} is already in the list.")
        else:
            Vendor.objects.create(name=name, added_by=request.user)
            messages.success(request, f"Added {name}. Requesters can now pick it.")
        return redirect("vendors")
    return render(request, "core/vendors.html", {"vendors": Vendor.objects.annotate(total=Count("agreements"))})


@role_required(*STAFF_ROLES)
def vendor_history(request, pk):
    """Every agreement with one vendor, newest first, with the outcome of each."""
    vendor = get_object_or_404(Vendor, pk=pk)
    return render(request, "core/vendor_history.html", {
        "vendor": vendor, "agreements": vendor.agreements.order_by("-submitted_at"),
    })


@role_required(*STAFF_ROLES)
def reliability(request):
    """How far to trust each kind of finding: the measured numbers beside what reviewers have actually decided."""
    rows = []
    for provision in Provision.objects.order_by("name"):
        live = provision.flags.exclude(status__in=[Flag.Status.REMOVED, Flag.Status.OPEN])
        decided = live.count()
        dismissed = live.filter(status=Flag.Status.DISMISSED).count()
        rows.append({
            "provision": provision,
            "decided": decided,
            "dismissed": dismissed,
            "dismissed_percent": round(100 * dismissed / decided) if decided else None,
        })
    return render(request, "core/reliability.html", {"rows": rows})


@require_POST
@role_required(*STAFF_ROLES)
def add_note(request, pk):
    """Add a note about the agreement as a whole. Notes are internal and are only ever added."""
    agreement = get_object_or_404(Agreement, pk=pk)
    form = NoteForm(request.POST)
    if not form.is_valid():
        return render_review(request, agreement, note_form=form)
    note = form.save(commit=False)
    note.agreement = agreement
    note.written_by = request.user
    note.save()
    messages.success(request, "Note added.")
    return redirect("review", pk=pk)
