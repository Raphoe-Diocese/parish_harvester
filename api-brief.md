---
title: Independent review of the API worker (PR #753)
model: claude-opus-5-5
effort: high
max_turns: 30
max_usd: 1.50
sparse: .github
---
You are the independent reviewer of PR #753 in Raphoe-Diocese/parish_harvester. You did not write it.
Do not change any file: this is a read-only review.

The PR adds three things:
- .github/workflows/api-worker.yml (new)
- scripts/api_worker.py (new)
- AGENTS.md: the paragraph starting "**API first"

What it must do (Frank's requirements):
- Run a brief (api-brief.md on an api/** branch) on the ANTHROPIC_API_KEY credit through the Claude Agent SDK (Python), or one Messages call, or the Message Batches API. Never the Claude Code GitHub Action.
- Triggers: push to api/** (paths: api-brief.md) and workflow_dispatch only. There must be no issue, comment or pull_request triggers, because the repo is public.
- The script, not the model, commits and pushes, and only to the api/** work branch. It refuses main. The model gets no GitHub token and cannot push. It never commits .github/workflows.
- Hard caps: max turns and max dollars on every run; nothing over $8; effort low, medium or high only.
- On any API error (credit gone, outage) the run fails red with the reason. A failed or partial run must never be recorded as passed.
- Each run appends date, branch, model, tokens and dollars to api-spend.csv on branch ops-reports, and writes to the job summary.
- Keep it small: the repo needs less code, not more.
Prices per million tokens (platform.claude.com pricing page, 15/12/2026): Haiku 5.5 $0.10 in / $0.50 out ($0.50/$2.50 for prompts over 100K), cache write $0.125, cache read $0.01. Sonnet 5.5 $2/$10 (cache $2.50/$0.10). Opus 5.5 $4/$20 ($5/$0.20). Fable 5.2 $8/$40 ($10/$0.20). Batches cost half.

Check, with file:line evidence:
1. Safety. Can the model step reach a GitHub token or push credentials? Can anything push to main, another non-api branch, or ops-reports beyond the ledger and report files? Can workflow files, the script itself, the brief, PDFs or files over 5 MB be committed? Is there a shell-injection path from the brief front matter, branch name or file names? Is the API key exposed beyond the run step?
2. Honesty. Trace every failure path: API error, credit exhausted, budget cap, turn cap, a CLI crash, a batch with failed requests, a truncated single answer, a crash before result.json is written, a push failure, a ledger failure. Does each one end red, with the reason in the ledger and report? Can any of them be recorded as "ok"?
3. Cost control. Are max_usd, max_turns, the $8 ceiling and the effort limit enforced in every mode? Are the prices and the batch discount right?
4. Correctness. Check the sparse checkout, prefetch paging and URL quoting, the git reset and add logic, Contents API retries, CSV quoting, concurrency, and the job-level `if` conditions.
5. Size. Is there anything that can be cut without losing a requirement?

You may run `python -m py_compile scripts/api_worker.py` and small local tests in api-data/. Make no network calls to GitHub or Anthropic.
Final message: your findings ranked blocker / should fix / nit, each with file:line and a concrete fix, then a verdict: approve, approve with fixes, or reject.
