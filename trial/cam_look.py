"""TEST COPY ONLY (never merged): the timetables the church webcam sites print for this week. Reads only, slowly."""
import asyncio, json, re, sys
from pathlib import Path
from playwright.async_api import async_playwright
part = int(sys.argv[1]); OUT = Path("trial-out"); (OUT / "files").mkdir(parents=True, exist_ok=True)
SITES = {
    1: [("mcn", ["https://mcn.live/Churches", "https://mcn.live/Cathedrals", "https://mcn.live/Schedules", "https://mcn.live/Cameras?Country=Republic-Of%20Ireland", "https://mcn.live/Cameras?Country=Northern-Ireland"], r"^https://(?:www\.)?mcn\.live/Cameras?/(?!Player)[^/?#]+$")],
    2: [("cstv", ["https://www.churchservices.tv/churches/", "https://www.churchservices.tv/timetable/"], r"^https://www\.churchservices\.tv/(?!churches|timetable|whats-on|about|contact|faqs|privacy|cookie|wp-|terms)[^/?#]+/?$")],
    3: [("cmtv", ["https://www.churchmedia.tv/schedule", "https://www.churchmedia.tv/"], r"^https://(?:www\.)?churchmedia\.tv/(?!home|schedule|whats-on|contact|privacy|terms|login|#)[^/?#]+$"),
        ("ctv", ["https://www.churchtv.ie/live", "https://www.churchtv.ie/"], r"^https://www\.churchtv\.ie/(?!about|contact|shop|our-system|wp-|live/?$|privacy|cart|my-account)[^?#]+$"),
        ("ccl", ["https://churchcamlive.ie/schedules", "https://churchcamlive.ie/live-streams/"], r"^https://churchcamlive\.ie/(?!about|contact|recordings|live-streams/?$|schedules|login|privacy|terms)[^?#]+$")]}
JS = """() => { const T=e=>(e?e.innerText||e.textContent||'':'').replace(/\\s+/g,' ').trim();
 const days=[]; document.querySelectorAll('.performance-overview-carousel .item').forEach(d=>{ const s=[...d.querySelectorAll('span')].map(T).find(x=>/\\d{1,2}-[A-Z][a-z]{2}-\\d{4}/.test(x)); const rows=[...d.querySelectorAll('tbody tr')].map(r=>[...r.querySelectorAll('td')].map(T)); if(s) days.push([s,rows]) });
 const full=[...document.querySelectorAll('[data-fullsrc]')].map(e=>[e.dataset.fullsrc, T((e.closest('.row')||e.parentElement)), ]);
 const links=[...new Set([...document.querySelectorAll('a[href]')].map(a=>a.href.split('#')[0]))];
 const opts=[...document.querySelectorAll('option')].map(o=>[o.value,T(o)]);
 const names=[...document.querySelectorAll('a[href]')].map(a=>[a.href.split('#')[0],T(a).slice(0,140)]).filter(x=>x[1]);
 return {t:document.title, x:(document.body?document.body.innerText:''), days, full, links, opts, names}; }"""


async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--disable-http2"])
        ctx = await b.new_context(accept_downloads=False, viewport={"width": 1300, "height": 1600}, timezone_id="Europe/Dublin", user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")

        async def light(route):
            await (route.abort() if route.request.resource_type in ("image", "media", "font") else route.continue_())
        await ctx.route("**/*", light)
        res = {}

        async def look(url, wait=1500, scroll=0):
            page = await ctx.new_page()
            try:
                r = await page.goto(url, wait_until="domcontentloaded", timeout=70000); await page.wait_for_timeout(wait)
                for _ in range(scroll):
                    await page.mouse.wheel(0, 6000); await page.wait_for_timeout(250)
                d = await page.evaluate(JS); d["status"] = r.status if r else None; d["url"] = page.url; d["html"] = await page.content(); return d
            except Exception as exc:
                return {"error": str(exc)[:200], "url": url}
            finally:
                await page.close()
        for name, index, pat in SITES[part]:
            found, heads = {}, {}
            for n, u in enumerate(index):
                d = await look(u, 6000, 25); html = d.pop("html", "")
                (OUT / "files" / f"{name}-index{n}.html").write_text(html); (OUT / "files" / f"{name}-index{n}.txt").write_text(d.get("x", ""))
                heads[u] = {k: v for k, v in d.items() if k in ("status", "error", "opts", "full", "url")}
                for a, t in d.get("names", []):
                    if re.search(pat, a): found.setdefault(a, t)
                for a in d.get("links", []):
                    if re.search(pat, a): found.setdefault(a, "")
                print(name, u, d.get("status"), d.get("error"), len(found), flush=True)
            sem = asyncio.Semaphore(3); got = {}

            async def one(a, t):
                async with sem:
                    d = await look(a, 1200); d.pop("html", ""); await asyncio.sleep(0.4)
                    got[a] = {"name": t, "status": d.get("status"), "error": d.get("error"), "title": d.get("t"), "text": d.get("x", "")[:3500], "days": d.get("days"), "full": d.get("full")}
            todo = list(found.items())[:900]
            for i in range(0, len(todo), 60):
                await asyncio.gather(*(one(a, t) for a, t in todo[i:i + 60]))
                res[name] = {"index": heads, "churches": got}; (OUT / f"cam-{part}.json").write_text(json.dumps(res)); print(name, i, len(got), flush=True)
            res[name] = {"index": heads, "churches": got}
        (OUT / f"cam-{part}.json").write_text(json.dumps(res)); await b.close()


asyncio.run(run())
