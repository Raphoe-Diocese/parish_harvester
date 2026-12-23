"""TEST COPY ONLY (never merged): the real Sunday harvest for trial/keys.txt, keeping every file it looked at and why it was refused."""
import json, re, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import main as harvest
from harvester import bulletin_freshness as bf, keep_this_week as kw

diocese, target, part, parts = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
want = None if len(sys.argv) < 6 else set(Path(__file__).with_name(sys.argv[5]).read_text().split())
real = harvest.parse_evidence_file
def only_wanted(name, folder):
    return [e for i, e in enumerate(e for e in real(name, folder) if want is None or e.key in want) if i % parts == part - 1]
out = Path("trial-out"); (out / "files").mkdir(parents=True, exist_ok=True)
mine = [e.key for e in only_wanted(diocese, harvest.PARISHES_DIR)]
if not mine:
    print("nothing to do for", diocese); raise SystemExit(0)
harvest.parse_evidence_file = only_wanted
looked = []
def keep(pdf, tag, note):
    try:
        pdf = Path(pdf); sha = bf.pdf_sha256(pdf) or ""
        name = f"{pdf.stem}-{sha[:8]}.pdf"
        if pdf.is_file() and pdf.stat().st_size < 9_000_000:
            shutil.copy(pdf, out / "files" / name)
        looked.append({"file": name, "tag": tag, "note": str(note)[:400]})
    except Exception as exc:
        looked.append({"file": str(pdf), "tag": tag, "note": f"{note} [{exc}]"})
real_proven = kw.proven_current
def proven(pdf, url, t):
    r = real_proven(pdf, url, t)
    if pdf: keep(pdf, "proof", {"url": url, "result": r})
    return r
kw.proven_current = proven
real_gate = bf.freshness_verdict_for_ok_result
def gate(result, t, **k):
    v = real_gate(result, t, **k)
    if result.file_path: keep(result.file_path, "gate", {"key": result.key, "url": result.url, "status": v.status, "reason": v.reason, "date": str(v.extracted_date)})
    return v
import harvester.report, harvester.fetcher
for mod in list(sys.modules.values()):
    if getattr(mod, "__name__", "").startswith("harvester") or mod is harvest:
        for n, old, new in (("proven_current", real_proven, proven), ("freshness_verdict_for_ok_result", real_gate, gate)):
            if getattr(mod, n, None) is old: setattr(mod, n, new)
sys.argv = ["main.py", "--diocese", diocese, "--target-date", target]
t = time.time()
try:
    code = harvest.main()
except SystemExit as exc:
    code = exc.code
report = json.loads(Path("Bulletins/report.json").read_text())
rows = {}
for bucket in ("downloaded", "html_links", "skipped", "failed", "stale_rejected"):
    for item in report.get(bucket) or []:
        key = item.get("parish") or item.get("key")
        if key in mine:
            pdf = Path("Bulletins/current") / (item.get("file") or f"{key}.pdf")
            if bucket == "downloaded": keep(pdf, "final", {"key": key})
            rows[key] = {"bucket": bucket, **{k: v for k, v in item.items() if isinstance(v, (str, int, float, bool, type(None)))}}
(out / f"{diocese}-{part}.json").write_text(json.dumps({"exit": code, "seconds": round(time.time() - t), "asked": mine, "rows": rows, "looked": looked}, indent=1))
print("asked", len(mine), "downloaded", sum(r["bucket"] == "downloaded" for r in rows.values()))
