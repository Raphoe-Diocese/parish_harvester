#!/usr/bin/env python3
"""Re-test sites the scanner called "unreachable" (Frank 02/12/2026: "the
scanner is wrong"). For each URL: the old single fetch (12 s, 1.25 MB, our
own user agent) against the tolerant fetch now in batch_bulletin_probe.

    python scripts/fetch_check.py .github/fetch-check.txt
"""
from __future__ import annotations

import concurrent.futures
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import batch_bulletin_probe as probe  # noqa: E402


def check(url: str) -> str:
    started = time.time()
    old, _k, _f = probe._fetch_once(url, 1_250_000, 12, probe.USER_AGENT)
    old_reason = "ok" if old else (probe.last_fetch_error() or "other")
    new, _k, final = probe.fetch(url, probe.MAX_HTML)
    new_reason = "ok" if new else (probe.last_fetch_error() or "other")
    return (f"| {url} | {old_reason} | {new_reason} | {len(new):,} | {final if new else ''} | "
            f"{time.time() - started:.0f}s |")


_DOC_HREF = re.compile(r"""(?:href|src|data-src|source|data-source)=["']([^"'#]+)["']""", re.I)
_JSON_SOURCE = re.compile(r'"source"\s*:\s*"([^"]+)"', re.I)  # DearFlip option_df_*
_DOC_HINT = re.compile(r"(\.pdf|\.docx?|\.jpe?g|\.png|newsletter|bulletin|nuacht)", re.I)


def links(url: str) -> str:
    """'mode: links' — list the newsletter-looking links a page offers (04/12/2026)."""
    body, _k, final = probe.fetch(url, probe.MAX_HTML)
    if not body:
        return f"### {url}\n- could not open ({probe.last_fetch_error() or 'other'})\n"
    html = body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)
    seen: list[str] = []
    for href in _DOC_HREF.findall(html) + [m.replace("\\/", "/") for m in _JSON_SOURCE.findall(html)]:
        full = urljoin(final or url, href.strip())
        if _DOC_HINT.search(full) and "wp-includes" not in full and full not in seen:
            seen.append(full)
    keep = [u for u in seen if re.search(r"\.(pdf|docx?|jpe?g|png)(\?|$)", u, re.I)][:12]
    keep += [u for u in seen if u not in keep][: max(0, 18 - len(keep))]
    return f"### {url}\n" + "".join(f"- {u}\n" for u in keep) + ("- (no newsletter-looking links)\n" if not keep else "")


def main() -> int:
    text = Path(sys.argv[1]).read_text()
    urls = [u.strip() for u in text.splitlines() if u.strip().startswith("http")]
    if re.search(r"^mode:\s*links\s*$", text, re.M):
        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            print("\n".join(pool.map(links, urls)))
        return 0
    print("| URL | old fetch | new fetch | bytes | final URL | time |\n|---|---|---|---|---|---|")
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        rows = list(pool.map(check, urls))
    print("\n".join(rows))
    print(f"\nOld fetch ok: {sum(r.split(' | ')[1] == 'ok' for r in rows)} of {len(rows)}; "
          f"new fetch ok: {sum(r.split(' | ')[2] == 'ok' for r in rows)} of {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
