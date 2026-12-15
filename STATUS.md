# Parish Press: status checkpoint

One page only. Edit it in place at the end of every run and never append a log. History is in `notes/archive/`.

**Updated:** 15/12/2026 by Claude (overseer, scheduled run) · **Main:** e240f556 · **Live site:** deploys follow main (scoreboard 15/12/2026 09:19 UTC)

## Rules in force (Frank, 14/12/2026)

- One writer: Claude as overseer. ChatGPT and other AIs review only and do not push.
- **API first:** work that can run in GitHub Actions goes through the API worker (AGENTS.md); in-session helpers bill Frank's plan. Haiku counts and checks, Sonnet writes code, a separate run reviews (Opus for gate, harvest or deploy).
- Every change goes on its own branch and PR, with tests passing and the live-site scoreboard taken before and after. If any number drops, it needs a reason Frank has agreed or it doesn't merge.
- **Referees (AGENTS.md):** tests, independent review, scoreboard compare, live check, reader reports. A change is "done" only when all five have passed, with evidence.
- Frank says yes before anything changes the live site or the Sunday harvest. In auto mode the overseer cannot merge to main or change scheduled tasks: Frank merges.
- No emails, parish outreach, radio invitations or public reports. Show dates as DD/MM/YYYY. Feature freeze until three clean Sundays, except reader reports.

## Live-site scoreboard (15/12/2026 09:19 UTC)

470 this week · 650 holding · 488/488 parish PDFs OK · 26/26 mega PDFs OK · 2,639 internal links, 0 broken · reader form 1,281/1,281 and 26/26. File: `scoreboard/live-2026-12-15_0919.json` on `claude/scoreboard`.

## Waiting for Frank's merge (all reviewed; CI green)

1. **#744 remove the midweek pickups. URGENT:** the 09:30 pickup on 15/12 replaced Carrickfergus's 13/12 newsletter with a Mass-times sheet (`audit/2026-12-15/pickup-0930-check.md` on `api/pickup-check`). It runs again at 15:30 and 19:10, and three times on 16/12.
2. **#754 hold the wrong Ossory files** (Ballyhale, Thomastown, Mooncoin) and a Sutton backstop. Opus review approved after fixes (Killina dropped: it would remove its Christmas times). Expect Ossory this week 14 → 11.
3. **#753 the API worker.** Proved (run 49505118059, $0.0031), reviewed by six worker runs (two Opus rejections and re-checks, all fixed), CI green.
4. **#755 first safe cuts** (four dead scripts; byte-identical build; reviewed).

## Open work, in order

1. **The one gate before 20/12 14:00** (branch `api/gate`): three proofs, harvest and deploy time, held parishes keep earlier Christmas times. Undated files are published by default (holding them hid 32 likely-correct newsletters). Opus review (run 49523914743): approve with fixes. B1: Donore Avenue's correct issue is held (a "collections for Sunday 6 December" line). B2: a gate error would stop the whole deploy. S1: no circuit breaker (a mixed-week status held 270 of 473). S2: old undated files such as Ballyhale's still pass. Step 4 (Sonnet) is fixing these plus Fable's points: protect only incumbents that proved their date, treat dates over 400 days old as old, harvest holds log-only for 20/12, gold-set test. Then an Opus re-review, a PR and Frank's yes.
2. **One harvest path:** one-diocese runs (every late pickup) use `patch_report_for_parishes`, which skips the wrong-copy and identity guards that full runs apply (`report.py`). Root cause of the midweek regressions. Keep Sunday-evening pickups off until fixed.
3. **Audit findings 15/12** (`audit/2026-12-15/` on `api/audit`): 21 of 476 published files wrong parish, old week or not a newsletter (rules plus Haiku), 4 garbled texts, 107 Christmas/events date mismatches, 55 diocese count mismatches. Some "wrong parish" flags are alias gaps (Kilmoremoy is Ballina): fix the alias table before any identity hold.
4. **Fix before Sunday:** Carrickfergus (restore), Durrow (poster; real newsletter is the durrow.ie post text), Killina (source now has the real 13/12 issue), Ballyhale/Thomastown/Mooncoin recipes.
5. **Slim-down** (`slim/plan.md` on `api/slim`): workflows 34 → about 17 (Fable says 10), pushers 14 → 8; deploy "52% success" is mostly queue cancellations (98 real failures of 1,002); run-reports needs a branch filter; 438 branches to delete in 3 tiers after Frank approves the list. The 13/12 Release had no parish ZIPs: prove #735 on 21/12.
6. **PDFs out of git:** the guards read incumbents from committed PDFs, so the harvest must fetch them from the Release before PDF commits stop. History clean-up only after that has run on two Sundays.
7. **Christmas weeks:** many parishes print a double issue; show a genuine own-parish issue up to 21 days old with a banner, not a holding page (Frank to decide).

## Facts worth knowing

- API worker: briefs on `api/**` branches; reports in `ops-reports/api-runs/`, spend in `ops-reports/api-spend.csv`. $19.25 of the $40 December credit used on 15/12 (32 runs); keep $5 for the weekend checks.
- Fable second opinion: `notes/fable-review-2026-12-15.md` on `api/fable`.
- Tests on main are green (2,049+ passed, plus the extension JS tests).
- A push to main that touches `docs/**`, `mega_pdf/**`, `extension/**` or `deploy-pages.yml` deploys the live site.
- 14 workflows push to the repo; bot pushes get no CI.

## Next action

Frank: merge #744 now, then #754. Reply in the 15/12 overseer conversation to approve the gate work and to switch the Saturday and Monday checks to the API worker.
