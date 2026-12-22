"""TEST COPY ONLY (branch claude/trial-harvest, never merged): the real Sunday harvest for chosen parishes.

Runs main.py exactly as the Sunday slice does (same fetch, same guards), but only for trial/keys.txt, and writes
what happened to trial-out/<diocese>.json. Publishes nothing."""
import json, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import main as harvest

diocese, target, part, parts = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
real = harvest.parse_evidence_file
def only_wanted(name, folder):
    return [e for i, e in enumerate(real(name, folder)) if i % parts == part - 1]
out = Path("trial-out"); out.mkdir(exist_ok=True)
mine = [e.key for e in only_wanted(diocese, harvest.PARISHES_DIR)]
if not mine:
    print("nothing to do for", diocese); raise SystemExit(0)
harvest.parse_evidence_file = only_wanted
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
        key = item.get("parish")
        if key in mine:
            row = {k: v for k, v in item.items() if isinstance(v, (str, int, float, bool, type(None)))}
            pdf = Path("Bulletins/current") / (item.get("file") or f"{key}.pdf")
            if bucket == "downloaded" and pdf.is_file():
                text = subprocess.run(["pdftotext", "-l", "2", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
                row["read_by"] = "text"
                if len(re.sub(r"\W", "", text)) < 200:  # a picture: read it with the free local reader
                    row["read_by"] = "picture"
                    subprocess.run(["pdftoppm", "-r", "130", "-l", "1", "-png", str(pdf), "/tmp/pg"])
                    for png in sorted(Path("/tmp").glob("pg*.png")):
                        text += subprocess.run(["tesseract", str(png), "-"], capture_output=True, text=True).stdout
                        png.unlink()
                row["chars"] = len(text)
                row["first_lines"] = re.sub(r"\S+@\S+", "[email]", re.sub(r"\s+", " ", text))[:1500]
            if pdf.is_file() and key == "drive-1jmslbrliw":
                import shutil; shutil.copy(pdf, out / "raphoe.pdf")
            rows[key] = {"bucket": bucket, **row}
(out / f"{diocese}-{part}.json").write_text(json.dumps({"exit": code, "seconds": round(time.time() - t), "asked": mine, "rows": rows}, indent=1))
print("asked", len(mine), "downloaded", sum(r["bucket"] == "downloaded" for r in rows.values()))
missing = sorted(set(mine) - set(rows))
if missing:
    raise SystemExit(f"no result row for {missing}")
