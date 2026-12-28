"""Every distinct Raphoe OCR page ever committed, keyed by (parish, issue date in the page title)."""
import json, re, subprocess, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(REPO / "scripts")]
from enrich_site import _paragraphs  # noqa: E402

def git(*a, data=None):
    return subprocess.run(["git", "-C", str(REPO), *a], input=data, capture_output=True).stdout

def build():
    log = git("log", "--all", "--format=C%H", "--raw", "--no-abbrev", "--", "docs/parishes/raphoe").decode("utf-8", "replace")
    blobs = {}
    for line in log.splitlines():
        if line.startswith(":"):
            f = line.split()
            path = f[-1]
            if path.endswith("-ocr.html") and set(f[3]) != {"0"}:
                blobs.setdefault(f[3], Path(path).name[:-9])
    out = {}
    for sha, key in blobs.items():
        page = git("cat-file", "blob", sha).decode("utf-8", "replace")
        m = re.search(r"<title>.*?(\d\d)/(\d\d)/(\d{4})\s*</title>", page)
        if not m:
            continue
        date = f"{m[3]}-{m[2]}-{m[1]}"
        paras = [str(p) for p in _paragraphs(page, fix=False)]
        old = out.get((key, date))
        if old is None or sum(map(len, paras)) > sum(map(len, old)):
            out[(key, date)] = paras
    return [{"parish": k, "date": d, "paras": p} for (k, d), p in sorted(out.items(), key=lambda x: (x[0][1], x[0][0]))]

if __name__ == "__main__":
    c = build()
    Path(sys.argv[1]).write_text(json.dumps(c))
    from collections import Counter
    for d, n in sorted(Counter(x["date"] for x in c).items()):
        print(d, n, sum(len("\n".join(x["paras"])) for x in c if x["date"] == d))
