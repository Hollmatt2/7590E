# Managerial storytelling presentation: video script

The 10/7 presentation, recorded and sent in as a video (Dr. Srinivasan asked for it this way on 10/23). Upload it to the eLC dropbox "Managerial Presentation_10_07_2026". The audience is Calder's Director of Procurement and Associate General Counsel, neither of them technical. His 9/30 notice: the problem in Calder's numbers, what changes, what it gets right and misses, challenges in business terms; no stack, no pipeline diagram, no schema. About 10 minutes. Lines in [brackets] are what to click or show. Lines marked (optional) can be cut.

## Before recording

- Record this after the final video, so the Renewals page shows the auto-renewal you accepted and Sphere 3D shows its outcome and conditions.
- Same windows as the final video: Chrome as requester, Chrome incognito as reviewer, Firefox as approver, on https://calder.100-59-211-221.nip.io. Password: /home/hollmatt1/calder-demo-password.txt
- Slides: /home/hollmatt1/Projects/calder-review/docs/final-practice-slides.html, slides 1 to 7. Skip slide 8 (it lists code files).

## 1. Opening (0:00 to 0:30)

**[On screen: Slide 1 · start talking when you hit record]**

Hi, I'm Matt Holliday, and this is my managerial presentation of the vendor agreement review assistant I built for Calder.

I'm talking to Calder's Director of Procurement and Associate General Counsel, so I'll stick to the business side.

I'll cover your problem, what changes once this is running, five decisions I made, how well it works, and what's left.

## 2. Your problem (0:30 to 1:30)

**[On screen: Slide 2]**

You sign over 200 vendor agreements a year, and Legal sees about 40 of them.

The rest get signed by a regional manager who scrolled to the signature block.

Last spring that cost you twice. Three business units signed agreements with uncapped indemnification.

And one agreement renewed itself because nobody tracked a 90-day notice window. You caught it 11 days late.

You didn't ask me to replace your attorneys. You asked for a first pass that says which agreements need one, and why.

And you gave one warning. If it misses something real, people stop trusting it, and you're worse off than before.

That warning drove most of my decisions.

## 3. What changes for each of you (1:30 to 3:30)

**[On screen: Slide 3 for one sentence, then the live site]**

Here's the whole path. Someone submits an agreement, the system points at the clauses that matter, a reviewer checks each one, and an approver gives the outcome.

**[Chrome as requester · My submissions]**

For a regional manager, not much changes, and that's on purpose.

They upload the agreement, pick the vendor, the type, their business unit and when they need it by.

Then they check this one page to see where it stands. They don't have to wait on anything.

**[Incognito as reviewer · work queue, then open Mossimo]**

For Legal, what changes is what lands on your desk.

Every agreement comes in already split into clauses, with ten kinds of provisions flagged.

Each flag shows the exact words in the contract, highlighted, so your reviewer doesn't have to reread the whole thing.

Your reviewer accepts, dismisses or escalates each one, and every one needs a written reason.

**[Reviewer · Renewals]**

When a reviewer accepts an auto-renewal, they enter the end date and the notice days, and this page shows the last day to give notice.

That's the renewal you caught 11 days late.

**[Requester window · open Sphere 3D · the outcome and conditions]**

Anything escalated goes to an approver, who gives the outcome: cleared, cleared with conditions, or escalated.

The person who submitted it sees the outcome and any conditions right here.

**[Reviewer · Reports]**

For Procurement, the Reports page shows what's waiting at each stage, how long it's been waiting, and which provisions come up most often.

Those are the three questions you said Procurement needs answered.

One thing it never does is decide. It points at clauses, and a person makes every call, with their name and reason on it.

## 4. Five decisions (3:30 to 6:30)

**[On screen: Slide 4 · one row at a time]**

The brief left a lot open on purpose, so here are the five decisions that matter most to you.

