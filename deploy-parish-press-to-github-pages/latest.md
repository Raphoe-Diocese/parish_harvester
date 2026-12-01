# Deploy Parish Press to GitHub Pages — run 46684548521

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_dispatch · branch main · commit 59e62c0e
- Started: 2026-12-01T15:55:16Z · updated: 2026-12-01T15:56:27Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46684548521

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (4)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/deploy-pages@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Error: Multiple artifacts named "github-pages" were unexpectedly found for this workflow run. Artifact count is 2.
- **failure**: Error: Multiple artifacts named "github-pages" were unexpectedly found for this workflow run. Artifact count is 2.
    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:89:1)
    at processTicksAndRejections (node:internal/process/task_queues:104:5)
    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
- **failure**: Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-01T15:56:24.7024908Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7025206Z with:
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7027641Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7027847Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7028059Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7028273Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7028523Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7028767Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7028968Z env:
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7029168Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7029414Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7029698Z   EXTENSION_NEW_VERSION: 1.61.49
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7029962Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7030462Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7031055Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.7031421Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.8854845Z (node:2676) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.8855904Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-01T15:56:24.9723079Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-01T15:56:25.0516014Z Found 2 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-01T15:56:25.0541126Z ##[error]Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.
deploy	Deploy to GitHub Pages	2026-12-01T15:56:25.2064346Z ##[error]Error: Multiple artifacts named "github-pages" were unexpectedly found for this workflow run. Artifact count is 2.
deploy	Deploy to GitHub Pages	    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:89:1)
deploy	Deploy to GitHub Pages	    at processTicksAndRejections (node:internal/process/task_queues:104:5)
deploy	Deploy to GitHub Pages	    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
deploy	Deploy to GitHub Pages	    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
deploy	Deploy to GitHub Pages	2026-12-01T15:56:25.2072728Z ##[error]Error: Multiple artifacts named "github-pages" were unexpectedly found for this workflow run. Artifact count is 2.
```
