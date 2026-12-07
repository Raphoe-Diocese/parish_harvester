"""Stage a diocesan PDF and page map as a pair, not two independent files."""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import date
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError


def edition(pdf: Path) -> date | None:
    try:
        with pdf.open("rb") as stream:
            if stream.read(5) != b"%PDF-":
                return None
        index = json.loads(pdf.with_suffix(".pages.json").read_text(encoding="utf-8"))
        if index.get("pdf") != pdf.name or not isinstance(index.get("parishes"), dict):
            return None
        page_count = len(PdfReader(pdf).pages)
        for row in index["parishes"].values():
            first, last = row["start_page"], row["end_page"]
            if type(first) is not int or type(last) is not int or not 1 <= first <= last <= page_count:
                return None
        return date.fromisoformat(index["date"])
    except (OSError, ValueError, TypeError, KeyError, AttributeError, PdfReadError):
        return None


def stage_pair(source: Path, target: Path, *, replacement: str) -> bool:
    source_date = edition(source)
    if source_date is None:
        print(f"Skipped {source}: PDF/page-map pair not verified.")
        return False
    existing = edition(target)
    if existing is not None and (replacement == "never" or source_date < existing):
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    shutil.copyfile(source.with_suffix(".pages.json"), target.with_suffix(".pages.json"))
    return True


def drop_invalid_maps(folder: Path) -> int:
    """Do not publish an invalid public index even if no valid pair is found."""
    removed = 0
    for index in folder.glob("*_mega_bulletin.pages.json"):
        pdf = index.with_name(index.name.removesuffix(".pages.json") + ".pdf")
        if edition(pdf) is None:
            index.unlink()
            removed += 1
            print(f"Withheld {index.name}: no matching valid PDF.")
    return removed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("committed", type=Path)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("--direct-harvest", action="store_true")
    args = parser.parse_args()
    for pdf in sorted(args.committed.glob("*_mega_bulletin.pdf")):
        stage_pair(pdf, args.target / pdf.name, replacement="no-older")
    changed = False
    for pdf in sorted(args.artifacts.rglob("*_mega_bulletin.pdf")):
        changed |= stage_pair(pdf, args.target / pdf.name,
                              replacement="no-older" if args.direct_harvest else "never")
    print(f"HAD_NEW_ARTIFACTS={str(changed).lower()}")


if __name__ == "__main__":
    main()
