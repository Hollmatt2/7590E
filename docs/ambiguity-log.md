# Ambiguity log

Graded (brief, section 10). For each open question: the options considered, the decision, the reasoning,
and the consequence for the design. The decisions and reasoning are Matt's.

"What the app does now" records the temporary behavior built on 2026-09-14 so the app could run. It is a
starting point, not a decision.

## 1. Advisory or gating
Does a pending review block the Requester, or only inform them?
- What the app does now: advisory. The requester only sees the status.
- Options considered: advisory, so the requester sees the status and decides; gating, so a pending review
  blocks them from proceeding; advisory now with gating once there is a purchasing integration.
- Decision: advisory (2026-09-17).
- Reasoning: the app cannot stop a regional manager signing a PDF that arrived in their email, which is how
  Calder got into this. Claiming to gate would be claiming control the system does not have. What the app can
  do is make the status and the outcome visible, and give Procurement the numbers to enforce a policy that
  Calder, not the software, owns.
- Consequence for the design: statuses are informative rather than blocking; no agreement is ever locked from
  the requester's side; the reports exist partly so Procurement can see who is proceeding without review.
  Gating would need the purchase-order integration that section 8 puts out of scope.

## 2. Playbook mutability
When an Administrator changes a standard position, what happens to completed reviews: re-run, mark stale, or leave alone?
- What the app does now: leaves them alone. Nothing is re-run.
- Options considered: leave finished reviews alone; mark them as reviewed under an older playbook; re-run
  them against the new one.
- Decision: leave them alone (2026-09-17).
- Reasoning: a decision was made in a context, and the record has to keep that context or it stops being an
  audit record. Re-running rewrites history and could reopen closed agreements; marking stale is honest but
  adds machinery nobody asked for while the playbook is still changing weekly.
- Consequence for the design: each flag copies the severity in force when it was raised rather than reading
  the playbook later, so changing a severity never rewrites past reviews. Playbook versioning with
  re-evaluation is in the stretch backlog (brief, section 8).

## 3. Playbook scope
One organization-wide standard per provision, or different standards per agreement type?
- What the app does now: one playbook for every agreement type.
- Options considered: one organization-wide playbook; a separate playbook per agreement type; one playbook
  where only the severity varies by type.
- Decision: per agreement type, implemented as scope on each provision (2026-09-17).
- Reasoning: a data processing addendum and a logistics contract do not carry the same risks, and flagging
  insurance on a SaaS subscription trains reviewers to ignore flags. Keeping one list of provisions, each
  marked with the types it applies to, gets the accuracy without five playbooks to maintain and measure.
- Consequence for the design: `Provision.agreement_types` (empty means every type), set on the administrator
  screen and in `seed/playbook.csv`. Automatic identification and the manual screen both offer only the
  provisions that apply to that agreement's type. Starting mapping: insurance on professional services,
  licensing and logistics; audit rights on software subscriptions, data processing addenda and logistics;
  the other eight on every type. Evaluation still measures categories, not types, since the CUAD corpus has
  no Calder agreement types.

## 4. Low-confidence handling
Suppress, warn, or a separate queue? Ties to the threshold note.
- What the app does now: warn. AI findings below 0.5 confidence (the `AI_LOW_CONFIDENCE` setting) are
- Options considered: hide findings below the threshold; send them to a separate queue; show them, marked, ordered last.
- Decision: show every finding, mark the low-confidence ones "check carefully", and list them last (2026-09-17).
- Reasoning: Calder's stated fear is a real problem the system stays silent about, because that is what stops
  people trusting it. Hiding a finding is exactly that failure, and a separate queue is a queue nobody has time
  to work. Marking keeps the reviewer's attention ordered without the system deciding for them.
- Consequence for the design: `AI_LOW_CONFIDENCE` (0.9 since 2026-09-17, see `docs/threshold-note.md`) only
  affects display, never whether a finding is saved.
  The review page marks those findings and sorts them last: about three in ten AI findings, holding most of
  the wrong ones.

## 5. Document retention
Is the uploaded agreement kept after disposition, and for how long? What does the record look like once it is gone?
- What the app does now: keeps every file indefinitely.
- Options considered: keep the document forever; delete it a fixed time after the outcome; delete it as soon
  as the review finishes.
