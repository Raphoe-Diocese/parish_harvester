#!/usr/bin/env python3
"""One-off: repair published PDFs in place without changing page counts.

Broken ICC colour profiles / render errors are fixed (harvester.pdf_tidy.repair_doc) and
pages whose content fills <= 80% of the page get a tighter CropBox (same rule as the
harvest-time crop). Usage: fix_published_pdfs.py [--dry-run] [files...]
"""
from __future__ import annotations

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pymupdf  # noqa: E402

from harvester import pdf_tidy  # noqa: E402


def fix_file(path: str, dry: bool = False) -> tuple[list, list]:
    doc = pymupdf.open(path)
    n = len(doc)
    try:
        repaired = pdf_tidy.repair_doc(doc)
        cropped = []
        for i in range(len(doc)):
            page = doc[i]
            try:
                crop = pdf_tidy.crop_rect_for(page)
            except Exception:
                crop = None
            if crop is not None:
                if not dry:
                    page.set_cropbox(crop)
                cropped.append(i)
        assert len(doc) == n
        if (repaired or cropped) and not dry:
            doc.save(path + ".tmp", garbage=3, deflate=True)
            doc.close()
            Path(path + ".tmp").replace(path)
        return repaired, cropped
    finally:
        if not doc.is_closed:
            doc.close()


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    files = args or sorted(glob.glob("mega_pdf/*.pdf") + glob.glob("docs/mega_pdf/*.pdf") + glob.glob("docs/parishes/*/*.pdf"))
    tr = tc = 0
    for f in files:
        rep, crop = fix_file(f, dry)
        if rep or crop:
            print(f, "repaired", [i + 1 for i, _ in rep], "cropped", [i + 1 for i in crop])
        tr += len(rep)
        tc += len(crop)
    print(f"{len(files)} files, {tr} pages repaired, {tc} pages cropped")


if __name__ == "__main__":
    main()
