# Generate OCR bulletin viewers — run 46531750706

- Title: Retest Groq OCR (Gemini and Mistral off for this run)
- Event: push · branch main · commit 0c0f5cf9
- Started: 2026-11-30T22:55:09Z · updated: 2026-12-01T00:17:51Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/46531750706

## Jobs

- generate-ocr-viewers: failure
    - step 'Commit generated bulletin pages': failure

## Warnings and errors (15)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/download-artifact@v4.1.3, actions/setup-python@v5, actions/upload-artifact@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **warning**: OCR viewers were generated but could not push to main — ocr-docs artifact was uploaded for Pages deploy.
- **failure**: Process completed with exit code 1.
- **warning**: Groq OCR failed (RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01m694we8neb3t70bjtmjpt92c` service tier `on_demand` on tokens per day (TPD): Limit 200000, Used 198985, Requested 2634. Please try again in 11m39.408s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}).
- **warning**: Groq OCR failed (RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01m694we8neb3t70bjtmjpt92c` service tier `on_demand` on tokens per day (TPD): Limit 200000, Used 199305, Requested 2607. Please try again in 13m45.984s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}).
- **warning**: Groq OCR failed (RateLimitError: Error code: 429 - {'error': {'message': "Request too large for model `qwen/qwen3.8-27b` in organization `org_01m694we8neb3t70bjtmjpt92c` service tier `on_demand` on output tokens per minute (OTPM): Limit 1000, Requested 1037. The request's expected output tokens exceed the enforced limit; reduce max_tokens (or the request's expected output) and try again. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing", 'type': 'tokens', 'code': 'rate_limit_exceeded'}}).
- **warning**: Groq OCR failed (NotFoundError: Error code: 404 - {'error': {'message': 'The model `meta-llama/llama-4-scout-17b-16e-instruct` does not exist or you do not have access to it.', 'type': 'invalid_request_error', 'code': 'model_not_found'}}).
- **warning**: Groq OCR failed (RateLimitError: Error code: 429 - {'error': {'message': "Request too large for model `qwen/qwen3.8-27b` in organization `org_01m694we8neb3t70bjtmjpt92c` service tier `on_demand` on output tokens per minute (OTPM): Limit 1000, Requested 1991. The request's expected output tokens exceed the enforced limit; reduce max_tokens (or the request's expected output) and try again. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing", 'type': 'tokens', 'code': 'rate_limit_exceeded'}}).
- **warning** (×2): Groq OCR failed (RateLimitError: Error code: 429 - {'error': {'message': "Request too large for model `qwen/qwen3.8-27b` in organization `org_01m694we8neb3t70bjtmjpt92c` service tier `on_demand` on output tokens per minute (OTPM): Limit 1000, Requested 1489. The request's expected output tokens exceed the enforced limit; reduce max_tokens (or the request's expected output) and try again. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing", 'type': 'tokens', 'code': 'rate_limit_exceeded'}}).
- **warning**: Groq OCR failed (RateLimitError: Error code: 429 - {'error': {'message': "Request too large for model `qwen/qwen3.8-27b` in organization `org_01m694we8neb3t70bjtmjpt92c` service tier `on_demand` on output tokens per minute (OTPM): Limit 1000, Requested 1345. The request's expected output tokens exceed the enforced limit; reduce max_tokens (or the request's expected output) and try again. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing", 'type': 'tokens', 'code': 'rate_limit_exceeded'}}).
- **warning** (×2): Groq OCR failed (APIStatusError: Error code: 413 - {'error': {'message': 'Request Entity Too Large', 'type': 'invalid_request_error', 'code': 'request_too_large'}}).
- **notice**: OCR provider mistral switched off for this run (.github/ocr-now.txt)
- **notice**: OCR provider gemini switched off for this run (.github/ocr-now.txt)

## Failed step log (last 600 lines)

