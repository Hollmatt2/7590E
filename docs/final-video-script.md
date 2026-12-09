# Final presentation video: script

For the eLC dropbox "Final Presentation Video and Binder" (due Tue 12/8; everything goes in one zip). About 17 minutes. Lines in [brackets] are what to click or show. Lines marked (optional) can be cut if a run goes long. Say it in your own words; the lines are a guide.

## Before recording

- Open the live site in three windows: Chrome as requester, Chrome incognito as reviewer, Firefox as approver. Site: https://calder.100-59-211-221.nip.io. Usernames: requester, reviewer, approver. Password: /home/hollmatt1/calder-demo-password.txt
- Open the slides in a fourth window: /home/hollmatt1/Projects/calder-review/docs/final-practice-slides.html (F for full screen, arrow keys to move).
- Word file to upload as the revision: /home/hollmatt1/Documents/calder-demo/opera-service-agreement-revised.docx
- Already on the live site: Mossimo waiting in review (it has an auto-renewal finding), Opera Ltd (AI switched off) waiting for identification, and Sphere 3D escalated, waiting for the approver.
- To put the site back the way it was between takes, ask Claude to reset it (it restores the backup taken right after the 8 December deploy).

## 1. Intro and the problem (0:00 to 1:10)

**[On screen: Slide 1, then Slide 2 · start talking when you hit record]**

Hi, my name is Matt Holliday, and this is my Vendor Agreement Review Assistant for Calder Industrial Supply.

I did this project solo.

I'll go over Calder's problem, show the whole system working, then my decisions, how well it works, and what's left.

Calder signs over 200 vendor agreements a year, and Legal only sees about 40 of them.

**[Slide 2]**

Last spring that cost them twice. Three business units signed agreements with uncapped indemnification.

And one agreement renewed itself because nobody tracked a 90-day notice window. They caught it 11 days late.

They asked for a first pass that tells them which agreements need an attorney, and why.

Their big warning was that if it misses something real, people stop trusting it.

The brief also set some limits. The AI only says whether a provision is there, and quotes the words.

It doesn't pull out dates or dollar amounts, and there's no chat window.

And it all has to work with the AI turned off.

## 2. What it does (1:10 to 1:40)

**[On screen: Slide 3]**

A requester submits an agreement, and the system reads it and splits it into clauses.

Text rules and the AI look for ten kinds of provisions.

A reviewer decides on every finding, and an approver steps in if something gets escalated.

Everything goes into the history, and the reports show where things stand.

**[Switch to Chrome, logged in as the requester]**

## 3. Requester submits (1:40 to 3:05)

**[On screen: Chrome as requester · revised Opera Word file ready]**

This is the requester view.

I fill in the vendor, the type, the business unit and when I need it by.

It takes PDFs, Word files and plain text.

**[Vendor: pick Opera Ltd (CUAD sample) · type Professional services · business unit Corporate office · any future needed-by date · the revised Opera .docx · Revised version of → Opera Ltd (CUAD sample) (Professional services) · Submit]**

This one is a new draft of an agreement I already sent.

So I pick the original under Revised version of.

That attaches it to the original, so the reviewer can see both.

**[My submissions]**

It shows up here under My submissions. The requester only sees the status. They never see the findings.

(optional) Only requesters can submit. If a reviewer opens this page, it sends them back with a plain message.

(optional) I didn't want an error there, because people who see an error think they might have access.

(optional) An admin can submit for someone, but they have to give their initials and a reason, and it's heavily discouraged.

## 4. Reviewer: queue and review page (3:05 to 5:25)

**[On screen: Incognito window as reviewer · work queue, then Mossimo]**

If we go over to the reviewer, this is the work queue. It shows everything that's waiting.

The order is on purpose. Anything escalated comes first, then high severity, then agreements with no findings.

No findings doesn't mean safe, because this system misses most uncapped liability.

**[Open Mossimo]**

On the review page, each finding shows the provision, how serious it is, and the exact words, highlighted.

If the AI is less sure about one, it's marked check carefully and put at the bottom.

**[Open Similar clauses under the auto-renewal finding]**

Under each finding there's a list of similar clauses from the 510 real contracts in CUAD.

It shows the five closest ones and how the lawyers labeled each of them, so the reviewer can compare the wording.

(optional) For auto-renewal, about two out of three of them have the same label. For uncapped liability it's about 40%, and the page warns about that.

(optional) Postgres finds them with a trigram index, in about a tenth of a second.

(optional) Under each finding it also says how that type did in my testing.

(optional) Uncapped liability was only found about a quarter of the time.

**[Accept the auto-renewal finding → type the contract end date and the notice days]**

I'll accept this auto-renewal finding.

When you accept one, you have to type the contract end date and the notice days.

**[Dismiss one with a reason → escalate one]**

I'll dismiss this one with a reason, and escalate this one.

Every finding needs a decision and a reason before the agreement can move on.

## 5. The manual path (5:25 to 6:25)

**[On screen: Reviewer · Opera Ltd (AI switched off) · identify page]**

