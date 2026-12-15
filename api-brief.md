---
title: Opus re-review of the gate fixes (step 4), after merging main
model: claude-opus-5-5
effort: high
max_turns: 60
max_usd: 2.00
tests: true
---
You are the independent reviewer of this branch (the one gate). You did not write it. Read-only: change no repo files; scratch work goes under api-data/ only. Read AGENTS.md first: never change a test just so an unproven change passes. By turn 50, stop and write your report.

Your previous review (run 49523914743, 15/12/2026) approved with fixes. A Sonnet run (49527517946) then made these changes, and main was merged in afterwards (main brought a Killina hold, commit 10f5c1f, and other merged work):
- B1: Donore Avenue. `strip_collection_phrases` removes "collection(s) for/from/of/on/last ..." dates, and `front_names_target_sunday` stops a date hold when the front page names the target Sunday's title. The exception: a full printed date before the week wins (kept for Newtownforbes).
- B2: per-parish try/except in `gate_verdicts` (warn and publish); `apply()` wraps `apply_gate` so the incident holds still apply.
- S1: only rows with last_pdf_week == target_date are judged. `MAX_DEPLOY_HOLDS = 15` caps holds to positive non-date reasons, with `::error::`.
- S2: an /uploads/YYYY/MM/ folder in the source URL ending more than 60 days before the target is "date outside week". A printed date with a year outside the week is proof however old; the 400-day cap is kept only for harvest-recorded dates.
- S4: `refusal_for_candidate` uses `judge()`'s verdict.
- F1: an undated incumbent no longer blocks a candidate that proves an in-week date.
- F2: `HARVEST_HOLD_NO_INCUMBENT = False` (log-only at harvest, as gate_would_hold); never-replace still enforced.
- F3: the refused file is copied to _rejected_by_guard when the hold rule is on.
- F4: gold set (tests/fixtures/gate_gold.json): 40 CLEAN and 10 RULES_ONLY must-pass parishes, and 4 must-hold.
- EXISTING TESTS EDITED: Ballyhale's never-replace test now expects `older_issue` instead of `no_issue_date`. The undated-policy tests use a new `undated_example` fixture instead of Ballyhale. Two harvest-hold tests set HARVEST_HOLD_NO_INCUMBENT = True. The deploy `_site` helper sets last_pdf_week.
The writer reports: full suite 2,138 passed; the deploy dry run holds 10 (ballyhale, dromore, killeeshil, kilmoreandkillyleagh, mooncoin, nenagh, newtownforbes, staroftheseacatholic, sutton, thomastown), with Donore Avenue not held; the mixed-week simulation was cut from 278 to 4; zero Christmas entries lost.

CHECK, with file:line evidence and your own runs:
1. Each fix above: FIXED, PARTLY or NOT, with a local test where you can.
2. The edited tests: does each edit keep or strengthen what the test proved? Is any weakened just to pass?
3. Re-run the deploy-time dry run on docs/ (now with main's newer data) and give your verdict on each held parish. Look hard for false holds among correct newsletters. Pay special attention to the uploads-folder rule: can a correct current newsletter sit in an old uploads folder (a reused file name, or a site that files by first upload), and how many of today's published files have an uploads path more than 60 days old?
4. The merge with main: does withhold_misfiled_kerry.py still apply main's incidents (Killina 10f5c1f, Sutton and the others) and the gate, in the right order, with no double holds or lost Christmas times? Run `python -m pytest -q -p no:cacheprovider` yourself.
5. Anything new that could stop the Sunday 20/12 harvest or deploy, or hold many parishes.
Final message: the fix table, the test-edit verdicts, the held-parish verdicts, any new findings ranked blocker / should fix / nit, and approve, approve with fixes, or reject.
