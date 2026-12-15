# Clones (Clogher) — proof pack, 15/12/2026

**Verdict: NOT FIXED. Evidence too weak; left unchanged.**

| Item | Evidence |
|---|---|
| Source page | https://www.clonesparish.com/ — **HTTP 503 "Service Unavailable"** (server `Microsoft-HTTPAPI/2.0`, 326 bytes) from the runner on 15/12/2026, on 4 tries (with/without `www`, http and https, 16:20 GMT onward). |
| Chosen URL | `https://www.clonesparish.com/uploads/downloads/Sunday 13th December 2026.pdf` (from `Bulletins/report.json`). Direct fetch also 503. Not opened. |
| PDF check / printed date | **Not possible.** I could not fetch the file, so nothing was verified. |

**Why I did not re-apply `2787704` (timeouts 45000→90000 ms, 180→300 s).** `scripts/recipe_fix/STATUS_14-12-2026.md` row for `clones`: that v3 recipe was tested on 14/12 and "Test 2 failed: listing scrape found no PDF matching 'uploads/downloads' (not the timeout)". The recorded status error is the same ("no dated bulletin PDF matching ['uploads/downloads']", last test 14/12/2026 07:19). So a longer timeout was already tried and did not produce a download. Today's 503 suggests the site refuses or fails for GitHub runner traffic, which no recipe setting can fix. Raising the timeout would be an unproven change.

**Files changed:** none.

**Needs a human:** open https://www.clonesparish.com/ from a normal connection and confirm `Sunday 13th December 2026.pdf` and its printed date. If the site is up for people but 503 for the runner, the parish needs a different source (e.g. its diocese page) or an alternative route; this is not a recipe-timeout problem.
