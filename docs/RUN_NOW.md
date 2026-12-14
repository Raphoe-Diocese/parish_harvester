# Run anything now (for AI sessions)

AI sessions can push to `main` but cannot press "Run workflow" or call the dispatch API.
So every job that someone may need on demand starts from a push to a small file. Pushing a
change to that file (edit a line or add a timestamp, commit, push to `main`) starts the job.
Only the named file triggers it; nothing else is started, and a push of one of these files
never starts the harvest or the site deploy (deploy-pages only watches `docs/**`,
`mega_pdf/**`, `extension/**` and its own run-now file).

Times are Irish time. A cron with no timezone in the workflow is in UTC: same as Irish
time in winter, one hour earlier than Irish time in summer.

Watch a run: `env -u GH_TOKEN gh run list -R Raphoe-Diocese/parish_harvester -L 5`.

## Workflows

| Workflow | Runs on its own | AI session starts it by changing | File format |
|---|---|---|---|
| Harvest Parish Bulletins (`harvest.yml`) | Sun 14:00 | `.github/harvest-now.txt` | any text (runs all dioceses) |
| Late pickup of scanner-found bulletins (`late-pickup.yml`) | Sun 18:40 and 21:40; Mon 09:30 and 15:30; Tue-Fri 09:30 and 15:30; **Mon, Tue, Wed 19:10 (added 08/12/2026)** | `.github/late-pickup-now.txt` | any text |
| Pick up parish uploads (`parish-uploads.yml`) | every 30 min | `.github/parish-uploads-now.txt` (create it) | any text |
| Generate OCR bulletin viewers (`ocr-bulletin.yml`) | after each harvest; Sun 22:00 | `.github/ocr-now.txt` | optional `force: yes`, `skip_providers: a b` |
| OCR queue (`ocr-queue.yml`) | started by late pickup / uploads | `.github/ocr-queue.txt` | one harvest run id per line, `#` comments |
| Archive the week to Drive (`archive-to-drive.yml`) | Mon and Tue 07:30 | `.github/archive-now.txt` | `week: YYYY-MM-DD` (or `all`; empty = week in report.json) |
| Batch parish bulletin discovery (`batch-bulletin-discovery.yml`) | 02:15, 08:15, 14:15, 20:15 UTC daily; Sun 09:15-13:15 | `.github/batch-discovery-now.txt` | any text |
| Find parish websites (`find-parish-websites.yml`) | Wed and Sat 04:40 UTC | `.github/find-websites-now.txt` (create it) | any text |
| Site discovery probe (`discovery-probe.yml`) | push only | `.github/discovery-probe.txt` | `target: YYYY-MM-DD`, `source: found` |
| Freshness probe (`freshness-probe.yml`) | push only | `.github/freshness-probe.txt` | `target: YYYY-MM-DD`, `keys: a b c` |
| Fetch check (`fetch-check.yml`) | push only | `.github/fetch-check.txt` | `mode: ...` then URLs (see HANDOVER.md) |
| Live PDF check (`live-pdf-check.yml`) | push only | `.github/live-pdf-check.txt` | site paths, space/line separated |
| Site look / gameplan thread | push only | `.github/site-look.txt`, `.github/site-look-gameplan.txt` | one URL per line |
| OCR provider test (`ocr-provider-test.yml`) | push only | `.github/ocr-provider-test.txt` | `pdf:`, `page:`, `providers:` |
| Stitch probe (`stitch-probe.yml`) | push only | `.github/stitch-probe.txt` | `key url` per line |
| Check the parish uploader receiver (`uploader-check.yml`) | push only | `.github/uploader-check.txt` | `link: <private upload link>` |
| Webcam newsletter dig (`webcam-dig.yml`) | push only | `.github/webcam-dig.txt` | `hosts:` line then dioceses |
| Run tests (`test.yml`) | every push to main | any push | - |
| Parish site health, DNS probe (`site-health.yml`) | Mon 06:00 UTC | `.github/run-now/site-health.txt` | any text |
| Parish scan (`parish-scan.yml`) | Sun 05:30 UTC | `.github/run-now/parish-scan.txt` | `mode: both` (or `fast`, `deep`, `more`, `pasted`) |
| Recipe Brain hub scan (`recipe-brain-hunt.yml`) | daily 03:20 UTC | `.github/run-now/recipe-brain-hunt.txt` | any text |
| Bulletin Email Digest (`email-digest.yml`) | after each harvest | `.github/run-now/email-digest.txt` | any text |
| Parish PDFs to Release (`parish-pdfs-to-release.yml`) | after each OCR run | `.github/run-now/parish-pdfs-to-release.txt` | any text |
| Save run reports (`run-reports.yml`) | after the main workflows | `.github/run-now/run-reports.txt` | `run_id: 1234567890` (empty = nothing saved) |
| Deploy Parish Press to GitHub Pages (`deploy-pages.yml`) | after harvest / OCR; any push to `docs/**` etc. | `.github/run-now/deploy-pages.txt` | any text |
| Reconcile saved parish status (`reconcile-saved-parish-status.yml`) | when `harvester/parish_status.py` or `report_quality.py` change | `.github/run-now/reconcile-saved-parish-status.txt` | any text |
| Parish Trainer latest feed (`extension-latest.yml`) | on any change under `extension/**` | any file under `extension/` | - |
| Weekly visitor stats (`weekly-stats.yml`) | Mon 08:15 | (being handled separately) | - |

