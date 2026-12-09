# Sitrep (due 10/28, recorded 12/8): video script

For the eLC dropbox "Sitrep 10_28_2026", which still accepts uploads. About 4.5 minutes, webcam only, one take. It follows the SITREP template the syllabus links (The Persimmon Group): situation to date, actions to date, actions to be completed, issues, and decisions requested. Lines in [brackets] are what to do.

## Before recording

- Zoom: start a meeting by yourself, camera on, click Record. Save the file outside dist/ (for example /home/hollmatt1/Videos/), because every .mp4 in dist/ goes into the final zip.

## 1. Header (0:00 to 0:20)

**[On screen: Webcam only · start talking when you hit record]**

Hi, this is Matt Holliday with my situation report for the Calder vendor agreement review project.

This is the sitrep that was due October 28th. I'm giving it late, so it covers where things stand now.

## 2. 1. Situation to date (0:20 to 1:15)

**[On screen: Webcam]**

First, the situation.

I started in late August, working solo. Calder signs over 200 vendor agreements a year, and Legal only sees about 40 of them.

The job was a first-pass review assistant that points Legal at the clauses that matter.

The system is built, tested and live, and the final video and binder are done.

Two things went wrong along the way.

I missed the managerial presentation on October 7th. You asked me to record it, and I'm uploading it with this one.

And on October 25th my project on Railway, the hosting service I started on, was gone. The site was down until November 3rd, when I moved it to my own server on AWS Lightsail.

## 3. 2. Actions to date (1:15 to 3:05)

**[On screen: Webcam]**

Here's what's done.

The whole workflow works. A requester submits an agreement, the system splits it into clauses, and text rules and the AI flag ten kinds of provisions.

A reviewer decides on every finding with a reason, an approver gives the outcome, and everything goes into the history and the reports.

I measured it on 40 contracts that lawyers already labeled, with two numbers for each provision, and on ten agreements I changed on purpose.

After the technical presentation you asked for three things: test a lot more PDFs, make the manual path work on the parsed clauses, and let people mark up the text directly. All three are done.

The reader opened all 510 contracts in the dataset, and today I spot-checked the dataset's labels against the handbook.

There are 129 automated tests, and they all pass. One of them showed that locked PDFs were being called damaged, and that fix is on the live site.

On December 8th I added three things on the database side.

Each finding now lists the most similar clauses from the 510 contracts, with the lawyers' labels.

The renewal deadlines can go straight into Outlook as a calendar.

And there's a question box. Claude writes one SQL query over the reporting views, and it got all 11 test questions with a known answer right.

On December 6th I ran a simulated usability session, playing all three roles. It found two bugs, and both are fixed.

## 4. 3. Actions to be completed (3:05 to 3:20)

**[On screen: Webcam]**

What's left is small.

Upload the managerial recording.

And fix the revision compare, which shows renumbered clauses as changed even when the words are the same.

## 5. 4. Issues (3:20 to 4:30)

**[On screen: Webcam]**

Now the issues.

The biggest one is uncapped liability, which is Calder's first problem. The system only finds about one in four of those clauses.

Until that gets better, Legal has to read the liability section of every agreement.

Part of the reason showed up in the spot-check. Most of the uncapped liability labels I checked are the same words as a liability cap, with exceptions written into it.

Second, I didn't get usability sessions with people outside the project. The simulated one found bugs, but it can't show how a new user reads the screens.

Third, scanned PDFs can't be read yet, because there's no text recognition. They go to a person instead.

And the live site is on my own server. Calder would run the same setup in its own account.

On the good side, governing law, auto-renewal and the renewal notice period are reliable enough to act on.

## 6. 5. Decisions requested (4:30 to 4:45)

**[On screen: Webcam]**

Two decisions belong to Calder.

First, whether review becomes required before anyone signs.

Second, whether they'll take more wrong flags in exchange for fewer missed clauses.

That's my report. Thank you.

**[STOP RECORDING]**

---

## Notes

- Sources: the brief (200+ agreements, about 40 seen by Legal); change log entry 4 (the three requests after the technical presentation); risk log entries 12 and 13 (usability sessions, the Railway outage and the move on 11/3); docs/verification.md (uncapped liability 26%, the 6.1 notes); docs/ingestion-trial-2026-12-08.md (510 PDFs); docs/usability-sessions.md (the 12/6 simulated session).
- Citing AI help: this script was drafted by Claude Code (binder section 14, C5).
