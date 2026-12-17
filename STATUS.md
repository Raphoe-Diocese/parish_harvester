# Parish Press: status checkpoint

One page only. Edit it in place at the end of every run and never append a log. History is in `notes/archive/`.

**Updated 17/12/2026** · Frank authorised this implementation on main. Friday review starts at docs/WEBSITE_OCR_BACKLOG.md and #779. Check the latest Pages run before treating changes as live.

## Rules in force (Frank, 14/12/2026)

- One writer: Claude as overseer. ChatGPT and other AIs review only and do not push. On 15/12 two overseer sessions (the live conversation and the scheduled run) worked at once. Before starting, check the open `api/**` runs and PRs, and don't take work another session is doing.
- **Plan first since 15/12 evening (Frank):** use in-session helpers on Frank's Claude plan and SAVE the remaining API credit (about $8.60 left; keep $5 for weekend checks). Cheapest model that does the job: Haiku checks, Sonnet code and reviews, Opus only for gate, harvest or deploy reviews.
- Every change goes on its own branch and PR, with tests passing and the live-site scoreboard taken before and after. If any number drops, it needs a reason Frank has agreed or it doesn't merge.
- **Referees (AGENTS.md):** tests, independent review, scoreboard compare, live check, reader reports. A change is "done" only when all five have passed, with evidence.
- Frank says yes before anything changes the live site or the Sunday harvest (15/12: "merge and deploy whatever is logical" once the referees pass). Scheduled-task changes need his explicit yes.
- Every request Frank makes goes in the table at the top of GAMEPLAN.md the same day and stays until done.
- No emails, parish outreach, radio invitations or public reports. Show dates as DD/MM/YYYY. Feature freeze until three clean Sundays, except reader reports.

## Live-site baseline and Friday checks

17/12 before #779: 392 weekly entries, 389 text matches, 367 paragraph links. Check the three Derry copies of the Killygordon walk now grouped with venue and times, Killaraght grouping, Midleton concert, Galway Cathedral and Killeshin fair after build. Christmas 101/204 rows with a paragraph link, 93 citing 06/12 or earlier. Audit newer times before radio use. 77 distinct community phone/email links across 50 parish sections absent from our wider lists. No first-seen comparison yet.
22:49: #772 parish-only email (parish sign-ups get only their parish's newsletter, once a week, when it is available) and #773 diocese pages: this week's list at the top, 'No newsletter this week' at the bottom, greyed A-Z, other newsletters on holding pages (Opus review x2; scoreboard 2154 -> 2300 identical; live-checked on Raphoe and Annagry). Apps Script Readers.gs pasted from e57e3d0 and web app Version 8 deployed 22:44; setupReaders ran (headers J-M present); 4 reminders went at 22:51.
Merged, live at Sunday's harvest: #762 Ossory recipes (Ballyhale, Thomastown, Mooncoin), #767 Sruleen and Rathfarnham (Rathfarnham's pattern is Advent-only: widen before 27/12).

## Waiting for Frank

1. Yes for the weekend watcher (build after 20/12, log-only on 27/12) and Merrion Road as a print-to-PDF recipe.
2. Reader changes authorised by Frank on 16/12. PR #775 merged 03e76fcf, published by Pages 49904242730 on retry. Friday 18/12 review starts at docs/WEBSITE_OCR_BACKLOG.md. Carrick follow-up on 17/12 covers the three different source notices. The 15/12 counts above predate these changes.

## Open work, in order

1. **The one gate before 20/12 14:00** (`api/gate`): three proofs, at harvest and deploy time. Opus review found B1 Donore Avenue held wrongly, B2 a gate error stops the deploy, S1 no circuit breaker, S2 old undated files pass. Step 4 fixes these, then an Opus re-review, a PR and Frank's yes. It supersedes #746.
2. **Christmas keep is per-parish flags only.** The 15/12 review of #743 found two gaps:
   - 12 parishes' published 06/12 times are hidden because their row is older-issue or failed: carrigtwohill, boherbue, fernsparish, derriaghycatholicparish, stpatricksbelfast, brayholyredeemer, mourneroad, sandyford, kilnadeema, cloughjordan, clonegal, and charlestown (ok but missing).
   - An older checked entry still beats a newer newsletter's own times (48 parishes after the 13/12 PR).
   Fix both once, in the gate's Christmas step: keep times for older-issue and failed rows too, not only held ones. Don't add more flags. Castleconnell's entry is incomplete.
3. **Engine:** on a same-week re-run the current file drops out of the pool, and an undated file with a new URL counts as this Sunday's (`replay.py` 2912-2924, about line 3500). That caused the 14/12 Ossory picks. Fix before 03/01/2027: count undated files only when no dated file matches.
4. **Guarded pickup #779.** Verify first successful addition against the original book, OCR and live parish before declaring recovery. Fail closed on any changed or lost old page, stale week, unapproved additions or push race. Check for upload/OCR failure after a successful push.
5. **Fix before Sunday:** Carrickfergus (restore, `api/holds-1215`) and Durrow (poster; the real newsletter is the durrow.ie post text). Audit findings 15/12 are in `audit/2026-12-15/` on `api/audit`; fix the alias table before any identity hold.
6. **Deploy flakiness, cause found:** deploy-pages lists artifacts straight after a ~586 MB upload and finds 0. A re-run then finds 2 (the first attempt's is kept) and fails. Dispatch a fresh deploy instead of re-running; that is how 49580825109 worked. Fix: wait and retry before deploy-pages.
7. **API worker:** `sparse: a,b,c` reaches `git sparse-checkout` as one path, so the directories are missing (found in the #762 review). Split on commas. A branch based on an old main has no worker script: merge main first.
8. **Slim-down** (`slim/plan.md` on `api/slim`), **PDFs out of git** (the harvest must fetch last week's PDF from the Release first), and **Christmas double issues** (Frank to decide): unchanged since the morning.

## Facts worth knowing

- GitHub Late pickup was disabled on 15/12. Verify toggle separately. #779 schedules guarded Sunday 18:40 and 21:40, Monday–Wednesday 19:10 Dublin. Thursday review only. Arrival hints describe our first sighting (≥3 observations and ≥75% agreement over eight weeks).
- Run `python scripts/weekly_recovery.py previous-status.json deployed-parish-find.json` with matched snapshots. 06→13 Dec 532→502 OK (81 lost, 51 gained), 22 OK yet missing from search results for current issues. Nine unmapped leads matched existing PDF hashes (Ballykinlar matched a stale file). Seven skipped include four shared, wrong Johnstown, Ballyhea blocked and Laragh. Laragh previously selected Lent 2023. Recheck Glasnevin timeout and Clonfert stale links. #779 preserves case in URL paths for distinct PDFs. No automatic approval of HTML, skipped or shared sources.
- API worker spend: $31.41 of the $40 December credit by 15/12 evening (48 runs); keep $5 for the weekend checks. Spend is in `ops-reports/api-spend.csv`.
- Stats (GoatCounter, 07/12 to 13/12): 10,041 visitors and 22,539 pageviews; most pageviews (16,364) come from Google search. 321 active email subscribers, 317 of them in Raphoe. 0 real reader reports.
- Tests on main are green (CI on 97221e5). A push to main touching `docs/**`, `mega_pdf/**`, `extension/**` or `deploy-pages.yml` deploys the live site.

## Next action

Before Sunday 20/12 14:00: review and merge the gate (`api/gate`, deploy-side only), the five wrongly-missing fixes (`api/missing-fix-1215`), and Carrickfergus/holds (`api/holds-1215`), each through the referees. Saturday check runs 19/12 17:54, Monday check 21/12 08:56.
