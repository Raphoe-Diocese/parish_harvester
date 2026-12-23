"""TEST COPY ONLY (never merged): the second way in (harvester/last_look.py) on its own, for every parish of a diocese, without its own instructions.

For 20/12/2026 it knows only what was known the week before, and is measured against the newsletters we have. For 27/12/2026 it shows what is up now."""
import asyncio, json, os, shutil, subprocess, sys, time
from datetime import date
from pathlib import Path

sys.path.insert(0, os.getcwd())
import main as harvest
from harvester import keep_this_week as kw, last_look as ll
from harvester.config import PARISHES_DIR
from harvester.fetcher import FetchResult, print_newsletter_page

diocese, before = sys.argv[1], sys.argv[2]
folder = diocese.removesuffix("_diocese")
out = Path("trial-out"); (out / "files").mkdir(parents=True, exist_ok=True)
now = json.loads(Path("parishes/parish_status.json").read_text())["parishes"]
old = Path("/tmp/old"); old.mkdir(exist_ok=True)
subprocess.run(["git", "fetch", "-q", "--depth=1", "--filter=blob:none", "origin", before], check=True)
subprocess.run(["git", f"--work-tree={old}", "checkout", "FETCH_HEAD", "--", f"docs/parishes/{folder}", "parishes/parish_status.json"], check=False)
subprocess.run(["git", "reset", "-q"], check=False)
entries = harvest.parse_evidence_file(diocese, PARISHES_DIR)
rows, times = {}, {}
real_find = ll.find
looks = {}


def find(target, trail, starts, dest, **k):
    t = time.time(); look = k.get("look")
    try:
        return real_find(target, trail, starts, dest, **k)
    finally:
        looks[(target.isoformat(), dest.stem)] = {"asked": look.asked[-14:], "page": look.page, "ours": bool(look.met_ours), "seconds": round(time.time() - t), "starts": starts, "trail": len(trail)}


ll.find = find
for target, root, status in ((date(2026, 12, 20), old / "docs/parishes", old / "parishes/parish_status.json"), (date(2026, 12, 27), Path("docs/parishes"), Path("parishes/parish_status.json"))):
    def printer(entry, url, file):
        loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
        try: return loop.run_until_complete(asyncio.wait_for(print_newsletter_page(entry, url, file, target), 100))
        except Exception as exc: print(entry.key, "not printed", type(exc).__name__, exc); return False
        finally: loop.close()
    results = [FetchResult(key=e.key, display_name=e.display_name, status="error", url="", error="") for e in entries]
    t = time.time(); took = ll.last_look(results, entries, target, Path("raw") / target.isoformat(), print_page=printer, minutes=40, published_root=root, status_path=status)
    times[target.isoformat()] = round(time.time() - t)
    for r in results:
        ours = kw._published_pdf(r.key, Path("docs/parishes")); row = now.get(r.key) or {}
        known = row.get("outcome") == "ok" and row.get("last_pdf_week") == "2026-12-20" and ours is not None
        got = rows.setdefault(r.key, {"known": known, "known_url": row.get("url") if known else ""})
        cell = got[target.isoformat()] = {"url": r.url, "why": took.get(r.key, "").split(": ")[0], **looks.get((target.isoformat(), r.key), {})}
        if r.status == "ok":
            cell["same"] = kw._is_that_paper(row, ours, r.file_path)
            if not cell["same"] and r.file_path.stat().st_size < 6_000_000:
                shutil.copy(r.file_path, out / "files" / f"{target:%m%d}_{r.key}.pdf")
(out / f"{diocese}.json").write_text(json.dumps({"times": times, "rows": rows}, indent=0, ensure_ascii=False))
a = [r["2026-12-20"] for r in rows.values() if r["known"]]
print(diocese, len(rows), "parishes", len(a), "known;", sum(bool(x.get("same")) for x in a), "same;", sum(bool(x["url"]) and not x.get("same") for x in a), "another;",
      sum(bool(r["2026-12-20"]["url"]) for r in rows.values() if not r["known"]), "new;", sum(bool(r["2026-12-27"]["url"]) for r in rows.values()), "for 27/12;", times)
