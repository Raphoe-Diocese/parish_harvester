# Ballinskelligs/Prior (Kerry) — proof pack, 15/12/2026

**Verdict: FIXED in code (same guard bug as Allihies), not a recipe change. Needs the next harvest to confirm.**

| Item | Evidence |
|---|---|
| Source page | https://www.dioceseofkerry.ie/parish/ballinskelligs-prior/ — HTTP 200 from the runner on 15/12/2026. Lists one newsletter: `newsletter-13th-Dec-2026.pdf`. |
| Chosen URL | https://www.dioceseofkerry.ie/wp-content/uploads/2026/12/newsletter-13th-Dec-2026.pdf |
| HTTP | 200, `application/pdf`, 278,406 bytes, sha256 `9ebe6089432811543e2495b8a3029d3ef34f0e868c05bce17f48c10e186cbf6c` |
| PDF check | 1 page, text layer present. "BALLINSKELLIGS, PORTMAGEE & THE GLEN", Fr. David Kilbet-Rugutt, Portmagee / The Glen / Dromod / Ballinskelligs Mass times. |
| Printed date | "Third Sunday of Advent, Sunday 13th December 2026" = 13/12/2026 |
| Why it was missing | `parish_status.json`: "same source file as allihies's newsletter this week and the two are not declared shared_bulletin_with". |

**Are they one shared newsletter? No.** Different file, different size (278 KB vs 4.3 MB), different sha256, different parish text (Allihies/Cahermore vs Ballinskelligs/Portmagee/The Glen). I did not add `shared_bulletin_with`: it would be false and would switch the wrong-copy guard off between them.

**Fix and files changed:** same as `allihies.md` (`harvester/shared_bulletins.py::normalized_source_url` keeps path case; two tests added in `tests/test_shared_bulletin_guard_2026_12_08.py`).

**Not proven:** no harvest was run. The next Kerry harvest must show both as downloaded.
