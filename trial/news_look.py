"""TEST COPY ONLY (never merged): local papers and radio stations that print one list of Christmas Masses for a whole area. Reads only, a few pages each."""
import asyncio, json, re, sys
from pathlib import Path
from urllib.parse import urlparse, urljoin
from playwright.async_api import async_playwright
part, parts = int(sys.argv[1]), int(sys.argv[2]); OUT = Path("trial-out"); (OUT / "files").mkdir(parents=True, exist_ok=True)
JOB = json.loads(Path("trial/news.json").read_text()); SITES = JOB["sites"][part - 1::parts]; PAGES = JOB["pages"] if part == 1 else {}
HIT = re.compile(r"(?:christmas|nollag)[^|]{0,60}(?:mass|service|ceremon|liturg|church)|mass(?:es)?\s+times|(?:mass|church)[^|]{0,40}christmas", re.I)


async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--disable-http2"]); res = {}
        ctx = await b.new_context(accept_downloads=False, viewport={"width": 1300, "height": 1600}, timezone_id="Europe/Dublin", user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")

        async def light(route):
            await (route.abort() if route.request.resource_type in ("image", "media", "font") else route.continue_())
        await ctx.route("**/*", light); sem = asyncio.Semaphore(4)

        async def read(url, name):
            page = await ctx.new_page()
            try:
                r = await page.goto(url, wait_until="domcontentloaded", timeout=45000); await page.wait_for_timeout(2500)
                t = await page.evaluate("document.body.innerText"); links = await page.evaluate("() => [...document.querySelectorAll('a[href]')].map(a => [a.href, (a.innerText||a.title||'').replace(/\\s+/g,' ').trim().slice(0,160)])")
                (OUT / "files" / (name + ".txt")).write_text(f"{page.url}\n{r.status if r else ''}\n{t[:60000]}")
                return {"url": page.url, "status": r.status if r else None, "len": len(t), "links": links}
            except Exception as exc:
                return {"url": url, "error": str(exc)[:120], "links": []}
            finally:
                await page.close()

        async def site(base):
            async with sem:
                host = urlparse(base).netloc.replace("www.", ""); got = {"wp": [], "found": []}
                for q in ("christmas+mass+times", "mass+times"):
                    try:
                        r = await ctx.request.get(f"{base}/wp-json/wp/v2/posts?search={q}&after=2026-12-05T00:00:00&per_page=10&_fields=date,link,title", timeout=20000)
                        if r.ok:
                            for x in await r.json(): got["wp"].append([x["date"][:10], x["link"], re.sub("<[^>]+>", "", x["title"]["rendered"])[:140]])
                        else: got["wpstatus"] = r.status
                    except Exception as exc: got["wperr"] = str(exc)[:80]
                    if got["wp"]: break
                if not got["wp"]:
                    s = await read(f"{base}/?s=christmas+mass+times", host + "-search"); got["search"] = {k: v for k, v in s.items() if k != "links"}
                    got["found"] = [l for l in s["links"] if HIT.search(l[1]) and "?s=" not in l[0]][:12]
                todo = [w[1] for w in got["wp"] if HIT.search(w[2])][:4] or [l[0] for l in got["found"] if re.search(r"2026", l[0] + l[1])][:3]
                got["read"] = []
                for n, u in enumerate(dict.fromkeys(todo)):
                    d = await read(u, f"{host}-{n}"); d.pop("links"); got["read"].append(d)
                res[host] = got; (OUT / f"news-{part}.json").write_text(json.dumps(res)); print(host, len(got["wp"]), len(got["found"]), len(got["read"]), flush=True)
        await asyncio.gather(*(site(s) for s in SITES))
        for name, url in PAGES.items():
            d = await read(url, name); d["links"] = [l for l in d["links"] if HIT.search(l[1])][:20]; res[name] = d
        (OUT / f"news-{part}.json").write_text(json.dumps(res)); await b.close()


asyncio.run(run())
