---
title: Missing newsletters 13/12 vs 06/12 - diagnosis
model: claude-sonnet-5-5
effort: high
max_turns: 60
max_usd: 2.00
sparse: parishes,Bulletins,harvester
---
Read AGENTS.md first. Never edit STATUS.md, recipes or code in this run: diagnosis only. Your FINAL MESSAGE is the report; by turn 52, stop and write it.

Frank expected MORE parishes with this week's newsletter on 13/12 than on 06/12, and feels there were far fewer. Facts so far: Bulletins/report.txt says Downloaded 505 / Skipped 332 / Failed 382 / Stale 115 for 06/12 (commit 564f2350) and Downloaded 499 / Skipped 424 / Failed 317 / Stale 95 for 13/12 (commit 8808ce37). The live scoreboard on 15/12 shows 470 "this week" and 650 holding pages.

Fetch the two snapshots read-only: `git fetch --depth=1 origin 564f2350f4ee8ac38ad4089d3a883c6f8038f894 8808ce375ef89aa3cc06cc01b29e18280567a55c` and use `git show <sha>:Bulletins/report.json` and `git show <sha>:parishes/parish_status.json` (also compare with the current checkout). For recipe history use `git fetch --depth=200 origin main` then `git log` on parishes/recipes/ between 06/12 and 14/12.

Answer, with numbers and per-parish evidence:
1. Every parish that had a this-week newsletter on 06/12 but not on 13/12. For each: diocese, key, 06/12 outcome, 13/12 outcome, and ONE reason: (a) recipe switched to skip/inactive (name the commit and the workflow or PR that did it: #737, parish-scan, recipe-brain-hunt, a person), (b) fetch failed, (c) stale/older file, (d) held by a guard or withhold, (e) parish didn't publish (say how you know), (f) other.
2. The 92 extra "skipped" parishes: which commits changed them, and whether each looks right (genuinely dead source) or wrong (a working source switched off). Count both.
3. Parishes newly gained on 13/12, so the net change is clear.
4. The gap between 499 downloaded and 470 "this week" on the site: list each parish and why.
5. Your best count of newsletters that were WRONGLY missing on 13/12 (a working source we failed or switched off), with the evidence for each, and the smallest safe fix for each (re-enable recipe, fix recipe, alias, nothing). Do not apply fixes.
6. Whether parish-scan.yml or recipe-brain-hunt.yml did net harm or net good over 01/12-14/12 (Frank's overseer has switched both off until this is known).

Write audit/missing-1213/report.md (plain English, short summary at the top with the counts) and audit/missing-1213/parishes.csv.
