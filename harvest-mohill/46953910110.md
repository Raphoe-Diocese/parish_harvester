# Harvest mohill — run 46953910110

- Title: Harvest mohill
- Event: workflow_dispatch · branch main · commit 71fbac3a
- Started: 2026-12-02T19:36:44Z · updated: 2026-12-02T19:54:20Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46953910110

## Jobs

- harvest: failure
    - step 'Commit bulletins back to repo': failure
- stitch: skipped
- diocese: skipped

## Warnings and errors (3)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/cache@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Harvest finished OK but could not push to main — mega PDF and report artifacts were still uploaded for OCR/Pages deploy. This run is now marked failed so it doesn't go unnoticed.
- **failure**: Process completed with exit code 1.

## Failed step log (last 600 lines)

```
harvest	Commit bulletins back to repo	﻿2026-12-02T19:54:10.1664635Z ##[group]Run set -euo pipefail
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1665082Z ^[[36;1mset -euo pipefail^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1665434Z ^[[36;1mif [ ! -f Bulletins/report.json ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1666039Z ^[[36;1m  echo "Error: harvest finished but Bulletins/report.json is missing — nothing to commit."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1666612Z ^[[36;1m  exit 1^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1666871Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1667167Z ^[[36;1mgit config user.name "github-actions[bot]"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1667700Z ^[[36;1mgit config user.email "github-actions[bot]@users.noreply.github.com"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1668430Z ^[[36;1m# Partial harvests are normal — always commit OK parishes + parish_status for the extension.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1669625Z ^[[36;1mgit add -f Bulletins/report.json Bulletins/report.txt Bulletins/dashboard.html docs/manifest.json docs/reliability.json docs/index.html docs/dioceses/ 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1670879Z ^[[36;1mgit add -f docs/mega_pdf/*.pages.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1671504Z ^[[36;1m# One-diocese runs must commit that diocese mega PDF into docs/mega_pdf.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1672143Z ^[[36;1m# Pages prefers committed PDFs over harvest artifacts. Without this,^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1672748Z ^[[36;1m# pages.json updates but the live PDF/OCR stay on last week's mega^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1673354Z ^[[36;1m# (08/10/2026: Ardara/Attymass rejected in status, still on parishpress).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1673964Z ^[[36;1m# Matrix slice jobs already commit their mega; keep parity here.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1674546Z ^[[36;1mif [ -z "${TARGET_PARISH}" ] && [ "${HARVEST_DIOCESE}" != "all" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1675047Z ^[[36;1m  SHORT="${HARVEST_DIOCESE%_diocese}"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1675416Z ^[[36;1m  mkdir -p docs/mega_pdf^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1675822Z ^[[36;1m  if [ -f "mega_pdf/${SHORT}_mega_bulletin.pdf" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1676312Z ^[[36;1m    INDEX="mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1676746Z ^[[36;1m    if [ ! -f "${INDEX}" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1677412Z ^[[36;1m      echo "::error::Missing page index for ${SHORT}_mega_bulletin.pdf; refusing to publish an OCR-incomplete bulletin."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1678075Z ^[[36;1m      exit 1^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1678343Z ^[[36;1m    fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1678807Z ^[[36;1m    cp -f "mega_pdf/${SHORT}_mega_bulletin.pdf" "docs/mega_pdf/${SHORT}_mega_bulletin.pdf"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1679459Z ^[[36;1m    cp -f "${INDEX}" "docs/mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1680063Z ^[[36;1m    git add -f "mega_pdf/${SHORT}_mega_bulletin.pdf" "docs/mega_pdf/${SHORT}_mega_bulletin.pdf"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1680786Z ^[[36;1m    git add -f "${INDEX}" "docs/mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1681415Z ^[[36;1m    # p1.jpg must match new PDF page 1 (08/10/2026: PDF Annagry-first, preview still Ardara).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1681977Z ^[[36;1m    if [ -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1682591Z ^[[36;1m      cp -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" "docs/mega_pdf/${SHORT}_mega_bulletin_p1.jpg"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1683300Z ^[[36;1m      git add -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" "docs/mega_pdf/${SHORT}_mega_bulletin_p1.jpg"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1683806Z ^[[36;1m    fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1684028Z ^[[36;1m  fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1684252Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1684594Z ^[[36;1m# Teach the Brain: how site discovery found any bulletin this week.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1685181Z ^[[36;1mpython scripts/remember_discoveries.py --report Bulletins/report.json || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1685927Z ^[[36;1mgit add -f parishes/discovery_memory.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1686870Z ^[[36;1mgit add -f parishes/consecutive_failures.json parishes/stale_bulletins.json parishes/retry_queue.json parishes/parish_status.json parishes/training_backlog.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1687769Z ^[[36;1mif git diff --cached --quiet; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1688310Z ^[[36;1m  echo "ℹ️  No staged changes — skipping commit."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1688678Z ^[[36;1m  exit 0^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1688907Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1689287Z ^[[36;1mgit commit -m "chore: add harvested bulletins for $(date +%Y-%m-%d) [skip ci]"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1689875Z ^[[36;1m# Generated harvest outputs (mega PDFs, diocese pages, report/status)^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1690428Z ^[[36;1m# cannot always merge. On add/add or content conflict during rebase,^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1691280Z ^[[36;1m# keep the files this harvest just generated and continue.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1691831Z ^[[36;1m# Single-parish tests overlap (per-parish concurrency groups): merge^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1692368Z ^[[36;1m# only TARGET_PARISH's row so one Send & test never erases another.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1692884Z ^[[36;1m# One-diocese runs merge only that diocese's rows — a Clogher run^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1693394Z ^[[36;1m# must not put Derry / Down & Connor back to "0 of N found" (28/09).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1694164Z ^[[36;1mpython scripts/push_harvest_results.py --remote origin --branch main --target-parish "${TARGET_PARISH}" --diocese "${HARVEST_DIOCESE}"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1724617Z shell: /usr/bin/bash -e {0}
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1724907Z env:
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1725211Z   pythonLocation: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1725709Z   PKG_CONFIG_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib/pkgconfig
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1726201Z   Python_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1726636Z   Python2_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1727076Z   Python3_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1727507Z   LD_LIBRARY_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1727880Z   TARGET_PARISH: mohill
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1728147Z   HARVEST_DIOCESE: ardagh_diocese
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.1728427Z ##[endgroup]
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.4258751Z 0 of 17 discovery win(s) written to the Brain's memory
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.5681015Z [main bf96626] chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T19:54:10.5681788Z  34 files changed, 291 insertions(+), 293 deletions(-)
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9396502Z To https://github.com/Raphoe-Diocese/parish_harvester
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9397379Z  ! [rejected]        HEAD -> main (fetch first)
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9398167Z error: failed to push some refs to 'https://github.com/Raphoe-Diocese/parish_harvester'
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9398905Z hint: Updates were rejected because the remote contains work that you do not
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9399608Z hint: have locally. This is usually caused by another repository pushing to
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9400226Z hint: the same ref. If you want to integrate the remote changes, use
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9401010Z hint: 'git pull' before pushing again.
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9401528Z hint: See the 'Note about fast-forwards' in 'git push --help' for details.
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9404461Z ⚠️  Push attempt 1 failed; fetching and rebasing…
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9405004Z Auto-merging Bulletins/dashboard.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9405520Z CONFLICT (content): Merge conflict in Bulletins/dashboard.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9406012Z Auto-merging Bulletins/report.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9406459Z CONFLICT (content): Merge conflict in Bulletins/report.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9406931Z Auto-merging Bulletins/report.txt
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9407366Z CONFLICT (content): Merge conflict in Bulletins/report.txt
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9407850Z Auto-merging docs/dioceses/achonry/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9408589Z CONFLICT (content): Merge conflict in docs/dioceses/achonry/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9409171Z Auto-merging docs/dioceses/ardagh-and-clonmacnoise/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9409811Z CONFLICT (content): Merge conflict in docs/dioceses/ardagh-and-clonmacnoise/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9410389Z Auto-merging docs/dioceses/armagh/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9411320Z CONFLICT (content): Merge conflict in docs/dioceses/armagh/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9411853Z Auto-merging docs/dioceses/cashel-and-emly/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9412399Z CONFLICT (content): Merge conflict in docs/dioceses/cashel-and-emly/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9412936Z Auto-merging docs/dioceses/clogher/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9413425Z CONFLICT (content): Merge conflict in docs/dioceses/clogher/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9413933Z Auto-merging docs/dioceses/cloyne/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9414410Z CONFLICT (content): Merge conflict in docs/dioceses/cloyne/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9414923Z Auto-merging docs/dioceses/cork-and-ross/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9415445Z CONFLICT (content): Merge conflict in docs/dioceses/cork-and-ross/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9415961Z Auto-merging docs/dioceses/derry/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9416426Z CONFLICT (content): Merge conflict in docs/dioceses/derry/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9416973Z Auto-merging docs/dioceses/down-and-connor/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9417515Z CONFLICT (content): Merge conflict in docs/dioceses/down-and-connor/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9418037Z Auto-merging docs/dioceses/dromore/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9418497Z CONFLICT (content): Merge conflict in docs/dioceses/dromore/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9418947Z Auto-merging docs/dioceses/dublin/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9419382Z CONFLICT (content): Merge conflict in docs/dioceses/dublin/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9419829Z Auto-merging docs/dioceses/elphin/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9420264Z CONFLICT (content): Merge conflict in docs/dioceses/elphin/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9420924Z Auto-merging docs/dioceses/ferns/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9421365Z CONFLICT (content): Merge conflict in docs/dioceses/ferns/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9421907Z Auto-merging docs/dioceses/galway-kilmacduagh-and-kilfenora/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9422547Z CONFLICT (content): Merge conflict in docs/dioceses/galway-kilmacduagh-and-kilfenora/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9423108Z Auto-merging docs/dioceses/kerry/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9423539Z CONFLICT (content): Merge conflict in docs/dioceses/kerry/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9424037Z Auto-merging docs/dioceses/kildare-and-leighlin/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9424587Z CONFLICT (content): Merge conflict in docs/dioceses/kildare-and-leighlin/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9425110Z Auto-merging docs/dioceses/killala/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9425564Z CONFLICT (content): Merge conflict in docs/dioceses/killala/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9426029Z Auto-merging docs/dioceses/killaloe/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9426499Z CONFLICT (content): Merge conflict in docs/dioceses/killaloe/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9426968Z Auto-merging docs/dioceses/kilmore/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9427425Z CONFLICT (content): Merge conflict in docs/dioceses/kilmore/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9427887Z Auto-merging docs/dioceses/limerick/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9428325Z CONFLICT (content): Merge conflict in docs/dioceses/limerick/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9428756Z Auto-merging docs/dioceses/meath/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9429182Z CONFLICT (content): Merge conflict in docs/dioceses/meath/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9429613Z Auto-merging docs/dioceses/ossory/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9430046Z CONFLICT (content): Merge conflict in docs/dioceses/ossory/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9430477Z Auto-merging docs/dioceses/raphoe/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9431137Z CONFLICT (content): Merge conflict in docs/dioceses/raphoe/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9431736Z Auto-merging docs/dioceses/tuam/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9432152Z CONFLICT (content): Merge conflict in docs/dioceses/tuam/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9432688Z Auto-merging docs/dioceses/waterford-and-lismore/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9433220Z CONFLICT (content): Merge conflict in docs/dioceses/waterford-and-lismore/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9433691Z Auto-merging docs/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9434150Z CONFLICT (content): Merge conflict in docs/index.html
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9434508Z Auto-merging docs/manifest.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9434861Z CONFLICT (content): Merge conflict in docs/manifest.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9435234Z Auto-merging docs/reliability.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9435607Z CONFLICT (content): Merge conflict in docs/reliability.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9436022Z Auto-merging parishes/consecutive_failures.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9436381Z Auto-merging parishes/parish_status.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9436783Z CONFLICT (content): Merge conflict in parishes/parish_status.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9437205Z Auto-merging parishes/training_backlog.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9437619Z CONFLICT (content): Merge conflict in parishes/training_backlog.json
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9438007Z Rebasing (1/1)
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9438397Z error: could not apply bf96626... chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9438932Z hint: Resolve all conflicts manually, mark them as resolved with
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9439435Z hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9439927Z hint: You can instead skip this commit: run "git rebase --skip".
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9440440Z hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9441281Z hint: Disable this message with "git config set advice.mergeConflict false"
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9441845Z Could not apply bf96626... # chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9442475Z ❌ Rebase failed; aborting. No module named 'pypdf'
harvest	Commit bulletins back to repo	2026-12-02T19:54:15.9658041Z ##[error]Process completed with exit code 1.
```
