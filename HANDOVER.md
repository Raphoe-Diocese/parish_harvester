# Handover (written Mon 21/12/2026 about 12:50)

You are taking over Parish Press from another Claude agent whose account ran out of usage. Repo: Raphoe-Diocese/parish_harvester. Live site: https://www.parishpress.ie
Read AGENTS.md, STATUS.md, GAMEPLAN.md first. Where they disagree with this note, this note wins. STATUS.md stays the one-page truth; fold this note into it and delete this file when the open items are settled.

## How to talk to Frank (owner, not a coder, voice dictation, words get misheard, dates DD/MM/YYYY, Europe/Dublin)
- Short plain English, no developer words, short steps. He has said "I don't understand" and "I'm lost".
- He is angry and does not trust numbers. Check every claim before saying it. If you were wrong, say so plainly. Give ONE number of newsletters with its definition.
- Never tell him he stopped or interrupted an agent or run. He did not.
- Never give him long lists to check by hand. Do the checking; bring a short list of real doubts.
- Prove absence as well as presence (every bulletin checked, and why one was not taken).
- Be on the ball: start agreed work straight away. Agents finish in hours, not weeks.
- Ask for permission in its own short paragraph at the end of a message.
- Watch usage: he runs out of tokens. Cheap helpers: Sonnet for code and reviews, Haiku for checks. Opus only for the risky history rewrite (he agreed).

## Rules (still apply)
- One writer at a time. Each change on its own branch and PR, with tests, an independent reviewer who did not write it (and a re-review of fixes), and the site scoreboard before and after.
- NEVER merge, deploy, run a harvest, change schedules or use paid services without Frank's explicit yes for that specific item.
- Feature freeze until three clean Sundays (safety fixes and reader reports are fine).
- Never claim the whole country is complete. Never commit real email addresses. Never let Frank handle passwords or keys.
- Never say "done" until the generated files AND the live URL are checked.

