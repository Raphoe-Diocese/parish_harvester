# Slim-down plan (written 15/12/2026, nothing in it has been done yet)

Rules for every step: one branch and PR per step; tests green; the live-site scoreboard before and after; Frank's yes before anything that changes the live site or a Sunday harvest. **Freeze: no merges from Fri 18/12 18:00 to Mon 21/12 08:00, and none on 24, 25 or 26/12**, except reader fixes. Sundays 20/12 and 27/12 (14:00 Irish) must run on code that has already been through a Sunday.

How I checked: the Haiku counts in `slim/` were re-checked against `origin/main` with `git grep`, the workflow files, `ast`, and the `ops-reports` branch. Code files on my branch and on main are identical (only data differs). Of the inventory's eight "no reference at all" files, two are not dead, one needs Frank's eye and five are dead; three more files it put on its "tests and docs only" list are live (see 2). Treat its dead lists as leads, not facts.

## 1. WORKFLOWS (34 on main, 14 push to main; plan leaves 17, and 8 push)

**Why deploy-pages.yml "fails" 48%.** The 1,002 runs in 30 days are 523 success, 294 cancelled, 98 failed, 84 skipped, 1 other (workflows.csv, newest 1,000). So only about 10% really failed. The rest is queue noise:
- It starts from four places: `workflow_run` of Harvest (525 runs in 30 days), `workflow_run` of OCR (502), OCR's own last step `gh workflow run deploy-pages.yml` (ocr-bulletin.yml line 476), and pushes touching `docs/**`, `mega_pdf/**`, `extension/**`. 525 + 502 = 1,027, which matches 1,002. One harvest therefore starts about two or three deploys.
- `concurrency: pages` with `cancel-in-progress: false` keeps one waiting run and cancels any older waiting run. That is the 294 cancelled. On 14/12 between 07:14 and 07:29 there were 35 deploy runs, about 25 cancelled.
- 84 skipped = Harvest or OCR finished red, so the `if` skipped the job.
- Real failures on 14/12 (from `ops-reports`): 5 stopped at "Validate the Christmas sources selected for publication" in the 07:16 to 07:29 burst (that gate doing its job), and "Deploy to GitHub Pages" failed at 15:50 and 18:50 (STATUS also lists 11:28 and 18:15). Each failure was followed by a green run within seconds or minutes.
- **The cause of "No artifacts named github-pages" is NOT proven.** The run reports keep only counts (`ops-reports/deploy-parish-press-to-github-pages/49365088375.md`), not the error text. The step before it (Upload Pages artifact) passed, so the artifact upload or its lookup is what breaks. The site artifact is about 1.2 GB. Do not call it fixed until the log text is seen.
- Changes (all in deploy-pages.yml and ocr-bulletin.yml; none touches harvest): (a) delete OCR's explicit dispatch, (b) drop "Harvest Parish Bulletins" from deploy's `workflow_run` list so OCR is the single publisher, (c) make the deploy step retry once (`continue-on-error` on the first `actions/deploy-pages`, a second one `if: steps.deployment.outcome == 'failure'`), (d) make run-reports save `gh run view --log-failed | tail -60` so the next failure shows its text. Expected result: about one deploy per harvest+OCR pair, so roughly 1,000 runs a month fall to about 500. That is an expectation, to be counted after the change.
- Risk of (b): a single-parish "Send & test" harvest must still reach the site. OCR runs after every harvest (502 runs against 525), so it should. Prove it with a Raphoe single-parish run before 27/12.

**Why run-reports.yml ran 2,500 times.** It triggers on completion of 10 workflows, with no branch filter. Those workflows ran 3,934 times in 30 days, including 1,286 "Run tests" (mostly PR runs on api/ and claude/ branches), 1,002 deploys and 303 email digests. Its own queue cancelled 270 of the newest 1,000. It writes one `.md` per run to the `ops-reports` branch (807 files today). Change: add `branches: [main]` under `workflow_run`, and list only Harvest, OCR, Deploy, Late pickup, Batch discovery and Recipe Brain (drop Run tests, Email Digest, Site discovery probe, OCR queue; GitHub shows those). Expected about 2,500 down to about 700. **Needs Frank's yes** if any session reads `ops-reports/run-tests/`.

