---
title: Christmas 13/12 updates - review fix (Castlederg reconciliation services)
model: claude-haiku-5-5
effort: medium
max_turns: 30
max_usd: 0.40
tests: true
---
Read AGENTS.md first. Never edit STATUS.md. Never weaken or delete a test. Your FINAL MESSAGE is the report; by turn 25, stop and write it.

This branch is main plus PRs #747 and #748: the 13/12/2026 newsletters' Christmas times in parishes/christmas_2026/*.json. An independent review approved it with one should-fix, which is the only thing to do here:

Castlederg (Derry diocese; parishes/christmas_2026/derry.json, key castledergparish) lost two reconciliation services that its 13/12/2026 issue still prints. Main's version of the entry had them under `confessions`: Friday 18 December, Drumquin, 7.30pm, and Saturday 19 December, Aghyaran, 7.30pm. The 13/12 text still prints "Friday 18 Dec … Mass and Service of Reconciliation, 7.30pm" and "Saturday 19 Dec Vigil Mass and Service of Reconciliation, 7.30pm". That text is in docs/parishes/derry/castledergparish-ocr.html; read it with Python, as it may contain NUL bytes.

1. Run `git fetch --depth=50 origin main`. Compare main's castledergparish entry (`git show FETCH_HEAD:parishes/christmas_2026/derry.json`) with this branch's.
2. Keep everything this branch has. Add back the two confession entries in the same structure main used: date, time, church (Drumquin, Aghyaran), kind and note. Main's note about Mass versus service not being specified is fine. Take `source` (and `source_focus`, if main has it) exactly from the 13/12 text, character for character, so the quote check finds them. Change nothing else in any file.
3. Run `python -m pytest -q tests/test_christmas_additions_2026_12_14.py tests/test_christmas_1312_conflicts.py tests/test_contextual_christmas_sources.py`. Then run `python scripts/check_christmas_curated.py derry`. Report every castledergparish line in its output; there must be no error for the two entries you added.

Report: castledergparish's `confessions` before and after (JSON), the two quoted lines with where they sit in the text, and the test and check results.
