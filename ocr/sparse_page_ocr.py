from __future__ import annotations

"""Fill mega-PDF pages whose embedded text is only a stitcher banner.

A mixed mega PDF can pass Tier 0 overall (thousands of chars on other
pages) while an image-only parish page keeps just the 9pt name + URL
overlay. Vision OCR of the whole file can miss the same page. Re-OCR
those sparse pages from the rendered mega-PDF image and reuse that HTML
everywhere (diocese viewer + parish slice).
"""

import hashlib
import os
import re
import shutil
import statistics
import subprocess
import tempfile
import threading
from pathlib import Path

from ocr import picture_words
from ocr.text_extract import (
    extract_all_page_lines,
    page_is_sparse,
    page_text_char_count,
    page_text_is_garbage,
)

_PAGE_MARK_RE = re.compile(
    r"(?:<hr\s*/?>\s*)?"
    r"(?:<p\s+class=\"page-label\"[^>]*>|<p\b[^>]*>|<h[1-6]\b[^>]*>)"
    r"\s*Page\s+(\d+)\s*"
    r"</(?:p|h[1-6])>",
    re.IGNORECASE,
)
_TAG_RE = re.compile(r"<[^>]+>")


def _plain(fragment: str) -> str:
    text = _TAG_RE.sub(" ", fragment or "")
    return re.sub(r"\s+", " ", text).strip()


_ALREADY_HAS_BODY_RE = re.compile(
    r"mass\s+times|weekend\s+mass|aifrinn|recent(?:ly)?\s+deceased|"
    r"missing\s*(?:&|&amp;)\s*online|anniversar",
    re.IGNORECASE,
)
_SINGLE_TOKEN_RE = re.compile(r"\S+")
_BROKEN_ORDINAL_RE = re.compile(r"\d+[™“”*]+|[™“”][A-Za-z]")
_SMASH_FRAG_RE = re.compile(
    r"gi\s+Teach|Réalt\s+n\b|thth|\bAn\s+thth\b",
    re.IGNORECASE,
)


def page_html_is_sparse(html_fragment: str) -> bool:
    """True when a page's OCR HTML is banner/masthead-only."""
    plain = _plain(html_fragment)
    if _ALREADY_HAS_BODY_RE.search(plain):
        return False
    return page_is_sparse(plain.splitlines())


def ocr_lines_look_usable(lines: list[str] | None) -> bool:
    """Reject decorative-scan garbage (lots of one-character tokens)."""
    text = "\n".join(lines or []).strip()
    if len(text) < 250:
        return False
    tokens = _SINGLE_TOKEN_RE.findall(text)
    if not tokens:
        return False
    singles = sum(1 for tok in tokens if len(tok) == 1)
    if singles / len(tokens) > 0.22:
        return False
    letters = sum(1 for ch in text if ch.isalpha())
    if letters < 180:
        return False
    return True


def ocr_lines_look_smashed(lines: list[str] | None) -> bool:
    """True when vision read across columns (Annagry / Dunfanaghy style)."""
    text = "\n".join(lines or []).strip()
    if len(text) < 80:
        return False
    tokens = _SINGLE_TOKEN_RE.findall(text)
    words = [
        tok
        for tok in tokens
        if "@" not in tok
        and "http" not in tok.lower()
        and not tok.lower().startswith("www.")
    ]
    if len(words) < 20:
        return False
    if _SMASH_FRAG_RE.search(text):
        return True
    short = sum(1 for tok in words if len(tok) <= 2)
    singles = sum(1 for tok in words if len(tok) == 1 and tok.isalpha())
    avg = sum(len(tok) for tok in words) / len(words)
    # Pipes alone are common in clean tables — need short-token smash too.
    if text.count("|") >= 4 and short / len(words) >= 0.22:
        return True
    if len(_BROKEN_ORDINAL_RE.findall(text)) >= 3:
        return True
    if short / len(words) >= 0.38 and avg < 3.6:
        return True
    if singles / len(words) >= 0.16 and short / len(words) >= 0.30:
        return True
    return False