- Decision: the app can delete documents on a schedule, and the period is an administrator setting that
  starts at 0, meaning keep (2026-09-17). Calder has not stated a policy, so the system does not invent one.
- Reasoning: deleting a vendor agreement by default would destroy the evidence behind a recorded decision,
  which is worse for Calder than storing a public contract too long. But a real retention policy is normal in
  procurement, so the mechanism has to exist before Legal asks for it, not after.
- Consequence for the design: `Configuration.document_retention_days` on the administrator screen, and
  `python manage.py purge_documents` deletes only the file, never the record. The agreement page then says
  the document was deleted on a date and that the record remains. Findings quote their source text, so a
  review stays readable without the file.

## 6. Note visibility
Can a Requester see reviewer deliberation, or only outcomes?
- What the app does now: requesters see the status, the outcome and any conditions, but not the findings,
- Options considered: show requesters everything, including reviewer notes and findings; show them the
  outcome and any conditions only.
- Decision: requesters see status, outcome and conditions. Findings and reviewer notes are internal
  (2026-09-17).
- Reasoning: the brief's role table gives a Requester the outcome and any conditions, and a review that a
  requester reads over the shoulder stops being candid. What a requester needs is what to do next, which the
  conditions say.
- Consequence for the design: `show_findings` in the agreement view is true only for staff roles; the notes
  and history sections follow the same flag, and the review pages are behind a role check.

## 7. Dismissal semantics
Is a dismissal a judgment about this contract alone, or a signal the system carries forward?
- What the app does now: this contract alone.
- Options considered: a dismissal is about this contract only; dismissals are counted and reported but change
  nothing automatically; dismissals carry forward and suppress that provision in future.
- Decision: this contract only (2026-09-17).
- Reasoning: "not an issue here" is not "never flag this again". Carrying dismissals forward would quietly
  stop the system reporting something real, which is the exact failure Calder described. If a rule is wrong
  often enough to matter, the fix is to change the rule deliberately and re-measure it, not to let the queue
  drift.
- Consequence for the design: a decision writes a row against one flag and nothing else; no feedback loop
  touches identification. Counting dismissals per provision in the reports is an obvious next step and would
  give the evidence for changing a rule on purpose.

## 8. Definition of done
Is a review complete when every flag has a disposition, or when the Reviewer says it is?
- What the app does now: the outcome can be recorded only after every finding has a decision.
- Options considered: a review is done when every finding has a decision; done when the reviewer says so;
  done when every finding has a decision, with a way to dismiss several at once.
- Decision: every finding has a decision (2026-09-17).
- Reasoning: it makes the record complete by construction. Nobody can close an agreement while a finding sits
  there that no one looked at, and "I decided not to look" is not something you want to discover in an audit
  six months later. The cost is clicks on a noisy contract, which is a reason to improve precision rather
  than to loosen the rule.
- Consequence for the design: `record_disposition` refuses an outcome while any flag is open, and the review
  page says how many are left. A bulk dismiss with one shared reason stays on the list as a usability
  improvement, to be tested in the usability sessions.

## Others found while building

### 9. Can a Reviewer approve an agreement they submitted? (brief, section 3)
- What the app does now: no. Nobody reviews an agreement they submitted.
- Options considered: allow it, since a small team may have nobody else free; forbid it.
- Decision: forbid it (2026-09-14; confirmed by Matt 2026-12-07).
- Reasoning: separation of duties. The person who wants the contract signed has an interest in it clearing,
  and a record showing the requester cleared their own agreement is worth nothing to Legal. Calder has two
  attorneys but also a procurement team, so somebody else is always available.
- Consequence for the design: `can_review` returns False when the agreement's submitter is the current user,
  whatever their role. An administrator with a genuine conflict has to hand it to another reviewer, which is
  the outcome we want anyway.

### 10. Is Approver a separate role, or a permission some Reviewers hold? (section 3)
- What the app does now: four separate roles.
- Options considered: four roles as the brief lists them; three, with Approver as a permission some Reviewers
  hold.
