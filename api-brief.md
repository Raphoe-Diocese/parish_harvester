---
title: Re-review of the PR #762 fix (parish_scoped_only on three Ossory recipes)
model: claude-opus-5-5
effort: high
max_turns: 20
max_usd: 0.80
---
You are an independent re-reviewer. You did not write this fix. Read-only: change no repo files; put scratch files under api-data/. By turn 16, stop and write the report.

PR #762 narrows href_patterns in parishes/recipes/ossory/{ballyhale,thomastown,mooncoin}.json. An earlier Opus review (API run 49582860898) approved it with fixes. Its should-fix 3: when the http-scrape finds nothing, replay_recipe falls back to document fallbacks and the newsletter brain, so Mooncoin (whose home page links seven church-accounts PDFs, on a site that often times out) could publish a wrong file. Suggested fix: `"parish_scoped_only": true`.

The fix is the last commit on this branch's parent: `git show HEAD~1 --stat` and `git show HEAD~1`. It adds the flag to all three recipes (the writer's call: Ballyhale and Thomastown list undated side files too) and adds `test_no_match_raises_and_never_falls_back`, parametrised over the three recipes, to tests/test_ossory_current_newsletter_recipes.py.

Check, with evidence:
1. harvester/replay.py (about line 6554) raises before any fallback when the flag is the boolean true. Quote the lines.
2. harvester/fetcher.py reads the flag too (about lines 2302, 2434, 2562 and 2638). Does that change anything else for these three parishes in a full harvest? For example, does it block a legitimate path such as parish uploads, keep_this_weeks_good or the late pickup, or change how a failure is reported?
3. Is setting it on Ballyhale and Thomastown right, or does it risk losing a correct newsletter that only a fallback would find? Use each recipe's start_url and site_type, and their operator_notes.
4. The new test is real: it would fail without the flag. Remove the flag from a copy of the recipe under api-data/, point the test at it or reason from the code, and show the result.
5. Run `python -m pytest -q tests/test_ossory_current_newsletter_recipes.py`.

Report: the verdict (APPROVE, APPROVE WITH FIXES, or REJECT) and each finding with its severity and evidence.
