# AI citations (binder appendix B)
The syllabus asks for the prompt and response when AI-generated writing is used. These are copied word for word from the saved Claude Code session transcripts. Claude drafted the binder sections and the logs; the decisions in the ambiguity log, risk log and threshold note are mine, and the 2026-12-07 prompts below are where I made them.
**Not included:** the 2026-09-17 session where the playbook was chosen (docs/playbook-selection.md). Its transcript is no longer stored, so I cannot quote it. The decision and reasoning are in that file.

## C1. 2026-11-18: "get the capstone ready for tonight"
- Tool and model: Claude Code, claude-opus-5-5
- Used for: getting the capstone ready for the 11/18 practice session

**Prompt**

> get the capstone ready for tonight

**Response** (every message the assistant wrote in reply, in order)

> I'll read the outline and the slides from your last presentation, then check that the live site works for the demo.

> Live site is up and the AI key works. Next I'm checking that the background worker that reads uploads is running, then setting up the demo data for tonight.

> The demo pages all load for each role. Now checking where the "highlight text and tag it" manual step lives, since the identification screen redirected.

> Site is ready for tonight. Now I'm checking the numbers in your outline against the evaluation files before they go on slides.

> Now the slides and tonight's demo script.

> Slides and demo script are written and the site is staged. Last step: recording the new files in your provenance log, as the course requires.

