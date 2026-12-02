# Harvest bearna — run 46953158468

- Title: Harvest bearna
- Event: workflow_dispatch · branch main · commit d4f38067
- Started: 2026-12-02T19:32:54Z · updated: 2026-12-02T20:09:30Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46953158468

## Jobs

- harvest: failure
    - step 'Commit bulletins back to repo': failure
- diocese: skipped
- stitch: skipped

## Warnings and errors (3)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/cache@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Harvest finished OK but could not push to main — mega PDF and report artifacts were still uploaded for OCR/Pages deploy. This run is now marked failed so it doesn't go unnoticed.
- **failure**: Process completed with exit code 1.

## Failed step log (last 600 lines)

```
harvest	Commit bulletins back to repo	﻿2026-12-02T20:09:20.5233600Z ##[group]Run set -euo pipefail
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5233871Z ^[[36;1mset -euo pipefail^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5234047Z ^[[36;1mif [ ! -f Bulletins/report.json ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5234337Z ^[[36;1m  echo "Error: harvest finished but Bulletins/report.json is missing — nothing to commit."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5234609Z ^[[36;1m  exit 1^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5234741Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5234894Z ^[[36;1mgit config user.name "github-actions[bot]"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5235148Z ^[[36;1mgit config user.email "github-actions[bot]@users.noreply.github.com"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5235482Z ^[[36;1m# Partial harvests are normal — always commit OK parishes + parish_status for the extension.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5235975Z ^[[36;1mgit add -f Bulletins/report.json Bulletins/report.txt Bulletins/dashboard.html docs/manifest.json docs/reliability.json docs/index.html docs/dioceses/ 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5236408Z ^[[36;1mgit add -f docs/mega_pdf/*.pages.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5236703Z ^[[36;1m# One-diocese runs must commit that diocese mega PDF into docs/mega_pdf.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5236993Z ^[[36;1m# Pages prefers committed PDFs over harvest artifacts. Without this,^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5237273Z ^[[36;1m# pages.json updates but the live PDF/OCR stay on last week's mega^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5237550Z ^[[36;1m# (08/10/2026: Ardara/Attymass rejected in status, still on parishpress).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5237831Z ^[[36;1m# Matrix slice jobs already commit their mega; keep parity here.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5238100Z ^[[36;1mif [ -z "${TARGET_PARISH}" ] && [ "${HARVEST_DIOCESE}" != "all" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5238580Z ^[[36;1m  SHORT="${HARVEST_DIOCESE%_diocese}"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5238781Z ^[[36;1m  mkdir -p docs/mega_pdf^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5238990Z ^[[36;1m  if [ -f "mega_pdf/${SHORT}_mega_bulletin.pdf" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5239230Z ^[[36;1m    INDEX="mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5239441Z ^[[36;1m    if [ ! -f "${INDEX}" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5239751Z ^[[36;1m      echo "::error::Missing page index for ${SHORT}_mega_bulletin.pdf; refusing to publish an OCR-incomplete bulletin."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5240045Z ^[[36;1m      exit 1^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5240187Z ^[[36;1m    fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5240407Z ^[[36;1m    cp -f "mega_pdf/${SHORT}_mega_bulletin.pdf" "docs/mega_pdf/${SHORT}_mega_bulletin.pdf"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5240710Z ^[[36;1m    cp -f "${INDEX}" "docs/mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5241019Z ^[[36;1m    git add -f "mega_pdf/${SHORT}_mega_bulletin.pdf" "docs/mega_pdf/${SHORT}_mega_bulletin.pdf"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5241329Z ^[[36;1m    git add -f "${INDEX}" "docs/mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5241639Z ^[[36;1m    # p1.jpg must match new PDF page 1 (08/10/2026: PDF Annagry-first, preview still Ardara).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5241922Z ^[[36;1m    if [ -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5242247Z ^[[36;1m      cp -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" "docs/mega_pdf/${SHORT}_mega_bulletin_p1.jpg"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5242602Z ^[[36;1m      git add -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" "docs/mega_pdf/${SHORT}_mega_bulletin_p1.jpg"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5243177Z ^[[36;1m    fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5243299Z ^[[36;1m  fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5243425Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5243608Z ^[[36;1m# Teach the Brain: how site discovery found any bulletin this week.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5243905Z ^[[36;1mpython scripts/remember_discoveries.py --report Bulletins/report.json || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5244201Z ^[[36;1mgit add -f parishes/discovery_memory.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5244660Z ^[[36;1mgit add -f parishes/consecutive_failures.json parishes/stale_bulletins.json parishes/retry_queue.json parishes/parish_status.json parishes/training_backlog.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5245082Z ^[[36;1mif git diff --cached --quiet; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5245418Z ^[[36;1m  echo "ℹ️  No staged changes — skipping commit."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5245608Z ^[[36;1m  exit 0^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5245737Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5245950Z ^[[36;1mgit commit -m "chore: add harvested bulletins for $(date +%Y-%m-%d) [skip ci]"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5246257Z ^[[36;1m# Generated harvest outputs (mega PDFs, diocese pages, report/status)^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5246544Z ^[[36;1m# cannot always merge. On add/add or content conflict during rebase,^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5246804Z ^[[36;1m# keep the files this harvest just generated and continue.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5247068Z ^[[36;1m# Single-parish tests overlap (per-parish concurrency groups): merge^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5247340Z ^[[36;1m# only TARGET_PARISH's row so one Send & test never erases another.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5247607Z ^[[36;1m# One-diocese runs merge only that diocese's rows — a Clogher run^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5247871Z ^[[36;1m# must not put Derry / Down & Connor back to "0 of N found" (28/09).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5248263Z ^[[36;1mpython scripts/push_harvest_results.py --remote origin --branch main --target-parish "${TARGET_PARISH}" --diocese "${HARVEST_DIOCESE}"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5275160Z shell: /usr/bin/bash -e {0}
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5275329Z env:
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5275498Z   pythonLocation: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5275759Z   PKG_CONFIG_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib/pkgconfig
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5276007Z   Python_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5276231Z   Python2_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5276692Z   Python3_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5276985Z   LD_LIBRARY_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5281796Z   TARGET_PARISH: bearna
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5281979Z   HARVEST_DIOCESE: galway_diocese
harvest	Commit bulletins back to repo	2026-12-02T20:09:20.5282147Z ##[endgroup]
harvest	Commit bulletins back to repo	2026-12-02T20:09:21.0723840Z 0 of 17 discovery win(s) written to the Brain's memory
harvest	Commit bulletins back to repo	2026-12-02T20:09:21.1818662Z [main 1fb8250] chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T20:09:21.1819045Z  34 files changed, 462 insertions(+), 448 deletions(-)
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8076352Z To https://github.com/Raphoe-Diocese/parish_harvester
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8076895Z  ! [rejected]        HEAD -> main (fetch first)
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8077424Z error: failed to push some refs to 'https://github.com/Raphoe-Diocese/parish_harvester'
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8078084Z hint: Updates were rejected because the remote contains work that you do not
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8078706Z hint: have locally. This is usually caused by another repository pushing to
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8079298Z hint: the same ref. If you want to integrate the remote changes, use
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8079704Z hint: 'git pull' before pushing again.
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8080065Z hint: See the 'Note about fast-forwards' in 'git push --help' for details.
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8081291Z ⚠️  Push attempt 1 failed; fetching and rebasing…
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8081621Z Auto-merging Bulletins/dashboard.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8081969Z CONFLICT (content): Merge conflict in Bulletins/dashboard.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8082603Z Auto-merging Bulletins/report.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8083019Z CONFLICT (content): Merge conflict in Bulletins/report.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8083277Z Auto-merging Bulletins/report.txt
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8083484Z CONFLICT (content): Merge conflict in Bulletins/report.txt
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8083751Z Auto-merging docs/dioceses/achonry/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8083994Z CONFLICT (content): Merge conflict in docs/dioceses/achonry/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8084271Z Auto-merging docs/dioceses/ardagh-and-clonmacnoise/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8084573Z CONFLICT (content): Merge conflict in docs/dioceses/ardagh-and-clonmacnoise/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8084852Z Auto-merging docs/dioceses/armagh/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8085227Z CONFLICT (content): Merge conflict in docs/dioceses/armagh/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8085476Z Auto-merging docs/dioceses/cashel-and-emly/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8085740Z CONFLICT (content): Merge conflict in docs/dioceses/cashel-and-emly/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8085997Z Auto-merging docs/dioceses/clogher/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8086239Z CONFLICT (content): Merge conflict in docs/dioceses/clogher/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8086472Z Auto-merging docs/dioceses/cloyne/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8086706Z CONFLICT (content): Merge conflict in docs/dioceses/cloyne/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8086949Z Auto-merging docs/dioceses/cork-and-ross/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8087205Z CONFLICT (content): Merge conflict in docs/dioceses/cork-and-ross/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8087448Z Auto-merging docs/dioceses/derry/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8087683Z CONFLICT (content): Merge conflict in docs/dioceses/derry/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8087927Z Auto-merging docs/dioceses/down-and-connor/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8088195Z CONFLICT (content): Merge conflict in docs/dioceses/down-and-connor/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8088450Z Auto-merging docs/dioceses/dromore/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8088690Z CONFLICT (content): Merge conflict in docs/dioceses/dromore/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8088923Z Auto-merging docs/dioceses/dublin/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8089156Z CONFLICT (content): Merge conflict in docs/dioceses/dublin/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8089390Z Auto-merging docs/dioceses/elphin/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8089623Z CONFLICT (content): Merge conflict in docs/dioceses/elphin/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8089853Z Auto-merging docs/dioceses/ferns/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8090086Z CONFLICT (content): Merge conflict in docs/dioceses/ferns/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8090370Z Auto-merging docs/dioceses/galway-kilmacduagh-and-kilfenora/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8090717Z CONFLICT (content): Merge conflict in docs/dioceses/galway-kilmacduagh-and-kilfenora/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8091006Z Auto-merging docs/dioceses/kerry/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8091234Z CONFLICT (content): Merge conflict in docs/dioceses/kerry/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8091493Z Auto-merging docs/dioceses/kildare-and-leighlin/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8091798Z CONFLICT (content): Merge conflict in docs/dioceses/kildare-and-leighlin/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8092065Z Auto-merging docs/dioceses/killala/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8092300Z CONFLICT (content): Merge conflict in docs/dioceses/killala/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8092533Z Auto-merging docs/dioceses/killaloe/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8092878Z CONFLICT (content): Merge conflict in docs/dioceses/killaloe/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8093118Z Auto-merging docs/dioceses/kilmore/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8093573Z CONFLICT (content): Merge conflict in docs/dioceses/kilmore/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8094200Z Auto-merging docs/dioceses/limerick/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8106763Z CONFLICT (content): Merge conflict in docs/dioceses/limerick/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8107033Z Auto-merging docs/dioceses/meath/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8107278Z CONFLICT (content): Merge conflict in docs/dioceses/meath/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8107712Z Auto-merging docs/dioceses/ossory/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8107954Z CONFLICT (content): Merge conflict in docs/dioceses/ossory/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8108194Z Auto-merging docs/dioceses/raphoe/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8108429Z CONFLICT (content): Merge conflict in docs/dioceses/raphoe/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8108657Z Auto-merging docs/dioceses/tuam/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8108885Z CONFLICT (content): Merge conflict in docs/dioceses/tuam/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8109184Z Auto-merging docs/dioceses/waterford-and-lismore/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8109481Z CONFLICT (content): Merge conflict in docs/dioceses/waterford-and-lismore/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8109743Z Auto-merging docs/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8110036Z CONFLICT (content): Merge conflict in docs/index.html
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8110242Z Auto-merging docs/manifest.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8110444Z CONFLICT (content): Merge conflict in docs/manifest.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8110656Z Auto-merging docs/reliability.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8110867Z CONFLICT (content): Merge conflict in docs/reliability.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8111098Z Auto-merging parishes/consecutive_failures.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8111301Z Auto-merging parishes/parish_status.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8111533Z CONFLICT (content): Merge conflict in parishes/parish_status.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8111766Z Auto-merging parishes/training_backlog.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8112001Z CONFLICT (content): Merge conflict in parishes/training_backlog.json
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8112213Z Rebasing (1/1)
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8112443Z error: could not apply 1fb8250... chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8112743Z hint: Resolve all conflicts manually, mark them as resolved with
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8113163Z hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8113430Z hint: You can instead skip this commit: run "git rebase --skip".
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8113712Z hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8114028Z hint: Disable this message with "git config set advice.mergeConflict false"
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8114349Z Could not apply 1fb8250... # chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8114738Z ❌ Rebase failed; aborting. No module named 'pypdf'
harvest	Commit bulletins back to repo	2026-12-02T20:09:25.8284151Z ##[error]Process completed with exit code 1.
```
