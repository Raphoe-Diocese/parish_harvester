# Parish Press: status checkpoint

One page only. Edit it in place at the end of every run and never append a log. History is in `notes/archive/`.

**Updated:** 14/12/2026 by Claude (overseer) · **Main:** d402b00 · **Live site:** Pages run 49327872733 (14/12/2026 15:54, commit c8a75d5)

## Rules in force (Frank, 14/12/2026)

- One writer: Claude as overseer, with cheaper helpers (Haiku runs checks, Sonnet writes code and reviews). ChatGPT and other AIs review only and do not push.
- Every change goes on its own branch and PR, with tests passing and the live-site scoreboard taken before and after. If any number drops, it needs a reason Frank has agreed or it doesn't merge.
- A helper that didn't write a change reviews it, then Claude signs off. Frank says yes before anything changes the live site. Claude may merge changes that only touch notes or tests.
- No emails, parish outreach, radio invitations or public reports. Show dates as DD/MM/YYYY.
- Feature freeze until three clean Sundays, except reader feedback (see Parked).

## Open work, in order

1. **#735 weekly release.** Both harvest jobs deleted and recreated the release, so the 13/12 release has 26 PDFs and 0 ZIPs, and 158 parish files went missing from the site. Under review. It must merge before the harvest on Sunday 20/12/2026 at 14:00, with Frank's yes. After Sunday, prove it from the release's asset list, ZIPs included.
2. **#734 withhold four wrong copies** (Creggan, City Quay, Killina, Durrow) and label the older Randalstown and Iskaheen issues. Frank chooses: redeploy midweek, or let Sunday 20/12 replace them.
3. **Scoreboard** of the live site on branch `claude/scoreboard`. It runs on GitHub, because this sandbox can't reach parishpress.ie. The baseline is needed before 20/12.
4. **17 unconfirmed recipes** from the 13/12 failures (tracker: `scripts/recipe_fix/STATUS_14-12-2026.md`). Confirm, retest or restore each one before 20/12.
5. **Tests on main** are being re-run. The morning note said four had been failing since 13/12.
6. **After 20/12, one fix at a time,** each with tests built from real examples:
   - Refuse leaflets, posters, prayer cards and archives (Creggan, City Quay, Killina, Durrow).
   - One date reader that handles Rivermount's "Vol.3 December 13th", Tullylish's "%20" and image-stack first-page dates, and doesn't trust `?bulletin_date=`.
   - Emly, Randalstown and Beechwood Avenue show older issues as "ok".
   - 62 identity warnings need independent sign-off.
7. **Christmas week:** close stale PRs (20 open, back to #263) and 100+ old branches. Frank sees the list first.
8. **After Christmas, repo size** (7.65 GB, nearly all of it old PDFs in git history):
   - Prove that the weekly Release and the Drive archive hold every PDF for two Sundays in a row.
   - Stop committing PDFs to git.
   - Do a one-off history clean-up after a full backup, with Frank's separate yes.
   - Mega PDF generation stays on: it's core.

## Parked

- **Reader feedback #726** is built but switched off. It's the next feature once 20/12 is clean, Raphoe only. Frank needs to agree to a private Google Sheet on his account, a retention period and the privacy wording. He does the Google permission click himself.
- **Raphoe scroll-loading trial:** local only, not started.

## Facts worth knowing

- This sandbox can't reach www.parishpress.ie or the storage behind Actions artifacts. Live checks run on GitHub runners.
- 14 workflows push to the repo. Three of them (harvest, parish-scan and reconcile-saved-parish-status) all save `parishes/parish_status.json`.
- The lists: AGENTS.md (rules and product order), docs/WEBSITE_OCR_BACKLOG.md (website and OCR), GAMEPLAN.md (repo and workflows).

## Next action

Finish the step-1 checks above, then ask Frank for his yes on #735.
