---
title: Re-review of the API worker fixes (PR #753)
model: claude-opus-5-5
effort: high
max_turns: 30
max_usd: 1.20
sparse: .github
---
You are the independent reviewer of PR #753 (the API worker) in Raphoe-Diocese/parish_harvester. You did not write it. This is a read-only RE-REVIEW: change no files.

A first review (another Opus run, 15/12/2026) rejected the first version. Its findings:
- Blocker 1: the model ran in the same job as the push token, so it could tamper with the script, git hooks, .git/config, GITHUB_ENV or runner memory and push anywhere. Asked fix: split into a read-only model job and a separate publish job that applies a patch with trusted code from the triggering commit.
- Blocker 2: a failed push or failed tests could be recorded as "ok".
- Should fix: API key visible to the model's shell (scan the diff for keys); the PDF/size filter missed renames; cost recorded as $0 after a crash; a batch not cancelled on error; the ledger wiped once over 1 MB; the job summary written last; no time left for publishing after a long run; publish/ledger steps running after a failed checkout; the pip key; ledger paths not URL-encoded.
- Nits: CSV line endings, prefetch encoding of % and +, docstring mismatches, failed batch rows without error text, DD/MM/YYYY in the report, AGENTS.md wording.

Files: .github/workflows/api-worker.yml, scripts/api_worker.py, and the AGENTS.md paragraph starting "**API first".

Do this:
1. For each finding above, say FIXED, PARTLY FIXED or NOT FIXED, with file:line evidence.
2. Look hard for NEW problems the rework introduced, especially:
   - can the run job's output (the patch, result.json, tests.txt) make the publish job write outside the api/** branch, write .github/, or run code with the write token?
   - does `git apply --cached` on a blob:none partial clone, `read-tree` with no working tree, and the filters work as intended? Test them locally with a throwaway repo in api-data/ (no network to GitHub or Anthropic).
   - is the combined ledger status honest in every failure path (run error, cancelled run, missing artifact, tests failed, push failed, secret found)?
   - artifact and job conditions (`always()`, `needs.run.outputs.started`, cancelled runs).
3. Size: anything that can still be cut.
Final message: the table of findings with status, any new findings ranked blocker / should fix / nit with a concrete fix, then a verdict: approve, approve with fixes, or reject.
