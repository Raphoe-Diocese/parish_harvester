"""Add the GoatCounter visitor counter to every HTML page of the built site.

Run in deploy-pages.yml on the ``_site`` folder, so every page — generated
or hand-written — gets it, without touching the generators. Cookie-free, so
no consent banner. Does nothing when no GoatCounter code is set.

Usage: python scripts/inject_site_stats.py _site <goatcounter-code>
       python scripts/inject_site_stats.py _site          (reuse the code the first run saved;
                                                          for pages made by later deploy steps)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

_CODE = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}$")
MARKER = "data-goatcounter="
CODE_FILE = "goatcounter-code.txt"


def snippet(code: str) -> str:
    return (
        f'<script data-goatcounter="https://{code}.goatcounter.com/count" '
        'async src="//gc.zgo.at/count.js"></script>\n'
        '<script src="/assets/site-stats.js" defer></script>\n'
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
            continue
        head_end = re.search(r"</head\s*>", text, re.I)
        if not head_end:
            continue
        text = text[: head_end.start()] + tag + text[head_end.start():]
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


def saved_code(site: Path) -> str:
    try:
        return (site / "assets" / CODE_FILE).read_text(encoding="utf-8").strip()
    except OSError:
        return ""


if __name__ == "__main__":
    _site = Path(sys.argv[1])
    inject(_site, (sys.argv[2] if len(sys.argv) > 2 else "") or saved_code(_site))
