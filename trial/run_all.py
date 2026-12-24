"""TEST COPY ONLY (never merged): the real Sunday harvest of one diocese, publishing nothing. Keeps, for every parish, what the harvest
said, and for every newsletter it would take its words, whose marks it bears and a small picture of its first page."""
import json, re, subprocess, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import main as harvest
from harvester import bulletin_freshness as bf, keep_this_week as kw, paper_marks as pm
import pymupdf

diocese, target = sys.argv[1], sys.argv[2]
out = Path("trial-out"); (out / "pics").mkdir(parents=True, exist_ok=True)
sys.argv = ["main.py", "--diocese", diocese, "--target-date", target]
t = time.time()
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
        if bucket != "downloaded":
            continue
        pdf = Path("Bulletins/current") / (item.get("file") or f"{key}.pdf")
        try:
            d = pymupdf.open(pdf); p = d[0]; z = 430 / p.rect.width
            p.get_pixmap(matrix=pymupdf.Matrix(z, z)).save(str(out / "pics" / f"{key}.jpg"), jpg_quality=45)
            row["pages"] = d.page_count
            text = " ".join(bf.read_pdf_page_texts(pdf)); row["typed"] = len(re.findall(r"[^\W\d_]{3,}", text))
            if row["typed"] < 60:
                text = kw._read_picture(pdf) or text
            row["whose"] = pm.whose(text, key); row["not_ours"] = kw.not_this_parishs(pdf, key, item.get("display_name") or "")
            row["text"] = re.sub(r"\s+", " ", text)[:6000]
        except Exception as exc:
            row["problem"] = f"{type(exc).__name__}: {exc}"
extra = {n: json.loads(Path("Bulletins", n).read_text()) for n in ("where_found.json",) if Path("Bulletins", n).is_file()}
(out / f"{diocese}.json").write_text(json.dumps({"exit": code, "seconds": round(time.time() - t), "rows": rows, "extra": extra}, indent=0, ensure_ascii=False))
print("TRIAL", diocese, "exit", code, round(time.time() - t), "s", {b: sum(r["bucket"] == b for r in rows.values()) for b in ("downloaded", "html_links", "skipped", "failed", "stale_rejected")})
