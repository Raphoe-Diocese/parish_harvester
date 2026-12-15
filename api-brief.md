---
title: Hold the wrong Ossory and Sutton files by exact bytes (finish PR #745), retry
model: claude-sonnet-5-5
effort: high
max_turns: 60
max_usd: 2.00
tests: true
---
Frank said yes on 14/12/2026 to holding these wrong files, which are live now, so readers get the "Help us find this newsletter" holding page instead of a wrong newsletter. Read AGENTS.md first.

This branch is current main plus PR #745 (scripts/withhold_misfiled_kerry.py: three Ossory entries in the REVIEWED list, issue 2026-12-13, kind "reviewed"; tests/test_ossory_hold_1213.py).

1. Ossory. Main has moved since #745 was written. Recompute the sha256 of the current docs/parishes/ossory/ files for Ballyhale, Thomastown and Mooncoin. Show their first-page text as evidence that each is still wrong: Ballyhale a January 2025 issue, Thomastown its 17/03/2026 St Patrick's Day issue, Mooncoin a church accounts page for the year to 31/12/2024. If a digest changed, update the entry only when the new file is still wrong. If a file is now correct, drop its hold and say so.
2. Sutton (Dublin, St Fintan's). An automatic pickup (commit 38ccf596) replaced Sutton's file with the diocesan "Child Safeguarding & Protection Service NEWSLETTER DECEMBER 2026", which isn't Sutton's. Find Sutton's parish key and current file, show the evidence, and add an exact-bytes REVIEWED hold for issue 2026-12-13, exactly like the Ossory entries. Add Sutton to the test, or add a sibling test in the same style.
3. Killina (Meath). Its text version reads "Page 1 Killina" over and over. Check the current PDF and its -ocr.html page:
   - If the PDF is wrong (not Killina's newsletter for 13/12/2026), hold it the same way.
   - If only the text is garbled, change nothing, and report the evidence and what produces that text.
4. Proof: two deploy builds. Read .github/workflows/deploy-pages.yml to see how the deploy runs scripts/withhold_misfiled_kerry.py, then scripts/add_holding_pages.py, then scripts/enrich_site.py, and with which arguments. Run that chain on two temp copies of docs/ under api-data/: one using the scripts as they are on main (`git show origin/main:<path>` gives main's copies; HEAD^1 history is not available, so use origin/main), one using this branch. Skip any network step.
   - Diff the two outputs and list every differing file. Only the held parishes may change, plus the pages that list them: their diocese page, the collated PDF's page index, the bulletins/ diocese pages and the Christmas "no times" counts.
   - Give the holding-page count and each affected diocese's "this week" count, before and after.
5. Keep command output short (pipe long output to files under api-data/ and read only what you need). Run the tests you touched with pytest. The workflow runs the full suite and the JS tests after you finish.
Your final message gives each hold with its sha256 and evidence, the build diff summary, the counts before and after, the test results, and anything that needs Frank.
