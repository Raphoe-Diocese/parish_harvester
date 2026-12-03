# Deploy Parish Press to GitHub Pages — run 47002775566

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit feeb2b49
- Started: 2026-12-03T00:22:45Z · updated: 2026-12-03T00:24:35Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47002775566

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (4)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/download-artifact@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
- **failure**: Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
    at processTicksAndRejections (node:internal/process/task_queues:104:5)
    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
- **failure**: Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-03T00:24:30.8375175Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8375563Z with:
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8379310Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8379574Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8379837Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8380110Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8380441Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8380759Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8381015Z env:
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8381258Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8381574Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8381918Z   EXTENSION_NEW_VERSION: 1.61.49
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8382261Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8382918Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8383742Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-03T00:24:30.8384223Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-03T00:24:31.0351699Z (node:2791) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-03T00:24:31.0353330Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-03T00:24:31.2821200Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-03T00:24:31.5983810Z Found 0 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-03T00:24:31.6020241Z ##[error]Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.
deploy	Deploy to GitHub Pages	2026-12-03T00:24:31.7702084Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
deploy	Deploy to GitHub Pages	    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
deploy	Deploy to GitHub Pages	    at processTicksAndRejections (node:internal/process/task_queues:104:5)
deploy	Deploy to GitHub Pages	    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
deploy	Deploy to GitHub Pages	    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
deploy	Deploy to GitHub Pages	2026-12-03T00:24:31.7712178Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
```
