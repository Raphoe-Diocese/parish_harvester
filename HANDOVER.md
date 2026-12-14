# Handover — Parish Press / parish_harvester

Written 02/12/2026, updated 07/12/2026 by Claude (Frank's AI assistant) for a colleague joining
the project. Owner: **Frank Mc Neill** (digitaladmin@raphoepastoral.ie).

**Please read this file, `AGENTS.md` and `GAMEPLAN.md` before changing
anything.** Then, as you work, keep the **"What's happening" log** at the
bottom of this file up to date (see the last section) — Frank and Claude
both read it to know what you have done.

---

## START HERE — handover of 14/12/2026 (Claude; Frank ran out of credits): Job 1 part-done, Job 2 not started

Frank asked for this work on Monday 14/12 morning. Job 1 was started, using Sonnet helpers; Job 2 has not been started.
Everything for Job 1 is in **`scripts/recipe_fix/`**: `STATUS_14-12-2026.md` (one row per parish), `README.md`
(setup + method), `BRIEF.md` (the full helper brief), the scripts in `bin/`, the helpers' raw notes in `state/`,
and the 13/12 original recipes in `originals_13-12-2026.json` (to restore any of them exactly).

### Frank's rules for this work
Free tiers only. No emails or messages to parishes, dioceses or media without Frank's yes. Never scrape Facebook.
Never enter passwords or approve permission screens. Show dates as DD/MM/YYYY. Keep messages to Frank short and
plain. Be careful with his usage (he hits the 5-hour and weekly limits). Start agreed work straight away and size it
at agent speed, not human speed.

### Job 1 — fix the weekly-newsletter recipes of the 117 parishes that failed on Sunday 13/12/2026
State at handover: A-LATE 1, A-PASS 6, A-RESTORED 3, A-TESTING 17, B 39, C 42, NO-CHANGE 8, OPEN 1. Every change was saved to `main` as its own commit
("Recipe: <key> — A/B …", 14/12/2026). Check later commits with `git log origin/main --grep='Recipe: <key>'`.
- **Already came in on Sunday evening (no change):** Keash, Ferbane, Howth, Kilmoremoy (Ballina).
- **Method** (A = write a recipe that picks the newest issue; B = `"skip": true`, `"status": "inactive"`,
  `"reason": "Checked DD/MM/YYYY: <what you found, newest issue date>"`; C = site down/blocked → leave unchanged):
  `scripts/recipe_fix/BRIEF.md`. PASS = the parish's own newsletter, 13/12 issue or newer, date printed in the file.
  Max 3 tests per parish, then restore the original. Test on main with `run_tests=false`
  (4 unrelated tests are red since the 13/12 data). Never write "no this-week" / "not proved yet" in a reason.
- **To finish Job 1:**
  1. Check every **A-TESTING** run in the STATUS table: `scripts/recipe_fix/bin/check_run.sh <run> <key>`, then
     PASS / fix / restore. Notes: **Haroldscross, Hartstown, Huntstown, Lucan South** — their recipes are on main
     but their first tests ran the OLD recipe (a save mix-up), so test them from scratch. **Ballyfermot St Matthew's,
     Ballygall, Blakestown, Brackenstown, Clontarf St Anthony's, Coolock** were re-tested about 07:21 UTC, unchecked.
     **Malahide, Meadowbrook**: test 2 (with `parish_scoped_only` off) unchecked. **Bekan**: test 3 (prints the
     newest post) unchecked — if it fails, restore the original. **Clones**: v3 (longer timeouts) failed because the
     listing scrape found no PDF matching "uploads/downloads" — fix the pattern (files are
     `/uploads/downloads/Sunday 13th December 2026.pdf`). **St Mary's Portglenone**: v2 failed with
     ERR_HTTP2_PROTOCOL_ERROR. **Ballygall**'s start_url has 2026 in it (`/index.php/2026-newsletters/`) — add to the
     January year-in-URL list.
  2. Do the parishes marked **OPEN** (not checked yet).
  3. Re-check **Merrion Road** (marked B, but its home page shows "Weekly Parish Notices" as text for 13/12/2026 —
     consider an HTML recipe) and the **C** list (most were unreadable to WebFetch: http↔https redirect loops,
     robots.txt unreachable, Wix pages with empty bodies, Google Drive folders). The `fetch-check` workflow
     (`.github/fetch-check.txt`, see `docs/RUN_NOW.md`) reads sites from GitHub's runners and may get through.
  4. Report to Frank: newsletters found, parishes marked none online, how many still fail.
- **Two lessons from 14/12 (read before starting):** (1) WebFetch only opens a URL that came from your own
  WebSearch or WebFetch result. A typed URL sends Frank a permission request he can't answer, then fails with
  PROVENANCE_REQUIRED. So search first with the parish domain (`allowed_domains`), then fetch the result URLs.
  (2) Helpers that ran several saves at once got their commits mixed up. `bin/save_recipe.sh` now takes a lock,
  snapshots the file and checks the commit changes exactly that one recipe. Still run saves one at a time, with
  absolute paths. `bin/reconcile.py` compares what helpers meant to save with main.
- **Found on the way (for Job 2):** Emly's recipe is right but its 13/12 issue isn't online yet, and the status still
  says "ok" with the 06/12 file. Randalstown and Beechwood Avenue are the same: their newest issue is 06/12.
- **Rivermount (Greater Finglas):** the recipe picks the right weekly file (13/12), but `extract_bulletin_date` in
  `harvester/bulletin_freshness.py` reads its header "Vol.3 December 13th" as 03/12/2013 and rejects it as stale, so the
  original recipe was put back. Fix it in the Job 2 date reader.
- **After the 07:23 table:** Sruleen's new recipe failed 2 tests and its original was put back (13/12 issue is online,
  weekly PDFs — needs another try).

