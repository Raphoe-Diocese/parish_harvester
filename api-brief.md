---
title: Christmas 13/12 updates (#747 + #748 on main) - fix the Gartan and Termon test
model: claude-haiku-5-5
effort: medium
max_turns: 25
max_usd: 0.40
tests: true
---
Read AGENTS.md first. Never edit STATUS.md. Never weaken or delete a test assertion. Your FINAL MESSAGE is the report; by turn 20, stop and write it.

This branch is current main plus PRs #747 and #748: the Christmas times from the 13/12/2026 newsletters (7 parishes whose times changed since the 06/12 issue, 26 parishes with extra times), in parishes/christmas_2026/*.json.

One test fails on this branch: tests/test_contextual_christmas_sources.py::GartanTermonChristmasCitationsTest::test_each_clock_keeps_its_church_context ("8 != 9"). The cause: #747 changed Gartan and Termon (parishes/christmas_2026/raphoe.json, key drive-1kna8f6t54), moving Coole's Christmas Eve Mass from 4:00pm to 4:30pm as printed in the 13/12 issue. The test reads that real JSON entry but builds a synthetic page whose text still says "Christmas Eve: 4:00pm" after the Coole heading, so that clock gets no citation link.

1. Check the source. Read docs/parishes/raphoe/drive-1kna8f6t54-ocr.html with Python (it may contain NUL bytes, so don't use grep). Confirm two things and quote each line: the issue date printed in it is 13/12/2026, and Coole's Christmas Eve time is 4:30pm. If the text does NOT say 4:30pm for Coole, change nothing. Report that #747's Coole change is unproven and stop.
2. If both are confirmed, change exactly one string in the test: the synthetic section "Christmas Eve: 4:00pm" that follows "Church of The Immaculate Conception, Coole" becomes "Christmas Eve: 4:30pm". Change nothing else in any file.
3. Run `python -m pytest -q tests/test_contextual_christmas_sources.py tests/test_christmas_1312_conflicts.py tests/test_christmas_additions_2026_12_14.py`. Then run `python scripts/check_christmas_curated.py` (read the top of that file for its arguments). Report the counts and any errors.

Report: the two quotes, the exact line you changed (before and after), and the test and check results.
