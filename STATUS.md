# Parish Press: status checkpoint

One page only. Edit it in place at the end of every run and never append a log. History is in `notes/archive/`.

**Updated:** 15/12/2026 evening by Claude (scheduled overseer run) · **Main:** f77ecba · **Live site:** Pages run 49580825109 (15/12/2026 15:52, commit 97221e5)

## Rules in force (Frank, 14/12/2026)

- One writer: Claude as overseer. ChatGPT and other AIs review only and do not push. On 15/12 two overseer sessions (the live conversation and the scheduled run) worked at once. Before starting, check the open `api/**` runs and PRs, and don't take work another session is doing.
- **API first:** work that can run in GitHub Actions goes through the API worker (AGENTS.md); in-session helpers bill Frank's plan. Haiku counts and checks, Sonnet writes code, a separate run reviews (Opus for gate, harvest or deploy).
- Every change goes on its own branch and PR, with tests passing and the live-site scoreboard taken before and after. If any number drops, it needs a reason Frank has agreed or it doesn't merge.
- **Referees (AGENTS.md):** tests, independent review, scoreboard compare, live check, reader reports. A change is "done" only when all five have passed, with evidence.
- Frank says yes before anything changes the live site or the Sunday harvest. In auto mode the overseer cannot merge to main or change scheduled tasks: Frank merges.
- No emails, parish outreach, radio invitations or public reports. Show dates as DD/MM/YYYY. Feature freeze until three clean Sundays, except reader reports.

## Live-site scoreboard (15/12/2026 15:58 UTC, after #754 and #744 went live)

473 this week · 12 older · 648 holding · 492/492 parish PDFs OK · 26/26 mega PDFs OK, indexes match · 2,647 internal links, 0 broken · Christmas 212 entries (179 with times) · reader form 1,281/1,281 and 26/26. Compared with `_1537`, only Ossory moved: 14 → 11 this week, and Ballyhale, Mooncoin and Thomastown are holding pages, as intended. The collated PDF went from 26 to 20 pages. Christmas is unchanged. Live probe (run 49583773913): the three wrong PDFs return 404. The Christmas pages show Iskaheen (from the 06/12 newsletter), Ballyhale (13/12), Sutton (13/12) and Killina (06/12).

## Waiting for Frank

1. **#762 Ossory recipes** (Ballyhale, Thomastown, Mooncoin pick the current newsletter; `parish_scoped_only` so a failed fetch never falls back to accounts or old issues). Proof packs in the PR. CI green. Opus review approve-with-fixes (49582860898), fix, Opus re-review **approve** (49588899421). After merge, a single-parish test run each brings their 13/12 newsletters back before Sunday (needs Frank's yes).
2. **#765 Christmas 13/12 times** (supersedes #747 and #748). It shows the 13/12 newsletters' times for 29 parishes (6 new). The build has 295 → 301 entries, none removed, and the kept entries are unchanged. Sonnet review: approve with fixes (49583445337). Fixed: Castlederg's two reconciliation services (18/12 and 19/12) are kept, checked against the PDF's word positions. Re-review **approve** (49590877907). The deploy's Christmas check on the PR head gives 0 errors. CI is running.
3. Close #745 (superseded by #754), #747 and #748 (superseded by #765), and #746 (superseded by the gate).

## Open work, in order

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

- Late pickup now runs only Sunday 18:40 and 21:40 Irish time (#744). Since the merge, no midweek runs have started.
- API worker spend: $31.41 of the $40 December credit by 15/12 evening (48 runs); keep $5 for the weekend checks. Spend is in `ops-reports/api-spend.csv`.
- Stats (GoatCounter, 07/12 to 13/12): 10,041 visitors and 22,539 pageviews; most pageviews (16,364) come from Google search. 321 active email subscribers, 317 of them in Raphoe. 0 real reader reports.
- Tests on main are green (CI on 97221e5). A push to main touching `docs/**`, `mega_pdf/**`, `extension/**` or `deploy-pages.yml` deploys the live site.

## Next action

Frank: merge #762, then say yes to single-parish test runs for Ballyhale, Thomastown and Mooncoin. Merge #765 once its fix is re-reviewed. Then the gate, with its Christmas keep covering older-issue and failed rows.
