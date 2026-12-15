---
title: Christmas 13/12 - Castlederg's two reconciliation services, checked against the PDF
model: claude-sonnet-5-5
effort: medium
max_turns: 30
max_usd: 0.80
tests: true
---
Read AGENTS.md first. Never edit STATUS.md. Never weaken a check or a test assertion. Your FINAL MESSAGE is the report; by turn 25, stop and write it.

This branch is main plus PRs #747 and #748: the 13/12/2026 Christmas times. The last commit (b042494) put Castlederg's two reconciliation services back in parishes/christmas_2026/derry.json: castledergparish `confessions[1]` (Drumquin, Friday 18 December, 7.30pm) and `confessions[2]` (Aghyaran, Saturday 19 December, 7.30pm). The curated check rejects them, and that commit's run had 3 failing tests: "church 'Drumquin' not in or near the source quote". In the 13/12 issue's "SCHEDULE FOR THIS WEEK" table, the church name sits more than 400 characters from the line in the OCR text.

For layouts like this, the checker uses `pdf_verified`. See scripts/check_christmas_curated.py, `_check_pdf_item` and `_check_service`: `"pdf_verified": true`, `"pdf_page"` (1-based) and `"pdf_quote"`. The quote must contain both the church name and the time, and should be text from that PDF page.

1. Open docs/parishes/derry/castledergparish.pdf with PyMuPDF and find the page with the schedule table. Work out which church each 7.30pm reconciliation line (Friday 18 Dec and Saturday 19 Dec) belongs to. Use word positions (`page.get_text("words")`: column headers above the rows, row labels to the left), and if needed render the page to PNG under api-data/ and look at it. Quote the evidence.
2. What you do depends on what the PDF shows:
   - If it shows Drumquin for Friday and Aghyaran for Saturday, make those two entries pdf_verified, with `pdf_page` and a `pdf_quote` holding the church name and the time as printed on that page. Keep `source` as the OCR line.
   - If it shows other churches, correct `church`, then do the same.
   - If the church can't be determined, move both to `held` with the reason "church not determinable from the 13/12 schedule table".
3. Run the 3 tests that failed in run 49586447808 (find them by running the full Christmas test files). If a test applies its own church-proximity rule that ignores `pdf_verified`, you may make it honour `pdf_verified` items by calling the checker's own function. Do not copy the rule, and change nothing else in the test. Explain any such change exactly. Do not loosen anything else.
4. Run `python -m pytest -q tests/test_christmas_additions_2026_12_14.py tests/test_christmas_1312_conflicts.py tests/test_contextual_christmas_sources.py` and `python scripts/check_christmas_curated.py derry`, and report the castledergparish lines.

Report: the PDF evidence, castledergparish's `confessions` (or `held`) as JSON, any test change line by line, and the results.
