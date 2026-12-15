# Proof pack: Mooncoin (ossory/mooncoin), 15/12/2026

| Item | Evidence |
|---|---|
| Source page | https://www.mooncoinparish.ie/ (HTTP 200, 107,592 bytes, fetched 15/12/2026). 8 PDF links: the first is labelled "Current Parish Newsletter"; the other seven are financial statements and accounts. |
| Chosen URL | https://www.mooncoinparish.ie/grapevine/Grapevine%20December%2013th%202026.pdf (label "Current Parish Newsletter"; the label matches `_is_current_issue_label`). |
| HTTP | 200, `application/pdf`, 2,722,762 bytes, Last-Modified Fri, 11 Dec 2026 13:42:15 GMT. |
| PDF | Opens; 4 pages, A4 landscape; no text layer (images), CreationDate 11/12/2026. |
| Printed date | Page 1 rendered and read by eye: "THE GRAPEVINE, MOONCOIN PARISH NEWSLETTER, Vol. 36 No. 41, 13th December 2026". |
| What went wrong | Status at 14/12 11:28 had this Grapevine URL (13/12/2026). The 14/12 17:24 re-run published `https://www.mooncoinparish.ie/cms-images/doc01097620250227122229.pdf`, a 2024 financial statement (126,171 bytes). Reproduced offline: with `previous_url` = the Grapevine URL, the accounts PDFs are undated-but-"changed", so `pool` = [doc0109..., Mooncoin Accounts 2020, parish accounts 2019]; the "Current Parish Newsletter" file is excluded from `pool` because it equals `previous_url`, so the current-label preference finds nothing. With `previous_url` empty the only scored file is the Grapevine. |
| Files changed | None (audit/recipes-1215/mooncoin.md only). |
| Tests run | Offline scoring only. Proof still owed: a single-parish run returns the Grapevine dated 13/12/2026 (the PDF has no text layer, so the date must come from the URL, which names "December 13th 2026"). |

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
