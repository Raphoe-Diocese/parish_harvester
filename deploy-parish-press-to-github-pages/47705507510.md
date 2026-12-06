# Deploy Parish Press to GitHub Pages — run 47705507510

- Title: Extension 1.61.56: reading never needs the PAT — raw public files whe…
- Event: push · branch main · commit 8413e9f8
- Started: 2026-12-06T21:42:04Z · updated: 2026-12-06T21:44:04Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47705507510

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (2)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Deployment failed, try again later.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-06T21:43:54.5189982Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5190228Z with:
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5192248Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5192428Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5192612Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5192789Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5193006Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5193218Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5193407Z env:
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5193581Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5193787Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5194006Z   EXTENSION_NEW_VERSION: 1.61.56
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5194434Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5194981Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5195484Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.5195783Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.6735179Z (node:2614) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.6735883Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-06T21:43:54.9132191Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-06T21:43:55.2032156Z Found 1 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-06T21:43:55.2044863Z Creating Pages deployment with payload:
deploy	Deploy to GitHub Pages	2026-12-06T21:43:55.2045825Z {
deploy	Deploy to GitHub Pages	2026-12-06T21:43:55.2046347Z 	"artifact_id": 16011097336,
deploy	Deploy to GitHub Pages	2026-12-06T21:43:55.2046995Z 	"pages_build_version": "8413e9f890c9bd293f7c81d5234833a7a4b1169e",
deploy	Deploy to GitHub Pages	2026-12-06T21:43:55.2098878Z 	"oidc_token": "***"
deploy	Deploy to GitHub Pages	2026-12-06T21:43:55.2099198Z }
deploy	Deploy to GitHub Pages	2026-12-06T21:43:55.8331133Z Created deployment for 8413e9f890c9bd293f7c81d5234833a7a4b1169e, ID: 8413e9f890c9bd293f7c81d5234833a7a4b1169e
deploy	Deploy to GitHub Pages	2026-12-06T21:44:00.8348957Z Getting Pages deployment status...
deploy	Deploy to GitHub Pages	2026-12-06T21:44:01.1297280Z ##[error]Deployment failed, try again later.
```
