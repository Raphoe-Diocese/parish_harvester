"""One teal for the whole site: the menu-bar teal (11/12/2026, Frank).

Frank does not like the dark teal (#14524f, and the near-black #114b4b in the
footer). Every page, stylesheet and script in the published site uses the
menu-bar teal #166678 instead. The source files use it too; this deploy step
also catches pages generated before the change, so nothing has to be rebuilt.

Usage: python scripts/recolour_site.py _site
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HEADER_TEAL = "#166678"
SWAPS = [
    (re.compile(r"#14524f\b", re.I), HEADER_TEAL),   # the dark teal
    (re.compile(r"#114b4b\b", re.I), HEADER_TEAL),   # footer, near-black teal
    (re.compile(r"#0e3b39\b", re.I), "#11525f"),     # hover on dark-teal buttons
    (re.compile(r"rgba\(\s*20\s*,\s*82\s*,\s*79\s*,", re.I), "rgba(22, 102, 120,"),
    (re.compile(r"rgb\(\s*20\s*,\s*82\s*,\s*79\s*\)", re.I), "rgb(22, 102, 120)"),
]
SUFFIXES = {".html", ".css", ".js"}


def recolour_text(text: str) -> str:
    for pattern, new in SWAPS:
        text = pattern.sub(new, text)
    return text


def run(site: Path) -> int:
    changed = 0
    for path in site.rglob("*"):
        if path.suffix.lower() not in SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        new = recolour_text(text)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1
    return changed


if __name__ == "__main__":
    print(f"Header teal applied to {run(Path(sys.argv[1] if len(sys.argv) > 1 else '_site'))} file(s)")
