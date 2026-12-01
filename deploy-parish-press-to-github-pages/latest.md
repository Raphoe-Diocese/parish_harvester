# Deploy Parish Press to GitHub Pages — run 46733887482

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit 89826e37
- Started: 2026-12-01T20:06:18Z · updated: 2026-12-01T20:07:59Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46733887482

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (4)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/deploy-pages@v4, actions/download-artifact@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
- **failure**: Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
    at processTicksAndRejections (node:internal/process/task_queues:104:5)
    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
- **failure**: Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-01T20:07:54.2202726Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2203032Z with:
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2205410Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2205615Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2205814Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2206019Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2206277Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2206522Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2206718Z env:
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2206910Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2207150Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2207407Z   EXTENSION_NEW_VERSION: 1.61.49
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2207658Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2208325Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2208919Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.2209268Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.4179435Z (node:2711) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.4181122Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.7047579Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.9800519Z Found 0 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-01T20:07:54.9820844Z ##[error]Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.
deploy	Deploy to GitHub Pages	2026-12-01T20:07:55.1425609Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
deploy	Deploy to GitHub Pages	    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
deploy	Deploy to GitHub Pages	    at processTicksAndRejections (node:internal/process/task_queues:104:5)
deploy	Deploy to GitHub Pages	    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
deploy	Deploy to GitHub Pages	    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
deploy	Deploy to GitHub Pages	2026-12-01T20:07:55.1433287Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
```