> The capstone is ready for tonight's 7:00 practice. I tested the live site end to end, set it up for the demo, and wrote slides and a step-by-step demo script.
> 
> **Checked on the live server (https://calder.100-59-211-221.nip.io):**
> - The site is up.
> - The AI key on the server works.
> - The background program that reads uploaded contracts is running.
> - Every page in the demo loads for the right role, including the approver's "Cleared with conditions" option.
> - The demo password in your file matches the server.
> 
> **Demo setup on the live site:**
> 
> | Agreement | State now | Use tonight |
> |---|---|---|
> | Sphere 3D | Escalated | The approver clears it live |
> | Mossimo | In review, 9 findings | Backup if your live upload is slow |
> | Hubei Minkang | In review | Second backup |
> | Opera Ltd | Cleared | Gives History and Reports something to show |
> | Opera Ltd (CUAD sample, AI switched off) | Waiting for identification | For the highlight-and-tag step |
> 
> The Opera "AI switched off" copy is new. The highlight-and-tag screen only appears for an agreement nobody has identified yet, and all four samples already had AI findings. I added a copy of Opera and had it read with the AI key removed, so the AI-off path is real. The decisions I entered on Sphere 3D and Opera are reviewer decisions, and each reason starts with "Demo:".
> 
> **Files:**
> - **Slides (7):** /home/hollmatt1/Projects/calder-review/docs/final-practice-slides.html. Open it in Chrome, press F for full screen, and use the arrow keys. Each number on the slides is checked against your evaluation files, and the file is named on the slide.
> - **Demo script:** /home/hollmatt1/calder-demo-script-1118.md. It covers setup before class, what to click and say at each step, and what to do if something breaks.
> - **Outline:** /home/hollmatt1/Projects/calder-review/docs/final-practice-outline.md. I filled in the two blanks:
>   - Scanned PDFs are marked "Could not read the document," and there's no text recognition (OCR) yet.
>   - The usability sessions haven't been run, and the outline gives a plan for them.
> 
> **Two things only you can do:**
> 1. Decide what dates you'll say for the usability sessions. The outline has a "[Confirm the dates]" note where they go.
> 2. Do one timed run-through this afternoon. The slides and demo are built to fit 15 minutes, but I can't time your talking.
> 
> I also added the slides and outline to your provenance log. Nothing is committed yet: the new files, deploy/ and the managerial script are all uncommitted. Should I commit and push them to GitHub?

## C2. 2026-11-23: "do as much as you can"
- Tool and model: Claude Code, claude-opus-5-5
- Used for: drafting the binder, logs and scripts

**Prompt**

> do as much as you can

**Response** (every message the assistant wrote in reply, in order)

> eLC is back. Pulling the 7450 and capstone data.

> Here's where things stand. eLC is back and I've pulled all the 7450 data. Next I'll write your 7450 to-do list and start drafting the capstone binder.

> I've updated the risk log and removed the outdated Railway references from the current docs. Now fixing one date in the managerial script, then writing your 7450 make-up plan.

> The 7450 make-up plan is written, and a reply to Piercy is waiting in your Drafts. The first part of the binder is drafted; the other two parts are still being written in the background. I'll assemble and commit everything once they finish.
> 
> **Today is the last day to submit Week 14 work at full credit.** That's the Module 14 quiz, the Week 14 discussion and the Build a Skill assignment, about 3 hours in total. Those are graded work, so you have to do them yourself.

> Two of the three binder parts are done. I'm waiting on the third (handoff plan, user manuals, appendices) before assembling and committing.

## C3. 2026-12-07: "lets get started on my final for shrini"

- Tool and model: Claude Code, Claude Sonnet 5.5
- Used for: finishing the binder and logs; changes to the app (entries 11, 14, 16, 17, 18) and their documentation

**Prompt**

> lets get started on my final for shrini

**Response**

> Shrini's final for 7590E is the video plus the binder zip. The dropbox (4539981) closes tomorrow, Tue 12/8, at 11:59 pm ET. The instructions ask for everything as one zip, and the binder itself is due by 10 pm.
>
> (It went on to list the repo state, the open [CONFIRM] items and a suggested order: answer the [CONFIRM] items, record the video, rebuild and upload the zip.)

My decisions in that session, in my own words, as I typed them:

- "44 dollars work did start before thnen why is he asking i finished earlierthan then hav ent recorded it yet nope. no lets do it now"
- "yes 10, explain 11 ore, yes 12 yes 13 14 should attatch to the OG in some way. yes 15"
- "we need a better role based solution so it doesnt error, people will take the error as maybe they do have aCCESS. YES to build it"
- "yes to requers and admin. but admin should need to have an inital and reason and it should be heavily disencouraged."
- "i mean when someone removes an auto fidning they should have to give a reason and it should still be included in a seperate section for audit"
- "for 12 we will not add your first pooint everything else is good except 13. I do have snapshots."

What I changed afterward: each decision above changed the app, the logs and the binder as described in `docs/change-log.md` rows 6 to 9 and the ambiguity log entries 11, 14, 16, 17 and 18. The full transcript of this session is saved by Claude Code (session 168a5ba6-ed40-4d53-85f4-7781d3ef3b68).

## C4. 2026-12-08: "get me a script for thsi 15 minute presentation"

- Tool and model: Claude Code, Claude Opus 5.5
- Used for: the final video script (`docs/final-video-script.md`), the same lines as a self-scrolling prompter page (`docs/final-video-prompter.html`), and updates to slides 1, 5 and 6 of `docs/final-practice-slides.html`

**Prompts**

> get me a script for thsi 15 minute presentation. also quiz me on how this works

> this script is abd, firstly make an artifcat simialar to what you did for my other final. secondly use the non AI writing tool and make it sound more like me

**Response**

> (After the first prompt Claude lengthened the existing script to about 15 minutes. After the second it rewrote the script as short spoken lines, modeled on the transcripts of my own recorded presentation for another course, ran it through a skill that removes AI writing patterns, and put it in a self-scrolling prompter with click cues and optional lines. The figures come from the threshold note, the evaluation files, the ambiguity log and `docs/playbook-selection.md`. It corrected "the AI did better on 8 of the 10". A first correction, "seven of the nine", was also wrong, because only eight provisions have a text rule (`core/rules.py`); the final wording is six of those eight, matching `docs/playbook-selection.md`. It also corrected the number of database tables to ten.)

## C5. 2026-12-08: "do everything you need to make it a 100"

- Tool and model: Claude Code, Claude Opus 5.5
- Used for: a check of the binder and presentations against the brief, Change Notice 1, the syllabus, the eLC
  presentation rubric and the recorded sessions; the reading trial on all 510 CUAD PDFs
  (`docs/ingestion-trial-2026-12-08.md`, `tools/ingestion_trial.py`); the label spot-check notes in
  `docs/verification.md` 6.1; two reading tests and the fix for password-protected PDFs being reported as
  damaged (`core/reading.py`, `core/tests.py`); the managerial presentation script and prompter
  (`docs/managerial-presentation-script.md`, `docs/managerial-presentation-prompter.html`); the late 10/28 sitrep script
  (`docs/sitrep-2026-10-28-script.md`); three database features added on 8 Dec (the clause library, the renewal
  calendar feed and the question box: `core/clause_library.py`, `core/calendar_feed.py`, `core/questions.py`,
  migrations 0017 to 0019 and their tests), their deployment, and the question box accuracy check
  (`docs/question-box-check-2026-12-08.md`); checking the question box against the brief's chat exclusion; edits to the final
  video script and slides; the task board image in section 5c; and corrections in sections 1, 2, 5, 8, 9 and 12
  (the uncapped-liability rate, the miss rate, the test count, hosting).

**Prompts**

> after you finish with this, go pull every single wor shrini typed said or implied and use it to grade my project. how do I wow him

> do everything you need to make it a 100

> what steps on what page? yes make script changes, elc is signed in. I'll recor dboth and send them over. i have no peers so i'll get full points

> yes please (to: "I can write a 5-minute sitrep for you to record in one take")

> 1 and 2 are cool lets do them (to a list of SQL features; 1 was the clause library, 2 the renewal calendar)

> could we do natural language to SQL option?

> why did shrini say we cant do a chat box

> is ther eason we cant do chat bot becxause these are legal contracts and they dont want it sent over to antrhopic

> why does it probihit it then

> you can deploy all

> yes please (to: running the question box check on the server against a throwaway copy of the database)

**Response**

> (Claude compared the binder with everything the instructor wrote or said about the project and listed what was missing. It then ran the reading trial and the label checks, wrote the notes and documents named above, rewrote the managerial script in my voice from the final video script, added the tests and the fix, and rebuilt the submission zip. For the database features it wrote the code, tests and
> documents, and it checked the question box against the brief: the brief rules out a chat over the contract and any
> output that cannot be traced to source text, so the box answers only from reporting views without contract text
> and shows the SQL beside the rows.)
