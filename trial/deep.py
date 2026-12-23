"""TEST COPY ONLY (never merged): keep a few named pages and files whole, and list what each diocese's site posted this month. Reads only."""
import asyncio, json, re
from pathlib import Path
from playwright.async_api import async_playwright
JOB = json.loads(Path("trial/deep.json").read_text()); OUT = Path("trial-out"); (OUT / "files").mkdir(parents=True, exist_ok=True)


async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--disable-http2']); log = {}
        ctx = await b.new_context(accept_downloads=False, viewport={"width": 1200, "height": 1500}, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        sem = asyncio.Semaphore(2)

        async def keep(name, url):
            async with sem:
                try:
                    if name.endswith(".html"):
                        page = await ctx.new_page()
                        r = await page.goto(url, wait_until="domcontentloaded", timeout=45000); await page.wait_for_timeout(5000)
                        for _ in range(6): await page.mouse.wheel(0, 4000); await page.wait_for_timeout(250)
                        (OUT / "files" / name).write_text(await page.content()); (OUT / "files" / name.replace(".html", ".txt")).write_text(await page.evaluate("document.body.innerText"))
                        await page.screenshot(path=str(OUT / "files" / name.replace(".html", ".jpg")), full_page=True, type="jpeg", quality=40)
                        log[name] = [url, r.status if r else None, page.url]; await page.close()
                    else:
                        r = await ctx.request.get(url, timeout=60000); body = await r.body()
                        if r.ok and len(body) < 30_000_000: (OUT / "files" / name).write_bytes(body)
                        log[name] = [url, r.status, len(body), r.headers.get("content-type")]
                except Exception as exc:
                    log[name] = [url, "error", str(exc)[:160]]
        await asyncio.gather(*(keep(n, u) for n, u in JOB["keep"].items()))

        async def month(key, base):
            async with sem:
                got = {}
                for what in ("posts", "pages", "media"):
                    try:
                        r = await ctx.request.get(f"{base}wp-json/wp/v2/{what}?after=2026-12-01T00:00:00&per_page=100&_fields=date,link,title,source_url", timeout=30000)
                        got[what] = [[x.get("date", "")[:10], x.get("source_url") or x.get("link"), re.sub("<[^>]+>", "", (x.get("title") or {}).get("rendered", ""))[:120]] for x in await r.json()] if r.ok else r.status
                    except Exception as exc:
                        got[what] = str(exc)[:80]
                log["month " + key] = got
        await asyncio.gather(*(month(k, u) for k, u in JOB["month"].items()))
        await b.close()
    (OUT / "deep.json").write_text(json.dumps(log)); print({k: (v if isinstance(v, list) else {a: len(b) if isinstance(b, list) else b for a, b in v.items()}) for k, v in log.items()})


asyncio.run(run())
