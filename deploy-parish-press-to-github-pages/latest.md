# Deploy Parish Press to GitHub Pages — run 47871651537

- Title: Deploy: weekly-email sign-up box on the Raphoe page; handover update
- Event: push · branch main · commit 572ce1a3
- Started: 2026-12-07T16:51:46Z · updated: 2026-12-07T16:53:39Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47871651537

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (4)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
- **failure**: Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
    at processTicksAndRejections (node:internal/process/task_queues:104:5)
    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
- **failure**: Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-07T16:53:36.6697200Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6697371Z with:
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6698596Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6698717Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6698848Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6698976Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6699127Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6699282Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6699405Z env:
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6699522Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6699665Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6699820Z   EXTENSION_NEW_VERSION: 1.61.56
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6699970Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6700254Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6700581Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.6700785Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.7945365Z (node:2609) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.7946036Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-07T16:53:36.9486140Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-07T16:53:37.1267020Z Found 0 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-07T16:53:37.1282759Z ##[error]Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.
deploy	Deploy to GitHub Pages	2026-12-07T16:53:37.2298581Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
deploy	Deploy to GitHub Pages	    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
deploy	Deploy to GitHub Pages	    at processTicksAndRejections (node:internal/process/task_queues:104:5)
deploy	Deploy to GitHub Pages	    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
deploy	Deploy to GitHub Pages	    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
deploy	Deploy to GitHub Pages	2026-12-07T16:53:37.2302625Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
```