**Side facts that matter.** No workflow uses a personal token, so a bot push with `GITHUB_TOKEN` never starts test.yml or deploy-pages' push trigger; that is why OCR dispatches deploy by hand. test.yml is 36% "success" only because 511 of 1,000 were cancelled by its own `cancel-in-progress` on busy PR branches (intended) and 128 were red (real).

| Workflow | 30d runs, ok % | Writes / depended on by | Decision |
|---|---|---|---|
| harvest.yml | 525, 88 | main data, Releases, artifacts; everything | KEEP (897 lines; trim later) |
| ocr-bulletin.yml | 502, 68 (112 cancelled, 35 skipped, 15 failed) | docs/ pages, mega text; deploy, release zips | KEEP; remove its deploy dispatch; absorb parish-pdfs-to-release |
| deploy-pages.yml | 1,002, 52 | live site | KEEP; fixes above |
| test.yml | 1,286, 36 | CI on PRs | KEEP unchanged |
| parish-pdfs-to-release.yml | 253, 55 (91 skipped) | zips on the week's Release | MERGE into ocr-bulletin.yml as its last job, after 27/12. It zips the committed `docs/parishes`, which must change first (5). |
| archive-to-drive.yml | 24, 100 | Google Drive archive, folder map | KEEP |
| parish-uploads.yml | 567, 99.8 (every 30 min) | `parish_uploads_seen.json`, starts harvests | KEEP |
| late-pickup.yml | 45, 91 | starts harvests Sun 18:40, 21:40, Mon-Wed | KEEP, but pause Mon-Wed crons until the older-file gate lands (STATUS item 1). Frank's yes. |
| email-digest.yml | 303, 93 | email after every harvest, even single-parish | KEEP; add `if` to run for the Sunday run only |
| weekly-stats.yml | 22, 96 | stats JSON; runs DAILY 08:15 | KEEP; rename "Daily visitor stats" |
| batch-bulletin-discovery.yml | 141, 95 | `docs/discovery/*` (published to the live site by `cp -a docs/.`) | KEEP; later move its output to `parishes/` so it is not published. Needs a one-line path change in `harvester/discovery_fallback.py` and `scripts/batch_bulletin_probe.py`. |
| recipe-brain-hunt.yml | 84, 95 | `parishes/recipes`, `site_patterns.json`, daily 03:20 UTC | KEEP; absorbs the three below |
| parish-scan.yml | 5, 100 | recipes, status, Sun 05:30 UTC (8.5 h before the harvest) | MERGE into recipe-brain-hunt.yml (`mode:`). Question for Frank: stop its Sunday cron until 27/12? |
| find-parish-websites.yml | 11, 64 (4 cancelled) | `found_websites.json`, Wed and Sat | MERGE into recipe-brain-hunt.yml |
| discovery-probe.yml | 3, 100 | `discovery_memory.json` | MERGE into recipe-brain-hunt.yml |
| reconcile-saved-parish-status.yml | 12, 92 | `parish_status.json` (third writer) | MERGE into harvest.yml as `reconcile_only` input, so one lock guards the file |
| run-reports.yml | 2,500, 73 | ops-reports branch | KEEP; shrink (above) |
| find-parish-office-contacts.yml | 3, 100 | contacts JSON; deploy listens to it | KEEP |
| site-health.yml | 7, 86 | `site_health.json`, Mon | KEEP |
| extension-latest.yml | 11, 100 | `trainer-latest` release the extension updates from | KEEP |
| fetch-check, freshness-probe, stitch-probe, live-pdf-check, uploader-check, ocr-provider-test, site-look | 196, 13, 4, 1, 1, 5, 18 | read-only tools started by a push of a `.github/*-now.txt` file | MERGE all seven into one `tools.yml` with a `tool:` choice. Update `docs/RUN_NOW.md`. |
| site-look-gameplan.yml | 2 | same script as site-look.yml | DELETE |
| webcam-dig.yml | 1 | module is still used by batch probe (`_http_json`) | DELETE workflow only |
| bump-extension-version.yml | 0 | own header: "caused duplicate commits and failure-email storms" | DELETE |
| release-extension.yml | 0 | numbered releases | DELETE after Frank confirms he uses only `trainer-latest` |
| retention.yml | 0 | "Zip archives are off"; pushes | DELETE with `harvester/retention.py` and `tests/test_retention.py` |
| cleanup_branches.yml | 0 | | DELETE after the branch clean-up (6) |
| api-worker.yml (my branch only) | n/a | | KEEP |

