#!/usr/bin/env python3
"""Date doubt report (REPORT ONLY).

Compares each parish's newly accepted bulletin date with the date accepted the
time before, and lists the parishes whose date does not step forward by one
week.  It NEVER accepts or rejects a bulletin and never edits any status,
bulletin or site file; it only writes a short list for a human to look at.

Usage:
  python3 scripts/date_doubt_report.py --previous-ref <git-ref-or-sha> \
      [--current parishes/parish_status.json] [--cap 25] \
      [--out-md date_doubt.md] [--out-json date_doubt.json]
  python3 scripts/date_doubt_report.py --previous path/to/old_status.json

The previous status is either a file (--previous) or the committed copy of
parishes/parish_status.json at a git ref (--previous-ref).

Wiring (OFF by default; no workflow calls this).  To use it as a summary step
add, with `|| true` so it can never fail a job:
    python3 scripts/date_doubt_report.py --previous-ref HEAD~1 || true
This script always exits 0 once its arguments parse, even if a file is missing.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

STATUS_PATH = "parishes/parish_status.json"
DEFAULT_CAP = 25

# Parishes that publish a monthly newsletter, not a weekly bulletin.  Never flagged.
KNOWN_MONTHLY = {"youghal"}


def _easter(year: int) -> date:
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    return date(year, month, ((h + l - 7 * m + 114) % 31) + 1)


def in_holiday_window(d: date) -> bool:
    """Christmas/New Year (20 Dec to 6 Jan) or Easter (week before to week after)."""
    if (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 6):
        return True
    easter = _easter(d.year)
    return easter - timedelta(days=8) <= d <= easter + timedelta(days=8)


def parse_date(value) -> date | None:
    if not value or not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def check_date(prev: date | None, new: date | None, target: date | None = None,
               monthly: bool = False) -> str | None:
    """Return a plain-words reason if the date is in doubt, else None."""
    if prev is None or new is None or monthly:
        return None
    if target is not None and new == target:
        return None  # dated exactly the target Sunday: fine
    diff = (new - prev).days
    if diff == 7:
        return None
    if diff == 0:
        return "same date as last time (possibly last week's bulletin again)"
    if diff < 0:
        return f"date went backwards by {-diff} days"
    if in_holiday_window(new) or in_holiday_window(prev):
        if diff <= 15:
            return None  # Christmas / New Year / Easter double issue
    if diff > 14:
        return f"date jumped ahead by {diff} days"
    if diff > 7:
        return f"skipped a week or more ({diff} days after last time)"
    return f"only {diff} day{'' if diff == 1 else 's'} after last time (expected 7)"


def _date_of(entry: dict) -> date | None:
    return parse_date(entry.get("bulletin_date")) or parse_date(entry.get("last_pdf_week"))


def build_report(previous: dict, current: dict, cap: int = DEFAULT_CAP) -> dict:
    prev_p = (previous or {}).get("parishes") or {}
    cur_p = (current or {}).get("parishes") or {}
    target = parse_date((current or {}).get("target_date"))
    compared = no_date = first = 0
    flagged = []
    for key in sorted(cur_p):
        entry = cur_p[key]
        if entry.get("outcome") != "ok":
            continue
        new = parse_date(entry.get("bulletin_date"))
        if new is None:
            no_date += 1
            continue
        old_entry = prev_p.get(key)
        prev = _date_of(old_entry) if old_entry else None
        if prev is None:
            first += 1
            continue
        compared += 1
        reason = check_date(prev, new, target, monthly=key in KNOWN_MONTHLY)
        if reason:
            flagged.append({
                "parish": entry.get("display_name") or key,
                "key": key,
                "diocese": entry.get("diocese"),
                "previous_date": prev.isoformat(),
                "new_date": new.isoformat(),
                "reason": reason,
            })
    return {
        "target_date": target.isoformat() if target else None,
        "compared": compared,
        "first_record_not_checked": first,
        "no_date_not_checked": no_date,
        "flagged_total": len(flagged),
        "shown": flagged[:cap],
        "not_shown": max(0, len(flagged) - cap),
        "note": "Report only. Nothing was accepted, rejected or changed.",
    }


def to_markdown(rep: dict) -> str:
    lines = [
        f"# Date doubt list (target {rep['target_date']})",
        "",
        f"{rep['flagged_total']} of {rep['compared']} parishes checked have a date to look at. "
        f"({rep['first_record_not_checked']} had no earlier date, {rep['no_date_not_checked']} had no date.) "
        "Report only: nothing was accepted, rejected or changed.",
        "",
    ]
    for r in rep["shown"]:
        lines.append(f"- {r['parish']}: {r['previous_date']} then {r['new_date']} - {r['reason']}")
    if rep["not_shown"]:
        lines.append(f"- ... and {rep['not_shown']} more not shown")
    return "\n".join(lines) + "\n"


def _load_json_file(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _load_from_git(ref: str) -> dict:
    out = subprocess.run(["git", "show", f"{ref}:{STATUS_PATH}"], capture_output=True,
                         text=True, check=True).stdout
    return json.loads(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--current", default=STATUS_PATH)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--previous")
    g.add_argument("--previous-ref")
    ap.add_argument("--cap", type=int, default=DEFAULT_CAP)
    ap.add_argument("--out-md")
    ap.add_argument("--out-json")
    args = ap.parse_args(argv)
    try:
        cur = _load_json_file(args.current)
        prev = _load_json_file(args.previous) if args.previous else _load_from_git(args.previous_ref)
        rep = build_report(prev, cur, cap=max(1, args.cap))
    except Exception as exc:  # report-only: never fail a job
        print(f"date doubt report skipped: {exc}", file=sys.stderr)
        return 0
    md = to_markdown(rep)
    if args.out_md:
        Path(args.out_md).write_text(md, encoding="utf-8")
    if args.out_json:
        Path(args.out_json).write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
