"""TEST COPY ONLY (never merged): what a reader sees on two dioceses' parish pages, whose words are put in by a script. Reads only."""
import asyncio, json, re, sys
from pathlib import Path
from playwright.async_api import async_playwright
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True)
URLS = ["https://ardaghdiocese.org/parish-details/?page=ddb_parish_details&parishID=4", "https://ardaghdiocese.org/parish-details/?page=ddb_parish_details&parishID=8",
        "https://www.downandconnor.org/parish-details/?page=ddb_parish_details&parishID=22", "https://www.downandconnor.org/parish-details/?page=ddb_parish_details&parishID=54",
        "https://www.armagharchdiocese.org/parishes/parish-details/?page=ddb_parish_details&parishID=26", "https://ardaghdiocese.org/parishes/", "https://www.downandconnor.org/parishes-ministries/"]


async def main():
    if sys.argv[1] != "1": return
    async with async_playwright() as p:
        b = await p.chromium.launch(); res = {}
        for u in URLS:
            g = await b.new_page()
            try:
                await g.goto(u, wait_until="domcontentloaded", timeout=40000); await g.wait_for_timeout(8000)
                res[u] = {"url": g.url, "text": re.sub(r"\s+", " ", await g.evaluate("document.body.innerText"))[:3000]}
            except Exception as e: res[u] = {"error": str(e)[:200]}
            await g.close()
        await b.close()
    (OUT / "shown.json").write_text(json.dumps(res, ensure_ascii=False)); print(len(res))
asyncio.run(main())
