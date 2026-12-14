#!/usr/bin/env bash
# Save one parish recipe to main as its own commit, with retries.
# Usage: save_recipe.sh HELPER FOLDER KEY JSON_FILE "commit message"
#   HELPER    your helper name (h1..h8)
#   FOLDER    diocese folder, e.g. dublin
#   KEY       parish key, e.g. cabra
#   JSON_FILE the complete new recipe you wrote (e.g. /home/claude/job1/pending/h1/cabra.json)
# All saves (from every helper) take turns through one lock, each with its own
# temporary index and ref, so parallel calls can never mix up each other's commits.
set -u
if [ $# -ne 5 ]; then echo "usage: save_recipe.sh HELPER FOLDER KEY JSON_FILE \"commit message\""; exit 64; fi
H="$1"; FOLDER="$2"; KEY="$3"; SRC="$4"; MSG="$5"
REPO=/home/claude/parish_harvester
DEST="parishes/recipes/$FOLDER/$KEY.json"

python3 - "$SRC" "$KEY" "$FOLDER" <<'PY' || exit 2
import json, sys
p, key, folder = sys.argv[1:4]
try:
    r = json.load(open(p))
except Exception as e:
    sys.exit(f"NOT SAVED: {p} is not valid JSON: {e}")
errs = []
if r.get("parish_key") != key: errs.append(f"parish_key is {r.get('parish_key')!r}, expected {key!r}")
if r.get("diocese") != folder: errs.append(f"diocese is {r.get('diocese')!r}, expected {folder!r}")
reason = str(r.get("reason") or "")
if p.startswith("/home/claude/job1/originals/"):
    # Restoring the untouched original recipe: no wording rules apply.
    if errs: sys.exit("NOT SAVED: " + "; ".join(errs))
    print("restoring original recipe"); sys.exit(0)
for w in ("this-week", "this week", "not proved"):
    if w in reason.lower(): errs.append(f"reason contains banned words {w!r}")
if r.get("skip") is True:
    if r.get("status") != "inactive": errs.append('skip true needs "status": "inactive"')
    if not reason.startswith("Checked "): errs.append('skip reason must start "Checked DD/MM/YYYY: "')
elif r.get("skip") is False:
    if r.get("status") not in (None, "active"): errs.append('an active recipe needs "status": "active"')
    if reason: errs.append('an active recipe should not keep an old "reason"')
if errs:
    sys.exit("NOT SAVED: " + "; ".join(errs))
print("recipe checks ok")
PY

# Snapshot the file now, so later edits to it cannot change what is committed.
SNAP=$(mktemp /home/claude/job1/git/snap-XXXXXX.json); cp "$SRC" "$SNAP"
IDX=$(mktemp -u /home/claude/job1/git/index-XXXXXX)
REF="refs/helpers/save-$$-$RANDOM"
ERR=$(mktemp /home/claude/job1/git/err-XXXXXX)
cleanup() { rm -f "$IDX" "$SNAP"; git -C "$REPO" update-ref -d "$REF" 2>/dev/null; }
trap cleanup EXIT

export GIT_AUTHOR_NAME=Claude GIT_AUTHOR_EMAIL=noreply@anthropic.com
export GIT_COMMITTER_NAME=Claude GIT_COMMITTER_EMAIL=noreply@anthropic.com
exec 9>/home/claude/job1/git/save.lock
flock -w 600 9 || { echo "FAILED: could not get the save lock in 10 minutes"; exit 1; }
for attempt in $(seq 1 15); do
  if ! git -C "$REPO" fetch -q --depth=50 --no-write-fetch-head origin "+refs/heads/main:$REF" 2>"$ERR"; then
    sleep $((RANDOM % 6 + 3)); continue
  fi
  BASE=$(git -C "$REPO" rev-parse "$REF")
  BLOB=$(git -C "$REPO" hash-object -w "$SNAP")
  OLD=$(git -C "$REPO" rev-parse -q --verify "$BASE:$DEST" 2>/dev/null || echo none)
  if [ "$BLOB" = "$OLD" ]; then echo "UNCHANGED: main already has exactly this content for $DEST"; exit 0; fi
  rm -f "$IDX"
  if ! GIT_INDEX_FILE="$IDX" git -C "$REPO" read-tree "$BASE" 2>>"$ERR"; then sleep 3; continue; fi
  GIT_INDEX_FILE="$IDX" git -C "$REPO" update-index --add --cacheinfo "100644,$BLOB,$DEST"
  TREE=$(GIT_INDEX_FILE="$IDX" git -C "$REPO" write-tree)
  # Safety: the new commit must change exactly this one file.
  CHANGED=$(git -C "$REPO" diff-tree --no-commit-id --name-only -r "$BASE" "$TREE")
  if [ "$CHANGED" != "$DEST" ]; then echo "FAILED: commit would change [$CHANGED], not just $DEST"; exit 1; fi
  COMMIT=$(git -C "$REPO" commit-tree "$TREE" -p "$BASE" -m "$MSG")
  if git -C "$REPO" -c push.negotiate=true push -q origin "$COMMIT:refs/heads/main" 2>>"$ERR"; then
    echo "SAVED $DEST on main as commit ${COMMIT:0:7} (attempt $attempt)"
    exit 0
  fi
  sleep $((RANDOM % 5 + 2))
done
echo "FAILED to save after 15 attempts. Last errors:"; tail -6 "$ERR"; exit 1
