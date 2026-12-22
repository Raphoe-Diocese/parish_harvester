"""TEST COPY ONLY (never merged): find Christmas Mass times that parishes and dioceses print on their own websites. Reads only."""
import asyncio, io, json, re, sys
from pathlib import Path
from urllib.parse import urlparse, urljoin
from playwright.async_api import async_playwright

part, parts = int(sys.argv[1]), int(sys.argv[2])
ALL = json.loads(Path("trial/xmas_sites.json").read_text())
MINE = dict(list(ALL.items())[part - 1::parts])
OUT = Path("trial-out"); (OUT / "files").mkdir(parents=True, exist_ok=True)
XM = re.compile(r"christmas|x-?mas|nollag|24(?:th)?[ -]?dec|25(?:th)?[ -]?dec|holy-?family|nativity|yule", re.I)
TIMES = re.compile(r"mass[ _-]*times|masses|mass[ _-]*schedule|liturg|services|ceremon|worship", re.I)
OLD = re.compile(r"20(?:0\d|1\d|2[0-5])(?!\d)")
NEWS = re.compile(r"news-?letter|bulletin|latest|notices|parish-?news", re.I)
JS = """() => { const o=[]; const push=(k,u,t)=>{ if(u) o.push([k,String(u).slice(0,400),String(t||'').replace(/\\s+/g,' ').trim().slice(0,120)]) };
 document.querySelectorAll('a[href]').forEach(a=>push('a',a.href,a.innerText||a.title||(a.querySelector('img')||{}).alt));
 document.querySelectorAll('img').forEach(i=>push('img',i.currentSrc||i.src||i.dataset.src,(i.alt||'')+' '+i.naturalWidth+'x'+i.naturalHeight));
 document.querySelectorAll('iframe,embed,object').forEach(i=>push('frame',i.src||i.data,i.title));
 return {t:document.title, x:(document.body?document.body.innerText:''), o}; }"""


def near(text):
    """The lines about Christmas, with the lines around them."""
    L = [re.sub(r"\s+", " ", x).strip() for x in text.splitlines()]; L = [x for x in L if x]
    keep = set()
    for i, l in enumerate(L):
        if XM.search(l):
            keep |= set(range(max(0, i - 3), min(len(L), i + 22)))
    return "\n".join(L[i] for i in sorted(keep))[:9000]


async def look(ctx, url):
    page = await ctx.new_page()
    try:
        r = await page.goto(url, wait_until="domcontentloaded", timeout=35000)
        await page.wait_for_timeout(2500)
        for _ in range(3):
            await page.mouse.wheel(0, 3500); await page.wait_for_timeout(250)
        d = await page.evaluate(JS)
        return {"url": page.url, "status": r.status if r else None, "t": d["t"], "near": near(d["x"]), "words": len(d["x"].split()), "o": d["o"]}
    except Exception as exc:
        return {"url": url, "error": str(exc)[:140], "o": [], "near": ""}
    finally:
        await page.close()


async def api(ctx, base, what):
    try:
        r = await ctx.request.get(base + what, timeout=25000)
        if r.ok:
            return await r.json()
    except Exception:
        pass
    return []


def strip(h):
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"<[^>]+>", " ", re.sub(r"<(?:br|/p|/li|/tr|/h\d|/div)[^>]*>", "\n", h or ""))).strip()


