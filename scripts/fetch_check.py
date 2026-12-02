#!/usr/bin/env python3
"""Re-test sites the scanner called "unreachable" (Frank 02/12/2026: "the
scanner is wrong"). For each URL: the old single fetch (12 s, 1.25 MB, our
own user agent) against the tolerant fetch now in batch_bulletin_probe.

    python scripts/fetch_check.py .github/fetch-check.txt
"""
from __future__ import annotations

import concurrent.futures
import sys
import time
from pathlib import Path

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


def main() -> int:
    urls = [u.strip() for u in Path(sys.argv[1]).read_text().splitlines() if u.strip().startswith("http")]
    print("| URL | old fetch | new fetch | bytes | final URL | time |\n|---|---|---|---|---|---|")
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        rows = list(pool.map(check, urls))
    print("\n".join(rows))
    print(f"\nOld fetch ok: {sum(r.split(' | ')[1] == 'ok' for r in rows)} of {len(rows)}; "
          f"new fetch ok: {sum(r.split(' | ')[2] == 'ok' for r in rows)} of {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
