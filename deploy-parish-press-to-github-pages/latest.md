# Deploy Parish Press to GitHub Pages — run 47387931982

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit a2854b7f
- Started: 2026-12-04T17:31:34Z · updated: 2026-12-04T17:34:02Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47387931982

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (2)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/download-artifact@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Deployment failed, try again later.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-04T17:33:51.4410007Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4410385Z with:
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4412963Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4413184Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4413394Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4413609Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4413868Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4414117Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4414336Z env:
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4414537Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4414781Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4415048Z   EXTENSION_NEW_VERSION: 1.61.51
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4415309Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4415805Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4416909Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.4417308Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.6444696Z (node:3072) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.6446131Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-04T17:33:51.9591673Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-04T17:33:52.2683628Z Found 1 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-04T17:33:52.2698580Z Creating Pages deployment with payload:
deploy	Deploy to GitHub Pages	2026-12-04T17:33:52.2699526Z {
deploy	Deploy to GitHub Pages	2026-12-04T17:33:52.2700132Z 	"artifact_id": 15868252747,
deploy	Deploy to GitHub Pages	2026-12-04T17:33:52.2701076Z 	"pages_build_version": "a2854b7f15843dd94f796957d6657b089baeb290",
deploy	Deploy to GitHub Pages	2026-12-04T17:33:52.2773264Z 	"oidc_token": "***"
deploy	Deploy to GitHub Pages	2026-12-04T17:33:52.2773578Z }
deploy	Deploy to GitHub Pages	2026-12-04T17:33:53.1935112Z Created deployment for a2854b7f15843dd94f796957d6657b089baeb290, ID: a2854b7f15843dd94f796957d6657b089baeb290
deploy	Deploy to GitHub Pages	2026-12-04T17:33:58.1945992Z Getting Pages deployment status...
deploy	Deploy to GitHub Pages	2026-12-04T17:33:58.4353835Z ##[error]Deployment failed, try again later.
```
