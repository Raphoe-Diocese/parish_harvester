# Deploy Parish Press to GitHub Pages — run 46974414553

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit ebbe3dda
- Started: 2026-12-02T21:26:51Z · updated: 2026-12-02T21:28:33Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46974414553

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
deploy	Deploy to GitHub Pages	﻿2026-12-02T21:28:31.0177693Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0177906Z with:
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0179737Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0179887Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0180036Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0180192Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0180383Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0180831Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0180999Z env:
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0181148Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0181350Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0181547Z   EXTENSION_NEW_VERSION: 1.61.49
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0181740Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0182100Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0182535Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.0182802Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.1521304Z (node:3053) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.1522146Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.2158969Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.3099057Z Found 0 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.3113330Z ##[error]Fetching artifact metadata failed. Is githubstatus.com reporting issues with API requests, Pages, or Actions? Please re-run the deployment at a later time.
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.4318103Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
deploy	Deploy to GitHub Pages	    at getArtifactMetadata (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/api-client.js:85:1)
deploy	Deploy to GitHub Pages	    at processTicksAndRejections (node:internal/process/task_queues:104:5)
deploy	Deploy to GitHub Pages	    at Deployment.create (/home/runner/work/_actions/actions/deploy-pages/v4/src/internal/deployment.js:66:1)
deploy	Deploy to GitHub Pages	    at main (/home/runner/work/_actions/actions/deploy-pages/v4/src/index.js:30:1)
deploy	Deploy to GitHub Pages	2026-12-02T21:28:31.4321695Z ##[error]Error: No artifacts named "github-pages" were found for this workflow run. Ensure artifacts are uploaded with actions/upload-artifact@v4 or later.
```
