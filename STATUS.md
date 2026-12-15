# Parish Press: status checkpoint

One page only. Edit it in place at the end of every run and never append a log. History is in `notes/archive/`.

**Updated:** 14/12/2026 19:30 UTC by Claude (overseer) · **Main:** 37aa210+ · **Live site:** Pages run 49365109383 (14/12/2026 18:50, commit 37aa210)

## Rules in force (Frank, 14/12/2026)

- One writer: Claude as overseer, with cheaper helpers (Haiku runs checks, Sonnet writes code and reviews). ChatGPT and other AIs review only and do not push.
- Every change goes on its own branch and PR, with tests passing and the live-site scoreboard taken before and after. If any number drops, it needs a reason Frank has agreed or it doesn't merge.
- A helper that didn't write a change reviews it, then Claude signs off. Frank says yes before anything changes the live site or the Sunday harvest. Claude may merge changes that only touch notes or tests.
- **Referees (AGENTS.md):** tests, independent review, scoreboard compare, live check, reader reports. A change is "done" only when all five have passed, with evidence.
- No emails, parish outreach, radio invitations or public reports. Show dates as DD/MM/YYYY.
- Feature freeze until three clean Sundays, except reader reports (Frank, 14/12/2026).

## Live-site scoreboard (14/12/2026 19:02 UTC, after #740 and #734 went live)

470 this week · 649 holding · 488/488 parish PDFs OK · 26/26 mega PDFs OK, indexes match · 2,640 internal links, 0 broken · **reader form on 1,281/1,281 parish pages and 26/26 diocese pages, none doubled** · endpoint OK.
Files: `scoreboard/live-2026-12-14_1839.json` (before) and `_1902.json` (after) on branch `claude/scoreboard`. All 19 drops were traced. Derry is #734 as intended (Creggan withheld, Iskaheen older, book 106 to 101 pages). Dublin's "not posted yet" fell by 3 because #737 made those parishes inactive again. **Ossory Ballyhale lost its Christmas times: a REGRESSION** (see 1).

## Open work, in order

0. **The one gate (15/12, API worker, branch api/gate, not merged, no referee has passed yet).** `harvester/gate.py` (was current_guard.py) judges every file on date, parish and newsletter-or-not. Harvest holds on positive proof only; deploy (inside `scripts/withhold_misfiled_kerry.py`) also holds files that cannot prove a date or text, set by `gate.UNDATED_POLICY` (default "hold"). Frank must choose hold or publish, using the dry-run counts in the PR before Sunday 20/12 at 14:00.
1. **REGRESSION, live since 18:50: three wrong Ossory files.** A midweek Ossory pickup (about 17:50) and the bot commit 0c418da (18:14) replaced correct 13/12 newsletters. The 18:15 deploy failed, so they went live with the 18:50 deploy. Ballyhale now shows its January 2025 issue, Thomastown the 17/03/2026 St Patrick's Day issue, and Mooncoin an accounts document. Status shows "ok" with bulletin_date null, so no date guard fired. Proposed, waiting for Frank's yes:
   - Hold the three wrong files by exact bytes tonight (the #734 mechanism), so readers see "help us find it" instead of a wrong newsletter.
   - Pause the midweek late pickups until a guard stops any job replacing a current newsletter with an older or undated file.
   - Fix the three recipes before Sunday, or Sunday's harvest will pick the same wrong files.
2. **Done 14/12** (all through the referees):
   - #735: the release no longer deletes ZIPs. Prove it on 21/12 from the asset list.
   - #737: 14 recipes restored.
   - #734: withheld by exact bytes. Only Creggan matched; City Quay, Killina, Durrow and Randalstown had new bytes and are unchanged. Durrow is still a concert poster.
   - #740: reader reports live. Sheet "Parish Press reader reports (private)" (digitaladmin, id 19hj5MNow9au2tWFbtWC5UJ0qHfQTwwsVVKyeWiFNhws). Test rows 2 and 3 are marked resolved.
   - Scheduled checks: Saturday 17:54 and Monday 08:56, Irish time.
3. **Iskaheen's Christmas times** (from its 06/12 issue) are hidden by the older-issue rule. They are probably still valid. Frank to decide whether to show them marked "from the 06/12 newsletter".
4. **Deploy flakiness:** "Deploy to GitHub Pages" failed with "No artifacts named github-pages" at 11:28, 15:46, 18:15 and 18:50 on 14/12. The next run usually works. Find the cause.
5. **After 20/12, one fix at a time,** each with tests built from real examples and from reader reports:
   - Refuse leaflets, posters, prayer cards and archives.
   - One date reader that handles Rivermount's "Vol.3 December 13th", Tullylish's "%20" and image-stack first-page dates, and doesn't trust `?bulletin_date=`.
   - Emly, Randalstown and Beechwood Avenue show older issues as "ok".
   - 62 identity warnings need independent sign-off.
6. **Christmas week:** close stale PRs (back to #263) and 100+ old branches. Frank sees the list first.
7. **After Christmas, repo size** (7.65 GB, nearly all of it old PDFs in git history):
   - Prove that the Release and the Drive archive hold every PDF for two Sundays.
   - Stop committing PDFs to git.
   - Do a one-off history clean-up after a full backup, with Frank's separate yes.
   - Mega PDF generation stays on.

## Parked

- Durrow (concert poster), Rathdowney (5/6 Dec issue) and Mooncoin need proper sources; readers can now report them.

- **Raphoe scroll-loading trial:** not started.

## Facts worth knowing

- Tests on main are green: 2,016 passed, 0 failed, plus the extension JS tests (14/12).
- A push to main that touches `docs/**`, `mega_pdf/**`, `extension/**` or `deploy-pages.yml` deploys the live site immediately. The harvest runs only on Sunday at 14:00 Irish time, on dispatch, or on a push to `.github/harvest-now.txt`.
- This sandbox can't reach www.parishpress.ie or the storage behind Actions artifacts. Live checks run on GitHub runners (the Scoreboard workflow). The Google Sheets connector can read the reader-reports Sheet.
- 14 workflows push to the repo. Three of them (harvest, parish-scan and reconcile-saved-parish-status) all save `parishes/parish_status.json`.

## Next action

Frank chooses the undated policy (0), then review the gate with a fresh-context run. Get Frank's yes on the Ossory plan (1). Then: the hold rule, the pause, the recipe fixes and the older-file guard, each through the referees, before Sunday 20/12 at 14:00.
