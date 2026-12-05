# Late pickup of scanner-found bulletins — run 47511252372

- Title: Late pickup of scanner-found bulletins
- Event: workflow_dispatch · branch main · commit 18dbff88
- Started: 2026-12-05T10:48:35Z · updated: 2026-12-05T10:49:26Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47511252372

## Jobs

- pickup: failure
    - step 'Re-harvest each diocese in turn, then start its OCR and report': failure

## Warnings and errors (1)

- **failure**: Process completed with exit code 1.

## Failed step log (last 600 lines)

```
pickup	Re-harvest each diocese in turn, then start its OCR and report	﻿2026-12-05T10:49:22.2968532Z ##[group]Run set -euo pipefail
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2968725Z ^[[36;1mset -euo pipefail^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2968887Z ^[[36;1m# Never pile onto a running full harvest.^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2969141Z ^[[36;1mif gh run list --workflow harvest.yml --status in_progress --json displayTitle \^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2969464Z ^[[36;1m     --jq '.[].displayTitle' | grep -qiE 'sunday-all-dioceses|full|harvest all'; then^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2969774Z ^[[36;1m  echo "::notice::A full harvest is running; late pickup will try again at its next slot."^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2970004Z ^[[36;1m  exit 0^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2970112Z ^[[36;1mfi^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2970220Z ^[[36;1m: > runs.txt^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2970350Z ^[[36;1mwhile read -r diocese; do^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2970501Z ^[[36;1m  [ -n "${diocese}" ] || continue^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2970670Z ^[[36;1m  STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2970844Z ^[[36;1m  echo "Re-harvesting ${diocese}"^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2971100Z ^[[36;1m  gh workflow run harvest.yml --ref main -f diocese="${diocese}" -f target_parish="" -f run_tests=false^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2971385Z ^[[36;1m  run_id=""^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2971510Z ^[[36;1m  for _ in $(seq 1 20); do^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2971655Z ^[[36;1m    sleep 15^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2971880Z ^[[36;1m    run_id="$(gh run list --workflow harvest.yml --event workflow_dispatch --created ">=${STARTED}" \^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2972273Z ^[[36;1m      --json databaseId,displayTitle --jq "[.[] | select(.displayTitle | contains(\"${diocese}\"))][0].databaseId // empty")"^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2972569Z ^[[36;1m    [ -n "${run_id}" ] && break^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2972712Z ^[[36;1m  done^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2972982Z ^[[36;1m  if [ -z "${run_id}" ]; then^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2973189Z ^[[36;1m    echo "::warning::Could not find the harvest run for ${diocese}; moving on."^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2973399Z ^[[36;1m    continue^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2973516Z ^[[36;1m  fi^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2973675Z ^[[36;1m  gh run watch "${run_id}" --interval 60 > /dev/null 2>&1 || true^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2973925Z ^[[36;1m  conclusion="$(gh run view "${run_id}" --json conclusion --jq .conclusion)"^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2974176Z ^[[36;1m  echo "${diocese} ${run_id} ${conclusion}" | tee -a runs.txt^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2974539Z ^[[36;1m  gh workflow run run-reports.yml --ref main -f run_id="${run_id}" || true^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2974749Z ^[[36;1mdone < dioceses.txt^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2974932Z ^[[36;1m# OCR only after every harvest has pushed, so an OCR commit never^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2975172Z ^[[36;1m# lands between two harvests. Hand the list to the OCR queue: it^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2975409Z ^[[36;1m# runs them one at a time (a concurrency group would cancel all^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2975643Z ^[[36;1m# but one) and passes leftovers on before its own time limit —^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2975877Z ^[[36;1m# this job would time out after 3–4 OCR runs (50–100 min each).^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2976119Z ^[[36;1mids="$(awk '$3 == "success" {printf "%s ", $2}' runs.txt)"^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2976301Z ^[[36;1mif [ -n "${ids}" ]; then^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2976500Z ^[[36;1m  gh workflow run ocr-queue.yml --ref main -f harvest_run_ids="${ids}"^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2976755Z ^[[36;1m  echo "OCR queued for harvest runs: ${ids}" | tee -a runs.txt^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2976933Z ^[[36;1mfi^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2977112Z ^[[36;1m{ echo "### Late pickup runs"; sed 's/^/- /' runs.txt; } >> "$GITHUB_STEP_SUMMARY"^[[0m
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2999549Z shell: /usr/bin/bash -e {0}
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2999684Z env:
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.2999832Z   pythonLocation: /opt/hostedtoolcache/Python/3.12.16/x64
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.3000061Z   PKG_CONFIG_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib/pkgconfig
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.3000286Z   Python_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.3000494Z   Python2_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.3000692Z   Python3_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.3001020Z   LD_LIBRARY_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.3002500Z   GH_TOKEN: ***
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:22.3002614Z ##[endgroup]
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:23.0870434Z Re-harvesting clonfert
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:23.7845883Z could not create workflow dispatch event: HTTP 422: Provided value 'clonfert' for input 'diocese' not in the list of allowed values (https://api.github.com/repos/Raphoe-Diocese/parish_harvester/actions/workflows/288483391/dispatches)
pickup	Re-harvest each diocese in turn, then start its OCR and report	2026-12-05T10:49:23.7877733Z ##[error]Process completed with exit code 1.
```
