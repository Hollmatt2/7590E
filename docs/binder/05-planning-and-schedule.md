# 5. Project Planning and Scheduling

The schedule below was reconstructed in November from git commits, dated documents and syllabus deadlines. I did not keep a plan or task board during the semester. Where a date is uncertain it is marked.

## 5a. Work breakdown structure (WBS)

Owner of every task: Matt Holliday (solo team). "Claude drafted" means Claude Code wrote the first version under my direction and I reviewed it.

1. **Project management**
   1.1 Read the brief; keep ambiguity log (18 entries). Claude drafted entries 9-18; Matt reviewed and confirmed them on 2026-12-07, and changed entries 11, 14, 16, 17 and 18.
   1.2 Change log, risk log, provenance log. Claude drafted; Matt confirms.
   1.3 Presentations: technical (17 Sep), managerial (7 Oct), final practice (18 Nov), final video
   1.4 Peer evaluations #1 (6 Oct) and #2 (8 Dec)
2. **Application build (manual identification first)**
   2.1 Data model, roles and permissions. Claude drafted.
   2.2 Intake and document upload. Claude drafted.
   2.3 Text extraction and clause splitting; ingestion trial on 30 CUAD PDFs (14 Sep). Claude drafted.
   2.4 Manual identification screen; flag generation. Claude drafted.
   2.5 Review queue, decisions with reasons, dispositions, history record. Claude drafted.
   2.6 Reports page. Claude drafted.
   2.7 Administrator screens: provisions, users, configuration. Claude drafted.
3. **AI and rules**
   3.1 Text rules for provisions. Claude drafted.
   3.2 AI identification step (Claude Haiku 4.5), failure handling. Claude drafted.
   3.3 Clause search, in-clause highlight tagging. Claude drafted.
4. **Verification (brief Section 6)**
   4.1 40-contract check set (6.1). Claude ran it; the label spot-check was done on 8 Dec with Claude Code.
   4.2 Per-category evaluation of rules and AI (6.2). Claude ran and tabulated; Matt decided.
   4.3 Ten modified agreements (6.3). Claude drafted the files and ran them.
   4.4 Threshold note (6.4). Claude drafted; Matt decided the threshold.
5. **Deployment**
   5.1 Railway deployment (15 Sep), settings incident fixed
   5.2 Move to AWS Lightsail with Docker and HTTPS (3 Nov)
6. **Handoff documents**: README, runbook, known issues, playbook maintenance. Claude drafted.
7. **Usability sessions** (planned, not run)
8. **Binder and final video** (planned)

## 5b. Gantt chart

```mermaid
gantt
    title Calder Review - actual and planned work
    dateFormat YYYY-MM-DD
    axisFormat %m/%d
    section Course
    Solo team, brief and ambiguity log        :done, c1, 2026-08-27, 2026-09-09
    Change Notice 1                           :milestone, done, cn1, 2026-09-09, 0d
    Technical presentation                    :milestone, done, tp, 2026-09-17, 0d
    section Build
    App with manual identification            :done, b1, 2026-09-12, 2026-09-14
    PDF ingestion trial                       :done, b2, 2026-09-14, 1d
    Repo created and Railway deploy           :done, b3, 2026-09-15, 1d
    AI step, Haiku 4.5                        :done, b4, 2026-09-15, 1d
    Study guides                              :done, b5, 2026-09-16, 1d
    section Verification
    Evaluation, threshold, modified check     :done, v1, 2026-09-17, 1d
    Playbook scope, tagging, admin settings   :done, v2, 2026-09-17, 1d
    section Deployment and docs
    Move Railway to Lightsail                 :milestone, done, d1, 2026-11-03, 0d
    Lightsail deploy files, slides, script    :done, d2, 2026-11-18, 1d
    Final practice presentation               :milestone, done, fp, 2026-11-18, 0d
    section Remaining (planned)
    Managerial presentation video             :active, r1, 2026-11-23, 2026-11-27
    Usability sessions and changes            :active, r2, 2026-11-23, 2026-12-04
    Binder                                    :active, r3, 2026-11-23, 2026-12-07
    Final video                               :active, r4, 2026-12-01, 2026-12-07
    Peer evaluation 2 and submission          :milestone, r5, 2026-12-08, 0d
```

Notes on dates:
- 27 Aug: solo-team date from the risk log. The start date of the work and the brief freeze date were not recorded.
- 12-14 Sep: from the commit message "Import the project as built so far (Sept 12-14)". Work began before 12 Sep; the repository was created on 12 Sep and the earlier work was imported into it.
- 17 Sep: technical presentation. The class presented on 16 Sep; I had a Wednesday conflict, and Dr. Srinivasan agreed by email on 14 Sep that I could present Thursday 17 Sep at 6 pm on the same Zoom link.
- Git shows no commits between 17 Sep and 18 Nov. In that period the hosting service failed (the Railway project was gone on 25 Oct) and I moved the app to Lightsail on 3 Nov; the 7 Oct managerial video was not recorded.
- 3 Nov: Railway to Lightsail move. The deployment files were committed on 18 Nov.
- Remaining bars are plans, not records. The final video had not been recorded as of 7 Dec.
- Fixed dates: peer evaluation #1 due 6 Oct; peer evaluation #2 and the binder and final video due 8 Dec (binder by 10 pm). The syllabus has no class on the Thanksgiving week of 23 Nov.

## 5c. Task board
I did not keep a task board during the semester. The board below shows the work as it stood on 8 Dec, the day of
submission, and the table under it is the same list with dates.

![Task board on 8 Dec 2026](screenshots/task-board-2026-12-08.png)

| Task | Status |
|---|---|
| Run usability sessions with people outside the team (plan in `docs/usability-sessions.md`); record what I observed and changed | Simulated session on 2026-12-06 recorded; no outside participants (risk 12) |
| Record the managerial presentation video (script in `docs/managerial-presentation-script.md`) and upload to the eLC dropbox | In progress: script and prompter rewritten 2026-12-08 |
| Spot-check labels against the CUAD Labeling Handbook (brief 6.1) | Done 2026-12-08 |
| Check ambiguity log entries 9-18 and risk log ratings | Done 2026-12-07 |
| Update the deployment runbook, which still describes Railway | Note added 2026-11-23 pointing to `deploy/lightsail/README.md`; full rewrite not done |
| Write the binder (sections 1-14 of the syllabus outline) | In progress |
| Record the final presentation video | In progress: script and prompter ready 2026-12-08 |
| Reading trial on all 510 CUAD PDFs; tests for locked and scanned PDFs | Done 2026-12-08 |
| Peer evaluation #2 | Solo project: no teammates to evaluate |
| Submit the zip on eLC | Due 2026-12-08 |

No sprint planning or burndown chart: there were no sprints.
