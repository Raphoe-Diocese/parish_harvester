import asyncio, sys, time, tempfile, traceback
from datetime import date
from pathlib import Path
sys.path.insert(0, ".")
from harvester import replay
orig = replay._fetch_bytes_with_retries
def traced(url, **kw):
    t = time.time(); r = orig(url, **kw)
    print("FETCH", url, kw.get("total_budget_s"), None if not r else (len(r[0]), r[1].get("content-type")), round(time.time()-t, 1), flush=True)
    return r
replay._fetch_bytes_with_retries = traced
async def main():
    replay.previous_harvest_url = lambda stem: ""
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td) / "mooncoin.pdf"
        t = time.time()
        r = await asyncio.wait_for(replay._try_http_scrape_newest_pdf("https://www.mooncoinparish.ie/", dest, href_patterns=["grapevine"], target_date=date(2026, 12, 13)), 120)
        print("DIRECT", r, round(time.time()-t, 1), flush=True)
asyncio.run(main())
