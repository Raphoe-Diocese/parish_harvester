"""TEST COPY ONLY (never merged): ask parish websites plainly for the Christmas Mass times they print. Reads only."""
import html, io, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, unquote, urlparse
part, parts = int(sys.argv[1]), int(sys.argv[2])
WANT = list(json.loads(Path("trial/xmas_plain.json").read_text()).items())[part - 1::parts]
OUT = Path("trial-out"); (OUT / "files").mkdir(parents=True, exist_ok=True)
XM = re.compile(r"christmas|x-?mas|nollag|2[45](?:th)?[\s_.-]*dec|dec(?:ember)?[\s_.-]*2[45]|holy[\s_-]*family|nativity", re.I)
TIMES = re.compile(r"mass[\s_-]*times|masses|mass[\s_-]*schedule|liturg|services|ceremon|worship|sacrament", re.I)
NEWS = re.compile(r"news|bulletin|latest|notices|nuacht|parish[\s_-]*notes|events|blog", re.I)
OLD = re.compile(r"(?<!\d)20(?:0\d|1\d|2[0-5])(?!\d)")
FILE = re.compile(r"\.(pdf|jpe?g|png|webp|docx?)(\?|$)", re.I)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def get(url, most=45):
    for extra in ([], ["-A", UA]):
        r = subprocess.run(["curl", "-sSL", "--compressed", "--max-time", str(most), *extra, "-w", "\n@@%{http_code} %{content_type} %{url_effective}", url], capture_output=True)
        body, _, tail = r.stdout.rpartition(b"\n@@")
        bits = tail.decode("utf-8", "replace").split(" ")
        if bits[0].startswith("2") and bits[0] != "202" and len(body) > 400:
            break
    return body, bits[0], " ".join(bits[1:-1]), bits[-1] if len(bits) > 1 else url


