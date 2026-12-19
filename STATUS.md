# Parish Press: status checkpoint

One page only. Edit it in place at the end of every run and never append a log. History is in `notes/archive/`.

**Listings checkpoint:** 18/12/2026 · Live: [#796](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/50321379758) restored 19 Masses and the Dromore blood clinic; [#797](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/50341666348) restored 18 Masses and consolidated the shared Enniscorthy timetable; [#800](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/50348627316) restored eight Dublin Masses and corrected event/confession listings; [#801](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/50352005874) matched parish and diocese desktop hero height to the homepage; [#810](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/50362432774) restored seven Youghal Masses and one carol. Youghal originals, reader, draft and copied text verified; only five of 106 listing routes changed. No manual harvest. Details in [review findings](docs/REVIEW_FINDINGS.md).

## Rules in force (Frank, 14/12/2026)

- One writer: Claude as overseer. ChatGPT and other AIs review only and do not push. On 15/12 two overseer sessions (the live conversation and the scheduled run) worked at once. Before starting, check the open `api/**` runs and PRs, and don't take work another session is doing.
- **Plan first since 15/12 evening (Frank):** use in-session helpers on Frank's Claude plan and SAVE the remaining API credit (about $8.60 left; keep $5 for weekend checks). Cheapest model that does the job: Haiku checks, Sonnet code and reviews, Opus only for gate, harvest or deploy reviews.
- Every change goes on its own branch and PR, with tests passing and the live-site scoreboard taken before and after. If any number drops, it needs a reason Frank has agreed or it doesn't merge.
- **Referees (AGENTS.md):** tests, independent review, scoreboard compare, live check, reader reports. A change is "done" only when all five have passed, with evidence.
- Frank says yes before anything changes the live site or the Sunday harvest (15/12: "merge and deploy whatever is logical" once the referees pass). Scheduled-task changes need his explicit yes.
- Every request Frank makes goes in the table at the top of GAMEPLAN.md the same day and stays until done.
- No emails, parish outreach, radio invitations or public reports. Show dates as DD/MM/YYYY. Feature freeze until three clean Sundays, except reader reports.

## Live-site scoreboard (15/12/2026 21:54 UTC, after today's merges)

Deployed 15/12 with referees passed (tests, independent review, scoreboard before/after, live check): #754 Ossory holds and #744 no midweek pickups (15:52); #768 site fixes: no dead PDF buttons, same-tab Back links, branded 404, "and" in diocese names, one h1, Clontarf date, PDF page titles, counting-safe short links (20:55); #769 email sign-ups: parish box, gentle bar, typo check, check-your-inbox panel, sign-up form on /email/ (21:17) and #770 parish name in the box ("with Annagry first", 21:32); #765 Christmas 13/12 times (21:47): with times 179 -> 205, parishes 212 -> 213. No unexplained drops in any compare. Dublin "no newsletter listed" 91 -> 89 at the 20:55 deploy came from newer data, not #768 (trial build 91 both sides); Monday check to name the 2 parishes.
22:49: #772 parish-only email (parish sign-ups get only their parish's newsletter, once a week, when it is available) and #773 diocese pages: this week's list at the top, 'No newsletter this week' at the bottom, greyed A-Z, other newsletters on holding pages (Opus review x2; scoreboard 2154 -> 2300 identical; live-checked on Raphoe and Annagry). Apps Script Readers.gs pasted from e57e3d0 and web app Version 8 deployed 22:44; setupReaders ran (headers J-M present); 4 reminders went at 22:51.
Merged, live at Sunday's harvest: #762 Ossory recipes (Ballyhale, Thomastown, Mooncoin), #767 Sruleen and Rathfarnham (Rathfarnham's pattern is Advent-only: widen before 27/12).

## Waiting for Frank

0. Merge #812, #814 (needs scoreboard before/after), #818; yes or no on adding the picture-only lines above.

1. Yes for the weekend watcher (build after 20/12, log-only on 27/12) and Merrion Road as a print-to-PDF recipe.
2. Reader changes authorised by Frank on 16/12. PR #775 merged 03e76fcf, published by Pages 49904242730 on retry. Friday 18/12 review starts at docs/WEBSITE_OCR_BACKLOG.md. Carrick follow-up on 17/12 covers the three different source notices. The 15/12 counts above predate these changes.

## Open work, in order

**Night of 18/12/2026, picture-only pages (report only, nothing published from it):** merged with Frank's yes: #813, #815, #817. Open drafts, independently reviewed: #812 (keep held lines; edits deploy-pages.yml), #814 (Dundrum labels), #818 (sideways scans, off by default); none merged yet. Every one of the 86 pages was re-read from the sharp copy in the parish's own PDF (the mega PDF is squashed), then compared with Gemini's reading and the live pages. Missing from the live Christmas pages: 78 Christmas-dated Masses/services (71 read the same by two readers, 7 by the sharp reader alone) and 41 upcoming dated confessions (34 agreed, 7 sharp reader only), across 46 parishes; plus 32 weekly confessions that are not Christmas-only. Left out until hand-checked: Killenaule, Tramore (tiny pictures), Durrow (no year), Ballyboden (picture too small). **Live 19/12/2026 00:50:** #820 (merge 04e14a4, deploy run 50418916137) added reviewed Christmas Masses for Bree, Clonmel Ss Peter & Paul, Holy Family, Maghera and Ardkeen; checked live on the Ferns, Waterford and Down & Connor Christmas pages. Scoreboard before/after: newsletters this week 472 and parishes listed 1,283 unchanged; events 331 to 282 and Christmas parishes 205 to 202 are date rollover (items dated 18/12 or earlier expired; Falcarragh and Holy Family's old entries held only past dates; Kilmore's one drop not traced). Still to add: Haggardstown ("3.00p.m." is not read by the clock check), Clogherhead/Monasterboice/Termonfechin (one shared bulletin, 19 Masses), Gorey, dated confessions. Frank said yes on 19/12 for the Masses; confessions and the rest still need a yes. Render pages from `docs/mega_pdf/`, never the root `mega_pdf/`. Tullamore (Meath): our copy is the 13/12 issue and has no picture, so the check was right; the timetable is in the 20/12 bulletin and the pastoral-area PDF, which we do not hold. The 836 parishes with no newsletter this week, roughly: 194 no website or no file offered, 40 Facebook only, 126 website but nothing for this week, 88 too old, 181 blocked/timeouts/certificate, 7 wrong file, 200 no reason recorded.

