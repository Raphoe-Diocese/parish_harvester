"""Publish only the verified books produced by this run, preserving sibling assets."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import date
from pathlib import Path

from scripts.stage_mega_pdf_pair import edition


def select_books(directory: Path, week: date, diocese: str | None) -> list[Path]:
    if week.weekday() != 6:
        raise ValueError(f"Harvest target {week} is not a Sunday")
    if diocese is None:
        # Only the clean stitch output directory is suitable for a wildcard.
        books = sorted(directory.glob("*_mega_bulletin.pdf"))
    else:
        slug = diocese.removesuffix("_diocese")
        if not re.fullmatch(r"[a-z][a-z_]*", slug) or slug == "all":
            raise ValueError(f"Expected a single diocese, got {diocese!r}")
        books = [directory / f"{slug}_mega_bulletin.pdf"]
    if not books:
        raise ValueError(f"No approved collections for {week}")
    for book in books:
        if edition(book) != week:
            raise ValueError(f"Missing, invalid or wrong-week PDF and index for {book} ({week})")
        index = json.loads(book.with_suffix(".pages.json").read_text(encoding="utf-8"))
        if not index["parishes"]:
            raise ValueError(f"No indexed parishes in {book}")
    return books


def publish(week: date, diocese: str | None) -> None:
    directory = Path("_approved_mega" if diocese is None else "mega_pdf")
    books = select_books(directory, week, diocese)
    tag = f"bulletins-{week}"
    view = ["gh", "release", "view", tag, "--json", "tagName"]
    if subprocess.run(view).returncode:
        # Two dioceses can arrive at once. After a failed create, only proceed
        # if the same release is now visible. Never remove the weekly release.
        created = subprocess.run([
            "gh", "release", "create", tag, "--title", f"Bulletins {week}",
            "--notes", f"Diocesan collections for the harvest of {week}.",
        ])
        if created.returncode:
            subprocess.run(view, check=True)
    subprocess.run(["gh", "release", "upload", tag, "--clobber", *map(str, books)], check=True)
    print(f"Published {len(books)} verified collection(s) to {tag}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--diocese")
    scope.add_argument("--stitch", action="store_true")
    args = parser.parse_args()
    report = json.loads(Path("Bulletins/report.json").read_text(encoding="utf-8"))
    publish(date.fromisoformat(report["target_date"]), args.diocese)