## Tools that work (learned today)
- The workspace may be empty. Clone takes about 8 minutes (repo is about 9.6 GB). Run it in the background, then `git fetch`, never re-clone.
- Run tests with `python3 -m pytest --maxfail=1000 -q -p no:cacheprovider` (bare `pytest` cannot import `scripts`). About 2.5 minutes. Tests rewrite many docs/parishes/*.html files: run `git checkout -- docs` afterwards and only `git add` explicit paths.
- Push: `git -c push.negotiate=true push -u origin <branch>`. If the proxy says the repo is not authorised, call the add_repo tool (push access) first, then push from the existing clone.
- GitHub connector writes return 403 (reads work). Open PRs through Frank's Chrome (Claude in Chrome) on the light page https://github.com/Raphoe-Diocese/parish_harvester/pull/new/<branch>, fill the title and description, choose "Create draft pull request". If Chrome is not connected, say so and wait; do not retry. Merging also works in Chrome (Ready for review, Merge pull request, Confirm merge) but only after Frank's yes.
- Merging does not deploy. A push to main touching docs/**, mega_pdf/**, extension/** or deploy-pages.yml deploys the live site. Deploy by dispatching deploy-pages.yml with ref=main (Frank's yes first).

## Done today (21/12)
- #835 MERGED at 12:25 with Frank's yes: seven tests that went red after the 20/12 harvest now read frozen 13/12 copies (tests/fixtures). Tests only, no deploy. Main was red from those seven (not three as first thought).
- Independent reviewers passed #835, #836, #812 and #818.

## Open pull requests (all drafts, nothing else merged)
- #836 Dundrum Cantor / Folk Group / Choir labels (replaces #814, which was red only because GitHub failed to download the code, so no test ran). Reviewed PASS, full suite 2533 passed. Frank was asked for yes to merge once its GitHub checks are green; no answer yet. Close #814 afterwards (superseded).
  Known, not caused by it: after the 20/12 harvest the Dublin Christmas page shows Dundrum twice: a partial entry read from the 20/12 newsletter (only the Cantor Masses) and the reviewed 13/12 entry with all seven Masses. Needs Frank's decision (re-pin the review to the 20/12 bulletin, or hide the duplicate).
- #812 keep held lines (fixes #803 only partly): it adds a warning and a 14-day downloadable copy of the held-lines review files. It does NOT carry held lines forward between builds. Safe, reviewed PASS. Merging starts a live deploy. The copy would be downloadable by any signed-in GitHub user because the repo is public: needs Frank's explicit yes.
- #818 scan orientation: inert (off by default, nothing live calls it), reviewed PASS. Merging starts a deploy (docs file).
- #833 email-open counter: ON HOLD. Do not edit STATUS.md until it is settled.
- #834 Tullamore Christmas times: independent review passed earlier; CI was red only from the old tests, so it should go green after #835. Re-check; do not claim green until GitHub shows it.

## Open issues (10): proposed handling, Frank has not yet said yes to closing any
- #802: answered in its own comment, can be closed.
- #805 Youghal monthly newsletter: real fix needed (part of root-cause item 4 below).
- #803: partly fixed by #812. #809: labels in #836; Frank already confirmed the times on the issue.
- #806, #807, #808, #816: new features, wait for the end of the freeze.
- #643 (Fahan/Burt lead) and #627 (discovery task): old November leads, not yet checked against today's data.

## Problem found, needs Frank's decision
Roscommon (Elphin) shows NO Christmas times on its page. The checked 13/12 lines are tied to the 13/12 PDF and the 20/12 bulletin is a new file, so they no longer apply. Similar: drive-1m6sogz3de (no times), carryduffsaintfield (partial), killimer and drive-14alaxt4mv (partly shown). Fix = review the 20/12 bulletins for those five, or keep the old lines until a newer bulletin has its own. Live data not changed.

## Proof tool (not yet on GitHub as a PR)
Branch `claude/proof-report` (commit 9c012be) holds the read-only proof report (scripts/proof_report.py, tests, a manual-start workflow with 8 shards). It was reviewed five times; the last fix (9c012be) had no review of its own. Draft PR not opened yet (open it through Chrome). Title: "DRAFT: read-only proof report for every parish (why a bulletin was or was not taken)". Then ask Frank, in its own paragraph, for yes to merge to main (new files only), then yes to run on about 50 parishes for timing, then yes for the full run. Known gap: if both date readers wrongly agree on a non-heading front-page line under a neutral masthead, last week's file can show as PRESENT.

## Missed bulletins (proved by hand on 20/12; the harvest called them failed)
Borris, Portlaoise (page-count limit); Termonmaguirc; Ferbane, Howth (timeout); Kilcummin, Clara, Rathmolyon (outdated recipe); Kingscourt; Slane; Ballyfermot; Dunfanaghy (our PDF missing, cause not found); the Carrigaline family of 6 (blocked by the "same file as another parish" rule); Leighlin and Inver ("date ahead"); stpatricksdownpatrick (wrong-masthead guard). 14 held parishes not yet checked. Millstreet's link is dead (site moved). Really no newer bulletin: Douglas & Rochestown, Dalkey, Kilbroney, Glounthaune, Cavan Town/Urney. About 15 others unsettled.
Count of newsletters: the 20/12 harvest arrivals were 430 (all from that same Sunday); 427 show a real newsletter page and 3 a holding page (Dunfanaghy, staroftheseacatholic, sutton). Frank said by voice "406 last night". The two numbers have not been reconciled: check where 406 comes from before quoting either.

## What Frank wants next (order)
1. Finish sorting the issues and PRs above (one line per item, independent reviewer each, merge nothing without his yes). Next merges to ask for: #836, then #812/#818 (each starts a deploy).
2. Open the draft PR for the proof tool and get his yeses (above).
3. Real harvest never longer than about 4 hours (stop starting new parishes at 3h30, list unfinished as "not finished", never "not there"; known routes first; misdated files resolved in seconds: flag both dates, don't discard; retry same day, record every attempt). Each fix its own PR with his yes.
4. Root causes: page-count limit, shared-file guard, date-ahead check, outdated recipes, timeouts, Dunfanaghy's missing PDF, Millstreet's dead link, Youghal monthly newsletter (#805).
5. Check our parish list against reality, starting with Raphoe (diocese page says 33 parishes, 32 in its table; we have 27 rows in parish_status.json and about 32 on the site; Frank believes about 26). Bring only real mismatches by name; then all 26 dioceses.
6. A "See the original" link (opens in a new tab) on every parish page, so readers can check the parish's own site (about 237 of 671 pages lack an outside link, an estimate). Frank stressed this by voice today.
7. Frank's voice priorities today: all bulletins current, in the right parish and right diocese; ALL Christmas Masses; ALL events (many are missing); contacts are poor but PARKED for now. Still open: the "one gate" rebuild (branch api/gate, 199 commits behind) as a draft PR; rewrite STATUS.md as one honest page after #833 is settled and delete HANDOVER.md; Christmas lines still missing (tuamparish, carlingford/omeath, stjohnskerry, holycrossballycahill, errigalparish, glenbeigh, doon, clonmore, carndonagh, killenaule, Aglish, Gorey, Togher, Portlaoise, Tullamore); after the freeze: text pages under 14 days old, recurring events, HTML menu clutter in PDFs, What's On, Contacts, archive text highlight.
8. Get Frank's approval of the definition of a "clean Sunday": harvest and deploy finish without errors; scoreboard shows no unexplained drop; no kept Christmas line lost or doubled; every reader report fixed or explained; parishes with this week's newsletter no lower than the same point last week, or each drop explained by name.

## Repo size (Frank asked; measured today, NOTHING changed yet)
- The repo is far too big: .git is 8.3 GB; the files you can see are only about 1.3 GB. The size is old PDF copies kept in history.
- Weight in history by folder: docs/mega_pdf 3,986 MB; docs/parishes 2,495 MB; mega_pdf 1,148 MB; Bulletins 405 MB; docs/dioceses 107 MB; docs/bulletins 73 MB.
- Frank says every bulletin since 29/11 is archived in the diocese's digital admin Gmail (about 1 TB free), and that he agreed long ago the repo would only keep one week. Confirm that archive is complete before anything is removed.
- Agreed plan (Frank said yes to the TRIAL only): make a separate trial copy, strip old PDFs from its history (use Opus for the rewrite step), then prove the tests pass, the site builds the same pages and the Pages deploy files are identical. If anything breaks, throw the copy away and retry. The real repo is not touched. A real history rewrite changes every branch and open PR, so it needs its own plan and Frank's yes. It fits the existing item "PDFs out of git, fetch last week's PDF from a Release". Not started.
