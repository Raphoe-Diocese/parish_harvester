#!/usr/bin/env python3
"""Check on the live site that PDFs load from the Cloudflare files site (GAMEPLAN C2).

Read-only. Prints a short report: headers of one PDF on the files site
(CORS, Range), whether live pages link there, and whether the in-page viewer
draws pages in a real browser. Screenshots go to ``live-check/``.

    python scripts/live_pdf_check.py https://www.parishpress.ie /dioceses/raphoe/ /parishes/raphoe/ardara.html
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen


def head(url: str, extra: dict | None = None) -> tuple[int, dict]:
    req = Request(url, method="GET", headers={"User-Agent": "ParishPress-LiveCheck/1.0", **(extra or {})})
    with urlopen(req, timeout=30) as resp:
        resp.read(64)
        return resp.status, {k.lower(): v for k, v in resp.headers.items()}


def main(argv: list[str]) -> int:
    site, pages = argv[0].rstrip("/"), argv[1:]
    out = Path("live-check")
    out.mkdir(exist_ok=True)
    problems = 0
    pdf_urls: list[str] = []
    for page in pages:
        html = urlopen(Request(site + page, headers={"User-Agent": "ParishPress-LiveCheck/1.0"}), timeout=30).read().decode("utf-8", "replace")
        links = sorted(set(re.findall(r'(?:href|src|data-pdf-src)="([^"]+?\.pdf)[^"]*"', html)))
        cf = [u for u in links if "pages.dev" in u or "files.parishpress.ie" in u]
        print(f"{page}: {len(links)} PDF links, {len(cf)} on the files site {cf[:2]}")
        pdf_urls += cf[:1]
    for url in pdf_urls:
        status, h = head(url, {"Origin": site, "Range": "bytes=0-1023"})
        print(f"{url}: HTTP {status}, type {h.get('content-type')}, "
              f"CORS {h.get('access-control-allow-origin')}, range {h.get('content-range')}")
        if status != 206 or h.get("access-control-allow-origin") != "*":
            problems += 1
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for i, page_path in enumerate(pages):
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors: list[str] = []
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pdf_requests: list[str] = []
            page.on("response", lambda r: pdf_requests.append(f"{r.status} {r.url}") if ".pdf" in r.url else None)
            page.goto(site + page_path, wait_until="networkidle", timeout=90000)
            page.wait_for_timeout(8000)
            canvases = page.locator(".pdf-inpage-pages canvas, .pdf-inpage-page-slot canvas").count()
            status_text = " ".join(page.locator(".pdf-inpage-status").all_inner_texts())[:160]
            page.screenshot(path=str(out / f"page{i}.png"))
            print(f"browser {page_path}: {canvases} pages drawn; PDF requests {pdf_requests[:3]}; "
                  f"status '{status_text}'; console errors {errors[:3]}")
            if canvases == 0:
                problems += 1
        browser.close()
    print("RESULT:", "OK" if not problems else f"{problems} problem(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
