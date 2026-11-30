#!/usr/bin/env python3
"""Dry-run harvester.site_discovery on every skipped parish with a real website.

Changes nothing: no recipe, status or bulletin file is written. Saves a
report (JSON + Markdown) of which parishes the site search would have found
a bulletin for on --target, and which bulletin URL / date it would use.

    python scripts/discovery_probe.py --target 2026-11-29 --out probe-out
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harvester import site_discovery  # noqa: E402


def eligible_recipes(recipes_dir: Path) -> list[dict]:
    rows = []
    for path in sorted(recipes_dir.glob("*/*.json")):
        try:
            recipe = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        inactive = recipe.get("skip") or str(recipe.get("status") or "").lower() == "inactive"
        if inactive and site_discovery.recipe_allows_discovery(recipe):
            rows.append({
                "diocese": path.parent.name,
                "key": path.stem,
                "start_url": recipe.get("start_url"),
                "reason": str(recipe.get("reason") or "")[:200],
            })
    return rows


def probe_one(row: dict, target: date) -> dict:
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / f"{row['key']}.pdf"
        try:
            found = site_discovery.discover_this_week_file(row["start_url"], target, dest)
            size = dest.stat().st_size if found and dest.exists() else 0
            error = ""
        except Exception as exc:  # the probe must survive any one site
            found, size, error = None, 0, f"{type(exc).__name__}: {exc}"[:300]
    return {
        **row,
        "found": bool(found),
        "url": (found or {}).get("url", ""),
        "date": (found or {}).get("date", ""),
        "kind": (found or {}).get("kind", ""),
        "source": (found or {}).get("source", ""),
        "page": (found or {}).get("page", ""),
        "bytes": size,
        "error": error,
        "seconds": round(time.monotonic() - started, 1),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, help="harvest Sunday, YYYY-MM-DD")
    parser.add_argument("--out", default="probe-out")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    target = date.fromisoformat(args.target)
    rows = eligible_recipes(REPO / "parishes" / "recipes")
    if args.limit:
        rows = rows[: args.limit]
    print(f"Probing {len(rows)} skipped parishes for {target.isoformat()} ...", flush=True)

    results = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = [pool.submit(probe_one, row, target) for row in rows]
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            mark = "FOUND" if result["found"] else ("ERROR" if result["error"] else "none")
            print(f"  {mark:5} {result['diocese']}/{result['key']} {result['url'] or result['error']}", flush=True)
    results.sort(key=lambda r: (not r["found"], r["diocese"], r["key"]))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "discovery-probe.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    found = [r for r in results if r["found"]]
    errors = [r for r in results if r["error"]]
    lines = [
        f"# Site discovery probe — Sunday {target.strftime('%d/%m/%Y')}",
        "",
        f"- Skipped parishes with a real website: **{len(results)}**",
        f"- This week's bulletin found: **{len(found)}**",
        f"- Errors: {len(errors)}",
        "",
        "Dry run: nothing was written to recipes or status. Each hit still has to",
        "pass the harvest freshness gate on Sunday.",
        "",
        "## Found",
        "",
        "| Diocese | Parish | Date | Source | File |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in found:
        lines.append(
            f"| {r['diocese']} | {r['key']} | {r['date']} | {r['source']} | {r['url']} |"
        )
    lines += ["", "## Not found", "", "| Diocese | Parish | Start page | Error |", "| --- | --- | --- | --- |"]
    for r in results:
        if not r["found"]:
            lines.append(f"| {r['diocese']} | {r['key']} | {r['start_url']} | {r['error']} |")
    (out / "discovery-probe.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{len(found)} of {len(results)} found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
