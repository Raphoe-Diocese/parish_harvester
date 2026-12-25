"""TEST COPY ONLY (never merged): the real Sunday harvest for the parishes of trial/doors.txt, and which answer was taken for a "prove you're human" page. Reads only."""
import json, re, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import main as harvest
from harvester import human_check as hc, bulletin_freshness as bf, paper_marks as pm, keep_this_week as kw
import pymupdf
diocese, target = sys.argv[1], sys.argv[2]
want = set(Path("_trial/trial/doors.txt").read_text().split())
real = harvest.parse_evidence_file
def only_wanted(name, folder): return [e for e in real(name, folder) if e.key in want]
if not only_wanted(diocese, harvest.PARISHES_DIR):
    print("nothing to do for", diocese); raise SystemExit(0)
harvest.parse_evidence_file = only_wanted
out = Path("trial-out"); (out / "files").mkdir(parents=True, exist_ok=True); seen = []
def who():
    return " < ".join(f"{Path(f.filename).name}:{f.lineno}" for f in reversed(traceback.extract_stack()[:-3]) if "harvester" in f.filename)[:200]
def wrap(name, says):
    was = getattr(hc, name)
    def new(*a, **k):
        r = was(*a, **k)
        if says(r):
            what = a[0] if a else ""
            seen.append({"t": round(time.time() - t0, 1), "what": name, "arg": what[:700].decode("utf-8", "replace") if isinstance(what, bytes) else str(what)[:300], "size": len(what) if isinstance(what, bytes) else None, "who": who()})
        return r
    setattr(hc, name, new)
import shutil
import harvester.fetcher as fe, harvester.replay as rp
real_cap = fe.classify_page_capped_pdf
def cap(dest, **k):
    r = real_cap(dest, **k)
    if r is not None and Path(dest).is_file() and Path(dest).stat().st_size < 9_000_000:
        shutil.copy(dest, out / "files" / f"{k['key']}-capped-{r.status}.pdf")
    return r
fe.classify_page_capped_pdf = cap
real_verify = rp._verify_bulletin_pdf
def verify(dest, *a, **k):
    try:
        return real_verify(dest, *a, **k)
    except Exception as exc:
        if "Too many" in str(exc) and Path(dest).is_file() and Path(dest).stat().st_size < 9_000_000:
            shutil.copy(dest, out / "files" / f"{Path(dest).stem}-toomany.pdf")
        raise
rp._verify_bulletin_pdf = verify
t0 = time.time()
wrap("shown", bool); wrap("leave_alone", lambda r: True); wrap("left_alone", bool)
is_it = hc.is_its_address
def address(url):
    r = is_it(url)
    if r: seen.append({"t": round(time.time() - t0, 1), "what": "address", "arg": url[:400], "who": who()})
    return r
hc.is_its_address = address
sys.argv = ["main.py", "--diocese", diocese, "--target-date", target]
try:
    code = harvest.main()
except SystemExit as exc:
    code = exc.code
except Exception:
    traceback.print_exc(); code = "crashed"
report = json.loads(Path("Bulletins/report.json").read_text()) if Path("Bulletins/report.json").is_file() else {}
rows = {}
for bucket in ("downloaded", "html_links", "skipped", "failed", "stale_rejected"):
    for item in report.get(bucket) or []:
        key = item.get("parish") or item.get("key")
        row = rows[key] = {"bucket": bucket, **{k: v for k, v in item.items() if isinstance(v, (str, int, float, bool, type(None)))}}
        if bucket == "downloaded":
            pdf = Path("Bulletins/current") / (item.get("file") or f"{key}.pdf")
            try:
                if pdf.stat().st_size < 6_000_000: shutil.copy(pdf, out / "files" / f"{key}.pdf")
                d = pymupdf.open(pdf); row["pages"] = d.page_count; text = " ".join(bf.read_pdf_page_texts(pdf)); row["typed"] = len(re.findall(r"[^\W\d_]{3,}", text)); row["whose"] = pm.whose(text, key); row["text"] = re.sub(r"\s+", " ", text)[:1500]
            except Exception as exc:
                row["problem"] = f"{type(exc).__name__}: {exc}"
(out / f"{diocese}.json").write_text(json.dumps({"exit": code, "seconds": round(time.time() - t0), "rows": rows, "seen": seen}, indent=0, ensure_ascii=False))
print("TRIAL", diocese, "exit", code, round(time.time() - t0), "s", {b: sum(r["bucket"] == b for r in rows.values()) for b in ("downloaded", "html_links", "skipped", "failed", "stale_rejected")})
