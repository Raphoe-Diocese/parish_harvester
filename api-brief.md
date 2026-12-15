---
title: First safe cuts - delete five provably dead files
model: claude-sonnet-5-5
effort: high
max_turns: 45
max_usd: 1.20
tests: true
---
Read AGENTS.md first. Frank wants the code cut down, but only what is PROVABLY dead goes in this first cut: never run and never referenced. The slim-down plan (a Sonnet run on 15/12/2026) found five such files:
- scripts/bump-version.mjs (42 lines)
- scripts/seed_raphoe_recipes.py (93)
- scripts/stitch_probe.py (79); the stitch-probe workflow runs stitch_probe_full.py instead
- scripts/fix_published_pdfs.py (62); its only mention is a history sentence in notes/archive
- scripts/recipe_fix/bin/make_handover.py (113); named only inside scripts/recipe_fix/

Do this:
1. Re-prove each one before deleting it. Run `git grep -n` on the file name, the module name and the path (with and without the extension) over the WHOLE tree: code, tests, .github/, docs/*.md, notes, AGENTS.md, GAMEPLAN.md, STATUS.md, the extension manifest and package files. Also check dynamic use: importlib, subprocess calls, runpy, and globs over scripts/. If anything live uses a file, keep it and say why.
2. Delete only the files that pass. Change nothing else, apart from removing a dead mention in a still-used doc, if there is one.
3. Referee: byte-identical site build. Read .github/workflows/deploy-pages.yml for the order and arguments, then run the deploy chain (withhold_misfiled_kerry.py, then add_holding_pages.py, then enrich_site.py; skip network steps) on two temp copies of docs/ under api-data/: one with origin/main's scripts (`git fetch --depth 1 origin main`, then `git show origin/main:<path>`, or a `git worktree` of origin/main under api-data/), and one with this branch's. `diff -r` the two outputs: they must be byte-identical. Give the command and the result.
4. Run `python -m pytest -q -p no:cacheprovider` and `node tests/js/run_extension_tests.mjs` yourself (the workflow runs them again afterwards).
Final message: each file with its grep evidence and verdict, the build diff result, the test results, and the riskier candidates you saw but did not touch.
