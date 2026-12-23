"""TEST COPY ONLY (never merged): go through every diocese's own website for this Christmas's Mass times. Reads only."""
import asyncio, json, re, sys
from pathlib import Path
from urllib.parse import urlparse, urljoin
from playwright.async_api import async_playwright
JOB = json.loads(Path("trial/dio.json").read_text()); part, parts = int(sys.argv[1]), int(sys.argv[2])
MINE = dict(list(JOB.items())[part - 1::parts])
OUT = Path("trial-out"); (OUT / "files").mkdir(parents=True, exist_ok=True)
XM = re.compile(r"christmas|x-?mas|nollag|24(?:th)?[ -]?dec|25(?:th)?[ -]?dec|holy-?family|nativity", re.I)
GOOD = re.compile(r"mass|ceremon|liturg|service|schedule|times|timetable|arrangement|confession|parish", re.I)
NEWS = re.compile(r"/news|/latest|/category/|/events?/|/notices|/whats-?on|mass-?times|/blog|/press|/bulletin|/newsletter|/liturgy|/calendar|/parishes?/?$", re.I)
SKIP = re.compile(r"\.(jpe?g|png|webp|gif|zip|mp3|mp4|ics)(\?|$)|/tag/|/author/|facebook|twitter|instagram|youtube|linkedin|wp-login|mailto:|tel:|ical=|/20(?:0\d|1\d|2[0-5])/", re.I)
JS = """() => { const o=[]; document.querySelectorAll('a[href]').forEach(a=>o.push([a.href.slice(0,300),(a.innerText||a.title||'').replace(/\\s+/g,' ').trim().slice(0,140)]));
 document.querySelectorAll('iframe,embed,object').forEach(i=>o.push([String(i.src||i.data||'').slice(0,300),'FRAME']));
 document.querySelectorAll('img').forEach(i=>{ if(/christ|nollag|mass/i.test((i.src||'')+(i.alt||''))) o.push([String(i.currentSrc||i.src).slice(0,300),'IMG '+(i.alt||'')+' '+i.naturalWidth+'x'+i.naturalHeight])});
 return {t:document.title, x:(document.body?document.body.innerText:''), o}; }"""


def near(text, before=2, after=14, most=5000):
    L = [re.sub(r"\s+", " ", x).strip() for x in text.splitlines()]; L = [x for x in L if x]; keep = set()
    for i, l in enumerate(L):
        if XM.search(l): keep |= set(range(max(0, i - before), min(len(L), i + after)))
    return "\n".join(L[i] for i in sorted(keep))[:most]


async def look(ctx, url, slow=2500):
    page = await ctx.new_page()
    try:
        r = await page.goto(url, wait_until="domcontentloaded", timeout=40000); await page.wait_for_timeout(slow)
        if re.search(r"one moment|just a moment|checking your browser", await page.title(), re.I): await page.wait_for_timeout(9000)
        for _ in range(4): await page.mouse.wheel(0, 3500); await page.wait_for_timeout(200)
        d = await page.evaluate(JS); d["status"] = r.status if r else None; d["url"] = page.url; return d
    except Exception as exc:
        return {"error": str(exc)[:140], "o": [], "x": "", "t": "", "url": url}
    finally:
        await page.close()


async def diocese(browser, key, job, sem):
    async with sem:
        ctx = await browser.new_context(accept_downloads=False, viewport={"width": 1200, "height": 1500}, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", locale="en-IE")
        base = job["site"]; host = urlparse(base).netloc.replace("www.", ""); done, pages, links = {}, [], {}
        queue = [base] + [urljoin(base, x) for x in ("?s=christmas+masses", "?s=christmas+ceremonies", "?s=christmas+2026", "news/", "latest-news/", "category/news/", "events/", "mass-times/")]
        while queue and len(done) < 34:
            u = queue.pop(0).split("#")[0]
            if u in done: continue
            d = await look(ctx, u); done[u] = d.get("status") or d.get("error", "")[:60]; await asyncio.sleep(0.6)
            pages.append({"url": u, "t": d["t"][:120], "status": done[u], "near": near(d["x"]) if XM.search(d["x"]) else "", "words": len(d["x"].split())})
            hot, warm = [], []
            for a, t in d["o"]:
                if not a.startswith("http"): continue
                s = a + " " + t
                if XM.search(s) and GOOD.search(s) and not re.search(r"20(?:0\d|1\d|2[0-5])(?!\d)", s): links[a] = t
                if urlparse(a).netloc.replace("www.", "") != host or SKIP.search(a) or a.split("#")[0] in done: continue
                if re.search(r"\.(pdf|docx?)(\?|$)", a, re.I): continue
                if XM.search(s): hot.append(a)
                elif NEWS.search(a): warm.append(a)
            queue = list(dict.fromkeys([x.split("#")[0] for x in hot][:14] + queue + [x.split("#")[0] for x in warm][:10]))[:60]
        files = {}
        for n, a in enumerate([a for a in links if re.search(r"\.(pdf|docx?|jpe?g|png|webp)(\?|$)", a, re.I)][:12]):
            try:
                r = await ctx.request.get(a, timeout=40000); b = await r.body()
                if r.ok and 5000 < len(b) < 12_000_000:
                    ext = re.search(r"\.(pdf|docx?|jpe?g|png|webp)", a, re.I).group(0).lower(); (OUT / "files" / f"{key}-{n}{ext}").write_bytes(b); files[f"{key}-{n}{ext}"] = [a, links[a]]
            except Exception as exc:
                files[f"err{n}"] = [a, str(exc)[:60]]
        # the page the diocese keeps for each parish we have nothing for
        par = {}
        for k, u in job["parishes"].items():
            d = await look(ctx, u, 1200); await asyncio.sleep(0.5)
            out = [[a, t] for a, t in d["o"] if a.startswith("http") and urlparse(a).netloc.replace("www.", "") != host and not re.search(r"google\.|gstatic|theway\.ie|catholicbishops|vatican|donor|stripe|cookie|complianz|safeguard|getonline|wordpress\.org|addtoany|sharer|whatsapp|intent/tweet", a, re.I)][:14]
            par[k] = {"url": u, "status": d.get("status") or d.get("error", "")[:60], "near": near(d["x"], 1, 8, 1500) if XM.search(d["x"]) else "", "out": out, "text": re.sub(r"\n\s*\n+", "\n", d["x"])[:1800]}
        await ctx.close()
        return key, {"pages": pages, "links": links, "files": files, "parishes": par}


async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(); sem = asyncio.Semaphore(5)
        res = await asyncio.gather(*(diocese(b, k, v, sem) for k, v in MINE.items()), return_exceptions=True); await b.close()
    got = {r[0]: r[1] for r in res if isinstance(r, tuple)}
    (OUT / f"dio-{part}.json").write_text(json.dumps(got))
    print({k: [len(v["pages"]), len(v["links"]), len(v["files"]), len(v["parishes"])] for k, v in got.items()}, [str(r)[:120] for r in res if not isinstance(r, tuple)])


asyncio.run(run())
