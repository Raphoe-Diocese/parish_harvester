import asyncio, sys, time, tempfile, traceback
from datetime import date
from pathlib import Path
sys.path.insert(0, ".")
from harvester import replay
GOOD = "https://www.mooncoinparish.ie/grapevine/Grapevine%20December%2013th%202026.pdf"
async def main():
    for prev in (GOOD, ""):
        replay.previous_harvest_url = lambda stem, p=prev: p
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "mooncoin.pdf"
            t = time.time()
            try:
                r = await asyncio.wait_for(replay._try_http_scrape_newest_pdf("https://www.mooncoinparish.ie/", dest, href_patterns=["grapevine"], target_date=date(2026, 12, 13)), 120)
                print("DIRECT prev=", bool(prev), r, dest.exists() and dest.stat().st_size, round(time.time()-t, 1), flush=True)
            except BaseException:
                print("DIRECT EXC", traceback.format_exc()[-800:], flush=True)
    # then the full replay with a hard cap
    replay.previous_harvest_url = lambda stem: GOOD
    with tempfile.TemporaryDirectory() as td:
        t = time.time()
        try:
            r = await asyncio.wait_for(replay.replay_recipe(Path("parishes/recipes/ossory/mooncoin.json"), Path(td)/"mooncoin.pdf", None, target_date=date(2026, 12, 13)), 150)
            print("REPLAY", r, round(time.time()-t, 1), flush=True)
        except BaseException:
            print("REPLAY EXC", traceback.format_exc()[-1500:], round(time.time()-t, 1), flush=True)
asyncio.run(main())
