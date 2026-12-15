---
title: Holds fix after the Opus review - drop Killina, fix the Sutton date
model: claude-sonnet-5-5
effort: high
max_turns: 25
max_usd: 0.60
tests: true
---
An independent Opus review of this branch (15/12/2026) approved the Ballyhale, Thomastown, Mooncoin and Sutton exact-bytes holds in scripts/withhold_misfiled_kerry.py, with fixes:
1. BLOCKER: remove the Killina (Meath) entry (digest c336dd49d221518c32d01211d109ad284419a307c5a77ab227d3c353fd50c36c) and its test cases. Frank has not approved it, and holding it would remove Killina's published Christmas times (from its 06/12 newsletter), which breaks Frank's rule "keep Christmas Mass times until a newer newsletter updates them". Leave the OLDER Killina entry that was already on main (digest starting 43acf0) exactly as it is on origin/main.
2. Nit: the Sutton entry's comment says "15/12/2026 (Frank yes)". Frank said yes on 14/12/2026: correct it.
Change nothing else. Check with `git diff origin/main -- scripts/withhold_misfiled_kerry.py tests/` that the only changes left against main are the Ballyhale, Thomastown, Mooncoin and Sutton entries and their tests. Run `pytest tests/test_ossory_hold_1213.py` and the other tests that import withhold_misfiled_kerry. The workflow runs the full suites after you finish.
Final message: the diff summary against main, the test results, and anything else you noticed.
