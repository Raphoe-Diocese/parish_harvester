---
title: Independent Opus review of the one gate (harvest and deploy)
model: claude-opus-5-5
effort: high
max_turns: 60
max_usd: 2.00
tests: true
---
You are the independent reviewer of this branch. You did not write it. Read-only: change no repo files (scratch work under api-data/ only). Read AGENTS.md first, especially the five referees and "never change a test just so an unproven change passes".

WHAT IT MUST DO (Frank, 14/12/2026): every harvested file proves three things before it is published: (1) its printed date is in the target week, (2) it belongs to the right parish, (3) it is a parish newsletter, not a poster, prayer card, accounts page, safeguarding newsletter or archive. A file that fails is held (the holding page), never published, and never put over a newer file. Readers must keep getting correct newsletters. Frank's Christmas rule: published Christmas times stay until a newer newsletter updates them, and a withheld or wrong file never removes them. It must be live before the Sunday harvest on 20/12/2026 at 14:00 Irish time.

THE CHANGE (`git fetch --depth 1 origin main`, then `git diff origin/main -- harvester main.py scripts tests`; ignore scripts/api_worker.py, the worker workflow, AGENTS.md and data files that differ only because main moved):
- harvester/gate.py (new; it replaces PR #746's current_guard.py).
- Harvest time: main.py calls the guard straight after fetch. It holds only on positive evidence, and never replaces a current-week file with an older or undated one.
- Deploy time: scripts/withhold_misfiled_kerry.py `apply_gate` judges every current-week parish PDF and withholds failures. UNDATED_POLICY defaults to "publish", with "hold" available.
- scripts/enrich_site.py: held parishes keep earlier Christmas times.
- Tests: tests/test_gate*.py, tests/fixtures/gate_texts.json, and any changed existing test.

CHECK, with file:line evidence, and test locally where you can:
1. Correctness of the three proofs. Run the real cases: Ballyhale (January 2025 issue), Thomastown (17/03/2026), Mooncoin (accounts), Sutton (diocesan safeguarding newsletter). Their files are in docs/parishes/. Also run five correct current-week newsletters of your choice. Which are held, and why? Note that with "publish" an undated wrong file such as Ballyhale's is NOT held by the gate: say what still protects readers (the exact-bytes holds in PR #754, the never-replace rule).
2. Failure safety. If the gate raises an exception, cannot read a PDF, or the status file is missing, does the deploy or harvest crash, hold everything, or fail open? It must never hold every parish because of a bug or a missing input. Is there a cap or circuit breaker, and should there be?
3. Never-replace. Trace the harvest path: can a current-week file still be replaced by an older, undated or non-newsletter file, by the main harvest, the late pickup or uploads? What about a file arriving by an OCR or other bot commit, which never passes through main.py?
4. The Christmas change. Is it minimal? Does it show only times from an EARLIER correct newsletter, never from the held file? Does it conflict with PR #743 (branch claude/christmas-carry)?
5. Tests. Are they real, built from the real cases, and do they fail without the change? Was any existing test weakened? Compare every changed test with origin/main.
6. Blast radius. Run the deploy-time gate yourself on a copy of docs/ (target week 2026-12-13, default policy) and list exactly which parishes it holds. Are any of them correct newsletters that should stay?
7. Size and simplicity. Is this ONE gate, or another layer on top of the others? What should be deleted once it is live (reviewed incidents, other guards)?
Final message: findings ranked blocker / should fix / nit, each with a concrete fix, the list of parishes held with your verdict on each, and approve, approve with fixes, or reject. By turn 50, stop and write it.
