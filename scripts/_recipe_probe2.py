"""Temporary proof-pack probe (branch claude/recipe-probe only, never merged)."""
import asyncio, io, json, sys, tempfile, urllib.request
from datetime import date
from pathlib import Path
sys.path.insert(0, ".")
from harvester import replay

GOOD = {
    "ballyhale": "https://ballyhaleparish.ie/wp-content/uploads/2026/12/Ballyhale-Parish-Newsletter-3rd-Sunday-of-Advent-2026.pdf",
    "thomastown": "https://thomastownparish.ie/wp-content/uploads/2026/12/Newsletter-2026-12-13.pdf",
    "mooncoin": "https://www.mooncoinparish.ie/grapevine/Grapevine%20December%2013th%202026.pdf",
}
BAD = {
    "ballyhale": "https://ballyhaleparish.ie/wp-content/uploads/2025/01/Ballyhale-Parish-Newsletter-Second-Sunday-of-Christmas-2025.pdf",
    "thomastown": "https://thomastownparish.ie/wp-content/uploads/2026/03/Newsletter-St.-Patricks-Day.pdf",
    "mooncoin": "https://www.mooncoinparish.ie/cms-images/doc01097620250227122229.pdf",
}

def pdf_info(body):
    try:
        import fitz
        d = fitz.open(stream=body, filetype="pdf")
        return d.page_count, (d[0].get_text() or "")[:260].replace("\n", " | ")
    except Exception:
        from pypdf import PdfReader
        r = PdfReader(io.BytesIO(body))
        return len(r.pages), (r.pages[0].extract_text() or "")[:260].replace("\n", " | ")

async def main():
    for k in GOOD:
        recipe_path = Path(f"parishes/recipes/ossory/{k}.json")
        rec = json.loads(recipe_path.read_text())
        print(f"\n===== {k} source page {rec['start_url']} patterns={rec['href_patterns']}", flush=True)
        for label, prev in (("prev=13/12 file (as in production)", GOOD[k]), ("prev=wrong pick", BAD[k]), ("prev=none", "")):
            for target in (date(2026, 12, 13), date(2026, 12, 20)):
                replay.previous_harvest_url = lambda stem, p=prev: p
                with tempfile.TemporaryDirectory() as td:
                    dest = Path(td) / f"{k}.pdf"
                    try:
                        path, method, url = await replay.replay_recipe(recipe_path, dest, None, target_date=target)
                    except Exception as e:
                        print(f"RESULT {k} target={target} {label}: EXC {e!r}"[:400], flush=True); continue
                    body = Path(path).read_bytes()
                    pages, text = pdf_info(body)
                    status = ctype = size = "?"
                    try:
                        req = urllib.request.Request(replay.quote_http_url(url), headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(req, timeout=40) as r:
                            data = r.read(); status, ctype, size = r.status, r.headers.get("content-type"), len(data)
                    except Exception as e:
                        status = repr(e)[:80]
                    print(f"RESULT {k} target={target} {label}: url={url} method={method} http={status} ctype={ctype} size={size} magic={body[:5]!r} pages={pages} saved_bytes={len(body)}\n   page1: {text}", flush=True)

asyncio.run(main())
