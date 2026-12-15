# Dalkey (Dublin) — proof pack, 15/12/2026

**Verdict: NOT FIXED. Evidence too weak and the earlier fix was tried and rejected; left unchanged (recipe stays `skip`).**

| Item | Evidence |
|---|---|
| Source page | https://dalkeyparish.ie/parishnewsletters and https://www.dalkeyparish.ie/ — **HTTP 403, Cloudflare "Just a moment..." challenge** from the runner on 15/12/2026 (3 URLs tried). Nothing could be read. |
| Chosen URL | None verified. |
| PDF check / printed date | **Not possible** from the runner. |

**Why I did not re-apply `da95944` / `ef814a9`** (un-skip Dalkey, scrape `/parishnewsletters`, `files.ecatholic.com/28685/documents/YYYY/M/Parish Newsletter D Month YYYY-N.pdf`):
* `scripts/recipe_fix/STATUS_14-12-2026.md`: Dalkey "A-RESTORED … test 2 (test 1 picked Christmas 2025 file). Restored 14/12/2026 by overseer: failed after 3+ tests". Test 1 picked a wrong, old file, so the narrower patterns in `da95944` were the second attempt at a real wrong-file risk.
* `da95944`'s own operator note says the newest file seen on 14/12 was the 06/12 issue ("13/12 not yet posted when checked").
* The source is behind a Cloudflare challenge. Current status (15/12 11:21): "Parish website checked this Sunday: no file dated this week found", 9 consecutive failures.
* I could not confirm any 13/12 file exists. The audit's claim rests on `report.txt` test lines, not on an opened PDF.

**Files changed:** none.

**Needs a human:** open https://dalkeyparish.ie/parishnewsletters in a browser and say whether a 13/12/2026 (or 20/12) newsletter is listed and what date it prints. Only then is a recipe worth trying, and it needs a Cloudflare-proof route (the harvester's HTTP scrape gets the same 403).
