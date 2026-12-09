"""Publication-only identity proof for Gortahork's early 13 December 2026 scan."""
from __future__ import annotations

import html
import re
from hashlib import sha256
from pathlib import Path

KEY = "gort-a-choirce"
ISSUE = "2026-12-13"
ISSUE_UK = "13/12/2026"
SOURCE = (
    "https://www.parishpress.net/wp-content/uploads/parish-bulletins/"
    "donegal/raphoe/gort-a-choirce/bulletin.pdf?t=1771000171"
)
SOURCE_SHA = "0022b1c3a21858bdb0412f333ec6f9aa720a847e3f46111c802b52a77382305a"
# Same image streams in the visually verified publisher scan, the standalone
# PDF reader and the two stamped pages embedded in the wrong combined issue.
_JPEG_SHA = (
    "8aa7572eefbba4cf21d7e99892e9aff580239e57f564613e0b4fb8c9f3d9b42a",
    "cdf73be658e537d42f41b3c8a79ca0bfcd18c6526ee12453c49eeebfb6711821",
)
_MASTHEAD_DATE = re.compile(r"\b13\s*[úu]\s+Nollaig\s+2026\b", re.I)
EARLY_CAPTION = (
    f"Newsletter dated {ISSUE_UK}. Published in advance; not part of the 6 December diocesan edition."
)


def _jpeg_hashes(page) -> tuple[str, ...]:
    resources = page.get("/Resources")
    if not resources:
        return ()
    xobjects = resources.get_object().get("/XObject")
    images = xobjects.get_object() if xobjects else {}
    return tuple(
        sha256(resource.get_data()).hexdigest()
        for ref in images.values()
        if (resource := ref.get_object()).get("/Subtype") == "/Image"
        and resource.get("/Filter") == "/DCTDecode"
    )


def matches_pages(pages) -> bool:
    """The file can be restamped, but its ordered original scan images must match."""
    try:
        return tuple(_jpeg_hashes(page) for page in pages) == tuple((image,) for image in _JPEG_SHA)
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def identifies_text(text: str) -> bool:
    return bool(_MASTHEAD_DATE.search(html.unescape(re.sub(r"<[^>]+>", " ", text or ""))))


def _caption(page: str) -> str:
    text = re.sub(r'<p class="meta">.*?</p>', f'<p class="meta">{EARLY_CAPTION}</p>',
                  page, count=1, flags=re.S)
    if text == page and EARLY_CAPTION not in text:
        text = re.sub(r"(</h1>)", rf'\1<p class="meta">{EARLY_CAPTION}</p>', text, count=1)
    compact = f" · {ISSUE_UK} (published in advance)"
    if text == page and compact not in text:
        text = re.sub(r'(<span class="title-line">)([^<]*)(</span>)',
                      lambda m: m[1] + m[2] + compact + m[3], text, count=1)
    return text


def restamp_reader(folder: Path, row: dict) -> bool:
    """Keep the actual early edition apart from the current-week source feeds."""
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    pdf = folder / f"{KEY}.pdf"
    main = folder / f"{KEY}.html"
    if not (pdf.is_file() and main.is_file()):
        return False
    try:
        if not matches_pages(PdfReader(pdf).pages) or not identifies_text(main.read_text(encoding="utf-8")):
            return False
    except (OSError, PdfReadError):
        return False
    for suffix in (".html", "-ocr.html", "-pdf.html"):
        path = folder / f"{KEY}{suffix}"
        if path.is_file():
            path.write_text(_caption(path.read_text(encoding="utf-8")), encoding="utf-8")
    row.update(
        outcome="upcoming",
        bulletin_date=ISSUE,
        bulletin_date_uk=ISSUE_UK,
        verified_early_issue=True,
        last_error="Verified advance issue kept out of the 6 December collection",
    )
    return True
