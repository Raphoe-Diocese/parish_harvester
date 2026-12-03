#!/usr/bin/env python3
"""Read-only: rebuild a small mega PDF from live files with the real stitcher (03/12/2026).

Lines in .github/stitch-probe.txt of the form ``key url`` are downloaded into a
temp folder and passed to harvester.stitcher.stitch_mega_pdf, then each
parish's first page in the output is checked for an image or real text.
"""
from __future__ import annotations

import json
import sys
import tempfile
import urllib.request
from datetime import date
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import fitz  # noqa: E402

from harvester.stitcher import stitch_mega_pdf  # noqa: E402


def main() -> int:
    rows = []
    for line in (ROOT / ".github/stitch-probe.txt").read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].startswith("http"):
            rows.append(parts)
    with tempfile.TemporaryDirectory() as tmp:
        cur = Path(tmp) / "current"
        cur.mkdir()
        results = []
        for key, url in rows:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                data = urllib.request.urlopen(req, timeout=60).read()
            except Exception as exc:
                print(f"{key}: download failed {exc}")
                continue
            path = cur / f"{key}.pdf"
            path.write_bytes(data)
            results.append(SimpleNamespace(key=key, is_fallback=False, is_stale=False, status="ok",
                                           file_path=path, url=url, display_name=key))
        out = Path(tmp) / "probe_mega_bulletin.pdf"
        stitch_mega_pdf(results, cur, Path(tmp), date(2026, 11, 29),
                        contacts_path=ROOT / "parishes" / "raphoe_diocese_contacts.json", output_path=out)
        if not out.exists():
            print("no mega written")
            return 0
        pages = json.loads(out.with_name(out.stem + ".pages.json").read_text())["parishes"]
        doc = fitz.open(out)
        for key, rng in pages.items():
            p = doc[rng["start_page"] - 1]
            print(f"{key}: pages {rng['start_page']}-{rng['end_page']} first page images={len(p.get_images())} "
                  f"text={len(p.get_text().strip())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
