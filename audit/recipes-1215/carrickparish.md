# Proof pack: Carrickfergus (down_and_connor/carrickparish), 15/12/2026

| Item | Evidence |
|---|---|
| Source page | https://www.carrickparish.org/info (HTTP 200, 619,172 bytes, fetched 15/12/2026). "Weekly bulletin" block with two Wix buttons in this order: "Mass Times" (`18d125_bac4c9ead05546a79337f9e47b88af16.pdf`) and "Current Weekly Bulletin" (`18d125_012cfc642bd444b5ae817c0f888e51f4.pdf`); a monthly "The Connection" magazine block below. |
| Chosen URL | https://www.carrickparish.org/_files/ugd/18d125_012cfc642bd444b5ae817c0f888e51f4.pdf (the "Current Weekly Bulletin" button). |
| HTTP | Direct GET: 200, `application/pdf`, 295,101 bytes, Last-Modified Thu, 10 Dec 2026 21:08:22 GMT. SHA-256 `c1de94a356402169c005ea650b4c0767d5f76be504b515d50ac14d744247532b`, identical to `last_pdf_sha256` in parish_status at 9db59bb (before the pickup). |
| PDF | Opens; 2 pages; CreationDate 10/12/2026. |
| Printed date | Page 1: "Saint Nicholas' 13th Dec 2026 3rd Sunday of Advent Cycle B Week 3 Parish of Carrickfergus & Whitehead Our Lady of Lourdes ..." = 13/12/2026. |
| The wrong file | `18d125_bac4c9ead...pdf`: 200, 48,606 bytes, 1 page, CreationDate 22/10/2026, "Mass Times Day Mass Time Location Sunday 9.30am Our Lady of Lourdes Whitehead ..." with no date. It is the button labelled "Mass Times" and the recipe's own note says not to take it. |
| What went wrong | The 15/12 09:30 pickup (commit e240f55). parish_status then said url = the Mass Times file, bulletin_date null. Same mechanism as the three Ossory parishes: `previous_url` was the correct 012cfc file, so it dropped out of `changed`, while the Mass Times link differed from it and so counted as "changed". This is the likely mechanism, not a reproduced one. The "Current Weekly Bulletin" label preference only filters `pool`, so it never saw the correct file. Offline reproduction for this parish was not done (the Wix buttons carry their labels outside the anchors, so the listing I saved cannot feed the scorer directly). |
| Restore decision | Not restored; the wrong file is held instead (see report). The parish PDF is sliced from the Down and Connor combined PDF, which now has the Mass Times sheet on p.19 (pages.json: carrickparish 19-19, was 19-20); the 28 MB combined PDF cannot be rebuilt here, so a restored slice would be overwritten by the next OCR run and its page links would not match. The correct source is still live, so the 20/12 harvest recovers it. |
| Files changed | None by this proof pack. |
| Tests run | None for the recipe. Proof still owed: a single-parish run returns `18d125_012cfc...pdf` (2 pages, 13/12/2026). |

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
