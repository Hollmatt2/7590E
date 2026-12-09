# Managerial storytelling presentation: video script

The 10/7 presentation, recorded and sent in as a video (Dr. Srinivasan asked for it this way on 10/23). Upload it to the eLC dropbox "Managerial Presentation_10_07_2026". The audience is Calder's Director of Procurement and Associate General Counsel, neither of them technical. His 9/30 notice: the problem in Calder's numbers, what changes, what it gets right and misses, challenges in business terms; no stack, no pipeline diagram, no schema. About 5 minutes. Lines in [brackets] are what to click or show. Lines marked (optional) can be cut.

## Before recording

- Same windows as the final video: Chrome as requester, Chrome incognito as reviewer, Firefox as approver, on https://calder.100-59-211-221.nip.io. Password: /home/hollmatt1/calder-demo-password.txt
- Slides: /home/hollmatt1/Projects/calder-review/docs/final-practice-slides.html, slides 1 to 7. Skip slide 8 (it lists code files).

## 1. Opening (0:00 to 0:20)

**[On screen: Slide 1 · start talking when you hit record]**

Hi, I'm Matt Holliday, and this is my managerial presentation of the vendor agreement review assistant I built for Calder.

I'll cover your problem, what changes for you, how well it works, and what's left.

## 2. Your problem (0:20 to 0:55)

**[On screen: Slide 2]**

You sign over 200 vendor agreements a year, and Legal sees about 40 of them.

Last spring that cost you twice. Three business units signed agreements with uncapped indemnification.

And one agreement renewed itself because nobody tracked a 90-day notice window. You caught it 11 days late.

You asked for a first pass that says which agreements need an attorney, and why.

And you warned that if it misses something real, people stop trusting it.

## 3. What changes for each of you (0:55 to 2:20)

**[On screen: Slide 3 for one sentence, then the live site]**

Here's the whole path. Someone submits an agreement, the system points at the clauses that matter, a reviewer checks each one, and an approver gives the outcome.

**[Chrome as requester · My submissions]**

For a regional manager, not much changes. They upload the agreement and check this one page to see where it stands.

**[Incognito as reviewer · work queue, then open Mossimo]**

For Legal, every agreement comes in already split into clauses, with ten kinds of provisions flagged.

Each flag shows the exact words, highlighted, so your reviewer doesn't have to reread the whole thing.

Your reviewer accepts, dismisses or escalates each one, and every one needs a written reason.

When they accept an auto-renewal, they enter the dates, and the Renewals page tracks the last day to give notice. That's the one you caught 11 days late.

**[Reviewer · Reports]**

For Procurement, Reports shows what's waiting at each stage, how long it's been waiting, and which provisions come up most often.

It never decides. A person makes every call, with their name and reason on it.

## 4. Two decisions (2:20 to 3:05)

**[On screen: Slide 4 · rows 1 and 4 only]**

Two of my decisions matter most to you.

**[Row 1 · Advise, don't block]**

First, it advises. It doesn't block anyone from signing, because software can't stop a manager from signing a PDF from their email.

So everyone can see the status, and the weekly digest lists anything still open past its needed-by date.

**[Row 4 · Show everything]**

Second, nothing is hidden. Findings the AI is less sure about are marked check carefully, but they stay on the list.

A hidden finding is exactly the silent miss you warned about.

## 5. How well it works (3:05 to 3:50)

**[On screen: Slide 5]**

Three provisions are reliable enough to act on: governing law, auto-renewal, and the notice period to stop a renewal.

The notice period is the clause behind your late renewal, and the system finds 88% of them.

Six more are useful as long as a reviewer checks them.

Uncapped liability isn't reliable. It finds about a quarter of those clauses, and three out of four of its flags are wrong.

So until it gets better, Legal should read the liability section of every agreement.

Use this to decide what to read first. Don't use it to decide an agreement is safe.

## 6. What's left, and two calls for you (3:50 to 4:20)

**[On screen: Slide 6]**

Two things are still open. Scanned documents can't be read yet, so they go to a person.

And I've only tested it in a simulated session, playing all three roles myself.

Two decisions are yours. One is whether review becomes required before signing.

The other is whether you'll take more wrong flags for your reviewers in exchange for fewer missed clauses.

## 7. In short (4:20 to 4:35)

**[On screen: Slide 7]**

So, to sum up. Legal sees about 40 of your 200 agreements today.

This reads every one, points at the exact words, and a person decides.

Thank you.

**[STOP RECORDING]**

---

## Notes

- Sources for the numbers: 200+, about 40, 3 and 11 days from the project brief. Governing law 90% found and 5% wrong, the text rule 60% wrong, and the notice period 88%: docs/evaluation-ai-2026-09-17.md and docs/playbook-selection.md. The 0.9 line, three in four and one in eleven: docs/threshold-note.md. The reliable, useful and not-reliable groups, uncapped liability 26% found and 75% wrong, and the reversed assignment clause: docs/verification.md. Advise, don't block: ambiguity log entry 1. The hosting move on 11/3: risk log entry 13.
- Citing AI help: this script was drafted by Claude Code from the project's logs, slides and the final video script, and is cited in binder section 14.
