#!/usr/bin/env python3
"""Compare what each helper meant to save with what is on main now.
Usage: reconcile.py [--fix]   (--fix re-saves mismatches one by one with save_recipe.sh)"""
import json, glob, os, subprocess, sys, fcntl

REPO = "/home/claude/parish_harvester"
J = "/home/claude/job1"
REF = "refs/helpers/lead"
fix = "--fix" in sys.argv

with open(f"{J}/git/save.lock", "w") as lk:
    fcntl.flock(lk, fcntl.LOCK_EX)
    for _ in range(5):
        if subprocess.run(["git", "-C", REPO, "fetch", "-q", "--depth=50", "--no-write-fetch-head", "origin",
                           f"+refs/heads/main:{REF}"]).returncode == 0:
            break

def on_main(folder, key):
    out = subprocess.run(["git", "-C", REPO, "show", f"{REF}:parishes/recipes/{folder}/{key}.json"],
                         capture_output=True, text=True).stdout
    try:
        return json.loads(out)
    except Exception:
        return None

mism = []
for bf in sorted(glob.glob(f"{J}/batches/h*.json")):
    h = os.path.basename(bf)[:-5]
    last = {}
    rf = f"{J}/results/{h}.jsonl"
    if os.path.exists(rf):
        for line in open(rf):
            try:
                d = json.loads(line)
                last[d["key"]] = d
            except Exception:
                pass
    for p in json.load(open(bf)):
        k, folder = p["key"], p["folder"]
        st = last.get(k, {}).get("state")
        if st in ("B", "A-PASS", "A-LATE", "A-TESTING"):
            src = f"{J}/pending/{h}/{k}.json"
        elif st in ("A-RESTORED", "C", "NO-CHANGE"):
            src = p["original_copy"]
        else:
            continue
        if not os.path.exists(src):
            mism.append((h, folder, k, st, src, "pending file missing"))
            continue
        want = json.load(open(src))
        have = on_main(folder, k)
        if want != have:
            mism.append((h, folder, k, st, src, "main differs"))

print(f"mismatches: {len(mism)}")
for m in mism:
    print("  ", " | ".join(m))
if fix:
    for h, folder, k, st, src, why in mism:
        if why != "main differs":
            continue
        kind = "restored original" if src.startswith(f"{J}/originals/") else ("B" if st == "B" else "A")
        msg = f"Recipe: {k} — {kind}, re-saved after a mixed-up save (Frank 14/12/2026)"
        r = subprocess.run([f"{J}/bin/save_recipe.sh", "lead", folder, k, src, msg], capture_output=True, text=True)
        print(k, "->", (r.stdout.strip().splitlines() or ["?"])[-1], r.stderr.strip()[:200])