async def one(browser, key, urls, sem):
    async with sem:
        ctx = await browser.new_context(accept_downloads=False, viewport={"width": 1200, "height": 1500}, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        pages, files, done = [], {}, set()
        base = "{0.scheme}://{0.netloc}".format(urlparse(urls[0]))
        host = urlparse(base).netloc.replace("www.", "")

        async def go(u):
            u = u.split("#")[0]
            if u in done or len(done) >= 8:
                return None
            done.add(u); d = await look(ctx, u); pages.append(d); return d
        first = [u for u in urls if not re.search(r"\.(pdf|jpe?g|png|docx?)(\?|$)", u, re.I)]
        for u in dict.fromkeys(first[:2] or [base + "/"]):
            await go(u)
        # the site's own search and its newest posts and files
        for q in ("wp-json/wp/v2/posts?search=christmas&after=2026-11-25T00:00:00&per_page=10&_fields=date,link,title,content",
                  "wp-json/wp/v2/pages?search=christmas&after=2026-11-01T00:00:00&per_page=10&_fields=date,modified,link,title,content"):
            for p in await api(ctx, base + "/", q) or []:
                if isinstance(p, dict) and isinstance(p.get("content"), dict):
                    body = p["content"].get("rendered", "")
                    pages.append({"url": p.get("link"), "t": strip(p["title"]["rendered"]), "date": p.get("date"), "near": strip(body)[:6000], "api": 1,
                                  "o": [["img", x, ""] for x in re.findall(r'<img[^>]+src="([^"]+)"', body)] + [["a", x, ""] for x in re.findall(r'href="([^"]+\.(?:pdf|docx?|jpe?g|png))"', body, re.I)]})
        for m in await api(ctx, base + "/", "wp-json/wp/v2/media?after=2026-11-25T00:00:00&per_page=100&_fields=date,source_url,mime_type,title") or []:
            if isinstance(m, dict) and XM.search(m.get("source_url", "") + " " + str(m.get("title"))) or isinstance(m, dict) and re.search(r"mass", m.get("source_url", ""), re.I):
                files[m["source_url"]] = "media " + m["date"]
        # links that speak of Christmas first, then Mass times, then the newsletter
        links = []
        for d in list(pages):
            for k, u, t in d["o"]:
                if k != "a" or urlparse(u).netloc.replace("www.", "") != host or re.search(r"\.(pdf|jpe?g|png|docx?|webp)(\?|$)", u, re.I):
                    continue
                s = u + " " + t
                rank = 0 if XM.search(s) and not OLD.search(s) else 2 if TIMES.search(s) else 3 if NEWS.search(s) else 9
                if rank < 9:
                    links.append((rank, u.split("#")[0]))
        for rank, u in sorted(dict.fromkeys(links))[:6]:
            await go(u)
        for d in pages:
            for k, u, t in d["o"]:
                s = u + " " + t
                size = re.search(r"(\d+)x(\d+)$", t)
                if k in ("img", "frame", "a") and re.search(r"\.(pdf|jpe?g|png|webp|docx?)(\?|$)|squarespace-cdn|wixstatic", u, re.I) and not re.search(r"logo|icon|avatar", u, re.I):
                    if XM.search(s) and not OLD.search(re.sub(r"/20\d\d/\d\d/", "/", s)) and not re.search(r"/20(?:1\d|2[0-5])/", u) and not (size and int(size[1]) and int(size[1]) < 260):
                        files.setdefault(u, "page " + str(d.get("url"))[:200])
        kept = {}
        for n, (u, why) in enumerate(list(files.items())[:7]):
            try:
                r = await ctx.request.get(u, timeout=35000); body = await r.body()
                if not r.ok or len(body) > 12_000_000 or len(body) < 6000:
                    continue
                stem = f"{key.replace('/', '__')}-{n}"
                if body[:4] == b"%PDF":
                    if len(body) > 4_000_000: continue
                    (OUT / "files" / f"{stem}.pdf").write_bytes(body); kept[f"{stem}.pdf"] = [u, why]
                elif re.search(r"\.docx?(\?|$)", u, re.I):
                    (OUT / "files" / f"{stem}.docx").write_bytes(body); kept[f"{stem}.docx"] = [u, why]
                else:
                    from PIL import Image
                    im = Image.open(io.BytesIO(body)).convert("RGB")
                    if min(im.size) < 220: continue
                    im.thumbnail((1500, 1900)); im.save(OUT / "files" / f"{stem}.jpg", quality=62); kept[f"{stem}.jpg"] = [u, why]
            except Exception as exc:
                kept[f"error{n}"] = [u, str(exc)[:80]]
        await ctx.close()
        for d in pages:
            d["o"] = [x for x in d["o"] if XM.search(x[1] + " " + x[2])][:25]
        return key, {"pages": pages, "files": kept}


async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(); sem = asyncio.Semaphore(7)
        res = await asyncio.gather(*(one(b, k, v, sem) for k, v in MINE.items()), return_exceptions=True)
        await b.close()
    got = {r[0]: r[1] for r in res if isinstance(r, tuple)}
    bad = [str(r)[:100] for r in res if not isinstance(r, tuple)]
    (OUT / f"xmas-{part}.json").write_text(json.dumps(got))
    print(len(got), "looked at;", sum(1 for v in got.values() if any(x["near"] for x in v["pages"])), "speak of Christmas;", sum(len(v["files"]) for v in got.values()), "files;", bad[:3])


asyncio.run(run())
