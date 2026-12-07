# Deploy Parish Press to GitHub Pages — run 47864587880

- Title: Hero photos on diocese and parish pages
- Event: push · branch main · commit 5632b690
- Started: 2026-12-07T16:17:27Z · updated: 2026-12-07T16:19:00Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47864587880

## Jobs

- deploy: failure
    - step 'Add hero photos to diocese and parish pages': failure

## Warnings and errors (1)

- **failure**: Process completed with exit code 1.

## Failed step log (last 600 lines)

```
deploy	Add hero photos to diocese and parish pages	﻿2026-12-07T16:18:56.9893233Z ##[group]Run python3 scripts/inject_page_heroes.py _site
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9893660Z ^[[36;1mpython3 scripts/inject_page_heroes.py _site^[[0m
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9912679Z shell: /usr/bin/bash -e {0}
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9912948Z env:
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9913159Z   HAD_NEW_ARTIFACTS: true
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9913404Z   EXTENSION_PREV_VERSION: unknown
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9913663Z   EXTENSION_NEW_VERSION: 1.61.56
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9913920Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9914411Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9914977Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:56.9915311Z ##[endgroup]
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1392692Z Traceback (most recent call last):
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1396946Z   File "/home/runner/work/parish_harvester/parish_harvester/scripts/inject_page_heroes.py", line 83, in <module>
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1397525Z     d, p = run(Path(sys.argv[1] if len(sys.argv) > 1 else "_site"))
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1397942Z            ~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1398912Z   File "/home/runner/work/parish_harvester/parish_harvester/scripts/inject_page_heroes.py", line 63, in run
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1399699Z     new = add_hero(page, diocese_hero(index.parent.name),
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1400028Z                          ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1400505Z   File "/home/runner/work/parish_harvester/parish_harvester/harvester/hero_images.py", line 47, in diocese_hero
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1401131Z     from harvester.site_builder import HERO_SLIDES  # late import: site_builder imports ocr pages
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1401582Z     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1402045Z   File "/home/runner/work/parish_harvester/parish_harvester/harvester/site_builder.py", line 17, in <module>
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1402874Z     from harvester.fetcher import parse_evidence_file
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1403368Z   File "/home/runner/work/parish_harvester/parish_harvester/harvester/fetcher.py", line 24, in <module>
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1403845Z     from playwright.async_api import (
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1404101Z     ...<5 lines>...
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1404300Z     )
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1404531Z ModuleNotFoundError: No module named 'playwright'
deploy	Add hero photos to diocese and parish pages	2026-12-07T16:18:57.1646733Z ##[error]Process completed with exit code 1.
```