**[Row 1 · Advise, don't block]**

First, the system advises. It doesn't block anyone from signing.

Software can't stop a manager from signing a PDF that came in their email. That's how last spring happened.

So everyone can see the status instead, and the weekly digest lists anything still open past its needed-by date.

Making review a required step before signing is a Calder policy call, and I'll come back to it.

**[Row 2 · Ten provisions]**

Second, ten provisions. The contract dataset I tested on has 41 kinds of clauses, and I kept ten.

Each one had to connect to a problem you've told us about, and have enough labeled examples to measure.

Four are high severity, and they're the ones behind your two failures: uncapped liability, the cap on liability, auto-renewal, and the notice period to stop it.

I dropped exclusivity and warranty duration. You never raised either one, and they tested the worst.

**[Row 3 · Rules or AI, by testing]**

Third, for each provision I picked a simple text rule or the AI, by testing both on the same 40 contracts.

Eight of the ten have a text rule I could compare against, and the AI did better on six.

Governing law is the clearest. The AI found 90% of them, and only 5% of its flags were wrong. The text rule got 60% of its flags wrong.

Insurance stays on a text rule because the rule finds more of them, and for you a miss costs more than a wrong flag.

Audit rights was a tie, and the rule costs nothing to run.

**[Row 4 · Show everything]**

Fourth, nothing is ever hidden.

The AI gives each finding a confidence score. I could have hidden the low ones to make the page cleaner.

I didn't, because a hidden finding is exactly the silent miss you warned about.

Anything under 0.9 gets marked check carefully and goes to the bottom of the list.

Under 0.9, about three out of four flags were wrong. Above it, about one in eleven.

**[Row 5 · Works with the AI off]**

Fifth, it all works with the AI switched off.

If the AI service is down, or you decide not to use it, a reviewer highlights the words in a clause and tags the provision by hand.

The record and the reports work the same either way.

## 5. How well it works (6:30 to 8:30)

**[On screen: Slide 5]**

I'm not going to give you one accuracy number, because it would hide the part you most need to know.

Three provisions are reliable enough to act on: governing law, auto-renewal, and the notice period to stop a renewal.

That last one is the clause behind the renewal you caught 11 days late, and the system finds 88% of them.

Six are useful as long as a reviewer checks them: assignment, change of control, termination for convenience, the cap on liability, insurance and audit rights.

One isn't reliable, and it's uncapped liability, which is your first problem.

It finds about a quarter of those clauses, and three out of four of its flags are wrong.

Those clauses are usually written as exceptions to a liability cap, and they're worded differently in every contract.

I kept it in and marked it, instead of dropping it to make the numbers look better.

Until it gets better, Legal should read the liability section of every agreement.

I also tested ten standard agreements that I changed on purpose.

When I rewrote an assignment clause to favor the vendor, the system still flagged it, but it couldn't tell it had been flipped.

A reviewer reading the highlighted words would catch that in seconds. That's why every flag shows the exact words.

So use this to decide what to read first. Don't use it to decide an agreement is safe.

## 6. What's left, and two calls for you (8:30 to 9:50)

**[On screen: Slide 6]**

A few things are still open.

**[If you ran a usability session today, say who it was (their role, not their name), where they got stuck, and what you changed or why you didn't. If not, say the next line.]**

First, I didn't get to test it with people outside the project, and that's in my risk log as missed.

Second, scanned documents. If an agreement is a scan, the system says it couldn't read it and puts it in front of a person. It can't read scans yet.

Third is uncapped liability, which I covered. It's the biggest gap that matters to you.

(optional) And hosting. The service I started on went down in late October, so I moved it to a server I run myself. It's been up since November 3rd.

Two decisions are yours, not mine.

One is whether review becomes a required step before signing. The system shows you what's still open, but only a Calder policy can require it.

The other is whether you're OK with the trade-off I made: more wrong flags for your reviewers to dismiss, in exchange for fewer missed clauses. It's your attorneys' time.

## 7. In short (9:50 to 10:20)

**[On screen: Slide 7]**

So, to sum up. Legal sees about 40 of your 200 agreements today.

This reads every one, points at ten kinds of provisions with the exact words, and a person decides.

It's reliable on governing law, auto-renewal and the notice period. It isn't reliable yet on uncapped liability, and it tells you so.

Thank you.

**[STOP RECORDING]**

---

## Notes

- Sources for the numbers: 200+, about 40, 3 and 11 days from the project brief. Governing law 90% found and 5% wrong, the text rule 60% wrong, and the notice period 88%: docs/evaluation-ai-2026-09-17.md and docs/playbook-selection.md. The 0.9 line, three in four and one in eleven: docs/threshold-note.md. The reliable, useful and not-reliable groups, uncapped liability 26% found and 75% wrong, and the reversed assignment clause: docs/verification.md. Advise, don't block: ambiguity log entry 1. The hosting move on 11/3: risk log entry 13.
- Citing AI help: this script was drafted by Claude Code from the project's logs, slides and the final video script, and is cited in binder section 14.