def column_smash_score(lines: list[str] | None) -> float:
    """How much *lines* read like two columns glued together — lower is better.

    :func:`ocr_lines_look_smashed` is a yes/no gate tuned to catch bad OCR,
    so it also fires on clean column reads that keep printed superscript
    ordinals (``22™Aug``). Comparing scores lets a repair be accepted when
    it is genuinely better than what is on the page today.
    """
    text = "\n".join(lines or []).strip()
    if not text:
        return 0.0
    tokens = _SINGLE_TOKEN_RE.findall(text)
    words = [
        tok
        for tok in tokens
        if "@" not in tok
        and "http" not in tok.lower()
        and not tok.lower().startswith("www.")
    ]
    if not words:
        return 0.0
    short = sum(1 for tok in words if len(tok) <= 2) / len(words)
    singles = sum(1 for tok in words if len(tok) == 1 and tok.isalpha()) / len(words)
    pipes = text.count("|") / max(1.0, len(text) / 1000.0)
    score = short + 2.0 * singles + 0.05 * pipes
    if _SMASH_FRAG_RE.search(text):
        score += 1.0
    return round(score, 4)


_WORD_TOKEN_RE = re.compile(r"[A-Za-zÀ-ÿ’']{3,}")
_FADA_RE = re.compile(r"[áéíóúÁÉÍÓÚ]")


def text_word_quality(lines: list[str] | None) -> float | None:
    """Share of 3+ letter tokens that are real words (0–1), or None.

    English words are checked against ``wordfreq``. A token with a fada is
    counted as a real (Irish) word, so bilingual pages are not punished.
    Returns None when wordfreq is not installed, so callers fall back to
    the older shape-only checks.
    """
    try:
        from wordfreq import zipf_frequency
    except Exception:  # pragma: no cover - optional dependency
        return None
    tokens = _WORD_TOKEN_RE.findall("\n".join(lines or []))
    if not tokens:
        return 0.0
    good = 0
    for token in tokens:
        word = token.strip("’'").lower()
        if _FADA_RE.search(word) or zipf_frequency(word, "en") >= 2.0:
            good += 1
    return good / len(tokens)


def replacement_is_better(
    replacement: list[str] | None,
    current: list[str] | None,
) -> bool:
    """True when re-reading a page by column beat the text already there.

    A Tesseract column read must also read *better words* than the current
    text. Before 30/11/2026 a usable vision-model page could be replaced by
    Tesseract output such as "Wewpaye:- … Paiisi h webcams" (Glenties,
    Raphoe 29/11) because only line shape was compared.
    """
    if not ocr_lines_look_usable(replacement):
        return False
    new_q = text_word_quality(replacement)
    old_q = text_word_quality(current)
    if new_q is not None and old_q is not None and ocr_lines_look_usable(current):
        if new_q < old_q + 0.05:
            return False
    if not ocr_lines_look_smashed(replacement):
        return True
    return column_smash_score(replacement) < column_smash_score(current) - 0.05


# What stands on a page that no reader could read. Tesseract's own try stays off the page: it had "RATHOWEN 1AM" for 10am, "ipm" for 1pm and a
# telephone number with a wrong digit, and readers believe what stands there (Frank, 25/12/2026: "if the OCR is not right, then nothing's right").
UNREAD_NOTE = "This page is a photo, and we could not read it well enough to give its words here. Please open the newsletter itself to read it."
PART_NOTE = "The rest of this page is a picture, and we could not read it well enough to give its words here. Please open the newsletter itself to see it."
CUT_NOTE = "Part of this page could not be read. Please open the newsletter itself to see all of it."


def pages_to_see(pdf_path: str | Path, native: list[list[str]] | None) -> set[int]:
    """Which of the pages with few typed words or none (from 0) show something: a picture, or letters drawn as shapes. The others are blank."""
    few = [n for n, lines in enumerate(native or []) if page_is_sparse(lines) or page_text_is_garbage(lines)]
    out: set[int] = set()
    try:
        import pymupdf

        with pymupdf.open(str(pdf_path)) as doc:
            for n in few:
                page = doc[n]
                boxes = [pymupdf.Rect(info["bbox"]) * page.rotation_matrix & page.rect for info in page.get_image_info()]
                if any(box.width * box.height >= 0.1 * page.rect.width * page.rect.height for box in boxes if not box.is_empty):
                    out.add(n)
                    continue
                grey = page.get_pixmap(dpi=30, colorspace=pymupdf.csGRAY, alpha=False).samples
                if page_text_char_count(native[n]) < 40 and sum(dot < 200 for dot in grey) > 0.01 * len(grey):
                    out.add(n)
    except Exception as exc:  # noqa: BLE001 - then only what the plain reader found tells
        print(f"  Could not look for pictures ({type(exc).__name__}: {exc}).")
    return out


