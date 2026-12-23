"""TEST COPY ONLY (never merged): where two dioceses list their parishes now. Reads only."""
import asyncio, json, re, sys
from pathlib import Path
from playwright.async_api import async_playwright
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True)
URLS = ["https://ardaghdiocese.org/parishes/", "https://ardaghdiocese.org/parish-details/?parishID=4", "https://www.downandconnor.org/", "https://www.downandconnor.org/parishes-ministries/",
        "https://www.downandconnor.org/parishes-ministries/parish-details/?parishID=22", "https://www.kilmorediocese.ie/the-parishes/", "https://www.kilmorediocese.ie/kilmore-parish-websites/"]
JS = """() => ({text: document.body.innerText, a: [...document.querySelectorAll('a[href]')].map(a => [a.href, (a.innerText || a.title || '').trim().slice(0, 80)]),
 f: [...document.querySelectorAll('iframe')].map(i => [i.src, i.offsetWidth, i.offsetHeight]), h: document.body.scrollHeight})"""


async def main():
    if sys.argv[1] != "1": return
    async with async_playwright() as p:
        b = await p.chromium.launch(); res = {}
        for u in URLS:
            g = await b.new_page()
            try:
                await g.goto(u, wait_until="domcontentloaded", timeout=40000); await g.wait_for_timeout(9000)
                d = await g.evaluate(JS); d["url"] = g.url; d["text"] = re.sub(r"\s+", " ", d["text"])[:4000]; res[u] = d
            except Exception as e: res[u] = {"error": str(e)[:200]}
            await g.close()
        await b.close()
    (OUT / "shown.json").write_text(json.dumps(res, ensure_ascii=False)); print(len(res))
asyncio.run(main())