**18/12/2026, listing completeness:** The last nationwide run reported 407 of 1,338 parish entries text-screened and 931 source-unverified, not 931 confirmed omissions. Media drafts remain on hold. [#799](https://github.com/Raphoe-Diocese/parish_harvester/pull/799) is on main, with the three parish pickup routes awaiting Sunday’s unattended harvest. The reviewed replacement in [#794](https://github.com/Raphoe-Diocese/parish_harvester/pull/794) rejects the Edenderry logo and Kilmore/Killyleagh form; its full CI and the next genuine dated issues are separate checks. Late pickup remains off.

1. **The one gate before 20/12 14:00** (`api/gate`): three proofs, at harvest and deploy time. Opus review found B1 Donore Avenue held wrongly, B2 a gate error stops the deploy, S1 no circuit breaker, S2 old undated files pass. Step 4 fixes these, then an Opus re-review, a PR and Frank's yes. It supersedes #746.
2. **Christmas keep is per-parish flags only.** The 15/12 review of #743 found two gaps:
   - 12 parishes' published 06/12 times are hidden because their row is older-issue or failed: carrigtwohill, boherbue, fernsparish, derriaghycatholicparish, stpatricksbelfast, brayholyredeemer, mourneroad, sandyford, kilnadeema, cloughjordan, clonegal, and charlestown (ok but missing).
   - An older checked entry still beats a newer newsletter's own times (48 parishes after the 13/12 PR).
   Fix both once, in the gate's Christmas step: keep times for older-issue and failed rows too, not only held ones. Don't add more flags. Castleconnell's entry is incomplete.
3. **Engine:** on a same-week re-run the current file drops out of the pool, and an undated file with a new URL counts as this Sunday's (`replay.py` 2912-2924, about line 3500). That caused the 14/12 Ossory picks. Fix before 03/01/2027: count undated files only when no dated file matches.
4. **One harvest path:** one-diocese runs use `patch_report_for_parishes`, which skips the guards full runs apply. Keep Sunday-evening pickups off until fixed.
5. **Fix before Sunday:** Carrickfergus (restore, `api/holds-1215`) and Durrow (poster; the real newsletter is the durrow.ie post text). Audit findings 15/12 are in `audit/2026-12-15/` on `api/audit`; fix the alias table before any identity hold.
6. **Deploy flakiness, cause found:** deploy-pages lists artifacts straight after a ~586 MB upload and finds 0. A re-run then finds 2 (the first attempt's is kept) and fails. Dispatch a fresh deploy instead of re-running; that is how 49580825109 worked. Fix: wait and retry before deploy-pages.
7. **API worker:** `sparse: a,b,c` reaches `git sparse-checkout` as one path, so the directories are missing (found in the #762 review). Split on commas. A branch based on an old main has no worker script: merge main first.
8. **Slim-down** (`slim/plan.md` on `api/slim`), **PDFs out of git** (the harvest must fetch last week's PDF from the Release first), and **Christmas double issues** (Frank to decide): unchanged since the morning.

## Facts worth knowing

- The Late pickup workflow is switched OFF in GitHub (15/12, Frank's yes); #744 also removed its midweek crons. Keep it off until one-diocese runs use the full guards, then turn it back on for Sunday evenings only.
- 15/12 newsletter count diagnosis (`api/missing-1213`): Monday-for-Monday 504 (07/12) vs 499 (14/12); 16 of 07/12's were wrong files; 5 probable wrongly missing (Clones, Dalkey, Allihies, Ballinskelligs, Boyle), fixes drafted on `api/missing-fix-1215` (not reviewed yet). The 113 hunt finds were mostly already published (77) or false (25); no step turns finds into recipes (needs an identity check).
- API worker spend: $31.41 of the $40 December credit by 15/12 evening (48 runs); keep $5 for the weekend checks. Spend is in `ops-reports/api-spend.csv`.
- Stats (GoatCounter, 07/12 to 13/12): 10,041 visitors and 22,539 pageviews; most pageviews (16,364) come from Google search. 321 active email subscribers, 317 of them in Raphoe. 0 real reader reports.
- Tests on main are green (CI on 97221e5). A push to main touching `docs/**`, `mega_pdf/**`, `extension/**` or `deploy-pages.yml` deploys the live site.

## Next action

Before Sunday 20/12 14:00: review and merge the gate (`api/gate`, deploy-side only), the five wrongly-missing fixes (`api/missing-fix-1215`), and Carrickfergus/holds (`api/holds-1215`), each through the referees. Saturday check runs 19/12 17:54, Monday check 21/12 08:56.
