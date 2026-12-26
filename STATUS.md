# Parish Press: status checkpoint

One page only. Edit it in place at the end of every run and never append a log. History is in `notes/archive/`.

**Checkpoint: Saturday 26/12/2026, 17:54 UTC** (Saturday check, unattended). Main is `81a8543` (26/12 16:33): tests green ([run 51975970583](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/51975970583)), deploy green ([51975970599](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/51975970599)), no harvest or deploy running. PRs #858 to #871 merged 23/12 to 26/12 (Christmas and New Year pages, two Sunday runs, six newsletters put in by hand, website search, text pages put back, honest labels, Facebook buttons). Five drafts are open, none needed for Sunday by their titles (diffs not re-read): #812, #814, #818, #833, #842.

## Sunday 27/12/2026: first real proof of the two-run plan (Frank, 25/12)

Times are Irish time (the same as UTC in winter).

- **13:00** first run, every parish (`harvest.yml`; it was 14:00 until now). **16:00** second run, only parishes the first run came back from empty (`harvester/second_run.py`). **18:00 to 21:00** each diocese's email goes at the first hour its page shows 27/12 (Apps Script `uploader/apps_script/Readers.gs`, not GitHub; nothing later). The text (OCR) run follows the harvest, fallback 22:00. The search job runs 10:15. Late pickup stays OFF. Mega PDF stays on (`HARVEST_MEGA_PDF=1`, `harvest.yml` lines 198, 698, 806).
- **Before 13:00: Rathfarnham.** Its recipe only takes file names containing "sunday-of-advent-cycle", and its own note says the 27/12 Holy Family sheet "fails honestly". Not widened yet; it needs Frank's yes. A scan of the file-name patterns of the other active recipes found no other Advent-only one (other recipe fields not scanned).
- **Do not start a text/OCR run by hand on Sunday:** a hand or push run can use an old harvest's newsletters and overwrite newer ones. It happened 26/12 (blank parish pages), was put back in #869, and is not fixed.
- **After:** read the Sheet again, then the Monday check 28/12 08:56. The 21/12 Monday check failed after 44 seconds ("usage limit reached"), so nothing from it reached STATUS or Frank and the 20/12 harvest and deploy were not checked by it. Also read the 27/12 newsletters for more New Year and Epiphany Masses by 28/12.
- **Baseline for the Monday compare:** live-site scoreboard taken 26/12 18:18 UTC ([run 51988522111](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/51988522111), `scoreboard/live-2026-12-26_1818.json` on branch `claude/scoreboard`; the one before was 15/12 23:00). Week 20/12: this week 544, older 4, holding page 724; parish PDFs 1147 of 1154 return 200; mega PDFs 26 of 26; internal links 2667 of 2667 ok; events 149; Christmas entries 0. Since 15/12 events fell from 538 and Christmas entries from 213: explain them on Monday, don't assume.

## Rules in force (Frank)

- One writer: Claude as overseer, with helpers. Other AIs review only. Before starting, check open `api/**` runs and PRs and don't take work another session is doing.
- Plan first (15/12): in-session helpers on Frank's plan, cheapest model that does the job (Haiku read/count/check, Sonnet code and reviews, Opus only for gate, harvest or deploy reviews). API worker credit: $37.72 of the $40 December credit is spent (56 runs, 5 with no cost recorded, `ops-reports/api-spend.csv`), so about $2.28 or less is left, under the $5 kept for weekends.
- Every change on its own branch and PR, with tests and the live-site scoreboard before and after; a drop needs a reason Frank agreed. Referees (AGENTS.md): tests, independent review, scoreboard, live check, reader reports. "Done" only when all five pass with evidence.
- Frank says yes before anything changes the live site, a recipe or the Sunday harvest (15/12: "merge and deploy whatever is logical" once the referees pass). Scheduled-task changes need his explicit yes. The overseer may merge a notes-only STATUS PR once CI passes.
- Every Frank request goes in the GAMEPLAN.md table the same day. No emails, parish outreach or public reports. Dates DD/MM/YYYY. Feature freeze until three clean Sundays, except reader reports.

## Reader reports (Sheet Inbox, read 26/12 17:54 UTC): 8 open, nothing resolved

