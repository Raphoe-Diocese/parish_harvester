---
title: Independent review of the first safe cuts (four dead files)
model: claude-sonnet-5-5
effort: high
max_turns: 30
max_usd: 0.60
---
You are the independent reviewer of this branch. You did not write it. Read-only: change no repo files. Read AGENTS.md first.

The change deletes four files that a worker run judged provably dead (never run, never referenced): scripts/bump-version.mjs, scripts/seed_raphoe_recipes.py, scripts/stitch_probe.py and scripts/fix_published_pdfs.py. It kept scripts/recipe_fix/bin/make_handover.py, because a README copies the whole bin/ folder. The writer reports a byte-identical deploy build (`diff -r` of two `_site` builds, empty) and green tests (2,049 passed; JS tests passed).

Check, with evidence:
1. `git diff --stat origin/main -- scripts/` shows only those four deletions, plus scripts/api_worker.py, which comes from the merged worker branch: ignore it. You may need `git fetch --depth 1 origin main` first.
2. For each deleted file, search independently for any use: `git grep` on the name with and without the extension, hyphen and underscore forms, and the module path, over the whole tree including .github/, docs/, notes/, tests/, extension/ and the root markdown files. Also check dynamic use (subprocess, runpy, importlib, globs over scripts/, and workflow `run:` lines that build a path). Read origin/main's versions with `git show origin/main:<path>`.
3. Check that nothing needs scripts/raphoe_seed_urls.txt to be read by a deleted file at deploy or harvest time.
4. Re-run the deploy chain only if you find a reason to doubt the byte-identical claim.
Final message: per-file verdict (safe to delete or not) with evidence, then approve, approve with fixes, or reject.
