# Final presentation video: script

For the eLC dropbox "Final Presentation Video and Binder" (due Tue 12/8, 11:59 pm; everything goes in one zip).
About 14 minutes at a normal pace. It follows the final-practice outline and the slides in
`/home/hollmatt1/Projects/calder-review/docs/final-practice-slides.html`. Lines in **[brackets]** say what to show.
The audience is Dr. Srinivasan, so file names and the build are fair game, unlike the managerial video.

Put it in your own words before you record. If you would now decide something differently, change the line and
tell me so the logs match.

Before recording:
- Open the live site in three windows: Chrome (requester), Chrome incognito (reviewer), Firefox (approver).
  Site: https://calder.100-59-211-221.nip.io. Password: /home/hollmatt1/calder-demo-password.txt
- Have one CUAD sample PDF ready to upload (seed/sample_contracts/).
- Have a second Word (.docx) file ready to upload, and a revised copy of one earlier submission (for the revision link).

---

## 1. The problem (about 1 minute)

**[Slide 1: title, then Slide 2: The problem]**

I'm Matt Holliday. I worked solo on the Vendor Agreement Review Assistant for Calder Industrial Supply.

Calder signs more than two hundred vendor agreements a year, and Legal sees about forty. Last spring that cost
them twice: three business units signed agreements with uncapped indemnification, and one agreement renewed
itself because nobody tracked a ninety-day notice window. They caught it eleven days late.

They asked for a first pass that says which agreements need an attorney and why. Their warning was that if it
misses something real, people stop trusting it. That warning shaped most of what follows.

## 2. What it does: live demo (about 4 minutes)

**[Slide 3: What it does. One sentence, then switch to the live site.]**

The flow is intake, reading, identification, review, outcome and record. I'll take one agreement all the way
through.

**[Requester window]**

As a requester, I upload the contract and give the vendor, agreement type, business unit and the date I need
it by. It takes a PDF, a Word file or plain text; scans are refused with a message. If this is a new draft of
something I sent before, I pick the earlier one in "Revised version of", and the reviewer will see both,
linked. It shows up under My submissions. The requester never sees the findings, only the status.

Only requesters submit. A reviewer or approver who opens that page is sent back to their own start page with a
plain message, not an error, because an error looks like something they could get fixed. An administrator can
submit on someone's behalf, but the form warns against it and asks for initials and a written reason, and
those are shown to every reviewer.

**[Reviewer window: work queue, then the review page]**

The reviewer's queue lists what's waiting. On the review page each finding names the provision, its severity,
and the exact words in the clause that triggered it, highlighted. Findings the AI is less sure about are
marked "check carefully" and listed last.

I'll accept this one, dismiss this one with a reason, and escalate this one. Every finding needs a decision and
a reason before the agreement can move on.

**[Reviewer window: identification screen]**

When someone removes a finding here they have to say why. It isn't deleted: it moves to a "Removed before
review" section on the agreement page, with who, when and why, so an auditor can see what the system produced.

This is the manual path. I highlight words in a clause and tag which provision they show. You suggested marking
up the text directly at the technical presentation, and I built it that evening. It also means the whole
system still works with the AI switched off.

**[Review page, then the Reliability page]**

Under each finding the review page says how that kind of finding did on my check set, for example that uncapped
liability is found 26% of the time and about 75% of its flags are wrong, with a warning to read the clause. The
Reliability page in the menu shows all ten provisions in one table, with the measured figures next to what
reviewers have actually dismissed on this site, so I can see whether use matches the test. It is a small sample
and the page says so. It also lists what the system cannot do.

When a revised agreement comes in, "See what changed" shows the added, removed and reworded clauses against the
earlier version, so the reviewer reads the differences and not the whole contract again.

**[Work queue, Renewals, Vendors]**

The queue now says why each agreement sits where it does: an escalated finding first, then high severity, then
agreements with no findings, because this system misses most uncapped liability and nothing flagged does not mean
safe. When a reviewer accepts an auto-renewal finding they must type the contract end date and the notice days,
and the Renewals page shows the last day to give notice, which is the eleven-days-late story. Requesters can only
submit for a vendor in the vendor list, which an administrator maintains, so each vendor has one history page.

**[Ask the data]**

This page runs six fixed questions and shows the SQL beside each answer. The decisions table cannot be edited:
the database itself refuses updates and deletes, so even an administrator can't rewrite the record. Clause search
uses Postgres full-text search. I restored a backup into a scratch database and the counts matched.

**[Approver window]**

