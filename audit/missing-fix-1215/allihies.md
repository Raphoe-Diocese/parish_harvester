# Allihies (Kerry) — proof pack, 15/12/2026

**Verdict: FIXED in code (guard bug), not a recipe change. Needs the next harvest to confirm.**

| Item | Evidence |
|---|---|
| Source page | https://www.dioceseofkerry.ie/parish/allihies/ — HTTP 200 from the runner on 15/12/2026. Lists `Newsletter-15th-Nov-2026.pdf` … `Newsletter-06th-Dec-2026.pdf`, `Newsletter-13th-Dec-2026.pdf`. |
| Chosen URL | https://www.dioceseofkerry.ie/wp-content/uploads/2026/12/Newsletter-13th-Dec-2026.pdf |
| HTTP | 200, `application/pdf`, 4,339,820 bytes, sha256 `e2151398f0473c6364c64b2b524c46756cb256279bbe244d961e38b0da211c32` |
| PDF check | 1 page, text layer present. Heading "St Michael's Church, Allihies/Cahermore Parish, December 2026"; "Mass Intentions for Weekend 12th & 13th Dec 2026 – 3rd Sunday of Advent". Parish-specific (Cahermore, Allihies, Fr. John Kerin). |
| Printed date | Weekend 12th & 13th Dec 2026 (3rd Sunday of Advent) = 13/12/2026 |
| Why it was missing | `parishes/parish_status.json`: "same source file as ballinskelligs's newsletter this week and the two are not declared shared_bulletin_with". |

**Root cause.** The two parishes do **not** share a newsletter, so a `shared_bulletin_with` declaration would be wrong. Allihies links `Newsletter-13th-Dec-2026.pdf`; Ballinskelligs links `newsletter-13th-Dec-2026.pdf` (lower-case n). These are two different files on the server (different bytes, different content). `harvester/shared_bulletins.py::normalized_source_url` lower-cased the whole URL, path included, so the guard called them "same source file" and held both back.

**Fix.** `normalized_source_url` now lower-cases only scheme and host. The path keeps its case. Identical files are still caught (same URL, same PDF bytes, same text).

**Files changed:** `harvester/shared_bulletins.py`; tests added to `tests/test_shared_bulletin_guard_2026_12_08.py` (`test_url_path_case_is_kept_so_different_kerry_files_are_not_one_source`, `test_kerry_allihies_ballinskelligs_different_files_both_kept`). No recipe change.

**Not proven:** no harvest was run (brief). The next Kerry harvest must show Allihies and Ballinskelligs as downloaded.