def words(t):
    t = re.sub(r"<(script|style|noscript|svg)\b.*?</\1>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<(?:br|/p|/li|/tr|/h\d|/div|/td|/section)[^>]*>", "\n", t, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return [x for x in (re.sub(r"\s+", " ", l).strip() for l in t.splitlines()) if x]


def near(L):
    keep = set()
    for i, l in enumerate(L):
        if XM.search(l):
            keep |= set(range(max(0, i - 3), min(len(L), i + 22)))
    return "\n".join(L[i] for i in sorted(keep))[:9000]


def links(t, base):
    out = []
    for m in re.finditer(r"<a\b[^>]*href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a>|<(?:img|iframe|embed|object)\b([^>]*)>", t, re.S | re.I):
        if m[1]:
            u, w, k = m[1], re.sub("<[^>]+>", " ", m[2] or "") + " " + " ".join(re.findall(r"alt=[\"']([^\"']*)", m[2] or "")), "a"
        else:
            s = re.search(r"(?:data-src|data-lazy-src|src|data)\s*=\s*[\"']([^\"']+)[\"']", m[3] or "")
            if not s: continue
            u, w, k = s[1], " ".join(re.findall(r"(?:alt|title)=[\"']([^\"']*)", m[3])), "img"
        u = html.unescape(u); w = re.sub(r"\s+", " ", html.unescape(w)).strip()[:120]
        if u and not u.startswith(("mailto:", "tel:", "javascript:", "#", "data:")):
            out.append((k, urljoin(base, u).split("#")[0], w))
    return list(dict.fromkeys(out))


def one(item):
    key, urls = item; pages, files, done = [], {}, set()
    first = [u for u in urls if not FILE.search(u)] or ["{0.scheme}://{0.netloc}/".format(urlparse(urls[0]))]
    home = "{0.scheme}://{0.netloc}/".format(urlparse(first[0]))
    todo = [(0, u) for u in dict.fromkeys(first[:2] + ([] if re.search(r"facebook|google|dioces|parishes\.ie", home) else [home]))]
    host, rest = None, []

    def look(u):
        if u in done or len(done) >= 10: return
        done.add(u)
        try: body, code, kind, final = get(u)
        except Exception as exc: pages.append({"url": u, "status": "error", "near": str(exc)[:80]}); return
        if b"<" not in body[:3000]:
            pages.append({"url": u, "status": code, "near": "", "kind": kind}); return
        t = body.decode("utf-8", "replace"); L = words(t)
        title = re.search(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)
        pages.append({"url": final, "status": code, "t": html.unescape(re.sub(r"\s+", " ", title[1])).strip()[:120] if title else "", "near": near(L), "words": sum(len(x.split()) for x in L)})
        for k, v, w in links(t, final):
            s = unquote(v) + " " + w
            if FILE.search(v) or "wixstatic" in v or "squarespace-cdn" in v:
                if XM.search(s) and not OLD.search(re.sub(r"/20\d\d/\d\d/", "/", s)) and not re.search(r"/20(?:1\d|2[0-5])/|logo|icon|avatar", v):
                    files.setdefault(re.sub(r"(wixstatic\.com/media/[^/]+)/v1/.*", r"\1", v), final)
            elif k == "a" and urlparse(v).netloc.replace("www.", "") == urlparse(final).netloc.replace("www.", ""):
                rank = 0 if XM.search(s) and not OLD.search(s) else 2 if TIMES.search(s) else 3 if NEWS.search(s) else 9
                if rank < 9: rest.append((rank, v))
    for _, u in todo: look(u)
    base = next((p["url"] for p in pages if str(p["status"]).startswith("2")), None)
    if base:
        root = "{0.scheme}://{0.netloc}/".format(urlparse(base))
        for q in ("posts?search=christmas&after=2026-11-25T00:00:00", "pages?search=christmas&after=2026-11-01T00:00:00", "posts?search=mass&after=2026-12-12T00:00:00"):
            try:
                got = json.loads(get(root + "wp-json/wp/v2/" + q + "&per_page=8&_fields=date,link,title,content", 25)[0])
                for p in got if isinstance(got, list) else ():
                    body = p["content"]["rendered"]; L = words(body)
                    if not any(x["url"] == p["link"] for x in pages):
                        pages.append({"url": p["link"], "status": "api", "t": html.unescape(p["title"]["rendered"])[:120], "date": p["date"], "near": near([p["title"]["rendered"]] + L)[:7000]})
                    for k, v, w in links(body, root):
                        if (FILE.search(v)) and not re.search(r"/20(?:1\d|2[0-5])/|logo|icon", v) and (XM.search(p["title"]["rendered"] + unquote(v) + w)): files.setdefault(v, p["link"])
            except Exception: break
        try:
            for m in json.loads(get(root + "wp-json/wp/v2/media?after=2026-11-25T00:00:00&per_page=100&_fields=date,source_url,title", 25)[0]):
                if XM.search(unquote(m["source_url"]) + " " + str(m.get("title"))) or re.search(r"mass", m["source_url"], re.I): files.setdefault(m["source_url"], "media " + m["date"])
        except Exception: pass
        for rank, u in sorted(dict.fromkeys(rest))[:7]: look(u)
    kept = {}
    for n, (u, why) in enumerate(list(files.items())[:7]):
        try:
            body, code, kind, final = get(u)
            if not code.startswith("2") or len(body) < 6000 or len(body) > 14_000_000: continue
            stem = f"{key}-{n}"
            if body[:4] == b"%PDF":
                if len(body) > 7_000_000: continue
                (OUT / "files" / f"{stem}.pdf").write_bytes(body); kept[f"{stem}.pdf"] = [u, why]
            elif body[:2] == b"PK":
                (OUT / "files" / f"{stem}.docx").write_bytes(body); kept[f"{stem}.docx"] = [u, why]
            else:
                from PIL import Image
                im = Image.open(io.BytesIO(body)).convert("RGB")
                if min(im.size) < 220: continue
                im.thumbnail((1500, 1900)); im.save(OUT / "files" / f"{stem}.jpg", quality=62); kept[f"{stem}.jpg"] = [u, why]
        except Exception as exc: kept[f"error{n}"] = [u, str(exc)[:80]]
    return key, {"pages": pages, "files": kept}


def safe(item):
    try: return one(item)
    except Exception as exc: return item[0], {"pages": [], "files": {}, "error": str(exc)[:200]}


with ThreadPoolExecutor(14) as pool:
    res = dict(pool.map(safe, WANT))
(OUT / f"xmasplain-{part}.json").write_text(json.dumps(res))
print(len(res), "asked;", sum(any(str(p["status"]).startswith("2") for p in v["pages"]) for v in res.values()), "answered;", sum(any(p["near"] and str(p["status"])[:1] in "2a" for p in v["pages"]) for v in res.values()), "speak of Christmas;", sum(len(v["files"]) for v in res.values()), "files")
