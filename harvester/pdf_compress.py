"""Shrink mega-PDFs for phones and linearize so page 1 can stream first.

Keeps the same page count. Prefers Ghostscript ``/printer`` at ~200 dpi with
``-dFastWebView=true`` (linearize) when ``gs`` is installed (GitHub Actions).
Falls back to PyMuPDF deflate + JPEG recompress of large images. Never
replaces the file if the result is bigger, invalid, or a different number
of pages.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

_MIN_PDF = b"%PDF-"


def _page_count(path: Path) -> int:
    import fitz

    doc = fitz.open(path)
    try:
        return doc.page_count
    finally:
        doc.close()


def _is_pdf(path: Path) -> bool:
    try:
        with path.open("rb") as fh:
            return fh.read(5) == _MIN_PDF
    except OSError:
        return False


def _ghostscript_bin() -> str | None:
    for name in ("gs", "gswin64c", "gswin32c"):
        if shutil.which(name):
            return name
    return None


def _ghostscript_cmd(bin_name: str, src: Path, dest: Path) -> list[str]:
    return [
        bin_name,
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.4",
        "-dPDFSETTINGS=/printer",
        "-dDownsampleColorImages=true",
        "-dDownsampleGrayImages=true",
        "-dDownsampleMonoImages=true",
        "-dColorImageDownsampleType=/Bicubic",
        "-dGrayImageDownsampleType=/Bicubic",
        # 150 dpi made scanned bulletins hazy and cost OCR accuracy (OCR
        # reads this same file). 200 dpi colour/grey keeps small print
        # legible; black-and-white scans compress cheaply, so keep 300.
        "-dColorImageResolution=200",
        "-dGrayImageResolution=200",
        "-dMonoImageResolution=300",
        "-dFastWebView=true",
        "-dNOPAUSE",
        "-dQUIET",
        "-dBATCH",
        f"-sOutputFile={dest}",
        str(src),
    ]


def _run_ghostscript(src: Path, dest: Path) -> bool:
    bin_name = _ghostscript_bin()
    if not bin_name:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = _ghostscript_cmd(bin_name, src, dest)
    try:
        subprocess.run(
            cmd,
            check=True,
            timeout=300,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return dest.is_file() and dest.stat().st_size > 0


def _run_pymupdf(src: Path, dest: Path) -> bool:
    import fitz

    doc = fitz.open(src)
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        doc.save(dest, deflate=True, garbage=4, clean=True)
    except Exception:
        return False
    finally:
        doc.close()
    return dest.is_file() and dest.stat().st_size > 0


def compress_pdf_inplace(path: Path | str) -> bool:
    """Replace *path* with a smaller same-page-count PDF when possible."""
    path = Path(path)
    if not path.is_file() or not _is_pdf(path):
        return False
    before = path.stat().st_size
    try:
        pages_before = _page_count(path)
    except Exception:
        return False
    if pages_before < 1:
        return False

    with tempfile.TemporaryDirectory(prefix="pp-pdf-") as tmp:
        dest = Path(tmp) / path.name
        made = _run_ghostscript(path, dest)
        if not made:
            made = _run_pymupdf(path, dest)
        if not made or not _is_pdf(dest):
            return False
        after = dest.stat().st_size
        if after < 32 or after >= before:
            return False
        try:
            if _page_count(dest) != pages_before:
                return False
        except Exception:
            return False
        shutil.copy2(dest, path)
        print(f"     Compressed    : {before // 1024} KB → {after // 1024} KB")
        return True


def lighten(path: Path | str, made: Path | str, dpi: int = 200, quality: int = 80) -> bool:
    """Write a lighter copy of a paper to *made*: only the letters it uses of each font (a whole emoji font is 4 MB)
    and photographs at the books' 200 dpi. Only when it saves a fifth and every page still reads and looks the same."""
    import pymupdf

    path, made = Path(path), Path(made)
    for fonts in (True, False):  # a few papers lose their colours when the fonts are cut down; then only the pictures
        with pymupdf.open(path) as paper:
            try:
                if fonts:
                    paper.subset_fonts()
                paper.rewrite_images(dpi_threshold=dpi * 11 // 10, dpi_target=dpi, quality=quality)
                paper.save(made, garbage=4, deflate=True)
            except (RuntimeError, ValueError, AttributeError):  # AttributeError: PyMuPDF older than 1.25
                continue
        if made.stat().st_size < 0.8 * path.stat().st_size and _looks_the_same(path, made):
            return True
    made.unlink(missing_ok=True)
    return False


def _looks_the_same(one: Path, two: Path) -> bool:
    import pymupdf

    with pymupdf.open(one) as a, pymupdf.open(two) as b:
        if a.page_count != b.page_count:
            return False
        for x, y in zip(a, b):
            if x.get_text() != y.get_text():
                return False
            p, q = (page.get_pixmap(dpi=60, colorspace=pymupdf.csRGB, alpha=False) for page in (x, y))  # colour: blue is nearly black in grey
            if (p.width, p.height) != (q.width, q.height):
                return False
            far = sum(abs(m - n) > 48 for m, n in zip(p.samples, q.samples))
            if far > 0.002 * len(p.samples):
                return False
    return True


def first_page_preview_path(path: Path | str) -> Path:
    path = Path(path)
    return path.with_name(path.stem + "_p1.jpg")


PREVIEW_MAX_BYTES = 190_000


def write_first_page_preview(path: Path | str) -> Path | None:
    """Write a phone-width JPEG of page 1 so the first paint is a tiny image."""
    path = Path(path)
    if not path.is_file() or not _is_pdf(path):
        return None
    dest = first_page_preview_path(path)
    try:
        import fitz

        doc = fitz.open(path)
        try:
            if doc.page_count < 1:
                return None
            page = doc[0]
            # Fast first paint only; the viewer redraws page 1 from the PDF.
            # 960px / quality 80 so it is not a blur while the PDF loads.
            zoom = min(2.0, 960.0 / max(float(page.rect.width), 1.0))
            pix = page.get_pixmap(
                matrix=fitz.Matrix(zoom, zoom),
                colorspace=fitz.csRGB,
                alpha=False,
            )
            dest.parent.mkdir(parents=True, exist_ok=True)
            # Keep it a tiny first paint: busy colour pages at q80 reached
            # 346 KB (Raphoe 01/12/2026). Step quality down to fit.
            for quality in (80, 70, 60, 50):
                pix.save(str(dest), jpg_quality=quality)
                if dest.stat().st_size <= PREVIEW_MAX_BYTES:
                    break
            else:
                # Still heavy: narrower (the PDF redraws it sharp anyway).
                for width in (800.0, 680.0, 560.0):
                    small = min(2.0, width / max(float(page.rect.width), 1.0))
                    pix = page.get_pixmap(
                        matrix=fitz.Matrix(small, small),
                        colorspace=fitz.csRGB,
                        alpha=False,
                    )
                    pix.save(str(dest), jpg_quality=60)
                    if dest.stat().st_size <= PREVIEW_MAX_BYTES:
                        break
        finally:
            doc.close()
    except Exception:
        return None
    if not dest.is_file() or dest.stat().st_size < 32:
        return None
    print(f"     First page    : {dest.name} ({dest.stat().st_size // 1024} KB)")
    return dest