### Job 2 (this week, after Job 1) — not started
- Put the week's checklist at the top of GAMEPLAN.md.
- Fix the 4 red tests: `test_all_curated_files_in_repo_validate` (Clones' Christmas entry dates from 29/11) and
  three in `tests/test_raphoe_recall_2026_12_07.py`.
- Check Emly: it shows "ok" with its 06/12 file (see above).
- Teach the harvester to refuse leaflets, policies, forms, photos and diocese pages. Build one date reader that
  handles Tullylish's "%20" date and doesn't trust the `?bulletin_date=` stamp.
- Find real newsletter links for the 11 parishes held on 13/12 (Fossa, Ballyhea, Enniskillen, Eyeries, Killarney,
  Laragh, Kilenummery, St Colmcille's, Glenariffe, Cong, Curry) and for Loughlinstown.
- Smaller jobs: the Raphoe page whose address is a Google Drive code (drive-1m6sogz3de); sitemap.html linking a
  missing /search/ page; a privacy page (covering, or self-hosting, the Google fonts); the Readers.gs fixes; lazy
  loading for the diocese PDFs; the 4 Dependabot alerts.

---

## Latest update · 12/12/2026

**Checked on the live site.** On the main parish reader, a source link marks the matching searchable text and, where it can be matched uniquely, the passage in the original PDF. Both highlights stay until refresh; reopening the source link restores them. This was tested through the Elphin listing, not on every parish. The [10 December change](https://github.com/Raphoe-Diocese/parish_harvester/commit/36d36cff84f5a873b92409560b35ab0640b559b9) also separates the two Castleblayney notices and restores the Stamullen choir notice with its original parish web link (not a PDF). The Elphin concert corrections and those notices were checked on the live site. [Both Raphoe Christmas views](https://www.parishpress.ie/christmas/raphoe/) were rechecked for Kerrykeel at 9:30am Christmas Day and Donegal Town at 9pm Christmas Eve; both were present. The [national contact directory](https://www.parishpress.ie/directory/) was corrected for Al‑Anon, ALONE and Tusla, with exact contact matching, official links and a [regression test](https://github.com/Raphoe-Diocese/parish_harvester/commit/a5c28038e1c815879b882b4eb9087d368ab747e4). See the [live verification](https://github.com/Raphoe-Diocese/parish_harvester/commit/09d38dcfa30370ef46c37a6cc17a7b95474a9ffb).

**Tested or checked, but not finished.** The earlier entries below record the recurring pickup and date-check changes. The latest [PR #702 verification](docs/REVIEW_FINDINGS.md#12122026--live-verification-after-pr-702) confirmed nine bad destinations were held and 98 broken PDF destinations removed, not replaced. Gortahork and Kells advance issues were not served at the tested paths; verify the correct parish, printed date, PDF and OCR after Sunday's scheduled harvest. The pre-harvest replay found the 13 December Lucan South and Aghaviller issues and rejected Murragh & Templemartin's 6 December issue for 13 December. A replay does not prove unattended publication. The full CI run linked in the findings was not green.

**Still open.** The [findings](docs/REVIEW_FINDINGS.md) list what needs fixing or checking, including the Blanchardstown omissions, the clipped Ballon–Rathoe carol venue and Monaleen's conflicting date and PDF link. Some Christmas sources still point to a generic OCR panel or a PDF page rather than the exact passage. Leave uncertain entries out; do not send Christmas or events copy to local outlets this year. Keep new dated changes in the log below and close findings only with live evidence.

---

## 0. START HERE — handover of 07/12/2026 (02:15 Irish time)

Frank is handing day-to-day running to a colleague from 07/12/2026. This section is the current state;
the 03/12 section below it (0b) and sections 1–8 are background. The **dated log at the bottom** has the
detail of every change — read the entries from 05/12 onwards.

### Frank's rules (unchanged, plus new ones)
- **Nothing that costs money.** Free tiers only, no card anywhere. GitHub Actions are free (public repo).
- **No emails or messages to parishes, dioceses or anyone without Frank's yes.** New (06/12): **no parish
  emails at all before Monday 04/01/2027** (Frank brought it forward 07/12/2026) — the outreach decisions are on GAMEPLAN's January list.
- **Verify before calling anything done:** a recipe fix = a single-parish test harvest says ok; a site
  change = check https://www.parishpress.ie/ live. "Tests pass" is not done.
- Push straight to `main`: `git pull --rebase` → `python -m pytest -q` (check it really passed) → push.
  Bots push constantly. Add a dated entry to the log at the bottom every session.
- Facebook-only parishes stay parked; never scrape Facebook. Never print secrets. Never enter passwords or
  approve Google/GitHub permission screens for Frank — he does those. Dates for people: DD/MM/YYYY.
- **Search first** (Frank, 06/12): before calling a parish stuck, web-search "<parish> bulletin" — that found
  Monasterboice, Celbridge, Dungannon and Killorglin in minutes.
- **Helper AI agents on smaller models** (Sonnet/Haiku) unless the job needs the big one (Frank, 07/12).

### Where things stand (harvest week 06/12/2026, status 07/12 ~02:00)
| | |
|---|---|
| Parishes tracked | 1,335 |
| Found this week (`ok`) | **472** (454 at the Sunday 14:00 run; ≈382 the Sunday before) |
| Late (recipe works, parish hasn't posted) | 132 |
| Failing recipes | ~45 (replay failed 20, wrong file 14, timeouts/blocks 6) |
| "other" (no source / Facebook / no website) | 675 |
| Frank's Problems list (`parishes/needs_frank.json`) | 10 |

### What runs by itself (don't start these by hand unless something failed)
- **Sunday 14:00** full harvest → OCR → site deploy (`harvest.yml`, `deploy-pages.yml`).
- **Late pickup** (`late-pickup.yml`): Sun 18:40 + 21:40, and **Mon–Fri 09:30 + 15:30** (Tue–Fri added
  07/12). It re-harvests dioceses where the scanner (`batch-bulletin-discovery.yml`, 4x daily) found a
  this-week file. Manual run: `gh api -X POST repos/Raphoe-Diocese/parish_harvester/actions/workflows/late-pickup.yml/dispatches -f ref=main -f 'inputs[dioceses]=derry_diocese tuam_diocese'`
  (input = the evidence file stem: `parishes/<stem>_bulletin_urls.txt`).
- **Email-in** (Google Apps Script in digitaladmin@raphoepastoral.ie, project "Parish Press Uploader"):
  mail to **bulletins@raphoepastoral.ie** is labelled "Parish bulletins"; every 15 min the newsletter
  (PDF / Word .docx / photos / link / text in the email) is saved to the Drive folder "Uploaded by parishes"
  and harvested. New senders wait in the private sheet "Parish Press bulletin senders (private)" (Senders tab)
  until someone types the parish key next to them. Tested end to end 06/12 (Inver). See uploader/EMAIL_SETUP.md.
- **Parish uploads** (`parish-uploads.yml`, every 30 min) and the **Drive archive** (`archive-to-drive.yml`).
- **Arrival days** (07/12): `parishes/arrival_log.json` records when each parish's newsletter first appears
  each week; parish pages say "usually posts by <day>" for regular late posters (harvester/arrivals.py).

### Tools you will use every day
- **Start any job without the "Run workflow" button:** see `docs/RUN_NOW.md` - one table of every
  workflow, how it runs on its own, and which small file to push (e.g. `.github/run-now/site-health.txt`)
  to start it on demand. Midweek rule: late pickups on Mon-Wed evenings (19:10) are for the Sunday just
  published only; a newsletter dated for the coming Sunday is rejected (`PP_MIDWEEK_PICKUP`) and waits for
  Sunday's full harvest.
- **Can't reach parish websites from a dev box?** Use the `fetch-check` workflow: write
  `.github/fetch-check.txt`, commit, push; read `gh run view <id> --log`. Modes (scripts/fetch_check.py):
  `links` (URLs → links found), `scrape` (`LISTING | href,patterns | slug,patterns | YYYY-MM-DD` — runs the real
  scraper), `replay` (recipe paths; targets this week's Sunday or a `target: YYYY-MM-DD` line), `grep <regex>`,
  `wp-media`, `harvester-fetch`, `churchmedia-sweep`, `mcn-sweep <first> <last>`. Only fires when the file changes.
- **Test one parish** (proof a fix works):
  `gh api -X POST repos/Raphoe-Diocese/parish_harvester/actions/workflows/harvest.yml/dispatches -f ref=main -f 'inputs[diocese]=armagh_diocese' -f 'inputs[target_parish]=dungannon' -f 'inputs[run_tests]=false'`
  then look for the parish's ✅/❌ line in the run log. A single-parish test doesn't rebuild the diocese page —
  a late pickup does.
- **Recipes** live in `parishes/recipes/<diocese>/<key>.json`; evidence rows in
  `parishes/<diocese>_bulletin_urls.txt`. Types that work best: `http_scrape_newest_pdf` (listing page +
  `href_patterns`), `http_scrape_newest_html` (newest post, printed), `http_scrape_newest_images`,
  `mcn_live_parish_page`, browser `steps` with `click … pick_strategy: newest_dated` for JavaScript sites
  (Monasterboice, Celbridge). **Never pin a dated file** as `start_url` — pinned recipes go stale silently.
- **Frank's Chrome extension (Parish Trainer, v1.61.56)**: Problems tab shows only `parishes/needs_frank.json`
  (parishes we're genuinely stuck on, each with a reason). Add a parish only after real tries fail; a listed
  parish drops off when it comes back ok. Reading no longer needs Frank's GitHub key; sending does.
- `parishes/parish_status.json` must stay **compact and under 1 MB** (over 1 MB the extension shows nothing —
  06/12). All writers use `separators=(",", ":")`; a test guards it.

### In flight at handover (pick these up)
1. **False "missing" bulletins — done for Raphoe 07/12 (live: "22 of 26 found", was 17).** Fixed in the shared
   engine with tests: date-range bulletins ("4th–12th", "6 & 13") dated by the Sunday they cover; one-diocese runs
   no longer flip other dioceses' rows; the collated-PDF builder uses the harvest's date rules; Friday-posted files
   aren't refused as "unchanged" (`last_pdf_first_seen`); pre-week uploads fall back to the recipe; dates >14 days
   ahead ignored. Status ok 472 → 485. See the agent's 07/12 log entry. **Left:** Glencolmcille (its 5/6 Dec panel
   can't be captured yet — shows missing, honestly); Bekan, Durrow, Roscrea + some Dublin/Armagh ok-but-not-in-PDF
   (rebuilds were running — check); one-site failures kilmovee, clones, malinparish, parishofclaudy, bellaghyparish;
   wrongly "ok": glenariffeparish (October file), moyraverty (June Mass schedule) — fix these first.
   **Frank to decide:** Ardara's newest is "Sun 29th November" but its Mass list runs to 06/12 — it's now included
   (same rule as the harvest). Does last Sunday's paper count?
2. **Old Word .doc files must convert automatically** (Frank 07/12). Today: email-in sends `.doc` to "Check" and
   `harvester/parish_uploads.py` accepts only pdf/jpg/jpeg/png/docx. The harvest's
   `replay._convert_docx_to_pdf_bytes` already converts OLE .doc with LibreOffice (Charleville proves it). Do:
   accept `.doc` in UPLOAD_NAME_RE + `_docx_to_pdf`, save `.doc` in EmailIn.gs (`newsletterFrom_`) and the
   uploader (Code.gs TYPES/`looksLike_`: OLE magic D0 CF 11 E0), tests, then paste EmailIn.gs/Code.gs into the
   Apps Script project (Frank's account).
3. **Ardboe** moved to ardboeparish.com (Canva): bulletin = biggest portrait picture (hashed name, changes
   weekly). Build a "largest portrait image + printed date" picker.
4. **Six unclear stale parishes** (no files visible): Kinsale, Dromod, St Malachy's, Ballinlough, Tralee
   (Kerry page), Limerick cathedral (pinned fileID). Search first.
5. **New parishes to add** (on MCN with current newsletters, not on our list): Aclare (MCN 607), Kentstown (628).
6. Leads: Ballina (newsletter-66.pdf — no date in name), Ashbourne (liturgical names), Larne, Dromod.

### Waiting on Frank (don't build further until he answers)
- **Email address switch to bulletins@parishpress.ie** — decided 07/12: attach parishpress.ie to the existing
  raphoepastoral.ie Workspace; mail arrives in the bulletins inbox, goes out as bulletins@parishpress.ie. Frank's
  admin/DNS steps are in GAMEPLAN D1; then `EMAIL_ADDRESS` is a one-line change. Do this before any outreach.
- **Outreach** (first send Monday 04/01/2027, trial: Raphoe, Derry, Down & Connor): pilot size, follow-up gap, "remind me" reminders, website-safety note
  (uploader/EMAIL_REQUEST_DRAFT.md, SECURITY_ADVICE_DRAFT.md). Mailing list (344 checked addresses for missing
  parishes) is in the private sheet's "Mailing list" tab — refresh with `findParishEmails` first. Nothing sent.
- Sample parish pages (his parishpress.net Kilmacrenan / Pobal Chríost Rí / Iniskeel style) — placeholders, no
  priests' names until he says.

### January jobs (dated)
- Year-in-URL recipes: Charleville → /newsletters-2027/, Clonaslee → newsletters-2027.html, Killorglin
  `-2027.pdf` already added. Grep recipes for `2026` in `start_url`/`href_patterns` in the first week.

## 0b. Previous handover of 03/12/2026 (superseded by section 0)

Frank may run out of Claude credits soon. This section is for whoever picks
up next (a person or another AI agent). Everything below it is background;
sections 3–6 are a 02/12 snapshot and are superseded by this one.

### Frank's rules (non-negotiable)
- **Nothing that costs money.** Free tiers only; no card on file anywhere.
- **No emails or outreach** to parishes, dioceses, media or groups without
  Frank's yes. Do not hand out uploader links.
- **Verify on the live site** (https://www.parishpress.ie/) before calling
  anything done. Tests passing is not enough.
- **Don't wait.** Run items in parallel; don't hold work for Sunday/Monday.
- Push straight to `main` (approved); `python -m pytest -q` first; pull/rebase
  before pushing (bots push constantly). Add a dated entry to the log at the
  bottom of this file every session.
- Facebook-only parishes (~40): **parked by Frank. Don't re-propose** browser
  saving or Facebook widgets. Never scrape Facebook.

### Where things stand (harvest week 29/11/2026, `parishes/parish_status.json` 03/12 19:29 UTC)
| | |
|---|---|
| Parishes tracked | 1,312 |
| Found this week (`ok`) | **460** (441 at 13:36, 349 on 02/12) |
| Stale (old bulletin) | 112 (most: Dublin 16, Kerry 13, Down & Connor 13) |
| Failed | 399 · Skipped/parked 336 · Disabled 5 |

- A same-week re-harvest now **keeps** a parish's accepted newsletter instead
  of dropping it (a9f7c6f, f7f7ec1). With that fix in, ~45 more parishes are
  reaching the live pages tonight through late pickups. A single-parish test
  harvest does **not** rebuild the diocese page; only a diocese harvest / late
  pickup does. Check the next Deploy run and the live diocese pages.
- All 448 parishes with no known website were web-searched on 03/12; 17 of
  them now have this week's newsletter (`parishes/found_websites.json`, new
  recipes e.g. 2e9c098, e32a455).
- **Mayo**: Mayo County Council's page https://www.mayo.ie/en-ie/parish-newsletters
  carries 20 parishes' newsletters but runs about a week behind, so each
  parish's own site is being hunted first (site look ef4cf7c). Use mayo.ie only
  as a fallback.

### Priority 1 (Frank, 03/12): get the absolute maximum number of bulletins
Work these pools in this order (survey report:
https://claude.ai/artifact/GvJEaVRupuTQdd2FPfe3P8):
1. **~150 "placeholder" parishes** whose recipe only points at a diocese
   directory page, so they look failed/stale but really have no source yet:
   Cashel & Emly (41, cashel-emly.ie), Ferns (38, ferns.ie), Elphin (34) and
   Killala (18) (achonryelphin.ie cards), Armagh (11), Dromore (6). 73 pages
   were hand-found by web search on 03/12 (`parishes/found_websites.json`,
   commits 1ca4288, a28a81f) and the scanner swept them (4709da1): turn the
   finds into recipes, test, then late-pickup the diocese.
2. **336 parked/unknown (`skipped`)** — 296 of them last tested before
   November, so retest them; many will just work now.
3. **112 stale** — mostly Dublin, Kerry, Down & Connor (and Galway): recipe points
   at an old file or the site moved.
Tools (all run on GitHub, the cloud container can't reach parish sites):
push `.github/site-look.txt`, `.github/batch-discovery-now.txt`,
`.github/late-pickup-now.txt`, `.github/freshness-probe.txt`,
`.github/webcam-dig.txt`; or dispatch `late-pickup.yml` with `dioceses`.
WebSearch in "extended" mode finds far more parish pages than "standard".
Plain-http parish sites must be harvested too ("blocked" usually means our
fetch was too strict).

### Switched on / working
- **GoatCounter stats**: variable `GOATCOUNTER_CODE` + secret
  `GOATCOUNTER_API_TOKEN` set; `weekly-stats.yml` runs Monday 08:15 Dublin and
  writes to branch `ops-reports` → `weekly-stats/` (proved run 47112424042:
  287 visitors 26/11–02/12). Meaningful from 14/12.
- **PDFs on free Cloudflare Pages** (GAMEPLAN C2): secrets
  `CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_API_TOKEN` added 03/12 13:33. Deploy
  47117124344 (13:35 UTC) moved 440 PDFs (356 MB) to
  https://parishpress-files.pages.dev and repointed 4,552 links; HTML stays on
  GitHub Pages. `live-pdf-check.yml` (abacde8) run 47117834495 **passed**
  (PDFs load from the Cloudflare files site). Watch the next Sunday deploy.
- **Google Search Console stats**: Frank enabled the Search Console API in
  Google Cloud project parish-press (724337934493); Google search figures now
  flow into the Monday report (week to 02/12: 282 clicks, 14,303 impressions;
  d2684a4).
- **Parish uploader** (GAMEPLAN G): Frank set up the Apps Script on
  digitaladmin@ (archive shared drive id 0AMAcHPJZZPKVUk9PVA, setup "Ready",
  deployed as a web app); its `/exec` URL is in `docs/upload/config.js`
  (49ea7d7), with `uploader-check.yml` as a probe. Next: one test upload for a
  Raphoe parish, then check the re-harvest and live page. **Links are NOT
  handed out to parishes** — outreach stays parked until Frank says so.
- **Archive to Google Drive**: job `archive-to-drive.yml`, layout Diocese > Parish > dated newsletter + text.
- Tests: 1,450 passed locally at 13:50. CI run 47114708222 (13:20 UTC) had
  4 failures in `tests/test_vision_reader_limits.py` that pass on current
  main; confirm the next "Run tests" run is green.

### Open — waiting on Frank (don't build further until he answers)
| Item | What Frank needs to do / decide |
|---|---|
| Reader email alerts (pick a route) | Recommended: one Google Group per diocese in Frank's nonprofit Workspace (plan: https://claude.ai/artifact/UHL6CqsoNrFJtTcsU6inC3). Waiting on Frank's pick. DNS is at Blacknight; parishpress.ie has no email today, so Google MX/SPF/DKIM can be added freely. Subscriber lists must never be committed (repo is public). |
| Pages for parishes without a website (GAMEPLAN F) | Plan only; waiting on Frank's example pages. |
| Rename "mega bulletin" → "Diocesan Weekly" | Waiting on Frank's yes. |
| Parish Trainer list | ~4–5 parishes need Frank in the trainer (Monasterboice, Charleville, Lucan South, Doonbeg so far). |
| Repo history clean-up (GAMEPLAN C) | Needs a date from Frank (rewrites history; `.git` ≈1.2 GB). |

### Background work that keeps itself going
Sunday harvest (`harvest.yml`) → late pickup → OCR queue → deploy, all on
GitHub Actions. OCR readers are free (Gemini → Groq → OCR.space); watch
`Bulletins/ocr_quota.json` if pages come out unread.

### If you are not Claude
Read `AGENTS.md` and `GAMEPLAN.md`, then the newest entries in the log at the
bottom of this file. Use the `gh` CLI for runs and logs. Leave all sign-ins,
payments and messages to outside people to Frank.

---

## 1. What this is

A volunteer, **zero-cost** project. Every Sunday it collects the weekly
newsletter (bulletin) of every Catholic parish in Ireland it can find,
stitches each diocese's bulletins into one "mega" PDF, reads the text (OCR)
and publishes it all at **https://www.parishpress.ie/** (GitHub Pages, `docs/`).

Pipeline:

```
recipes (parishes/recipes/<diocese>/<key>.json) + evidence rows
(parishes/<diocese>_bulletin_urls.txt)
  → harvest.yml  (25-diocese matrix + stitch, or one diocese, or one parish)
  → Bulletins/report.json + parishes/parish_status.json  (truth for "what's wrong")
  → docs/mega_pdf/<diocese>_mega_bulletin.pdf
  → ocr-bulletin.yml  (text, per-parish pages split from the diocese OCR)
  → deploy-pages.yml  (adds stats, sitemap, Christmas pages, titles, share)
  → parishpress.ie
```

## 2. Ground rules (Frank's — do not break)

- **Zero cost, always.** No service that needs a card on file or can bill.
  Free tiers only (Gemini free, Groq free, OCR.space free, GoatCounter,
  GitHub Pages). If something would cost money, ask Frank first.
- **No outreach yet.** Frank: "not ready for primetime". No emails or
  messages to parishes, dioceses, media or groups until he says so.
- **Don't say "done" without checking the live site** (`AGENTS.md`). Tests
  passing is not enough: check the generated `docs/` files and the live URL.
- **Dates shown to people: DD/MM/YYYY.** JSON keeps ISO dates.
- **Mega PDF is core** — never turn it off.
- Three lists only: `AGENTS.md` (product order), `docs/WEBSITE_OCR_BACKLOG.md`
  (website/OCR), `GAMEPLAN.md` (everything else). Don't start a fourth.
- Commit to `main`; push with `git -c push.negotiate=true push origin main`.
  Bots push to `main` constantly — pull/rebase before pushing.
- Tests: `python -m pytest -q` (≈1,355 pass, ~40 s). Since 02/12 they no
  longer write into `Bulletins/` or `parishes/retry_queue.json`; still check
  `git status` before committing.

## 3. Where things stand (02/12/2026, harvest week 29/11/2026)

| | |
|---|---|
| Parishes tracked | 1,318 |
| Found this week (`ok`) | **349** (was 322 on 30/11) |
| Stale (old bulletin) | 201 (was 234) |
| Failed | 406 · Skipped 347 · No evidence row 10 · Disabled 5 |

OCR for all 25 dioceses ran after the 01/12 re-harvests (OCR runs finished
02/12 03:49). Live site published.

## 4. What was done 30/11 – 02/12 (Claude)

Harvest / freshness
- **Freshness trap fixed**: the date check used to judge a fresh download by
  the *old saved copy* `Bulletins/<key>.pdf`, so a parish once "stale" stayed
  stale for weeks. Now only this download is judged. Re-harvest of 8
  dioceses recovered Buncrana, Carndonagh, DMA, Borrisokane, Tawnawilly,
  Mullingar, Carrickmacross, Enniskillen, St Brigid's Belfast and more.
- Split years ("29th November 202 6" read as 2020 — Straide) mended; a
  printed year that is exactly last year (Ballymoney's typo) accepted only
  with three proofs (dated file address + this year mentioned). Both now ok.
- **Duplicate-page guard**: one website page printed for many parishes (37
  Meath "bulletins" were the diocese homepage) now goes to `failed`.
- Late pickup (`late-pickup.yml`): harvests dioceses **one at a time**
  (parallel runs could not push), takes a hand-picked list
  (`dioceses` input), hands OCR to the **OCR queue** (`ocr-queue.yml`), which
  runs OCR one at a time and passes leftovers to a fresh run before its
  time limit.

OCR
- Readers for scanned pages, in order: **Gemini Flash-Lite** (free, ~15/min,
  500/day — paced 5 s/page, waits out per-minute limits) → Groq → GitHub
  Models (broken: answers "OK", switches itself off) → **OCR.space** (free
  key, last resort; its line breaks are rejoined into paragraphs).
- A reader that is out for the day is switched off for the rest of the run.
- Mistral and OpenAI keys removed (no credit). Born-digital pages (≈85%)
  are read straight from the PDF, free.
- **Tool:** `ocr-provider-test.yml` — push `.github/ocr-provider-test.txt`
  to test any reader on one page in ~2 minutes.

Website
- **Visitor stats**: GoatCounter (cookie-free) on every page —
  https://parishpress.goatcounter.com (Frank's login). Counts PDF opens,
  searches, shares, links out. Frank's IP ignored.
- **Google Search Console** verified (file `docs/googlec15831f07604e4bd.html`
  — never delete) and **Bing** verified (meta tag in
  `scripts/build_search_files.py` — never remove). `sitemap.xml` +
  `robots.txt` written at every deploy (1,595 pages).
- **Christmas pages** `/christmas/` + `/christmas/<diocese>/`: Christmas
  Masses, services and events from this week's newsletter text, rebuilt every
  deploy, 22/11 → Baptism of the Lord.
- **Advent/Christmas touches** (`docs/assets/season.js`): violet + Advent
  wreath, then gold star "Nollaig Shona Daoibh"; on and off by the Church
  calendar automatically.
- Search-friendly page titles, descriptions, WhatsApp/Facebook previews, and
  a small **Share** button on parish pages.

Diagnostic tools added
- `freshness-probe.yml` — push `.github/freshness-probe.txt`
  (`target:` / `keys:`) to see how the date reader judges a parish's current
  file, line by line. Read-only.
- `run-reports.yml`, `discovery-probe.yml`, `late-pickup.yml`, `ocr-queue.yml`.

## 5. Known open problems (start here)

1. ~~Arklow → `no_evidence`~~ — fixed 02/12 (81b0f10f: OCR committed an older
   `report.json` over main). Arklow ok and live on the Dublin page 02/12.
2. `drive-1rjeey-ayy` (a Google Drive parish) still `stale 13/09/2026`.
3. ~~OCR is slow~~ — 02/12 (b724bb79, 6b929782): unchanged dioceses are
   skipped (`Bulletins/ocr_done.json`; force a full re-read with the
   `force_all` input or `force: yes` in `.github/ocr-now.txt`), page building
   ~10x faster. A first full run is still ~50 min, now mostly real AI work
   (Gemini page reads, events).
4. Gemini's free daily allowance (≈500) is shared with events extraction —
   watch `Bulletins/ocr_quota.json`.
5. GitHub Models returns plain "OK" instead of JSON — parked.
6. Repo is large (`.git` ≈1.2 GB, `docs/` ≈560 MB). Plan in GAMEPLAN C/C2:
   stop committing PDFs, archive to Frank's free nonprofit Google Drive or
   OneDrive (**Frank hasn't chosen which**), split mega PDFs into ≤20 MB
   volumes.

## 6. What's next (from GAMEPLAN.md)

1. Prove Sunday 06/12's full harvest + late pickup end to end (counts, OCR,
   live pages). Check Arklow comes back.
2. Find more bulletins (GAMEPLAN E): evidence rows for Ballinteer, Roslea and
   the other `no_evidence` parishes; recipes with hard-coded dates; merge
   `harvester/site_discovery.py` into the batch scanner.
3. Speed up OCR (item 3 above).
4. Weekly stats line in the Sunday report (GoatCounter + Search Console) once
   there are 2 weeks of figures.
5. Repo size / archive / mega volumes (GAMEPLAN C, C2) — Frank chose
   Google Drive on 02/12; archive job built and proved. PDFs to free
   Cloudflare Pages built 03/12, off until Frank adds `CLOUDFLARE_ACCOUNT_ID`
   + `CLOUDFLARE_API_TOKEN` (GAMEPLAN C2).
5a. **Priority (Frank 03/12):** exhaust every way of finding newsletters
   before any emailing of parishes; uploader and outreach come after
   (GAMEPLAN "Priority"). Generated pages for parishes without a website:
   plan in GAMEPLAN F, waiting on Frank's example pages.
6. Later: community events page, community podcast (Frank's plans).

## 7. Secrets and settings (names only)

Repo secrets: `GEMINI_API_KEY`, `GROQNOV2026`, `OCR_SPACE_API_KEY`,
`GDRIVE_SERVICE_ACCOUNT_JSON`, `GDRIVE_ARCHIVE_DRIVE_ID`, a GoatCounter API
token (weekly-stats.yml accepts several names, see GAMEPLAN A4), later
`CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_API_TOKEN` (GAMEPLAN C2).
Repo variable: `GOATCOUNTER_CODE=parishpress`. GitHub Models use the
workflow token (`models: read`). Never print secret values in logs or chat.

## 8. Browser work — how it was done (and how to do it)

Most work needs **no browser**:
- GitHub: the `gh` command line with the repo token (runs, logs, pushes).
- Checking the live site: a web-fetch tool, or the deploy logs.
- Anything that must reach outside websites (parish PDFs, OCR readers): the
  diagnostic workflows that run on GitHub's machines and print to the log —
  `freshness-probe.yml`, `ocr-provider-test.yml`, `discovery-probe.yml`
  (push their `.github/*.txt` file to start them).

Only Google Search Console and Bing Webmaster Tools needed a browser
(01/12/2026). Claude used **Frank's own Chrome** through the **Claude in
Chrome** extension:
1. It acts in new tabs in Frank's real Chrome, with his existing sign-ins —
   not a separate browser. Chrome must be open with the extension connected.
2. Each new site asks Frank's permission the first time; if clicks do
   nothing, it is usually waiting for that approval.
3. Sign-ins and account-choice/approval screens are left to Frank — the agent
   stops there and never types passwords.
4. After a redirect to another site (e.g. bing.com → accounts.google.com),
   look again at which tab/site you are on before the next action.

**Not Claude?** (Cursor, ChatGPT, …) Claude in Chrome is not available to
you. Use your own browser tool (a Playwright/browser MCP server, or Cursor's
built-in browser), or do it the way most work here is done: `gh` + the probe
workflows, leaving sign-ins and approvals to Frank.

---

## What's happening — keep this log going

### 14/12/2026 — Live checks and proposed holds

[231 reader checks and evidence](audit/2026-12-14/Live-bulletins.md). No broken local links on the 158 missing-file readers. Four unusable files and one old issue among 73 warnings. The branch tests exact copies for the 13/12 build only. Verify after Release restoration. Feedback remains off and the viewer still fetches the entire Raphoe PDF before drawing it.

### 14/12/2026 — Sunday check repairs for review, not live

- Branch `repair/sunday-checks` starts at aa321968. The original eight local failures concern weekly data replacing test inputs and changed recipe decisions. No recipe reactivated. Lucan South uses the new listing. St John's Falls Road and Dromahair tests exercise actual link selection. Eight Armagh source holds are tested alongside eight active recipes.
- A generated no-bulletin marker now prevents Christmas and weekly listings from relying on an old success flag. The 13/12 checkout had 20 such OCR pages, including Charlestown and Portaferry where seven Christmas checks failed. Check again on the final staged site after Release restoration. A matching PDF heading and separate town with a neighbouring service (Randalstown) now require review. No date override.
- Raphoe compares the 06/12 hand-read key with the 22 sets of paragraphs from 8210536e, using the same thresholds. 85/91 events, 36/36 Christmas times, one extra candidate. These figures measure the historical test only.
- Christmas validation uses the harvest date for public pages. The strict check against the 06/12 archive used the parish OCR, PDFs and issue files from 8210536e. Review receipts in tests/fixtures/christmas_review_receipts.json record 483 unchanged parish decisions including one later Kells review. New or edited rows require strict validation. Never regenerate receipts from unverified changes. Stamullen has its own native-source check.
- Visually checked the flagged page-one entries in Donore Avenue (2), Shankill (9) and Monasterevin (7). Kells page 1 in aa321968 prints 13/12 and Holy Hour with Confessions on 21/12, 7–8 pm. Updated the review and confirmed the page-one PDF link. Donore Avenue's ambiguous Christmas Day time remains held.
- Repeat the public check with `python -m scripts.check_christmas_curated --site docs --today 2026-12-13 --public-status parishes/parish_status.json`. Zero errors, 143 carry-over warnings without a local older source. For a separate local replay I restored all 143 older sources from 8210536e in a temporary site (one paragraph per line in each dated issue text plus corresponding PDFs where required). This exposed three wrong-week source comparisons in the Coole and Milford entries. The checker now verifies each focus against the cited issue, still rejects duplicate matches and passes the replay with zero errors. This verifies source correspondence only. Only 29 of 143 headings produced 06/12 from the automated masthead check, leaving 114 needing printed-date proof. The actual deployment still needs archive-link verification. Ballycroy was also withheld by the no-bulletin check. The checker and feedback drafts remain separate and unmerged. No deployment, messages or office outreach.

### 14/12/2026 (morning) — Job 1 recipe fixes part-done; handover (Frank approved, Frank out of credits)
- Claude worked the 117 parishes that failed on 13/12 with Sonnet helpers: each parish saved to main as its own
  "Recipe: <key> — A/B …" commit; A recipes test-harvested on main. State, method and scripts: `scripts/recipe_fix/`.
  What's left is in the START HERE section at the top of this file.

### 13/12/2026 (evening) — After the harvest (Frank approved)
- **Meath not checked:** its diocese job failed at "Install Playwright browsers", so all 61 Meath parishes were `no_evidence` (27 had a newsletter on 06/12). Fixes: `harvest.yml` now tries the Playwright install three times; `scripts/late_pickup_dioceses.py` now re-harvests every `no_evidence` parish in the Sunday late pickup. Meath re-harvested by hand the same evening.
- **Withheld from the 13/12 edition** (`scripts/withhold_misfiled_kerry.py`, incidents now carry their own `issue`): Sutton (the diocese's Child Safeguarding newsletter), Kilmore & Killyleagh (media permission form), Edenderry (parish logo, matched by file), Dromore/Clogher (June 2026 jubilee invitation picture, matched by file). Recipes left on: next week's newest file may be the real newsletter.
- Iskaheen was a false alarm: its newsletter opens with a safeguarding notice box.
- Red tests on main since the 13/12 data (not from these changes): `test_all_curated_files_in_repo_validate` (Clones), and three in `tests/test_raphoe_recall_2026_12_07.py`. Look at them Monday.

### 13/12/2026 (12:30, before the 14:00 harvest) — Wrong documents held (Frank approved)
- Held 11 recipes whose link picked a non-newsletter on 06/12 (Fossa June issue, Ballyhea bishops' leaflet, Enniskillen Mass-times sheet, Eyeries blank document, Killarney Holy Week 2025, Laragh 2023 Lenten programme, Kilenummery Novena flyer, St Colmcille's (`st-colmcilles`) Holy Week, Glenariffe All Saints, Cong Christmas 2025, Curry 2013 photo). Each needs its real newsletter link plus a test harvest before switching back on.
- Left on: Ashbourne (real newsletters, one was old), Aughadown + Castlehaven (West Cork family-of-parishes newsletter FOP-26-12-06 — check Monday whether it is theirs).
- `scripts/site_text_fixes.py`: checked-by-eye word list (Roofing, Máirtín, Trócaire…) and maths ordinals ("$6^{\text{th}}$" → 6th).
- Known red test since 13/12 00:00: `test_all_curated_files_in_repo_validate` (Clones Christmas entry dated 29/11 is now older than two Sundays). Deploy mode of the check still passes; re-curate Clones from its 13/12 newsletter tonight.

### 12/12/2026 (night) — Amateur-mistake sweep of the live site (Frank approved all fixes)
- **Borrowed dates:** 9 Cashel & Emly diocese cards were dated by the diocese home page's newest news post (21/07/2026), and 6 Kildare & Leighlin cards by the diocese's Safeguarding Sunday leaflet (15/11/2026). All 15 recipes skipped with reasons; they now sit under "No newsletter online". Cause of the Cashel 9: the 13/11 Cursor "unskip missed-week" batch.
- **Loughlinstown:** its 2021 Social Media Policy was published as the newsletter. Withheld from the 06/12 edition (`scripts/withhold_misfiled_kerry.py` incident) and recipe skipped until the real newsletter page is found.
- **Diocese links:** parish/holding pages linked to `/dioceses/<folder>/` (e.g. `cork_and_ross`), a 404 for 7 dioceses (171 pages). Fixed in `scripts/add_holding_pages.py` and at deploy by `scripts/site_text_fixes.py`.
- **Joined letters:** text pages read "Parish Oĸce", "ConĮrmation". `scripts/site_text_fixes.py` fixes them at deploy (ĸ/Į always; other odd letters only when the word is known from other newsletters, so names stay).
- **Wording/email:** "We haven't found a newsletter online for these parishes yet."; bulletins@parishpress.ie is a mailto link on diocese pages.
- Still open (next week): the other 14 wrong matches from the audit; a proper search for the Cashel & Emly / Kildare & Leighlin parishes' own newsletters; ligature fix at the text-extraction source.

### 12/12/2026 (evening) — Branch `site/dec13-reader-fixes`: reader fixes held until after the 13/12 14:00 harvest (Frank approved)

- **Not live yet. Do not merge before Sunday 13/12's 14:00 harvest has published.** Four commits on the branch: (1) home page intro + Find your parish button + A–Z diocese links (`scripts/site_header.py` WELCOME and `harvester/site_builder.py`); (2) four unproven Christmas items moved to `held` (Rathowen confession, Cookstown confessions, St Joseph's Limerick, Sutton penitential service); (3) checked Christmas times from an earlier issue of this season now stay, labelled "(from the DD/MM/YYYY newsletter)" with "This week's newsletter may have changes" (held items, hash mismatch and other-year reviews still rejected; `scripts/check_christmas_curated.py` checks carried items against the old issue's text where saved, else warns; proof link = saved issue PDF, else the parish's public Drive archive folder, else the parish page); (4) What's on shows whole sentences only (OCR lines rejoined, unfinished/cancelled/postponed/booked-out notices dropped, Source text link starts at the notice).

### 12/12/2026 (afternoon) — Contacts directory: regular, useful contacts only; basic contacts for every parish (Frank)

- Frank (screenshot of Cashel & Emly contacts): parishes with no data need telling apart, but every parish should at least show its parish office, St Vincent de Paul and Facebook page; contacts were posted twice; some were for temporary projects that go stale. Then (13:23): no quoted newsletter text — just the contact and a short "Source" link to the current newsletter, more professional; regular contacts handy for people, nothing for one-off or temporary events. (13:24): links open in a new tab; counter him if he's wrong.
- **Every parish box now:** a status line ("Newsletter contacts · last printed DD/MM/YYYY", or "No newsletter read yet — basic contacts only", greyed in the parish list), links (this week's newsletter, website, Facebook, diocese page — all new tab), then **Parish office** and **St Vincent de Paul** always, then other regular contacts by category. Each row: name, links, one line "Source: newsletter · last printed DD/MM/YYYY" (newsletter link = the parish's current newsletter page). No quotes, no "About:" lines.
- **St Vincent de Paul:** the parish's own conference if its newsletter prints one, else the SVP regional office for the diocese (one region: shown in the parish box; several: link to "St Vincent de Paul regional offices" at the top of the diocese page). Eight regional offices with counties, phone and email in `SVP_REGIONS` (svp.ie pages for North West, Mid West, North East & Midlands, North; West/South East/South West from Roscommon Co Co's SVP sheet; East 01 855 0022 from the HSE July 2025 list — the Roscommon sheet says 01 819 8406, so East is the one to re-check). Also listed on /directory/.
- **Parish office from official pages:** new `scripts/find_parish_office_contacts.py` + workflow "Find parish office contacts" (Tuesdays 03:23 UTC, by hand, or push `.github/find-office-contacts-now.txt` on any branch). Reads each parish's diocese card (without the site header/menu/footer) and own website (+ up to two contact pages) in Actions and writes `parishes/parish_office_contacts.json`. Dropped: cards shared by several parishes, anything on 3+ parishes' cards or 3+ websites (diocese office, webcam company), another parish's own email domain, schools, fax, hotels. Shown as "Source: diocese website · checked DD/MM/YYYY". **First run 12/12/2026 on the PR branch** (run 48981388997, ~8 min): 1,220 parishes, 1,177 pages opened, 997 with a phone or email (Cashel & Emly 46/46, Kerry 53/53, Dublin 185/194; weakest Killala 5/22, Kilmore 6/15, Ossory 14/42, Ardagh 13/33 — their cards/sites carry few numbers). In the directory a parish shows at most 3 phones + 2 emails from these pages, parish office first, then priests; an email printed on the same line as a named number takes that name; schools, principals, Accord, cookie notices, Tusla and addresses/place names as labels are filtered. Five-digit local numbers (062/063/067/068/069/058, e.g. Tipperary 062 52727) are now read. **Merged 12/12/2026** (PR #722, merge `e1dc333`; Pages run 48982856636 success; live check of /directory/cashel-and-emly/: "46 parishes: 5 with contacts from their newsletters, 41 with basic contacts only", Killenaule/Thurles/Tipperary show diocese-website office numbers and SVP Mid West, no Fair Deal / Mary's Meals / Gaza / Dunmanway / Buncrana / Alice Teehan). The first run on main (48982856648) found Tipperary's 062 52727 but came back empty for 56 Dublin cards (dublindiocese.ie busy with 8 parallel requests) — follow-up: at most 2 requests per site with a 0.5 s pause, and a page that opens but shows nothing keeps the parish's last good result (`merge_runs`); the 57 emptied parishes were restored from the branch run. **Live-proved 12/12/2026 ~14:20** after PR #723 (merge `fc9732b`, Pages run 48984022637 success): /directory/dublin/ "194 parishes: 70 with contacts from their newsletters, 124 with basic contacts only"; Balbriggan "Parish office ☎ 01 8412116 ✉ balbrigganparishoffice@gmail.com · Source: diocese website · checked 12/12/2026"; /directory/cashel-and-emly/ Tipperary "Tipperary Parish Office ☎ 062 52727 ✉ secretary@stmichaelsparishtipperary.ie", Archdeacon Eugene Everard PP 062 51536, SVP Mid West; no quoted newsletter sentences.
- **Regular contacts only:** dropped if the notice or the name beside the number is an event, appeal, ticket sale, project, small ad (tickets, concert, talk, appeal, donations, Christmas, raffle, quiz, reroofing/restoration, project, pilgrimage, conference, weekend, hotel, sponsor, lost/found, trades …) or carries a calendar date (except parish office, priests, diocesan, helplines; safeguarding never). Clubs, groups and web links must be printed in 3 different weeks; core contacts (office, priests, SVP, safeguarding, food banks, helplines, diocese) after one. Nothing not printed for 6 weeks (10 for safeguarding/helplines/SVP/food) before that parish's newest newsletter. "Other" (no idea what it's for) is no longer listed on parish pages; the national list keeps helplines and services only, with Samaritans, Towards Healing, Women's Aid, SVP freephone/donations, Accord and Anam Cara named by the provider (`KNOWN_NATIONAL`).
- **No double posting:** one line per name per parish (phone, email, web together); an OCR misread of a number (one digit off in another week, or the same notice with another number) or of an email (a letter or two off, or the front cut off at a line break) is listed once — the reading printed most. Diocese-wide/national lines only merge numbers from one notice.
- **No other parishes' contacts:** an email or link on another parish's own website (e.g. parishcentre@thurlesparish.ie under Killenaule) is dropped; an address on a parish's own site goes to that parish; a label that is just another parish's name is replaced. Junk labels ("Hours) for Killenaule and …", "Contact 0504 – 35772", "Glasreer, Pree D1 ESTE", "FR. Moladh duit…", "Donegal Town, Co. Donegal", "Sincere thanks") are not shown; "Parish email address" → "Parish office"; "To Book A Baptism" → "Baptisms".
- Local build from the stored archive: 1,322 parishes, 473 with newsletter contacts. Cashel & Emly (screenshot): Killenaule shows Parish office (killenauleweb@gmail.com; Majella Walsh 086 0658310), SVP Mid West 061 317 327, Malcolm Ryan — Baptisms; Fair Deal talk, Mary's Meals, Gaza fundraiser, reroofing tickets, Dunmanway/Buncrana links, Thurles email and duplicate Alice Teehan numbers gone. Tests: `tests/test_contact_directory.py`, `tests/test_find_parish_office_contacts.py`, `tests/test_verified_public_contacts.py` (fixture printed 3 weeks; "unrelated" row renamed to a helpline so it stays national).
- Pages deploy now also starts on `scripts/contact_directory.py` / `parishes/parish_office_contacts.json` pushes and after "Find parish office contacts" (workflow_run). **Not live yet** — needs push, PR, merge and the live check.

### 11/12/2026 (night) — Parish contacts directory (Frank)

- Frank: turn the parish and diocese-wide contact details in the newsletters into directories, links in new tabs, nothing repeated; include SVP, food banks, bingo, bowls, Men's Sheds and similar; look back through the archive too. **New:** `scripts/contact_directory.py` reads the text versions (`bulletins/<diocese>-<date>-ocr.html`), finds phone numbers, emails and web links with a name (heading above, "contact Mary on…", or the line above), sorts them into categories (Safeguarding, St Vincent de Paul, Food banks, Support & helplines, Sheds, Older people, Bingo/cards/bowls, Youth & schools, Choirs & music, Health, Community groups, Church groups, Diocesan offices, Priests, Parish office, Other) and writes `/directory/` (national helplines printed in 3+ dioceses, listed once) and `/directory/<diocese>/` (Diocese-wide, then each parish). Web links open in a new tab; tel/mailto open the phone/mail app.
- **No repeats:** a contact is diocese-wide only if 3+ parishes printed it in the *same* week's file (2+ for safeguarding/diocesan/helpline words). Old OCR pages sometimes filed a page under the wrong parish header (e.g. Milford's email under 9 parishes across Sept–Oct); a misfile moves text, it doesn't copy it, so same-file counting is safe. Parish-only contacts go to the parish that printed them in the most weeks (latest wins a tie). Contact-file website/Facebook/diocese-card links head each parish and aren't repeated below.
- **Archive:** 695 old diocesan OCR pages recovered from git history (daily snapshots of `docs/bulletins/`, Aug–Dec); 671 had parish headers and were read (the 24 Derry/Down & Connor/Raphoe pages from August without headers were skipped — can't tell whose contacts they are). Stored in `parishes/contact_directory.json` (~9 MB). The OCR workflow now adds each week's contacts to it before its commit; the Pages deploy builds `/directory/` from it plus the current week (step before the footer, so header/recolour/sitemap apply). Menu gets "Contacts". Every row shows "last printed DD/MM/YYYY" and the page says numbers may be out of date or misread.
- Frank (23:17): "no good having contact details if we don't know what it's about". Every row now shows a name (heading, "contact Mary on…", line above), an "About:" topic taken only from the same notice's heading/title (never borrowed from the notice above), and the newsletter sentence quoted (sentences re-joined across OCR line breaks). A contact with no name, topic or explaining sentence is dropped. Only plain listing lines with the same name merge into one row.
- **Live-checked fix (PR #712, 12/12/2026 00:00):** the first live look showed Bruckless's "St Vincent De Paul Bruckless/Dunkineely" next to a Fatima pilgrimage booking number. Causes and fixes in `scripts/contact_directory.py`: (1) a later sighting with no name kept the old name but took the new quote — name, About and quote now always come from the same sighting; (2) "Call Damien on…" was missed because the verb match was case-sensitive — verbs now match any case; (3) the About topic could be borrowed from the notice above — the scan now stops at a line ending a sentence or holding another contact; (4) IBAN/BIC/account digits were read as phone numbers — skipped; (5) quotes re-join OCR line breaks (lowercase/`&` start, connector word at end, or a line over 70 characters) and keep the earlier sentences that say what the notice is (up to ~230 characters). Only plain listing lines with the same name merge into one row; a notice keeps its own row. Labels starting lower-case ("to register WhatsApp") and Eircodes are no longer used as names. `parishes/contact_directory.json` rebuilt from the archive.
- **Deploy note:** a change to `scripts/` or `parishes/` alone does **not** start the Pages deploy (its push paths are `docs/**`, `mega_pdf/**`, `extension/**`, the workflow file). After merging such a change, run "Deploy Parish Press to GitHub Pages" by hand (done: run 48900206612, success). Pages/CDN caching can show the old page for ~10 minutes — check with `?v=2`.
- **Live-proved 12/12/2026:** https://www.parishpress.ie/directory/raphoe/ shows "Updated 11/12/2026", no "Bank details" rows, Bruckless SVP 087 3426068 "Confidential contact number…", Annagry Parish Child Safeguarding Liaisons with About lines, Diocese-wide Designated Liaison Person / Garda / Tusla. All 26 diocese pages built: every row has a name, an About line or a quote.
- Known limits: labels are heuristic — the Fatima booking number shows "Philip Kemmy" under "Spiritual Directors" (the notice says call Damien; the quote makes it clear); a few labels are only a place ("Killybegs", "Donegal") or a job title with no quote; contacts may be out of date (each row shows "last printed"). One-off uncategorised archive contacts printed in only one week more than 5 weeks ago are dropped as noise; "Other" is folded away. Tests: `tests/test_contact_directory.py`.

### 12/12/2026 — Amalgamated / joint-newsletter parishes shown once (Frank)

- Frank: "some parishes are amalgamated and you haven't done your homework". Checked against the dioceses' own lists (Derry's Christmas 2025 Mass-times table and clergy directory, Raphoe's "Areas covered" table, Dromore, Ossory, Cork & Ross, Kilmore and Dublin parish lists, Kildare & Leighlin cards, W&L "St Carlo Acutis Parish Pastoral Area" news). Fixed:
  - **Same parish listed twice:** Derry Lifford = Clonleigh, Garvagh = Errigal (its card links errigalparish.com), Strabane = Camus (alias moved from clonleigh to camus); K&L Caragh = "Caragh (Prosperous)" (two diocese cards, same church and PP). Raphoe missing list: Doe (Creeslough) is in Dunfanaghy/Clondahorkey, Lettermacaward in Dungloe/Templecrone — removed.
  - **No newsletter of their own, in the neighbour's** (recipes already said "harvest once under X" but the site still listed them as "no newsletter online"): Bohola→Straide, Mourne Abbey→Mallow, Newtownshandrum→Charleville, Sion Mills→Melmount, Seagoe→Moyraverty, Valleymount→Blessington. Now in `ALIAS_TO_CANONICAL` with combined names.
  - **Names:** "Lifford (Clonleigh), Strabane Pastoral Area", "Strabane (Camus), Strabane Pastoral Area", "Garvagh (Errigal)", "Melmount & Sion Mills" (evidence header was wrongly "Melmount (& Camus)"), "Dunfanaghy & Creeslough (Clondahorkey)", "Dungloe (Templecrone & Lettermacaward)", "St Carlo Acutis Parish (Ardfinnan, Newcastle & Fourmilewater, Touraneena)".
- Deliberately NOT merged: parishes the diocese still lists separately that publish their own file (Camus and Leckpatrick in the Strabane Pastoral Area; Cushendall and Cushendun have separate D&C cards; Lurgan St Peter's/St Paul's print separate PDFs), and families/partnerships that share a newsletter but stay separate parishes (Cork families, Bray, Wicklow/Ashford/Kilbride, Clogherhead/Termonfechin/Monasterboice, Castlederg/Aghyaran/Drumquin, Ballycastle/Culfeightrin…). Irish Martyrs and St Eunan's are both churches of Conwal & Leck (Letterkenny) with separate newsletters — still two rows.
- **Only the lists and counts were patched in docs/** (A–Z grids, intro lists, home cards: Achonry 22, Cloyne 44, Derry 42, Dromore 20, Dublin 189, K&L 51). A full `site_builder` rebuild drops the text-section headings for renamed parishes until the OCR is regenerated, so the searchable text keeps its 06/12 names; next Sunday's harvest + OCR uses the new combined names (the stitcher reads `COMBINED_DISPLAY_NAMES`).
- **Guard:** `check_diocese_placement.py` check 10 fails when a "same newsletter as X" recipe is not in `ALIAS_TO_CANONICAL`, when one parish is named inside another's name (same parish twice), or when `missing_parishes.json` lists an area a listed parish already covers. Tests in `tests/test_diocese_placement.py`.

### 11/12/2026 (late night) — Site rebuilt from the 06/12 harvest, no new newsletters (Frank)

- Frank: "rerun the harvester but don't put up new newsletters". harvest.yml has no fetch-without-publish mode (a run commits and deploys whatever it finds, which mid-week can include early 13/12 issues), so instead ran `harvester.site_builder.run` on the existing `Bulletins/report.json` (target 06/12): diocese pages + home cards only, nothing fetched, no newsletter files or weeks changed. Dublin now 81 of 190 (4 same-diocese duplicate copies gone), Clogher's duplicate "Roslea (St Tierney's & St Mary's)" gone.
- Fixed while checking it: `_parish_links_with_harvest` matched recipe keys by "first substring", so Ballyforan took Oran's key and **Oran vanished from the Elphin list**. Now exact key first, then longest. Test in `tests/test_diocese_placement.py`.
- **Live-proved 12/12/2026 ~00:25:** PR #713 merged (9727c0a), Pages run 48904448880 green, "Diocese placement: OK". Live: Dublin page "76 of 190" (home card 81 of 190 — the page counts what is in the published diocese PDF, the card counts the harvest report; same split as before), no duplicate Baldoyle/Ballybrack-Killiney rows; Elphin lists both Oran and Ballyforan (8 of 38); home cards Clogher 19 of 35, Achonry 16 of 23, Derry 31 of 45.
- Note for next time: there is still no harvest mode that fetches without publishing. A site-only rebuild is `python -c "from pathlib import Path; from harvester.site_builder import run; run(report_path=Path('Bulletins/report.json'), docs_dir=Path('docs'))"` then commit docs/ (push to main deploys).

### 11/12/2026 (night) — Every parish under its own diocese, and a guard so it stays that way (Frank)

- Frank: parishes were on the wrong diocese pages. Checked all 1,337 parishes on the 26 lists (my read of every list, plus web checks of the doubtful ones: Ballina & Boher = Cashel & Emly, Newtowncunningham & Killea = Raphoe, Cratloe-Sixmilebridge = Limerick, Glounthaune = Cork & Ross, Fahan/Burt/Inch = Derry, Loughshore = Down & Connor, Moore-Clonfad = Tuam, Rosmuc/Leitir Móir = Galway, Irish Martyrs = Raphoe, parishofmaghera.com = Maghera Co Down). **The 26 evidence lists themselves were right.** Things around them were not:
  - Misfiled trainer copies shown on the wrong page: Foxford + Gurteen (`derry/foxfordparish`, `derry/churchtv`, "(misfiled)") on **Derry**; Ballaghaderreen (`clogher/ballaghaderreenparish`) on **Clogher**; Cloghan-Banagher (`achonry/cloghanbanagherparish` + 3 docs pages) on **Achonry**; `unknown/parishpress` (a Gortahork copy pointing at Drumholm's PDF). Deleted; the tests that pinned them now assert they are gone.
  - Diocese-blind name aliases: Cloyne's Milford showed as "Milford & Rathmullan" (Raphoe), Killala's Ballycastle as "Ballycastle (Armoy & Ballintoy)" (Down & Connor), Down & Connor's and Limerick's St Paul's as "St Paul's (Butlerstown)" (Waterford). `canonical_key_for_name` / `collapse_named_links` now take the diocese and never merge across dioceses; a shared name with no diocese is left alone.
  - Armagh contacts had Dromore's key `donaghmore` (Armagh's is `donaghmorearmagh`) — renamed. Raphoe's `missing_parishes.json` had "Burt, Inch and Fahan" — that is Derry's Fahan parish; removed. `derry/greenlough.json` said diocese "unknown" — now derry.
  - Patched the committed pages (achonry, derry, clogher, cloyne, killala, limerick, down-and-connor diocese pages, their 06/12 bulletin pages, attymass A–Z) and the counts (Achonry 16/23, Derry 31/45, Clogher 19/35).
- **Single answer:** `harvester/diocese_membership.py` (parish → diocese from the evidence files, no Playwright). Diocese pages (`diocese_intro.build_diocese_week_summary`, `site_builder._recipe_files`) now list only parishes on that diocese's list (+ `RECIPE_ONLY_PARISHES`: Gweedore). A recipe file in a folder is not proof.
- **Guard:** `scripts/check_diocese_placement.py` (9 checks: one diocese per key, no parish on another diocese's website, recipes/contacts/Christmas/What's on/missing/status/docs pages/A–Z names). Run by `tests/test_diocese_placement.py` and (as a warning) in deploy-pages. The trainer (`pushRecipe`, v1.61.58) now refuses to start a new recipe in a diocese whose list lacks the parish — the root cause of the strays. Reload the extension.
- **Live-proved 11/12/2026 ~23:40:** PR #710 merged (12b9134), Pages run 48896558295 green with "Diocese placement: OK". Fresh checks of the live pages: Derry 32 of 45, no Churchtv/Foxford; Achonry 14 of 23, no Cloghan-Banagher or lowercase keash; Clogher 19 of 35, no Ballaghaderreen; Cloyne "Milford" (no Rathmullan); Killala "Ballycastle" (no Armoy/Ballintoy); Limerick and Down & Connor "St Paul's" (no Butlerstown). Dublin's count (194) still includes 4 same-diocese duplicate copies until the next harvest site build (it will say 190). Note: WebFetch caches a URL for 15 min and sometimes serves an archived copy, so recheck with /index.html.

### 11/12/2026 (late) — One teal: the menu-bar teal everywhere (Frank)

- Frank dislikes the dark teal. #14524f and the footer's #114b4b are now the menu-bar teal **#166678** (hover #11525f) in every generator, injector, `docs/assets` script and the reader emails (`Readers.gs`, where the #1a6b6b buttons/links also became #166678). Deploy step `scripts/recolour_site.py` swaps the colour in every published page, so pages generated earlier change too. The live Apps Script needs the same `Readers.gs` change (done by Claude in the browser, version 7).

### 11/12/2026 (late) — PDF and text boxes are now page-shaped (Frank)

- Frank: the PDF box and the text box were too short to read a newsletter in comfort (fixed 850px desktop / 450px phone). **New rule, replaces the 850/450 lock:** both boxes are A4-shaped (width × 1.41; PDF box a touch taller for page gaps), at least 450px, on every screen, parish pages and the big diocese newsletters alike. Pages still scroll inside the box. Done with a last-wins `html body …` block in `docs/assets/pdf-inpage-viewer.js` (every one of the 1,368 viewer pages loads it, so it applies without regenerating) and `PAGE_SHAPED_VIEWER_CSS` at the end of `desktop_viewer_height_lock_css()` for newly generated pages. Tests that banned `height:auto` now allow it only together with `aspect-ratio`.

### 11/12/2026 (late) — Plain wording when a parish's pages can't be cut out of the diocese PDF

- Frank: "This week's PDF page for X could not be separated from the diocese PDF" was jargon with no way forward. `ocr/parish_pages.py` now says "We couldn't show this week's newsletter for X here. The parish may have updated it since we last checked." plus a new-tab link "View the newsletter on the parish website →" (the recipe's `start_url`, else the bulletin URL). The 28 already-published pages (14 parishes, page + text version) were rewritten in `docs/` so it shows before Sunday's run. Sign-up button pulse (no glow) merged as #705.

### 11/12/2026 (later) — Sign-up box: teal button, clearer "already asked" message

- Frank re-tried sign-up within 10 minutes and got a bare "Please try again later." (the per-address rate limit) and could not tell if he was signed up. `Readers.gs` `readerSignup_` now answers a repeat request from a still-pending address with result `pending` (box says "You are not signed up yet. We emailed you a link a few minutes ago…"); a genuine rate limit says "Too many sign-ups just now." The button is now deep teal (site colour), larger, with a gentle size pulse (no glow) 3 times (about 5s) then stops (off for reduced-motion), "Sign up →". **Needs Frank to paste the new `Readers.gs` into Apps Script and Deploy → Manage deployments → New version**; the website part ships with the next Pages deploy.

### 11/12/2026 — Sign-up box: make the confirm step obvious

- Of the first five website sign-ups (07–11/12), two had not confirmed. The diocese sign-up box (`scripts/inject_signup_box.py`) now says up front "tap the link to confirm, or you will not get the newsletter", and after sign-up hides the form and shows a larger message with the address used and a spam/promotions-folder hint. Not live until merged and the next Pages deploy; check a diocese page afterwards. The confirmation email itself (`Readers.gs`) is unchanged.

### 08/12/2026, 23:20 UTC — Live verification after the parish repair batch

- [Pages 48182551289](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48182551289) succeeded. Live Derry, national, and broadcast/copy give the four original Coleraine Mass times under the correct parish, with a working canonical parish link and no false unlinked Coleraine row. Remaining: link each time to its exact OCR passage (current Christmas links go only to the text panel).
- Live Down & Connor and broadcast/copy give Saintfield and Carrickmannon’s three verified services separately from Drumbo & Carryduff. The linked OCR and public two-page PDF content match the official issue; its generated PDF banner still uses the old combined name. Drumbo’s date/time poster is separate; venue not directly printed there, so keep its broadcast row withheld.
- The two Twin Towns carols and Teelin AGM are live, each once, with source anchors. They are outside the current weekly press window. Ballon–Rathoe and Dromahair now have the correct 6 Dec original PDF links live, but not harvested searchable parish copies.
- Kilmore’s 6 Dec standalone text is live, excludes the bad Caltra/Laragh content, and the public PDF `59b98b66…` and page map `67af121f…` match the live receipt. Do not redo that rebuild. [Full CI 48182551185](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48182551185) still fails the held source quote validation and Raphoe recall/junk tests; this successful release does not clear the full media copy.


### 08/12/2026 — Discovery from the saved website and MCN lists

- Used the saved website/MCN leads and recipe brain; 40 MCN camera links yielded 35 listings labelled 6 December, two copies of one 8 December Mass-intentions update, and three older issues. No previously uncovered independent bulletin was proved by this MCN batch. Butlerstown, Ballykinlar, Clar, St Thérèse’s Banbridge, Kentstown, Gneeveguilla and Tyholland were confirmed shared or already covered. Don't count an alias or image thumbnail as new coverage.
- Recovered the genuine [6 Dec Ballydaly–Cullen–Millstreet article](https://millstreet.ie/archives/220487). `5a6683b` follows the canonical newest article permalink rather than old /blog/archives links; live listing and printed masthead verified. Full Chromium replay still to prove in a normal harvest. `70114dc` adds it to the dated pickup list; do not start a duplicate full harvest merely to test it.
- Rejected Kilrush, Clare's already-covered PDF as a false source for Kilrush, Wexford. Rathfarnham has an official dated post, but direct PDF could not be verified; leave it as a lead. See [REVIEW_FINDINGS.md](docs/REVIEW_FINDINGS.md).


### 08/12/2026 — Verified parish corrections, events and source fallbacks

- `3d83717` preserves old bookmark titles/canonicals during page enrichment (two tests passed), so the County Down Dromore redirect no longer borrows the Clogher preview. `0dd7b6f` corrects Coleraine's underlying parish identity and maps the retired St John’s listing to the verified [DMA 6 Dec newsletter](https://dmaparish.com/pdf/061226.pdf). The four Mass times are unchanged.
- `6acd8b2` stages the six known old Derry pages for exact label correction and removes the false “No newsletter online” alias only when the verified current canonical link exists. Tested with all 196 source anchor IDs unchanged. It also separates Saintfield/Carrickmannon’s three Masses from Drumbo’s poster, which is withheld for exact venue confirmation, and adds three sourced community notices (19/20 Dec Twin Towns carols and 30 Dec Teelin AGM).
- Same commit offers Dromahair and Ballon–Rathoe readers their known dated original PDFs while searchable text is missing. Dromahair’s current tracker claimed success but the stored PDF was Caltra; never republish it. Kilmore's repair accepts only the exact verified PDF and page-index pair and otherwise keeps the mismatch hold; the 17-page text excludes Caltra and Laragh’s wrong Lenten issue. Four targeted Kilmore tests passed and the production-pinned sanitizer matched the verified pair byte for byte. Fourteen combined staged tests passed.
- [Pages run 48181924090](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48181924090) is the single release for this bundle. Verify actual public reader, broadcast and source links plus Kilmore’s exact PDF/OCR pairing before closing. Do not re-run the national OCR. In parallel, separately check saved parish websites and MCN links using the recipe brain, and distinguish first-time coverage from existing aliases or recovered old recipes.


### 08/12/2026, 22:42 UTC — Dromore direct source and OCR publication blocker

- Dromore’s 6 December original from St Colman’s (also names All Saints, Ballela) was verified again, SHA-256 `ea9cebc7a018be5f82eb69bf31d7385c653f20e430f3ffc773895e7def6e3497`. `64a4ff5` adds a committed HTML redirect for the old County Down bookmark plus a direct, explicitly rolling parish-original PDF link on the holding page only. [Pages run 48176947116](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48176947116) failed at the same Christmas-source validation check. Once validated citations are ready, run one new Pages deployment from main and verify both Dromore URLs before calling either live. This does not certify that the newsletter is in the diocesan PDF or searchable. [Late pickup 48165647767](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48165647767) is queued behind another pickup; a parish-only recipe test does not publish a diocesan edition.
- The regenerated Ballycastle and Bagenalstown OCR is already correct in the repository. [Pages run 48172050234](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48172050234) stopped at the Christmas-source gate, so the public pages still have old text. Address only the 19 failing citation rows across Cookstown, Antrim, Ballymoney, Bray Holy Redeemer, Beaumont, Crossmolina and Milford; use the original and a shorter matching quote, or withhold an unproven entry. `15958d7` brought the full staged Christmas validation from 19 errors to zero without disabling it: 18 source quotes updated with times and venues unchanged; Antrim St MacNissius’s 9pm Eve row held because the new OCR omits the church name. `b83a809` deployed in [Pages run 48177509422](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48177509422). Verified live: Dromore canonical page links the official PDF, the old bookmark refreshes to it (its Clogher preview metadata needs cleanup), and the Ballycastle 17th/20th and Bagenalstown 12th/13th parish OCR now retain the correct suffixes. Dromore's searchable issue and Kilmore's matched OCR remain open. Full CI still reports three held-quote misses plus three Raphoe recall/junk checks; inspect [CI 48177509303](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48177509303) before saying the test suite is green. Never repeat the all-diocese OCR rebuild for this citation issue.
- Down & Connor and Kilmore OCR receipts genuinely refer to different PDF/page-index pairs from the public PDFs. Rebuild only against the exact verified public pairs, or a newer complete validated harvest; never renew a receipt on mismatched text. Achonry’s current source hashes match its repository receipt; test that set through final deployment before spending time on OCR again.
- Full CI failures on Ardara’s two parish-page fixtures came from turning “Sunday mass at 10am” into a heading plus the time, not from missing text. Fix `41abbf2` preserves each schedule line as a unit; 26 related tests passed locally. Verify full CI. Record live checks and blockers in [REVIEW_FINDINGS.md](docs/REVIEW_FINDINGS.md).


### 08/12/2026, 22:02 UTC — Parish Press fixes and verification handoff

Keep [REVIEW_FINDINGS.md](docs/REVIEW_FINDINGS.md) current (80 open, 86 checked at this checkpoint). It is the evidence and closure ledger; this handover tells the next agent what to pick up. Check current main and the live site first. Don't redo a committed fix or requeue a running job. Tick a row only after the public page matches the parish's original.

| Work | Already done | Pick up here |
| --- | --- | --- |
| Homepage notice | `2b9323a` added the approved “Parish Press is still a work in progress” note in the generator and published homepage. Live checked beneath the welcome. `073daf4` also updated the deploy-time fallback. | Leave copy in place on rebuilds. |
| Mobile menu | `073daf4` moved the button to the trailing edge, with a 16 CSS px inset and 44 × 44 CSS px tap target. [Pages 48171152419](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48171152419) succeeded. | 22:10 UTC live check: mobile rules and homepage notice are present. Desktop Dioceses opens and Escape closes it, returning focus. Phone-width visual/touch tests were not available; start there if a reader still reports misalignment. |
| Reader links | `394c1dc` repaired the Dromore directory, Saval parish website and Ballon–Rathoe diocesan profile. Those routes were verified live, but the old Dromore bookmark still showed Clogher. `f057c5a` adds a local redirect even when the staging snapshot lacks the legacy file; the genuine Clogher page is untouched. | [Pages 48171583750](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48171583750) was in progress. After deploy, follow the old County Down URL and verify the destination. Do not count holding pages as restored newsletters. |
| Missing newsletters | The 6 Dec original PDFs for Dromore, joint Dromara–Drumgooland and Ballon–Rathoe were independently replayed with the new archive recipes. [Late pickup 48165647767](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48165647767) was pending; [Dromahair/Saintfield pickup 48161792499](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48161792499) was running. Saval has a verified site, not a verified 6 Dec issue. | Verify correct issue and parish in the live PDF **and** OCR after publication. Do not restore the old misfiled documents. |
| OCR date suffixes | `fa7b75f` repairs geometrically supported raised suffixes and preserves separate schedule lines. Ballycastle's 16th/17th/20th and Bagenalstown's 12th/13th were independently verified against originals; 34 related tests passed. [All-diocese OCR run 48169445359](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48169445359) had reached upload of the OCR docs snapshot. | Verify published parish and diocesan versions, then scan all 26 editions for remaining detached suffixes. Do not use a blanket text replacement or assume a rebuild corrected scans with no text-layer coordinates. |
| Christmas and community listings | The full Christmas media copy is still on hold. [Drumbo & Carryduff’s parish poster](https://www.carryduffsaintfield.co.uk/advent-christmas-in-drumbo-carryduff-parish/) gives Eve 6pm/9pm and Day 9am/11am. At last live check both versions showed Eve under “Carryduff and Saintfield” with Day missing. Community duplicate clusters already fixed and checked include Donegal Town Ultreya, Derry Youth 2000 and the four groups recorded in the findings. | Treat Saintfield as separate. Match both Christmas versions to the original parish publications, with a source link for every listing. Tackle wrong times/venues and missing services first, then wrong parish/absent newsletters and remaining community event errors. Don't reopen proven duplicates without fresh evidence. |


### 08/12/2026 — Dromore parish archives and reader navigation
- Replaced the fixed 8 November downloads for Dromara/Drumgooland and Dromore parish in County Down. The parish archive label prioritises candidates but only a matching printed issue date passes. HTTP is necessary for these listing pages; Dromara's independent file host is restricted to its named HTTPS CDN. Verified both 6 December originals and the prior Dromara edition with the real archive reader. Drumgooland remains an alias, not a second PDF.
- Dromore’s directory no longer guesses the Clogher parish; Saval points to its official site. Plain status names gain links only from an exact, unique, existing same-diocese directory destination. No status wording is changed. Ten unmatched names from the 26-diocese inventory still need exact alias/evidence review.

### 08/12/2026 evening — Raphoe press-copy recheck
- Rechecked 41 published Christmas Eve/Day entries against eight originals. Keep Glenvar out until the conflicting church names are resolved. Killybegs' venue isn't printed and Templecrone is provisional, so neither goes in the separately verified outlet copy.
- Inver and Donegal Town/Clar citations now target short OCR passages on the main parish page. St Eunan's historical issue cites page 4 of the original PDF, labeled accordingly. Reviewed event corrections remove the duplicate Meenacross carol and false entry fee on the Kilclooney carol listing.

### 08/12/2026 evening — repeated community events
- What's On now groups same-day copies of verified notices that independently pass source checks. Every parish citation keeps its own excerpt. Known different times, date ranges and distinct named notices stay separate; weekly print and clipboard use the same groups. Verify the public pages after deploy.

### 08/12/2026 evening — reliability fixes authorised by Frank
- Christmas reviews now apply to the issue the reviewer actually read; later issues go through normal vetting and stale reviews are flagged. Archived citations show the cited issue date. Milford/Rathmullan/Kerrykeel no longer inherits the Kilkeel label from old status metadata.
- The Down & Connor image filed under Carryduff/Saintfield is not a source for that parish's Christmas times. Do not re-add it there. A confirmed genuine Drumbo source is still needed before a full restoration there.
- What's On uses reviewed, source-linked notices for verified corrections. Diocesan OCR assigns pages by the stitch map rather than headings inside the bulletin. Ardagh/Galway use canonical PDF paths; a proven conflicting OCR copy cannot reappear through an identical embedded copy.
- This is not closure of the review log. Check deployed pages and their source links before ticking a finding or sharing station copy.

### 08/12/2026 evening (helper7) — review leftovers
- **Keys:** Cork's `togher`, `monkstown`, `sacredheart` are now `togher-cork`, `monkstown-cork`, `sacredheart-cork` (evidence `# key:` + contacts), Armagh's Donaghmore evidence key is `donaghmorearmagh`; `tests/test_unique_parish_keys.py` fails if a key is in two evidence files; old Cork Togher pages are redirect stubs; `parish_aliases.LEGACY_KEY_REDIRECTS`.
- **Dates:** wp-json media picks use the upload date when the file name is >20 days older in the same year (Donnycarney 6.9.2026, Palmerstown "Nov"); a masthead liturgical Sunday + year in this week beats body notice dates (Cherry Orchard).
- **Stitcher** no longer drops text-less scan/photo pages as blank (Mooncoin, Wexford slices were 1 page of 4).
- **Cloyne** pattern `Newsletter-` missed `Newsletter29th-November-...`; **St Mary's on the Hill** now `http_wrapper_title_pdf` (title on the wrapper div; no browser).
- **Late pickup** also takes `parishes/late_pickup_force.txt` (Listowel, Kilgarvan for 06/12). Turner's Cross needs the browser to print its post: left for Sunday.

### 08/12/2026 10:40 — Frank: ONE agent writes code from now on
- This Claude session (and the helpers it starts) owns all code changes. Frank's other AI agent has stood down from
  writing code; it only RESCANS for mistakes. It reports findings in docs/REVIEW_FINDINGS.md (one dated line per
  problem: parish/page, what's wrong, evidence link) — no code, no pushes to other files. This session reads that
  file and fixes what's in it, then marks each line FIXED with the commit.

### 08/12/2026 — identity + date check (scripts/verify_parish_identity.py)

`python scripts/verify_parish_identity.py` classifies every published newsletter (OK / LIKELY_OK / SHARED / SUSPECT / NO_TEXT / LINK_ONLY) and its printed date (THIS_WEEK / OLD / AHEAD / UNDATED) -> `docs/IDENTITY_CHECK.md`. Harvest now refuses a file whose masthead is another parish of the diocese and never names its own (`harvester/parish_identity.py`, same quarantine as wrong copies, logged), warns when the own name is missing (`identity_warnings` in report.json), and `build_mega_stitch_results` keeps OLD papers (printed date before the week, front page not naming the Sunday) out of the collated PDF. The deploy-time step (`withhold_misfiled_kerry.OLD_INCIDENTS`) removes the 14 old papers already in the 06/12 books and keeps them on parish pages under "This is the newsletter from DD/MM/YYYY — this week's isn't online yet."

### 08/12/2026 — Glencolmcille showed the website landing page

Cause: a daytime 07/12 run accepted a printed carrickonline landing page; tonight MCN (Uploads/661, still the 29 Nov file) was taken as "current" because its schedule ran to 6 Dec, went stale, the HTML step re-run failed, and `keep_this_weeks_good` re-kept the bad published PDF. Fixes: previous-Sunday MCN no longer beats the website panel; kept PDFs that list 3+ dated issue titles are refused. The 5 / 6 Dec issue is pasted HTML in panel `article781-sliders1`, not a file.

### 07/12/2026 — highlight quoted OCR evidence

Source links carry an excerpt copied from the original paragraph. The standalone reader highlights the exact occurrence inside that paragraph, without changing its text or guessing where ambiguous wording came from. Plain anchor links still outline the paragraph with CSS. Regression: Derriaghy's St Anne's 17:00 and St Colman's 19:30 are highlighted together, not the following Christmas Day time.


### 07/12/2026 — PDF parser security upgrade

The main harvester and weekday scanner use pypdf 7.3.0. Two words in the actual 6 December Raphoe book decoded with a stray Ø in the new parser. The reader keeps the original word order and restores a fada only where MuPDF independently reads the exact corrected word. It doesn't guess new spellings or touch real Ø characters. The Falcarragh and Kilgarvan issue dates matched the old parser with their official source URLs, and the Annagry image scan still falls back to OCR. The full harvest already launched earlier that evening continued on its original checkout.


### 07/12/2026 — verified source repairs and publication checks

Ahascragh (shared Caltra bulletin), Dromahair, Ballycastle and Kilgarvan now have verified parish-scoped source recipes. Pages withholds the proved wrong copies from the 6 December edition without removing the genuine combined/parish copies. OCR produces a file-hash receipt for a verified input pair; publishing checks the exact staged pair and the two diocesan text outputs before changing their presentation. Older receipt-free output is not treated as an error. The Windows Trainer updater now checks release metadata, ZIP hash and extension identity before copying. Existing machines need a one-time installer refresh to get this check.


### 07/12/2026 — Kerry wrong-parish bulletin quarantine

The 06/12 Milltown/Listry issue had the same source hash under nine unrelated names. The publish-time guard removes only verified copies, preserving the true Milltown issue and recalculating the PDF page indexes. Kerry diocesan media replay now requires the actual parish attachment parent and stops instead of guessing across the library. Listowel's own media feed has the genuine DOCX. Also rejected the Boherbue noon-to-1pm confessions interval as a Christmas Eve Mass. See the website backlog for live checks.


### 07/12/2026 21:40 — Claude: IN PROGRESS if this session stops (quota)
Helpers working (Sonnet; resume them or redo from this list):
- **ph_helper4** — header round 2: old "PP" favicon back (revert 3785c9acc icons) as header logo, header colour = icon colour,
  "Home" first in menu; diocese hero: no "Back to home", Christmas = full-width purple bar at top of hero, What's on =
  full-width teal bar flush with hero bottom; home: Advent strip under the menu, Christmas bar full width at bottom of the
  slideshow under the pause control; "Weekly email" on non-diocese pages opens the Dioceses panel with a hint.
  Then the new home "Welcome to Parish Press" text (agreed with Frank, "reminder email" wording) at full width.
- **ph_helper3** — answer key of Raphoe Christmas times + events (tests/fixtures/raphoe_truth_2026_12_06.json), recall
  before/after, extractor fixes (target ≥80%, no junk), then event/Christmas links open the parish TEXT version with the
  item highlighted (?find=).
Next after those: Sunday 13/12 — reader email 17:00 (relaunch to Raphoe), harvest proves Ardboe/Keash/Glencolmcille/Lucan.

### 07/12/2026 21:00 — Claude (helper): "What's on" events page, Raphoe first
- `build_events` in scripts/enrich_site.py (next to `build_christmas`) -> /events/raphoe/ and /events/; teal line on the
  Raphoe diocese page under the Christmas line. `EVENT_DIOCESES = {"raphoe"}` is the one switch. Home page untouched.
  Tests: tests/test_events_page_2026_12_07.py. Backlog row added (unticked) - check it live before ticking.

### 07/12/2026 20:15 — Claude: Ardboe picker; share button; photo credits page
- **Ardboe**: site is now ardboeparish.com (Canva, own domain). Seen in the browser 07/12: the newsletter (Sunday 6th
  December 2026) is the biggest *portrait* image (1801×2399); a bigger landscape church photo and A4 notices sit on the same
  page. New image_stack `prefer: "largest_portrait"` (+ step-by-step scroll so Canva loads every image). Unit-tested only:
  **check Ardboe in Sunday's harvest (13/12)**.
- Share button: Facebook blue + share arrow; share.js?v=<hash> so phones fetch the new one. Live.
- Photo credits: one /credits/ page + small footer link; credit line removed from every page (Frank). Live.
- RSS for every diocese: NOT doing — /feeds/ publishing was switched off on purpose (S3, manifest_builder.py).

### 07/12/2026 19:25 — Claude: a page for every parish; January trial list; first parish email 04/01/2027

- Holding pages live (deploy step scripts/add_holding_pages.py): diocese-page names that linked to Facebook / old PDFs / diocese
  sites now open a parishpress.ie page with the photo, "newsletter isn't online yet", the parish's own link and
  "Parish office? Email your newsletter to bulletins@parishpress.ie". Indexed (Frank: people find these parishes on Google).
- First parish email moved to **Monday 04/01/2027** (Frank). Trial list (helper, checked): parishes/outreach_trial_2027.json +
  docs/OUTREACH_TRIAL_2027.md — 75 parishes (Raphoe 12, Derry 17, Down & Connor 46). Emails are NOT in the repo: they come
  from findParishEmails into the private "Mailing list" sheet. Spotty counts include our own 15/11 and 22/11 failures — prune before sending.
- Email wording agreed: plain text, signed Frank Mc Neill; website line is a P.S. ("Separately, Parish Press also designs and looks
  after websites…" / https / slow variants), only where true; no prices; "free" only about the newsletter listing.
- Weekly reader email: one diocese per reader (Frank decided against a home-page multi-diocese sign-up).

### 07/12/2026 18:50 — Claude: stale parishes (helper #3 checked) + Limerick Cathedral engine fix

- Fixed and replay-proved for 06/12: Ballinlough (slug patterns), Tralee St Brendan's (parish's own page), Dromod (Kerry diocese card; 6/12 not posted yet).
- Limerick Cathedral: recipe now scrapes the homepage. Engine: `/_api/render/file` links count as documents, and an undated link
  whose text is "Current Newsletter"/"Latest Bulletin"/"This week's bulletin" counts as this Sunday (dated filenames still win).
  Replay proved: picked fileID F47CF16E…, 1,670,345 bytes.
- Aclare (MCN 607) and Kentstown (MCN 628) NOT added: same file as Tourlestrane and Beauparc. Not separate parishes.
- Kinsale: truly not posted since 15/11. St Malachy's Belfast: evergreen bulletin.pdf, last updated 21/11, 7 pages vs cap 4 — left alone.

### 07/12/2026 18:15 — Claude: weekly email switched ON; sign-up on all dioceses; back link on the photo

- **Reader sending is ON** (turnSendingOn, Frank's yes 18:09). First weekly email **Sunday 13/12/2026, 17:00 Irish time**
  (sundaySendJob, hourly 17–21 until the diocese page shows that Sunday), then every Sunday. Dates DD/MM/YYYY.
  Frank 18:25: the "we're back" email goes ON Sunday 13/12/2026 itself, instead of Raphoe's first weekly email (RELAUNCH_DATES in
  Readers.gs; sundaySendJob sends it at 17:00 once the page shows 13/12/2026, then sets RELAUNCH_SENT). Text says "From today, Sunday 13/12/2026".
  Do NOT run sendRelaunch by hand — it would send early.
- Sign-up box on all 26 diocese pages; READER_DIOCESES has all 26 with their cathedral photos (web app Version 4).
- Back link sits on the photo in white; no white strip above the photo (all dioceses). Yellow photo button removed.
- Frank's standing preference: easy work to cheaper helper agents (Sonnet/Haiku); the main model oversees and does the hard work.

### 07/12/2026 17:45 — Claude: Keash, Kilmovee, Christmas OCR times (Frank's notes)

- **Keash**: Frank's extension update went to the alias `keashparish` (never harvested) and dropped its skip flag
  (repo test caught it; restored skip/inactive). The real `keash` recipe was pinned to a September .doc — now takes the
  newest `.doc` on keashparish.ie/newsletters/ (this week: Second-Sunday-of-Advent-Year-B-1.doc). fetch-check replay found
  and downloaded it; conversion needs LibreOffice (harvest runner has it, fetch-check doesn't). Prove at next harvest.
- **Kilmovee**: /newsletter/ shows the PDF through the PDF Embedder plugin (`a.pdfemb-viewer`); today it embeds
  29th-November-2026.pdf — the parish hasn't posted 6 December. Recipe (WP media newest "-20") already picks 29/11; fine.
- **Christmas tables**: OCR-spaced times ("9 .3 0 am") joined; repeats dropped (Cookstown). Live.
- Lesson: when Frank "updates a recipe" in the extension, check which key it saved to — aliases are easy to hit.

### 07/12/2026 17:20 — Claude: hero v2, Christmas line per diocese, email tweaks

- Hero photo full width with "Read the text version" and (Raphoe) "Get the Raphoe newsletters by email every Sunday"
  buttons; licence credit moved to the page foot (Frank didn't want it on the photo). Weekly email now shows the cathedral.
- Each diocese page has the home page's Christmas line linking to /christmas/<diocese>/ (`enrich_site._add_diocese_banners`).
- Reader email: Frank set the **first weekly send for Sunday 13/12/2026, 17:00**, every Sunday after. The relaunch email
  should go before the 13th — waiting for Frank's "send it" (then: date in sendRelaunch, turnSendingOn, sendRelaunch).
- **Deploy gotcha:** "Deploy to GitHub Pages" sometimes fails with "No artifacts named github-pages" when two deploys run
  close together — not our code. A fresh push to docs/ (e.g. a backlog line) redeploys fine.

### 07/12/2026 16:45 — Claude: hero photos live; weekly reader email built (not switched on)

- **Hero photos live** (5632b69, 16edffe): diocese pages show their cathedral (licensed homepage slide photos, now in
  `harvester/hero_slides.py`), parish pages the same until a church photo is listed in `parishes/parish_hero_images.json`.
  Deploy step `scripts/inject_page_heroes.py`. Live-proved Raphoe + Annagry. Parish church photos: helper could not open
  Wikimedia Commons pages (WebFetch) — still to do, e.g. by browser.
- **Reader email** (383f8ac): `uploader/apps_script/Readers.gs` + `docs/email/` (confirm/unsubscribe page) +
  `scripts/inject_signup_box.py` (NOT in the deploy yet — add after Frank authorises). Setup: `uploader/READER_EMAIL_SETUP.md`.
  In Frank's Apps Script project (by Claude in his browser): Readers.gs added, Code.gs (+2 hooks, kept drive ID) and
  EmailIn.gs updated, Gmail API service added, web app Version 3 (same URL; unsub endpoint answers). Sending is OFF.
  Cleaned Raphoe list: 326 of 332 (files sent to Frank privately — never commit them).
  **Done 16:50 (Claude in Frank's browser):** setupReaders ran (no new permission needed; private sheet + 15-min and hourly
  jobs); 326 readers imported (temporary ImportOnce.gs used, then deleted); sendTestToMe → both emails arrived from
  Parish Press <bulletins@parishpress.ie> with List-Unsubscribe + One-Click headers. Sign-up box deploy step added.
  **Still OFF.** Next: Frank picks the first Sunday → date in sendRelaunch → turnSendingOn → sendRelaunch.

### 07/12/2026 15:45 — Claude: bulletins@parishpress.ie set up (DKIM waits)

- parishpress.ie added to the raphoepastoral.ie Google Workspace as a **secondary domain** and verified; Gmail on.
- **bulletins@parishpress.ie** = alias on digitaladmin@raphoepastoral.ie (same mailbox as bulletins@raphoepastoral.ie).
- Blacknight DNS for parishpress.ie (website A/CNAME untouched): verification TXT, MX `1 smtp.google.com`,
  SPF `v=spf1 include:_spf.google.com ~all`, DMARC `_dmarc` `v=DMARC1; p=none; rua=mailto:digitaladmin@raphoepastoral.ie`
  — all checked live from outside.
- **DKIM on** (15:45, Frank generated it despite the 24–72 h warning; TXT `google._domainkey` checked live, 410 chars; Admin shows Stop authentication). Code switched (524bb9a): `EMAIL_ADDRESS = bulletins@parishpress.ie`, old address still accepted. **Done by Claude in Frank's browser (15:55):** Gmail filter now `to:(bulletins@parishpress.ie OR bulletins@raphoepastoral.ie)` → Skip Inbox, label "Parish bulletins", never spam; Send mail as "Parish Press <bulletins@parishpress.ie>" (not an alias); Apps Script: EmailIn.gs = repo 524bb9a exactly, Code.gs = live copy + the 3 .doc edits (kept Frank's ARCHIVE_DRIVE_ID), saved and checked after reload; web app redeployed as Version 2 on the same deployment ID (doGet answers ok). Test email from an outside address still to do.
- Noticed: raphoepastoral.ie itself has DKIM off and no DMARC (Admin shows "Action needed") — worth fixing separately.

### 07/12/2026 14:45 — Claude: Frank's notes (Lucan, Portglenone, Culmaine) + Problems list cleared

- **Problems tab cleared** (Frank: "only websites you can't get should be there"; he updated some recipes himself and
  the rest need emailing the parish next year). `needs_frank.json` is empty and `actionable_keys` is `[]` on main.
  The parishes to email are on GAMEPLAN's January 2027 list (Ederney/culmaine.co.uk, St Mary's Belfast, Three Patrons,
  Iskaheen, Lucan South, Bandon, Kiltulla, Fohenagh & Killure). Ardboe stays Claude's job (picker).
- **Lucan** (45590cb): new html recipe for http://www.lucannewsletter.ie/parish.html — same URL, rewritten weekly,
  masthead "6 December 2026" seen from GitHub; St Mary's Lucan. Was skipped (diocese card only).
- **Portglenone** (45590cb): GitHub reaches the site again. Recipe was still pinned to item 112 (August) in the repo —
  now clicks the first `mod_downloadlink` (newest first: 125 Christ the King 22/11; nothing for 29/11 or 06/12 yet).
  Word .docx is converted by the harvest.
- Both *need a real harvest* — fetch-check replay has no browser (`'NoneType' … new_context`, run 47838325276).

### 07/12/2026 14:30 — Claude (Opus supervising a Sonnet helper): .doc uploads, Glencolmcille, recipe fixes

No GitHub key in this session, so **no single-parish test harvests could be started** — proofs below are fetch-check
runs only. Anything marked *needs a real harvest* should be tested with the usual `harvest.yml` dispatch.
- **Old Word .doc accepted everywhere** (2aead07): `parish_uploads.py` (OLE-signature check, converts via the
  existing LibreOffice path — a real .doc converted to a readable PDF locally), `fetch_parish_uploads.sh`, upload page
  (`docs/upload`, `docs/assets/uploader.js`), `Code.gs` (TYPES + `looksLike_`), `EmailIn.gs` (saves .doc instead of
  "Check"). Tests: `tests/test_old_word_doc_2026_12_07.py`. **Frank: paste Code.gs + EmailIn.gs into the Apps Script
  project** — until then email-in still sends .doc to "Check".
- **Glencolmcille** (c80bcdd, `harvester/html_accordion.py`): the 5 / 6 December panel was pasted with unclosed divs,
  so all older issues sat *inside* it; the archive guard rejected it and 28/29 Nov was used. Panel copy is now cut at
  the first nested dated title, and harvest-Sunday titles are tried before last Sunday's. jsdom check: old script →
  28/29 Nov, new → 5/6 Dec. *Needs a real harvest* (fetch-check replay has no browser; it fell to the MCN 29/11 file).
  Status still shows a junk "ok" from 02:50 until Raphoe is re-harvested.
- fetch-check has a new `mode: raw <regex>` (HTML with tags around matches) for reading page markup.
- Helper (Sonnet) recipe work: **kilmovee** `href_patterns ["-20"]` for the new `29th-November-2026.pdf` names —
  replay 47832831871 picks 29/11; 06/12 not posted yet (9914bb9). **parishofclaudy** unpinned from `NEWSLETTER 9-11-26.docx`
  → weekly-bulletin page, newest .docx (`Newletter 6-12-26.docx` is there) — *needs a real harvest* (7dc97ee, 0404cef).
  **glenariffeparish / moyraverty**: `disable_stale_rescrape_fallback` so the old file isn't passed off as this week;
  both truly not posted since 15/11 and 22/11. **bellaghyparish**: not posted (newest 29/11; the 6-Dec URL was a scanner
  guess). **malinparish**: site returns 403 to GitHub runners — needs a browser route. **clones**: 503 today, retry.
  Not started: Aclare, Kentstown, the six unclear stale parishes, Ardboe picker.
- Re-harvest to clear/prove: raphoe_diocese (Glencolmcille), derry_diocese (Claudy), down_and_connor + dromore (false ok).

### 07/12/2026 — Christmas Mass timetable extraction

The shared Christmas page builder keeps named venues with their printed day and time, including schedules split across OCR paragraphs. Regression tests cover Milford/Rathmullan and Tawnawilly in both generated tables. See the [website backlog](docs/WEBSITE_OCR_BACKLOG.md#christmas-mass-timetables-2026-12-07) for the live checks.


### 07/12/2026 — false 'missing' bulletins (Raphoe first)

Frank: ~8 Raphoe parishes showed missing for 06/12 but 6 had this week's paper. Live page showed 7 missing
(Ardara, Gartan/Termon, Glencolmcille, Gortahork, Inver, Kilbarron, Newtown Killea); status also wrongly had
Glenfin + Kincasslagh as stale. Probed with fetch-check (new `mode: pdftext`: URL / recipe / `mcn:<id>` → size,
Last-Modified, the harvester's own date readings, page-1 text).

Causes found and fixed (engine, all dioceses; tests in `tests/test_false_missing_2026_12_07.py` + 4 others):
1. **Later runs re-judged other dioceses' rows without their PDFs.** The 18:12 Clonfert/Derry late pickup flipped
   Glenfin + Kincasslagh ok → stale on the date alone. Rows proved by this week's harvest
   (`last_pdf_week == target`) are kept when the file is not on disk (`accepted_this_week_elsewhere`).
2. **Range dates.** "Nesletter-4th-12th-Dec" read as 12/12 ("next week"); "6 & 13 December" reads as 13/12.
   `range_covering_target` dates them by the Sunday they cover (report date fields + future-date referee).
3. **Book vs status disagreed.** Stitcher skipped papers the harvest had accepted: Mass list reaching this Sunday
   (Kilmacrenan Sat 28/11–Sun 6/12, Culmore/Steelstown 061226, Irvinestown, Kilrush) and a this-week link date
   over an old misread (Ballybrack "5th & 6th November" typo, Ballyfermot 2022 kids' sheet, Louisburgh). Now the
   same rules; added `?bulletin_date=` queries are ignored. 18 status-ok parishes were out of the books.
4. **Old parish upload beat the recipe** (Inver: Saturday upload printed 29/11; MCN had 06/12). Uploads printed
   before the week fall back to the recipe.
5. **Early next issue refused as "unchanged since last week"** (Kilbarron posted 06/12 on Fri 04/12; a 29/11 late
   pickup stored it as last week's). New status field `last_pdf_first_seen` (backfilled from history); a file
   first seen Friday+ of last week is not an unchanged leftover.
6. Shared dated newsletter page (St Carlo Acutis 5th–6th Dec: Ardfinnan, Newcastle, Touraneena) no longer failed
   as "same web page". 7. Heading dates >14 days ahead ignored (Dunboyne read as 13/02/2027).
8. Generic stale rescrape no longer prints an accordion archive for `only_current_accordion` recipes.

Test harvests ✅: kincasslagh, kilbarron, glenfin-parish, inverparish (log: "Upload … older issue; using the
recipe"), drive-1kna8f6t54, ardfinnan, newcastlefourmilewater, touraneena, dunboyne. Raphoe diocese re-harvest
47734043350: book 22 of 26 (was 17); missing only Gortahork + Newtown Killea.

Truly not posted (checked 07/12 ~02:00): Gortahork (parishpress.net file from 05/11), Newtown Killea (permanent
link file 13/11, 14–22 Nov). Ardara's newest post is 29/11 ("Week beginning 29th") — it now enters the book under
the existing "Mass list reaches this Sunday" rule; Frank to say if last-Sunday papers should count.
**Glencolmcille**: carrickonline has a "5 / 6 December 2026" panel (real), but capture is broken — the book got
panel titles only (rescrape fallback, now blocked); accordion isolation still fails on that panel. Needs a look.
Other dioceses, still failing with a this-week file seen: kilmovee (recipe picks a 2019 GDPR form), clones
(timeout), malinparish, parishofclaudy (.docx), bellaghyparish (permanent page 29/11, dated 6-Dec PDF exists) —
recipe-level. False *ok* spotted: glenariffeparish (Oct file), moyraverty (June Mass schedule) — the book keeps them
out but status says ok. Book rebuilds dispatched 02:30 for 11 dioceses: status ok 472 → 485.
Live 02:50: parishpress.ie/dioceses/raphoe/ says 22 of 26, missing Gortahork + Newtown Killea. That book still has
Glencolmcille's junk panel-title pages; a Raphoe re-harvest was dispatched ~02:55 with the guard (Glencolmcille
should then show as missing, honestly) — check it. Still status-ok but out of a book at 02:50: bekan, durrow,
roscrea (Ossory/Tuam/Killaloe re-runs), plus Dublin/Armagh ones whose re-runs were still going.

### 07/12/2026 02:00 — arrival days, mid-week pickups, 2–3-week-stale audit (Frank)

- **Late pickup now runs Tue–Fri 09:30 + 15:30** (was Sun evening + Mon only). The scanner already ran 4x daily;
  parishes posting Tue–Fri were published only the next Sunday, by then "last week's".
- **Arrival days:** `harvester/arrivals.py` + `parishes/arrival_log.json` (first sighting per parish per Sunday,
  recorded by `write_parish_status`; clash-merge keeps the earliest in `mega_pdf_git.merge_arrival_logs`; added to
  harvest.yml git add). Stale parish pages add "This parish usually posts its newsletter by <day>." when late in
  2+ recent weeks. Seeded from git history 22/11–06/12: Randalstown (Tue), Armagh, Clonegal (Wed), Portstewart (Thu).
  History before 21/11 isn't in git; the log will sharpen weekly (esp. now pickups run Tue–Fri).
- **2–3-week-stale audit (17):** genuinely late on their own sites — Abbeyfeale, Ardagh-Carrigkerry (22/11),
  Cloyne (29/11), Laragh (22/11), Cabinteely, St Oliver Plunkett (15/11), Gorey (Newsletter_221126.jpg),
  Greenhills (22/11), Clontuskert (diocese card). Iona Road = monthly "Parish Link" (not weekly). Unresolved (no
  files visible, WP media API off): Kinsale, Dromod, St Malachy's, Ballinlough, Tralee (Kerry page), Limerick
  cathedral (pinned fileID).
- A background agent is fixing **false "missing"** (Raphoe first: e.g. Kincasslagh dated 12/12 = likely a two-week
  6 & 13 Dec bulletin), then all dioceses — see its own entry.
- Frank: use smaller models (Sonnet/Haiku) for helper agents unless the job needs the big one.

### 06/12/2026 23:20 — ChurchMedia + MCN website sweeps (Frank)

- `churchmedia_sweep.py` and `mcn_sweep.py` now also record each channel/church's own website (`WEB` lines).
  ChurchMedia: 124 channels, 89 with a website, 39 not on our records (several funeral homes / CoI / a university —
  ignore). MCN: 1,500 profiles, 52 "websites" but nearly all donation links — useless for sites; its 71 newsletters
  matter more.
- Acted on: **Togher (Louth)** 8 Nov pin → /parish-bulletins/ listing; **Clonaslee** → own site
  clonasleeparish.ie/newsletters-2026.html (kandle card stale); **Kimmage Manor** → MCN church 42. Louth already
  covered by alias (Darver & Dromiskin ok). Butlerstown covered via St Paul's.
- Leads not finished: Ballina (newsletter-66.pdf, no date in name), Ashbourne (liturgical names in a 2025/08
  folder), Larne (larneparish.co.uk/parish-bulletins — nothing visible to GitHub), Dromod (dromodparish.ie
  /churches/parish-newsletter/), Kilmacud site stops in Sept, Lucan/Rasharkin/Hannahstown/Ardrahan sites show no
  newsletter. New parishes to add: Aclare (MCN 607), Kentstown (MCN 628) — GAMEPLAN.

### 06/12/2026 22:25 — Frank's finds: 4 more parishes fixed and test-harvested ok

- **Monasterboice** (Frank: www.monasterboiceparish.com/bulletins) — JavaScript app, PDFs on public Supabase storage
  named YYYY-MM-DD-…; browser recipe (newest dated PDF link). ✅ test harvest.
- **Celbridge** (Frank: celbridgeparish.ie/newsletter) — same platform, signed links that expire (never pin);
  browser recipe; evidence row repointed. ✅.
- **Killorglin** — Kerry page's Newsletter tab dates it by the Saturday (5th December); switched from
  archive_pdf_with_printed_date to http_scrape_newest_pdf. ✅.
- **Dungannon** (Frank: news.html?bc=News) — two-week bulletin titled 'Parish Bulletin ^ & 13 December 2026'.
  Two engine fixes: link-text dates now compete with slug dates (an old dated slug won before), and a repeated
  link keeps its title text instead of the first empty picture link; `&amp;` unescaped. ✅ (prints the post, 4 images).
- Refused once and not to retry: reading a site's Supabase API key from its scripts to list storage directly.
- Magherafelt confirmed merely late (newest 29/11) — off the needs_frank list. Greenhills' page still shows 22/11.
- Lesson (Frank): search "<parish> bulletin" first before calling anything stuck.

### 06/12/2026 22:00 — extension showed no parishes: status file over 1 MB (fixed)

- Cause: `parishes/parish_status.json` passed 1 MB with the 14:56 harvest (1,150,085 bytes; 1,034,634 at 01:41).
  Over 1 MB GitHub's contents API returns empty content, so the extension's Problems (and its refresh) failed —
  not the PAT, not the needs_frank change (that shrank the file slightly).
- Fixes: (1) the file is now written compact (862 KB) by `write_parish_status`, `apply_slice_missing`,
  `mega_pdf_git` merge and `date_saved_bulletins.py` — works for the extension Frank has now; test guards < 1 MB.
  (2) Extension 1.61.55/1.61.56: content-less API answers fall back to the raw file; reading never needs the PAT
  (raw public files when no key, refused key or rate limit); the key is only for sending.

### 06/12/2026 21:20 — Problems tab = only parishes Claude is stuck on (Frank)

- Frank: show him only "the really hard ones ... the ones you're banging your head against", not stale parishes a
  volunteer will update. New `parishes/needs_frank.json` ({key: why}). When it exists, `parish_status.py`
  (`_apply_needs_frank`) makes ONLY those parishes actionable, and each row gets `frank_reason`; a listed parish
  drops off by itself once it is ok. Delete the file to go back to the old rule.
- 15 on the list now: magherafelt, dungannon, monasterboice, ederney, stmarysbelfast, killorglin,
  stmarysportglenone, threepatrons, iskaheenparish, lucansouth, celbridge, ardboe, bandon, kiltulla, fohenagh.
  Not listed on purpose: stale-but-working parishes (138), kandle.ie's 27 unchanged files, Clonfert stale cards.
- Extension 1.61.54 shows "Claude is stuck: <why>" first. **Claude: add a parish only after real tries fail;
  remove it if you fix it.**

### 06/12/2026 20:30 — failing-parish fixes after the Sunday harvest

- **Fixed and live-harvested 06/12:** Derriaghy (was pinned to a September image → `http_scrape_newest_images` on
  ?page_id=262), Cong-Cross-the-Neale (wp-json found nothing new → scrape /elementor-23901/ for `.pdf`). Both
  proved by fetch-check replay for 2026-12-06, then late pickup → ok. Count 463.
- Melmount: cap 12 → 20 (Advent news page prints 17 pages); Derry late pickup dispatched 20:30.
- Killorglin: Kerry page now lists `5th-December-2026.pdf`; `-2026.pdf` pattern added but the printed-date check
  refuses it (not headed 06/12 — maybe not Killorglin's). Guard kept.
- Dead ends: Woodford's own site (woodfordgalway.com/newsletter) last updated 30/08; Monasterboice now serves
  GitHub a 1.7 KB challenge page; Dungannon's bulletin pages carry only a month ("parish-bulletin----december-").
  Other Clonfert stale ones (Clontuskert, Fahy, Killimor, Lawrencetown, Lusmagh, Mullagh, Portumna) have no own site
  found — diocese cards not updated.
- Magherafelt: "Target crashed" twice (Sunday + Derry re-run) — not transient; page print too heavy. Next.
- fetch-check `mode: replay` now targets this week's Sunday (or a `target: YYYY-MM-DD` line), not a fixed 29/11.

### 06/12/2026 18:10 — Sunday harvest report

- Scheduled harvest 14:08 ✅, OCR 14:57 ✅. Deploy 15:37 failed with GitHub's "Deployment failed, try again later";
  re-dispatched 18:02 ✅ (live checked).
- **454 ok at the Sunday run** (last Sunday's same run ≈382; 475 was last week after Mon/Tue late pickups).
  Stale 138 (many Sunday-afternoon posters), replay failed 26.
- 05/12 fixes: doonbeg, moyraverty, charleville (.doc via WPDM), glenariffe, faughart, ardlea, confey, rathdrum ✅.
  Still failing: congcrosstheneale (wp-json found no new PDF), dungannon (no "parish-bulletin" post found),
  magherafelt (browser crash — transient), monasterboice (yearless "6-december" slug not dated), melmount (17 pages
  > 12 cap — check whether a Christmas supplement before raising), killorglin (Kerry archive has no 06/12 PDF yet),
  derriaghy (image + net error), stmarysbelfast (bad SSL cert), ederney (403 from GitHub).
- Clonfert: only 4/24 ok — diocese-card PDFs still dated 29/11 at 14:00. Late pickup for clonfert_diocese +
  derry_diocese dispatched 18:05 (run 47682949277). Portumna page says "Latest bulletin we have: 29/11/2026" (honest).
- **Regression fixed:** the 06/12 05:44 parish scan switched the Achonry duplicate of Cloghan-Banagher back on
  (no evidence row → "no_evidence"). `_unskip_recipe` now never re-enables `duplicate_of` recipes; copy re-skipped.
- Live: archive links present (Raphoe, Clonfert, Dublin, Down & Connor, Ardara); home Christmas banner says 303 parishes.

### 06/12/2026 00:20 — mailing list finder running; wording; website safety draft

- Frank approved the Apps Script (setupEmailIn logged "Ready"). Outreach.gs + updated EmailIn.gs are in the project.
  **findParishEmails is running** (batches of 120 a minute, missing parishes first). First pass picked diocese-office
  and school addresses: fixed (diocese-hosted parish pages read only the parish's own page; addresses shared by 3+
  parishes flagged; school/.sch.uk and template "mysite.com" addresses dropped, also from rows already found);
  one-finder-at-a-time lock; resetMailingList (refuses once anything was sent). New "Website notes" column: no https,
  copyright years old, old WordPress/Joomla, not for phones.
- Request wording: Frank's version, **without** his diocesan role (his call, 06/12). Address comes from EMAIL_ADDRESS
  so moving off bulletins@raphoepastoral.ie is a one-line change. **Nothing sent to any parish.** Sending needs
  "yes" in the sheet AND Frank running sendRequests by hand.
- uploader/SECURITY_ADVICE_DRAFT.md: separate, calm website-safety note for parishes with real risk signs. Not sent.
- Open question for Frank (two hats): run Parish Press outreach from its own address/account instead of the
  diocesan Workspace — e.g. bulletins@parishpress.ie forwarded free to the script's mailbox.

### 05/12/2026 23:45 — email-in live test + mailing list (Outreach.gs)

- **bulletins@raphoepastoral.ie works up to the script:** alias added to digitaladmin@, Gmail filter labels it
  "Parish bulletins" and skips the inbox, EmailIn.gs is in the "Parish Press Uploader" Apps Script project. A test
  email (Inver's real PDF, from falcarraghapp@gmail.com) arrived and was labelled at 23:31. **Waiting on Frank:**
  the Apps Script "Authorisation required" → Allow (only he can approve it). Then map falcarraghapp@gmail.com →
  inverparish in the Senders tab to finish the test.
- **No parish email addresses existed anywhere** (contacts files have websites only). New
  `uploader/apps_script/Outreach.gs`: finds addresses on parish websites (missing parishes first; Cloudflare-hidden
  and "[at]" addresses too), checks each domain has a mail server (Google public DNS), keeps everything in the
  private sheet's "Mailing list" tab (repo is public — never commit addresses). Sends ONLY rows Frank marks "yes",
  only when he runs sendRequests / sendFollowUps by hand. Tracks bounced / auto-reply / replied / sending
  newsletters / no reply yet every 15 min.
- **No open tracking**, on purpose: Apple Mail fakes opens, Outlook hides them, and EU/Irish rules want consent for
  tracking pixels. The email asks for a one-word reply instead — the honest "a human read it" signal.
- `upload/parishes.json` now carries each parish's public `website` and `found` (for the finder's order).
  801 parishes not found this week, 621 of them with a website; ~180 have none (diocese directories next).
- Still to agree with Frank: wording (uploader/EMAIL_REQUEST_DRAFT.md), follow-up interval, quiet-sender reminders.

**Please add a dated entry here every time you work on the project** (newest
at the top): what you changed (commit hash), what you proved live, what
broke, and what you left half-done. Keep it short — 3–6 lines. This is how
Frank and Claude find out what has happened between sessions; Claude reads
this section first when Frank asks it to pick up the work. If you are using
an AI assistant, ask it to write the entry before you finish.

Format:

```
### DD/MM/YYYY — <your name>
- Did: …  (commit abc1234)
- Proved live: … (run id / URL)
- Broke / unsure: …
- Next: …
```

### 05/12/2026 (23:30) — Claude (email-in)
- Frank: parishes email newsletters to **bulletins@raphoepastoral.ie** instead of using the uploader. Built `uploader/apps_script/EmailIn.gs` (+ `emailin_selftest.js`, test_email_in_selftest_2026_12_05), `uploader/EMAIL_SETUP.md` (alias + Gmail filter + paste + setupEmailIn), `uploader/EMAIL_REQUEST_DRAFT.md` (request + one follow-up; NOT sent). Saves into "Uploaded by parishes" with the upload naming → harvester/parish_uploads.py unchanged.
- Safety: unknown sender → Check label until Frank maps it in the private sheet; non-newsletter emails wait; 'please confirm' → Confirm label; reminders only as Gmail drafts (one per quiet spell of 3 Sundays). Gmail threads a parish's weekly same-subject emails, so the query does not exclude Done — the Log tab dedupes by message id.
- Waiting on Frank: EMAIL_SETUP.md steps; his yes before any parish is emailed.

### 05/12/2026 (21:30) — Claude (stale ≥4 weeks: pinned recipes)
- 62 parishes stale at 08/11 or older. Main fault: the 13/11 'leftover 08/11' session **pinned** recipes to that week's file/post, so they can never move on (tests in test_leftover_08_11_pins.py enforced the pins).
- Unpinned (scrape the listing; tests updated): **Magherafelt** (newest_html, /category/bulletin/, post slug 'bulletin-'), **Moyraverty** (http_scrape ugd list; dry-run 22/11), **Charleville** (/newsletters-2026/ WPDM cards — JAN 2027 change to /newsletters-2027/), **Dungannon** (newest_html, home page, link text).
- Code: post picker reads 'bulletin-29th-of-november-2026'; falls back to dated link text (two-Sunday 'X & Y Month Year' counts from Y−7); scraper reads WordPress Download Manager cards (title date + ?wpdmdl link) and converts old Word .doc (OLE) via LibreOffice.
- Already fine for Sunday: Cloghan & Banagher (page has 29.11.2026). Faughart's /archives/ has newsboard-06-12-2026 — check Sunday why 29/11 missed.
- Honest stale (parish stopped posting there): Bundoran/Magh Ene (media library stops 08/02/2025), Holy Redeemer (bulletin page frozen 2008), Killenummery (last upload 18/11, file name reused 'Tempate-May…' but printed 21/22 Nov).
- 22:00: **Ardlea** (St John Vianney) — page links only optimised copies '…page one.jpg.opt…' since mid-Nov; image finder now uses the original and reads yearless '6 Dec, page one'. Dry-run: 29/11 images → PDF. **Glenariffe** — recipe now /whats-on (Bulletin menu); 'Sunday of the Year' read as Ordinary Time; newest is 15/11 (honest). **Chapelizod** — archive stops 31/05, home page 08/11: parish not posting (honest).
- Still pinned / not done: dromoreparish (stcolmans bulletins.php has no plain links), dromara (Weebly, links not in HTML), mulhuddart (Wix list has no readable dates), churchtown. Chapelizod/Glenariffe/Ardlea pages show no links — not checked (WebFetch approval pending). 11 kandle.ie parishes have no date at all — look at what kandle.ie actually holds.

### 05/12/2026 (19:45) — Claude (failing-fetch triage)
- harvester-fetch on the 19 'replay failed / blocked / timeout / ssl' start pages (run 47553843554):
  - **Load fine now** (failure is in the recipe, check after Sunday 06/12): attymass, confey, derriaghycatholicparish, ederney, killorglin, melmountparish, monasterboice, rathdrum, stmarysbelfast.
  - **SiteGround sgcaptcha to every token** (needs the browser path): stcolmcillesholywood, stgerardsparish, stmarysportglenone, threepatrons.
  - **403 to everything from GitHub** : iskaheenparish, malinparish, lucansouth (also pinned to 8/11 PDF).
  - **Dead start URL (404)**: ardboe (canva site gone), bandon (/bulletin/). Web search found no replacement yet.
  - Timeout: stmatthewsparish.
- fetch-check `replay` mode has no browser: >15 replays that need one exceed the 30-min limit (run 47550764123 cancelled). Use harvester-fetch for bulk triage.

### 05/12/2026 (15:40) — Claude (new sources; SiteGround fix)
- Mailchimp/email-archive search: search engines barely index campaign-archive pages — dead end. The same searches surfaced parish sites; most already ok.
- **Cong, Cross & The Neale (Tuam)** — was link_only on the diocese page. Its own site lists every weekly PDF since 2023; recipe now `wp_json_newest_media` on congcrossnealeparish.com. Dry-run: 6th-December-2026.pdf (624 KB).
- **Harvester GET fix (all SiteGround-type hosts):** the Chrome token got 202 (body without 'sgcaptcha') then 502; short tokens got 200. `_fetch_bytes_with_retries` now tries the short-token ladder once on any 202 and on 429/5xx. Test: test_challenge_short_token_2026_12_05. New fetch-check mode `harvester-fetch` shows each token's answer.
- **Doonbeg (Killaloe)** — was pinned to 2026_11_08+Newsletter.pdf; now scrapes doonbegparish.com/churches (06/12 already up; no 29/11 issue, so it lands at Sunday's harvest).
- Celbridge & Straffan: newsletter page is a JS app (no links in HTML) — not done.
- Both new recipes prove themselves at Sunday 06/12's harvest; check them then.

### 05/12/2026 (13:00) — Claude (archive links; text-view fixes)
- Frank: link the Google Drive archive from every diocese and parish page. Built: `archive-to-drive.yml` now records each folder's Drive id + whether it opens without signing in → `parishes/drive_archive_folders.json` (run 47519445658: 26 diocese, 447 parish folders, **0 public**). `scripts/enrich_site.py add_archive_links` adds "Past weeks — the archive" / "Past newsletters" boxes, **public folders only**, so nothing shows until Frank shares the diocese folders (not "Technical data"). Tests: test_archive_links_2026_12_05.
- **14:55 live:** Frank said yes to public viewing. The archive job now shares every diocese folder view-only (anyone with the link; viewers can download — Frank's shared-drive settings allow outside access and viewer download). Public check fixed twice (every Drive page has a Sign in button; '&amp;' in Down & Connor). Run: 26/26 public, 449 parish folders. Deploy added archive buttons beside 'Download PDF' + a box above the other-parishes list on 475 pages; verified live (Raphoe, Ardara, Ardara folder signed-out).
- Portumna's two-week issue ("Sunday 22nd … & Sunday 29th November 2026") was hidden as last week's → `_joined_second_sunday` in `ocr/bulletin_layout.py` (body + masthead label). Live: Portumna text shows; label still 22/11 until the next OCR run.
- Loughrea was a false ok: the html print captured the cathedral's *list* of newsletters. Now the diocese card PDF; live text is the real 29/11 newsletter.
- The existing Christmas pages (/christmas/, built 01–02/12) already do what I re-proposed — check them after 06/12.

### 05/12/2026 (11:00) — Claude (Clonfert finished properly)
- Frank thought Clonfert was done; it was only 5 of 24. Missed on 04/12: each clonfertgalway.ie parish card has a **Download Newsletter** button → `/wp-content/uploads/2021/01/<Parish>-29th-November.pdf` (the diocese reuses the 2021/01 folder, so folder ≠ date; the media API shows them as 2021, which is why they were invisible).
- 18 Clonfert recipes now `http_scrape_newest_pdf` on the card (href `/wp-content/uploads/2021/01/`). Woodford moved to the shared Ballinakill/Woodford file (its own site stopped 30/08). Dry-run replay: all 18 real PDFs, dates right (12 at 22–29/11; Killimor 2025, Lawrencetown May, Lusmagh/Mullagh July = honest stale).
- Proved live 05/12: late-pickup run 47511341049 (input must be `clonfert_diocese`) → OCR → deploy. parishpress.ie/dioceses/clonfert/ says '12 of 23 parish bulletins were found' (+Duniry via Tynagh). Site ok 466 → 475. Clonfert hero slide (St Brendan's Cathedral, Loughrea, Vanessa Kennedy CC BY 2.0) live on the home page.
- Left: Kiltulla (card has no PDF), Fohenagh & Killure (card slug unknown). Stale on card: Clontuskert/Clostoken 22/11, Ballinakill+Woodford 15/11, Fahy, Lawrencetown, Lusmagh, Mullagh, Killimor.
- Bug to look at: Portumna and Loughrea PDFs are in the collated PDF but their text view says 'There is no bulletin for this Sunday' — `ocr/bulletin_layout.body_should_be_hidden` probably reads Portumna's two-week '22nd–29th November' issue line as 22/11 (before the week). Loughrea not checked (robots block WebFetch).

### 05/12/2026 (02:00) — Claude (relook at 275 found websites)
- fetch-check `mode: links` on every non-ok parish's found website; 26 showed a 22/11–06/12 link. Most were shared partners, honest stale (Corofin, Gorey, St Oliver Plunkett) or junk matches.
- **Now ok 29/11:** St John's Kilkenny (stuck since June — /newsletter/ NLnn-DD-MM-YYYY.pdf), Wexford (was pinned to 08/11 — now stacks newest Sunday-<Month>-<day>-N-scaled.jpg, up to 4), Balally (first current file since 2020). Ardagh-Carrigkerry now on its own site (newest 22/11 → honest stale).
- Bugs fixed: (1) scraper scored site icons/thumbnails (cropped-…-32x32.jpg) as dated files; (2) a yearless file name in a far-off upload folder (Balally /2020/06/Newsletter-28th-29th-November.pdf) was dated by the folder — scraper now reads the name and stamps the date, and freshness ignores a folder 2+ months from the named month (Dromod's neighbouring-month case kept). (3) Recipe patterns of '/wp-content/uploads/' alone let in calendars and other posts' images — use a file-name pattern.
- Left: Ballyvourney (screenshots in a post), St Anthony's Clontarf (thumbnails only), Drumgath (Webflow PNG), Stamullen (blank print). `parishofroslea` is an old unused duplicate of `roslea` (ok). ok = 466.

### 05/12/2026 (00:30) — Claude (Clonfert added — Frank's yes)
- **Clonfert is now the 26th diocese**: 24 parishes (gcatholic.org + catholicbishops.ie), `parishes/clonfert_diocese_bulletin_urls.txt`, `_contacts.json`, `recipes/clonfert/`. Registered in dioceses.json, site_builder (LIVE_DIOCESES, OCR and evidence keys), parish_status, newsletter_brain, harvest.yml, trainer 1.61.53. No hero slide yet (optional).
- clonfertgalway.ie cards (20 of 24 found by guessing slugs) carry no parish website links; the site's API is closed; its old diocese site hosted newsletters only up to 2024. Websites found by hand search.
- **ok 29/11:** Tynagh (+ Duniry & Abbey, alias — one "TKAD" newsletter on tynaghkilleen.com), Loughrea (loughreacathedral.ie newsletter page, printed). **Aughrim-Kilconnell** ok (churchtv.ie numbered PDFs; already 06/12). Woodford: woodfordgalway.com/newsletter page not updated since 30/08 — honest stale.
- Fix on the way: "Sun. 6th Dec. - 10.30 am" read as 2010 — dash before a clear time no longer a year (841bd63).
- Late pickup 47446511833 builds the Clonfert page. Still placeholders: 19 parishes (no site found yet) — candidates for the uploader.

### 04/12/2026 (23:15) — Claude (webcam-provider sweep)
- **ChurchMedia.tv:** `scripts/churchmedia_sweep.py` (fetch-check `mode: churchmedia-sweep`) — /api/search finds 123 channels, 25 carry a newsletter. New: **Milltown (Kerry)** and **Burren / St Mary's Clonallon** (Dromore) now read ChurchMedia; both already show 06/12, so ok from Sunday. Balally's ChurchMedia file is from Nov 2024 — no gain.
- Fix: ChurchMedia's `?cb=` is the **upload time** (Unix seconds). Newsletters are now stamped with the nearest Sunday, like MCN (8aa2240). Ardee, Portaferry, Castlegar were "ok, no date"; my re-test fetched their 06/12 file, so they show stale until Sunday (ok 463 → 460 — my doing, self-heals Sunday).
- **churchservices.tv:** WordPress media has no weekly newsletters (newest July 2026, novenas) — nothing to gain.
- New fetch-check modes: `pages`, `api-endpoints`, `json`, `wp-media`.

### 04/12/2026 (22:30) — Claude (shared bulletins, churchtv.ie, Clonfert)
- **Shared bulletins:** 61 parishes share a neighbour's bulletin. Only 26 were linked in `harvester/parish_aliases.py`; 35 were just a recipe note, so the site showed Schull, Goleen, Clonakilty, Glin, Sallins… as missing. All 35 linked now with combined names (e.g. "Bantry Family: Bantry, Caheragh, Goleen, Muintir Bháire, Schull"), plus a guard test: a "Harvest once under X" note without the alias fails CI (957d459). Kildysart left out (its shared newsletter stopped in 2025).
- **churchtv.ie** hosts ~12 parishes' weekly PDFs in one WordPress media library (fetch-check `mode: wp-media`). All the ones in our dioceses are already ok; Aughrim-Kilconnell and Caltra are **Clonfert**.
- **Clonfert is the only diocese of 26 with no parish list at all** — GAMEPLAN H, needs Frank's yes.
- Councils: only Mayo (mayo.ie) hosts parish newsletters that we know of; searches found nothing similar elsewhere.

### 04/12/2026 (21:45) — Claude (MCN sweep — Frank's idea)
- `scripts/mcn_sweep.py` reads every MCN.live church profile (POST /Website/ProfileDataByJson/{id}). Run via fetch-check: `mode: mcn-sweep 1 1300` (all) or `mode: mcn-ids 42 306 …`. 1,300 ids → 71 churches carry a newsletter; ~20 Irish ones we weren't using, nearly all for parishes already ok via their own site (Kimmage, Monaghan, Dunfanaghy, Killybegs, Banbridge, Rathmore, Donagh; Kentstown = Beauparc 629; Aclare = Tourlestrane).
- New: **Carrick-on-Suir & Faugheen** (MCN 726) ok 29/11. Ballaghaderreen (MCN 306) recipe added, but its MCN file is Easter 2024 → honest stale; it'll pick up a new upload.
- Fix: MCN cards with no date in the title now take the **upload date** (createdAt → nearest Sunday; Mon–Tue = Sunday before, Wed–Sat = Sunday coming). Before, Ballaghaderreen's 2024 file passed as this week's (cf50f62). ok = 463.
- Re-run the sweep now and then: new churches join MCN.

### 04/12/2026 (20:45) — Claude (sweep of the ~485 "diocese page only" parishes)
- Sorted them by their notes: 236 Facebook-only (parked), 136 confirmed no website, ~45 shared/duplicate keys already harvested under a neighbour (Bantry family, OneFaith, Mountrath-Ballyfin, Kildare town, Shannon West, Kinvara…). Re-probed the 41 own sites with fetch-check links: every live one is already covered by its partner parish. So the pool is mostly genuinely unharvestable until parishes post or get the uploader.
- Honest stale (parish hasn't posted): Barryroe/OneFaith (12/10 — covers 7 West Cork parishes, worth a nudge when outreach opens), Greenhills (22/11), Ballybunion (no 29/11). Holy Rosary Belfast: Wix embed, scraper can't see it.
- Fixed: harvester HTTP fetch now retries short/honest user-agents *unverified* after a Chrome 403 on a broken-certificate site (mucknoparish.ie) — 0bcce30. Castleblayney ok 29/11 (this run via discovery rescue). ok = 462.

### 04/12/2026 (19:40) — Claude (DearFlip flipbooks — Frank's find)
- Frank spotted Templeogue's newsletter is a **DearFlip flipbook** (PDF behind the ⋯ menu). Mullagh is the same plugin. Both now `http_scrape_newest_pdf` + `post_slug_patterns` → **ok 29/11** (run 19:35). ok = 461.
- Real bug found on the way: the scraper scored any *undated* file whose address changed since last week as "this Sunday" — so the site **favicon** won and was wrapped into a 3–5 KB PDF. The rule now covers undated documents only, never images/logos (9545da7). No ok parish relied on it.
- Trainer 1.61.52: fingerprint recognises DearFlip and offers the hidden PDF.
- fetch-check modes for next time: `links`, `compare`, `scrape` (step trace), `replay` (runs replay_recipe on GitHub). Note: replay there uses a different file name, so last week's URL is not looked up — the favicon bug only showed in a real harvest.

### 04/12/2026 (18:00) — Claude (parishes stuck on the diocese page)
- 42 parishes show "stale" only because they posted **06/12 early**; they come back on Sunday's harvest by themselves. The keep-this-week fix stops midweek re-harvests dropping found parishes from now on, but can't bring back ones already dropped on 03/12.
- New tools: `discovery_probe.py --source found` (put `source: found` in `.github/discovery-probe.txt`) probes parishes' own websites from `found_websites.json`; `fetch-check` with `mode: links` lists the newsletter links each page offers.
- Moved off the diocese page onto their own site: **ok 29/11** Holycross-Ballycahill, Edenderry, Caherconlish-Inch, Rathmolyon (Enfield), Castlepollard (browser download — InfinityFree blocks scripts); Churchtown-Liscarroll ok (monthly); Ballygar (picked 06/12 post early); Moynalvey (only 06/12 up yet). Stamullen (and, until 19:35, Mullagh/Templeogue): own-site weekly posts found and the right 29/11 post picked, but the print comes out nearly blank (embed/JavaScript) — old recipes restored, leads in operator_notes. Added a plain-HTTP fallback for printing posts when the browser is refused (f107f4e).
- Leads not done: Ballyvourney (newsletter is screenshots in a post), Listowel, Larne (Wix), Abbeyfeale shared by Templeglantine/Tournafulla? (ask Frank), Kildysart/Kilfidane (last posts 2024–25, dead).

### 04/12/2026 (15:00) — Claude (trainer saving fixes under the wrong parish)
- Found: when the Parish Trainer doesn't recognise a website it invents a key from the hostname and files it under the **last diocese picked** (`ph_last_diocese`). No evidence row has that key, so the harvest never runs it. Today: aughavascloone (Cork & Ross) = Ardagh's `aughavas`; attymassparish / dioceseofkerry (Down & Connor) = Achonry `attymass` / Kerry `ballybunion`; corofinbelclare (Cashel) = Tuam `cummerkilmoylan`. It also overwrote `thecathedral` with a pinned dated PDF.
- Did: moved each fix onto the real parish, unpinned Aughavas (NL1773 → scrape Docdownloads for newest NL) and the Cathedral (ddbfe43, 10e7cb0). Added `scripts/tidy_trainer_recipes.py` — does that automatically (match recipe addresses to evidence rows; never overwrites a parish that is already ok). Manual for now: `python scripts/tidy_trainer_recipes.py --dry-run`, then without `--dry-run`.
- Proved: Aughavas test harvest 47353881666 → ok, NL1777.pdf. Cathedral ok 29/11. Attymass: the parish site's "latest" PDF is from 2022, so kept mayo.ie (b88e768). Ballybunion: no 29/11 issue posted (22/11 then 06/12); it wrongly falls back to 25/10 rather than 22/11 — check after Sunday.
- 14:45 check: late pickup 47330388816 success; CI green on dd32df3; ok = 456. 9 early-06/12 parishes (Swords, Crumlin…) still stale until Dublin/Clogher/D&C late pickup 47346434668 finishes (running), Raphoe 47348293934 queued.
- Next: Frank to decide whether the tidy runs hourly by itself (commit + test harvest). Proper fix is in the trainer: refuse to push a key with no evidence row and ask "which parish is this?".

### 04/12/2026 (14:00) — Claude (Bruckless)
- Found: 11 `Bulletins/current/*.pdf` were tracked in git though gitignored, so old copies came back with every checkout and the date check judged them when the fresh download wasn't at hand. Bruckless (Drive folder, right file 26.11.29.pdf picked) was rejected as 13/09 for weeks. Untracked them (c39c739).
- Proved: Bruckless test harvest 47347464244 → ok 29/11. Raphoe late pickup queued to put it on the page.

### 04/12/2026 (13:45) — Claude (auto-updater thread, fixes)
- Did: clock time after a month no longer read as a 2-digit year (546b5dc; Athlone "29th Nov. 11.15 am" was 2011). Keep-this-week fallback: a saved copy whose own printed date is this week, or the published copy of an undated newsletter with a this-week file address (c2f7abc) — 9 parishes had lost 29/11 when 06/12 was posted midweek.
- Proved: Athlone test harvest 47335527210 → ok 29/11. Parish Trainer self-update installed on Frank's PC (1.61.49 → 1.61.50 by the updater, 12:27).
- Running: late pickup 47330388816 (9 scanner-proved parishes); late pickup 47346434668 queued for Dublin, Clogher, Down & Connor to win back the 9.
- Open: Antrim prints "2nd APRIL 2017 – 5th SUNDAY OF LENT" at the top of its 29/11 newsletter (parish template); still stale. Dunboyne read as 13/02/2027.

### 04/12/2026 — Claude (auto-updater thread)
- Did: **Parish Trainer updates itself** (cc93f61, 1.61.50): `extension-latest.yml` publishes `parish_trainer.zip` + `version.txt` to release **trainer-latest** on every `extension/` change; `extension/updater/` (one-time `install-updater.ps1`, scheduled `update-parish-trainer.ps1` every 15 min) copies new versions into the folder Brave loads; `background.js` reloads itself when manifest.json on disk changes. To ship: bump the manifest version, push. Setup steps: `extension/updater/README.md`.
- Proved: release trainer-latest has the zip (605 KB) and version.txt "1.61.50". Not yet proved on Frank's PC (needs his one-time setup line + one reload).
- Started late pickup 47330388816 for 9 scanner-proved parishes in 6 dioceses (464 ok before).
- Next: Frank runs the setup line; check the late pickup lifted the count.

### 03/12/2026 (19:45) — Claude (handover thread)
- Did: section 0 refreshed: 460 ok, keep-this-week fix, 448 no-website parishes searched (17 found), Mayo council page caveat, Search Console stats and uploader receiver now on; "waiting on Frank" table trimmed to five items.

### 03/12/2026 (13:50) — Claude (handover thread)
- Did: section 0 "START HERE" at the top of this file: Frank's rules, counts (441 ok / 1,312), priority pools, what is switched on, what waits on Frank.
- Proved: Cloudflare PDF offload ran in deploy 47117124344 (440 PDFs to parishpress-files.pages.dev); live-pdf-check 47117834495 passed.
- Next: see section 0.

### 08/12/2026 — Claude (PDF.js "Could not draw page 2" thread)
- Did: Ardara's logo image (Raphoe mega page 2) had an empty ICC colour profile; MuPDF shrugs, PDF.js cannot draw the page. `harvester/pdf_tidy.py` now rewrites such colour spaces as DeviceRGB/Gray/CMYK (`repair_doc`), re-draws any page MuPDF still errors on (image + hidden text), and logs it; `html_capture.py` runs the same repair on freshly printed web pages. `scripts/fix_published_pdfs.py` repaired the committed files in place (page counts unchanged) and cropped empty margins (CropBox) on pages whose content fills <=80% of the page, e.g. Drumholm (Raphoe p9).
- Proved: no MuPDF warnings on any of 558 PDFs after the fix; tests in `tests/test_pdf_broken_icc.py`. Live: check after deploy.
- Unsure: `docs/mega_pdf/*` was already clean at HEAD (the OCR run of 08/12 re-saved it); only the harvest copies in `mega_pdf/` still carried the bad profiles.

### 03/12/2026 (afternoon) — Claude (survey + newsletter hunt thread)
- Did: forensic survey (report doc for Frank). Web-searched all 448 parishes with no own website (6 agents in parallel hit the shared search limit; pace 1 agent, ~170 searches/hour, no fetches). 94 hand-found pages/leads in `parishes/found_websites.json` (`how: "hand: …"`; the weekly finder never replaces them, 1ca4288, a28a81f). Galway's cards moved to clonfertgalway.ie (6 parish sites added). Recipes: Rush, Holy Family Killothegrange (weekly HTML posts), Bonnybrook (own PDF only). Fixed: vision-cache tests read the real cache on runners, so EVERY single-parish test harvest failed today (conftest autouse fixture). Fixed: midweek one-diocese re-harvests demoted 12 of Sunday's ok parishes (next issue up, timeouts) — `keep_this_weeks_downloads` in harvester/report.py (f7f7ec1).
- Proved: test harvests ok 29/11 for Rush, Killothegrange, Bonnybrook; scanner proved 14 hand-found parishes for 29/11 (Athlone, Donore, Duleek, Johnstown, Kilcloon, Kilsherdany, Knockninny, Shrule, Templeglantine …). Late pickups queued (serial; slow).
- Unsure: the 12 parishes lost today (Castleblayney, Magheracloone, Edgeworthstown, Rathowen, Mohill, Ardfinnan, Bree, Durrow, Inistioge, Kilmacow, Mooncoin, Ardee) stay lost until Sunday's harvest. mayo.ie council page (20 parishes, 13 used) runs 1–2 weeks late. An undated file can still be accepted as ok (Bonnybrook took a Jan diocese PDF until its patterns were narrowed).
- Next: check the late pickups put the 14 + Dublin 3 live; ~300 searched parishes have no website at all (Facebook or nothing) — they need the parish uploader (GAMEPLAN Priority).

### 03/12/2026 — Claude (parish uploader thread)
- Did: Frank's WordPress uploader rebuilt for the static site (GAMEPLAN G1): `docs/upload/` page, Google Apps Script receiver `uploader/apps_script/Code.gs` saving to the archive shared drive, `harvester/parish_uploads.py` hook in `main.py` (upload of the week beats the recipe), `scripts/fetch_parish_uploads.sh` in both harvest jobs, `parish-uploads.yml` pickup every 30 min, `/upload/` kept out of search. Tests: `tests/test_parish_uploads.py`; receiver checked in a mock run, page checked in Chromium.
- Proved live: not yet. Nothing happens until Frank does `uploader/SETUP.md` (no secrets needed beyond the Drive ones he already set).
- Next: put Frank's `/exec` URL in `docs/upload/config.js`, do one test upload for a Raphoe parish, check the re-harvest and the live page. No links go to parishes until Frank says so.

### 03/12/2026 (afternoon) — Claude (gameplan / GoatCounter / Cloudflare thread)
- Did: PDFs now served from free Cloudflare Pages (parishpress-files.pages.dev) after Frank added CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN. New read-only `live-pdf-check.yml` (+ scripts/live_pdf_check.py). Weekly stats: GoatCounter working (287 visitors 26/11–02/12).
- Proved live: deploy 47117124344 moved 440 PDFs, 4,552 links; live-pdf-check 47117834495 shows Raphoe + Ardara PDFs load from Cloudflare in a browser, no errors. Dublin mega (38.6 MB) stays on GitHub.
- Search Console working 03/12 evening (run 47184307208): 282 Google clicks, 14,303 impressions for 26/11–02/12, top queries "<parish> newsletter/bulletin".
- Waiting on Frank: example parish pages for GAMEPLAN F.

### 03/12/2026 — Claude (gameplan / GoatCounter / Cloudflare thread)
- Did: GAMEPLAN gets Frank's "find first, ask later" priority, item F (generated pages for parishes without a website, plan only until Frank shows his examples) and the Cloudflare Pages PDF plan in C2. Built `scripts/offload_pdfs.py` + deploy step "Serve PDFs from Cloudflare Pages (free)", off until the two Cloudflare secrets exist. weekly-stats.yml accepts other GoatCounter token secret names; reports say why a read failed (HTTP status).
- Proved: weekly-stats run 47105638627 (before the fix) still had no GOATCOUNTER_API_TOKEN, so Frank's secret has another name; Search Console now returns an HTTP error (service account not yet a user of the property).
- Unsure: re-run 47106651308 after the fix still found no token under any of the nine names, so Frank's secret name is unknown (asked him). Search Console: HTTP 403, the service account must be added as a user of the property.
- Later 03/12: the variable was only the site code; Frank added `GOATCOUNTER_API_TOKEN`, and after a date-format fix run 47112424042 reports 287 visitors for 26/11–02/12 on ops-reports weekly-stats/.
- Next: Frank to add the service account as a Search Console user, make the free Cloudflare account and add the two secrets.

### 03/12/2026 (early) — Claude (Facebook-only parishes thread, follow-up)
- Did: mDocs scrape no longer lets an old yearless row ("6th December", a 2020 file) beat this week's dated row; Portstewart was stuck on that. Portrush & Bushmills → alias of portstewartparish. Ardee & Collon now churchmedia (slug church-of-the-nativity-of-our-lady). Kildress skips the undated Oct 'Weekly-Bulletin.pdf'.
- Proved live: Armagh, Derry and Down & Connor re-harvested; Portstewart (Portrush & Bushmills), Clonleigh & Strabane, Carnlough & Glenarm pages built, ok 29/11.
- Unsure: Ardee & Collon's churchmedia file was still the 22/11 issue on 03/12, so it may read a week behind.

### 02/12/2026 (late) — Claude (Facebook-only parishes thread)
- Did: checked all 58 parked Facebook-only parishes (Armagh, Clogher, Down & Connor, Derry, Raphoe) for a non-Facebook bulletin; no Facebook scraping. New recipes: Coalisland, Kildress, Termonfechin, Dundalk St Joseph's, Newbridge, Darver & Dromiskin, Haggardstown & Blackrock, Killeeshil, Carnlough (Wix). New aliases: Strabane→Clonleigh, Strangford→Saul & Ballee, Glenarm→Carnlough, Kilkerley/Knockbridge/Louth→Darver & Dromiskin (bdcfeda4 and before). New read-only `webcam-dig.yml` (MCN/churchservices newsletter finder). Fixed a crash in scripts/freshness_probe.py.
- Proved (single-parish test harvests, ok for 29/11): all 9 recipes above; aliases proved from the bulletin text. Late pickup for armagh, down_and_connor, derry started 21:48 UTC to build the pages.
- Unsure: Carnlough PDF prints its date as a split word, so the date read is empty (bulletin is the 29/11 one).
- Next: Portrush & Bushmills share Portstewart's bulletin, but the portstewartparish recipe is stale since 2021 (fix it, then alias). Ardee & Collon may be on churchmedia (church-of-the-nativity-of-our-lady). MCN cameras with newsletters and no recipe: Emyvale, Banbridge St Patrick's, Ballykinlar, Dundrum & Tyrella, several Donegal ones (see webcam-dig run). The other ~40 have nothing outside Facebook.

### 02/12/2026 (night) — Claude (dated-pin rework thread)
- Did: 28 broken dated pins reworked from GitHub site looks (scripts/site_look.py; a bare URL line lists every link). 21 recipes now read the parish listing page (449b77f5, 71fbac3a, 46d1a40d). The scraper reads DearFlip flipbook PDFs and camelCase filename dates. The St Carlo twins mirror Ardfinnan. Unskipped/repointed Bonnybrook, Tullamore, Clonduff, Ballymun Road, St Pappin's and Westport (3c3ddbab, d32a7b63).
- Proved (single-parish test harvests, ok for 29/11): Kilmichael, Sacred Heart Belfast, Tullylish, Mourne Road, Bree, Bearna, Cherry Orchard, Blessington, Mohill, Blackrock Road, Caherdaniel, Lurgan St Paul's, Ardfinnan, Westport, St Pappin's, Ballymun Road, Tullamore (via site discovery).
- Waiting on parish (recipe ready, nothing newer online): St Oliver Plunkett, Clontarf St John's, Killeentierna, Faughart, Boherbue, Killorglin. Nothing online: Bandon (since Sept), Wexford.
- Needs Frank in the trainer: Monasterboice, Charleville, Lucan South, Doonbeg.
- Next: check Clonduff/Bonnybrook retests; Midleton (undated slug) and Holy Family Killothegrange still open; 73 dated pins left in tests/data/dated_pin_recipes.txt.

### 03/12/2026 — Claude (OCR thread: free reader limits, odd dates)
- Did: free AI readers made to last all dioceses (feeb2b49). On 02/12 the
  events step had used Gemini's 500/day and Groq's vision-model tokens before
  OCR; OCR now keeps Gemini (`AI_ROUTER_GEMINI_MAX=0` in ocr-bulletin.yml) and
  events don't use `qwen/qwen3.8-27b`. Pages are read one at a time, each read
  saved 14 days in `Bulletins/ocr_vision_cache.json` (`ocr/vision_cache.py`),
  next Gemini/Groq model tried when one model's day is used up.
- Dates: undated-link rows (Carnlough) now record the front page's printed
  date; weekend week ranges ("Sat 28 Nov – Sun 6 Dec 2026", "’26") read as
  that Sunday. 10 of 65 undated rows this week get a date; gold set 59/60.
  Monkstown, Donaghmore, Togher were already counted with 29/11/2026.
- Next: check the first OCR run after 08:00 UTC (allowances reset) shows
  Gemini/Groq across many dioceses and "Saved read" lines in the reader table.

### 02/12/2026 (night) — Claude (OCR thread: GAMEPLAN 15, 19, 13, 14g)
- Did: 76 one-bulletin regex patches replaced by one dictionary rule,
  `join_split_words` (7ca4c251); checked on 72,579 real lines. PyPDF2 → pypdf
  **held at 4.3.1** (011fb8be, e84cb0f0): 5.9/6.17 turned é into Ø on 15 of
  120 bulletins and lost 6 dates. Gemini OCR is a plain REST call, SDK removed.
- Gold sets (item 13): `tests/gold/` 60 hand-checked bulletin dates + 30
  hand-checked text lines (6 Irish); `tests/test_gold_sets.py` fails if a score
  drops. They found and this fixed: 7 missed heading dates ("29th November,
  2026", "29/11/2026"…), R.I.P./P.P./N.S. being deleted (85+ lines), (A)/(R/D)
  codes dropped, "(Peggy)Connolly" lost, Irish "muid d’ainm" glued, Calibri
  ligatures (BenneƩ, Oǘce, Coīee). Scores: dates 58/60, text 0.946 → 0.996.
- Reader count (item 14g): `ocr/reader_count.py` → `Bulletins/ocr_readers.json`
  and a "Pages by reader" table in each OCR run summary.
- Next: first OCR run after this shows the reader table; Cookstown spaced date
  and Moyvane "’26" years still missed (gold set lists them).

### 03/12/2026 — Claude (gameplan thread)
- Did: `harvester/keep_this_week.py` (called from main.py after fetch): a re-run in the
  same target week keeps a parish's already-accepted newsletter (published
  docs/parishes PDF + parish_status last_pdf_week == target) instead of dropping it.
  Before this a Thursday re-run of 13 dioceses gained 13 but lost 18. Proved live:
  "📌 Kept" lines for St Patrick's Belfast and Salthill.
- Live-vs-records gap: parishes made ok by one-diocese harvests reach the site only
  when OCR runs for that harvest (late pickup starts OCR at its end; GITHUB_TOKEN
  dispatched harvests do not trigger OCR by themselves).
- Next: confirm live count after the queued late pickups; Skibbereen / Ardfinnan
  "same web page as 2 other parishes" need recipe work.

### 02/12/2026 (night) — Claude (gameplan thread)
- Did: scanner fetch made tolerant of simple volunteer sites
  (`scripts/batch_bulletin_probe.py` `fetch`: browser agents, www/no-www,
  http/https variants, one no-cert-check pass after SSL failure; unreachable
  rows now carry `fetch_error`). On 54 "blocked" sites the old fetch opened 1,
  the new one 20; 14 addresses no longer exist (DNS).
- Plain http parish sites are accepted by late pickup (`discovery_fallback`). Never force https.
- New `scripts/find_parish_websites.py` + `find-parish-websites.yml` (Wed/Sat 04:40):
  finds own websites for unfound parishes from diocese cards, Frank's 29/10
  list and web search; writes `parishes/found_websites.json`, which the scanner
  and harvest site-discovery now use. `parishes/missing_parishes.json` lists
  Raphoe parishes on no list (searched by web only).
- File-name dates: 29Nov26, 2026.11.29, nearest-reading for D-M-YY (`harvester/utils.py`).
- Repo size step a: `parish-pdfs-to-release.yml` zips parish PDFs to the week's
  Release; deploy fills missing PDFs from it. Step b (stop committing PDFs) waits
  on a deploy proving the fill, and needs the OCR thread.
- Next: read the finder results, add found Raphoe parishes as evidence blocks;
  recipes for the ~168 few-clicks-deep sites (Arklow thread has the evidence).

### 02/12/2026 (evening) — Claude (gameplan thread)
- Did: Christmas Mass times table (GAMEPLAN B8) in `scripts/enrich_site.py`
  (`christmas_mass_times`): each /christmas/<diocese>/ page opens with
  Parish | Christmas Eve | Christmas Day, times as printed. 31 parishes on
  the 29/11 newsletters; tests in `tests/test_enrich_site.py`.
- Drive archive re-laid as Diocese > Parish > dated PDF + text (see 02/12 late afternoon).
- Next: check the table on the live site after deploy; Monday 07/12 harvest check.

### 02/12/2026 (late afternoon) — Claude (OCR speed thread)
- Did: OCR speed (6b929782): skip dioceses whose mega PDF content is
  unchanged (`ocr/ocr_done.py`); shared cache for PDF text/Tesseract between
  convert + generate (`ocr/ocr_cache.py`); cleaned-line memo; 4 Tesseracts at
  once; numpy column finding; no 0.5 s/parish summary sleep without a Mistral
  key; Groq text model list (llama-3.3-70b-versatile = 404); events reused for
  same week+text and never wiped to [] when no AI answers. Stitcher drops
  repeated pages within one parish file (b724bb79; Salthill = 1,680 pages).
- Proved live: local A/B on 29/11 megas, pages byte-identical (Cork & Ross
  5 min → 41 s, Achonry 107 s → 31 s). OCR run 46881155955 (all 25, first
  run, AI working) 54 min; rerun 46890624343 kept 22, re-read the 3 that a
  newer harvest changed, ~10 min. Kerry text page live 13:35.
- Broke / unsure: Groq gpt-oss-120b now answers events but hits 429 often;
  38 "AI returned non-list" events replies in the full run. Galway shrinks
  only after the next Galway stitch.
- Next: look at the non-list events replies; pace Groq events calls.
- Later 02/12: events spread over Groq's free models on 429 (fc8ccda0);
  wrapped/cut-off replies read; empty Groq answers try the next model and
  gpt-oss gets reasoning_effort=low (ba123b8e). Proved: OCR runs
  46896631420–46906416220 kept 25 / re-read only Meath (~2 min); Meath
  events via Groq + Gemini, 2 parishes kept saved events when no AI answered.

### 02/12/2026 (late afternoon) — Claude (gameplan thread)
- Did: Frank added the Drive secrets. Archive job reads back what landed
  (9c896036). Weekly stats report built (df172da0), waiting on
  GOATCOUNTER_API_TOKEN. Plan for C1–C3 written in GAMEPLAN C.
- Proved live: Google Drive shared drive "Parish Press archive" holds
  2026/2026-11-29 (2,343 files, 359 MiB: events, mega_pdf, ocr, parishes,
  reports; run 46924819606) and mega PDFs for every week back to 20/09
  (Releases; 27/09 and 20/09 have 5 dioceses only).
- Next: check 06/12 harvest live (Mon 07/12 09:00), then C1–C3 with the
  OCR work; C4 history rewrite on a date Frank picks.

### 02/12/2026 (midday) — Claude (gameplan thread)
- Did: Ballygall retrained on WordPress media (28b060de). Honest success
  rates, Ardagh contacts BOM (17cd2d78). Cloghan-Banagher only in Ardagh,
  keashparish duplicate (3125067b). Monday late pickups 09:30 + 15:30
  (8177a309). One finding engine: scanner runs the harvest's site search and
  writes finds to discovery_memory.json (cc6800a8, 0bee11f2). Harvest push
  treats docs/reliability.json as generated (02f7a818). Recipe Brain daily,
  commits only wins (5f14f6a1). Housekeeping E16–E19, E22 (a869774a).
  Trainer catalog generated from site_patterns.json (c2d3ea12). Google Drive
  archive job (33b29476).
- Proved live: manifest.json shows Cashel 3/46 = 6.5%, Ardagh 11/40.
  Scanner run 46877086889: 7 bulletins found by the merged engine, 65
  parishes written to discovery memory (196f945f). Ballygall `ok` 29/11 in
  parish_status (run 46877056547) but not on the live Dublin page until
  Dublin is re-harvested.
- Broke / unsure: Ballygall's saved file is a print of the 28/11 post page
  (its wp-json was not reachable); the seasonal newsletter may read as stale
  from 06/12. Archive job skips until Frank adds GDRIVE_SERVICE_ACCOUNT_JSON
  and GDRIVE_ARCHIVE_DRIVE_ID. One Pages deploy failed on a GitHub API
  hiccup; the next ones passed.
- Next: Frank's Drive secrets → first archive run; A4 stats line; C1–C3
  (stop committing PDFs); check 06/12 harvest live.

### 02/12/2026 (late) — Claude (project thread, dated pins)
- Did: 21 week-pinned stale recipes tried on wp_json_newest_media, each
  proved by a single-parish test harvest. Kept 9: Emly, Donnybrook,
  Sandyford, Claregalway, Bekan, Shanagolden (ok 29/11), Kinsale, Dromod,
  Clogherhead (newest on site). Reverted 12 with a note (f37c2018,
  1cbb83b9, bc41e914, be5c5b8e). Frozen pin list now 87.
- Proved live: status ok 406 (19:07). Live site not re-checked since 383.
- Broke / unsure: Antrim showed ok on an undated October
  "Bulletin-website.pdf" during its test; recipe reverted, row corrects at
  the next Down & Connor harvest.
- Next: Sunday 06/12 check (scheduled 21:00); remaining pins need a site
  visit (trainer) or rely on the scanner rescue.

### 02/12/2026 (evening) — Claude (project thread, finding parishes)
- Did: scanner finds now rescue stale/failed recipes when proved by bytes +
  link date (7b8fbacf), also when the recipe returns an old file (c34c48ae),
  with a second date read (URL + saved-file reader) when the quick reader sees
  no printed date (9e96e957). Scanner retries with plain agents, falls back
  to the home page for dead dated seeds, sweeps all ~840 leads per run
  (3b77e2c7). Derry preview re-made (3ee0a583). Three late pickups run.
- Proved live: Arklow back on the Dublin page (29/11 text). Found this week
  349 → 400 in parish_status (17:25); live site 383 at the 16:58 deploy.
- Broke / unsure: Holywood + St Patrick's Belfast block GitHub runners;
  Monkstown, St John's Kilkenny, Dunboyne still stale (dates not provable).
  Dublin/Meath/Ossory round-3 harvests were still running at 17:25.
- Next: Sunday 06/12 full harvest check; dated-pin batches (tests/data/dated_pin_recipes.txt).

### 02/12/2026 (afternoon) — Claude (project thread)
- Did: Arklow `no_evidence` found and fixed: the OCR job committed the harvest
  artefact's older `report.json` over main (rebase `-X theirs`), rolling rows
  back; Arklow's row was lost (81b0f10f). Status no longer calls shared
  parishes (Grange Park, Moone, Kilmacrenan) or duplicate recipes
  `no_evidence`; six duplicate recipes marked inactive with `duplicate_of`;
  test that every active recipe has an evidence row (8223db40). Dated-pin
  ratchet: 96 pinned recipes frozen in `tests/data/dated_pin_recipes.txt`,
  no new ones allowed (GAMEPLAN E4 step 1).
- Proved live: nothing yet. parishpress.ie still shows "Updated 29/11/2026"
  with stamps from 01/12 20:05. Arklow should return with Sunday 06/12's harvest.
- Broke / unsure: 1 test fails before and after these changes:
  `derry_mega_bulletin_p1.jpg` is 272 KB (limit 200 KB). Tracked parishes go
  1,318 → 1,312 at the next status rebuild (duplicates no longer counted).
  Ballygall needs a retrain on key `ballygall` (site posted an "Advent and
  Christmas newsletter" 28/11). Arklow's 29/11 file was once read as 04/10.
- Next: check 06/12 harvest + Arklow live; fix dated pins in batches; merge
  `site_discovery.py` into the batch scanner; OCR speed (section 6).

### 02/12/2026 — Claude
- Did: freshness trap, year misreads, duplicate guard, OCR readers and
  pacing, late pickup + OCR queue, stats, Search Console, Bing, Christmas
  pages, seasonal touches, titles, share button (30/11–02/12; see section 4).
- Proved live: 8-diocese re-harvest 46700950276 → 349 found; OCR queue
  46798253046 done 02/12 03:49; GoatCounter visits; Search Console sitemap
  read (1,595 pages).
- Broke / unsure: Arklow dropped to `no_evidence` (section 5.1).
- Next: section 6.

- 07/12/2026 (Claude, helper): Blaris (Lisburn) page fixed. Empty purple boxes = Adobe-Japan1 CID fonts the site PDF.js cannot load (no CMap folder). New `harvester/pdf_tidy.py` (called from `stitch_mega_pdf`) re-draws such pages as images with a hidden text layer, drops blank pages and, on newsletters over 6 pages, clear filler only; advert pages stay in the PDF but are left out of the text version; "Shortened from N pages" line + `<key>-full.pdf` on the parish page. Display name "Blaris (Lisburn)". Published Blaris PDF fixed now; mega PDF / text version follow on the next harvest. Every dropped page is in the harvest log.
- 07/12/2026: redeploy nudge after a Pages artifact error (Blaris/tidy push).

- **08/12/2026 (helper5)** pdf_tidy: drops flat/dark-block pages (>=90% one colour, <30 chars, no date/time), crops
  small-content pages to content+4% (vector text kept, banner strip added), logs low-res images and web captures whose
  newest date is before the week; html_capture hides in-article share widgets (Ardara's black block was Heateor share
  icons). Hero: "Full newsletter (N pages)" button, duplicate "Tap to read the text version" box removed.
  `scripts/pdf_quality_sweep.py` -> `docs/PDF_QUALITY_SWEEP.md`.

### 08/12/2026 — Ballycastle calendar OCR

08/12/2026: Shared PDF extraction rejoins detached, geometrically verified ordinal suffixes and the viewer preserves printed schedule row breaks. Ballycastle's 16th, 17th and 20th December services match its original PDF in the rendered local output; 34 focused tests passed. Verify regenerated parish and diocesan pages before closing.

### 09/12/2026 00:05 UTC — final scheduled Dromore check

- The [old County Down bookmark](https://www.parishpress.ie/parishes/dromore/dromore.html) redirects to [Dromore parish](https://www.parishpress.ie/parishes/dromore/dromoreparish.html); the genuine [Clogher Dromore](https://www.parishpress.ie/parishes/clogher/dromore.html) remains separate. The County Down page links out to St Colman’s original. The PDF reopened with the printed date 6 December 2026, the Dromore masthead and All Saints, Ballela; SHA-256 unchanged from the earlier check.
- The 6 December searchable issues are still absent for Dromore, [Dromara–Drumgooland](https://www.parishpress.ie/parishes/dromore/dromara-drumgooland.html) and [Ballon–Rathoe](https://www.parishpress.ie/parishes/kildare_and_leighlin/ballonrathoe.html). Ballon–Rathoe still links to its dated original. [Late pickup 48165647767](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48165647767) was running; no duplicate harvest was started. Verify the matching parish and edition in both PDF and OCR before closing the findings.

### 09/12/2026 05:27 UTC — live late-pickup check

- [Late pickup 48165647767](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48165647767) finished. Reader checks independently opened the correct hosted 6 Dec PDFs and confirmed corresponding searchable sections for [Dromore](https://www.parishpress.ie/parishes/dromore/dromoreparish.html), [Dromara–Drumgooland](https://www.parishpress.ie/parishes/dromore/dromara.html), [Ballon–Rathoe](https://www.parishpress.ie/parishes/kildare_and_leighlin/ballonrathoe.html), and [Dromahair](https://www.parishpress.ie/parishes/kilmore/dromahair.html). Dromahair PDF/OCR names Killargue and Newtownmanor, not Caltra. The former /parishes/dromore/dromara-drumgooland.html holding route is now 404; link to /parishes/dromore/dromara.html as canonical.
- [Millstreet](https://www.parishpress.ie/parishes/kerry/millstreet.html) still displays a holding page after pickup; the dated [official original](https://millstreet.ie/archives/220487) is available. Not new published coverage.
- Derry regression: the live [broadcast page](https://www.parishpress.ie/christmas/derry/broadcast/) and parish viewer again label Coleraine “DMA Parish (Claudy area)”; broadcast citations still point to #panel-ocr. Review why the later publication reintroduced the stale label; do not distribute the full media list. Raphoe events page still showed McElhinney’s and Teelin notices.

### 09/12/2026 05:34 UTC — Coleraine recurrence fixed in staging

- [0be12c5](https://github.com/Raphoe-Diocese/parish_harvester/commit/0be12c5ab4ef9b25924b8f92eff5fda6007ea79f): run 48208286292 reported six HTML repairs, but `enrich_site` subsequently read a stale `dmaparish` display name from staged status and rebuilt both the parish title and Christmas listings. Normalize the exact stale alias in staged status too; leave tracked status, other parishes and source PDFs unchanged. Use the four actual OCR lines as curated excerpts, not combined day-and-times paragraphs that only matched the start of the OCR panel.
- Four focused regression tests passed. Replayed live 6 Dec OCR through production citation validation and reader/broadcast generation; all four links hit the correct main parish anchors and original timings remain unchanged. Pages deployment and real reader check still pending. Do not distribute the full Christmas media copy. The old diocesan-directory St John’s website returned 503, but the [current DMA homepage](https://dmaparish.com/) and [original 6 Dec bulletin](https://dmaparish.com/pdf/061226.pdf) both opened.

### 09/12/2026 05:36 UTC — same-name parish audit

- Scanned the live sitemap: 15 slugs occur under more than one diocese. Direct fresh checks found 11 parish-page titles borrowing another diocese’s identity. Some also adopted a 6 Dec bulletin date even though they were holding pages. [0e2f2be](https://github.com/Raphoe-Diocese/parish_harvester/commit/0e2f2be13d547ea67b632513de962bf7d3475ba8) scopes title/status and Christmas and community-event OCR lookup to the diocese; curated validation applies the same guard. Four regression tests passed, plus the four Coleraine tests. Replayed all 11 affected live pages and two good counterparts: all 11 titles corrected without changing Dromore Donaghmore or Dublin Monkstown, and a repeat made zero changes. Live rollout still needs verification. The two St Paul’s (Butlerstown) alias pages need their own identity review; this fix does not rename individual parishes.

### 09/12/2026 05:41 UTC — both publication fixes verified live

- [Pages run 48237278414](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48237278414) succeeded. All 11 same-slug parish titles on the affected holding pages now name the right diocese without inherited 6 Dec dates; dated Dromore Donaghmore and Dublin Monkstown are unchanged. Coleraine’s correct title and four linked OCR lines were verified on the Derry reader and broadcast pages, in the copied broadcaster text, and on the parish viewer; the national Christmas page and diocesan directory retain the correct name and no false unlinked status row. This does not clear the full Christmas copy for outlets.

### 09/12/2026 05:46 UTC — exact Raphoe sources and omitted confession session

- Re-read Milford group and Donegal Town/Clar archived 6 December PDFs. The full church/date quote now uniquely disambiguates an exact single-line OCR focus; validated staged viewers reject nonunique or missing focus rather than silently linking to a generic panel. [scoped fix](https://github.com/Raphoe-Diocese/parish_harvester/commit/a0e50c2dc12456eeafe150efde329f53d6a822d3). Production replay with current public OCR passed three focused tests and yielded exact anchors for 13 Masses and three confession rows, including Fri 11 Dec at St Peter's Milford, previously omitted as incorrectly marked past. Glenvar remains withheld because the venue label conflicts with the diocesan directory. No full media clearance. Await live reader and copied broadcast verification.

### 09/12/2026 05:50 UTC — local names, aliases and new sources

- [fae5889](https://github.com/Raphoe-Diocese/parish_harvester/commit/fae5889d83a97755d7aee73ad124abc582e13d32): Glenvar confirmed not a different church. The Diocese of Raphoe calls it St Mary’s, the architectural record names St Mary Star of the Sea (1862, same as the diocesan record), and the parish’s [December original](https://milfordrathmullanparishes.ie/wp-content/uploads/Parish-Newsletter-Sunday-6th-December.pdf) gives Star of The Sea Church, Glenvar at 6pm Christmas Eve. The exact linked row (#pp-source-110) passed source validation/replay. No Christmas Day Mass printed. New deployment needs direct live confirmation; do not clear the full media list.
- [7856998](https://github.com/Raphoe-Diocese/parish_harvester/commit/7856998a602945d822f7dfbcbaa8a1a0ed8f3084): Source scout found two genuine missing 6 Dec newsletters. Ardara/Kilclooney's community-site archive correctly lists the current exact Holy Family article first; /news/ did not. Lucan South/Church of Divine Mercy's current original PDF is explicitly linked from its homepage; don't predict the file's issue number. Both are date-bound in the late pickup queue; archive selection proved directly, production harvest and publish are not yet verified. Do not count Stamullen & Julianstown's 6 Dec HTML issue as harvested; direct automated fetch returned CAPTCHA. Bohermeen is already live, not a new find. Use local church/company/community and diocesan names, printed masthead/date and source evidence before accepting matches; one joint issue counts once.

- 09/12 06:20 UTC live Raphoe recheck: reader, broadcast page and its copy text each had the 14 checked Masses and three confession slots, with all 17 row links opening the exact OCR lines on the main parish viewers. Kerrykeel Christmas Day #108, Donegal Town Eve #186, Glenvar Eve only #110 (both church names), Milford Fri 11/18 #120–121 and Kerrykeel Mon 21 #124. These checks do not clear the full media schedule.

- 09/12 Stamullen & Julianstown: followed the parish’s own newsletter archive to the [actual 6 Dec HTML issue](https://sjparish.ie/newsletter/second-sunday-of-advent-6th-december-2026/); it opens in a normal browser after the site’s automatic check. No original PDF link is offered on the article. Christmas Liturgies confirms the six Masses and confession notice logged in REVIEW_FINDINGS; both Meath Christmas views omit them. Live Parish Press OCR is a diocesan directory and linked PDF returned 404. Repo newsletter brain and discovery-memory files had no matching alias entry at this check. Do not treat a rendered article as an automated pickup; preserve the original link and prefer the printed issue heading plus internal schedule over the erroneous date badge.

### 09/12/2026 — one-off fixes vs unattended rules

- [8f8f228](https://github.com/Raphoe-Diocese/parish_harvester/commit/8f8f2283a60472467dc0b2a36cf5f77c1882c483): shared-site source selection uses the publisher’s exact church key and current issue date; tested on the real Saintfield & Carrickmannon two-page original, with Carryduff kept separate. The discovery fallback now follows at most two dated, same-site article links after normal sources fail; tested on the Lucan South archive pattern. The Lucan South regression no longer requires a November filename. 201 targeted tests passed (one expected failure), no new-week harvest claim.
- [12509d4](https://github.com/Raphoe-Diocese/parish_harvester/commit/12509d463a1c174ef63e9f944c4688e81ad98ee9): OCR now skips only when the current PDF, map and both dated texts match their receipt. 36 targeted tests passed. This guards reuse, not later deploy sanitization. The [6 December Kilmore fix](https://github.com/Raphoe-Diocese/parish_harvester/commit/edf7cf6dd6cf3b8958e87af14626313ebf62f235) restores that edition only; live PDF/map hashes and 19 searchable pages verified in [Pages 48277531380](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/48277531380). Align OCR and Pages source selection before claiming no recurring mismatch. No manual harvest run was triggered for this batch.
- **Still manual/scoped:** Stamullen’s 6 Dec original and seven verified service notices are one issue, not a recurring recipe. St Eunan’s early Christmas notice uses a manually supplied archived issue/page. Some Christmas citations were hand-reselected after OCR split paragraphs; retain the exact church/day/time requirement and withhold ambiguous matches rather than falling back to a time alone. Named community event edits remain issue-specific; general duplicate merging is already coded and conservative.
- **Next repeatable source repairs:** Mulhuddart still pins one November Wix file even though the publisher uses monthly editions. Charleville no longer pins a PDF, but its archive URL hardcodes 2026; find the actual year tab and test the rollover before enabling it. Ferns Kilrush had Clare in its learned memory despite the verified site being Kilrush–Askamore; authoritative matching must happen before a discovery win is saved.
- Monday 14 Dec acceptance check: use Sunday’s scheduled run without rescue triggers. Check which stages finished on their own, match PDF/map/text, and report exact published coverage; don't clear the Christmas feed for outlets on the strength of regression tests alone.
- [8be40c0](https://github.com/Raphoe-Diocese/parish_harvester/commit/8be40c0524a05c3fab325f54198d32d965a57a3f): converted the manual Ferns Kilrush rejection into a repeatable origin rule. Removed only the wrong Clare memory row; scanner, fallback and learned memory cannot bring it back. Clare’s own key and other shared-host aliases remain valid. 27 focused discovery tests passed; wait for a fresh scanner run before claiming live discovery coverage.

### 09/12/2026 — Christmas source gate and Stamullen archive

- Stamullen inactive recipe now identifies the parish’s [weekly HTML archive](https://sjparish.ie/newsletters/), not the diocesan directory. Unattended requests to the archive and exact issue returned the publisher’s access-check page, and no alternative publisher file was proved. Do not mark weekly pickup fixed.
- Christmas review now records why the 6 Dec native source is withheld (unverified or outside freshness), rather than silently dropping Stamullen. No extension of the freshness gate: 19 Dec still valid, 20 Dec requires the source to be rechecked. The 14 and 21 Dec audit checks cover this. No change to the seven verified 6 Dec notes.
- The two held Ballycastle / Culfeightrin carol quotes now match the corrected “16th” in the current OCR and the [printed newsletter, p. 1](https://parishpress-files.pages.dev/parishes/down_and_connor/ballycastleparish.pdf#page=1); this corrects a failing evidence check, not a Christmas Mass listing.

### 09/12/2026 — What’s On source corrections

- Armagh and Ardagh review findings: checked originals for all 14 reported problems. Issue- and PDF-hash-bound event records repair dates, titles, times and venues, merge corroborating notices without merging distinct performances, and hold replacement if sources change. Ardee’s crib is one ongoing notice, not a one-day event on its closing date; a malformed ongoing notice is held without blocking the rest. This week’s exact corrections are not a promise that future publications are automatically complete.

### 09/12/2026 — recurring Lucan South and Millstreet recipes

- Lucan South now follows the [parish newsletter index](https://www.lucansouthparish.net/index.php/newsletters/) to the dated article and its own attachment, not a guessed file number. Live-source replay downloaded 79,387 bytes; the masthead confirms Church of Divine Mercy, Lucan South, 6 December. The test proves that the prior issue stays stale if the next edition has not appeared.
- Millstreet's real post links are numbered and the old link filter discarded them. Its opt-in archive reader requires a same-origin, explicitly dated and uniquely matching parish-newsletter title, then prints only the selected article. Live-source replay of [06/12](https://millstreet.ie/archives/220487) produced three pages with the Ballydaly–Cullen–Millstreet masthead and printed date; this is a capture of publisher HTML, not a publisher PDF. No dated file is pinned. Do not close the publication findings until the individual pages and diocesan PDF/OCR are live.
- Reviewed event matching now preserves separate performances with different printed clocks, even if the notices have nearly identical titles.

- 09/12 late recheck: the live Gortahork reader explicitly has no newsletter while the page title/preview advertised 6 December. Title and share metadata now follow the unavailable reader when no PDF is present. The missing document is separate; flag it, do not invent a newsletter. Four known main CI failures reproduced before this batch (three Raphoe recall/junk checks and the generated Gortahork OCR-body assertion); do not clear them because the metadata or two events pages are fixed.

### 09/12/2026 — Ballyvaughan and Fanore bulletin discovery

- The [official parish site](https://ballyvaughanfanoreparish.com/index#newsletter) publishes a dated HTML bulletin. The recurring Galway recipe captures only this section and requires the exact issue date and both parish names. A real replay of 6 December yielded two pages; it refused that same page for 13 December despite seeing future Mass intentions. This is a capture from publisher HTML, not a PDF supplied by the parish. Verify the public reader and Galway combined PDF/OCR after harvest before marking it live.
- Lucan South and Millstreet replay tests now run without the async pytest plugin, which the GitHub test workflow does not install. No test expectations were weakened.
- Aghaviller’s 6 December text is on the Stoneyford community site, while the diocesan attachment is older. Logged as follow-up, not enabled or counted as verified ongoing official coverage.

### 09/12/2026 — Gortahork’s early Irish-language scan

- The original two 13 December scan images also appeared under the 6 December Raphoe combined edition. The staged correction removes only the exact two matching page-image hashes, retains the original parish PDF and Irish OCR, and labels the parish copies with the printed date. Tested with the real PDFs, map and text: 31 pages became 29 and no Gortahork section remained in the 6 December combined copy. Check live before closing the finding.
- The harvest now checks a clear, standalone masthead date in the opening lines of image-only Parish Press publisher uploads before it considers changed URLs or previously seen hashes. Tested with the original Gortahork scan: rejected for 6 December on a midweek run and accepted on its actual 13 December Sunday. Other publishers and unclear or competing scan dates keep existing rules; a date in an upcoming notice is not enough.

### 09/12/2026 — Aghaviller restores a missed bulletin source

- Aghaviller's own [5–6 December newsletter](https://stoneyford.ie/2026/12/04/aghaviller-parish-newsletter-426/) explicitly directs readers to the Stoneyford website for its newsletter every week. The older diocesan attachment is not the weekly source. The new recipe follows the same-site numbered article from the archive, but uses the printed Aghaviller weekend heading and church names to decide the issue. Real fetch through the harvester returned six pages with issue date 6 December; public publication still needs verification.
- Curraheen Road was examined as a potential recurring miss. Its rolling PDF has the parish name and Advent Sunday heading but no explicit year there. Leave the freshness rule in place until independent evidence verifies the issue.

### 09/12/2026 — outlet copy stays a draft and Raphoe source repairs

- Both radio/print pages and clipboard copies now explicitly say this is draft material for checking and may miss notices. Christmas output no longer says unlisted parishes have not published; external PDF links are preserved in copied text.
- Exact Milford group citations carry their reviewed church context as well as the short highlight. The PDF matcher still refuses any repeated context; it highlights only the intended short phrase. On the original Milford PDF text 13 cited phrases resolved uniquely with context, versus five without. Verify the temporary cue on the live parish reader before clearing any copy.
- Lurgybrack and Glenfin were checked against their original PDFs and corrected in reviewed Raphoe events. Lurgybrack points to the genuine PDF page because the timetable's OCR reading order is misleading; that is not an exact PDF highlight, so it remains a draft. Glenfin points to its tree-lighting notice rather than a same-time GAA notice.

### 09/12/2026 — tolerant filenames, strict issue checks

- Predicted PDF recipes try a few extra shapes based on the parish’s previous filename before stepping back to a previous issue: adjacent Saturday/Monday dates and punctuation variants inside a numeric date. These are short, bounded probes at the known origin, including an existing public HTTP source. A recovered file must show the right parish and current Sunday in its own opening text; an unrelated notice date or an old issue mentioning next Sunday is not enough. Ordinary download and publication safeguards still apply.
- Read Ashbourne’s real `6h December 2026` masthead as 6 December, without changing the printed numbers or words. Real original passed for 6 December and stayed outside the 13 December issue.
- A file-size change or changed URL no longer erases an explicit wrong-week date. Comparing document bytes is useful for spotting a changed file; it does not establish its issue date.

### 09/12/2026 — Ashbourne archive replay

- A live replay proved that the changed opaque-URL ranking was letting `33rd-sunday-a-2026.pdf` outrank Ashbourne’s real Advent issue and then stamping it as the target Sunday. Exact numbered Sunday/cycle/year filenames and the abbreviated Christ the King filename are now dated from their printed naming convention, not from the archive folder or the link changing. A ranking hint is no longer written as a real issue date.
- Real [Ashbourne open archive](https://ashbourneparish.ie/2025/08/11/newsletters/) replayed: the correct [6 December original](https://ashbourneparish.ie/wp-content/uploads/2025/08/2nd-sunday-advent-b-2026.pdf) won with its own date; the 13 December rehearsal rejected the previously published material. Public pickup still needs verification.

### 10/12/2026 — the source-health check must track the same parish as harvest

- The DNS checker derived a key from the display name even where harvest used an explicit recipe key. It also skipped two dioceses because their filenames lacked the `_diocese` suffix. It now uses the harvest evidence parser, probes all 26 evidence sets by default and records at most one result per parish per run. Conflicting hosts cannot create a strike.
- A DNS strike belongs to one host. An uncertain response or a move to a different host breaks the streak; missing or differently named host evidence cannot disable a recipe. A recipe paused solely by the DNS guard can retry after its exact host recovers. Manual skips stay untouched. This is a safety fix, not a claim that DNS proves a site has a newsletter.

### 10/12/2026 — one Cursillo notice and exact Gartan–Termon citations

- Rechecked the 13 December Cursillo Advent Reflection at Stranorlar against the parish bulletins. The reader and draft now build one event rather than showing full and clipped versions separately. The 9 December Donegal Town Ultreya stays a different, earlier event. The test rejects similar matches with different clocks or dates and keeps conflicting evidence out.
- Termon, Glendowan, Kilmacrenan, Coole and Golan did not have missing Christmas Masses: all nine printed times were verified in both outputs. Their old links merely took readers to the OCR panel. The updated citations match nine specific phrases in the real PDF and keep the church name as context. Verified in the staged reader, outlet draft and copied text; verify the live transient highlights before closing the finding. The outlet package is not cleared.

### 10/12/2026 — Elphin concert notices checked against the original PDFs

- The Elphin Samaritans concert repeated independently of the already fixed Ardagh listing. Verified the Athlone and Roscommon originals: Thursday 10 December, 8pm, Church of Ss Peter and Paul, Athlone. Issue-and-hash-scoped reviewed notices merge the clipped and complete versions while retaining source links.
- Friday 11 December’s Patrick Feeney concert was buried in OCR after a bereavement notice. The Ahamlish original, page 2, gives 7:30pm at St Patrick’s Church, Maugherow. The reviewed source points to the split OCR’s date/time and can fall back to the original page. No end time was inferred. Check public reader, broadcast draft and copied text after Pages; no media clearance.

### 10/12/2026 — Palmerstown date proved by its printed schedule

- The genuine St Philomena’s 6 December PDF has a filename that says November. The existing recipe finds the right download, but both fetch and publication date guards rejected it. The scoped content check now requires the exact masthead, a printed prior-Sunday collection date and the first consecutive Saturday/Sunday Mass rows. It does not trust upload dates or filenames as proof.
- Replayed the live publisher through the real fetch and report: 6 December accepted, 29 November and 13 December rejected. Confirmed the final stitch guard and the separate Dunleer stale control. This is not yet a public reader or Christmas-table repair. The original PDF backs Christmas Day 9:30am and noon; the separate official webpage, not the PDF, backs the Christmas Eve listing.

### 10/12/2026 — Keep source highlights until refresh and separate Clogher notices

- The text and in-page PDF source cues no longer time out. A reload clears both without changing the original file; opening a source link again starts a new cue. Ordinary browsing does not mark the bulletin.
- Castleblayney PDF page 4 separates the MMSC dance (Saturday 12 December, 8pm) from the Faith Mission carol service (Sunday 20 December, 3:30pm). The reviewed entries keep their own source lines. No venue was inferred. The broadcast draft shows only events in its date window and remains unapproved.
- The Stamullen Community Choir event is included from the parish’s real 29 November web newsletter: Saturday 12 December, 7:30pm, St Patrick’s National School. The generated reader and draft link to the original web passage and identify it as a web source, not OCR or a PDF. The event drops out after 12 December. No outlet copy was cleared.


### 11/12/2026 · Parish evidence

National review on fix/parish-proof-dec11. See docs/REVIEW_FINDINGS.md and the linked audit for the 10–11 December baseline. Repairs in progress. No live sign-off.

11/12/2026 · Repair branch checkpoint. The national staging replay and 268 targeted tests passed. See the latest section in docs/REVIEW_FINDINGS.md for the behaviours reproduced and outstanding checks. Verify the merge and deployment separately.

12/12/2026 · 04:00 Irish time. The pre-harvest live checks for Gortahork and Kells passed across standalone and diocesan outputs and the dated listings. The date-boundary branch resolves two reproduced CI failures and passes 93 targeted tests. See docs/REVIEW_FINDINGS.md for collection hashes, scope and outstanding checks.

- 12/12/2026, 08:30 Irish time — Rechecked the Saturday hold for Gortahork and Kells through the parish and diocesan outputs. Recovered publisher and printed-date evidence for Gurranabraher and Tallaght St Martin. Fixed a separate two-Sundays-ahead masthead case on the repair branch. See the 08:30 checkpoint at the end of docs/REVIEW_FINDINGS.md for hashes, tests and remaining release checks.

12 December 2026 · See docs/REVIEW_FINDINGS.md for #719 and the follow-up Raphoe OCR replay. Six reference events remain unmatched. Keep the Sunday release check open.
