#!/usr/bin/env python3
"""Write the trainer's site memory (extension/site_memory.js) from
parishes/site_patterns.json (GAMEPLAN E10).

The catalog of site tricks used to be hand-edited twice: once in
site_patterns.json and once as a copy inside the extension. Now the
``trainer_catalog`` section of site_patterns.json is the only place to edit;
this script rewrites the ``CATALOG`` block in site_memory.js from it.

    python scripts/build_site_memory_js.py          # rewrite the JS
    python scripts/build_site_memory_js.py --check  # fail if the JS is out of date
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PATTERNS = REPO / "parishes" / "site_patterns.json"
SITE_MEMORY_JS = REPO / "extension" / "site_memory.js"
BEGIN = "  // BEGIN GENERATED CATALOG — edit parishes/site_patterns.json \"trainer_catalog\", then run scripts/build_site_memory_js.py\n"
END = "  // END GENERATED CATALOG\n"
LEGACY_END = "\n  };\n\n  const _DDMMYY"


def catalog_block(patterns_path: Path = PATTERNS) -> str:
    data = json.loads(patterns_path.read_text(encoding="utf-8"))
    catalog = data.get("trainer_catalog")
    if not isinstance(catalog, dict) or not catalog:
        raise SystemExit("site_patterns.json has no trainer_catalog section")
    body = json.dumps(catalog, indent=2, ensure_ascii=False)
    body = "\n".join(("  " + line) if i else line for i, line in enumerate(body.splitlines()))
    return f"{BEGIN}  const CATALOG = {body};\n{END}"


def rewrite(js: str, block: str) -> str:
    if BEGIN in js and END in js:
        start = js.index(BEGIN)
        stop = js.index(END) + len(END)
        return js[:start] + block + js[stop:]
    # First run: replace the hand-written "const CATALOG = { ... };" literal.
    start = js.index("  const CATALOG = ")
    stop = js.index(LEGACY_END) + len("\n  };\n")
    return js[:start] + block + js[stop:]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    js = SITE_MEMORY_JS.read_text(encoding="utf-8")
    new = rewrite(js, catalog_block())
    if args.check:
        if new != js:
            print("extension/site_memory.js is out of date: run scripts/build_site_memory_js.py")
            return 1
        print("extension/site_memory.js matches site_patterns.json")
        return 0
    if new != js:
        SITE_MEMORY_JS.write_text(new, encoding="utf-8")
        print("extension/site_memory.js rewritten from site_patterns.json")
    else:
        print("extension/site_memory.js already up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
