#!/usr/bin/env bash
# Show the outcome of a single-parish test harvest, compactly.
# Usage: check_run.sh RUN_ID KEY
# Exit 3 = not finished yet (do other work, check again later).
set -u
if [ $# -ne 2 ]; then echo "usage: check_run.sh RUN_ID KEY"; exit 64; fi
ID="$1"; KEY="$2"; R=Raphoe-Diocese/parish_harvester
S=$(gh run view "$ID" -R "$R" --json status,conclusion -q '.status+" "+.conclusion' 2>/dev/null)
echo "run $ID: $S"
case "$S" in completed*) ;; *) echo "NOT FINISHED - do other work and check again later"; exit 3 ;; esac
LOG=/tmp/runlog-$ID.txt
gh run view "$ID" -R "$R" --log > "$LOG" 2>/dev/null
sed -E 's/^[^\t]*\t[^\t]*\t[0-9TZ:.-]+ //' "$LOG" | grep -v '\[36;1m' \
  | grep -iE "$KEY|picked|Downloaded  :|│ *(✅|❌|⚠|💥|⏭)|stale|older|too old|future|wrong|reject|not a weekly|identity|printed" \
  | grep -vE "TARGET_PARISH|harvest budget" | awk '!seen[$0]++' | cut -c1-320 | head -40
echo "--- status row for $KEY on main now:"
gh api -H "Accept: application/vnd.github.raw" "repos/$R/contents/parishes/parish_status.json" 2>/dev/null | python3 -c "
import json,sys
d=json.load(sys.stdin)['parishes'].get('$KEY',{})
print(json.dumps({k:d.get(k) for k in ('outcome','category','bulletin_date_uk','url','error','last_tested_at')}, ensure_ascii=False))"
