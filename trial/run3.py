"""TEST COPY ONLY (never merged): one webcam site's whole timetable day by day, a few files, and older copies of pages to prove their year. Reads only."""
import asyncio, json, re
from pathlib import Path
from playwright.async_api import async_playwright
OUT = Path("trial-out"); (OUT / "files").mkdir(parents=True, exist_ok=True); JOB = json.loads(Path("trial/run3.json").read_text())


async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--disable-http2"]); res = {}
        ctx = await b.new_context(accept_downloads=False, viewport={"width": 1300, "height": 1600}, timezone_id="Europe/Dublin", user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        page = await ctx.new_page(); await page.goto("https://churchcamlive.ie/schedules", wait_until="domcontentloaded", timeout=60000); await page.wait_for_timeout(5000)
        tabs = page.locator("button.ccl-tt__daytab"); n = await tabs.count(); res["ccl"] = {}
        for i in range(n):
            name = (await tabs.nth(i).inner_text()).replace("\n", " "); await tabs.nth(i).click(); await page.wait_for_timeout(900)
            rows = await page.evaluate("() => [...document.querySelectorAll('tr')].map(r => [...r.querySelectorAll('td')].map(t => t.innerText.trim()).concat([...r.querySelectorAll('a')].map(a => a.href)))")
            res["ccl"][name] = {"rows": rows, "text": (await page.evaluate("document.body.innerText"))[:20000]}
        await page.close(); print("ccl", {k: len(v["rows"]) for k, v in res["ccl"].items()}, flush=True)
        for name, url in JOB["keep"].items():
            try:
                if name.endswith(".html"):
                    page = await ctx.new_page(); r = await page.goto(url, wait_until="domcontentloaded", timeout=70000); await page.wait_for_timeout(5000)
                    (OUT / "files" / name.replace(".html", ".txt")).write_text(await page.evaluate("document.body.innerText")); res[name] = [url, r.status if r else None, page.url]; await page.close()
                else:
                    r = await ctx.request.get(url, timeout=60000); body = await r.body()
                    if r.ok: (OUT / "files" / name).write_bytes(body)
                    res[name] = [url, r.status, len(body), r.headers.get("last-modified")]
            except Exception as exc:
                res[name] = [url, "error", str(exc)[:160]]
            print(name, res[name], flush=True); await asyncio.sleep(1.5)
        (OUT / "run3.json").write_text(json.dumps(res)); await b.close()


asyncio.run(run())
