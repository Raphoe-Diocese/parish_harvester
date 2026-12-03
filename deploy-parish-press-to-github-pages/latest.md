# Deploy Parish Press to GitHub Pages — run 47142411224

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit 38f85d68
- Started: 2026-12-03T15:45:35Z · updated: 2026-12-03T15:48:59Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47142411224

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
deploy	Deploy to GitHub Pages	﻿2026-12-03T15:48:54.7221384Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7221867Z with:
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7224326Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7224574Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7224805Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7225034Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7225309Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7225581Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7225799Z env:
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7226015Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7226281Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7226553Z   EXTENSION_NEW_VERSION: 1.61.49
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7226832Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7227350Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7227972Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.7228357Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.9086077Z (node:2933) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-03T15:48:54.9087395Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-03T15:48:55.0634936Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-03T15:48:55.2294293Z Found 0 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-03T15:48:55.2321733Z ##[error]Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.
deploy	Deploy to GitHub Pages	2026-12-03T15:48:55.3895191Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
deploy	Deploy to GitHub Pages	    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
deploy	Deploy to GitHub Pages	    at processTicksAndRejections (node:internal/process/task_queues:104:5)
deploy	Deploy to GitHub Pages	    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
deploy	Deploy to GitHub Pages	    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
deploy	Deploy to GitHub Pages	2026-12-03T15:48:55.3900837Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
```