Because something was escalated, only the approver can finish it. I clear it with conditions, which requires
writing the conditions. The History tab keeps the full record: who did what, when, and why.

**[Reports page]**

Reports shows what's waiting at each stage, how long reviews take, and which provisions come up most.

The system never decides. It points at clauses, and a person makes and signs every call.

## 3. My decisions (about 5 minutes)

**[Slide 4: My decisions. One row at a time.]**

After the technical presentation you told me I needed to make more decisions. These are the five that shaped
the system. Each is in the ambiguity log or change log.

**One: advise, don't block.** Software can't stop a manager signing a PDF that came by email, so claiming to
block would be false. Instead the status is visible to everyone, and the reports show who went ahead without
review. Whether review becomes mandatory is a policy decision for Calder.

**Two: ten provisions, not twelve.** Each one had to connect to a problem Calder named and have enough CUAD
examples to measure. I dropped exclusivity and warranty duration. Four are high severity: uncapped liability,
cap on liability, auto-renewal and notice period, because those are the two failures from last spring.

**Three: rule or AI for each provision, chosen by measurement.** I ran both methods on the same 40 CUAD
contracts. The AI did better on 8 of the 10. Governing law is the clearest case: the AI found 90% with 5% of its
flags wrong, and the text rule had 60% of its flags wrong. Insurance stays on a text rule because the rule finds
more. Audit rights stays on a rule because it was close to a tie and the rule costs nothing to run.

**Four: show everything, and mark low confidence.** Nothing is hidden. Below a confidence of 0.9, the finding is
marked "check carefully" and listed last. Below that line about three flags in four were wrong; above it, about
one in eleven. That's in the threshold note.

**Five: it works with the AI off.** The manual tagging path means every step still works if the AI is down,
the key expires, or Calder decides to switch it off.

One more, on hosting: the app was on Railway until late October, when the project and its data were lost. On
November 3 I moved it to my own AWS Lightsail server, in Docker behind Caddy with HTTPS. The trade-off is that I
now run the server myself, and that's written into the risk log.

## 4. How well it works (about 2.5 minutes)

**[Slide 5: How well it works]**

**Reliable:** governing law, auto-renewal and notice period, where the notice period is found 88% of the time.
That is the clause behind the missed renewal.

**Useful with a reviewer checking:** assignment, change of control, termination for convenience, cap on
liability, insurance and audit rights.

**Not reliable:** uncapped liability. It finds about 26% and about 75% of its flags are wrong. It is Calder's
first problem, so I kept it in and marked it instead of dropping it. Until it improves, Legal should read every
liability section.

I also tested ten Bonterms and Common Paper agreements that I changed on purpose. When I reversed an assignment
clause to favor the vendor, the system still flagged the clause but could not tell it had been reversed. That's
why every flag shows the exact words, so the reviewer reads them.

## 5. What's left, and next (about 1.5 minutes)

**[Slide 6: What's left, and next]**

**Usability sessions.** The brief wanted these before October 7. I did not run them with outside people, and
that is in the risk log as missed. What I did instead was play the requester, reviewer and approver myself on
December 6, which found two faults, a crash when no file was attached and a visible template comment. Both are
fixed. That is bug testing, not user research, and I'm not presenting it as the real thing.

**Harder PDFs.** Scanned PDFs have no text layer. The system marks them "Could not read the document" and puts
them in their own queue for a person, instead of guessing. There's no OCR yet; that's listed in known issues.

**Uncapped liability.** This is the biggest gap that matters to Calder, and it's where I'd spend the next
effort.

**Decisions that belong to Calder:** whether review becomes required before signing, and whether they'd accept
more wrong flags in exchange for fewer misses.

## 6. In short (about 30 seconds)

**[Slide 7: In short]**

The system gives Legal a first pass on every vendor agreement, shows the exact words behind every flag, and
leaves every decision to a person. It's strong on renewals and notice periods, useful with checking on six
more provisions, and weak on uncapped liability, which I've marked instead of hiding. Thank you.

---

## If he asks you to explain a file

- `core/models.py`: the seven database tables, such as agreement, provision, flag and decision.
- `core/reading.py`: reads the PDF with pdfplumber and splits it into clauses. A PDF with no text is marked
  "read failed".
- `core/ai_identify.py`: sends clauses to Claude Haiku, gets back present, quote and confidence, and checks
  that the quote really appears in the clause.
- `core/rules.py`: the text rules for insurance and audit rights.
- `core/review.py`: the rules for decisions, such as nobody reviewing their own submission.
