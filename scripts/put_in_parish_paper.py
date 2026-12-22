"""Put one parish's correct paper in place of a wrong one in this week's published files, without a harvest.

python -m scripts.put_in_parish_paper raphoe drive-1jmslbrliw new.pdf "https://address/it/came/from.pdf" "https://parish.website/"

Changes the diocese book (PDF, page map, text pages, diocese page), the parish's own pages, and its row in
parish_status.json. Refuses a paper that does not prove it is this week's. The words come from the PDF itself,
so it only takes a PDF with real text (no paid reading). First used for Raphoe, 22/12/2026 (Frank yes).
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

import pypdf
from reportlab.lib import colors
from reportlab.pdfgen import canvas

from harvester.bulletin_freshness import pdf_sha256, pdf_text_sha256, saved_bulletin_issue_date
from harvester.diocese_intro import public_diocese_slug
from harvester.parish_status import PARISH_STATUS_PATH
from harvester.report import _pdf_error_page_reason
from harvester.stitcher import _build_parish_header_pdf
from ocr import generate_bulletin_pages as pages_builder
from ocr.parish_pages import ocr_html_from_embedded_pdf, write_parish_pages_for_diocese

REPORT_PATH = Path("Bulletins/report.json")
MAST = re.compile(r'<header class="ocr-parish-masthead"[^>]*data-parish-name="([^"]*)"[^>]*>.*?</header>', re.S)
LABEL = re.compile(r'(<p class="page-label">Page )(\d+)(</p>)')
INDEX = re.compile(r'(<script type="application/json" id="parish-page-index">)(.*?)(</script>)', re.S)


def swap_pages(book: Path, layout: dict, key: str, paper: Path, link: str) -> tuple[int, int, int]:
    """Replace the parish's pages in the book. Returns (first page, old last page, pages added)."""
    row = layout["parishes"][key]
    first, last = row["start_page"], row["end_page"]
    old, new = pypdf.PdfReader(book), pypdf.PdfReader(paper)
    writer = pypdf.PdfWriter()
    for page in old.pages[: first - 1]:
        writer.add_page(page)
    for number, page in enumerate(new.pages):
        page = writer.add_page(page)
        if number == 0:
            size = (float(page.mediabox.width), float(page.mediabox.height))
            head = pypdf.PdfReader(_build_parish_header_pdf(row["display_name"], link, size, colors, canvas))
            page.merge_page(head.pages[0])
    for page in old.pages[last:]:
        writer.add_page(page)
    meta = {k: v for k, v in (old.metadata or {}).items() if isinstance(v, str)}
    if meta:
        writer.add_metadata(meta)
    temp = book.with_suffix(".tmp")
    with temp.open("wb") as stream:
        writer.write(stream)
    temp.replace(book)
    shift = len(new.pages) - (last - first + 1)
    for name, other in layout["parishes"].items():
        if name != key and other["start_page"] > last:
            other["start_page"] += shift
            other["end_page"] += shift
            if other.get("advert_pages"):
                other["advert_pages"] = [n + shift for n in other["advert_pages"]]
    row["end_page"] = last + shift
    return first, last, shift


def swap_text(text: str, name: str, body: str, last: int, shift: int) -> str:
    """Replace the parish's section and renumber the pages after it."""
    marks = [m for m in MAST.finditer(text)]
    at = [i for i, m in enumerate(marks) if html.unescape(m[1]) == name]
    if len(at) != 1:
        raise ValueError(f"{name}: {len(at)} sections in the text")
    start = marks[at[0]].end()
    end = marks[at[0] + 1].start() if at[0] + 1 < len(marks) else text.index("</div>", start)
    renumber = lambda part: LABEL.sub(lambda m: f"{m[1]}{int(m[2]) + (shift if int(m[2]) > last else 0)}{m[3]}", part)
    return renumber(text[:start]) + "\n" + body.strip() + "\n<hr>\n" + renumber(text[end:])


def write_report_row(report_path: Path, key: str, row: dict) -> None:
    """The parish's one row in the run report, as downloaded, with the paper that is now up."""
    raw = report_path.read_text(encoding="utf-8")
    report = json.loads(raw)
    downloaded = report["downloaded"]
    item = next((i for i in downloaded if i.get("parish") == key), None)
    if item is None:
        raise ValueError(f"{key}: not among the downloaded papers in {report_path}")
    fields = ("url", "bulletin_date", "bulletin_date_uk", "file_bytes", "last_pdf_sha256", "last_pdf_text_sha256",
              "last_pdf_week", "last_pdf_first_seen")
    item.update({f: row[f] for f in fields if row.get(f)}, file=f"{key}.pdf", file_type="pdf")
    report_path.write_text(json.dumps(report, ensure_ascii=raw.isascii(), indent=2) + ("\n" if raw.endswith("\n") else ""),
                           encoding="utf-8")


