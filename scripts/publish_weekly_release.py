"""Publish only the verified books produced by this run, preserving sibling assets.

Never deletes or recreates the weekly release: parish ZIPs added by another job
live in the same release. Bad books are skipped, not fatal.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

from scripts.stage_mega_pdf_pair import edition

RETRY_DELAY = 5


def candidates(diocese: str | None) -> list[Path]:
    """diocese None means --stitch."""
    if diocese is None:
        return sorted(Path("_approved_mega").glob("*_mega_bulletin.pdf"))
    slug = diocese.strip().removesuffix("_diocese")
    if slug in ("", "all"):
        return sorted(Path("mega_pdf").glob("*_mega_bulletin.pdf"))
    if not re.fullmatch(r"[a-z][a-z_]*", slug):
        return []
    return [Path("mega_pdf") / f"{slug}_mega_bulletin.pdf"]


def select_books(week: date, diocese: str | None) -> tuple[list[Path], list[tuple[str, str]]]:
    books, skipped = [], []
    for book in candidates(diocese):
        if edition(book) != week:
            skipped.append((book.name, "missing, invalid or wrong-week PDF/index"))
            continue
        try:
            index = json.loads(book.with_suffix(".pages.json").read_text(encoding="utf-8"))
            has_parishes = bool(index["parishes"])
        except (OSError, ValueError, KeyError, TypeError):
            has_parishes = False
        if not has_parishes:
            skipped.append((book.name, "no indexed parishes"))
            continue
        books.append(book)
    return books, skipped


def _gh(*args: str) -> int:
    return subprocess.run(["gh", *args]).returncode


def ensure_release(tag: str, week: date, sleep=time.sleep) -> bool:
    view = ("release", "view", tag, "--json", "tagName")
    if _gh(*view) == 0:
        return True
    sleep(RETRY_DELAY)  # transient API errors look like "missing"
    if _gh(*view) == 0:
        return True
    created = _gh("release", "create", tag, "--title", f"Bulletins {week}",
                  "--notes", f"Diocesan collections for the harvest of {week}.")
    # A concurrent job may have created it; only carry on if it is visible.
    return created == 0 or _gh(*view) == 0


def publish(week: date, diocese: str | None, sleep=time.sleep) -> int:
    if week.weekday() != 6:
        print(f"::error::Harvest target {week} is not a Sunday; not publishing")
        return 1
    books, skipped = select_books(week, diocese)
    tag = f"bulletins-{week}"
    if not books:
        for name, reason in skipped:
            print(f"Skipped {name}: {reason}")
        print(f"::warning::No valid books to publish for {week}; release untouched")
        return 0
    if not ensure_release(tag, week, sleep):
        print(f"::error::Release {tag} does not exist and could not be created")
        return 1
    published, failed = [], []
    for book in books:
        if _gh("release", "upload", tag, "--clobber", str(book)) == 0:
            published.append(book.name)
        else:
            failed.append(book.name)
            print(f"::error::Failed to upload {book.name} to {tag}")
    summary = (f"{tag}: published {len(published)} ({', '.join(published) or '-'}), "
               f"skipped {len(skipped)} ({'; '.join(f'{n}: {r}' for n, r in skipped) or '-'}), "
               f"failed {len(failed)}" + (f" ({', '.join(failed)})" if failed else ""))
    print(summary)
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(summary + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--diocese")
    scope.add_argument("--stitch", action="store_true")
    args = parser.parse_args()
    report = json.loads(Path("Bulletins/report.json").read_text(encoding="utf-8"))
    sys.exit(publish(date.fromisoformat(report["target_date"]), args.diocese))
