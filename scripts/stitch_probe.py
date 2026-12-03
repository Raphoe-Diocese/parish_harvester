#!/usr/bin/env python3
"""Read-only: why does a parish's page come out blank in the mega PDF? (03/12/2026)

For each URL in .github/stitch-probe.txt, download the PDF and print what each
stitch stage leaves on page 1: the source, after the parish header is merged,
and after Ghostscript compression. Images, text length and content-stream
length are counted at each stage. Nothing is written to the repo.
"""
from __future__ import annotations

import io
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import fitz  # noqa: E402
import pypdf  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

from harvester.pdf_compress import compress_pdf_inplace  # noqa: E402
from harvester.stitcher import _build_parish_header_pdf  # noqa: E402


def describe(label: str, data: bytes) -> None:
    doc = fitz.open(stream=data, filetype="pdf")
    print(f"  {label}: {len(data)} bytes, {len(doc)} page(s), producer {doc.metadata.get('producer')!r}")
    for i, page in enumerate(doc):
        if i >= 3:
            break
        streams = sum(len(doc.xref_stream(x) or b"") for x in page.get_contents())
        pix = page.get_pixmap(dpi=20)
        ink = sum(1 for v in pix.samples[:: pix.n] if v < 200) / max(1, pix.width * pix.height)
        print(f"    p{i+1} {page.rect.width:.0f}x{page.rect.height:.0f} images={len(page.get_images())} "
              f"text={len(page.get_text().strip())} content={streams}B dark={ink:.1%} rotation={page.rotation}")
        if i == 0:
            print("    page object:", doc.xref_object(page.xref).replace("\n", " ")[:400])


def main() -> int:
    urls = [l.strip() for l in (ROOT / ".github/stitch-probe.txt").read_text().splitlines()
            if l.strip().startswith("http")]
    for url in urls:
        print(f"## {url}")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=60).read()
        except Exception as exc:
            print(f"  download failed: {exc}")
            continue
        describe("source", data)
        reader = pypdf.PdfReader(io.BytesIO(data))
        page = reader.pages[0]
        w, h = float(page.mediabox.width), float(page.mediabox.height)
        header = pypdf.PdfReader(_build_parish_header_pdf("Probe", "https://example.org/", (w, h), colors, canvas))
        scratch = pypdf.PdfWriter()
        page = scratch.add_page(page)
        page.merge_page(header.pages[0])
        out = pypdf.PdfWriter()
        out.add_page(page)
        buf = io.BytesIO()
        out.write(buf)
        merged = buf.getvalue()
        describe("after header merge", merged)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.pdf"
            path.write_bytes(merged)
            print(f"  ghostscript on PATH: {bool(shutil.which('gs'))}; compressed: {compress_pdf_inplace(path)}")
            describe("after compress", path.read_bytes())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
