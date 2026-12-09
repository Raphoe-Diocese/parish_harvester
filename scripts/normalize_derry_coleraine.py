"""Correct a proved parish identity in staged Pages HTML before the next OCR run.

This never rewrites source PDFs, maps, receipts, quote text, or any heading for
the separate parish of Claudy. Keep existing anchor IDs for links already sent.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

OLD = "DMA Parish (Claudy area)"
NEW = "Coleraine (Dunboe, Macosquin, Aghadowey)"
ISSUE = "2026-12-06"
ORIGINAL = "https://dmaparish.com/pdf/061226.pdf"
CANONICAL = "parishes/derry/dmaparish.html"
DIOCESE = "dioceses/derry/index.html"
KNOWN_PAGES = (
    DIOCESE,
    CANONICAL,
    "parishes/derry/dmaparish-ocr.html",
    "parishes/derry/dmaparish-pdf.html",
    f"bulletins/derry-{ISSUE}.html",
    f"bulletins/derry-{ISSUE}-ocr.html",
)
_INTRO = re.compile(r'<section class="diocese-intro"[^>]*>.*?</section>', re.S)
_NO_ONLINE = re.compile(r'<h3>No newsletter online</h3>\s*<p\b[^>]*>[^<]*</p>\s*'
                        r'<ul class="intro-names">.*?</ul>', re.S)
_GRID = re.compile(r'<ul id="parish-grid" class="parish-grid">.*?</ul>', re.S)
_CANONICAL_GRID_LINK = re.compile(
    r'<a class="parish-link" href="(?:\.\./\.\./|/)parishes/derry/dmaparish\.html"[^>]*>'
    + re.escape(NEW) + r"</a>"
)
_RETIRED_ROW = "<li>Coleraine (St John)</li>"


def normalize(site: Path, status: dict) -> int:
    parish = site / CANONICAL
    parish_html = parish.read_text(encoding="utf-8") if parish.is_file() else ""
    row = status.get("parishes", {}).get("dmaparish", {})
    is_verified_current = (
        status.get("target_date") == ISSUE
        and row.get("outcome") == "ok"
        and row.get("bulletin_date") == ISSUE
        and row.get("url") == ORIGINAL
        and bool(re.search(r'<title>[^<]*06/12/2026[^<]*</title>', parish_html))
        and 'name="pp-holding-page"' not in parish_html
    )
    updated = 0
    for rel in KNOWN_PAGES:
        path = site / rel
        if not path.is_file():
            continue
        before = path.read_text(encoding="utf-8")
        after = before.replace(OLD, NEW)
        after = after.replace(f'data-name="{OLD.lower()}"', f'data-name="{NEW.lower()}"')
        if rel == DIOCESE and is_verified_current:
            grid = _GRID.search(after)
            if grid and _CANONICAL_GRID_LINK.search(grid.group()):
                after = _INTRO.sub(
                    lambda intro: _NO_ONLINE.sub(
                        lambda listing: listing.group().replace(_RETIRED_ROW, ""),
                        intro.group(),
                    ),
                    after,
                )
        if after != before:
            path.write_text(after, encoding="utf-8")
            updated += 1
    return updated


def normalize_status(status: dict) -> bool:
    """Stop downstream renderers reintroducing a stale harvest label."""
    row = status.get("parishes", {}).get("dmaparish", {})
    if row.get("display_name") != OLD:
        return False
    row["display_name"] = NEW
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("status", type=Path, help="staged public status JSON, not tracked parish status")
    args = parser.parse_args()
    if args.site.resolve() == (Path(__file__).resolve().parent.parent / "docs").resolve():
        parser.error("use the deployment staging directory, not committed docs")
    if args.status.resolve() == (Path(__file__).resolve().parent.parent / "parishes/parish_status.json").resolve():
        parser.error("use staged public status, not tracked parish status")
    status = json.loads(args.status.read_text(encoding="utf-8"))
    pages = normalize(args.site, status)
    if normalize_status(status):
        args.status.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Derry Coleraine identity: {pages} staged HTML page(s) updated")


if __name__ == "__main__":
    main()
