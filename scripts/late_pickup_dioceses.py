#!/usr/bin/env python3
"""Which dioceses need a late re-harvest, because the batch scanner found
this Sunday's bulletin after the harvest had already marked the parish
stale / failed / skipped?

Uses the same safety rule the harvest uses (harvester/discovery_fallback.py):
current-week PDF proved by masthead or by bytes + link date, https, on
the parish's own host; the harvest re-checks the printed heading date. Prints one harvest.yml diocese choice per line, and writes a small
JSON report.

    python scripts/late_pickup_dioceses.py --report late-pickup.json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harvester.discovery_fallback import eligible_discovery_url  # noqa: E402
from harvester.keep_this_week import papers_for_this_sunday_too  # noqa: E402
from harvester.report import _recipe_is_inactive  # noqa: E402

LEDGER = REPO / "docs" / "discovery" / "batch-bulletin-probes.json"
STATUS = REPO / "parishes" / "parish_status.json"
RECIPES = REPO / "parishes" / "recipes"
# Parishes whose recipe was fixed after the Sunday harvest, so the published copy is old or
# withheld although the status row says ok (the scanner never flags those). One per line:
# "<key> <target Sunday YYYY-MM-DD>  # why". Only counts for that week's target date.
FORCE = REPO / "parishes" / "late_pickup_force.txt"
# harvest.yml's diocese choices are "<folder>_diocese", except these two.
NO_SUFFIX = {"cork_and_ross", "down_and_connor"}


def harvest_choice(folder: str) -> str:
    return folder if folder in NO_SUFFIX else f"{folder}_diocese"


def recipe_index() -> dict[str, tuple[str, dict]]:
    out: dict[str, tuple[str, dict]] = {}
    for path in RECIPES.glob("*/*.json"):
        try:
            out[path.stem] = (path.parent.name, json.loads(path.read_text(encoding="utf-8-sig")))
        except (OSError, ValueError):
            continue
    return out


def forced_keys(target: date, path: Path = FORCE) -> list[str]:
    keys: list[str] = []
    if not path.exists():
        return keys
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].split()
        if len(line) >= 2 and line[1] == target.isoformat() and line[0] not in keys:
            keys.append(line[0])
    return keys


def late_pickups() -> tuple[str, list[dict]]:
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    target = date.fromisoformat(str(ledger.get("target_date")))
    status = json.loads(STATUS.read_text(encoding="utf-8")).get("parishes", {})
    if str(json.loads(STATUS.read_text(encoding="utf-8")).get("target_date") or "") not in ("", target.isoformat()):
        # Status is for another week: nothing to pick up yet.
        return target.isoformat(), []
    recipes = recipe_index()
    rows: list[dict] = []
    seen: set[str] = set()
    # In the Christmas break an earlier Sunday's paper may stand for this one: a newer paper is still wanted.
    earlier = papers_for_this_sunday_too(target.isoformat(), STATUS)
    for row in ledger.get("rows") or []:
        key = str((row or {}).get("parish") or "")
        if not key or key in seen or key not in recipes:
            continue
        outcome = (status.get(key) or {}).get("outcome")
        if outcome == "ok" and key not in earlier:
            continue
        folder, recipe = recipes[key]
        if _recipe_is_inactive(recipe):
            # Duplicate / switched-off recipe: the harvest would skip it.
            continue
        origins = [str(recipe.get("start_url") or ""), str((status.get(key) or {}).get("url") or "")]
        url = eligible_discovery_url(key, target, origins, ledger_path=LEDGER)
        if not url:
            continue
        seen.add(key)
        rows.append({
            "parish": key,
            "diocese": folder,
            "harvest_choice": harvest_choice(folder),
            "outcome_now": outcome or "missing",
            "url": url,
        })
    for key in forced_keys(target):
        if key in seen or key not in recipes:
            continue
        folder, recipe = recipes[key]
        if _recipe_is_inactive(recipe):
            continue
        seen.add(key)
        rows.append({
            "parish": key,
            "diocese": folder,
            "harvest_choice": harvest_choice(folder),
            "outcome_now": (status.get(key) or {}).get("outcome") or "missing",
            "url": "forced (parishes/late_pickup_force.txt)",
        })
    # Frank 13/12/2026: a parish the harvest never checked (its diocese batch failed to
    # start, as all 61 of Meath's did on 13/12/2026) is always re-harvested that evening.
    for key, row in sorted(status.items()):
        if key in seen or key not in recipes or (row or {}).get("outcome") != "no_evidence":
            continue
        folder, recipe = recipes[key]
        if _recipe_is_inactive(recipe):
            continue
        seen.add(key)
        rows.append({
            "parish": key,
            "diocese": folder,
            "harvest_choice": harvest_choice(folder),
            "outcome_now": "no_evidence",
            "url": "not checked by the harvest",
        })
    return target.isoformat(), rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", default="")
    args = parser.parse_args()
    target, rows = late_pickups()
    dioceses = sorted({r["harvest_choice"] for r in rows})
    if args.report:
        Path(args.report).write_text(
            json.dumps({"target_date": target, "parishes": rows, "dioceses": dioceses}, indent=2),
            encoding="utf-8",
        )
    for choice in dioceses:
        print(choice)
    print(f"{len(rows)} parish(es) to pick up in {len(dioceses)} diocese(s) for {target}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
