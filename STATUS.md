# Parish Press: status checkpoint

One page only. Edit it in place at the end of every run and never append a log. History is in `notes/archive/`.

**Updated:** 14/12/2026 17:40 UTC by Claude (overseer) · **Main:** d402b00 · **Live site:** Pages run 49327872733 (14/12/2026 15:54, commit c8a75d5)

## Rules in force (Frank, 14/12/2026)

- One writer: Claude as overseer, with cheaper helpers (Haiku runs checks, Sonnet writes code and reviews). ChatGPT and other AIs review only and do not push.
- Every change goes on its own branch and PR, with tests passing and the live-site scoreboard taken before and after. If any number drops, it needs a reason Frank has agreed or it doesn't merge.
- A helper that didn't write a change reviews it, then Claude signs off. Frank says yes before anything changes the live site or the Sunday harvest. Claude may merge changes that only touch notes or tests.
- No emails, parish outreach, radio invitations or public reports. Show dates as DD/MM/YYYY.
- Feature freeze until three clean Sundays, except reader feedback (see Parked).

## Live-site baseline (scoreboard, 14/12/2026 17:07 UTC, week 13/12)

26 dioceses · 1,283 parishes listed · 463 this week · 11 older notices · 649 holding pages · 480/480 parish PDFs OK · 26/26 mega PDFs OK, all indexes match · A–Z 477 · Christmas 207 (172 with times) · events 572 · 2,633 internal links, 0 broken.
File: `scoreboard/live-2026-12-14_1707.json` on branch `claude/scoreboard`. To re-run, push to that branch or dispatch the Scoreboard workflow on it. To compare, run `python scripts/site_scoreboard.py compare OLD.json NEW.json`.

## Open work, in order

1. **#735 weekly release.** Both harvest jobs deleted and recreated the release, so the 13/12 release has 26 PDFs and 0 ZIPs. The fix on e4a80e30 never deletes or recreates the release, skips bad books one at a time, uploads each book separately and keeps `continue-on-error`. Independent re-review says SAFE TO MERGE; 40 targeted tests pass. **Waiting for Frank's yes; it must merge before Sunday 20/12 at 14:00.** On 21/12, check the release asset list, ZIPs included.
2. **#737 restore 14 unproven recipes** to their 13/12 originals (3-test rule). Two are kept as they are. Ballygall: check its printed date on 20/12. Lucan South: a test changed on 14/12 pins its new recipe and both versions failed, so review it after 20/12. Dolphin's Barn and Abbeyknockmoy were never changed. Brackenstown, Clontarf St Anthony's, Haroldscross and Bekan found only older issues: give each one fresh test after 20/12. **Waiting for Frank's yes.**
3. **#734 withhold four wrong copies** (Creggan, City Quay, Killina, Durrow). Frank chooses. Merging it rebuilds the live site at once, because it changes deploy-pages.yml. Otherwise Sunday replaces those files.
4. **After 20/12, one fix at a time,** each with tests built from real examples:
   - Refuse leaflets, posters, prayer cards and archives.
   - One date reader that handles Rivermount's "Vol.3 December 13th", Tullylish's "%20" and image-stack first-page dates, and doesn't trust `?bulletin_date=`.
   - Emly, Randalstown and Beechwood Avenue show older issues as "ok".
   - 62 identity warnings need independent sign-off.
5. **Christmas week:** close stale PRs (back to #263) and 100+ old branches. Frank sees the list first.
6. **After Christmas, repo size** (7.65 GB, nearly all of it old PDFs in git history):
   - Prove that the Release and the Drive archive hold every PDF for two Sundays.
   - Stop committing PDFs to git.
   - Do a one-off history clean-up after a full backup, with Frank's separate yes.
   - Mega PDF generation stays on.

## Parked

- **Reader feedback #726** is built but off. It goes on for Raphoe only once 20/12 is clean. Asked Frank on 14/12 for three things: an OK to use a private Google Sheet on his account, a retention period, and an OK on the privacy wording. He does the Google permission click himself.
- **Raphoe scroll-loading trial:** not started.

## Facts worth knowing

- Tests on main are green: 2,016 passed, 0 failed, plus the extension JS tests (14/12). The four failures reported that morning were already fixed.
- A push to main that touches `docs/**`, `mega_pdf/**`, `extension/**` or `deploy-pages.yml` deploys the live site immediately. The harvest runs only on Sunday at 14:00 Irish time, on dispatch, or on a push to `.github/harvest-now.txt`.
- This sandbox can't reach www.parishpress.ie or the storage behind Actions artifacts. Live checks run on GitHub runners (the Scoreboard workflow).
- 14 workflows push to the repo. Three of them (harvest, parish-scan and reconcile-saved-parish-status) all save `parishes/parish_status.json`.
- Since 13/12 there have been 237 commits on main (115 from Claude helpers, 113 from bots, 9 from ChatGPT via Frank's account).

## Next action

Get Frank's yes on #735 and #737 and his choice on #734. Merge #735 before Sunday. Leave Sunday's run alone. On Monday 21/12, after the deploy, re-run the scoreboard, compare it with the baseline, and check the 20/12 release assets.