The files marked "(create it)" do not exist yet; add them with any content. For the
`.github/run-now/` files, add a line (for example a timestamp) each time so the file changes.
Do not create all of them in one push: each new or changed file starts its job.

## Button only, on purpose

| Workflow | Why it has no push trigger |
|---|---|
| Release Parish Trainer extension (`release-extension.yml`) | Publishes a public release (also starts on a `vX.Y.Z` tag). |
| Bump extension version (`bump-extension-version.yml`) | Commits a version change to the extension feed; duplicate commits caused failure-email storms before. |
| Cleanup stale copilot branches (`cleanup_branches.yml`) | Deletes branches (dry run is the default). |
| Retention, purge old PDFs (`retention.yml`) | Deletes files (dry run is the default). |

## Late pickup (Sunday evening only), and uploads

**Rule (Frank, 08/12/2026): midweek pickups are only for the week just past.** Monday, Tuesday and
Wednesday runs target the Sunday already published. From Thursday, parishes start posting NEXT Sunday's
newsletter, and that must wait for Sunday's full harvest. To enforce it, `harvest.yml` sets
`PP_MIDWEEK_PICKUP=1` on Monday to Wednesday (Irish time); then `harvester/bulletin_freshness.py`
(`ahead_grace_days()`, used by the freshness check, the newsletter picker and the stale log) rejects any
newsletter dated 7 or more days after the target Sunday, so a paper for the coming Sunday is never spliced
into this week's parish page or combined PDF. The late-pickup scanner list is already exact-date only
(`issue_date == target Sunday`). Sunday's own harvest keeps the normal rule.

- Late pickup runs on Sunday evening only (18:40 and 21:40 Dublin). The Monday-Wednesday runs (09:30, 15:30,
  19:10) were removed on 14/12/2026 (Frank); a midweek pickup now needs a manual dispatch. The target week is the Sunday just gone (`harvester.config.target_sunday`; the scanner ledger carries the
  same date). A pick-up is a one-diocese harvest, which rebuilds that parish's page and the diocese
  combined PDF (`docs/mega_pdf/<diocese>_mega_bulletin.pdf` and its `.pages.json`), then the OCR queue
  re-reads those pages for the text version. That is the same path as the Sunday pickup (and as
  Glencolmcille on 08/12).
- "Pick up parish uploads" (emailed or uploaded newsletters, every 30 minutes) is spliced in too:
  `parish-uploads.yml` runs a one-diocese harvest per diocese with a new upload (the harvest reads the Drive
  uploads and turns them into that parish's PDF) and then queues OCR for those runs. So the combined PDF and
  text version are rebuilt the same way. The only difference from late pickup: it does not also save a run
  report, and it waits (tries again 30 minutes later) while a full harvest or late pickup is running.
