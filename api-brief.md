---
title: PR #762 review fix - Mooncoin falls back to nothing (parish_scoped_only)
model: claude-sonnet-5-5
effort: medium
max_turns: 30
max_usd: 0.80
tests: true
---
Read AGENTS.md first. Never edit STATUS.md. Never weaken or delete a test. Your FINAL MESSAGE is the report; by turn 25, stop and write it.

PR #762 narrows href_patterns in three Ossory recipes (parishes/recipes/ossory/{ballyhale,thomastown,mooncoin}.json) and adds tests/test_ossory_current_newsletter_recipes.py. An independent Opus review approved it with fixes. Do only this one:

When the http-scrape finds no match, `replay_recipe` falls back to `_try_http_recipe_document_fallbacks` and then `_try_newsletter_brain` (harvester/replay.py, about lines 6545-6560). Mooncoin's home page links seven church-accounts PDFs. mooncoinparish.ie often times out or answers 403 to repeat requests, so a fallback could publish an accounts file; on 14/12 one went live. The reviewer says the recipe flag `"parish_scoped_only": true` makes the engine raise an error instead of falling back (replay.py, about line 6553).

1. Read that code and confirm the flag's exact name and behaviour, with file:line. Run `grep -rl parish_scoped_only parishes/recipes | head` to see how other recipes use it, then add the flag to mooncoin.json. Decide from the code and the recipes whether Ballyhale and Thomastown need it too: could their fallbacks reach an older issue or a non-newsletter? Add it only where it protects readers, and say why.
2. Add a test to tests/test_ossory_current_newsletter_recipes.py that proves it. With the http-scrape returning no match (stub it as the existing tests in that file do), replaying Mooncoin's recipe must raise and must call no fallback. If a generic test of the flag already exists in tests/, it is enough to assert that the flag is set and to cite that test.
3. Run `python -m pytest -q tests/test_ossory_current_newsletter_recipes.py` and report the result.

Report: the change, the evidence for the flag's behaviour (file:line), and the test results.
