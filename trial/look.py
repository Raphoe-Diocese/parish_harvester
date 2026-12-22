"""TEST COPY ONLY (never merged): look at a few parish websites the way a reader does, and keep what this week's newsletter really is."""
import asyncio, json, re
from pathlib import Path
from urllib.parse import urljoin, urlparse
from playwright.async_api import async_playwright

PAGES = json.loads(Path("trial/look.json").read_text())
OUT = Path("trial-out"); (OUT / "files").mkdir(parents=True, exist_ok=True)
NEWS = re.compile(r"news-?letter|bulletin|parish-?news|notices|latest|this-?week|missalette|message|december|advent|christmas", re.I)
FILE = re.compile(r"\.(pdf|docx?|jpe?g|png|webp|avif)(\?|$)|/getmedia/|drive\.google|docs\.google|canva|/download|onedrive|dropbox|issuu|flip", re.I)
WEEK = re.compile(r"(?<!\d)(?:18|19|20)(?:th)?[^0-9a-z]{0,3}(?:12|dec)|dec[a-z]*[^0-9a-z]{0,3}(?:18|19|20)(?!\d)|2026/12/|20122026|201226|fourth-?sunday|4th-?sunday|2026-12", re.I)
JS = """() => { const o=[]; const push=(k,u,t)=>{ if(u) o.push([k,String(u).slice(0,400),String(t||'').replace(/\\s+/g,' ').trim().slice(0,90)]) };
 document.querySelectorAll('a[href]').forEach(a=>push('a',a.href,a.innerText||a.title));
 document.querySelectorAll('img').forEach(i=>{ if((i.naturalWidth||0)>=250||/news|bullet|dec/i.test(i.src)) push('img',i.currentSrc||i.src,(i.alt||'')+' '+i.naturalWidth+'x'+i.naturalHeight)});
 document.querySelectorAll('iframe,embed,object').forEach(i=>push('frame',i.src||i.data,i.title));
 return {t:document.title, x:(document.body?document.body.innerText:'').slice(0,6000), o}; }"""


async def look(ctx, url, shot=None):
    page = await ctx.new_page(); seen = []
    page.on("response", lambda r: seen.append(["net", r.url[:400], r.headers.get("content-type", "")[:40]]) if re.search("pdf|msword|officedocument", r.headers.get("content-type", "")) else None)
    try:
        r = await page.goto(url, wait_until="domcontentloaded", timeout=40000)
        await page.wait_for_timeout(4000)
        for _ in range(4):
            await page.mouse.wheel(0, 3000); await page.wait_for_timeout(300)
        d = await page.evaluate(JS); d["status"] = r.status if r else None; d["url"] = page.url; d["o"] += seen
        if shot:
            await page.screenshot(path=str(OUT / "files" / shot), full_page=True, type="jpeg", quality=45, clip=None)
        return d
    except Exception as exc:
        return {"error": str(exc)[:200], "o": seen}
    finally:
        await page.close()


async def one(browser, key, urls, sem):
    async with sem:
        ctx = await browser.new_context(accept_downloads=False, viewport={"width": 1100, "height": 1400}, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        done, n = {}, 0
        for u in urls:
            done[u] = await look(ctx, u, f"{key}-{n}.jpg"); n += 1
        host = {urlparse(u).netloc.replace("www.", "") for u in urls}
        deeper = []
        for d in list(done.values()):
            for k, u, t in d.get("o", []):
                if k == "a" and urlparse(u).netloc.replace("www.", "") in host and NEWS.search(u + " " + t) and not FILE.search(u):
                    deeper.append((0 if WEEK.search(u + " " + t) else 1, u.split("#")[0]))
        for _, u in sorted(dict.fromkeys(deeper))[:6]:
            if u not in done:
                done[u] = await look(ctx, u, f"{key}-{n}.jpg"); n += 1
        for h in list(host)[:2]:
            try:
                r = await ctx.request.get(f"https://{h}/wp-json/wp/v2/media?per_page=40&orderby=date&order=desc&_fields=date,source_url,mime_type", timeout=20000)
                if r.ok:
                    done[f"media {h}"] = {"o": [["media", m["source_url"], m["date"] + " " + m["mime_type"]] for m in await r.json()]}
            except Exception:
                pass
        files = []
        for d in done.values():
            for k, u, t in d.get("o", []):
                if (k in ("net", "media", "frame") or FILE.search(u)) and WEEK.search(u + " " + (t if k == "media" else "")) and re.search(r"\.(pdf|jpe?g|png|webp|docx?)(\?|$)", u, re.I):
                    files.append(u)
        kept = {}
        for m, u in enumerate(list(dict.fromkeys(files))[:14]):
            try:
                r = await ctx.request.get(u, timeout=40000); body = await r.body()
                if r.ok and len(body) < 9_000_000:
                    name = f"{key}-f{m}" + re.search(r"\.(pdf|jpe?g|png|webp|docx?)", u, re.I).group(0).lower()
                    (OUT / "files" / name).write_bytes(body); kept[name] = u
            except Exception as exc:
                kept[f"error {m}"] = f"{u} {str(exc)[:80]}"
        await ctx.close()
        return key, {"pages": done, "files": kept}


async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(); sem = asyncio.Semaphore(4)
        got = dict(await asyncio.gather(*(one(b, k, u, sem) for k, u in PAGES.items())))
        await b.close()
    (OUT / "look.json").write_text(json.dumps(got))
    print({k: (len(v["pages"]), len(v["files"])) for k, v in got.items()})


asyncio.run(run())
