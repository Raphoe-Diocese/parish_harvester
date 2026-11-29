"""Report coverage changes and protect against empty or older harvests."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path


def ok_count(path: Path) -> int:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return 0
    summary = data.get("summary")
    if isinstance(summary, dict) and summary.get("ok") is not None:
        try:
            return max(0, int(summary["ok"]))
        except (TypeError, ValueError):
            pass
    parishes = data.get("parishes")
    if not isinstance(parishes, dict):
        return 0
    return sum(
        1
        for row in parishes.values()
        if isinstance(row, dict) and row.get("outcome") == "ok"
    )


def target_week(path: Path | None) -> date | None:
    if path is None or not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    try:
        week = date.fromisoformat(data["target_date"])
    except (KeyError, TypeError, ValueError):
        return None
    return week if week.weekday() == 6 else None


def guard(
    previous: Path,
    new: Path,
    *,
    max_drop_ratio: float = 0.10,
    published_manifest: Path | None = None,
) -> tuple[bool, str]:
    """Return (ok_to_publish, message)."""
    if not new.exists():
        return False, f"New status missing at {new} — block publish."
    after = ok_count(new)
    if after == 0:
        return False, "Harvest found no usable bulletins — block publish."
    published_week = target_week(published_manifest)
    candidate_week = target_week(new)
    if published_week and candidate_week and candidate_week < published_week:
        return False, f"Harvest week {candidate_week} precedes published week {published_week}."
    if not previous.exists():
        return True, f"No previous status at {previous} — publish allowed."
    before = ok_count(previous)
    if before <= 0:
        return True, f"Previous ok was {before} — publish allowed (after={after})."
    message = f"Usable bulletins: previous={before}, current={after}."
    if (before - after) / before > max_drop_ratio:
        return True, f"::warning::{message} Publishing available newsletters with reduced coverage."
    return True, message


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--new", type=Path, required=True)
    parser.add_argument(
        "--max-drop-ratio",
        type=float,
        default=0.10,
        help="Warn when coverage drops by more than this ratio. Default 0.10.",
    )
    parser.add_argument("--published-manifest", type=Path)
    args = parser.parse_args(argv)
    allowed, message = guard(
        args.previous,
        args.new,
        max_drop_ratio=args.max_drop_ratio,
        published_manifest=args.published_manifest,
    )
    print(message)
    return 0 if allowed else 1


if __name__ == "__main__":
    sys.exit(main())
