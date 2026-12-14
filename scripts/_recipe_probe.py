import asyncio, json, re, subprocess, sys, tempfile, io
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0, ".")
from harvester import replay, bulletin_freshness as bf

KEYS = ["ballyhale", "thomastown", "mooncoin"]
OLDREV = "d68f35b"

def load_old(k):
    return json.loads(subprocess.check_output(["git", "show", f"{OLDREV}:parishes/recipes/ossory/{k}.json"]))

def load_new(k):
    return json.loads(Path(f"parishes/recipes/ossory/{k}.json").read_text())

def pdf_info(body):
    out = {}
    try:
        import fitz
        d = fitz.open(stream=body, filetype="pdf")
        out["pages"] = d.page_count
        out["text"] = (d[0].get_text() or "")[:300].replace("\n", " | ")
    except Exception as e:
        try:
            from pypdf import PdfReader
            r = PdfReader(io.BytesIO(body))
            out["pages"] = len(r.pages)
            out["text"] = (r.pages[0].extract_text() or "")[:300].replace("\n", " | ")
        except Exception as e2:
            out["err"] = f"{e!r} {e2!r}"
    return out

async def select(recipe, target, prev):
    orig = replay.previous_harvest_url
    replay.previous_harvest_url = lambda stem: prev
    try:
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / f"{recipe['parish_key']}.pdf"
            pats = [str(p).strip().lower() for p in recipe.get("href_patterns", []) if str(p).strip()]
            found = await replay._try_http_scrape_newest_pdf(recipe["start_url"], dest, href_patterns=pats, target_date=target)
            if not found:
                return None
            return found, dest.stat().st_size, pdf_info(dest.read_bytes()), (str(bf.pdf_body_heading_verdict(dest, target, found[0])))
    finally:
        replay.previous_harvest_url = orig

async def main():
    for k in KEYS:
        old, new = load_old(k), load_new(k)
        print(f"\n===== {k} =====", flush=True)
        res = replay._fetch_bytes_with_retries(old["start_url"], max_attempts=3, per_attempt_timeout_s=30, total_budget_s=90)
        if not res:
            print("LISTING FETCH FAILED"); continue
        body, hdr = res
        html = body.decode("utf-8", "ignore")
        print("listing", len(body), hdr.get("content-type"))
        seen = set()
        for href, inner in replay._A_HREF_WITH_TEXT_RE.findall(html):
            h = replay.unescape(href)
            if re.search(r"\.pdf|newsletter|grapevine|bulletin|/download", h, re.I) and h not in seen:
                seen.add(h)
                print("LINK", replay.urljoin(old["start_url"], h), "|", replay._anchor_inner_text(inner)[:80])
        for label, rec in (("OLD", old), ("NEW", new)):
            pats = rec.get("href_patterns")
            pairs = replay._extract_matching_href_texts(html, old["start_url"], [str(p).lower() for p in pats])
            print(f"{label} matched {len(pairs)} links; patterns={pats}")
            for t in (date(2026, 12, 13), date(2026, 12, 20)):
                for prevlabel, prev in (("noprev", ""), ("prev=wrongpick", {"ballyhale": "https://ballyhaleparish.ie/wp-content/uploads/2025/01/Ballyhale-Parish-Newsletter-Second-Sunday-of-Christmas-2025.pdf", "thomastown": "https://thomastownparish.ie/wp-content/uploads/2026/03/Newsletter-St.-Patricks-Day.pdf", "mooncoin": "https://www.mooncoinparish.ie/cms-images/doc01097620250227122229.pdf"}[k])):
                    try:
                        r = await select(rec, t, prev)
                    except Exception as e:
                        r = f"EXC {e!r}"
                    print(f"{label} target={t} {prevlabel} ->", r, flush=True)

asyncio.run(main())
