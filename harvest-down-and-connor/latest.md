# Harvest down_and_connor — run 46873894641

- Title: Harvest down_and_connor
- Event: workflow_dispatch · branch main · commit 3b9c4f92
- Started: 2026-12-02T11:42:46Z · updated: 2026-12-02T12:12:08Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46873894641

## Jobs

- harvest: failure
    - step 'Commit bulletins back to repo': failure
- diocese: skipped
- stitch: skipped

## Warnings and errors (3)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/cache@v4, actions/checkout@v4, actions/setup-python@v5, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Harvest finished OK but could not push to main — mega PDF and report artifacts were still uploaded for OCR/Pages deploy. This run is now marked failed so it doesn't go unnoticed.
- **failure**: Process completed with exit code 1.

## Failed step log (last 600 lines)

```
harvest	Commit bulletins back to repo	﻿2026-12-02T12:11:59.1976113Z ##[group]Run set -euo pipefail
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1977626Z ^[[36;1mset -euo pipefail^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1977881Z ^[[36;1mif [ ! -f Bulletins/report.json ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1978247Z ^[[36;1m  echo "Error: harvest finished but Bulletins/report.json is missing — nothing to commit."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1978561Z ^[[36;1m  exit 1^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1978724Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1978919Z ^[[36;1mgit config user.name "github-actions[bot]"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1979227Z ^[[36;1mgit config user.email "github-actions[bot]@users.noreply.github.com"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1979625Z ^[[36;1m# Partial harvests are normal — always commit OK parishes + parish_status for the extension.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1980234Z ^[[36;1mgit add -f Bulletins/report.json Bulletins/report.txt Bulletins/dashboard.html docs/manifest.json docs/reliability.json docs/index.html docs/dioceses/ 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1980768Z ^[[36;1mgit add -f docs/mega_pdf/*.pages.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1981128Z ^[[36;1m# One-diocese runs must commit that diocese mega PDF into docs/mega_pdf.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1981484Z ^[[36;1m# Pages prefers committed PDFs over harvest artifacts. Without this,^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1981836Z ^[[36;1m# pages.json updates but the live PDF/OCR stay on last week's mega^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1982467Z ^[[36;1m# (08/10/2026: Ardara/Attymass rejected in status, still on parishpress).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1982814Z ^[[36;1m# Matrix slice jobs already commit their mega; keep parity here.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1983145Z ^[[36;1mif [ -z "${TARGET_PARISH}" ] && [ "${HARVEST_DIOCESE}" != "all" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1983426Z ^[[36;1m  SHORT="${HARVEST_DIOCESE%_diocese}"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1983664Z ^[[36;1m  mkdir -p docs/mega_pdf^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1983913Z ^[[36;1m  if [ -f "mega_pdf/${SHORT}_mega_bulletin.pdf" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1984200Z ^[[36;1m    INDEX="mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1984453Z ^[[36;1m    if [ ! -f "${INDEX}" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1984829Z ^[[36;1m      echo "::error::Missing page index for ${SHORT}_mega_bulletin.pdf; refusing to publish an OCR-incomplete bulletin."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1985416Z ^[[36;1m      exit 1^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1985593Z ^[[36;1m    fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1985862Z ^[[36;1m    cp -f "mega_pdf/${SHORT}_mega_bulletin.pdf" "docs/mega_pdf/${SHORT}_mega_bulletin.pdf"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1986231Z ^[[36;1m    cp -f "${INDEX}" "docs/mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1986607Z ^[[36;1m    git add -f "mega_pdf/${SHORT}_mega_bulletin.pdf" "docs/mega_pdf/${SHORT}_mega_bulletin.pdf"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1986983Z ^[[36;1m    git add -f "${INDEX}" "docs/mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1987364Z ^[[36;1m    # p1.jpg must match new PDF page 1 (08/10/2026: PDF Annagry-first, preview still Ardara).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1987710Z ^[[36;1m    if [ -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1988071Z ^[[36;1m      cp -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" "docs/mega_pdf/${SHORT}_mega_bulletin_p1.jpg"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1988503Z ^[[36;1m      git add -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" "docs/mega_pdf/${SHORT}_mega_bulletin_p1.jpg"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1989273Z ^[[36;1m    fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1989461Z ^[[36;1m  fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1989625Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1989856Z ^[[36;1m# Teach the Brain: how site discovery found any bulletin this week.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1990229Z ^[[36;1mpython scripts/remember_discoveries.py --report Bulletins/report.json || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1990585Z ^[[36;1mgit add -f parishes/discovery_memory.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1992498Z ^[[36;1mgit add -f parishes/consecutive_failures.json parishes/stale_bulletins.json parishes/retry_queue.json parishes/parish_status.json parishes/training_backlog.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1994995Z ^[[36;1mif git diff --cached --quiet; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1996469Z ^[[36;1m  echo "ℹ️  No staged changes — skipping commit."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1996731Z ^[[36;1m  exit 0^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1996915Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1997173Z ^[[36;1mgit commit -m "chore: add harvested bulletins for $(date +%Y-%m-%d) [skip ci]"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1997553Z ^[[36;1m# Generated harvest outputs (mega PDFs, diocese pages, report/status)^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1997905Z ^[[36;1m# cannot always merge. On add/add or content conflict during rebase,^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1998229Z ^[[36;1m# keep the files this harvest just generated and continue.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1999246Z ^[[36;1m# Single-parish tests overlap (per-parish concurrency groups): merge^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1999620Z ^[[36;1m# only TARGET_PARISH's row so one Send & test never erases another.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.1999961Z ^[[36;1m# One-diocese runs merge only that diocese's rows — a Clogher run^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2000303Z ^[[36;1m# must not put Derry / Down & Connor back to "0 of N found" (28/09).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2000797Z ^[[36;1mpython scripts/push_harvest_results.py --remote origin --branch main --target-parish "${TARGET_PARISH}" --diocese "${HARVEST_DIOCESE}"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2031108Z shell: /usr/bin/bash -e {0}
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2031309Z env:
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2031515Z   pythonLocation: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2031826Z   PKG_CONFIG_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib/pkgconfig
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2032329Z   Python_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2032614Z   Python2_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2032893Z   Python3_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2033173Z   LD_LIBRARY_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2033414Z   TARGET_PARISH: 
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2033590Z   HARVEST_DIOCESE: down_and_connor
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.2033790Z ##[endgroup]
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.9592549Z   remembered carryduffsaintfield: remembered_page https://www.carryduffsaintfield.co.uk/bulletin/
harvest	Commit bulletins back to repo	2026-12-02T12:11:59.9593112Z 1 of 10 discovery win(s) written to the Brain's memory
harvest	Commit bulletins back to repo	2026-12-02T12:12:00.2078732Z [main 506fb6a] chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T12:12:00.2079165Z  41 files changed, 610 insertions(+), 594 deletions(-)
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4730232Z Row-merge status files for diocese down_and_connor: 83 parish keys
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4730914Z To https://github.com/Raphoe-Diocese/parish_harvester
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4731336Z  ! [rejected]        HEAD -> main (fetch first)
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4734428Z error: failed to push some refs to 'https://github.com/Raphoe-Diocese/parish_harvester'
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4735065Z hint: Updates were rejected because the remote contains work that you do not
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4735617Z hint: have locally. This is usually caused by another repository pushing to
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4736131Z hint: the same ref. If you want to integrate the remote changes, use
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4736453Z hint: 'git pull' before pushing again.
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4736730Z hint: See the 'Note about fast-forwards' in 'git push --help' for details.
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4737389Z ⚠️  Push attempt 1 failed; fetching and rebasing…
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4737634Z Created autostash: 2a5426b
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4737838Z Auto-merging Bulletins/dashboard.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4738107Z CONFLICT (content): Merge conflict in Bulletins/dashboard.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4738374Z Auto-merging Bulletins/report.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4738626Z CONFLICT (content): Merge conflict in Bulletins/report.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4738883Z Auto-merging Bulletins/report.txt
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4739129Z CONFLICT (content): Merge conflict in Bulletins/report.txt
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4739393Z Auto-merging docs/dioceses/achonry/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4739688Z CONFLICT (content): Merge conflict in docs/dioceses/achonry/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4740307Z Auto-merging docs/dioceses/ardagh-and-clonmacnoise/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4740661Z CONFLICT (content): Merge conflict in docs/dioceses/ardagh-and-clonmacnoise/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4740994Z Auto-merging docs/dioceses/armagh/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4741277Z CONFLICT (content): Merge conflict in docs/dioceses/armagh/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4741576Z Auto-merging docs/dioceses/cashel-and-emly/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4742066Z CONFLICT (content): Merge conflict in docs/dioceses/cashel-and-emly/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4742402Z Auto-merging docs/dioceses/clogher/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4742685Z CONFLICT (content): Merge conflict in docs/dioceses/clogher/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4742967Z Auto-merging docs/dioceses/cloyne/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4743245Z CONFLICT (content): Merge conflict in docs/dioceses/cloyne/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4743534Z Auto-merging docs/dioceses/cork-and-ross/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4743837Z CONFLICT (content): Merge conflict in docs/dioceses/cork-and-ross/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4744139Z Auto-merging docs/dioceses/derry/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4744416Z CONFLICT (content): Merge conflict in docs/dioceses/derry/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4744714Z Auto-merging docs/dioceses/down-and-connor/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4745028Z CONFLICT (content): Merge conflict in docs/dioceses/down-and-connor/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4745328Z Auto-merging docs/dioceses/dromore/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4745617Z CONFLICT (content): Merge conflict in docs/dioceses/dromore/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4745898Z Auto-merging docs/dioceses/dublin/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4746178Z CONFLICT (content): Merge conflict in docs/dioceses/dublin/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4746456Z Auto-merging docs/dioceses/elphin/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4746738Z CONFLICT (content): Merge conflict in docs/dioceses/elphin/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4747006Z Auto-merging docs/dioceses/ferns/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4747290Z CONFLICT (content): Merge conflict in docs/dioceses/ferns/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4747625Z Auto-merging docs/dioceses/galway-kilmacduagh-and-kilfenora/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4748192Z CONFLICT (content): Merge conflict in docs/dioceses/galway-kilmacduagh-and-kilfenora/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4748533Z Auto-merging docs/dioceses/kerry/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4748807Z CONFLICT (content): Merge conflict in docs/dioceses/kerry/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4749116Z Auto-merging docs/dioceses/kildare-and-leighlin/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4749461Z CONFLICT (content): Merge conflict in docs/dioceses/kildare-and-leighlin/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4749781Z Auto-merging docs/dioceses/killala/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4750069Z CONFLICT (content): Merge conflict in docs/dioceses/killala/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4750356Z Auto-merging docs/dioceses/killaloe/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4750644Z CONFLICT (content): Merge conflict in docs/dioceses/killaloe/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4750938Z Auto-merging docs/dioceses/kilmore/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4751220Z CONFLICT (content): Merge conflict in docs/dioceses/kilmore/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4751505Z Auto-merging docs/dioceses/limerick/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4751792Z CONFLICT (content): Merge conflict in docs/dioceses/limerick/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4752256Z Auto-merging docs/dioceses/meath/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4752533Z CONFLICT (content): Merge conflict in docs/dioceses/meath/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4752808Z Auto-merging docs/dioceses/ossory/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4753090Z CONFLICT (content): Merge conflict in docs/dioceses/ossory/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4753364Z Auto-merging docs/dioceses/raphoe/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4753642Z CONFLICT (content): Merge conflict in docs/dioceses/raphoe/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4753913Z Auto-merging docs/dioceses/tuam/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4754190Z CONFLICT (content): Merge conflict in docs/dioceses/tuam/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4754622Z Auto-merging docs/dioceses/waterford-and-lismore/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4754967Z CONFLICT (content): Merge conflict in docs/dioceses/waterford-and-lismore/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4755282Z Auto-merging docs/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4755541Z CONFLICT (content): Merge conflict in docs/index.html
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4755783Z Auto-merging docs/manifest.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4756030Z CONFLICT (content): Merge conflict in docs/manifest.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4756291Z Auto-merging docs/reliability.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4756549Z CONFLICT (content): Merge conflict in docs/reliability.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4764808Z Auto-merging parishes/consecutive_failures.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4765185Z Auto-merging parishes/discovery_memory.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4765429Z Auto-merging parishes/parish_status.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4765716Z CONFLICT (content): Merge conflict in parishes/parish_status.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4765993Z Auto-merging parishes/training_backlog.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4766298Z CONFLICT (content): Merge conflict in parishes/training_backlog.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4766558Z Rebasing (1/1)
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4766841Z error: could not apply 506fb6a... chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4767202Z hint: Resolve all conflicts manually, mark them as resolved with
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4767523Z hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4767842Z hint: You can instead skip this commit: run "git rebase --skip".
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4768176Z hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4768552Z hint: Disable this message with "git config set advice.mergeConflict false"
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4768912Z Could not apply 506fb6a... # chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.4769604Z ❌ Rebase failed; aborting. Rebase conflicted on source files that cannot be auto-resolved: docs/reliability.json
harvest	Commit bulletins back to repo	2026-12-02T12:12:05.5031018Z ##[error]Process completed with exit code 1.
```
