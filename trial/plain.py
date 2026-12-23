"""TEST COPY ONLY (never merged): ask each parish website plainly for its pages and list the links that look like this week's or Christmas's paper. Reads only."""
import json, re, subprocess, sys, html
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, unquote, urlparse
part, parts = int(sys.argv[1]), int(sys.argv[2])
WANT = list(json.loads(Path("trial/plain.json").read_text()).items())[part - 1::parts]
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True)
NOW = re.compile(r"(?<!\d)(?:19|20|24|25|26|27)(?:st|nd|rd|th)?[\s._%-]*(?:(?:&|and|to|-|/)[\s._%-]*(?:20|27)(?:th)?[\s._%-]*)?(?:of[\s._-]*)?dec|dec(?:ember)?[\s._%-]*(?:19|20|24|25|26|27)(?!\d)|(?:20|27)[-_. ]?12[-_. ]?(?:20)?26|2026[-_. ]?12[-_. ]?(?:19|20|24|25|27)|2612(?:20|27)|(?:4th|fourth|iv)[\s._-]*(?:sunday|week)|advent[\s._-]*(?:4|iv)\b|holy[\s._-]*family|christmas|nollag|xmas", re.I)
PAPER = re.compile(r"newsletter|bulletin|nuacht|notices|parish[-_ ]?news|parish[-_ ]?notes|this[-_ ]?week|latest", re.I)


def get(url):
    r = subprocess.run(["curl", "-sSL", "--max-time", "40", "-w", "\n@@%{http_code} %{content_type} %{url_effective}", url], capture_output=True)
    body, _, tail = r.stdout.rpartition(b"\n@@")
    bits = tail.decode("utf-8", "replace").split(" ")
    return body, bits[0], " ".join(bits[1:-1]), bits[-1] if len(bits) > 1 else url, r.stderr.decode("utf-8", "replace")[:120]


def links(body, base):
    t = body.decode("utf-8", "replace"); out = []
    for m in re.finditer(r"<a\b[^>]*href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a>|<(?:img|iframe|embed|object)\b[^>]*(?:src|data)\s*=\s*[\"']([^\"']+)[\"']", t, re.S | re.I):
        u = html.unescape(m[1] or m[3] or ""); w = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", m[2] or ""))).strip()[:90]
        if u and not u.startswith(("mailto:", "tel:", "javascript:", "#", "data:")):
            out.append((urljoin(base, u), w))
    return list(dict.fromkeys(out))


def one(item):
    key, urls = item; seen = []; hits = []; todo = [(u, 0) for u in urls]; done = set()
    while todo and len(done) < 6:
        url, deep = todo.pop(0)
        if url in done: continue
        done.add(url)
        try: body, code, kind, final, err = get(url)
        except Exception as exc: seen.append([url, "error", str(exc)[:80]]); continue
        seen.append([url, code, kind[:40], len(body), final if final != url else "", err])
        if b"<" not in body[:2000] or not code.startswith("2"): continue
        L = links(body, final)
        for u, w in L:
            if NOW.search(unquote(u.rsplit("/", 2)[-2] + "/" + u.rsplit("/", 1)[-1]) if u.count("/") > 3 else u) or NOW.search(w):
                hits.append([u, w])
        if deep < 1:
            host = urlparse(final).netloc
            todo += [(u, deep + 1) for u, w in L if (PAPER.search(u) or PAPER.search(w)) and urlparse(u).netloc == host and not re.search(r"\.(pdf|jpe?g|png|webp|docx?)(\?|$)", u, re.I)][:4]
    uniq = []
    for h in hits:
        if h[0] not in [x[0] for x in uniq]: uniq.append(h)
    return key, {"asked": seen, "hits": uniq[:25]}


with ThreadPoolExecutor(12) as pool:
    res = dict(pool.map(one, WANT))
(OUT / f"plain-{part}.json").write_text(json.dumps(res)); print(len(res))
