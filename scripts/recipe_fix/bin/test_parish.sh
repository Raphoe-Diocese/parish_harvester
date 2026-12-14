#!/usr/bin/env bash
# Start a single-parish test harvest on main (run_tests=false) and print its run id.
# Usage: test_parish.sh FOLDER KEY
set -u
if [ $# -ne 2 ]; then echo "usage: test_parish.sh FOLDER KEY"; exit 64; fi
FOLDER="$1"; KEY="$2"
R=Raphoe-Diocese/parish_harvester
case "$FOLDER" in
  cork_and_ross|down_and_connor) DIO="$FOLDER" ;;
  *) DIO="${FOLDER}_diocese" ;;
esac
T0=$(date -u -d '-40 seconds' +%Y-%m-%dT%H:%M:%SZ)
if ! gh workflow run harvest.yml -R "$R" --ref main -f target_parish="$KEY" -f diocese="$DIO" -f run_tests=false 2>&1; then
  echo "DISPATCH FAILED"; exit 1
fi
for i in $(seq 1 25); do
  sleep 6
  ID=$(gh run list -R "$R" -w harvest.yml -e workflow_dispatch -L 40 --json databaseId,displayTitle,createdAt \
       -q ".[] | select(.displayTitle==\"Harvest $KEY\" and .createdAt >= \"$T0\") | .databaseId" 2>/dev/null | head -1)
  if [ -n "$ID" ]; then
    echo "RUN $ID started for $KEY ($DIO). Check it in ~6-15 minutes with: check_run.sh $ID $KEY"
    echo "$(date -u +%FT%TZ) $KEY $ID" >> /home/claude/job1/runs.log
    exit 0
  fi
done
echo "Dispatched, but no run id found yet. Look with: gh run list -R $R -w harvest.yml -L 15"
