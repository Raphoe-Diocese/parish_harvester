#!/usr/bin/env python3
"""Build scripts/recipe_fix/ (state snapshot) and commit it with the HANDOVER.md block to main.
Usage: make_handover.py STAMP   e.g. make_handover.py "14/12/2026 07:40"
"""
import json, glob, os, subprocess, sys, shutil, tempfile, fcntl, time

REPO = "/home/claude/parish_harvester"
J = "/home/claude/job1"
STAMP = sys.argv[1]
OUT = tempfile.mkdtemp(prefix="handover-")
D = f"{OUT}/scripts/recipe_fix"
os.makedirs(f"{D}/bin"); os.makedirs(f"{D}/batches"); os.makedirs(f"{D}/state/results"); os.makedirs(f"{D}/state/pending")

for f in ["save_recipe.sh", "test_parish.sh", "check_run.sh", "progress.py", "reconcile.py", "make_handover.py"]:
    shutil.copy(f"{J}/bin/{f}", f"{D}/bin/{f}")
shutil.copy(f"{J}/BRIEF.md", f"{D}/BRIEF.md")
for f in glob.glob(f"{J}/batches/h*.json"):
    shutil.copy(f, f"{D}/batches/")
for f in glob.glob(f"{J}/results/h*.jsonl"):
    shutil.copy(f, f"{D}/state/results/")
for d in glob.glob(f"{J}/pending/h*"):
    if os.listdir(d):
        shutil.copytree(d, f"{D}/state/pending/{os.path.basename(d)}")
orig = {}
for f in sorted(glob.glob(f"{J}/originals/*.json")):
    folder, key = os.path.basename(f)[:-5].split("__", 1)
    orig[f"{folder}/{key}"] = open(f).read()
json.dump(orig, open(f"{D}/originals_13-12-2026.json", "w"), indent=1, ensure_ascii=False)

# ---- status table
FINAL = {"A-PASS", "A-LATE", "A-RESTORED", "B", "C", "NO-CHANGE"}
rows, counts = [], {}
for bf in sorted(glob.glob(f"{J}/batches/h*.json")):
    h = os.path.basename(bf)[:-5]
    last = {}
    rf = f"{J}/results/{h}.jsonl"
    if os.path.exists(rf):
        for line in open(rf):
            try:
                d = json.loads(line); last[d["key"]] = d
            except Exception:
                pass
    for p in json.load(open(bf)):
        d = last.get(p["key"], {})
        st = d.get("state") or "OPEN"
        counts[st] = counts.get(st, 0) + 1
        rows.append((p["folder"], p["key"], st, d.get("newest", "") or "", str(d.get("run", "") or ""),
                     (d.get("detail", "") or "").replace("|", "/").replace("\n", " ")[:220], h))
for key, folder in [("keash", "achonry"), ("ferbane", "ardagh"), ("howth", "dublin"), ("kilmoremoy", "killala")]:
    rows.append((folder, key, "NO-CHANGE", "13/12/2026", "", "Came in on Sunday evening 13/12 with its own 13/12 issue.", "-"))
    counts["NO-CHANGE"] = counts.get("NO-CHANGE", 0) + 1
rows.sort()
lines = [f"# Job 1 — newsletter recipe fixes: state at {STAMP} (Irish time)", "",
         "117 parishes that failed on Sunday 13/12/2026. One row each. States: A-PASS (new recipe, test passed with the 13/12 issue), "
         "A-LATE (recipe picks the parish's newest issue, parish hasn't posted 13/12), A-TESTING (new recipe saved on main, test run started, NOT yet judged), "
         "A-RESTORED (3 failed tests, original put back), B (marked inactive with a 'Checked 14/12/2026: …' reason), "
         "C (site down/blocked/unreadable — recipe left unchanged), NO-CHANGE (already fine), OPEN (not checked yet).", "",
         "Counts: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), "",
         "Later commits on main may be newer than this table: `git log origin/main --grep='Recipe: <key>'`.", "",
         "| Diocese | Key | State | Newest issue | Test run | Detail | Batch |", "|---|---|---|---|---|---|---|"]
lines += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} |" for r in rows]
open(f"{D}/STATUS_14-12-2026.md", "w").write("\n".join(lines) + "\n")
open(f"{J}/handover_counts.json", "w").write(json.dumps(counts))
shutil.copy(f"{J}/handover/README.md", f"{D}/README.md")
print("counts:", counts)

# ---- commit everything + HANDOVER.md block, with the shared save lock
block = open(f"{J}/handover/HANDOVER_BLOCK.md").read().replace("{COUNTS}", ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
logline = open(f"{J}/handover/LOG_ENTRY.md").read()
env = dict(os.environ, GIT_AUTHOR_NAME="Claude", GIT_AUTHOR_EMAIL="noreply@anthropic.com",
           GIT_COMMITTER_NAME="Claude", GIT_COMMITTER_EMAIL="noreply@anthropic.com")
def git(*a, inp=None, idx=None):
    e = dict(env)
    if idx: e["GIT_INDEX_FILE"] = idx
    r = subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, input=inp, env=e)
    return r
with open(f"{J}/git/save.lock", "w") as lk:
    fcntl.flock(lk, fcntl.LOCK_EX)
    for attempt in range(1, 13):
        if git("fetch", "-q", "--depth=50", "--no-write-fetch-head", "origin", "+refs/heads/main:refs/helpers/handover").returncode:
            time.sleep(4); continue
        base = git("rev-parse", "refs/helpers/handover").stdout.strip()
        hand = git("show", f"{base}:HANDOVER.md").stdout
        anchor = "## Latest update · 12/12/2026"
        logh = "## What's happening — keep this log going\n"
        if anchor not in hand or logh not in hand:
            print("anchor missing in HANDOVER.md"); sys.exit(1)
        new = hand.replace(anchor, block.rstrip() + "\n\n---\n\n" + anchor, 1)
        new = new.replace(logh, logh + "\n" + logline.rstrip() + "\n", 1)
        hp = f"{OUT}/HANDOVER.md"; open(hp, "w").write(new)
        idx = f"{J}/git/index-handover"
        if os.path.exists(idx): os.remove(idx)
        git("read-tree", base, idx=idx)
        files = [("HANDOVER.md", hp)]
        for root, _, fs in os.walk(f"{OUT}/scripts"):
            for f in fs:
                full = os.path.join(root, f)
                files.append((os.path.relpath(full, OUT), full))
        for rel, full in files:
            blob = git("hash-object", "-w", full).stdout.strip()
            mode = "100755" if rel.endswith(".sh") else "100644"
            git("update-index", "--add", "--cacheinfo", f"{mode},{blob},{rel}", idx=idx)
        tree = git("write-tree", idx=idx).stdout.strip()
        msg = f"Handover {STAMP}: Job 1 recipe fixes part-done — state, method and scripts in scripts/recipe_fix/ (Frank 14/12/2026)"
        commit = git("commit-tree", tree, "-p", base, "-m", msg).stdout.strip()
        r = git("-c", "push.negotiate=true", "push", "-q", "origin", f"{commit}:refs/heads/main")
        if r.returncode == 0:
            print(f"PUSHED handover commit {commit[:7]} ({len(files)} files) attempt {attempt}")
            git("update-ref", "-d", "refs/helpers/handover")
            break
        time.sleep(3)
    else:
        print("FAILED to push handover"); sys.exit(1)
