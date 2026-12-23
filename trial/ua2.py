"""TEST COPY ONLY: the same question for the browser. One page of every parish website that the harvest opens, asked as now (Chrome on Windows, robot signs hidden) and honestly."""
import asyncio, collections, glob, json, os, random, sys, time, urllib.request, urllib.error
from urllib.parse import urlparse, quote
sys.path.insert(0, os.getcwd())
from playwright.async_api import async_playwright
from harvester.browser_launch import launch_harvester_browser, new_harvester_context
NAME = "ParishPress/1.0 (+https://www.parishpress.ie/; newsletters of Irish parishes)"
S = json.load(open("parishes/parish_status.json"))["parishes"]
pages = {}
for f in glob.glob("parishes/recipes/*/*.json"):
    r = json.load(open(f, encoding="utf-8-sig")); u = str(r.get("start_url") or ""); k = f.split("/")[-1][:-5]
    if u.startswith("http") and "facebook" not in u and not u.lower().split("?")[0].endswith((".pdf", ".docx", ".jpg", ".png")) and S.get(k, {}).get("outcome") != "disabled":
        h = urlparse(u).netloc.removeprefix("www.")
        if "diocese" in h or "drive.google" in h: continue
        if h not in pages or S.get(k, {}).get("outcome") == "ok": pages[h] = u
print("SUM pages", len(pages))
DOOR = ("captcha", "just a moment", "verify you are human", "access denied", "forbidden", "attention required", "security check")


def plain(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(quote(u, safe=":/?&=#%+~,;@!$'()*[]"), headers={"User-Agent": NAME}), timeout=25) as r:
            b = r.read(400_000).decode("utf-8", "ignore").lower(); return f"{r.status} door" if len(b) < 60000 and any(w in b[:8000] for w in DOOR) else f"{r.status}"
    except urllib.error.HTTPError as e: return str(e.code)
    except Exception as e: return type(e).__name__


async def visit(ctx, u):
    page = await ctx.new_page()
    try:
        r = await page.goto(u, timeout=35000, wait_until="domcontentloaded"); await page.wait_for_timeout(700)
        t = (await page.content()).lower(); s = r.status if r else 0
        return f"{s} door" if s == 200 and len(t) < 60000 and any(w in t[:8000] for w in DOOR) else str(s)
    except Exception as e: return "timeout" if "Timeout" in type(e).__name__ + str(e)[:80] else str(e).split("\n")[0][11:60]
    finally: await page.close()


async def main():
    out = {}
    async with async_playwright() as pw:
        now = await launch_harvester_browser(pw, headless=True); open_ = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ver = open_.version.split(".")[0]
        ctxs = {"now": await new_harvester_context(now), "both": await open_.new_context(user_agent=f"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{ver}.0.0.0 Safari/537.36 {NAME}", ignore_https_errors=True, locale="en-IE"),
                "name": await open_.new_context(user_agent=NAME, ignore_https_errors=True, locale="en-IE")}
        sem = asyncio.Semaphore(6)

        async def one(h, u):
            async with sem:
                ways = list(ctxs); random.shuffle(ways); row = {"plain": await asyncio.to_thread(plain, u)}
                for w in ways: row[w] = await visit(ctxs[w], u); await asyncio.sleep(.5)
                out[h] = row
        await asyncio.wait_for(asyncio.gather(*(one(h, u) for h, u in pages.items()), return_exceptions=True), 3000)
    for w in ("plain", "now", "both", "name"): print("SUM", w, collections.Counter(r[w] for r in out.values()).most_common(14))
    for h, r in out.items():
        if len(set(r.values())) > 1: print("DIFF", h, r, pages[h][:80])

asyncio.run(main())
