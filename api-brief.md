---
title: Precise count - right newsletters 06/12 vs 13/12, step 1 (rules + first-page texts)
model: claude-haiku-5-5
effort: high
max_turns: 50
max_usd: 0.80
sparse: parishes,Bulletins,harvester,docs/parishes
---
Read AGENTS.md first. Read-only: change nothing except files under audit/count-1213/. Your FINAL MESSAGE is the report; by turn 44, stop and write it.

Frank wants a PRECISE count of parishes that had the RIGHT, CURRENT newsletter (own parish, printed date in the target week, a real newsletter) for week 06/12/2026 vs week 13/12/2026, at the same point in the week.

Snapshots (fetch read-only with `git fetch --depth=1 origin <sha>`; read files with `git show <sha>:<path>`):
- Monday cut-off: 06/12 week = 564f2350f4ee8ac38ad4089d3a883c6f8038f894 ; 13/12 week = 8808ce375ef89aa3cc06cc01b29e18280567a55c
- Wednesday cut-off: for 06/12 find the last main commit touching Bulletins/report.txt before 2026-12-09T23:59Z (`git fetch --depth=400 origin main` then `git log --until=... -- Bulletins/report.txt`); for 13/12 use the current main.
Already available for 13/12: the 15/12 audit verdicts (audit/2026-12-15/final.csv and haiku-second-opinion-merged.jsonl on branch api/audit) and the parish-level findings in audit/missing-1213/parishes.csv on branch api/missing-1213.

Do:
1. For each of the four snapshots, list every parish counted as "downloaded / this week" (report.json) with its PDF path and sha256 (Bulletins/ or docs/parishes/), deduplicated by parish key.
2. Extract first-page text (pypdf; first 2,500 characters) for every 06/12 file you can read from git, and write audit/count-1213/first-pages-0612.jsonl as {"custom_id": "<week>|<diocese>|<key>", "text": "Parish: <display name> (<diocese>). Target Sunday: 06/12/2026.\n<text>"}. Skip files already identical (same sha256) to a 13/12 file that has a verdict; reuse that verdict.
3. Rule-based verdicts for both weeks with harvester's own date reader (harvester/bulletin_freshness.py, harvester/liturgical.py) and identity check (scripts/verify_parish_identity.py if importable): in_week / old / undated, own_parish / other / unsure.
4. Write audit/count-1213/counts.md: the four headline counts (downloaded, rule-verified right, unsure), the 13/12 numbers using the 15/12 audit verdicts, and what step 2 (a Haiku batch over first-pages-0612.jsonl) still needs to settle. Keep numbers exact; say "unknown" rather than guess.