The brief asks what happens when the AI service goes down. This is what happens.

If the AI is down or switched off, the agreement waits here for a person to mark the provisions.

This copy of Opera came in with the AI switched off.

I highlight words in a clause and tag which provision they show.

**[Highlight words → pick the provision → save]**

You suggested marking up the text directly at the technical presentation, and I built it that night.

If someone removes a finding here, they have to give a reason.

The finding stays on record in a Removed before review section, with who, when and why.

That way it's still there for an audit.

## 6. Reliability page (6:25 to 6:55)

**[On screen: Reviewer · Reliability (in the menu)]**

The Reliability page has all ten provisions in one table.

It puts my test numbers next to what reviewers have actually dismissed on the site.

I use that to see if real use matches the test.

The sample is still small, and the page says so. It also lists what the system can't do.

## 7. Renewals, revisions and vendors (6:55 to 7:50)

**[On screen: Reviewer · Renewals, then the revised Opera, then Vendors]**

This is the Renewals page. The finding I just accepted is here, with the last day to give notice.

That's the 11-days-late problem from last spring.

**[Scroll down to Put these dates in Outlook]**

Down here you can put these dates in Outlook.

You subscribe to this address once, and new deadlines show up on your calendar by themselves within a few hours.

(optional) Anyone with the address can see vendor names and dates, so Make a new address turns the old one off.

**[Open the revised Opera → See what changed]**

(optional) When a revised agreement comes in, See what changed shows the clauses that were added, removed or reworded.

(optional) So the reviewer only has to read the differences.

(optional) Requesters can only pick a vendor from the vendor list, which an admin keeps up.

(optional) So each vendor has one history page.

## 8. Ask the data (7:50 to 8:40)

**[On screen: Reviewer · Ask the data]**

This is Ask the data. You can type a question about the reviews in plain English.

**[Type: Which vendors have at least one escalated finding? → Ask]**

Claude writes one SQL query, and the page shows the query next to the table it got back.

(optional) Mossimo is there because I escalated one of its findings a few minutes ago.

It's one question and one query, with no back and forth, so it isn't a chat window.

It can only read six reporting views, so it never sees contract text or what reviewers wrote.

And the query runs as a database user that can only read, so it can't change anything.

I tested it on 15 questions. It got all 11 with a known answer right, and it turned down the 4 it shouldn't answer.

(optional) Each question takes about 2 seconds and costs less than a cent.

(optional) Every question and its SQL are saved, and nobody can edit that record.

(optional) The decisions table can't be edited either. The database itself refuses changes and deletes, even from an admin.

(optional) The six fixed questions below it still work with the AI off.

## 9. Approver, history and reports (8:40 to 9:45)

**[On screen: Firefox as approver · Sphere 3D, then History, then Reports]**

Now over to the approver. Sphere 3D has an escalated finding, so only the approver can finish it.

**[Outcome → Cleared with conditions → write the conditions]**

I'll clear it with conditions, and it makes me write out what the conditions are.

**[History tab]**

The History tab keeps the full record: who did what, when and why.

**[Reports]**

Reports shows what's waiting at each stage, how long reviews take, and which provisions come up the most.

The system only points at clauses. A person makes every decision.

## 10. My decisions (9:45 to 12:55)

**[On screen: Slide 4 · one row at a time]**

After the technical presentation, you told me I needed to make more decisions.

So here are the five that shaped the system. They're all in my ambiguity log or change log.

