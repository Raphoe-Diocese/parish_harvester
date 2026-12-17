"""Add the GoatCounter visitor counter to every HTML page of the built site.

Run in deploy-pages.yml on the ``_site`` folder, so every page — generated
or hand-written — gets it, without touching the generators. Cookie-free, so
no consent banner. Does nothing when no GoatCounter code is set.

Usage: python scripts/inject_site_stats.py _site <goatcounter-code>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

_CODE = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}$")
MARKER = "data-goatcounter="
CODE_FILE = "goatcounter-code.txt"
_STATS_URL = "/assets/site-stats.js?v=20261217-share-count"
_STATS_TAG = re.compile(r"""(<script\b[^>]*?\s+src=["'])/assets/site-stats\.js(?:\?[^"']*)?(["'])""", re.I)


def _stats_script() -> str:
    return f'<script src="{_STATS_URL}" defer></script>\n'



def snippet(code: str) -> str:
    return (
        f'<script data-goatcounter="https://{code}.goatcounter.com/count" '
        'async src="//gc.zgo.at/count.js"></script>\n'
        + _stats_script()
    )


def inject(site: Path, code: str) -> int:
    code = (code or "").strip().lower()
    if not code:
        print("No GoatCounter code set (repo variable GOATCOUNTER_CODE) — stats not added.")
        return 0
    if not _CODE.match(code):
        raise SystemExit(f"GoatCounter code looks wrong: {code!r} (letters, digits, dashes)")
    tag = snippet(code)
    # Remember the code inside the site so later deploy steps that make NEW pages
    # (enrich_site: Christmas and events pages) can add the counter too.
    try:
        (site / "assets").mkdir(parents=True, exist_ok=True)
        (site / "assets" / CODE_FILE).write_text(code + "\n", encoding="utf-8")
    except OSError:
        pass
    changed = 0
    for page in site.rglob("*.html"):
        try:
            text = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if MARKER in text:
            fresh, found = _STATS_TAG.subn(lambda m: m[1] + _STATS_URL + m[2], text, count=1)
            if found:
                if fresh != text:
                    page.write_text(fresh, encoding="utf-8")
                    changed += 1
                continue
        head_end = re.search(r"</head\s*>", text, re.I)
        if not head_end:
            continue
        text = text[: head_end.start()] + (_stats_script() if MARKER in text else tag) + text[head_end.start():]
        page.write_text(text, encoding="utf-8")
        changed += 1
    print(f"Visitor counter added to {changed} pages ({code}.goatcounter.com).")
    return changed


def inject_remembered(site: Path) -> int:
    """Re-run for pages made after the main step (uses the code the main step saved)."""
    try:
        code = (site / "assets" / CODE_FILE).read_text(encoding="utf-8").strip()
    except OSError:
        return 0
    return inject(site, code)


if __name__ == "__main__":
    inject(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "")