Count: 34 − 6 deleted − 6 (seven tools into one) − 3 (into recipe-brain) − 1 (reconcile) − 1 (release zips) = **17**. Pushers to main: **8** (harvest, ocr-bulletin, archive-to-drive, parish-uploads, batch-bulletin-discovery, recipe-brain-hunt, find-parish-office-contacts, site-health), down from 14. Writers of `parish_status.json`: harvest and recipe-brain only, both under one concurrency group.

## 2. DEAD CODE (checked on `origin/main`, including `notes/`, `docs/`, `.github/`, `.cursor/`)

**Provably dead (first safe cut; no tests, no workflow, no doc instruction names them):**
| File | Lines | Evidence |
|---|---|---|
| scripts/bump-version.mjs | 42 | `git grep bump-version` finds only itself |
| scripts/seed_raphoe_recipes.py | 93 | no hit anywhere |
| scripts/stitch_probe.py | 79 | no hit; the stitch-probe workflow runs `stitch_probe_full.py` |
| scripts/fix_published_pdfs.py | 62 | one hit, a history sentence in `notes/archive/HANDOVER_to_14-12-2026.md:1171` |
| scripts/recipe_fix/bin/make_handover.py | 113 | named only inside `scripts/recipe_fix/` (see below) |

That is only about 390 lines. **Inventory false alarms (do NOT delete):** `docs/assets/vendor/pdf-lib.min.js` (loaded by `docs/upload/index.html:82`), `reader_feedback/Feedback.gs` (the README tells you to paste it into the Sheet), `extension/popup.js` (manifest `default_popup: popup.html`), `extension/pdf_tab.js` (`pdf_tab.html`), `docs/assets/uploader.js` (`docs/upload/index.html:83`). The real size of the repo is in PDFs and generated pages (5), not unused code.

**Probably dead, needs Frank's eye** (names found only in tests, old docs, or a workflow that is itself a delete candidate):
- Only by a workflow planned for deletion: `harvester/retention.py` 175 + `tests/test_retention.py` 187. `harvester/webcam_bulletin_dig.py` 450 lines (only `_http_json`, about 10 lines, is used by `scripts/batch_bulletin_probe.py:377`; move it, delete the rest and `test_webcam_bulletin_dig.py`).
- Only by tests: `harvester/scoreboard.py` 258 (the live scoreboard is `scripts/site_scoreboard.py` on `claude/scoreboard`, which does not import it), `ocr/fidelity.py` 231, `scripts/build_short_links.py` 109, `scripts/check_published_pdfs.py` 156, `scripts/tidy_trainer_recipes.py` 278, `scripts/autofix_recipes.py` 631, `scripts/build_bulletin_discovery_queue.py` 242, `scripts/audit_christmas_events.py` 212, `scripts/measure_raphoe_recall.py` 114.
- Only by old docs or a Cursor rule: `scheduler.py` 190 (a comment in requirements.txt and two September audits), `scripts/parish_profile_review.py` 77, `scripts/pdf_quality_sweep.py` 91 (+ `docs/PDF_QUALITY_SWEEP.md`), `scripts/sync_parish_display_names.py` 149 + `harvester/display_names.py` 108 (named in `.cursor/rules/parish-official-names.mdc` for Cursor, which Frank no longer uses).
- `scripts/recipe_fix/` (92 files, 293 KB): the 14/12 recipe-fix job kit. Keep `originals_13-12-2026.json` (a rollback record) in `notes/archive/`, delete the rest after 31/12.
- `docs/assets/pdf-mobile-fallback.js` (11 lines): only a test builds its path; check whether the generator writes it.
- Total about 3,000 lines of code and about 1,200 lines of their tests. Each cut: delete the file and only its own test, then prove with the full suite and an unchanged `_site` hash list (4).
- Not checked: `docs/bulletins/` has 130 files on main but AGENTS.md says 14 (N1/N2). Check before editing docs/.

