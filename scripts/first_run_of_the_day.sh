#!/usr/bin/env bash
# first_run_of_the_day.sh ARTIFACT FOLDER : one part of today's first harvest (Irish time), for Sunday's second run.
# The newest finished harvest of today that has the part. FOLDER is not there afterwards when there is none.
# GitHub not answering is not "there is none": three tries, then it fails.
set -euo pipefail
part="$1"; folder="$2"
today="$(TZ=Europe/Dublin date +%F)"
api="repos/${GITHUB_REPOSITORY}/actions"
# Only the answer of the try that worked is printed: GitHub's error text of a failed one is not part of it.
retry() { local n out; for n in 1 2 3; do if out="$("$@")"; then printf '%s\n' "${out}"; return 0; fi; sleep "${RETRY_WAIT:-20}"; done; return 1; }
download() { rm -rf "${folder}.part" && gh run download "$1" --repo "${GITHUB_REPOSITORY}" --name "${part}" --dir "${folder}.part"; }
runs="$(retry gh api "${api}/workflows/harvest.yml/runs?branch=main&status=completed&created=%3E%3D${today}&per_page=20" --jq '.workflow_runs[] | .id')"
for run in ${runs}; do
  [ "${run}" != "${GITHUB_RUN_ID:-}" ] || continue
  count="$(retry gh api "${api}/runs/${run}/artifacts?name=${part}" --jq '[.artifacts[] | select(.expired | not)] | length')"
  if [ "${count}" -gt 0 ]; then
    retry download "${run}"
    mv "${folder}.part" "${folder}"
    echo "${part} of run ${run} is in ${folder}"
    exit 0
  fi
done
echo "::notice::No first run of ${today} has ${part}: every parish is asked."
