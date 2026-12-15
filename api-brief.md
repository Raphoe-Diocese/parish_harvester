---
title: The one gate, step 3 - undated policy default and Frank's Christmas rule for held parishes
model: claude-sonnet-5-5
effort: high
max_turns: 60
max_usd: 2.00
tests: true
---
Read AGENTS.md first. This branch holds "the one gate" (harvester/gate.py, hooked at harvest time in main.py and at deploy time in scripts/withhold_misfiled_kerry.py). The last run's report (15/12/2026) found two things to fix before review:

1. UNDATED POLICY. With UNDATED_POLICY = "hold", the deploy-time gate hides 44 current-week files that only fail to PROVE a date or text. 32 of them look like correct newsletters, because the date reader doesn't understand "12th/13th December" or "13 – 19 December". With "publish", it holds 5 more files than the named incidents, and all 5 are wrong (thomastown, mooncoin, donoreavenue, killeeshil, newtownforbes).
   - Set the default to "publish".
   - Keep "hold" fully working and tested: parametrise the policy tests so both settings stay covered. Never delete or weaken a test.
   - Write the reason and today's numbers in a comment next to the constant, so Frank can flip it once the date reader is fixed.
   - Do NOT change the date reader in this run.
2. FRANK'S CHRISTMAS RULE (14/12/2026): "keep Christmas Mass times that have been published until a newer newsletter updates them. A newer issue without times, an older-issue label, a withheld file or a wrong file never removes them." Today, scripts/enrich_site.py skips any parish whose outcome is not "ok" before it reaches `_curated_carryover`, and a gate hold (or a reviewed incident) rewrites the row to "failed". So a held parish loses its earlier, correct Christmas times. In the last build, 13 entries carried over from the 06/12/2026 newsletters were lost, among them newtownforbes, donoreavenue, magheracloone, laveyparish, enniskerry, baltinglass, clanerathcoffey, mullagh and kilcloon.
   - Make the smallest change so that a parish held by the gate or by a reviewed incident still shows its previously published Christmas times, from the carry-over data that already exists, labelled with the newsletter they came from ("from the DD/MM/YYYY newsletter").
   - It must never show times from the held (wrong) file itself.
   - Open PR #743 (branch claude/christmas-carry) adds `kept_times_entry` and `_add_kept_times` for SEEDED withheld parishes. Keep your change separate and small so both can merge. Do not copy #743.
   - Add tests from the real cases above.
3. PROVE IT:
   - Rerun the dry run (default policy) and the deploy-chain build on two temp copies of docs/ under api-data/: origin/main's scripts and harvester/ against this branch's (see deploy-pages.yml for the order and arguments; skip network steps).
   - Report the held parishes; the Christmas entries before and after (site-wide and per diocese), with zero lost entries carried over from earlier newsletters; and every other difference, characterised.
   - Run the full Python suite yourself. The workflow reruns it, plus the JS tests.
Never edit STATUS.md. Your FINAL MESSAGE is the report. By turn 50, stop and write it with what is done.