def leave_unread_pictures_blank(
    pages_text: list[list[str]], native: list[list[str]] | None, read: set[int], to_see: set[int] | None = None
) -> list[list[str]]:
    """A picture page that none of the readers read (*read*: those they did, from 0) says so. *to_see*: the pages that show something."""
    out = [list(lines or []) for lines in pages_text]
    for idx, own in enumerate(native or []):
        if idx >= len(out) or idx in read:
            continue
        rubbish = bool(own) and page_text_is_garbage(own)  # a scanner's own reading of a page lying sideways
        more = idx in (to_see or set()) or page_text_char_count(out[idx]) > page_text_char_count(own)
        if rubbish or page_is_sparse(own) and more:
            typed = [] if rubbish else list(own)
            own_words = sum(len(line) for line in typed if "://" not in line and "www." not in line.lower())  # not the book's own line above it
            out[idx] = [*typed, "", PART_NOTE] if own_words >= 40 else [*typed, UNREAD_NOTE]
            print(f"  Page {idx + 1} is a picture that no reader could read: the page says so.")
    return out


def page_ocr_needs_image_repair(
    vision_lines: list[str] | None,
    embedded_lines: list[str] | None,
) -> bool:
    """Image/banner pages whose current OCR is empty, sparse, or column-smashed.

    Dunfanaghy-style image PDFs often embed *lots* of junk characters, so they
    are not ``page_is_sparse`` — still send them for vision/column repair.
    """
    if any(mark in line for line in vision_lines or [] for mark in (UNREAD_NOTE, PART_NOTE, CUT_NOTE, picture_words.HEAD, picture_words.NOT_READ)):
        return False
    if embedded_lines and page_text_is_garbage(embedded_lines):
        return not _reads_like_typing(vision_lines)
    if embedded_lines and ocr_lines_look_smashed(embedded_lines) and not _reads_like_typing(embedded_lines):
        return True
    if embedded_lines and not page_is_sparse(embedded_lines):
        return False
    if page_is_sparse(vision_lines):
        return True
    return ocr_lines_look_smashed(vision_lines) and not _reads_like_typing(vision_lines)


def split_ocr_html_pages(fragment: str) -> list[tuple[int, str]]:
    """Split OCR HTML on ``Page N`` markers (classed or plain)."""
    text = fragment or ""
    marks = list(_PAGE_MARK_RE.finditer(text))
    if not marks:
        return [(1, text.strip())] if text.strip() else []
    pages: list[tuple[int, str]] = []
    for idx, match in enumerate(marks):
        start = match.end()
        end = marks[idx + 1].start() if idx + 1 < len(marks) else len(text)
        pages.append((int(match.group(1)), text[start:end].strip()))
    return pages


def join_ocr_html_pages(pages: list[tuple[int, str]]) -> str:
    parts: list[str] = []
    for i, (num, body) in enumerate(pages):
        if i:
            parts.append("<hr>")
        parts.append(f'<p class="page-label">Page {num}</p>')
        if body:
            parts.append(body)
    return "\n".join(parts)


_RENDER_LOCK = threading.Lock()


def tesseract_workers() -> int:
    """Pages read by Tesseract at once (env OCR_TESSERACT_WORKERS, default 1).

    The OCR workflow sets it to the runner's CPU count together with
    OMP_THREAD_LIMIT=1: one single-threaded Tesseract per core is as fast
    per page as one multi-threaded Tesseract (measured 02/12/2026), so
    four at once on a 4-core runner read about four times as many pages.
    """
    try:
        return max(1, int(os.environ.get("OCR_TESSERACT_WORKERS", "1")))
    except ValueError:
        return 1


def prefetch_page_lines(pdf_path: str | Path, page_indexes: list[int]) -> dict[int, list[str]]:
    """Run :func:`ocr_pdf_page_lines` for several pages in parallel.

    Returns {} with one worker (callers then read pages one by one, exactly
    as before), so tests and local runs are unchanged.
    """
    indexes = list(dict.fromkeys(page_indexes))
    workers = min(tesseract_workers(), len(indexes))
    if workers <= 1:
        return {}
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda idx: ocr_pdf_page_lines(pdf_path, idx), indexes))
    return dict(zip(indexes, results))