```
generate-ocr-viewers	Commit generated bulletin pages	﻿2026-12-01T00:17:42.3003217Z ##[group]Run set -euo pipefail
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3003625Z ^[[36;1mset -euo pipefail^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3003972Z ^[[36;1mgit config user.name "github-actions[bot]"^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3004480Z ^[[36;1mgit config user.email "github-actions[bot]@users.noreply.github.com"^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3004947Z ^[[36;1mgit add docs Bulletins^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3005628Z ^[[36;1mgit add -f docs/mega_pdf/*_mega_bulletin.pdf docs/mega_pdf/*_mega_bulletin_p1.jpg docs/mega_pdf/*.pages.json docs/parishes 2>/dev/null || true^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3006323Z ^[[36;1mif git diff --cached --quiet; then^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3006805Z ^[[36;1m  echo "::warning::OCR ran but nothing changed in docs/ — nothing to commit."^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3007701Z ^[[36;1m  exit 0^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3007972Z ^[[36;1mfi^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3008374Z ^[[36;1mgit commit -m "chore: update OCR bulletin viewers for $(date -u +%Y-%m-%d)"^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3008842Z ^[[36;1mfor attempt in 1 2 3 4 5; do^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3009265Z ^[[36;1m  if git push origin HEAD:main; then^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3009666Z ^[[36;1m    echo "✅ OCR pushed on attempt ${attempt}"^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3010020Z ^[[36;1m    exit 0^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3010288Z ^[[36;1m  fi^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3010720Z ^[[36;1m  echo "⚠️  OCR push attempt ${attempt} failed; fetching and rebasing (autostash)…"^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3011237Z ^[[36;1m  git fetch origin main^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3011602Z ^[[36;1m  git rebase --autostash origin/main || {^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3011992Z ^[[36;1m    echo "❌ OCR rebase failed; aborting."^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3012355Z ^[[36;1m    git rebase --abort || true^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3012677Z ^[[36;1m    exit 1^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3012946Z ^[[36;1m  }^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3013200Z ^[[36;1mdone^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3013517Z ^[[36;1mecho "❌ Could not push OCR after 5 attempts."^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3013871Z ^[[36;1mexit 1^[[0m
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3048979Z shell: /usr/bin/bash -e {0}
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3049309Z env:
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3049664Z   pythonLocation: /opt/hostedtoolcache/Python/3.12.16/x64
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3050187Z   PKG_CONFIG_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib/pkgconfig
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3050680Z   Python_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3051142Z   Python2_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3051586Z   Python3_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3052034Z   LD_LIBRARY_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:42.3052420Z ##[endgroup]
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:44.7300198Z [main cfb4e51] chore: update OCR bulletin viewers for 2026-12-01
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:44.7300960Z  1366 files changed, 2934 insertions(+), 2139 deletions(-)
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:45.3879747Z To https://github.com/Raphoe-Diocese/parish_harvester
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:45.3880346Z  ! [rejected]        HEAD -> main (fetch first)
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:45.3880897Z error: failed to push some refs to 'https://github.com/Raphoe-Diocese/parish_harvester'
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:45.3881553Z hint: Updates were rejected because the remote contains work that you do not
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:45.3882165Z hint: have locally. This is usually caused by another repository pushing to
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:45.3882683Z hint: the same ref. If you want to integrate the remote changes, use
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:45.3883115Z hint: 'git pull' before pushing again.
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:45.3883542Z hint: See the 'Note about fast-forwards' in 'git push --help' for details.
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:45.3884657Z ⚠️  OCR push attempt 1 failed; fetching and rebasing (autostash)…
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:46.9123445Z From https://github.com/Raphoe-Diocese/parish_harvester
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:46.9124256Z  * branch            main       -> FETCH_HEAD
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:46.9124809Z    0c0f5cf..20521c5  main       -> origin/main
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.0014449Z Created autostash: bb9a20d
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5095381Z Auto-merging docs/dioceses/ardagh-and-clonmacnoise/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5096419Z CONFLICT (content): Merge conflict in docs/dioceses/ardagh-and-clonmacnoise/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5097899Z Auto-merging docs/dioceses/cashel-and-emly/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5098559Z Auto-merging docs/dioceses/clogher/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5099185Z Auto-merging docs/dioceses/cork-and-ross/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5099807Z Auto-merging docs/dioceses/derry/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5100394Z Auto-merging docs/dioceses/elphin/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5100975Z Auto-merging docs/dioceses/ferns/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5101560Z Auto-merging docs/dioceses/killaloe/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5102275Z CONFLICT (content): Merge conflict in docs/dioceses/killaloe/index.html
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5900770Z Rebasing (1/1)
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5901577Z error: could not apply cfb4e51... chore: update OCR bulletin viewers for 2026-12-01
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5902464Z hint: Resolve all conflicts manually, mark them as resolved with
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5903321Z hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5904143Z hint: You can instead skip this commit: run "git rebase --skip".
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5904967Z hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5905888Z hint: Disable this message with "git config set advice.mergeConflict false"
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5906784Z Could not apply cfb4e51... # chore: update OCR bulletin viewers for 2026-12-01
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:47.5942857Z ❌ OCR rebase failed; aborting.
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:48.0218899Z Applied autostash.
generate-ocr-viewers	Commit generated bulletin pages	2026-12-01T00:17:48.0243028Z ##[error]Process completed with exit code 1.
```
