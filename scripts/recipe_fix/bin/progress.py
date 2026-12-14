#!/usr/bin/env python3
"""Compact progress view: last state per parish per helper, plus Recipe commits on main today."""
import json, glob, os, subprocess, sys, time
from collections import Counter

FINAL = {"A-PASS", "A-LATE", "A-RESTORED", "B", "C", "NO-CHANGE"}
verbose = "-v" in sys.argv
tot = Counter()
for bf in sorted(glob.glob("/home/claude/job1/batches/h*.json")):
    h = os.path.basename(bf)[:-5]
    keys = [p["key"] for p in json.load(open(bf))]
    last = {}
    rf = f"/home/claude/job1/results/{h}.jsonl"
    mtime = ""
    if os.path.exists(rf):
        mtime = time.strftime("%H:%M", time.gmtime(os.path.getmtime(rf)))
        for line in open(rf):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("key") in keys:
                last[d["key"]] = d
    c = Counter(last[k].get("state") for k in last)
    done = sum(v for s, v in c.items() if s in FINAL)
    tot.update(c)
    todo = [k for k in keys if k not in last or last[k].get("state") not in FINAL]
    print(f"{h}: {done}/{len(keys)} final {dict(c)} last write {mtime}" + (f" | open: {' '.join(todo)}" if verbose else ""))
print("TOTAL:", dict(tot))
try:
    out = subprocess.run(
        ["gh", "api", "repos/Raphoe-Diocese/parish_harvester/commits?since=2026-12-14T06:30:00Z&per_page=100",
         "-q", '.[] | select(.commit.message|startswith("Recipe")) | .sha[0:7]+" "+(.commit.message|split("\n")[0])'],
        capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
    print(f"Recipe commits on main since 06:30 UTC: {len(out)}")
    if verbose:
        for l in out[:60]:
            print("  ", l[:150])
except Exception as e:
    print("commit check failed:", e)