## 3. ONE-OFFS (tests: 259 files, 38,157 lines; 2,016 pass)

The inventory's "one-off word" rule is wrong for scripts: `batch_bulletin_probe.py` and `recipe_brain_hub_scan.py` are the live daily jobs, `stitch_probe_full.py`, `freshness_probe.py`, `site_look.py` are tools (kept in tools.yml). Real one-off scripts are in 2.

- **Never delete a regression test of code that still exists** (that is "changing a test so a change passes"). Fold instead, with the same test count: `pytest --collect-only -q | tail -1` before and after.
- 53 date-stamped test files (`*_2026_12_0x`, `nov8`, `oct25`, `since_6_nov`, `08_11`): rename to the topic, drop the date, and merge into topic files: events (`events_page`, `events_full_sentences`, `events_extractor`), Christmas (`christmas_accuracy`, `christmas_carryover`, `christmas_curated`), site pages (`hero_*`, `site_header`, `site_fixes`, `home_intro`, `holding_pages`, `plain_wording`, `photo_credits`), withhold and identity (`identity_review_south`, `hide_wrong_documents`, `shared_bulletin_guard`, `kerry_*`), freshness and dates (`year_misreads`, `file_name_dates`, `filename_beats_folder`, `keep_dated_copy`, `late_pickup_unchecked`), HTML capture (`html_capture_widgets`, `broken_cert_waf`, `print_http_fallback`, `scrape_ignores_site_furniture`). Safe now; no code changes.
- About 34 per-parish recipe or "pins" files (`*_recipe.py`, `nov8_*_pins`, `leftover_08_11_pins` 384 lines, `dated_pin_batch1`, `unskip_*`, `*_leftover_unskip`): turn into one parametrised `test_recipe_pins.py` fed from a small table. Same test count. Do after 27/12.
- `test_http_scrape_and_predicted_pdf.py` 3,253 lines: split into four files by topic (pure move). Keep.
- Tests of deleted code go with it (listed in 2). Nothing else is deleted.

## 4. BIG FILES (line ranges from `ast`; "pure move" = proved by a byte-identical `_site`)

Proof for every web-visible split: build `_site` from the same `docs/` snapshot on main and on the PR, then `(cd _site && find . -type f -print0 | sort -z | xargs -0 sha256sum)` for both and `diff` the lists. First build main twice and diff, to find any timestamp that makes a build differ by itself. If that is not clean, fix that first. Keep old names importable (`from x import *` in the old file) so tests keep working.

**scripts/enrich_site.py (3,444 lines, 246 top-level items)**
| New module | Lines now | Content | When |
|---|---|---|---|
| harvester/events_page.py (3 files if wanted: extract 2260-2660, merge 2661-2944, build 2945-3173) | 2260-3173 (about 900) | event reading, completion, de-duplication, `build_events` | Safe now (Mon 21/12 after Sunday proof); the events page is rebuilt Mondays |
| harvester/christmas_times.py | 59-573 (515) | time and schedule readers | Safe, **after 26/12** (Christmas pages are live until then) |
| harvester/christmas_vet.py | 574-904 (330) | dates, grammar, `vet_times` | Safe, after 26/12 |
| harvester/christmas_page.py | 905-1565 (660) | page shell, snippets, tables, broadcast | After 26/12; byte proof |
| harvester/christmas_curated.py | 1566-2047 (480) | curated entries, `build_christmas` | After 26/12 |
| harvester/home_banners.py | 2050-2158 plus constants 2164-2257 (about 200) | hero, banners | Safe |
| stays in enrich_site.py | 17-58, 3174-3444 (about 300) | `improve_pages`, share, archive links, `main` | |
Constants between functions (190-266, 574-648, 2164-2257) move with the functions that use them.

