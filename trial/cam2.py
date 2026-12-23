"""TEST COPY ONLY (never merged): Thursday and Friday on two webcam sites, and the date proof of a few parish pages. Reads only, slowly."""
import asyncio, json, re, sys
from pathlib import Path
from playwright.async_api import async_playwright
part = int(sys.argv[1]); OUT = Path("trial-out"); (OUT / "files").mkdir(parents=True, exist_ok=True); JOB = json.loads(Path("trial/cam2.json").read_text())
TABS = """() => { const T=e=>(e?e.textContent||'':'').replace(/\\s+/g,' ').trim(); const o={};
 document.querySelectorAll('.tab-pane,[role=tabpanel]').forEach((e,i)=>{ const t=T(e); if(t) o[(e.id||'pane')+'#'+i]=t.slice(0,3000) });
 const heads=[...document.querySelectorAll('[data-toggle=tab],[data-bs-toggle=tab],[role=tab]')].map(a=>[a.getAttribute('data-target')||a.getAttribute('data-bs-target')||a.getAttribute('href')||a.id,T(a)]);
 return {tabs:o, heads, x:document.body.innerText.slice(0,5000)}; }"""


async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--disable-http2"])
        ctx = await b.new_context(accept_downloads=False, viewport={"width": 1300, "height": 1600}, timezone_id="Europe/Dublin", user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")

        async def light(route):
            await (route.abort() if route.request.resource_type in ("image", "media", "font") else route.continue_())
        res = {}
        if part in (1, 2):
            await ctx.route("**/*", light); sem = asyncio.Semaphore(3)

            async def one(a):
                async with sem:
                    page = await ctx.new_page()
                    try:
                        r = await page.goto(a, wait_until="domcontentloaded", timeout=60000); await page.wait_for_timeout(1500)
                        d = await page.evaluate(TABS); d["status"] = r.status if r else None
                        if part == 2:
                            if not res: (OUT / "files" / "ccl-sample.html").write_text(await page.content())
                            d["days"] = {}
                            for day in ("THU", "FRI"):
                                try:
                                    await page.get_by_text(re.compile(rf"^\\s*{day}\\b", re.I)).first.click(timeout=4000); await page.wait_for_timeout(500)
                                    d["days"][day] = (await page.evaluate("document.body.innerText"))[:4000]
                                except Exception as exc:
                                    d["days"][day] = "ERR " + str(exc)[:120]
                        res[a] = d
                    except Exception as exc:
                        res[a] = {"error": str(exc)[:200]}
                    finally:
                        await page.close(); await asyncio.sleep(0.4)
            todo = JOB["cm"] if part == 1 else JOB["ccl"]
            for i in range(0, len(todo), 30):
                await asyncio.gather(*(one(a) for a in todo[i:i + 30])); (OUT / f"cam2-{part}.json").write_text(json.dumps(res)); print(i, len(res), flush=True)
        else:
            for name, url in JOB["keep"].items():
                try:
                    if name.endswith(".html"):
                        page = await ctx.new_page(); r = await page.goto(url, wait_until="domcontentloaded", timeout=60000); await page.wait_for_timeout(5000)
                        for _ in range(5): await page.mouse.wheel(0, 4000); await page.wait_for_timeout(250)
                        (OUT / "files" / name).write_text(await page.content()); (OUT / "files" / name.replace(".html", ".txt")).write_text(await page.evaluate("document.body.innerText"))
                        await page.screenshot(path=str(OUT / "files" / name.replace(".html", ".jpg")), full_page=True, type="jpeg", quality=45)
                        res[name] = [url, r.status if r else None, page.url, (await r.all_headers()).get("last-modified") if r else None]; await page.close()
                    else:
                        r = await ctx.request.get(url, timeout=60000); body = await r.body()
                        if r.ok and len(body) < 30_000_000: (OUT / "files" / name).write_bytes(body)
                        res[name] = [url, r.status, len(body), r.headers.get("content-type"), r.headers.get("last-modified"), r.headers.get("date")]
                except Exception as exc:
                    res[name] = [url, "error", str(exc)[:160]]
                print(name, res[name], flush=True); await asyncio.sleep(1)
        (OUT / f"cam2-{part}.json").write_text(json.dumps(res)); await b.close()


asyncio.run(run())
