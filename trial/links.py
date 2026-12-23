"""TEST COPY ONLY (never merged): does every parish link open, and whose page is it? One plain request each. Reads only."""
import json, re, subprocess, sys, html
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
part, parts = int(sys.argv[1]), int(sys.argv[2])
WANT = list(json.loads(Path("trial/links.json").read_text()).items())[part - 1::parts]
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True)


def one(item):
    url, who = item
    r = subprocess.run(["curl", "-sSL", "--max-time", "40", "--retry", "1", "--retry-delay", "5", "-w", "\n@@%{http_code} %{url_effective}", url], capture_output=True)
    body, _, tail = r.stdout.rpartition(b"\n@@")
    code, _, final = tail.decode("utf-8", "replace").partition(" ")
    t = body[:1_500_000].decode("utf-8", "replace")
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", t)
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t))))
    low = text.lower()
    words = {w: low.count(w) for n in who for w in re.findall(r"[a-zà-ú']{4,}", n[2].lower())}
    return url, {"code": code, "final": final if final != url else "", "err": r.stderr.decode("utf-8", "replace")[-140:].strip(), "title": html.unescape(title[1]).strip()[:120] if title else "", "chars": len(text), "words": words,
                 "parish": bool(re.search(r"\b(?:parish|mass(?:es)?|newsletter|bulletin|church|paróiste|aifreann)\b", low)), "start": text[:160]}


with ThreadPoolExecutor(12) as pool:
    res = dict(pool.map(one, WANT))
(OUT / f"links-{part}.json").write_text(json.dumps(res)); print(len(res))