**scripts/withhold_misfiled_kerry.py (546 lines).** The name hides what it is: a deploy-time hold list for every diocese (Kerry, Derry, Dublin, Meath, Achonry, Ossory, Tuam, Raphoe...). Imported by `stage_verified_kilmore_ocr.py`, `verify_parish_identity.py` and 7 tests. Split: data (133-263, about 130 lines of `Incident(...)` rows) to `parishes/holds.json`; matchers (40-130: `milltown_copy`, `_signature`, `_curry_photo_header`, plus `gortahork_early_issue.py` and `stamullen_reader.py`) to a named table in `harvester/gate.py`; the page and PDF surgery (280-515: `strip_ocr`, `clean_pdf`, `apply_incident`) to `scripts/apply_holds.py`. **Needs tests first** (7 tests exist; add one that applies every current hold to a fixture tree and compares bytes). Do after 27/12, since the live holds protect 20/12 and 27/12.
**One gate.** `origin/api/gate` already has `harvester/gate.py` (453 lines, `judge()`, the module that `current_guard.py` became; its last worker run ended on `error_max_...`, so finish it, don't restart). A hold becomes one row: parish key, diocese, issue week, recogniser (exact SHA-256, or a named matcher), kind (wrong, old, collection, junk, reviewed, previous, early), source link, added on, expires. Rows are scoped to one issue week, so they expire by themselves; delete rows older than two weeks. `gate.judge()` is called three times with the same rows: by the stitcher (never enters the mega PDF), by the harvest report (status says "held", not "ok"), and by the publish step (today's `withhold_misfiled_kerry.py`). This is what would have stopped the 14/12 Ossory files.

**harvester/replay.py (7,446)**: `replay_recipe` is ONE 1,217-line function (5480-7446 holds 21 defs); it cannot be moved purely. **Tests first**: characterisation tests per recipe type from `test_replay_recipe_steps.py` (810 lines), then cut it into one function per step. Safe pure moves now: the HTTP scrape and wp-json finders (2741-4576, about 1,800 lines, 45 defs) to `harvester/replay_scrape.py`; the image finders (4579-5477) to `replay_images.py`; navigation and fetch helpers (108-1837) to `replay_fetch.py`.
**ocr/generate_bulletin_pages.py (3,479)**: `render_bulletin_viewer_shell` is 895 lines, mostly HTML/CSS/JS strings; move the CSS and JS strings (87-921 and 1894-2961) to files under `ocr/templates/` read at build time. Pure move, byte proof. The rest (render, `main` 2964-3479) stays.
**harvester/fetcher.py (3,216)**: `_fetch_entry` 488 lines and `_scrape_and_download` 292; split `ParishEntry` and evidence parsing (125-900), download and PDF checks (903-1867), DOCX/entry flow (1870-2981). **Tests first** (`test_fetcher_capture_reliability.py` is 631 lines); harvest code, so after 27/12.
**extension/content.js (9,972)**: not split here; AGENTS says slice gradually; needs the extension tests (`tests/js/`) to grow first.
**Deploy post-processing chain.** `deploy-pages.yml` runs about 20 scripts over the finished pages (`reword_pages`, `site_text_fixes`, `tidy_footer`, `recolour_site`, `normalize_derry_coleraine`, `stage_verified_kilmore_ocr`, `inject_*`, `photo_credits`...). Plan: one `scripts/site_post.py` running them in the same order (byte proof), then bake each into its generator one at a time. That is the real cure for "patch on patch".

## 5. PDFs AND HISTORY

Facts: repo 7.57 GiB (8,127,073,280 bytes by API); the current tree is 1.19 GB, of which 859 PDFs are 1.05 GB (`docs/parishes` 486 = 284 MiB, `docs/mega_pdf` 26 = 268 MiB, `mega_pdf` 26 = 235 MiB, `Bulletins` 321 = 218 MiB; 39 are over 5 MB). So about 6.4 GB is history. `docs/parishes` also has 1,989 non-PDF pages of 72 MB that are rewritten every week.
- **Duplicates:** the deploy does `cp -a docs/. _site/` and then `cp -a mega_pdf/. _site/mega_pdf/`, so `docs/mega_pdf` and `mega_pdf` land on the same URL and the second wins. They are not identical (281 MB against 246 MB); `stage_mega_pdf_pair.py` picks between them. One copy is enough.
- **What already holds PDFs outside git:** Release `bulletins-2026-12-13` has 26 assets, all mega PDFs, 246,227,413 bytes (equal to `mega_pdf/`); 12 weekly releases since 04/10/2026. **It has no parish zips**: assets = pdf assets = 26. So "the Release holds every PDF" is not true yet for parish PDFs. #735 stopped the deletion; the proof is the 20/12 asset list. Drive: archive-to-drive built the week on 24 of 24 runs. The deploy already has "Fill missing parish PDFs from the week's Release", but no equal fallback for mega PDFs (it uses harvest artifacts, which expire).
- **Who still commits PDFs:** the Sunday full stitch no longer does ("S2: do not commit PDFs", harvest.yml line 879). Still committing: single-diocese harvests (harvest.yml 539-540: `mega_pdf/` and `docs/mega_pdf/`), `ocr-bulletin.yml` line 437 (`docs/mega_pdf/*.pdf`, `docs/parishes`), matrix slice jobs.
- Mega PDF generation stays on; this plan only changes where the finished file is stored.

