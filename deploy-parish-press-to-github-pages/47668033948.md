# Deploy Parish Press to GitHub Pages — run 47668033948

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit 24e42668
- Started: 2026-12-06T15:37:13Z · updated: 2026-12-06T15:39:44Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47668033948

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (2)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/download-artifact@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Deployment failed, try again later.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-06T15:39:36.8890561Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8890892Z with:
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8893321Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8893558Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8893770Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8894239Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8894601Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8894861Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8895067Z env:
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8895270Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8895521Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8895796Z   EXTENSION_NEW_VERSION: 1.61.53
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8896063Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8896566Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8897179Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-06T15:39:36.8897549Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.0801827Z (node:3043) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.0803219Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.1633720Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.2648255Z Found 1 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.2661451Z Creating Pages deployment with payload:
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.2662173Z {
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.2662661Z 	"artifact_id": 15995712096,
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.2663584Z 	"pages_build_version": "24e42668a6f2dabda7d795c5ed33102f7cbe4dfe",
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.2734861Z 	"oidc_token": "***"
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.2735135Z }
deploy	Deploy to GitHub Pages	2026-12-06T15:39:37.8200189Z Created deployment for 24e42668a6f2dabda7d795c5ed33102f7cbe4dfe, ID: 24e42668a6f2dabda7d795c5ed33102f7cbe4dfe
deploy	Deploy to GitHub Pages	2026-12-06T15:39:42.8214275Z Getting Pages deployment status...
deploy	Deploy to GitHub Pages	2026-12-06T15:39:43.0952514Z ##[error]Deployment failed, try again later.
```
