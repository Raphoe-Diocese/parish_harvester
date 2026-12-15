---
title: Re-check of the API worker thinking fix (PR #753, commit b59e8ed)
model: claude-sonnet-5-5
effort: high
max_turns: 15
max_usd: 0.40
sparse: .github
---
You are an independent reviewer of PR #753 (the API worker). You did not write it. Read-only: change no repo files, and make no network calls.

The latest commit (b59e8ed) changed scripts/api_worker.py after two real failures:
- The Fable single call (run 49522188727, $3.54) spent all 16,000 output tokens on the model's default thinking and returned no text. It was correctly recorded red.
- A Haiku batch reported "ok" while 226 of 476 replies were empty or cut short by max_tokens.
The fix:
- a `thinking(meta, default)` helper. "off" sends {"type": "disabled"}; "adaptive" or the single-mode default sends {"type": "adaptive"}; batch mode with no key sends nothing.
- batch rows with stop_reason "max_tokens" or empty text count as failed, so the status is not "ok".
- the docstring was updated.
The API has since said Fable 5.2 rejects "disabled" (HTTP 400): "use adaptive and output_config.effort".

Check the diff (`git show b59e8ed -- scripts/api_worker.py`, or compare the functions by hand if that commit isn't in the shallow history):
1. Is each change correct? Can a cut-short or empty reply still be recorded as ok in single or batch mode?
2. Does the docstring say clearly that some models (Fable 5.2) reject thinking "off", and that effort is the lever? If not, give the exact sentence to add.
3. Anything this broke.
Final message: findings and a verdict, approve or not.
