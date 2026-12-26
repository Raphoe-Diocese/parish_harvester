#!/usr/bin/env bash
# restore_first_parts.sh SLICES : for Sunday's second run. A diocese with no part in SLICES gets the first run's.
set -euo pipefail
slices="$1"
mkdir -p "${slices}"
# The names listed under "diocese:" in the matrix of harvest.yml.
dioceses="$(sed -n '/^      matrix:$/,/^    # /s/^          - \([a-z_]*\)$/\1/p' .github/workflows/harvest.yml)"
[ -n "${dioceses}" ] || { echo "::error::No dioceses found in harvest.yml"; exit 1; }
for diocese in ${dioceses}; do
  folder="${slices}/harvest-slice-${diocese}"
  [ -z "$(find "${folder}" -name report.json 2>/dev/null)" ] || continue
  rm -rf "${folder}"
  bash "$(dirname "$0")/first_run_of_the_day.sh" "harvest-slice-${diocese}" "${folder}"
done