def render_pdf_page_image(pdf_path: str | Path, page_index: int, dpi: int = 200):
    """Return a PIL image for 0-based *page_index*, or None."""
    path = Path(pdf_path)
    if not path.is_file():
        return None
    first = page_index + 1
    try:
        import pymupdf
        from PIL import Image

        # PyMuPDF is not thread-safe; Tesseract workers render one at a time.
        with _RENDER_LOCK:
            doc = pymupdf.open(str(path))
            try:
                if page_index < 0 or page_index >= doc.page_count:
                    return None
                pix = doc[page_index].get_pixmap(dpi=dpi)
                mode = "RGBA" if pix.alpha else "RGB"
                return Image.frombytes(mode, (pix.width, pix.height), pix.samples)
            finally:
                doc.close()
    except Exception:
        pass
    try:
        from pdf2image import convert_from_path

        images = convert_from_path(
            str(path), dpi=dpi, first_page=first, last_page=first
        )
        if images:
            return images[0]
    except Exception:
        pass
    try:
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(path))
        if page_index < 0 or page_index >= len(pdf):
            return None
        return pdf[page_index].render(scale=dpi / 72).to_pil()
    except Exception:
        pass
    if shutil.which("pdftoppm"):
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp) / "page"
            try:
                subprocess.run(
                    [
                        "pdftoppm",
                        "-png",
                        "-r",
                        str(int(dpi)),
                        "-f",
                        str(first),
                        "-l",
                        str(first),
                        str(path),
                        str(prefix),
                    ],
                    check=True,
                    capture_output=True,
                )
            except (subprocess.CalledProcessError, OSError):
                return None
            pngs = sorted(Path(tmp).glob("page*.png"))
            if not pngs:
                return None
            try:
                from PIL import Image

                return Image.open(pngs[0]).copy()
            except Exception:
                return None
    return None


_JUST_READ: dict[tuple[bytes, int], str] = {}  # the last pages that were read
_READ_LOCK = threading.Lock()


def _tesseract_image(image, psm: int = 6) -> str:
    if image is None or not shutil.which("tesseract"):
        return ""
    from PIL import Image

    if not isinstance(image, Image.Image):
        return ""
    with tempfile.TemporaryDirectory() as tmp:
        img_path = Path(tmp) / "page.png"
        # Lossless either way; level 1 is several times faster to write.
        image.save(img_path, compress_level=1)
        # One paper is asked for its date, its parish and its words: the same page is not read three times over.
        read = (hashlib.blake2b(img_path.read_bytes(), digest_size=16).digest(), psm)
        if (known := _JUST_READ.get(read)) is not None:
            return known
        out_base = Path(tmp) / "out"
        try:
            subprocess.run(
                [
                    "tesseract",
                    str(img_path),
                    str(out_base),
                    "-l",
                    "gle+eng",
                    "--psm",
                    str(psm),
                ],
                check=True,
                capture_output=True,
            )
        except (subprocess.CalledProcessError, OSError):
            try:
                subprocess.run(
                    [
                        "tesseract",
                        str(img_path),
                        str(out_base),
                        "-l",
                        "eng",
                        "--psm",
                        str(psm),
                    ],
                    check=True,
                    capture_output=True,
                )
            except (subprocess.CalledProcessError, OSError):
                return ""
        txt = Path(str(out_base) + ".txt")
        if not txt.exists():
            return ""
        text = txt.read_text(encoding="utf-8", errors="replace")
        with _READ_LOCK:
            while len(_JUST_READ) >= 6:
                _JUST_READ.pop(next(iter(_JUST_READ)))
            _JUST_READ[read] = text
        return text


def _dark_mask(gray, y0: int):
    """Boolean ``pixel < 200`` array below *y0*, or None without numpy."""
    try:
        import numpy as np
    except ImportError:
        return None
    return np.asarray(gray, dtype=np.uint8)[y0:, :] < 200


def _longest_dark_runs(gray, y0: int, x0: int, x1: int):
    """Longest vertical run of dark pixels in each column x0..x1-1.

    Same answer as walking every pixel in Python, which took seconds per
    page at 300 dpi (02/12/2026 profile). None when numpy is missing.
    """
    mask = _dark_mask(gray, y0)
    if mask is None:
        return None
    import numpy as np

    dark = mask[:, x0:x1]
    if dark.size == 0:
        return [0] * max(0, x1 - x0)
    counts = np.cumsum(dark, axis=0, dtype=np.int64)
    at_light = np.where(dark, 0, counts)
    run = counts - np.maximum.accumulate(at_light, axis=0)
    return run.max(axis=0).tolist()


def _dark_pixels_per_column(gray, y0: int) -> list[int]:
    mask = _dark_mask(gray, y0)
    if mask is not None:
        return mask.sum(axis=0).astype(int).tolist()
    width, height = gray.size
    pixels = gray.load()
    ink = []
    for x in range(width):
        dark = 0
        for y in range(y0, height):
            if pixels[x, y] < 200:
                dark += 1
        ink.append(dark)
    return ink


