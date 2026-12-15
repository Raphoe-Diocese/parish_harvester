import asyncio, io, sys, time, tempfile, traceback, urllib.request
from datetime import date
from pathlib import Path
sys.path.insert(0, ".")
from harvester import replay
orig = replay._fetch_bytes_with_retries
def traced(url, **kw):
    t = time.time(); r = orig(url, **kw)
    print("FETCH", url, None if not r else (len(r[0]), r[1].get("content-type")), round(time.time()-t, 1), flush=True)
    return r
replay._fetch_bytes_with_retries = traced
GOOD = "https://www.mooncoinparish.ie/grapevine/Grapevine%20December%2013th%202026.pdf"
BAD = "https://www.mooncoinparish.ie/cms-images/doc01097620250227122229.pdf"
def pdf_info(body):
    try:
        import fitz
        d = fitz.open(stream=body, filetype="pdf")
        return d.page_count, (d[0].get_text() or "")[:300].replace("\n", " | ")
    except Exception:
        from pypdf import PdfReader
        r = PdfReader(io.BytesIO(body))
        return len(r.pages), (r.pages[0].extract_text() or "")[:300].replace("\n", " | ")
async def main():
    for label, prev in (("prev=13/12 file", GOOD), ("prev=wrong pick", BAD), ("prev=none", "")):
        for target in (date(2026, 12, 13), date(2026, 12, 20)):
            replay.previous_harvest_url = lambda stem, p=prev: p
            with tempfile.TemporaryDirectory() as td:
                t = time.time()
                try:
                    path, method, url = await asyncio.wait_for(replay.replay_recipe(Path("parishes/recipes/ossory/mooncoin.json"), Path(td) / "mooncoin.pdf", None, target_date=target), 100)
                except BaseException as e:
                    print(f"RESULT mooncoin target={target} {label}: EXC {e!r}"[:300], round(time.time()-t, 1), flush=True); continue
                body = Path(path).read_bytes(); pages, text = pdf_info(body)
                with urllib.request.urlopen(urllib.request.Request(replay.quote_http_url(url), headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r:
                    data = r.read(); st, ct = r.status, r.headers.get("content-type")
                print(f"RESULT mooncoin target={target} {label}: url={url} method={method} http={st} ctype={ct} size={len(data)} magic={body[:5]!r} pages={pages} saved={len(body)} secs={round(time.time()-t,1)}\n   page1: {text}", flush=True)
asyncio.run(main())
