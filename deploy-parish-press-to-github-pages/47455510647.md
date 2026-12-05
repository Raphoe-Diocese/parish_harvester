# Deploy Parish Press to GitHub Pages — run 47455510647

- Title: Deploy Parish Press to GitHub Pages
- Event: workflow_run · branch main · commit 123f62eb
- Started: 2026-12-05T00:35:44Z · updated: 2026-12-05T00:38:00Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47455510647

## Jobs

- deploy: failure
    - step 'Deploy to GitHub Pages': failure

## Warnings and errors (2)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/deploy-pages@v4, actions/download-artifact@v4, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Deployment failed, try again later.

## Failed step log (last 600 lines)

```
deploy	Deploy to GitHub Pages	﻿2026-12-05T00:37:51.5676754Z ##[group]Run actions/deploy-pages@v4
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5677079Z with:
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5679741Z   token: ***
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5679958Z   timeout: 600000
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5680165Z   error_count: 10
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5680377Z   reporting_interval: 5000
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5680638Z   artifact_name: github-pages
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5680885Z   preview: false
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5681089Z env:
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5681291Z   HAD_NEW_ARTIFACTS: true
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5681538Z   EXTENSION_PREV_VERSION: unknown
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5681809Z   EXTENSION_NEW_VERSION: 1.61.53
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5682072Z   EXTENSION_MANIFEST_BUMPED: false
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5682574Z   EXTENSION_PACKAGE_URL: https://Raphoe-Diocese.github.io/parish_harvester/extension/parish_trainer.zip
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5683196Z   PAGES_BASE_URL: https://Raphoe-Diocese.github.io/parish_harvester
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.5683564Z ##[endgroup]
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.7540522Z (node:2862) [DEP0040] DeprecationWarning: The `punycode` module is deprecated. Please use a userland alternative instead.
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.7541620Z (Use `node --trace-deprecation ...` to show where the warning was created)
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.8200979Z Fetching artifact metadata for "github-pages" in this workflow run
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.9204909Z Found 1 artifact(s)
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.9217113Z Creating Pages deployment with payload:
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.9217593Z {
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.9217843Z 	"artifact_id": 15903364137,
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.9218267Z 	"pages_build_version": "123f62eb53a555e246c0e53cb3406504f4fc5cdc",
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.9254008Z 	"oidc_token": "***"
deploy	Deploy to GitHub Pages	2026-12-05T00:37:51.9254268Z }
deploy	Deploy to GitHub Pages	2026-12-05T00:37:52.6798468Z Created deployment for 123f62eb53a555e246c0e53cb3406504f4fc5cdc, ID: 123f62eb53a555e246c0e53cb3406504f4fc5cdc
deploy	Deploy to GitHub Pages	2026-12-05T00:37:57.6807268Z Getting Pages deployment status...
deploy	Deploy to GitHub Pages	2026-12-05T00:37:57.8161582Z ##[error]Deployment failed, try again later.
```