**[Row 1 · Advise, don't block]**

First, the system advises. It doesn't block anyone from signing.

It can't stop a manager from signing a PDF that came in their email.

So saying it blocks would be false.

The status is visible to everyone instead, and the digest lists anything still open past its needed-by date.

I could have made it block, or advise now and block later once there's a purchasing system to connect to.

**[Row 2 · Ten provisions]**

Second, I picked ten provisions instead of twelve.

Each one had to tie to a problem Calder told us about, and have enough examples to test.

I dropped exclusivity. Calder never brought it up, and the AI got almost half its flags wrong.

I dropped warranty duration because it's the rarest one, and it tested the worst.

(optional) Four are high severity: uncapped liability, cap on liability, auto-renewal and notice period.

**[Row 3 · Rules or AI, by testing]**

Third, I picked rules or AI for each provision by testing both on the same 40 contracts.

Eight of the ten have a text rule I could compare against, and the AI did better on six.

Governing law is the clearest. The AI found 90%, and only 5% of its flags were wrong.

The text rule got 60% of its flags wrong.

Insurance stays on a text rule because the rule finds more of them.

Audit rights was a tie, and the rule is free to run.

So it stays on a rule too.

(optional) The two liability provisions have no text rule at all, so they're on the AI.

(optional) The whole AI test run on the 40 contracts cost about 88 cents.

**[Row 4 · Show everything]**

Fourth, it shows every finding, and anything under 0.9 confidence gets marked check carefully.

Under 0.9, about three out of four flags were wrong. Above it, about one in eleven.

I didn't hide those, because a hidden finding is a miss.

And Calder said misses are what make people stop trusting it.

**[Row 5 · Works with the AI off]**

Fifth, everything works with the AI off.

(optional) If the AI is down or Calder turns it off, the manual path still covers every step.

Change Notice 1 said to build the manual screen first and keep it, and that's what I did.

(optional) One more, on hosting. The app was on Railway until late October, when the project and its data were lost.

(optional) On November 3rd I moved it to my own AWS Lightsail server, running in Docker with HTTPS.

(optional) The trade-off is that I run the server myself now, and that's in the risk log.

## 11. How well it works (12:55 to 15:05)

**[On screen: Slide 5]**

That's what I decided. Here's how well it works.

First, reading the files. After the technical presentation you asked me to test a lot more PDF formats.

So I ran the reader on all 510 contracts in CUAD. They're SEC filings from 1994 to 2020.

It read every one of them, at a median of 40 clauses each.

Then finding the provisions. For that I took 40 of those contracts.

Lawyers already marked which clauses in them have which provision.

For each provision, I checked how many of the marked clauses it found.

And how many of its flags were wrong.

It's reliable on governing law, auto-renewal and the notice period.

It finds the notice period 88% of the time, and that's the clause behind the missed renewal.

On the other six, like assignment and cap on liability, it's useful as long as a reviewer checks it.

It's not reliable on uncapped liability.

It finds about a quarter, and three out of four of its flags are wrong.

That's Calder's number one problem, so I kept it in and marked it instead of dropping it.

Until it gets better, Legal should read every liability section.

(optional) Trusting only the high-confidence findings would cut 54 wrong flags, but lose 17 real clauses.

(optional) So the line marks findings and never hides them.

CUAD is public, so the model may have seen those contracts before.

So I also tested ten Bonterms and Common Paper agreements that I changed on purpose.

(optional) It found the assignment, governing law and renewal clauses every time, but only 1 of the 4 uncapped liability clauses.

When I flipped an assignment clause to favor the vendor, it still flagged it.

But it couldn't tell it had been flipped.

That's why every flag shows the exact words, so the reviewer reads them.

What I'd tell Calder's lawyers is to use this to decide what to read first.

Don't use it to decide an agreement is safe.

## 12. One file (optional) (15:05 to 16:05)

**[On screen: Editor or GitHub · core/ai_identify.py, then find_with_ai (line 145)]**

(optional) One file, since you said you might ask us to explain one. This is ai_identify.py.

(optional) It sends all the clauses to Claude Haiku in one request, and the answer has to come back in a fixed format.

(optional) For each finding that's the provision, the clause number, the exact quote, a confidence and a reason.

**[Scroll to find_with_ai (line 145)]**

(optional) Then this function checks every quote against the agreement.

(optional) If the quote is in the clause the AI named, it's kept.

(optional) If it's in a different clause, the finding moves to that clause.

(optional) If the words aren't anywhere in the agreement, the finding is dropped and logged.

(optional) And if the AI can't be reached at all, nothing comes from it, and the agreement goes to the manual path you just saw.

## 13. What's left, and wrap-up (16:05 to 17:05)

**[On screen: Slide 6, then Slide 7]**

There are a few things I didn't get to.

For usability, I ran a simulated session on December 6th, playing all three roles.

It found two bugs, and both are fixed.

I didn't get sessions with people outside the project, and that's in the risk log.

Scanned PDFs have no text, so they go to their own queue for a person. There's no OCR yet.

Uncapped liability is the biggest gap for Calder, and that's where I'd put my next effort.

Two calls are Calder's to make. One is whether review is required before signing.

The other is whether they'd take more wrong flags to get fewer misses.

**[Slide 7]**

So that's my project. Legal gets a first pass on every vendor agreement, with the exact words behind every flag.

It's reliable on governing law, auto-renewal and the notice period, and it says plainly that uncapped liability isn't there yet.

And a person still makes every call, with their name and reason on the record.

Thank you so much.

**[STOP RECORDING]**

---

## If he asks you to explain a file

- `core/models.py`: the ten database tables, like agreement, clause, flag and decision.
- `core/reading.py`: pulls the text out of a PDF, Word or text file and splits it into clauses. If there's almost no text, it marks the agreement "Could not read document".
- `core/auto_identify.py`: runs the text rules and the AI after reading. If every method ran, the agreement goes to review. If not, it waits on the manual screen.
- `core/ai_identify.py`: sends the clauses to Claude Haiku, gets back the provision, the quote and a confidence, and drops any quote that isn't word for word in the agreement.
- `core/rules.py`: the text rules for insurance and audit rights.
- `core/review.py`: the rules for decisions, like every finding needing a decision and a reason before the outcome.
- `core/questions.py`: the Ask the data box. Claude writes one SQL query over the six reporting views; the query is checked to be a single SELECT and runs read-only, as a database role that can only read those views, with a 5-second limit.
- `core/clause_library.py`: finds the five closest clauses in the 510 CUAD contracts for each finding, using the Postgres trigram index.