| Step | Date | Change | Proof | Frank's yes |
|---|---|---|---|---|
| P0 | Wed 16/12 | Measure history by path on a mirror clone (`git rev-list --objects --all` with sizes) written to `slim/history-size.md`. No change. | the file exists with the top 50 paths | no |
| P1 | Mon 21/12 | Check 20/12: Release `bulletins-2026-12-20` has 26 mega PDFs and one zip per diocese; zip PDF count equals `docs/parishes` PDF count; Drive archive ran on 21/12 and `rclone size` grew | `gh release view --json assets` listing in the PR; same for Drive | no |
| P2 | Tue 22/12 | PR, dormant: deploy gets a mega fallback from the Release; zips are built from the OCR run's snapshot instead of the checkout; harvest and OCR skip `git add` of PDFs only when repo variable `STOP_PDF_COMMITS=1` (default off) | tests green; build hash list unchanged with the switch off | yes |
| P3 | Wed 23/12 | Turn the switch on for a Raphoe single-diocese run only; deploy from the Release; compare live | scoreboard: 488/488 parish PDFs, 26/26 mega PDFs, 0 broken links, same as 14/12 | yes |
| P4 | Mon 28/12 | After 27/12 is proven on the old flow (Release + Drive hold two Sundays, as STATUS item 7 requires), turn the switch on for good | next deploy still shows 26/26 | yes |
| P5 | Tue 29/12 | **Backup, then one-off history clean-up.** Pre-conditions: branch clean-up done (6), open PRs closed or merged, scheduled workflows disabled for the window. Backup: `git clone --mirror` plus a bundle, kept until 31/01/2027, plus a check that the mirror restores. Rewrite with `git filter-repo` removing all `*.pdf` and `docs/mega_pdf`, `mega_pdf`, `docs/parishes/*/*.pdf` from history, then one commit re-adding today's PDFs so the site cannot lose a file. | after: `git count-objects -vH`; the live site scoreboard unchanged; a dry-run harvest of one diocese and one deploy both green | **yes, separately** |
| P6 | Wed 30/12 | Re-enable workflows; remove the PDFs from the current tree as well once a deploy has filled them from the Release | repo size by API; deploy green | yes |
| P7 | Thu 31/12 | Record size in STATUS | | no |

**Open question (not solvable by me):** GitHub keeps old objects reachable through hidden `refs/pull/*` refs, so a force-push alone may not shrink the size reported by the API; GitHub Support must run a clean-up, or the cleaned mirror goes into a new repository (new URL, Pages domain, secrets and Actions history to redo). Frank picks. Recommended: rewrite in place, then ask GitHub Support. If Frank wants the clean-up straight after 20/12, P5 can move to Tue 22/12 with one Sunday proven; I recommend 29/12 because STATUS asks for two Sundays. History size after clean-up is not measured. Expect under 1 GB, to be confirmed in P0.

## 6. BRANCHES (505 on 15/12/2026; 28 with open PRs)