- **Wrong week 1:** Cross (Kilballyowen), Killaloe, 20/12 11:58, no note. We hold no newsletter for it (recipe skipped, last tested 01/11: the diocese card has no weekly PDF; nothing in `parishes/where_found.json`), and the Killaloe page already listed it under "No newsletter online" that morning, before that day's harvest. What the reader saw cannot be rebuilt. Explained, not fixed: on Monday check that it shows 27/12 or says none is held.
- **Source 5, no link given:** Urlingford (Ossory), Hacketstown (Kildare and Leighlin), Ardrahan (Galway), Drangan-Cloneen (Cashel and Emly, "Christmas or Easter") say "parish website"; Blackpool-Glen-Ballyvolane (Cork and Ross) says "PDF". The first four recipes are link-only and skipped (the diocese card has no weekly PDF). Hacketstown's own site (hacketstownparish.ie) is on record but its recipe uses the diocese card. Blackpool has no recipe of its own (Cork cathedral's `thecathedral` covers it; its notes say do not add one); both rows are stale and the 13/12 file was rejected.
- **Correct 1** (Upperchurch-Drombane, no note; no newsletter held since 15/11) and **other 1** (Ballyroan: a remark on what the parish's own newsletter says, nothing for us to fix; no 20/12 issue on record for it, latest 13/12).
- Parish websites could not be read in this run (see Facts), so no website evidence yet.

## Waiting for Frank

0. **Yes to widen Rathfarnham's file-name pattern** (needs a live look at the parish page first): before 13:00 on 27/12, 16:00 at the very latest.
1. Hacketstown: yes to train a recipe from its own website (one parish, proof pack). Urlingford, Ardrahan and Drangan have no website of their own on record. Donaghmore (Armagh) has no website or Facebook address on record either.
2. Open drafts: close or keep #812 (held Christmas and event lines; Christmas is over), #814 (Dundrum labels), #818 (sideways scans, off by default), #833 (email-open counter), #842 (date-doubt list, report only).
3. Older asks, all in GAMEPLAN.md: weekend watcher (log-only) and Merrion Road as a print-to-PDF recipe; the "clean Sunday" definition and the outreach date.
4. The Saturday and Monday check prompts still say 14:00; the first run is now 13:00.

## Open work (carried from 19/12; "?" = not re-checked on 26/12)

- Text pages: #867 changed the text version but "the picture readers still need a practice run" (GAMEPLAN 25/12). Watch the parish pages after Sunday's text run.
- Engine ?: on a same-week re-run an undated file with a new URL can count as this Sunday's (`replay.py`; caused the 14/12 Ossory picks). #849 and #861 may have fixed it. Fix before 03/01/2027.
- One harvest path ?: one-diocese runs use `patch_report_for_parishes` and skip the full-run guards. Keep Sunday-evening pickups off until fixed.
- Deploy flakiness: deploy-pages can list 0 artifacts straight after the ~586 MB upload and a re-run then fails. Dispatch a fresh deploy instead.
- API worker ?: `sparse: a,b,c` reaches `git sparse-checkout` as one path; a branch on an old main has no worker script.
- Carrickfergus (restore, `api/holds-1215`) and Durrow (a poster; the real newsletter is the durrow.ie post text; still skipped 26/12) ?
- Parked: slim-down (`slim/plan.md` on `api/slim`), PDFs out of git, Christmas double issues, removing the archive page (AGENTS.md). The Christmas-keep gaps of 19/12 are closed with Christmas; see `docs/REVIEW_FINDINGS.md`.

## Facts worth knowing

- The 20/12 harvest (`Bulletins/report.json`): of 1,338 parishes 557 downloaded, 318 failed, 49 stale-rejected, 413 skipped. Live 25/12 after #860 (GAMEPLAN): 543 newsletters, 844 Christmas cards.
- Late pickup is OFF in GitHub (`disabled_manually`); its crons stay in the file.
- Scheduled checks: Saturday 17:54 and Monday 08:56, Irish time. Next Saturday check 02/01/2027.
- Scheduled runs cannot read parish websites: the web reader asks for a permission nobody answers (all ten pages refused on 26/12). Website evidence needs a live session. The repo clone there is shallow (history starts 22/12/2026); use the GitHub API for older history.
- Stats (GoatCounter 07/12 to 13/12): 10,041 visitors, 22,539 pageviews; 321 active email subscribers, 317 in Raphoe. The Monday check refreshes these.
- A push to main touching `docs/**`, `mega_pdf/**`, `extension/**` or `deploy-pages.yml` deploys the live site. A STATUS.md-only push does not.

## Next action

Frank: yes or no on the Rathfarnham widening before 13:00 on Sunday 27/12. Overseer: after the 13:00 and 16:00 runs read the Sheet again; at the Monday check (28/12 08:56) check the harvest and deploy runs, the release assets, the scoreboard against the 26/12 baseline, the reader reports, and that no parish page is blank after the text run.
