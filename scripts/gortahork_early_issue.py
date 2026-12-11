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


def withhold_reader(folder: Path, row: dict) -> bool:
    """Remove only from the public staging directory. Retain the harvest input."""
    from pypdf import PdfReader
    from scripts.add_holding_pages import holding_page

    pdf = folder / f"{KEY}.pdf"
    main = folder / f"{KEY}.html"
    if pdf.is_file():
        if not matches_pages(PdfReader(pdf).pages):
            return False
    elif not (main.is_file() and identifies_text(main.read_text(encoding="utf-8"))):
        return False
    for suffix in (".pdf", "-ocr.html", "-pdf.html"):
        (folder / f"{KEY}{suffix}").unlink(missing_ok=True)
    main.write_text(holding_page("Gortahork", "raphoe", ""), encoding="utf-8")
    row.update(outcome="upcoming", bulletin_date=ISSUE, bulletin_date_uk=ISSUE_UK,
               url="", last_error="Held for the Sunday harvest")
    return True
