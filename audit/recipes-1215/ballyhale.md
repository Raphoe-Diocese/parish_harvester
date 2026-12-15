# Proof pack: Ballyhale (ossory/ballyhale), 15/12/2026

| Item | Evidence |
|---|---|
| Source page | https://ballyhaleparish.ie/parish-newsletter/ (HTTP 200, 279,547 bytes, fetched 15/12/2026 15:50 UTC). 289 PDF links, newest first. |
| Chosen URL | https://ballyhaleparish.ie/wp-content/uploads/2026/12/Ballyhale-Parish-Newsletter-3rd-Sunday-of-Advent-2026.pdf (listing text "Ballyhale Parish Newsletter – 3rd Sunday of Advent 2026", first link on the page). |
| HTTP | 200, `application/pdf`, Content-Length 110,466, Last-Modified Fri, 11 Dec 2026 12:05:26 GMT. |
| PDF | Opens in PyMuPDF; 2 pages; CreationDate 11/12/2026. |
| Printed date | Page 1 starts "Third Sunday Of Advent – Gaudete Sunday Anniversary Mass: 7.30 p.m. Una & Maurice Curtin ..." = 13/12/2026 (3rd Sunday of Advent). The listing carries no printed day; the date is the liturgical Sunday. |
| What went wrong | parish_status at 14/12 11:28 (commit 50a3b87) had this exact 3rd-Sunday URL, bulletin_date 13/12/2026. The 14/12 17:24 re-run replaced it with `.../2025/01/Ballyhale-Parish-Newsletter-Second-Sunday-of-Christmas-2025.pdf` (161,094 bytes, no date). Replaying the scorer on today's listing with `previous_url` = the 3rd-Sunday URL: 102 hrefs are treated as dated for the target Sunday, 100 of them "changed", and the pool starts with the 28th Sunday and Pentecost 2025 files. With `previous_url` empty the first two results are the 13/12/2026 file. |
| Files changed | None by this proof pack (audit/recipes-1215/ballyhale.md only). |
| Tests run | No harvest run here (single-parish `--target-parish` run needs the harvest workflow). Offline scoring only, as above. Proof still owed: a single-parish run returns the 3rd-Sunday file dated 13/12/2026. |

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
