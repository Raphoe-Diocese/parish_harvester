"""TEST COPY ONLY: list every link, picture, frame and media file on each lost parish's pages, up to two clicks in."""
import asyncio, json, re, sys
from pathlib import Path
from urllib.parse import urljoin, urlparse
from playwright.async_api import async_playwright
sys.path.insert(0, str(Path(__file__).parents[1]))
import main as harvest
diocese, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
want = json.loads(Path("trial/lost.json").read_text())
mine = [e for i, e in enumerate(e for e in harvest.parse_evidence_file(diocese, harvest.PARISHES_DIR) if e.key in want) if i % parts == part - 1]
NEWS = re.compile(r"news-?letter|bulletin|parish-?news|notices|latest|this-?week|missalette|download|document", re.I)
FILE = re.compile(r"\.(pdf|docx?|jpe?g|png|webp|avif)(\?|$)|/getmedia/|drive\.google|docs\.google|canva|/download|onedrive|dropbox|issuu|flip", re.I)
JS = """() => { const o=[]; const push=(k,u,t)=>{ if(u) o.push([k,String(u).slice(0,400),String(t||'').replace(/\\s+/g,' ').trim().slice(0,90)]) };
 document.querySelectorAll('a[href]').forEach(a=>push('a',a.href,a.innerText||a.title));
 document.querySelectorAll('img').forEach(i=>{ if((i.naturalWidth||0)>=350||/news|bullet/i.test(i.src)) push('img',i.currentSrc||i.src,(i.alt||'')+' '+i.naturalWidth+'x'+i.naturalHeight)});
 document.querySelectorAll('iframe,embed,object').forEach(i=>push('frame',i.src||i.data,i.title)); return {t:document.title, x:(document.body?document.body.innerText:'').slice(0,2500), o}; }"""
async def look(ctx, url):
    page = await ctx.new_page(); seen = []
    page.on("response", lambda r: seen.append(["net", r.url[:400], r.headers.get("content-type", "")[:40]]) if re.search("pdf|msword|officedocument", r.headers.get("content-type", "")) else None)
    try:
        r = await page.goto(url, wait_until="domcontentloaded", timeout=40000)
        await page.wait_for_timeout(3500)
        for _ in range(4): await page.mouse.wheel(0, 3000); await page.wait_for_timeout(300)
        d = await page.evaluate(JS); d["status"] = r.status if r else None; d["o"] += seen; return d
    except Exception as exc:
        return {"error": str(exc)[:200], "o": seen}
    finally:
        await page.close()
async def one(browser, e, sem):
    async with sem:
        w = want[e.key]; ctx = await browser.new_context(ignore_https_errors=True, accept_downloads=False, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        first = [u for u in dict.fromkeys([e.bulletin_page, w["start"]]) if u and u.startswith("http") and not re.search(r"\.pdf", u, re.I)]
        site = next((u for u in [w["last"], w["start"], e.bulletin_page] if u and "http" in u and not re.search("static|cdn|cloudfront|supabase|filesusr|google|getmedia|usrfiles|churchmedia.tv/news", u)), None)
        if site: first.append(f"{urlparse(site).scheme}://{urlparse(site).netloc}/")
        done = {}; host = {urlparse(u).netloc.replace("www.", "") for u in first}
        async def go(u):
            if u not in done and len(done) < 9:
                done[u] = None; done[u] = await look(ctx, u)
        for u in dict.fromkeys(first): await go(u)
        deeper = []
        for d in list(done.values()):
            for k, u, t in d["o"]:
                if k == "a" and urlparse(u).netloc.replace("www.", "") in host and NEWS.search(u + " " + t) and not FILE.search(u): deeper.append(u.split("#")[0])
        for u in list(dict.fromkeys(deeper))[:5]: await go(u)
        for h in list(host)[:2]:
            try:
                r = await ctx.request.get(f"https://{h}/wp-json/wp/v2/media?per_page=25&orderby=date&order=desc&_fields=date,source_url,mime_type", timeout=20000)
                if r.ok: done[f"media {h}"] = {"o": [["media", m["source_url"], m["date"] + " " + m["mime_type"]] for m in await r.json()]}
            except Exception: pass
        for n, u in enumerate(w.get("peek") or []):
            try:
                r = await ctx.request.get(u, timeout=40000); body = await r.body()
                Path("trial-out/files").mkdir(parents=True, exist_ok=True)
                Path(f"trial-out/files/peek{n}-{e.key}.pdf").write_bytes(body); done[f"peek {u}"] = {"o": [["peek", u, f"{r.status} {len(body)}"]]}
            except Exception as exc: done[f"peek {u}"] = {"error": str(exc)[:200], "o": []}
        await ctx.close(); return e.key, done
async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(); sem = asyncio.Semaphore(4)
        got = dict(await asyncio.gather(*(one(b, e, sem) for e in mine))); await b.close()
    Path("trial-out").mkdir(exist_ok=True)
    Path(f"trial-out/probe-{diocese}-{part}.json").write_text(json.dumps(got))
asyncio.run(run())
