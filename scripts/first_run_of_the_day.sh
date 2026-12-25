#!/usr/bin/env bash
# first_run_of_the_day.sh ARTIFACT FOLDER : one part of today's first harvest (Irish time), for Sunday's second run.
# The newest finished harvest of today that has the part. FOLDER is not there afterwards when there is none.
set -euo pipefail
part="$1"; folder="$2"
today="$(TZ=Europe/Dublin date +%F)"
api="repos/${GITHUB_REPOSITORY}/actions"
runs="$(gh api "${api}/workflows/harvest.yml/runs?branch=main&status=completed&created=%3E%3D${today}&per_page=20" --jq '.workflow_runs[] | .id')"
for run in ${runs}; do
  [ "${run}" != "${GITHUB_RUN_ID:-}" ] || continue
  if [ "$(gh api "${api}/runs/${run}/artifacts?name=${part}" --jq '[.artifacts[] | select(.expired | not)] | length')" -gt 0 ]; then
    gh run download "${run}" --repo "${GITHUB_REPOSITORY}" --name "${part}" --dir "${folder}"
    echo "${part} of run ${run} is in ${folder}"
    exit 0
  fi
done
echo "::notice::No first run of ${today} has ${part}: every parish is asked."
