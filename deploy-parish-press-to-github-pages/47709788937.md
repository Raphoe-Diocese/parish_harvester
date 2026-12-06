# Deploy Parish Press to GitHub Pages — run 47709788937

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit 0473c95e
- Started: 2026-12-06T22:23:21Z · updated: 2026-12-06T22:25:35Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47709788937

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (2)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/download-artifact@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Deployment failed, try again later.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-06T22:25:26.7552244Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7552672Z with:
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7554792Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7555078Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7555362Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7555634Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7556063Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7556334Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7556605Z env:
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7556855Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7557114Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7557417Z   EXTENSION_NEW_VERSION: 1.61.56
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7557683Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7558125Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7558673Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.7558994Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.8906452Z (node:2903) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.8908220Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-06T22:25:26.9841475Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-06T22:25:27.0838201Z Found 1 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-06T22:25:27.0847240Z Creating Pages deployment with payload:
deploy	Deploy to GitHub Pages	2026-12-06T22:25:27.0847894Z {
deploy	Deploy to GitHub Pages	2026-12-06T22:25:27.0848205Z 	"artifact_id": 16012679053,
deploy	Deploy to GitHub Pages	2026-12-06T22:25:27.0848804Z 	"pages_build_version": "0473c95e7c56de6d7ecb217906d0132bb5b17ac2",
deploy	Deploy to GitHub Pages	2026-12-06T22:25:27.0886294Z 	"oidc_token": "***"
deploy	Deploy to GitHub Pages	2026-12-06T22:25:27.0886793Z }
deploy	Deploy to GitHub Pages	2026-12-06T22:25:27.6304582Z Created deployment for 0473c95e7c56de6d7ecb217906d0132bb5b17ac2, ID: 0473c95e7c56de6d7ecb217906d0132bb5b17ac2
deploy	Deploy to GitHub Pages	2026-12-06T22:25:32.6324499Z Getting Pages deployment status...
deploy	Deploy to GitHub Pages	2026-12-06T22:25:32.9656753Z ##[error]Deployment failed, try again later.
```
