# Proof pack: Thomastown (ossory/thomastown), 15/12/2026

| Item | Evidence |
|---|---|
| Source page | https://thomastownparish.ie/newsletter/ (HTTP 200, 127,322 bytes, fetched 15/12/2026). Two PDF links, both labelled "download PDF": `Newsletter-2026-12-13.pdf` under "Newsletter THIRD SUNDAY OF ADVENT" and `Newsletter-2026-12-06.pdf`. |
| Chosen URL | https://thomastownparish.ie/wp-content/uploads/2026/12/Newsletter-2026-12-13.pdf |
| HTTP | 200, `application/pdf`, 985,870 bytes, Last-Modified Thu, 10 Dec 2026 14:51:04 GMT. |
| PDF | Opens; 1 page; CreationDate 10/12/2026. |
| Printed date | Page 1: "THIRD SUNDAY OF ADVENT 13th December 2026 A SUNDAY OF JOY…" = 13/12/2026. |
| What went wrong | Status at 14/12 11:28 had this URL (bulletin_date 13/12/2026). The 14/12 17:24 re-run published `.../2026/03/Newsletter-St.-Patricks-Day.pdf` (1,138,150 bytes; 17/03/2026 issue). The listing now has only the two December files, and my offline replay of `replay.py` on it, with `previous_url` set to the 13/12 URL, still picks `Newsletter-2026-12-13.pdf` (same_day 2, changed 0). So the cause here is NOT reproduced: the listing the 17:24 run saw probably still carried the March file, or the page fetch fell back. No harvest log was readable here (no gh token). Treat the shared same-week fix below as a precaution, not a proven cause for this parish. |
| Files changed | None (audit/recipes-1215/thomastown.md only). |
| Tests run | Offline scoring only. Proof still owed: a single-parish run returns `Newsletter-2026-12-13.pdf` dated 13/12/2026. |

## Proposed change (not applied)

No recipe edit is needed: the recipe's `start_url` already lists the right file (checked above). The wrong file was chosen by `harvester/replay.py` in the 14/12/2026 re-run, line 3447:

```
previous_url = previous_harvest_url(dest.stem)
```
with the "address changed since last harvest" preference at lines 2921 and 3500 (`changed = [... bulletin_url_changed(previous_url, item)]; pool = changed or same_day`). In a re-run inside the week that already has an accepted file, the file we already accepted is by definition "unchanged", so it drops out and any undated link that appeared or moved wins. Proposed one-line fix at line 3447 (Sonnet to write, with a test, then an Opus review):

```
previous_url = previous_harvest_url(dest.stem)
if previous_url and parish_status_row(dest.stem).get("last_pdf_week") == target_date.isoformat():
    previous_url = ""   # same-week re-run: 'changed address' only means something across weeks
```
(`_parish_status_row` in `harvester/bulletin_freshness.py` already reads the row.) Offline check of the ranking (my run, `api-data/` scratch, not committed): `_score_http_scrape_pdf_hrefs` and the pool steps of `replay.py` 3485-3502 on the live listing saved today.
