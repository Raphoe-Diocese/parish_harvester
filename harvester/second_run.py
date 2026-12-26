"""Sunday's second run asks only the parishes that the first run of the day came back from with nothing (Frank, 25/12/2026).

Many parishes put their newsletter up between the two, and a website that was down or shut us out has had three hours' rest. What the first run
brought is not touched: its part for a diocese (report and PDFs, the artifact ``harvest-slice-DIOCESE``) is taken over as it is, and only the
parishes found now are put into it. No part, or one of another Sunday: every parish is asked, as in a first run.

    python -m harvester.second_run missing FOLDER   how many parishes to ask (exit 1: no first part for this Sunday)
    python -m harvester.second_run join FOLDER      after the harvest: Bulletins/ holds the whole diocese again
"""
from __future__ import annotations

import json
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_ROWS = ("downloaded", "html_links", "skipped", "failed", "stale_rejected")


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _part(folder: Path) -> Path | None:
    """Where the report of a part stands: the artifact keeps the folders of the harvest, or only what is common to them."""
    return next(iter(sorted(folder.rglob("report.json"))), None) if folder.is_dir() else None


def _keys(report: dict, *names: str) -> set[str]:
    return {str(row["parish"]) for name in names for row in report.get(name) or [] if isinstance(row, dict) and row.get("parish")}


def still_missing(folder: Path, target: date) -> set[str] | None:
    """The parishes without a newsletter after the first run. None when *folder* has no part for this Sunday."""
    path = _part(Path(folder))
    report = _read(path) if path else {}
    if report.get("target_date") != target.isoformat() or not _keys(report, *_ROWS):
        return None
    return _keys(report, "html_links", "failed", "stale_rejected") - _keys(report, "downloaded")


def join(folder: Path, target: date, bulletins: Path = ROOT / "Bulletins", counts: Path = ROOT / "parishes" / "consecutive_failures.json") -> list[str]:
    """Puts the newsletters in *bulletins* (this run) into the first run's part, and that part in the place of *bulletins*. Returns the parishes found now."""
    from harvester.parish_uploads import UPLOAD_SOURCE_URL
    from harvester.report import _recompute_summary

    path = _part(Path(folder))
    missing = still_missing(folder, target)
    if path is None or missing is None:
        raise ValueError(f"{folder} holds no first run for {target}")
    first, now = _read(path), _read(bulletins / "report.json")
    now = now if now.get("target_date") == target.isoformat() else {}
    # What a parish sent in itself since then takes the place of what the first run found.
    came = {str(row["parish"]): row for row in now.get("downloaded") or [] if row.get("parish") in missing or row.get("url") == UPLOAD_SOURCE_URL}
    current, before = bulletins / "current", path.parent / "current"
    files = {key: current / str(row.get("file") or f"{key}.pdf") for key, row in came.items()}
    came = {key: row for key, row in came.items() if files[key].is_file()}
    for name in _ROWS:
        first[name] = [row for row in first.get(name) or [] if str(row.get("parish")) not in came]
    first["downloaded"] += list(came.values())
    _recompute_summary(first)

    keep = {files[key].name: files[key].read_bytes() for key in came}
    shutil.rmtree(current, ignore_errors=True)
    current.mkdir(parents=True)
    for pdf in before.glob("*.pdf"):
        shutil.copy2(pdf, current / pdf.name)
    for name, data in keep.items():
        (current / name).write_bytes(data)
    (bulletins / "report.json").write_text(json.dumps(first, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (bulletins / "report.txt").write_text(f"Second run for {target}: {len(came)} more of {len(missing)} missing: {', '.join(sorted(came))}\n", encoding="utf-8")
    # A parish that was asked twice on one Sunday has failed once, not twice.
    failures = _read(next(iter(path.parent.parent.rglob("consecutive_failures.json")), Path("none"))) or _read(counts)
    counts.write_text(json.dumps({**failures, **dict.fromkeys(came, 0)}, indent=2, ensure_ascii=False), encoding="utf-8")
    return sorted(came)


def main(argv: list[str]) -> int:
    from harvester.config import target_sunday

    what, folder = argv
    target = target_sunday()
    if what == "missing":
        missing = still_missing(Path(folder), target)
        print("" if missing is None else len(missing))
        return 1 if missing is None else 0
    came = join(Path(folder), target)
    print(f"Second run: {len(came)} more: {', '.join(came) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
