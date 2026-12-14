# Job 1 tools — newsletter recipe fixes (started 14/12/2026)

`STATUS_14-12-2026.md` — state of all 117 parishes at handover (one row each, with test run ids).
`BRIEF.md` — the full method the helpers followed (A/B/C, recipe types, PASS rule, search-first rule).
`bin/` — scripts. `batches/` — the 8 helper batches. `state/` — the helpers' results and the recipe files they saved.
`originals_13-12-2026.json` — every one of the 113 recipes exactly as it was before 14/12 (`"folder/key": "<file text>"`).

## Set up in a new session (repo cloned at /home/claude/parish_harvester)
The scripts expect a work folder at /home/claude/job1:

```bash
cd /home/claude/parish_harvester
mkdir -p /home/claude/job1/{bin,batches,originals,pending,results,git}
cp scripts/recipe_fix/bin/* /home/claude/job1/bin/ && chmod +x /home/claude/job1/bin/*.sh
cp scripts/recipe_fix/BRIEF.md /home/claude/job1/
cp scripts/recipe_fix/batches/*.json /home/claude/job1/batches/
cp scripts/recipe_fix/state/results/*.jsonl /home/claude/job1/results/
cp -r scripts/recipe_fix/state/pending/* /home/claude/job1/pending/ 2>/dev/null; mkdir -p /home/claude/job1/pending/h{1..8}
python3 -c "
import json
for fk, text in json.load(open('scripts/recipe_fix/originals_13-12-2026.json')).items():
    folder, key = fk.split('/')
    open(f'/home/claude/job1/originals/{folder}__{key}.json', 'w').write(text)"
```

## Use
- Save one recipe (one commit on main, retries, lock, one-file check):
  `bin/save_recipe.sh <helper> <folder> <key> /abs/path/<key>.json "Recipe: <key> — A, … (Frank DD/MM/YYYY)"`
  Restore an original: pass `/home/claude/job1/originals/<folder>__<key>.json` as the file.
- Test one parish on main: `bin/test_parish.sh <folder> <key>` → run id; `bin/check_run.sh <run> <key>` (exit 3 = still running).
- Progress: `python3 bin/progress.py -v`. Check main matches the saved files: `python3 bin/reconcile.py` (`--fix` re-saves).
- `gh` works through the proxy for runs/logs (GitHub artifact downloads are blocked). Parish sites: WebSearch, then WebFetch.
- A helper whose results file already has lines is a restart: it skips parishes with a final state.
