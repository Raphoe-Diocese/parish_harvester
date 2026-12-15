---
title: Independent review of PR #762 (Ossory recipes - Ballyhale, Thomastown, Mooncoin)
model: claude-opus-5-5
effort: high
max_turns: 45
max_usd: 1.50
sparse: parishes,harvester,tests
prefetch: repos/{repo}/pulls/762 repos/{repo}/pulls/762/files
---
You are the independent reviewer of PR #762. You did not write it. Read-only: change no repo files; put scratch files under api-data/. Read AGENTS.md first (Phase 3 proof packs, the five referees). Keep command output short: write long output to api-data/ and search it. By turn 38, stop investigating and write the report, marking anything unchecked.

The PR body and diff are in api-data/prefetch-00.json and prefetch-01.json. It changes only parishes/recipes/ossory/{ballyhale,thomastown,mooncoin}.json (narrower href_patterns) and adds tests/test_ossory_current_newsletter_recipes.py. Why: on 14/12/2026 a midweek re-harvest replaced the correct 13/12/2026 newsletters with a January 2025 issue (Ballyhale), the St Patrick's Day 17/03/2026 issue (Thomastown) and a church accounts document (Mooncoin). The writer says undated side files got into the candidate pool, and that an undated file whose URL differs from last harvest is scored as this Sunday's.

Check, with evidence:
1. Cause. Find the scoring in the engine (harvester/replay.py and harvester/fetcher.py: the http_scrape_newest_pdf path and the "newest_dated" layout). Confirm or dispute the writer's explanation, citing file:line.
2. Listing pages. Fetch each listing page once from this runner: https://ballyhaleparish.ie/parish-newsletter/, https://thomastownparish.ie/newsletter/ and https://www.mooncoinparish.ie/. mooncoinparish.ie throttles repeat requests, so leave at least 90 seconds between any two requests to it. List every PDF link and say which ones the new patterns match. Could an older issue or a non-newsletter still match and win today? What about on 20/12/2026, when the Fourth Sunday of Advent issue appears (predict its file name from each site's naming)? Check the patterns' case handling against the engine.
3. Replay. Run each new recipe once with the real engine (the function the tests use, or replay_recipe) for target 2026-12-20 (respect the Mooncoin pacing). Report the chosen URL, HTTP status, size, page count and the page-1 printed date with a short quote. Thomastown is a text PDF; Mooncoin is an image PDF, so if you can't OCR it, say so.
4. Tests. Run `python -m pytest -q tests/test_ossory_current_newsletter_recipes.py`. Show that these tests fail against the old recipes: write the old JSON from the PR patch into api-data/ and point the same checks at it, or explain why they would fail.
5. Side effects. Does anything else read these recipes' href_patterns (trainer catalog, site_patterns.json, extension) in a way the change breaks?
6. Cross-check. If branch api/holds-1215 has audit/recipes-1215/{ballyhale,thomastown,mooncoin}.md, fetch them read-only with `https://raw.githubusercontent.com/Raphoe-Diocese/parish_harvester/api/holds-1215/<path>` and say where they agree or differ.

Report: the verdict (APPROVE, APPROVE WITH FIXES, or REJECT); each finding with its severity (blocker, should-fix or nit) and evidence; and the exact fix for anything that needs one.