- Decision: keep four (2026-09-14; confirmed by Matt 2026-12-07).
- Reasoning: the brief allows three if it can be justified, and the argument for merging is that Calder has
  one Associate General Counsel, so the Approver role has one holder. The argument against is stronger here:
  final disposition on escalated items is exactly the boundary Legal cares about, and a role makes that
  boundary visible in the record rather than hidden in a permission flag.
- Consequence for the design: `User.role` has four values; `REVIEW_ROLES` covers reviewer and approver, and
  only the approver can finish an escalated agreement. Collapsing to three later would be a data migration,
  not a redesign.

### 11. What does a user see without permission: hidden, or visible but locked? (section 3)
- What the app does now: links a role cannot use are hidden. If the person opens the address anyway, they go back
  to their own starting page with a message saying the page is not part of their role and that this is how the
  app is set up, not a fault.
- Options considered: hide what a user cannot use; show it disabled with an explanation; refuse the address with
  a "403 Forbidden" error page.
- Decision: hide the links, and answer a typed address with a plain message, not an error page (first drafted
  2026-09-14 with the 403 page; changed by Matt 2026-12-07).
- Reasoning: Matt's objection to the 403 page was that people read an error as "maybe I do have access and
  something is broken". A message that says the page belongs to another role and that nothing is wrong answers
  that. Hiding the links keeps each role's screen to what that role does. The permission check still runs on the
  server for every page, so hiding is presentation and the check is the protection.
- Consequence for the design: `FriendlyRefusalMiddleware` (`core/middleware.py`) catches a refusal, adds the
  message and redirects to `home`, which sends each role to its own start page. The refused action does not run,
  so a refused POST changes no data. Tests assert a redirect and the message.

### 12. Is escalation a state or a separate queue? (section 4)
- What the app does now: a status, shown as its own section of the work queue. Only the approver finishes it.
- Options considered: escalation as a status on the agreement; escalation as a separate queue with its own
  list and rules.
- Decision: a status, shown as its own section of the work queue (2026-09-14; confirmed by Matt 2026-12-07).
- Reasoning: the agreement is still the unit of work, and a second queue would mean two places to look and
  two things to keep in step. A status with its own section in the queue gives the approver the same view
  without splitting the model.
- Consequence for the design: `Agreement.Status.ESCALATED`, `allowed_outcomes` limits an escalated agreement
  to cleared or cleared with conditions, and `can_review` gives escalated agreements to approvers only.

### 13. Can a completed review be reopened, and what happens to the earlier record? (section 4)
- What the app does now: it cannot be reopened.
- Options considered: allow reopening, keeping the earlier record; allow it and replace the record; forbid it.
- Decision: forbid reopening for now (2026-09-14; confirmed by Matt 2026-12-07).
- Reasoning: the value of the record is that it cannot be edited after the fact. A revised contract is a new
  agreement, not a rewrite of the old review. The honest cost is a reviewer who records the wrong outcome and
  cannot correct it, which a usability session may well raise; the answer would be a correcting entry, never
  an edit.
- Consequence for the design: statuses move forward only, and dispositions are add-only rows. If reopening is
  added later it will be a new disposition on top of the old one, leaving both in the history.

### 14. How does a revised resubmission relate to the original agreement? (brief, section 4)
- What the app does now: the intake form has an optional "Revised version of an earlier submission" field. The
  new agreement stores a link (`Agreement.supersedes`). Its page says "This is a revised version of..." with the
  earlier agreement's status, and the earlier page says that a revised version was submitted.
- Options considered: a resubmission is an unrelated agreement; a resubmission links to the original as a new
  version.
- Decision: link to the original (first drafted 2026-09-14 as unrelated; changed by Matt 2026-12-07, who said a
  revision should attach to the original).
- Reasoning: Calder's reviewers will ask what changed since the last draft. Both agreements and both reviews
  stay whole, so the record of the first review is never edited; the link only connects them.
- Consequence for the design: nullable self-link, migration 0009. A requester can link only to their own
  agreements; staff can link to any. Not built: a side-by-side comparison of the two texts, which stays future work.

