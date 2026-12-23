"""TEST COPY ONLY (never merged): the parish's own lines (office, phone, email, website) on five dioceses' parish pages. Reads only."""
import json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True)
URLS = list(json.load(open("trial/cards.json")))


def get(u):
    for n in range(3):
        try:
            q = urllib.request.Request(u, headers={"User-Agent": "ParishPressBot/1.0 (+https://www.parishpress.ie)"})
            with urllib.request.urlopen(q, timeout=40) as r: return r.read().decode("utf-8", "replace")
        except Exception as e: err = str(e)[:120]; time.sleep(3 * (n + 1))
    return "ERR " + err


def one(u):
    t = get(u)
    if t.startswith("ERR "): return u, {"error": t}
    t = re.sub(r"(?s)<(script|style|svg|noscript)\b.*?</\1>", "", t)
    i = re.search(r"(?i)parish\s+of\b(?!.{0,40}(?:</title>|\"))", t)
    body = t[t.lower().find("<main"):] if "<main" in t.lower() else t
    m = [x.start() for x in re.finditer(r"(?i)parish\s+of\b", body)]
    k = re.search(r"(?i)mass\s*times", body)
    return u, {"len": len(t), "at": m[:6], "html": body[:14000]}


if sys.argv[1] == "1":
    with ThreadPoolExecutor(4) as p: res = dict(p.map(one, URLS))
    (OUT / "cards_out.json").write_text(json.dumps(res, ensure_ascii=False)); print(len(res), sum("error" in v for v in res.values()))