def column_rule_xs(image) -> list[int]:
    """Return x positions of printed vertical column rules.

    Many parish bulletins separate a narrow contacts sidebar from the main
    column with a drawn line instead of white space. That line is *ink*, so
    the empty-valley scan in :func:`column_gutter_xs` sees a peak exactly
    where the gutter is and reports one column. A rule is recognised by a
    single near-full-height run of dark pixels: body text never produces one.
    """
    if image is None:
        return []
    gray = image.convert("L")
    width, height = gray.size
    if width < 80 or height < 80:
        return []
    pixels = gray.load()
    y0 = int(height * 0.08)
    span = height - y0
    if span < 40:
        return []
    min_run = int(span * 0.6)
    left_edge, right_edge = int(width * 0.12), int(width * 0.88)
    runs: list[tuple[int, int]] = []
    longest = _longest_dark_runs(gray, y0, left_edge, right_edge)
    if longest is not None:
        for offset, best in enumerate(longest):
            if best >= min_run:
                runs.append((left_edge + offset, int(best)))
    else:
        for x in range(left_edge, right_edge):
            best = run = 0
            for y in range(y0, height):
                if pixels[x, y] < 200:
                    run += 1
                    if run > best:
                        best = run
                else:
                    run = 0
            if best >= min_run:
                runs.append((x, best))
    if not runs:
        return []
    # A rule is 1–3px wide; keep one x per group of adjacent hits.
    groups: list[list[tuple[int, int]]] = [[runs[0]]]
    for item in runs[1:]:
        if item[0] - groups[-1][-1][0] <= max(3, width // 200):
            groups[-1].append(item)
        else:
            groups.append([item])
    min_col = int(width * 0.18)
    gutters: list[int] = []
    prev = 0
    for group in groups:
        x = max(group, key=lambda item: item[1])[0]
        if x - prev >= min_col and width - x >= min_col:
            gutters.append(x)
            prev = x
    return gutters[:2]


def column_gutter_xs(image) -> list[int]:
    """Return x positions of vertical column gutters, or [] for one column.

    Annagry is a narrow left sidebar (~30%) plus a wide right column — a
    50/50 split cuts through the main text. Only split on a real boundary:
    a drawn column rule, else an empty ink valley.
    """
    if image is None:
        return []
    ruled = column_rule_xs(image)
    if ruled:
        return ruled
    gray = image.convert("L")
    width, height = gray.size
    if width < 80 or height < 80:
        return []
    y0 = int(height * 0.08)
    ink = _dark_pixels_per_column(gray, y0)
    radius = max(3, width // 120)
    smooth = []
    for idx in range(width):
        window = ink[max(0, idx - radius) : idx + radius + 1]
        smooth.append(sum(window) / len(window))
    median = statistics.median(smooth) if smooth else 0
    if median < 8:
        return []
    threshold = max(20.0, median * 0.28)
    neighbourhood = max(8, width // 40)
    left_edge = int(width * 0.12)
    right_edge = int(width * 0.88)
    raw: list[int] = []
    for x in range(left_edge, right_edge):
        nearby = smooth[max(0, x - neighbourhood) : x + neighbourhood + 1]
        if smooth[x] <= min(nearby) and smooth[x] < threshold:
            if raw and x - raw[-1] < int(width * 0.12):
                if smooth[x] < smooth[raw[-1]]:
                    raw[-1] = x
            else:
                raw.append(x)
    min_col = int(width * 0.18)
    gutters: list[int] = []
    prev = 0
    for x in raw:
        if x - prev >= min_col and width - x >= min_col:
            gutters.append(x)
            prev = x
    return gutters[:2]


def _column_strips(image, gutters: list[int]):
    """Crop one image per column, insetting past the boundary.

    Overlapping the strips dragged the neighbouring column's first glyphs
    (and any printed rule) into both reads, which is what produced the
    ``t|`` / ``»|`` line prefixes. Only the outer page edges are kept whole.
    """
    width, height = image.size
    inset = max(4, width // 150)
    edges = [0, *gutters, width]
    strips = []
    last = len(edges) - 1
    for idx in range(last):
        x0 = max(0, edges[idx] + (inset if idx else 0))
        x1 = min(width, edges[idx + 1] - (inset if idx < last - 1 else 0))
        if x1 - x0 < 20:
            continue
        strips.append(image.crop((x0, 0, x1, height)))
    return strips or [image]


_WORDISH_RE = re.compile(r"[^\W_]{3,}", re.UNICODE)


def _is_scan_speckle(line: str) -> bool:
    """True for short OCR crumbs off decorative artwork (``al 4``, ``| I '``).

    Deliberately narrow: only short lines with no three-character run of
    letters or digits anywhere. Real short notices (``10.00am``, ``€1,920``,
    ``No Mass``) all keep such a run, so nothing readable is dropped.
    """
    text = (line or "").strip()
    if not text or len(text) > 12:
        return False
    return not _WORDISH_RE.search(text)


def ocr_page_image_columns(image) -> list[str]:
    """OCR a bulletin page left-to-right by detected columns, then top-to-bottom."""
    if image is None:
        return []
    width, height = image.size
    top = int(height * 0.035)
    body = image.crop((0, top, width, height))
    strips = _column_strips(body, column_gutter_xs(body))
    texts = [_tesseract_image(strip, psm=6) for strip in strips]
    combined = "\n\n".join((text or "").rstrip() for text in texts)
    lines = [ln.rstrip() for ln in combined.splitlines()]
    cleaned: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            cleaned.append("")
            continue
        if re.search(r"https?://\S*parishpress", stripped, re.I):
            continue
        if _is_scan_speckle(stripped):
            continue
        cleaned.append(line)
    while cleaned and not cleaned[0].strip():
        cleaned.pop(0)
    while cleaned and not cleaned[-1].strip():
        cleaned.pop()
    return cleaned


def ocr_pdf_page_lines(pdf_path: str | Path, page_index: int) -> list[str]:
    from ocr.ocr_cache import cached_pdf_result

    # convert_bulletin and the viewer polish both Tesseract the same smashed
    # pages; with OCR_PAGE_CACHE_DIR set the second read is free.
    return cached_pdf_result(
        "tesseract-columns",
        pdf_path,
        str(int(page_index)),
        lambda: ocr_page_image_columns(render_pdf_page_image(pdf_path, page_index)),
    )


def fill_sparse_ocr_pages(
    pdf_path: str | Path,
    pages_text: list[list[str]],
) -> list[list[str]]:
    """Replace banner-only page line lists with image OCR when it finds more text."""
    filled = [list(lines or []) for lines in pages_text]
    ready = prefetch_page_lines(pdf_path, [i for i, lines in enumerate(filled) if page_is_sparse(lines)])
    for idx, lines in enumerate(filled):
        if not page_is_sparse(lines):
            continue
        replacement = ready[idx] if idx in ready else ocr_pdf_page_lines(pdf_path, idx)
        if (
            ocr_lines_look_usable(replacement)
            and page_text_char_count(replacement) > page_text_char_count(lines)
        ):
            filled[idx] = replacement
            print(
                f"  Filled sparse mega page {idx + 1} "
                f"({page_text_char_count(lines)} -> {page_text_char_count(replacement)} chars)."
            )
    return filled


def fill_sparse_pages_in_ocr_html(
    fragment: str,
    pdf_path: str | Path,
    *,
    only_pages: set[int] | None = None,
) -> str:
    """Replace sparse page bodies in existing OCR HTML; keep rich pages intact."""
    from ocr.convert_bulletin import render_markdown_lines

    pages = split_ocr_html_pages(fragment)
    if not pages:
        return fragment or ""
    ready = prefetch_page_lines(
        pdf_path,
        [
            num - 1
            for num, body in pages
            if (only_pages is None or num in only_pages) and page_html_is_sparse(body)
        ],
    )
    out: list[tuple[int, str]] = []
    for num, body in pages:
        if only_pages is not None and num not in only_pages:
            out.append((num, body))
            continue
        if not page_html_is_sparse(body):
            out.append((num, body))
            continue
        lines = ready[num - 1] if num - 1 in ready else ocr_pdf_page_lines(pdf_path, num - 1)
        if not ocr_lines_look_usable(lines):
            out.append((num, body))
            continue
        if page_text_char_count(lines) <= page_text_char_count(_plain(body).splitlines()):
            out.append((num, body))
            continue
        rendered = "\n".join(render_markdown_lines(lines))
        out.append((num, rendered))
        print(f"  Filled sparse mega-OCR HTML page {num}.")
    return join_ocr_html_pages(out)


def _has_more_than(body: str, typed: list[str]) -> bool:
    """Does the page hold its few typed words and at least as much again from its picture?"""
    if page_text_char_count(typed) >= 400:
        return False
    here = re.sub(r"[\W_]+", "", _plain(body)).lower()
    words = re.findall(r"\w{4,}", " ".join(typed).lower())
    return len(here) >= 2 * len(re.sub(r"[\W_]+", "", "".join(typed))) + 200 and sum(word in here for word in words) >= 0.7 * len(words)


def prefer_embedded_pages_in_ocr_html(fragment: str, pdf_path: str | Path) -> str:
    """Replace OCR HTML page bodies with native PDF text when it is not sparse.

    Image / banner-only pages are left untouched so vision or fill_sparse
    can still cover them.
    """
    from ocr.convert_bulletin import render_markdown_lines

    pages = split_ocr_html_pages(fragment)
    if not pages:
        return fragment or ""
    native = extract_all_page_lines(pdf_path) or []
    out: list[tuple[int, str]] = []
    preferred = 0
    for num, body in pages:
        idx = num - 1
        native_lines = native[idx] if 0 <= idx < len(native) else None
        if native_lines and (picture_words.below(body) or _has_more_than(body, native_lines)):
            out.append((num, body))  # its few typed words, and below them those of the picture (St Pappin's)
            continue
        # Do not prefer column-smashed native text (Dunfanaghy image PDFs).
        if (
            native_lines
            and not page_is_sparse(native_lines)
            and not page_text_is_garbage(native_lines)
            and not ocr_lines_look_smashed(native_lines)
        ):
            rendered = "\n".join(render_markdown_lines(native_lines))
            out.append((num, rendered))
            preferred += 1
        else:
            out.append((num, body))
    print(f"Preferred embedded PDF text on {preferred} page(s).")
    return join_ocr_html_pages(out)


def repair_image_page_ocr(
    pdf_path: str | Path,
    pages_text: list[list[str]] | None,
) -> list[list[str]] | None:
    """Replace smashed/empty image-page OCR with column tesseract when usable."""
    if not pages_text:
        return pages_text
    embedded = extract_all_page_lines(pdf_path) or []
    filled = [list(lines or []) for lines in pages_text]
    ready = prefetch_page_lines(
        pdf_path,
        [
            idx
            for idx, lines in enumerate(filled)
            if page_ocr_needs_image_repair(lines, embedded[idx] if idx < len(embedded) else [])
        ],
    )
    for idx, lines in enumerate(filled):
        native = embedded[idx] if idx < len(embedded) else []
        if not page_ocr_needs_image_repair(lines, native):
            continue
        replacement = ready[idx] if idx in ready else ocr_pdf_page_lines(pdf_path, idx)
        if not replacement_is_better(replacement, lines):
            continue
        filled[idx] = replacement
        print(
            f"  Repaired image mega page {idx + 1} "
            f"({page_text_char_count(lines)} -> {page_text_char_count(replacement)} chars)."
        )
    return filled


def repair_image_pages_in_ocr_html(fragment: str, pdf_path: str | Path) -> str:
    """Replace smashed image-page bodies in existing OCR HTML."""
    from ocr.convert_bulletin import render_markdown_lines

    pages = split_ocr_html_pages(fragment)
    if not pages:
        return fragment or ""
    embedded = extract_all_page_lines(pdf_path) or []
    ready = prefetch_page_lines(
        pdf_path,
        [
            num - 1
            for num, body in pages
            if page_ocr_needs_image_repair(
                _plain(body).splitlines(),
                embedded[num - 1] if 0 <= num - 1 < len(embedded) else [],
            )
        ],
    )
    out: list[tuple[int, str]] = []
    for num, body in pages:
        vision_lines = _plain(body).splitlines()
        native = embedded[num - 1] if 0 <= num - 1 < len(embedded) else []
        if not page_ocr_needs_image_repair(vision_lines, native):
            out.append((num, body))
            continue
        lines = ready[num - 1] if num - 1 in ready else ocr_pdf_page_lines(pdf_path, num - 1)
        if not replacement_is_better(lines, vision_lines):
            out.append((num, body))
            continue
        rendered = "\n".join(render_markdown_lines(lines))
        out.append((num, rendered))
        print(f"  Repaired smashed mega-OCR HTML page {num}.")
    return join_ocr_html_pages(out)


def polish_ocr_html_from_pdf(fragment: str, pdf_path: str | Path) -> str:
    """Born-digital pages keep PDF text; smashed image pages get column OCR."""
    polished = prefer_embedded_pages_in_ocr_html(fragment, pdf_path)
    return repair_image_pages_in_ocr_html(polished, pdf_path)


# Cap vision calls per mega PDF — Gemini free tier is tiny (Frank 26/09/2026 OCR
# burned quota on Cork's false-positive smash hits and Dunfanaghy never got a pass).
MAX_VISION_PAGES_PER_PDF = 10
# Pages that are pictures and nothing else have no such limit. On 20/12/2026 four dioceses had 11 to 25 of them; the ones after the tenth went to
# Tesseract, and St Teresa's Christmas Masses stood on the site as "LIMe CSTOF lviasses at CNTISt". All 26 dioceses had 126, Gemini reads 500 a day free.
MAX_PICTURE_PAGES_PER_PDF = 60
# Mistral OCR is a paid document model (~$1 per 1,000 pages) that reads
# columns properly. With a key set there is no reason to leave scanned
# parish pages as a banner line, so the cap is much higher.
MAX_MISTRAL_VISION_PAGES_PER_PDF = 80


# One failed Mistral call (no credit, bad key) marks Mistral off for the
# rest of the OCR run, so 25 dioceses do not each wait on a dead provider.
# Each diocese runs convert_bulletin.py in its own process, hence a file.
MISTRAL_DISABLED_MARKER = Path(tempfile.gettempdir()) / "parishpress-mistral-disabled"


def mistral_usable() -> bool:
    import os

    return bool(os.environ.get("MISTRAL_API_KEY")) and not MISTRAL_DISABLED_MARKER.exists()


def mark_mistral_unusable(reason: str) -> None:
    try:
        MISTRAL_DISABLED_MARKER.write_text(reason[:500], encoding="utf-8")
    except OSError:
        pass


def vision_page_cap() -> int:
    """80 pages only when Mistral is actually usable.

    Gemini's free tier has a small daily cap, so when Mistral is off the
    fallback providers keep the old 10-page limit per diocese.
    """
    if mistral_usable():
        return MAX_MISTRAL_VISION_PAGES_PER_PDF
    return MAX_VISION_PAGES_PER_PDF


def _reads_like_typing(lines: list[str] | None) -> bool:
    """Three quotations on a page passed for a garbled one, and 60 typed pages a week were sent to the readers for nothing."""
    text = "\n".join(lines or [])
    quality = text_word_quality(lines)
    return len(text) >= 200 and quality is not None and (quality >= 0.86 or len(_FADA_RE.findall(text)) >= 8)


def choose_vision_page_indexes(
    native_pages: list[list[str]] | None,
    max_pages: int | None = None,
) -> list[int] | None:
    """Which 0-based pages need vision.

    ``[]`` — every page has usable embedded text; send none.
    A list — mixed mega; send sparse pages first, then worst smashed pages,
    capped at :data:`MAX_VISION_PAGES_PER_PDF`.
    ``None`` — no usable native text (or every page needs vision); send the whole PDF.
    """
    pages = list(native_pages or [])
    if not pages:
        return None
    sparse = [i for i, lines in enumerate(pages) if page_is_sparse(lines)]
    garbage = [
        i
        for i, lines in enumerate(pages)
        if i not in sparse and page_text_is_garbage(lines)
    ]
    smashed = [
        i
        for i, lines in enumerate(pages)
        if i not in sparse and i not in set(garbage) and ocr_lines_look_smashed(lines) and not _reads_like_typing(lines)
    ]
    smashed.sort(key=lambda i: column_smash_score(pages[i]), reverse=True)
    need = sparse + garbage + smashed
    if not need:
        return []
    cap = MAX_VISION_PAGES_PER_PDF if max_pages is None else max(1, int(max_pages))
    if len(need) == len(pages) and len(pages) <= cap:
        return None
    pictures = sparse[: max(cap, MAX_PICTURE_PAGES_PER_PDF)]
    chosen = pictures + (garbage + smashed)[: max(0, cap - len(pictures))]
    if len(chosen) < len(need):
        print(
            f"  Vision page cap: sending {len(chosen)}/{len(need)} "
            f"worst pages (sparse first, then photo junk, then smash score)."
        )
    return chosen


def merge_vision_into_pages(
    seeded: list[list[str]],
    sparse_indexes: list[int],
    vision_pages: list[list[str]],
) -> list[list[str]]:
    """Put vision line-lists onto the sparse slots; leave embedded pages as-is."""
    out = [list(lines or []) for lines in seeded]
    for idx, vis in zip(sparse_indexes, vision_pages):
        if 0 <= idx < len(out):
            out[idx] = list(vis or [])
    return out


def apply_ocr_tiers(
    native_pages: list[list[str]] | None,
    vision_provider,
) -> tuple[list[list[str]], str, int]:
    """Embedded text first; vision only on sparse pages. *vision_provider(indexes)*."""
    seeded = [list(lines or []) for lines in (native_pages or [])]
    indexes = choose_vision_page_indexes(native_pages)
    if indexes == []:
        return seeded, "Tier0-text", 0
    if indexes is None:
        all_idx = list(range(len(seeded)))
        vision = list(vision_provider(all_idx) or [])
        return [list(p or []) for p in vision], "vision", len(all_idx)
    vision = list(vision_provider(indexes) or [])
    merged = merge_vision_into_pages(seeded, indexes, vision)
    return merged, "Tier0+vision", len(indexes)
