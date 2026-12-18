"""Second-pass evidence candidates for a single parish PDF; never publish them.

Keep the source hash, PDF page and each individual line's box together. This
uses PDF coordinates rather than the primary extractor's reading order. An
image-only page can use bounded local Tesseract; all OCR is candidate evidence.
Run: python -m scripts.spatial_listing_candidates bulletin.pdf
"""

from __future__ import annotations
from dataclasses import dataclass
import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from .listing_completeness import clocks, event_class

HEAD = re.compile(r"\b(?:christmas|nollag)\b", re.I)
DAY = re.compile(
    r"\b(?:christmas\s+(?:eve|day)|(?:24|25)(?:th)?\s+dec(?:ember)?)\b", re.I
)
BOUND = re.compile(
    r"\b(?:st[. ]+stephen|holy family|(?:26|27)(?:th)?\s+dec|(?:reconcil|penitential|confession|adoration)\w*)\b",
    re.I,
)


@dataclass(frozen=True)
class Line:
    x0: float
    y0: float
    x1: float
    y1: float
    text: str

    @property
    def box(self):
        return (self.x0, self.y0, self.x1, self.y1)

    @property
    def cy(self):
        return (self.y0 + self.y1) / 2


def native(p):
    import pymupdf as pdf

    for b in p.get_text("dict", flags=pdf.TEXTFLAGS_DICT & ~pdf.TEXT_PRESERVE_IMAGES)[
        "blocks"
    ]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if t:
                yield Line(*l["bbox"], t)


def ocr(p):
    import pymupdf as pdf

    # Render one bounded bitmap. Use OCR word coordinates, not concatenated plain text.
    zoom = min(3.2, 4600 / max(p.rect.width, p.rect.height))
    pix = p.get_pixmap(
        matrix=pdf.Matrix(zoom, zoom), colorspace=pdf.csGRAY, alpha=False
    )
    r = subprocess.run(
        ["tesseract", "stdin", "stdout", "--psm", "3", "tsv"],
        input=pix.tobytes("png"),
        capture_output=True,
        timeout=25,
        check=True,
    )
    byline = defaultdict(list)
    for r in csv.DictReader(io.StringIO(r.stdout.decode()), delimiter="\t"):
        if r["level"] == "5" and r.get("text", "").strip():
            byline[(r["block_num"], r["par_num"], r["line_num"])].append(r)
    for words in byline.values():
        x, y, a, b = zip(
            *(
                (
                    int(w["left"]),
                    int(w["top"]),
                    int(w["left"]) + int(w["width"]),
                    int(w["top"]) + int(w["height"]),
                )
                for w in words
            )
        )
        yield Line(
            min(x) / zoom,
            min(y) / zoom,
            max(a) / zoom,
            max(b) / zoom,
            " ".join(w["text"].strip() for w in words),
        )


def notices(lines):
    lines = sorted(lines, key=lambda l: (l.cy, l.x0))
    for h in lines:
        if not HEAD.search(h.text):
            continue
        mass = bool(DAY.search(h.text)) and event_class(h.text) not in {
            "concert",
            "carol",
        }
        if BOUND.search(h.text):
            continue
        height = max(6, h.y1 - h.y0)
        nearby = [h]
        for l in lines:
            if l.cy <= h.cy + height * 0.55:
                continue
            if l.y0 - nearby[-1].y1 > height * 1.6 or len(nearby) >= 5:
                break
            overlap = max(0, min(h.x1, l.x1) - max(h.x0, l.x0))
            if overlap < min(h.x1 - h.x0, l.x1 - l.x0) * 0.55:
                continue
            if l.y0 - nearby[-1].y1 > height * 1.05:
                break
            if BOUND.search(l.text) or DAY.search(l.text):
                break
            if not mass and event_class(l.text) and HEAD.search(l.text):
                break
            if (
                mass
                and not list(clocks(l.text))
                and not re.search(r"\b(?:at|mass)\s*$", nearby[-1].text, re.I)
                and not re.search(r"\b(?:at|mass)\s*$", l.text, re.I)
            ):
                break
            nearby.append(l)
            if not mass and list(clocks(l.text)):
                break
        t = " ".join(l.text for l in nearby)
        k = event_class(t)
        times = [
            c
            for _, c in clocks(
                re.sub(r"(?i)\bmidnight\s+mass\b(?=[^.;]{0,80}\bat\s+\d)", "Mass", t)
            )
        ]
        if times and (mass or k in {"carol", "concert", "party", "dinner"}):
            yield {
                "kind": "mass" if mass else "event",
                "printed_lines": [l.text for l in nearby],
                "clock_candidates": times,
                "boxes": [l.box for l in nearby],
            }


def audit(path):
    import pymupdf as pdf

    if path.stat().st_size > 15 * 1024 * 1024:
        raise ValueError("input too large")
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    with pdf.open(stream=data, filetype="pdf") as d:
        if len(d) > 12:
            raise ValueError("too many pages for single-parish trial")
        for n, p in enumerate(d, 1):
            lines = list(native(p))
            source = "pdf-text"
            if sum(len(x.text.split()) for x in lines) < 12:
                lines = list(ocr(p))
                source = "visual-ocr-candidate"
            for r in notices(lines):
                yield {
                    "source_sha256": digest,
                    "pdf_page": n,
                    "method": source,
                    "page_size_pt": [p.rect.width, p.rect.height],
                    **r,
                }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdfs", type=Path, nargs="+")
    for p in cli.parse_args().pdfs:
        try:
            print(json.dumps({p.name: list(audit(p))}, ensure_ascii=False))
        except (
            ImportError,
            ValueError,
            RuntimeError,
            OSError,
            subprocess.SubprocessError,
        ) as e:
            print(json.dumps({p.name: {"unchecked": type(e).__name__}}))
