# Harvest derry_diocese — run 46907598548

- Title: Harvest derry_diocese
- Event: workflow_dispatch · branch main · commit 9aaf1c04
- Started: 2026-12-02T14:51:54Z · updated: 2026-12-02T15:22:27Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46907598548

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
harvest	Commit bulletins back to repo	﻿2026-12-02T15:02:23.1780412Z ##[group]Run set -euo pipefail
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1780858Z ^[[36;1mset -euo pipefail^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1781211Z ^[[36;1mif [ ! -f Bulletins/report.json ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1781796Z ^[[36;1m  echo "Error: harvest finished but Bulletins/report.json is missing — nothing to commit."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1782330Z ^[[36;1m  exit 1^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1782586Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1782888Z ^[[36;1mgit config user.name "github-actions[bot]"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1783410Z ^[[36;1mgit config user.email "github-actions[bot]@users.noreply.github.com"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1784082Z ^[[36;1m# Partial harvests are normal — always commit OK parishes + parish_status for the extension.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1785121Z ^[[36;1mgit add -f Bulletins/report.json Bulletins/report.txt Bulletins/dashboard.html docs/manifest.json docs/reliability.json docs/index.html docs/dioceses/ 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1786365Z ^[[36;1mgit add -f docs/mega_pdf/*.pages.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1786958Z ^[[36;1m# One-diocese runs must commit that diocese mega PDF into docs/mega_pdf.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1787543Z ^[[36;1m# Pages prefers committed PDFs over harvest artifacts. Without this,^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1788096Z ^[[36;1m# pages.json updates but the live PDF/OCR stay on last week's mega^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1788659Z ^[[36;1m# (08/10/2026: Ardara/Attymass rejected in status, still on parishpress).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1789216Z ^[[36;1m# Matrix slice jobs already commit their mega; keep parity here.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1789777Z ^[[36;1mif [ -z "${TARGET_PARISH}" ] && [ "${HARVEST_DIOCESE}" != "all" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1790237Z ^[[36;1m  SHORT="${HARVEST_DIOCESE%_diocese}"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1790605Z ^[[36;1m  mkdir -p docs/mega_pdf^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1791006Z ^[[36;1m  if [ -f "mega_pdf/${SHORT}_mega_bulletin.pdf" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1791473Z ^[[36;1m    INDEX="mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1791879Z ^[[36;1m    if [ ! -f "${INDEX}" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1792494Z ^[[36;1m      echo "::error::Missing page index for ${SHORT}_mega_bulletin.pdf; refusing to publish an OCR-incomplete bulletin."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1793089Z ^[[36;1m      exit 1^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1793354Z ^[[36;1m    fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1793788Z ^[[36;1m    cp -f "mega_pdf/${SHORT}_mega_bulletin.pdf" "docs/mega_pdf/${SHORT}_mega_bulletin.pdf"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1794395Z ^[[36;1m    cp -f "${INDEX}" "docs/mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1795015Z ^[[36;1m    git add -f "mega_pdf/${SHORT}_mega_bulletin.pdf" "docs/mega_pdf/${SHORT}_mega_bulletin.pdf"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1795878Z ^[[36;1m    git add -f "${INDEX}" "docs/mega_pdf/${SHORT}_mega_bulletin.pages.json"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1796505Z ^[[36;1m    # p1.jpg must match new PDF page 1 (08/10/2026: PDF Annagry-first, preview still Ardara).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1797078Z ^[[36;1m    if [ -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" ]; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1797669Z ^[[36;1m      cp -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" "docs/mega_pdf/${SHORT}_mega_bulletin_p1.jpg"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1798381Z ^[[36;1m      git add -f "mega_pdf/${SHORT}_mega_bulletin_p1.jpg" "docs/mega_pdf/${SHORT}_mega_bulletin_p1.jpg"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1798900Z ^[[36;1m    fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1799148Z ^[[36;1m  fi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1799393Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1799755Z ^[[36;1m# Teach the Brain: how site discovery found any bulletin this week.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1800352Z ^[[36;1mpython scripts/remember_discoveries.py --report Bulletins/report.json || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1800942Z ^[[36;1mgit add -f parishes/discovery_memory.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1801890Z ^[[36;1mgit add -f parishes/consecutive_failures.json parishes/stale_bulletins.json parishes/retry_queue.json parishes/parish_status.json parishes/training_backlog.json 2>/dev/null || true^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1802965Z ^[[36;1mif git diff --cached --quiet; then^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1803515Z ^[[36;1m  echo "ℹ️  No staged changes — skipping commit."^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1803886Z ^[[36;1m  exit 0^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1804135Z ^[[36;1mfi^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1804527Z ^[[36;1mgit commit -m "chore: add harvested bulletins for $(date +%Y-%m-%d) [skip ci]"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1805122Z ^[[36;1m# Generated harvest outputs (mega PDFs, diocese pages, report/status)^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1805942Z ^[[36;1m# cannot always merge. On add/add or content conflict during rebase,^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1806459Z ^[[36;1m# keep the files this harvest just generated and continue.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1806987Z ^[[36;1m# Single-parish tests overlap (per-parish concurrency groups): merge^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1807540Z ^[[36;1m# only TARGET_PARISH's row so one Send & test never erases another.^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1808092Z ^[[36;1m# One-diocese runs merge only that diocese's rows — a Clogher run^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1808622Z ^[[36;1m# must not put Derry / Down & Connor back to "0 of N found" (28/09).^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1809410Z ^[[36;1mpython scripts/push_harvest_results.py --remote origin --branch main --target-parish "${TARGET_PARISH}" --diocese "${HARVEST_DIOCESE}"^[[0m
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1841648Z shell: /usr/bin/bash -e {0}
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1841959Z env:
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1842286Z   pythonLocation: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1842806Z   PKG_CONFIG_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib/pkgconfig
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1843313Z   Python_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1843760Z   Python2_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1844211Z   Python3_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1844673Z   LD_LIBRARY_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1845070Z   TARGET_PARISH: 
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1845533Z   HARVEST_DIOCESE: derry_diocese
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.1845843Z ##[endgroup]
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.7481762Z   remembered clondalkin: bulletin_page https://www.clondalkinparish.com/?page_id=162
harvest	Commit bulletins back to repo	2026-12-02T15:02:23.7482878Z 1 of 13 discovery win(s) written to the Brain's memory
harvest	Commit bulletins back to repo	2026-12-02T15:02:24.0237840Z [main 85b5d3a] chore: add harvested bulletins for 2026-12-02 [skip ci]
harvest	Commit bulletins back to repo	2026-12-02T15:02:24.0238450Z  41 files changed, 6017 insertions(+), 6023 deletions(-)
harvest	Commit bulletins back to repo	2026-12-02T15:22:24.3364752Z Row-merge status files for diocese derry_diocese: 55 parish keys
harvest	Commit bulletins back to repo	2026-12-02T15:22:24.3366210Z fatal: unable to access 'https://github.com/Raphoe-Diocese/parish_harvester/': The requested URL returned error: 504
harvest	Commit bulletins back to repo	2026-12-02T15:22:24.3367607Z ⚠️  Push attempt 1 failed; fetching and rebasing…
harvest	Commit bulletins back to repo	2026-12-02T15:22:24.3368627Z fatal: unable to access 'https://github.com/Raphoe-Diocese/parish_harvester/': The requested URL returned error: 504
harvest	Commit bulletins back to repo	2026-12-02T15:22:24.3369500Z 
harvest	Commit bulletins back to repo	2026-12-02T15:22:24.3628291Z ##[error]Process completed with exit code 1.
```