Rule (applied in `slim/branches-to-delete.txt`): never delete main, any branch with an open PR (deleting it would close the PR), `api/*`, `claude/*`, `ops-reports`, or anything pushed in the last 3 days. Of the rest, merged = tip is an ancestor of `origin/main` (checked with `git branch -r --merged`).
- Tier 1, merged into main: **225**. Safe, no work lost.
- Tier 2, squash or rebase merged (tip subject matches a commit on main): **111**. Checked by subject only; skim.
- Tier 3, not merged, no match, older than 14 days: **102** (56 `fix/`, 38 `cursor/`). Look first.
- Keep: 63 (28 PRs, 26 tool branches, 44 recent; they overlap), plus 3 unmerged branches under 14 days (review 29/12).
- Total proposed for deletion: **438**, leaving about 67. Nothing has been deleted. Before deleting: mirror backup (P5 backup can serve), delete in batches of 50 with `gh api -X DELETE repos/OWNER/REPO/git/refs/heads/NAME`, and check `git ls-remote --heads origin | wc -l` after each batch. The 28 open PRs: STATUS item 6 says close stale ones back to #263; Frank sees that list first.

## 7. ORDER, 16/12 to 31/12/2026 (smallest risk first)

| Day | Step | Proof | Needs Frank |
|---|---|---|---|
| Wed 16/12 | Read this plan; answer the questions below. P0 measuring run. PR 1: delete the 5 provably dead files. PR 2: delete 4 workflows run 0 to 2 times in 30 days (webcam-dig, site-look-gameplan, bump-extension-version, retention), plus release-extension if Frank agrees; run-reports `branches: [main]` and shorter list; log tail on failure | full suite green (2,016 passed, same count); `gh workflow list` shows 34 → 29; cron lines of kept workflows byte-identical | yes on release-extension and on ops-reports readers |
| Thu 17/12 | Approve tiers 1 and 2; backup; delete 336 branches in batches. PR 3: rename and merge date-stamped tests (no deletions) | `git ls-remote --heads` = 169; `pytest --collect-only` count unchanged | yes (tiers) |
| Fri 18/12 | **Freeze from 18:00.** Nothing merges. Saturday 17:54 reader-sheet check as planned | | |
| Sun 20/12 | Harvest 14:00. Watch only | scoreboard after the deploy | |
| Mon 21/12 | P1 check of Release and Drive; 08:56 reader check. Then PR 4: the deploy-pages fixes (a to d in 1), PR 5: tools.yml (7 merged into 1) | one deploy per harvest+OCR pair on the next run; tools start from the same push files | yes (PR 4) |
| Tue 22/12 | P2 dormant PR. PR 6: events_page split from enrich_site (pure move). Tier 3 branches reviewed | build hash lists identical on the same inputs; tests green | yes |
| Wed 23/12 | P3 Raphoe test. Raphoe single-parish run to prove PR 4 (b) | scoreboard 14/12 numbers or better | yes |
| 24 to 26/12 | Freeze. Reader reports only. Christmas pages untouched | | |
| Sun 27/12 | Harvest 14:00, on code that has already run | scoreboard | |
| Mon 28/12 | Prove 27/12 (two Sundays now in Release and Drive). P4 switch on. PR 7: delete probably-dead files Frank approved; webcam module trimmed; retention module | suite and hash list | yes |
| Tue 29/12 | P5 backup and history clean-up (night, workflows disabled) | see P5 | **yes, separate** |
| Wed 30/12 | P6. PR 8: holds to `parishes/holds.json` plus gate (finish `origin/api/gate`), after tests-first. PR 9: Christmas splits of enrich_site (after the Christmas pages are done) | byte proof; all current holds still apply | yes |
| Thu 31/12 | Merge recipe-brain family, reconcile into harvest, release zips into OCR (after the PDF change). STATUS.md updated: workflow count, size, branches | `gh workflow list` = 17 | yes |

What I could not do: read the real deploy error text (not stored); measure history by path (blobs are not in this checkout); open the live site; judge test value beyond names. Splits of `replay.py` and `fetcher.py` and the `content.js` slicing are listed but not scheduled before 31/12: they need characterisation tests first, which is the honest reason they are not "deferred to January".

**Questions for Frank:** (1) Pause late-pickup Mon-Wed and parish-scan's Sunday cron before 20/12? (2) Does any session read `ops-reports/run-tests/`? (3) Do you use numbered extension releases? (4) Rewrite in place and ask GitHub Support, or a new repository? (5) P5 on 22/12 (one Sunday) or 29/12 (two)? (6) Approve branch tiers 1 and 2 on 17/12; tier 3 after a look.
