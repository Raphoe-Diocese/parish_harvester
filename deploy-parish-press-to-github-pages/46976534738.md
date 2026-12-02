# Deploy Parish Press to GitHub Pages — run 46976534738

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit 78aa01ec
- Started: 2026-12-02T21:38:40Z · updated: 2026-12-02T21:41:17Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46976534738

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (2)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/download-artifact@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Deployment failed, try again later.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-02T21:41:06.8346762Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8347001Z with:
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8349021Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8349193Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8349382Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8349559Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8349768Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8349965Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8350140Z env:
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8350300Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8350501Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8350716Z   EXTENSION_NEW_VERSION: 1.61.49
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8350929Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8351325Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8351781Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.8352074Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.9830280Z (node:2945) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-02T21:41:06.9831012Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-02T21:41:07.2615969Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-02T21:41:07.5552440Z Found 1 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-02T21:41:07.5562498Z Creating Pages deployment with payload:
deploy	Deploy to GitHub Pages	2026-12-02T21:41:07.5563070Z {
deploy	Deploy to GitHub Pages	2026-12-02T21:41:07.5563325Z 	"artifact_id": 15656353564,
deploy	Deploy to GitHub Pages	2026-12-02T21:41:07.5563774Z 	"pages_build_version": "78aa01ecab63135d618e943920e02c5d314931e4",
deploy	Deploy to GitHub Pages	2026-12-02T21:41:07.5624578Z 	"oidc_token": "***"
deploy	Deploy to GitHub Pages	2026-12-02T21:41:07.5624907Z }
deploy	Deploy to GitHub Pages	2026-12-02T21:41:08.2684938Z Created deployment for 78aa01ecab63135d618e943920e02c5d314931e4, ID: 78aa01ecab63135d618e943920e02c5d314931e4
deploy	Deploy to GitHub Pages	2026-12-02T21:41:13.2694542Z Getting Pages deployment status...
deploy	Deploy to GitHub Pages	2026-12-02T21:41:13.7133534Z ##[error]Deployment failed, try again later.
```
