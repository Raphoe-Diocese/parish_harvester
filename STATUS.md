# Parish Press: status checkpoint

One page only. Edit it in place at the end of every run and never append a log. History is in `notes/archive/`.

**Updated:** 14/12/2026 18:20 UTC by Claude (overseer) · **Main:** 00e1042 · **Live site:** Pages run 49327872733 (14/12/2026 15:54, commit c8a75d5)

## Rules in force (Frank, 14/12/2026)

- One writer: Claude as overseer, with cheaper helpers (Haiku runs checks, Sonnet writes code and reviews). ChatGPT and other AIs review only and do not push.
- Every change goes on its own branch and PR, with tests passing and the live-site scoreboard taken before and after. If any number drops, it needs a reason Frank has agreed or it doesn't merge.
- A helper that didn't write a change reviews it, then Claude signs off. Frank says yes before anything changes the live site or the Sunday harvest. Claude may merge changes that only touch notes or tests.
- **Referees (AGENTS.md):** tests, independent review, scoreboard compare, live check, reader reports. A change is "done" only when all five have passed, with evidence.
- No emails, parish outreach, radio invitations or public reports. Show dates as DD/MM/YYYY.
- Feature freeze until three clean Sundays, except reader reports (Frank, 14/12/2026).

## Live-site baseline (scoreboard, 14/12/2026 17:07 UTC, week 13/12)

26 dioceses · 1,283 parishes listed · 463 this week · 11 older notices · 649 holding pages · 480/480 parish PDFs OK · 26/26 mega PDFs OK, all indexes match · A–Z 477 · Christmas 207 (172 with times) · events 572 · 2,633 internal links, 0 broken.
File: `scoreboard/live-2026-12-14_1707.json` on branch `claude/scoreboard`. To re-run, push to that branch or dispatch the Scoreboard workflow on it. To compare, run `python scripts/site_scoreboard.py compare OLD.json NEW.json`.

## Open work, in order

1. **#735 weekly release.** Both harvest jobs deleted and recreated the release, so the 13/12 release has 26 PDFs and 0 ZIPs. Every single-diocese harvest on main still does this. The fix on e4a80e30 never deletes or recreates the release, skips bad books one at a time, uploads each book separately and keeps `continue-on-error`. Independent re-review says SAFE TO MERGE; CI is green. **Waiting for Frank's yes; it must merge before Sunday 20/12 at 14:00.** On 21/12, check the release asset list, ZIPs included.
2. **Reader reports on every parish and diocese page** (Frank, 14/12/2026: essential, all dioceses, not a pilot). Draft **PR #740** (branch `claude/reader-feedback`, replaces #726). It was reviewed twice independently and fixed. It passes the full suite (2,024) plus the JS and Apps Script tests.
   - Full local build with a dummy endpoint: diocese pages 26/27 (the other is a redirect), parish pages 2,602/2,604 (2 redirect stubs), holding pages 674/674, no page with two forms.
   - Use Python, not grep, to check pages: the Meath diocese page contains NUL bytes, so grep treats it as binary and skips it.
   - **Waiting for Frank**: the Apps Script setup in the private Sheet "Parish Press reader reports (private)" (digitaladmin@raphoepastoral.ie, id 19hj5MNow9au2tWFbtWC5UJ0qHfQTwwsVVKyeWiFNhws), then send the /exec URL.
   - After that: a test report with the note "=1+1" must land as text (sent from a GitHub runner, checked through the Sheets connector). Then add `docs/assets/feedback-endpoint.txt` to #740, update the README's "off by default" line, merge (this deploys), and check the scoreboard form counts live.
   - Read the Sheet on Saturday evening before each harvest and on Monday morning after the deploy (set these up as scheduled reviews once it's live).
3. **#737 restore 14 unproven recipes** to their 13/12 originals (3-test rule). Two are kept as they are. Ballygall: check its printed date on 20/12. Lucan South: a test changed on 14/12 pins its new recipe and both versions failed, so review it after 20/12. Brackenstown, Clontarf St Anthony's, Haroldscross and Bekan found only older issues: give each one fresh test after 20/12. **Waiting for Frank's yes.**
4. **#734 withhold four wrong copies** (Creggan, City Quay, Killina, Durrow). Frank chooses. Merging it rebuilds the live site at once, because it changes deploy-pages.yml. Otherwise Sunday replaces those files.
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

- **Raphoe scroll-loading trial:** not started.

## Facts worth knowing

- Tests on main are green: 2,016 passed, 0 failed, plus the extension JS tests (14/12).
- A push to main that touches `docs/**`, `mega_pdf/**`, `extension/**` or `deploy-pages.yml` deploys the live site immediately. The harvest runs only on Sunday at 14:00 Irish time, on dispatch, or on a push to `.github/harvest-now.txt`.
- This sandbox can't reach www.parishpress.ie or the storage behind Actions artifacts. Live checks run on GitHub runners (the Scoreboard workflow). The Google Sheets connector can read the reader-reports Sheet.
- 14 workflows push to the repo. Three of them (harvest, parish-scan and reconcile-saved-parish-status) all save `parishes/parish_status.json`.

## Next action

Frank: the Apps Script step for reader reports, a yes on #735 (before Sunday) and #737, and a choice on #734. Then switch on #740 as above.
