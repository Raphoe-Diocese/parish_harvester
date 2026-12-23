"""TEST COPY ONLY (never merged): where two dioceses list their parishes now. Reads only."""
import asyncio, json, re, sys
from pathlib import Path
from playwright.async_api import async_playwright
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True)
URLS = ["https://www.nativityparish.com/", "https://www.nativityparish.com/news", "http://www.glanmireparish.ie/", "https://camusparish.com", "https://www.desertmartinparish.com",
        "http://www.parishofsionmills.com", "http://www.strabaneparish.com/", "https://corkandross.org/parishes/", "https://www.mscmissions.ie/contact-us/",
        "https://www.kandle.ie/parish/naas/", "https://www.kandle.ie/parish/sallins/", "https://www.kandle.ie/parish/kill/", "https://www.killaloediocese.ie/parish/carrigaholt/",
        "https://www.killaloediocese.ie/parish/silvermines/", "https://www.killaloediocese.ie/parish/toomevara/", "https://www.killaloediocese.ie/parish/broadford/",
        "https://www.killaloediocese.ie/parish/cloughjordan/", "https://www.killaloediocese.ie/parish/tulla/", "https://www.killaloediocese.ie/parish/kinnitty/"]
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
                d = await g.evaluate(JS); d["url"] = g.url; d["text"] = re.sub(r"\s+", " ", d["text"])[:9000]; res[u] = d
            except Exception as e: res[u] = {"error": str(e)[:200]}
            await g.close()
        await b.close()
    (OUT / "shown.json").write_text(json.dumps(res, ensure_ascii=False)); print(len(res))
asyncio.run(main())
