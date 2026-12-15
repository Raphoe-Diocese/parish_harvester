---
title: The one gate, step 2 - finish the proof and the report (no new features)
model: claude-sonnet-5-5
effort: high
max_turns: 60
max_usd: 2.00
tests: true
---
Read AGENTS.md first. A previous run on this branch built "the one gate" and ran out of budget before writing its report. Its brief was to make every harvested file prove three things before it is published: a printed date in the target week, the right parish, and that it is a parish newsletter. A file that fails is held (the holding page), is never published, and is never put over a newer file. That covers harvest time, at #746's hook in main.py, and deploy time, inside scripts/withhold_misfiled_kerry.py. Undated files are held at deploy time by default, with the policy in one named constant. The tests are built from Ballyhale, Thomastown, Mooncoin and Sutton. Its work is committed: harvester/gate.py, main.py, harvester/report.py, harvester/parish_status.py, harvester/keep_this_week.py, scripts/withhold_misfiled_kerry.py, tests/test_gate*.py, tests/fixtures/gate_texts.json, and a change to tests/test_hide_wrong_documents_2026_12_13.py. Its STATUS.md edit was reverted: never edit STATUS.md.

Do NOT add features. Do this, in order, and write the report as you go. Your FINAL MESSAGE is the report. You have 60 turns: by turn 50, stop and write it with whatever is done, marking anything unfinished.
1. Read `git diff origin/main -- harvester main.py scripts tests` (main.py, harvester/ and the rest) and summarise the design in 5 lines.
2. Explain the change to tests/test_hide_wrong_documents_2026_12_13.py. AGENTS.md says never change a test just so an unproven change passes. If the change weakens what that test proves, restore the test and fix the code instead.
3. Run the gate's tests and the tests of every file it touched with pytest, then the full suite (`python -m pytest -q -p no:cacheprovider`, output to api-data/). Fix any failures in the code, not by weakening tests.
4. Dry run: run the deploy-time gate over every parish PDF now in docs/parishes for target week 2026-12-13, with the undated policy set to HOLD and to PUBLISH. Give the counts held by reason and by diocese for both, and list every held parish with one line of evidence (to api-data/, then the top 40 in the report). Say how many of today's 465 "this week" parishes each policy would turn into holding pages, and how many of those look like correct newsletters, with a few examples.
5. Build: run the deploy chain (as deploy-pages.yml runs it: withhold_misfiled_kerry.py, then add_holding_pages.py, then enrich_site.py; skip network steps) on two temp copies of docs/ under api-data/, one with origin/main's scripts and harvester/ and one with this branch's, both with the default policy. Summarise the differing files: only held parishes and the pages that list them may differ. Also say which Christmas entries are lost. Frank's rule is that published Christmas times stay until a newer newsletter replaces them, so a held file must not remove times taken from an earlier correct newsletter. If it does, say so plainly.
The report: design, test results (counts), the dry-run tables for both policies, the build-diff summary, the Christmas effect, what you fixed in this run, and the open questions for Frank.
