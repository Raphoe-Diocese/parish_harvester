# Deploy Parish Press to GitHub Pages — run 46684548521

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_dispatch · branch main · commit 59e62c0e
- Started: 2026-12-01T15:53:34Z · updated: 2026-12-01T15:54:44Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46684548521

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (4)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/deploy-pages@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
- **failure**: Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
    at processTicksAndRejections (node:internal/process/task_queues:104:5)
    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
- **failure**: Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-01T15:54:40.3585083Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3585368Z with:
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3587835Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3588020Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3588214Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3588410Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3588638Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3588859Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3589051Z env:
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3589240Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3589462Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3589707Z   EXTENSION_NEW_VERSION: 1.61.49
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3590099Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3591081Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3591720Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.3592130Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.4962426Z (node:2518) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.4972686Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.6622859Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.8472832Z Found 0 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.8493173Z ##[error]Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.9509846Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
deploy	Deploy to GitHub Pages	    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
deploy	Deploy to GitHub Pages	    at processTicksAndRejections (node:internal/process/task_queues:104:5)
deploy	Deploy to GitHub Pages	    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
deploy	Deploy to GitHub Pages	    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
deploy	Deploy to GitHub Pages	2026-12-01T15:54:40.9513606Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
```