def put_in(diocese: str, key: str, paper: Path, url: str, website: str, docs: Path = Path("docs"),
           status_path: Path = PARISH_STATUS_PATH, report_path: Path = REPORT_PATH) -> None:
    status = json.loads(status_path.read_text(encoding="utf-8"))
    row = status["parishes"][key]
    target = date.fromisoformat(status["target_date"])
    printed, way = saved_bulletin_issue_date(paper, target=target)  # no address given: the paper itself must say so
    if printed != target or way not in {"front_page", "masthead"} or _pdf_error_page_reason(paper):
        raise ValueError(f"{key}: not put in, the front page is dated {printed or 'nowhere'}, not {target}")
    # Checked before anything is written, so nothing is ever left half changed.
    if report_path.is_file() and not any(
            i.get("parish") == key for i in json.loads(report_path.read_text(encoding="utf-8"))["downloaded"]):
        raise ValueError(f"{key}: not among the downloaded papers in {report_path}")
    book = docs / "mega_pdf" / f"{diocese}_mega_bulletin.pdf"
    index = book.with_suffix(".pages.json")
    layout = json.loads(index.read_text(encoding="utf-8"))
    if layout["date"] != target.isoformat():
        raise ValueError(f"The {diocese} book is for {layout['date']}, not {target}")
    name = layout["parishes"][key]["display_name"]
    body = ocr_html_from_embedded_pdf(paper)
    if not body:
        raise ValueError(f"{key}: the PDF has no text to read")

    first, last, shift = swap_pages(book, layout, key, paper, website)
    index.write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # The parish's own pages, by the normal builder; nobody else's page is touched.
    with tempfile.TemporaryDirectory() as work:
        out, copy = Path(work) / "out", Path(work) / "status.json"
        copy.write_text(json.dumps(status), encoding="utf-8")
        write_parish_pages_for_diocese(
            diocese, target.isoformat(), book, "", f"../../mega_pdf/{book.name}", out_dir=out, parish_status_path=copy)
        made = sorted(out.glob(f"{key}*"))
        if {p.name for p in made} < {f"{key}.pdf", f"{key}.html", f"{key}-ocr.html", f"{key}-pdf.html"}:
            raise ValueError(f"{key}: parish pages were not built")
        for path in made:
            shutil.copyfile(path, docs / "parishes" / diocese / path.name)

    body = LABEL.sub(lambda m: f"{m[1]}{int(m[2]) + first - 1}{m[3]}", body)
    if "page-label" not in body:
        body = f'<p class="page-label">Page {first}</p>\n' + body
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M")
    stem = docs / "bulletins" / f"{diocese}-{target}"
    text_page, viewer = Path(f"{stem}-ocr.html"), Path(f"{stem}.html")
    home = docs / "dioceses" / public_diocese_slug(diocese) / "index.html"
    for path in (text_page, viewer, Path(f"{stem}-pdf.html"), home):
        page = path.read_text(encoding="utf-8")
        if MAST.search(page):
            page = swap_text(page, name, body, last, shift)
        page = INDEX.sub(lambda m: m[1] + json.dumps(
            {k: v + (shift if v > last else 0) for k, v in json.loads(m[2]).items()},
            separators=(",", ":"), ensure_ascii=True) + m[3], page)
        page = re.sub(rf"({re.escape(book.name)}\?d={target}&amp;h=)\w+", rf"\g<1>{stamp}", page)
        path.write_text(page, encoding="utf-8")
    pages_builder.BULLETINS_DIR = docs / "bulletins"
    pages_builder._write_source_receipt(diocese, target.isoformat(), book, text_page, viewer, text_page)

    row.update(outcome="ok", category="ok", error=None, url=url, bulletin_date=target.isoformat(),
               bulletin_date_uk=f"{target:%d/%m/%Y}", file_bytes=paper.stat().st_size,
               last_pdf_sha256=pdf_sha256(paper), last_pdf_text_sha256=pdf_text_sha256(paper),
               last_pdf_week=target.isoformat(), last_pdf_first_seen=target.isoformat())
    raw = status_path.read_text(encoding="utf-8")
    status_path.write_text(
        json.dumps(status, ensure_ascii=raw.isascii(), **({"separators": (",", ":")} if "\n " not in raw[:200] else {"indent": 2}))
        + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")
    # The run report is the second record: "Reconcile saved parish status quality" rebuilds the status from it,
    # and put Raphoe's old broken address back within six hours of the first use (22/12/2026).
    if report_path.is_file():
        write_report_row(report_path, key, row)
    print(f"{diocese}/{key}: dated {printed}; pages {first} to {last + shift}")


if __name__ == "__main__":
    put_in(sys.argv[1], sys.argv[2], Path(sys.argv[3]), sys.argv[4], sys.argv[5])