### 15. If one finding is escalated, must the whole agreement be escalated?
- What the app does now: yes.
- Options considered: one escalated finding escalates the agreement; the reviewer chooses the outcome
  regardless of individual findings.
- Decision: one escalated finding escalates the agreement (2026-09-14; confirmed by Matt 2026-12-07).
- Reasoning: escalation means "somebody senior has to see this". Letting a reviewer clear an agreement that
  contains an escalated finding would make escalation advisory, and the point of the flag is that it is not.
- Consequence for the design: `allowed_outcomes` returns only Escalated while any flag is escalated, and the
  approver then decides the agreement as a whole.

### 16. Who may submit agreements?
- What the app does now: requesters. An administrator may submit as an exception, and then must give initials and
  a written reason, tick a box saying they understand a requester should normally submit, and sees a warning.
  Reviewers and approvers cannot submit.
- Options considered: any logged-in user; requesters only; requesters and administrators.
- Decision: requesters, plus administrators by exception with initials and a reason (first drafted 2026-09-14 as
  "any logged-in user"; changed by Matt 2026-12-07, who wanted intake to be safer and the administrator route
  heavily discouraged).
- Reasoning: an agreement's record should show who wanted it reviewed. If reviewers or approvers could submit,
  the person deciding could also be the person asking, which entry 9 already forbids at review time. An
  administrator sometimes has to act for someone who cannot log in, so that route exists, but it carries friction
  and a record so it is not used casually. The cost is that an attorney who receives a contract directly needs a
  Requester account to submit it.
- Consequence for the design: `SUBMIT_ROLES` in `core/permissions.py`; the intake view is limited to them
  (anyone else is returned to their starting page with a message). `Agreement.admin_initials` and
  `admin_reason` (migration 0010) are shown on the agreement page and in the history to staff.

### 17. Which file types are accepted?
- What the app does now: PDF, Word (.docx) and plain text, up to 20 MB. Scanned pages cannot be read.
- Options considered: PDF only; PDF and plain text; add Word documents; add scanned PDFs through text
  recognition.
- Decision: accept any readable document: PDF, Word .docx and plain text (first drafted 2026-09-14 as PDF and
  plain text; changed by Matt 2026-12-07, who wanted any readable document accepted).
- Reasoning: vendors send PDFs, but Calder's own staff and some vendors send Word drafts, and a revised
  agreement (entry 14) is often a Word file. Refusing them would push people back to converting by hand. Word
  files are real text, so reading them is reliable; scans are pictures of text, and recognizing them is a project
  of its own with its own accuracy problem underneath this one, so they are still refused with a clear message.
  Older .doc files are refused too, with the instruction to save as .docx.
- Consequence for the design: `ALLOWED_EXTENSIONS` in `core/forms.py` and `docx_text` in `core/reading.py`
  (python-docx; paragraphs and table cells in reading order). The form checks the extension, the size, and that
  the bytes match the type (PDF starts with %PDF, .docx with PK). A scan is detected by having almost no text
  and is reported as unreadable. Other formats are future work.

### 18. What happens to automatic findings a person removes before review?
- What the app does now: removing one requires a written reason. The finding is kept, marked "Removed before
  review" with who removed it, when and why. It is not shown for review and is not counted in the reports. It
  appears in a separate audit section on the agreement page (staff only) and in the agreement's history.
- Options considered: delete removed findings; keep them with a "removed" status so the record shows what the
  automatic methods produced; keep them but without a reason.
- Decision: keep them, require a reason, show them in a separate audit section (first drafted 2026-09-14 as
  "delete them"; changed by Matt 2026-12-07).
- Reasoning: a reviewer still does not want dozens of dead findings in front of them, so removed ones are out of
  the review list. But an auditor asking "what did the system produce, and who threw this away and why" needs the
  answer, and a person who must explain a removal is less likely to remove a real finding casually.
- Consequence for the design: `Flag.Status.REMOVED` with `removed_by`, `removed_at` and `removed_reason`
  (migration 0011). Removal is a status change, not a delete. `Agreement.live_flags` is what review and reports
  use; `removed_flags` feeds the audit section. Removal is allowed only during identification.
