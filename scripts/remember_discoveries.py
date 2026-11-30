#!/usr/bin/env python3
"""Teach the Brain: write proved site-discovery wins into parishes/discovery_memory.json.

Reads either a harvest report (rows in "downloaded" that carry a
"discovery" block) or a discovery-probe JSON (rows with found=true), and
records for each parish how its bulletin was found, on which page, and the
file-name shape. Next harvest, that page is searched first.

    python scripts/remember_discoveries.py --report Bulletins/report.json
    python scripts/remember_discoveries.py --probe probe-out/discovery-probe.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harvester.site_discovery import remember_discovery_win  # noqa: E402

PATTERNS = REPO / "parishes" / "discovery_memory.json"
RECIPES = REPO / "parishes" / "recipes"


def _start_url(key: str) -> str:
    for path in RECIPES.glob(f"*/{key}.json"):
        try:
            return str(json.loads(path.read_text(encoding="utf-8-sig")).get("start_url") or "")
        except (OSError, ValueError):
            return ""
    return ""


def wins_from_report(path: Path) -> list[tuple[str, str, dict, str]]:
    report = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for row in report.get("downloaded") or []:
        found = row.get("discovery")
        if not isinstance(found, dict):
            continue
        out.append((
            str(row.get("parish") or ""),
            _start_url(str(row.get("parish") or "")),
            {"source": found.get("how"), "page": found.get("page"), "url": row.get("url"),
             "date": found.get("date") or row.get("bulletin_date"), "kind": found.get("kind")},
            str(row.get("display_name") or ""),
        ))
    return out


def wins_from_probe(path: Path) -> list[tuple[str, str, dict, str]]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    return [
        (r["key"], str(r.get("start_url") or ""), {"source": r.get("source"), "page": r.get("page"),
         "url": r.get("url"), "date": r.get("date"), "kind": r.get("kind")}, "")
        for r in rows if r.get("found")
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--report")
    group.add_argument("--probe")
    parser.add_argument("--patterns", default=str(PATTERNS))
    args = parser.parse_args()
    wins = wins_from_report(Path(args.report)) if args.report else wins_from_probe(Path(args.probe))
    changed = 0
    for key, start, proved, name in wins:
        if key and remember_discovery_win(key, start, proved, Path(args.patterns), display_name=name):
            changed += 1
            print(f"  remembered {key}: {proved.get('source')} {proved.get('page')}")
    print(f"{changed} of {len(wins)} discovery win(s) written to the Brain's memory")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
