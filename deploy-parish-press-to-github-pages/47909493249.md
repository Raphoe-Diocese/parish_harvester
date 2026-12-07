# Deploy Parish Press to GitHub Pages — run 47909493249

- Title: What's on: community events pages for Raphoe (/events/raphoe/, /events/)
- Event: push · branch main · commit 002c3a43
- Started: 2026-12-07T20:18:52Z · updated: 2026-12-07T20:20:39Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47909493249

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (4)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Error: Multiple artifacts named "github-pages" were unexpectedly found for this workflow run. Artifact count is 2.
- **failure**: Error: Multiple artifacts named "github-pages" were unexpectedly found for this workflow run. Artifact count is 2.
    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:89:1)
    at processTicksAndRejections (node:internal/process/task_queues:104:5)
    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
- **failure**: Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-07T20:20:37.0498726Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0499050Z with:
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0501742Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0502035Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0502252Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0502476Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0502750Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0503033Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0503247Z env:
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0503450Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0503713Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0503988Z   EXTENSION_NEW_VERSION: 1.61.56
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0504258Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0504812Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0505434Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.0505819Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.2537911Z (node:2938) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.2539727Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.3300044Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.4481248Z Found 2 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.4508384Z ##[error]Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.6099728Z ##[error]Error: Multiple artifacts named "github-pages" were unexpectedly found for this workflow run. Artifact count is 2.
deploy	Deploy to GitHub Pages	    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:89:1)
deploy	Deploy to GitHub Pages	    at processTicksAndRejections (node:internal/process/task_queues:104:5)
deploy	Deploy to GitHub Pages	    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
deploy	Deploy to GitHub Pages	    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
deploy	Deploy to GitHub Pages	2026-12-07T20:20:37.6106583Z ##[error]Error: Multiple artifacts named "github-pages" were unexpectedly found for this workflow run. Artifact count is 2.
```
