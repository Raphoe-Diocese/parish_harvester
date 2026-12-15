# Boyle (Elphin) — proof pack, 15/12/2026

**Verdict: NO FIX NEEDED. The recipe is right; the parish posted the 13/12 newsletter late. Left unchanged.**

| Item | Evidence |
|---|---|
| Source page | https://www.boyleparish.ie/newsletter/ — HTTP 200 from the runner on 15/12/2026. Lists `Newsletter-Sunday-6th-December-2026.pdf` and `Newsletter-Sunday-13th-December-2026.pdf`. |
| Chosen URL | https://www.boyleparish.ie/wp-content/uploads/2026/12/Newsletter-Sunday-13th-December-2026.pdf |
| HTTP | 200, `application/pdf`, 575,179 bytes. **`Last-Modified: Tue, 15 Dec 2026 11:32:31 GMT`**. The 06/12 file: `Last-Modified: Fri, 04 Dec 2026 10:30:24 GMT`. |
| PDF check | 1 page. "St Joseph's Church, Boyle — Third Sunday of Advent 13th December 2026". |
| Printed date | 13/12/2026 |
| Recipe check | Ran the recipe's own helpers (`_extract_matching_href_texts`, `_score_http_scrape_pdf_hrefs`, `same_sunday_urls`, `pick_same_day_file`; script `api-data/scripts/pick.py`, no harvest) on the saved listing with `href_patterns` newsletter/.pdf/uploads and target 13/12/2026: 59 matching hrefs, 45 dated, same-Sunday = 1, **PICK = the 13th December file above**. |

**Why it was missing.** The 13/12 file was uploaded on 15/12/2026 at 11:32 GMT, after the 13/12 harvest and the Monday 14/12 evening snapshot. The harvest found no 13/12 file on the parish site, fell back to the diocese card `https://achonryelphin.ie/parish/boyle/` and `harvester/report_quality.py::reject_directory_downloads` correctly rejected it ("directory_html_false_positive"). That rejection is the guard working. The audit's "fix recipe" is not needed.

**Files changed:** none. The next Elphin harvest should pick up the 13/12 file with the existing recipe. (The recipe still carries a pinned `download` step on the 27/09 file. It was not the path used, and I left it because it is not the cause.)

**Not proven:** no harvest was run, so Boyle is not yet shown as downloaded.
