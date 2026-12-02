# Recipe Brain / Referee

Frank unlocked this on 23/09/2026. The written list is in `GAMEPLAN.md` (23/09 lock). This file is the living checklist. Do not say the brain is finished until harvest proof exists.

## What we agreed it must do

1. **Stale harder** — refuse a file whose best date is older than harvest-week Sunday. Do not promote a yearless archive into this week. *Shipped and live-proved 29/09 (Aughavas).*
2. **Click memory** — when a hunt or Send & test wins, write the trick into `parishes/site_patterns.json` (trainer tricks go in its `trainer_catalog` section, then run `python scripts/build_site_memory_js.py` to regenerate `extension/site_memory.js`) the same day. One win must open many more.
3. **Fingerprint** — host + listing shape + filename pattern, so the next similar page is not a blank Guess.
4. **Picker challenge** — if the listing has a newer dated PDF than the recipe pin, re-pick. Do not quietly stitch the stale pin. *Code exists as `_challenge_pin_against_listing` in `harvester/replay.py`. Not proved as a parish hunt pass.*
5. **Guess date** — no invented future dates. Proved patterns only.

## Hubs to try every hunt (remember these)

| Hub | What it is | Recipe | Do not |
|---|---|---|---|
| `mcn.live` /camera/ | Webcam page. Newsletter is JSON next to the camera (Frank trained this). | `mcn_live_parish_page` | Do not treat the webcam as the bulletin. Do not pin a dated PDF. |
| `churchmedia.tv` | “View Our Latest Newsletter” on the livestream page. | `churchmedia_newsletter` | Do not pin `/newsletter/<token>.….pdf`. The token dies. |
| `mayo.ie` parish-newsletters | Mayo County Council hosts PDFs (Belmullet proved). | `http_scrape_newest_pdf` on the listing | Do not pin the `getmedia` GUID. PNG is not a PDF recipe. |
| `churchservices.tv` | Webcam. Sometimes a pointer to a real parish site. | Look for a newsletter on the same page; else keep the real site | Do not harvest the stream. Do not invent a PDF. |
| `/current-newsletter/` | Same path every week, redirects to this Sunday’s PDF (Naas / Kildare). | `permanent_redirect_document` | Do not pin the dated upload name. |
| `*.my.canva.site` | Printed weekly sheet as a photo on the Canva page (Ardboe proved). Own domain may redirect here. | `image_stack` `prefer=largest` on `img[src*="_assets/media"]` | Do not pin `/_assets/media/<hash>.png`. Do not pin `blob:` URLs. Accessibility text can miss the image. |
| Google Drive year folders | Parent “Parish Newsletters” stays; year folders get new ids each January (2026→2027→2028). Files `YY.MM.DD.pdf` (`26.10.25.pdf` = 25/10/2026). | Start on **parent** only; click folder named this year; pick dated row | Do not pin year-folder id. Do not pin `/file/d/` id. Do not read YY.MM.DD as DD.MM.YY. |
| Listing challenge hang | Predicted PDF found, then `_challenge_pin_against_listing` hangs on HTML bulletin index (Armagh/Termon). | `start_url` = the PDF itself + `predicted_dated_pdf` | Do not set `start_url` to `/parish-bulletin/` or `/bulletins/` when the challenge hangs. |

Kitchen-sink search (Google / Bing / Yahoo) stays in [`DIOCESE_HUNT.md`](DIOCESE_HUNT.md). That runs in cloud hunts, not on this 16GB laptop.

## 24/7

1. Sunday harvest on GitHub Actions (`harvest.yml` 14:00 UTC Sunday, i.e. 14:00 Dublin in winter, 15:00 in summer) still downloads this week's PDFs. This PC must not run a full harvest or mega PDF.
2. **Skip-parish hub scan** runs once a day, 03:20 UTC, 100 parishes (`recipe-brain-hunt.yml`). It commits only when a recipe or `site_patterns.json` really changes; its place in the list (cursor) is kept in the Actions cache, not in git. It only retries remembered tricks (MCN, churchmedia, mayo.ie, `/current-newsletter/`, WordPress media / newsletters). Unskip only after GET 200 + `%PDF` or JPEG + a date on the file. Wins are written into `parishes/site_patterns.json`. Facebook and diocese directory cards stay skip. Kitchen-sink Google/Bing stays in cloud hunts, not this scanner.

## Code

- Hints from a URL: `harvester/recipe_brain.py` `hint_for_url`
- Remember a win: `harvester/recipe_brain.py` `remember_win` → `parishes/site_patterns.json`
- 24/7 scan: `scripts/recipe_brain_hub_scan.py` + `.github/workflows/recipe-brain-hunt.yml`
- Scan cursor (next batch of skips): `parishes/recipe_brain_cursor.json` — saved in the Actions cache between runs; the committed copy is only the starting point
- Trainer catalog: `parishes/site_patterns.json` → `trainer_catalog`, generated into `extension/site_memory.js` by `scripts/build_site_memory_js.py`
- Hunt command (kitchen-sink, not 24/7): `docs/DIOCESE_HUNT.md`
