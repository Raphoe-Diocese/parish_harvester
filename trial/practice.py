"""TEST COPY ONLY (never merged): practice. Last Sunday's harvest once more, with today's code, against the newsletters we know.

Asks every parish whose newsletter of that Sunday (or of the Sunday before) we have, and says whether the harvest still finds that very
paper. Reads only, publishes nothing. A parish whose paper is known and not found has a broken way in: it is put right before Sunday.
  python practice.py DIOCESE 2026-12-20 status-before-that-sunday.json"""
import json, os, shutil, sys, time
from pathlib import Path

sys.path.insert(0, os.getcwd())
os.environ["HARVEST_MATRIX_SLICE"] = "1"
import main as harvest
from harvester import keep_this_week as kw

diocese, target, before = sys.argv[1], sys.argv[2], Path(sys.argv[3])
status = Path("parishes/parish_status.json")
from harvester import last_look as ll
found_by_look, clock = {}, {}
real_look = ll.last_look


def looked(results, *a, **k):
    t = time.time(); got = real_look(results, *a, **k); found_by_look.update(got); clock["last look"] = round(time.time() - t)
    return got


ll.last_look = looked
now = json.loads(status.read_text())["parishes"]
then = json.loads(before.read_text())["parishes"]
shutil.copy(before, status)  # what the harvest remembered on that Sunday morning
now_root, old_root = Path("docs/parishes").resolve(), Path("/tmp/old/docs/parishes")
ours = {k: p for k, row in now.items() if row.get("outcome") == "ok" and row.get("last_pdf_week") == target and (p := kw._published_pdf(k, now_root))}
kw.PUBLISHED_PARISH_PDFS = old_root  # and the papers that were up then
want = set(ours) | {k for k, row in then.items() if row.get("outcome") == "ok"}
only = Path(__file__).with_name("only.json")
if only.exists():
    want &= set(json.loads(only.read_text()))
out = Path("trial-out"); (out / "files").mkdir(parents=True, exist_ok=True)
real_parse, real_fetch, real_report = harvest.parse_evidence_file, harvest.fetch_all, harvest.generate_report
harvest.parse_evidence_file = lambda name, folder: [e for e in real_parse(name, folder) if e.key in want]
kw.keep_this_weeks_good = lambda *a, **k: {}
rows = {}


def told(r):
    own = r.diagnosis if isinstance(r.diagnosis, dict) else {}
    aside = getattr(r, "refused_path", None)
    file = Path(r.file_path) if r.file_path and Path(r.file_path).is_file() else None
    row = now.get(r.key) or {}
    same = lambda f: bool(f and r.key in ours and kw._is_that_paper(row, ours[r.key], Path(f)))
    return {"status": r.status, "stale": bool(r.is_stale), "why": r.stale_reason or own.get("stale_reason") or "", "date": str(own.get("bulletin_date") or ""),
            "error": str(r.error or "")[:400], "url": str(r.url or "")[:400], "file": bool(file), "same": same(file), "aside_same": same(aside), "aside": bool(aside)}


async def fetch(entries, folder, sunday):
    t = time.time(); got = await real_fetch(entries, folder, sunday)
    clock["seconds"] = round(time.time() - t)
    for r in got:
        rows[r.key] = {"first": told(r)}
        if r.file_path and Path(r.file_path).is_file() and not rows[r.key]["first"]["same"] and Path(r.file_path).stat().st_size < 6_000_000:
            shutil.copy(r.file_path, out / "files" / f"{r.key}.pdf")
    return got


def report(results, *a, **k):
    for r in results:
        rows.setdefault(r.key, {})["last"] = told(r)
        if r.status == "ok" and not r.is_stale and r.file_path and Path(r.file_path).is_file() and not rows[r.key]["last"]["same"] and Path(r.file_path).stat().st_size < 6_000_000:
            shutil.copy(r.file_path, out / "files" / f"{r.key}.pdf")
    return real_report(results, *a, **k)


harvest.fetch_all, harvest.generate_report = fetch, report
sys.argv = ["main.py", "--diocese", diocese, "--target-date", target]
code = None
try:
    code = harvest.main()
except SystemExit as exc:
    code = exc.code
finally:
    for k in want & set(rows):
        rows[k].update(look=found_by_look.get(k, ""), known=k in ours, known_url=(now.get(k) or {}).get("url") or "", display=(now.get(k) or {}).get("display_name") or k)
    (out / f"{diocese}.json").write_text(json.dumps({"exit": code, **clock, "rows": rows}, indent=1, ensure_ascii=False))
for f in Path(harvest.RAW_DIR, "last_look").glob("*.pdf"):
    if f.stat().st_size < 6_000_000: shutil.copy(f, out / "files" / f"ll_{f.name}")
good = sum(bool(r.get("last", {}).get("same")) and r["last"]["status"] == "ok" and not r["last"]["stale"] for r in rows.values())
print(diocese, len(rows), "asked;", len(found_by_look), "by the last look;", sum(k in ours for k in rows), "known;", good, "found again;", clock)
