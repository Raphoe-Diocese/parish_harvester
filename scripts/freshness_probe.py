"""Download each parish's current bulletin URL and show how the date reader
judges it — to find false 'stale' verdicts. Read-only: changes nothing.

Usage: python scripts/freshness_probe.py YYYY-MM-DD key [key ...]
       (keys from parishes/parish_status.json; 'stale-url-dated' = every stale
       parish whose URL carries a date in the harvest week)
"""
from __future__ import annotations

import json
import sys
import tempfile
import urllib.request
from datetime import date
from pathlib import Path

from harvester import bulletin_freshness as bf

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def main() -> int:
    target = date.fromisoformat(sys.argv[1])
    status = json.loads(Path("parishes/parish_status.json").read_text(encoding="utf-8"))["parishes"]
    keys = sys.argv[2:]
    if keys == ["stale-url-dated"]:
        start, end = bf.week_window(target)
        keys = [
            k for k, v in status.items()
            if v.get("outcome") == "stale" and v.get("url")
            and (d := bf.extract_bulletin_date(v["url"])) is not None and start <= d <= end
        ]
    print(f"{len(keys)} parishes, target {target}")
    tmp = Path(tempfile.mkdtemp())
    for key in keys:
        row = status.get(key) or {}
        url = row.get("url") or ""
        print(f"\n## {key}  status={row.get('outcome')} {row.get('bulletin_date')}  ({(row.get('error') or '')[:80]})")
        print(f"   url: {url}")
        print(f"   url date: {bf.extract_bulletin_date(url) if url else None}")
        if not url:
            continue
        dest = tmp / f"{key}.pdf"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as resp:
                dest.write_bytes(resp.read())
        except Exception as exc:  # noqa: BLE001
            print(f"   download failed: {exc}")
            continue
        if not dest.read_bytes()[:5].startswith(b"%PDF"):
            print("   not a PDF (HTML or recipe-captured page) — skipped")
            continue
        texts = bf.read_pdf_page_texts(dest, max_pages=3)
        first = " ".join((texts[0] if texts else "").split())
        print(f"   page 1: {first[:220]}")
        import re as _re
        for n, page_text in enumerate(texts[:3], start=1):
            for m in _re.finditer(r".{0,60}\b(?:19|20)\d\d\b.{0,40}", " ".join(page_text.split())):
                print(f"   p{n} year: …{m.group(0)}…")
        from harvester.utils import extract_date_from_string as _eds
        for n, page_text in enumerate(texts[:2], start=1):
            for line in bf._nonempty_text_lines(page_text):
                got = _eds(line)
                if got is not None and abs((got - target).days) > 8:
                    print(f"   p{n} line → {got}: {line[:140]!r}")
        print(f"   front-page issue date: {bf.front_page_issue_date(texts[0] if texts else '', target)}")
        print(f"   heading date (pdf): {bf.heading_date_in_pdf(dest)}")
        print(f"   printed date before week: {bf.pdf_date_before_harvest_week(dest, target)}")
        printed, proof = bf.saved_bulletin_issue_date(dest, target=target, url=url)
        print(f"   saved_bulletin_issue_date: {printed} ({proof})")
        body = bf.pdf_body_heading_verdict(dest, target)
        print(f"   body heading verdict: {body}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
