---
title: Independent review - Christmas 13/12 updates (#747 + #748 on main)
model: claude-sonnet-5-5
effort: high
max_turns: 60
max_usd: 2.00
prefetch: repos/{repo}/pulls/747 repos/{repo}/pulls/748
---
You are the independent reviewer of this branch. You did not write any of it. Read-only: change no repo files; put scratch files and builds under api-data/. Read AGENTS.md first (the five referees). Keep command output short: write long output to api-data/ and search it. Some HTML pages contain NUL bytes, so read HTML with Python, not grep. By turn 52, stop and write the report with what you have, marking anything unchecked.

FRANK'S RULE (14/12/2026): "keep Christmas Mass times that have been published, as they will be correct unless a newer newsletter updates them." Per parish, show the times from the newest newsletter (by printed issue date, this season) that had times, until a newer newsletter with times replaces them. A newer issue without times, an older-issue label, a withheld file or a wrong file never removes them. Carried-over entries are labelled "from the DD/MM/YYYY newsletter".

THE CHANGE: this branch is main plus PRs #747 (7 parishes whose Christmas times changed in the 13/12/2026 issue) and #748 (26 parishes whose 13/12 issue added times). Both change only parishes/christmas_2026/*.json and add a test file each. A later commit changes one string in tests/test_contextual_christmas_sources.py (Gartan and Termon: Coole's Christmas Eve time in the test's synthetic text goes from 4:00pm to 4:30pm). The PR bodies are in api-data/prefetch-00.json and prefetch-01.json. Run `git fetch --depth=50 origin main`, then `git diff FETCH_HEAD...HEAD --stat` and the per-file diffs.

CHECK, in this order:
1. BUILD PROOF FIRST. Copy the repo to api-data/A. In A, restore main's versions of parishes/christmas_2026/*.json and the three test files with `git show FETCH_HEAD:<path>`. Run the deploy's site steps on copies of docs/ in A and in this checkout (B), as .github/workflows/deploy-pages.yml does: same order, arguments and environment. At least run scripts/withhold_misfiled_kerry.py, then scripts/add_holding_pages.py, then scripts/enrich_site.py, plus any Christmas validation step it runs. Then diff the Christmas pages (docs/christmas/**) and the diocese and home pages between A and B. List every Christmas entry that was added, removed or changed: parish, times before and after, and label. Expected: only the 33 parishes from #747 and #748 change, plus counts. The kept entries for Iskaheen, Ballyhale, Sutton and Killina must be unchanged. Any other change, and any parish that loses a time, is a finding.
2. SOURCE CHECK. Check every parish in #747 in full, and at least 12 of the 26 in #748, chosen across dioceses, plus every #748 entry whose note mentions uncertainty. Compare each new or changed time with that parish's 13/12 issue text: docs/parishes/<diocese-slug>/<key>-ocr.html, or the source the entry cites. Is the day right? The church? Is it a Christmas service and not a regular weekly Mass? Is the issue date really 13/12/2026? Quote the line.
3. RULE CHECK. Under the rule, when the 13/12 issue has times they replace the 06/12 times. Did any entry keep a 06/12 time that the 13/12 issue contradicts, or drop a 06/12 time the 13/12 issue still prints? Is each label right for the issue its times come from?
4. TEST CHANGE. Is the one-string change in tests/test_contextual_christmas_sources.py legitimate? It is legitimate only if the 13/12 issue really says Coole 4:30pm and the test still checks the same property.
5. Run scripts/check_christmas_curated.py exactly as the deploy's "Validate the Christmas sources selected for publication" step runs it, on A and on B, and compare the error counts. Run without arguments on the raw checkout, it reports 213 errors on this branch; say whether main gives the same count, so the errors are pre-existing, or whether this branch adds any.

Report: the verdict (APPROVE, APPROVE WITH FIXES, or REJECT); each finding with its severity (blocker, should-fix or nit) and evidence (quotes, file:line, counts); the exact fix for anything that needs one; and the build diff summary.
