# Deploy Parish Press to GitHub Pages — run 47349539858

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit 9c441794
- Started: 2026-12-04T14:01:19Z · updated: 2026-12-04T14:03:17Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47349539858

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
deploy	Deploy to GitHub Pages	﻿2026-12-04T14:03:13.9922177Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9922503Z with:
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9924749Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9924964Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9925173Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9925386Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9925651Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9925905Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9926106Z env:
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9926307Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9926553Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9926829Z   EXTENSION_NEW_VERSION: 1.61.51
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9927093Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9927592Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9928235Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-04T14:03:13.9928600Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-04T14:03:14.1971030Z (node:2922) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-04T14:03:14.1972664Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-04T14:03:14.3249668Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-04T14:03:14.5008963Z Found 0 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-04T14:03:14.5031922Z ##[error]Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.
deploy	Deploy to GitHub Pages	2026-12-04T14:03:14.6594012Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
deploy	Deploy to GitHub Pages	    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
deploy	Deploy to GitHub Pages	    at processTicksAndRejections (node:internal/process/task_queues:104:5)
deploy	Deploy to GitHub Pages	    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
deploy	Deploy to GitHub Pages	    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
deploy	Deploy to GitHub Pages	2026-12-04T14:03:14.6599172Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
```
