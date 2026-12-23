"""TEST COPY ONLY (never merged): next Sunday's harvest for the listed parishes of one diocese, with the real code of #858. Reads only, publishes nothing.

Says for each parish what its website gave when asked for 27/12/2026, and whether its paper of 20/12 would stay, and why."""
import json, os, shutil, sys, time
from pathlib import Path

sys.path.insert(0, os.getcwd())
os.environ["HARVEST_MATRIX_SLICE"] = "1"
import main as harvest
from harvester import keep_this_week as kw

diocese, target = sys.argv[1], sys.argv[2]
want = set(json.loads(Path("parishes/also_for_later_sundays.json").read_text())[target])
out = Path("trial-out"); (out / "files").mkdir(parents=True, exist_ok=True)
real = harvest.parse_evidence_file
harvest.parse_evidence_file = lambda name, folder: [e for e in real(name, folder) if e.key in want]
rows, asked = {}, {}
real_fetch, real_keep = harvest.fetch_all, kw.keep_papers_for_this_sunday_too


def told(r):
    own = r.diagnosis if isinstance(r.diagnosis, dict) else {}
    return {"status": r.status, "stale": bool(r.is_stale), "why": r.stale_reason or own.get("stale_reason") or "", "date": own.get("bulletin_date") or "",
            "error": str(r.error or "")[:260], "url": str(r.url or "")[:300], "file": bool(r.file_path and Path(r.file_path).is_file())}


async def fetch(entries, folder, sunday):
    t = time.time(); got = await real_fetch(entries, folder, sunday)
    for r in got:
        (rows if sunday.isoformat() == target else asked)[r.key] = {**told(r), "seconds": round(time.time() - t)}
    return got


def keep(results, *a, **k):
    kept = real_keep(results, *a, **k)
    for r in results:
        row = rows.setdefault(r.key, {}); row["kept"] = kept.get(r.key, "")
        if not row["kept"] and r.status == "ok" and not r.is_stale and r.file_path and Path(r.file_path).is_file():
            row["newer"] = str(r.url or ""); size = Path(r.file_path).stat().st_size
            if size < 6_000_000: shutil.copy(r.file_path, out / "files" / f"{r.key}.pdf")
    return kept


harvest.fetch_all, kw.keep_papers_for_this_sunday_too = fetch, keep
sys.argv = ["main.py", "--diocese", diocese, "--target-date", target]
t = time.time(); code = None
try:
    code = harvest.main()
except SystemExit as exc:
    code = exc.code
finally:
    (out / f"{diocese}.json").write_text(json.dumps({"exit": code, "seconds": round(time.time() - t), "rows": rows, "asked": asked}, indent=1, ensure_ascii=False))
print(diocese, len(rows), "asked;", sum(bool(r.get("kept")) for r in rows.values()), "kept;", sum("newer" in r for r in rows.values()), "newer")
