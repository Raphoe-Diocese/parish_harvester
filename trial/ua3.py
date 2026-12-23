"""TEST COPY ONLY: what does a page show to the browser as the instructions open it today (HeadlessChrome), and to one that says who it is?"""
import asyncio, collections, glob, json, os, random, re, time
from urllib.parse import urlparse
from playwright.async_api import async_playwright
NAME = "ParishPress/1.0 (+https://www.parishpress.ie/; newsletters of Irish parishes)"
S = json.load(open("parishes/parish_status.json"))["parishes"]
pages = {}
for f in glob.glob("parishes/recipes/*/*.json"):
    r = json.load(open(f, encoding="utf-8-sig")); u = str(r.get("start_url") or ""); k = f.split("/")[-1][:-5]
    if u.startswith("http") and "facebook" not in u and not re.search(r"\.(pdf|docx?|jpg|png)$|current-newsletter/?(\?|$)", u.lower().split("#")[0]) and S.get(k, {}).get("outcome") != "disabled":
        h = urlparse(u).netloc.removeprefix("www.")
        if "diocese" in h or "drive.google" in h: continue
        if h not in pages or S.get(k, {}).get("outcome") == "ok": pages[h] = u
print("SUM pages", len(pages), flush=True)


async def visit(ctx, u):
    page = await ctx.new_page()
    try:
        r = await page.goto(u, timeout=30000, wait_until="domcontentloaded"); await page.wait_for_timeout(1500)
        links = await page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)"); words = await page.evaluate("document.body ? document.body.innerText.length : 0")
        return (r.status if r else 0, len(set(links)), words)
    except Exception as e: return ("timeout" if "Timeout" in type(e).__name__ + str(e)[:80] else str(e).split("\n")[0][11:50], 0, 0)
    finally: await page.close()


async def main():
    out = {}
    async with async_playwright() as pw:
        args = ["--no-sandbox", "--disable-dev-shm-usage"]
        plain = await pw.chromium.launch(args=args); named = await pw.chromium.launch(args=[*args, f"--user-agent={NAME}"]); v = plain.version.split(".")[0]
        ctxs = {"today": await plain.new_context(ignore_https_errors=True), "name": await named.new_context(ignore_https_errors=True),
                "both": await plain.new_context(ignore_https_errors=True, user_agent=f"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{v}.0.0.0 Safari/537.36 {NAME}")}
        for w, c in ctxs.items():
            p = await c.new_page(); print("SUM says", w, await p.evaluate("navigator.userAgent"), await p.evaluate("JSON.stringify((navigator.userAgentData||{}).brands||null)")); await p.close()
        sem = asyncio.Semaphore(8); t0 = time.time()

        async def one(h, u):
            async with sem:
                if time.time() - t0 > 2700: return
                ways = list(ctxs); random.shuffle(ways); row = {}
                for w in ways: row[w] = await visit(ctxs[w], u); await asyncio.sleep(.4)
                out[h] = row
        await asyncio.gather(*(one(h, u) for h, u in pages.items()), return_exceptions=True)
    for w in ("today", "name", "both"): print("SUM", w, collections.Counter(r[w][0] for r in out.values()).most_common(12))
    for a, b in (("today", "name"), ("today", "both"), ("name", "both")):
        ok = lambda r, w: r[w][0] == 200 and r[w][1] > 3
        print("SUM", b, "opens and", a, "not:", [h for h, r in out.items() if ok(r, b) and not ok(r, a)])
        print("SUM", a, "opens and", b, "not:", [h for h, r in out.items() if ok(r, a) and not ok(r, b)])
        print("SUM fewer links with", b, "than with", a, [(h, r[a][1], r[b][1]) for h, r in out.items() if ok(r, a) and ok(r, b) and r[b][1] < .8 * r[a][1]])
        print("SUM fewer links with", a, "than with", b, [(h, r[a][1], r[b][1]) for h, r in out.items() if ok(r, a) and ok(r, b) and r[a][1] < .8 * r[b][1]])

asyncio.run(main())
