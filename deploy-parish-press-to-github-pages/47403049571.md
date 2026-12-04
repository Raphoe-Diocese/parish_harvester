# Deploy Parish Press to GitHub Pages — run 47403049571

- Title: Trainer fingerprint: recognise DearFlip flipbooks and offer the hidde…
- Event: push · branch main · commit c3edeb54
- Started: 2026-12-04T18:56:37Z · updated: 2026-12-04T18:58:27Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47403049571

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (2)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Deployment failed, try again later.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-04T18:58:16.6826925Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6827090Z with:
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6828334Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6828451Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6828573Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6828701Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6828846Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6828990Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6829106Z env:
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6829218Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6829360Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6829507Z   EXTENSION_NEW_VERSION: 1.61.52
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6829654Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6829926Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6830241Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.6830443Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.7929789Z (node:2779) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-04T18:58:16.7930279Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-04T18:58:17.0204204Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-04T18:58:17.2763558Z Found 1 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-04T18:58:17.2772047Z Creating Pages deployment with payload:
deploy	Deploy to GitHub Pages	2026-12-04T18:58:17.2772382Z {
deploy	Deploy to GitHub Pages	2026-12-04T18:58:17.2772571Z 	"artifact_id": 15877594188,
deploy	Deploy to GitHub Pages	2026-12-04T18:58:17.2772940Z 	"pages_build_version": "c3edeb54d2ef7248126e93794afc8c1646637cb2",
deploy	Deploy to GitHub Pages	2026-12-04T18:58:17.2811540Z 	"oidc_token": "***"
deploy	Deploy to GitHub Pages	2026-12-04T18:58:17.2811801Z }
deploy	Deploy to GitHub Pages	2026-12-04T18:58:18.9835584Z Created deployment for c3edeb54d2ef7248126e93794afc8c1646637cb2, ID: c3edeb54d2ef7248126e93794afc8c1646637cb2
deploy	Deploy to GitHub Pages	2026-12-04T18:58:23.9848698Z Getting Pages deployment status...
deploy	Deploy to GitHub Pages	2026-12-04T18:58:24.3408993Z ##[error]Deployment failed, try again later.
```
