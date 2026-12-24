from __future__ import annotations

import argparse
import json
import html
import hashlib
import os
import re
import tempfile
import time
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from pypdf import PdfReader

from harvester.ai_summaries import summarise_bulletin
from harvester.events_extractor import (
    extract_events_with_status,
    keep_saved_events_on_outage,
    load_saved_events,
    reusable_saved_events,
    source_text_sha,
    write_events_json,
)
from harvester.weekly_diff import diff_bulletins
from harvester.diocese_intro import lookup_internal_href
from harvester.parish_aliases import canonical_key_for_name, collapse_named_links
from harvester.site_chrome import FOOTER_CSS, site_footer_html, favicon_link_tags, scroll_top_css, scroll_top_html, scroll_top_js, sticky_search_css, sticky_search_js
from ocr.bulletin_layout import ocr_masthead_css, structure_ocr_html
from ocr.parish_splitter import split_ocr_by_parish, split_ocr_html_by_page_ranges

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
BULLETINS_DIR = DOCS_DIR / "bulletins"
BULLETINS_DATA_DIR = REPO_ROOT / "Bulletins"
SUMMARIES_DIR = BULLETINS_DATA_DIR / "summaries"
DIFFS_DIR = BULLETINS_DATA_DIR / "diffs"
CONTACTS_PATH_BY_DIOCESE = {
    "achonry": REPO_ROOT / "parishes" / "achonry_diocese_contacts.json",
    "ardagh": REPO_ROOT / "parishes" / "ardagh_diocese_contacts.json",
    "armagh": REPO_ROOT / "parishes" / "armagh_diocese_contacts.json",
    "clogher": REPO_ROOT / "parishes" / "clogher_diocese_contacts.json",
    "cork_and_ross": REPO_ROOT / "parishes" / "cork_and_ross_contacts.json",
    "derry": REPO_ROOT / "parishes" / "derry_diocese_contacts.json",
    "down_and_connor": REPO_ROOT / "parishes" / "down_and_connor_contacts.json",
    "meath": REPO_ROOT / "parishes" / "meath_diocese_contacts.json",
    "dublin": REPO_ROOT / "parishes" / "dublin_diocese_contacts.json",
    "ossory": REPO_ROOT / "parishes" / "ossory_diocese_contacts.json",
    "tuam": REPO_ROOT / "parishes" / "tuam_diocese_contacts.json",
    "waterford_and_lismore": REPO_ROOT / "parishes" / "waterford_and_lismore_diocese_contacts.json",
    "raphoe": REPO_ROOT / "parishes" / "raphoe_diocese_contacts.json",
}

HEADER_PATTERN = re.compile(r"^#\s*---\s*(.*?)\s*---\s*$")
OCR_BODY_PATTERN = re.compile(r'<div class="scrollable-viewer">\s*(.*?)\s*</div>\s*</body>', re.DOTALL | re.IGNORECASE)
OCR_STANDALONE_BODY_PATTERN = re.compile(
    r'<div class="ocr-body"[^>]*>\s*(.*?)\s*</div>\s*<p class="note-box">',
    re.DOTALL | re.IGNORECASE,
)
OCR_PAGE_HEADING_PATTERN = re.compile(r"<h2>\s*Page\s+(\d+)\s*</h2>", re.IGNORECASE)
VIEWER_FILE_PATTERN = re.compile(r"^([a-z0-9_]+)-(\d{4}-\d{2}-\d{2})\.html$")
# Every dated page a viewer write produces: the viewer plus its -ocr and -pdf twins.
DATED_PAGE_PATTERN = re.compile(r"^([a-z0-9_]+)-(\d{4}-\d{2}-\d{2})(?:-ocr|-pdf)?\.html$")
OCR_PANEL_PATTERN = re.compile(
    r'<div id="ocr-panel">\s*(.*?)\s*</div>\s*<div class="note-box">',
    re.DOTALL | re.IGNORECASE,
)
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
WHITESPACE_PATTERN = re.compile(r"\s+")
TEAL = "#1a6b6b"
DEEP_TEAL = "#166678"  # darker teal for top-level OCR headings, for visual hierarchy
TEXT = "#1a1a2e"
ACCENT = "#c0392b"
FOOTER = "#166678"

# Calm reading palette for OCR text (viewer pane + distraction-free page).
# Soft cool stone paper — easier on the eye than harsh white; not cream/terracotta.
# Contrast kept high for long reading (dark ink on soft paper).
OCR_PAPER = "#f3f5f4"
OCR_INK = "#141918"
OCR_MEASURE = "min(68ch, 100%)"
OCR_LINE_HEIGHT = "1.7"
OCR_BASE_SIZE = "1.125rem"  # 18px at default root — readable on phones


def ocr_reading_css(selector: str) -> str:
    """Shared OCR body typography for the viewer panel and standalone page.

    Keep measure, type size, line-height and contrast in one place so the
    embedded pane and the distraction-free tab always match.
    """
    return f"""
    {selector} {{
      background: {OCR_PAPER};
      color: {OCR_INK};
      font-family: Georgia, "Iowan Old Style", "Palatino Linotype", Palatino, "Times New Roman", Times, serif;
      font-size: calc({OCR_BASE_SIZE} * var(--ocr-scale, 1));
      line-height: {OCR_LINE_HEIGHT};
      max-width: {OCR_MEASURE};
      margin-left: auto;
      margin-right: auto;
      overflow-x: hidden;
      overflow-wrap: anywhere;
      word-wrap: break-word;
      hyphens: auto;
      -webkit-text-size-adjust: 100%;
      text-size-adjust: 100%;
      touch-action: pan-x pan-y pinch-zoom;
    }}
    {selector} h1, {selector} h2 {{
      color: {DEEP_TEAL};
      margin: 1.35em 0 0.45em;
      font-weight: 700;
      font-size: 1.22em;
      line-height: 1.3;
      max-width: 100%;
    }}
    {selector} h2.b-title, {selector} .b-title {{
      font-size: 1.28em;
      color: #0f2b5b;
      border-bottom: 2px solid #c5d0c9;
      padding-bottom: 0.18em;
      margin-top: 1.5em;
    }}
    {selector} h3.b-head, {selector} .b-head {{
      font-size: 1.2em;
      color: #0a3333;
      margin: 1.5em 0 0.5em;
      padding: 0.35em 0.55em 0.35em 0.65em;
      border-left: 4px solid {TEAL};
      border-bottom: 1px solid #cfd8d4;
      background: #e7ecea;
      font-weight: 700;
      line-height: 1.35;
      max-width: 100%;
      letter-spacing: 0.01em;
    }}
    {selector} h4.b-sub, {selector} .b-sub {{
      font-size: 1.08em;
      color: #145a3d;
      margin: 1.1em 0 0.35em;
      font-weight: 700;
      line-height: 1.35;
    }}
    {selector} h3, {selector} h4 {{
      color: {TEAL};
      margin: 1.2em 0 0.4em;
      font-weight: 700;
      line-height: 1.35;
      max-width: 100%;
    }}
    {selector} p {{
      margin: 0 0 0.95em;
    }}
    {selector} h3.ocr-page-heading,
    {selector} .page-label {{
      font-size: 0.78rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      margin: 1.6em 0 0.55em;
      color: #5a6a68;
      font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
    }}
    {selector} p {{
      margin: 0 0 0.9em;
      max-width: 100%;
    }}
    {selector} hr {{
      border: 0;
      border-top: 1px solid #d4ddd9;
      margin: 1.35em 0;
    }}
    {selector} strong {{ color: #0f2b5b; }}
    {selector} a {{
      color: #1554b0;
      font-weight: 700;
      text-decoration: underline;
      text-decoration-thickness: 0.1em;
      text-underline-offset: 0.16em;
      overflow-wrap: anywhere;
    }}
    {selector} a:visited {{ color: #6535a5; }}
    {selector} a:hover, {selector} a:focus-visible {{
      color: #103b80;
      text-decoration-thickness: 0.15em;
    }}
    {selector} a:focus-visible {{
      outline: 2px solid #103b80;
      outline-offset: 2px;
    }}
    {selector} mark {{
      background: #fef08a;
      padding: 1px 3px;
      border-radius: 2px;
    }}
    {selector} mark.search-active {{
      background: #fde047;
      outline: 2px solid #0f5e5e;
    }}
    {selector} table.b-table {{
      border-collapse: collapse;
      width: 100%;
      max-width: 100%;
      margin: 0.55em 0 1em;
      font-size: 0.95em;
      display: block;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
    }}
    {selector} table.b-table td, {selector} table.b-table th {{
      border: 1px solid #c9d4cf;
      padding: 6px 10px;
      text-align: left;
      vertical-align: top;
    }}
    {selector} table.b-table th {{
      background: #e4ebe8;
      color: #0f2b5b;
    }}
    {selector} table.b-table tr:nth-child(even) td {{
      background: #f7f9f8;
    }}
    {selector} img, {selector} iframe, {selector} video {{
      max-width: 100%;
      height: auto;
    }}
    {selector} > :first-child {{
      margin-top: 0;
    }}
    {ocr_masthead_css(selector)}
"""


@dataclass(frozen=True)
class DioceseConfig:
    key: str
    display_name: str
    headline: str
    evidence_path: Path
    pdf_filename: str


@dataclass(frozen=True)
class ViewerEntry:
    diocese: str
    date: str
    path: Path


_FALLBACK_DIOCESES = [
    {
        "key": "clogher",
        "display_name": "Clogher Diocese",
        "headline": "CLOGHER DIOCESE COLLATED BULLETIN",
        "evidence_file": "parishes/clogher_diocese_bulletin_urls.txt",
        "pdf_filename": "clogher_mega_bulletin.pdf",
    },
    {
        "key": "derry",
        "display_name": "Derry Diocese",
        "headline": "DERRY DIOCESE COLLATED BULLETIN",
        "evidence_file": "parishes/derry_diocese_bulletin_urls.txt",
        "pdf_filename": "derry_mega_bulletin.pdf",
    },
    {
        "key": "down_and_connor",
        "display_name": "Down & Connor Diocese",
        "headline": "DOWN & CONNOR DIOCESE COLLATED BULLETIN",
        "evidence_file": "parishes/down_and_connor_bulletin_urls.txt",
        "pdf_filename": "down_and_connor_mega_bulletin.pdf",
    },
    {
        "key": "raphoe",
        "display_name": "Raphoe Diocese",
        "headline": "RAPHOE DIOCESE COLLATED BULLETIN",
        "evidence_file": "parishes/raphoe_diocese_bulletin_urls.txt",
        "pdf_filename": "raphoe_mega_bulletin.pdf",
    },
]


def _load_dioceses() -> dict[str, DioceseConfig]:
    config_path = REPO_ROOT / "parishes" / "dioceses.json"
    entries = _FALLBACK_DIOCESES
    if config_path.exists():
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(data.get("dioceses"), list) and data["dioceses"]:
                entries = data["dioceses"]
        except (json.JSONDecodeError, OSError, KeyError, TypeError):
            pass
    result: dict[str, DioceseConfig] = {}
    for entry in entries:
        key = entry["key"]
        result[key] = DioceseConfig(
            key=key,
            display_name=entry["display_name"],
            headline=entry["headline"],
            evidence_path=REPO_ROOT / entry["evidence_file"],
            pdf_filename=entry["pdf_filename"],
        )
    return result


DIOCESES = _load_dioceses()


def parse_parish_links(path: Path) -> list[tuple[str, str]]:
    parish_links: list[tuple[str, str]] = []
    current_name: str | None = None
    seen: set[str] = set()
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        header = HEADER_PATTERN.match(line)
        if header:
            current_name = header.group(1).strip()
            continue
        if not line or line.startswith("#"):
            continue
        if current_name:
            key = re.sub(r"[^a-z0-9]+", "", current_name.lower())
            if key and key not in seen:
                seen.add(key)
                parish_links.append((current_name, line))
            current_name = None
    return parish_links


def extract_ocr_fragment(path: Path, *, tighten: bool = True) -> str:
    raw_html = path.read_text(encoding="utf-8")
    match = OCR_BODY_PATTERN.search(raw_html)
    if match:
        fragment = match.group(1).strip()
    else:
        match = OCR_STANDALONE_BODY_PATTERN.search(raw_html)
        if match:
            fragment = match.group(1).strip()
        else:
            panel_match = OCR_PANEL_PATTERN.search(raw_html)
            if not panel_match:
                raise ValueError(f"Could not find OCR content wrapper in {path}")
            fragment = panel_match.group(1).strip()
    fragment = OCR_PAGE_HEADING_PATTERN.sub(r"<h3>PAGE \1</h3>", fragment)
    if tighten:
        return tighten_ocr_paragraphs(fragment)
    return fragment


def extract_ocr_panel_from_viewer(path: Path) -> str:
    """OCR panel HTML from an already-published viewer page."""
    raw_html = path.read_text(encoding="utf-8")
    panel_match = OCR_PANEL_PATTERN.search(raw_html)
    if not panel_match:
        panel_match = re.search(
            r'<div class="ocr-panel">(.*?)</div>\s*<div class="note-box">',
            raw_html,
            re.DOTALL | re.IGNORECASE,
        )
    if not panel_match:
        raise ValueError(f"Could not find OCR panel in {path}")
    return panel_match.group(1).strip()


def tighten_ocr_paragraphs(fragment: str) -> str:
    """Merge runs of plain ``<p>…</p>`` into one paragraph with ``<br>`` joins.

    Older OCR HTML put every line in its own ``<p>``, which created huge
    whitespace. New convert_bulletin output already groups lines; this keeps
    legacy fragments readable without a full re-OCR. Also cleans duplicated
    OCR words (ORDINARYORDINARY, word word, 1717th, …).
    """
    from ocr.convert_bulletin import _render_inline

    token_re = re.compile(
        r"(<p>(?!class=)(?![^>]*\bclass=)(.*?)</p>)|(<h[1-6]\b[^>]*>.*?</h[1-6]>|"
        r"<hr\s*/?>|<table\b[\s\S]*?</table>|<p\s+class=\"[^\"]+\">.*?</p>)",
        re.IGNORECASE | re.DOTALL,
    )
    out: list[str] = []
    buf: list[str] = []

    def _clean_inner(inner: str) -> str:
        plain = re.sub(r"<[^>]+>", "", inner or "")
        plain = html.unescape(plain).strip()
        if not plain:
            return ""
        return _render_inline(plain)

    def flush() -> None:
        nonlocal buf
        if not buf:
            return
        if len(buf) == 1:
            out.append(f"<p>{buf[0]}</p>")
        else:
            out.append("<p>" + "<br>\n".join(buf) + "</p>")
        buf = []

    pos = 0
    for match in token_re.finditer(fragment):
        if match.start() > pos:
            gap = fragment[pos : match.start()].strip()
            if gap:
                flush()
                out.append(gap)
        if match.group(1) is not None:
            # A printed row boundary already rendered as <br> is meaningful
            # (e.g. one church and time per line). Clean each row separately.
            for line in re.split(r"<br\s*/?>", match.group(2) or "", flags=re.I):
                cleaned = _clean_inner(line)
                if cleaned:
                    buf.append(cleaned)
        else:
            flush()
            out.append(match.group(3))
        pos = match.end()
    if pos < len(fragment):
        gap = fragment[pos:].strip()
        if gap:
            flush()
            out.append(gap)
    flush()
    return "\n".join(out) if out else fragment


def count_pdf_pages(path: Path) -> int:
    return len(PdfReader(str(path)).pages)


def _normalise_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (value or "").lower())


def _load_parish_entries(diocese: str, parish_links: list[tuple[str, str]]) -> list[tuple[str, str]]:
    contacts_path = CONTACTS_PATH_BY_DIOCESE.get(diocese)
    display_to_key: dict[str, str] = {}
    if contacts_path and contacts_path.exists():
        try:
            payload = json.loads(contacts_path.read_text(encoding="utf-8"))
        except Exception:
            payload = {}
        if isinstance(payload, dict):
            for key, value in payload.items():
                parish_key = str(key).strip()
                if not parish_key:
                    continue
                display_to_key[_normalise_name(parish_key)] = parish_key
                if isinstance(value, dict):
                    display_name = str(value.get("display_name") or "").strip()
                    if display_name:
                        display_to_key[_normalise_name(display_name)] = parish_key
                        if display_name.lower().endswith(" parish"):
                            display_to_key[_normalise_name(display_name[:-7])] = parish_key
    entries: list[tuple[str, str]] = []
    seen: set[str] = set()
    for name, _ in parish_links:
        normalized = _normalise_name(name)
        parish_key = display_to_key.get(normalized) or normalized
        if not parish_key or parish_key in seen:
            continue
        seen.add(parish_key)
        entries.append((parish_key, name))
    return entries


_UI_ARTEFACT_LINE = re.compile(
    r"^(?:parish\s+newsletter(?:\s*[↗→»])?|newsletter(?:\s*[↗→»])?|"
    r"no text this week.*|no searchable text available.*|"
    r"no searchable bulletin text.*|"
    r"page\s+\d+|\d+)$",
    re.IGNORECASE,
)

_SCRAPED_JUNK_LINE = re.compile(
    r"(?i)(?:"
    r"security\s*check|"
    r"before we continue to download|"
    r"i['’]?m a human|"
    r"privacy\s*terms|"
    r"403\s*-?\s*forbidden|"
    r"access to this page is forbidden|"
    r"^forbidden$|"
    r"404\.?\s*that['’]?s an error|"
    r"requested url was not found|"
    r"^not found\.?$|"
    r"parameters you provided were not valid|"
    r"download now and reclaim|"
    r"secure your online searches|"
    r"home\s+webcam\s+sacraments|"
    r"copyright\s*©?\s*20\d{2}|"
    r"all rights reserved|"
    r"^sorry[,!]?\s+the parameters|"
    r"^access denied$"
    r")"
)


def _strip_parish_title_lines(chunk: str, display_name: str, newsletter_url: str) -> str:
    """Remove stitcher banner lines (name + URL) already shown in the section header."""
    from ocr.parish_splitter import _name_patterns, _line_is_parish_marker

    strong, weak = _name_patterns(display_name)
    patterns = strong + weak
    url_norm = (newsletter_url or "").strip().rstrip("/")
    out: list[str] = []
    for line in (chunk or "").splitlines():
        stripped = line.strip()
        if not stripped:
            if out and out[-1] != "":
                out.append("")
            continue
        if _UI_ARTEFACT_LINE.match(stripped):
            continue
        if _SCRAPED_JUNK_LINE.search(stripped):
            continue
        if _line_is_parish_marker(stripped, patterns):
            continue
        compact = stripped.rstrip("/")
        if url_norm:
            left = compact.lower().replace("https://", "").replace("http://", "")
            right = url_norm.lower().replace("https://", "").replace("http://", "")
            if left == right:
                continue
        out.append(line.rstrip())
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out)


def _chunk_looks_like_directory(chunk: str) -> bool:
    """True when chunk is mostly the end-of-PDF missing-parish link list."""
    lines = [ln.strip() for ln in (chunk or "").splitlines() if ln.strip()]
    if not lines:
        return True
    if len(lines) <= 2:
        return True
    linkish = 0
    for ln in lines:
        if ln.startswith("http") or ln.endswith(":") or re.fullmatch(r"[A-Za-zÀ-ÿ'’/&\- ]{2,40}", ln.rstrip(":")):
            linkish += 1
    return linkish >= max(2, int(len(lines) * 0.75))


def build_az_parish_ocr_html(
    diocese: str,
    ocr_text: str,
    parish_links: list[tuple[str, str]],
) -> str:
    """Build A–Z parish sections with newsletter URL top-right (new tab)."""
    from ocr.convert_bulletin import render_markdown_lines

    entries = _load_parish_entries(diocese, parish_links)
    if not entries:
        return ""
    url_by_name = {name: url for name, url in parish_links}
    chunks = split_ocr_by_parish(ocr_text or "", entries)
    # split_ocr_by_parish() returns every chunk empty only when it found zero
    # parish-name markers anywhere in the text — i.e. OCR produced nothing
    # usable for the whole diocese, not just one parish having no notice.
    ocr_failed_whole_diocese = bool(entries) and not any(
        (chunks.get(key) or "").strip() for key, _ in entries
    )
    ordered = sorted(entries, key=lambda item: item[1].lower())
    sections: list[str] = []
    if ocr_failed_whole_diocese:
        sections.append(
            '<div class="ocr-failed-banner" role="alert">'
            "⚠️ The text version is not available this week — please use the original PDF above."
            "</div>"
        )
    for idx, (parish_key, display_name) in enumerate(ordered):
        url = url_by_name.get(display_name, "")
        raw_chunk = chunks.get(parish_key) or ""
        body_text = _strip_parish_title_lines(raw_chunk, display_name, url)
        if _chunk_looks_like_directory(body_text):
            body_text = ""
        stripe = "even" if idx % 2 == 0 else "odd"
        safe_key = html.escape(parish_key, quote=True)
        safe_name = html.escape(display_name)
        if url:
            safe_href = html.escape(url, quote=True)
            source = (
                f'<a class="parish-source" href="{safe_href}" target="_blank" '
                f'rel="noopener noreferrer" onclick="event.stopPropagation()">Newsletter</a>'
            )
        else:
            source = '<span class="parish-source muted">No newsletter URL</span>'
        if body_text.strip():
            body_html = "\n".join(render_markdown_lines(body_text.splitlines()))
            sections.append(
                f'<details class="parish-block parish-{stripe}" id="parish-{safe_key}">\n'
                f'  <summary class="parish-head">\n'
                f'    <span class="parish-name">{safe_name}</span>\n'
                f"    {source}\n"
                f"  </summary>\n"
                f'  <div class="parish-body">{body_html}</div>\n'
                f"</details>"
            )
        else:
            # Compact single-row empty parish (no tall open accordion).
            sections.append(
                f'<div class="parish-row-empty parish-{stripe}" id="parish-{safe_key}">\n'
                f'  <span class="parish-name">{safe_name}</span>\n'
                f'  <span class="parish-empty">No searchable text available this week.</span>\n'
                f"  {source}\n"
                f"</div>"
            )
    return "\n".join(sections)


_LEGACY_PARISH_DETAILS_RE = re.compile(
    r'<details class="parish-block[^"]*"[^>]*>\s*'
    r'<summary class="parish-head">\s*'
    r'<span class="parish-name">(.*?)</span>.*?'
    r"</summary>\s*"
    r'<div class="parish-body">(.*?)</div>\s*'
    r"</details>",
    re.DOTALL,
)


def _flatten_legacy_parish_accordions(fragment: str) -> str:
    """Backward-compat for already-generated pages.

    Pages regenerated from on-disk HTML (:func:`regenerate_viewer_from_existing`)
    extract their OCR fragment from whatever is already published — which,
    for anything built while the previous (collapsible per-parish
    ``<details>``) design was live, is already wrapped in that accordion
    markup. Flatten any such legacy sections into plain headings so the
    dropdown/collapse behaviour Frank objected to cannot resurface just
    because the source file predates this fix. Fresh OCR conversions never
    contain this markup, so this is a no-op for them.
    """

    def _replace(match: re.Match[str]) -> str:
        name, body = match.group(1), match.group(2)
        return f'<h2 class="b-title">{name}</h2>\n{body}'

    return _LEGACY_PARISH_DETAILS_RE.sub(_replace, fragment or "")


def _names_read_by_a_person(diocese: str, bulletin_date: str) -> dict[str, str]:
    """Names, as the diocese book gives them, of the parishes whose paper a person read for this Sunday (date ''), or whose
    earlier paper is for this Sunday too (with the date on its front)."""
    from harvester.keep_this_week import papers_for_this_sunday_too, read_papers

    config = DIOCESES.get(diocese)
    week = (bulletin_date or "")[:10]
    read = {**{key: "" for key in read_papers(week)}, **papers_for_this_sunday_too(week)} if config and week else {}
    if not read:
        return {}
    index = (DOCS_DIR / "mega_pdf" / Path(config.pdf_filename).name).with_suffix(".pages.json")
    try:
        rows = json.loads(index.read_text(encoding="utf-8")).get("parishes") or {}
    except (OSError, ValueError, AttributeError):
        return {}
    return {name: day for key, day in read.items() if key in rows and (name := str(rows[key].get("display_name") or ""))}


def _parish_page_spans(diocese: str) -> dict[str, tuple[int, int]]:
    """Display name -> ``(start, end)`` pages from the stitcher's page index."""
    config = DIOCESES.get(diocese)
    if not config:
        return {}
    stem = Path(config.pdf_filename).stem
    for folder in (DOCS_DIR / "mega_pdf", REPO_ROOT / "mega_pdf"):
        path = folder / f"{stem}.pages.json"
        if not path.is_file():
            continue
        try:
            index = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        spans: dict[str, tuple[int, int]] = {}
        for value in ((index or {}).get("parishes") or {}).values():
            if not isinstance(value, dict):
                continue
            start, end = value.get("start_page"), value.get("end_page")
            name = (value.get("display_name") or "").strip()
            if not name or not isinstance(start, int) or not isinstance(end, int):
                continue
            spans[name] = (start, max(start, end))
        if spans:
            return spans
    return {}


def prepare_ocr_fragment(
    diocese: str,
    ocr_fragment: str,
    parish_links: list[tuple[str, str]] | None = None,
    bulletin_date: str = "",
    *,
    parish_page_spans: dict[str, tuple[int, int]] | None = None,
) -> str:
    """Clean OCR HTML into one continuous, page-ordered scrollable document.

    This used to rebuild the text into collapsible per-parish ``<details>``
    accordion sections (see :func:`build_az_parish_ocr_html`, still kept for
    its own tests/possible future use). Frank asked for that dropdown
    behaviour to go — the OCR panel should read exactly like the original
    PDF, page by page, with no per-parish collapse. This keeps the natural
    page order from the OCR pipeline, inserts a visible parish name header
    and real section headings (see :mod:`ocr.bulletin_layout`), and only
    prepends a failure banner when OCR produced nothing usable at all for
    any known parish this week.
    """
    # The harvest Sunday is a ceiling only. It is not copied onto a masthead.
    cleaned = tighten_ocr_paragraphs(_flatten_legacy_parish_accordions(ocr_fragment or ""))
    entries = _load_parish_entries(diocese, parish_links or []) if parish_links else []
    url_by_name = {name: url for name, url in (parish_links or [])}
    structured = structure_ocr_html(
        cleaned,
        parish_entries=entries,
        bulletin_date=bulletin_date,
        parish_urls=url_by_name,
        parish_page_spans=(
            _parish_page_spans(diocese) if parish_page_spans is None else parish_page_spans
        ),
        seen_names=_names_read_by_a_person(diocese, bulletin_date),
    )
    if not parish_links or not entries:
        return structured
    plain = _fragment_to_plain_text(structured)
    chunks = split_ocr_by_parish(plain, entries)
    ocr_failed_whole_diocese = not any((chunks.get(key) or "").strip() for key, _ in entries)
    if not ocr_failed_whole_diocese:
        return structured
    banner = (
        '<div class="ocr-failed-banner" role="alert">'
        "⚠️ The text version is not available this week — please use the original PDF above."
        "</div>"
    )
    if "ocr-failed-banner" in structured:
        return structured
    return f"{banner}\n{structured}"


def _fragment_to_plain_text(ocr_fragment: str) -> str:
    text = ocr_fragment
    for _ in range(4):
        text = html.unescape(text)
    text = HTML_TAG_PATTERN.sub("\n", text)
    lines = [WHITESPACE_PATTERN.sub(" ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def _read_viewer_plain_text(path: Path) -> str:
    raw_html = path.read_text(encoding="utf-8")
    match = OCR_PANEL_PATTERN.search(raw_html)
    if not match:
        return ""
    return _fragment_to_plain_text(match.group(1))


def _find_previous_viewer_path(diocese: str, bulletin_date: str) -> Path | None:
    try:
        current_date = date.fromisoformat(bulletin_date)
    except ValueError:
        return None
    target = current_date - timedelta(days=7)
    for day_offset in [0, -1, 1, -2, 2, -3, 3]:
        candidate_date = target + timedelta(days=day_offset)
        if candidate_date == current_date:
            continue
        candidate_path = BULLETINS_DIR / f"{diocese}-{candidate_date.isoformat()}.html"
        if candidate_path.exists():
            return candidate_path
    return None


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.stem + "-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
            fh.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _update_bulletins_index(base_dir: Path, diocese: str, parish_key: str, last_updated: str) -> None:
    """Atomically update the per-diocese _index.json under *base_dir*."""
    index_path = base_dir / diocese / "_index.json"
    entries: dict[str, str] = {}
    if index_path.exists():
        try:
            raw = json.loads(index_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("entries"), dict):
                entries = raw["entries"]
        except Exception:
            entries = {}
    entries[parish_key] = last_updated
    _write_json(index_path, {"diocese": diocese, "entries": entries})


def _write_parish_reader_outputs(
    diocese: str,
    bulletin_date: str,
    ocr_text: str,
    parish_links: list[tuple[str, str]],
    *,
    mapped_parish_chunks: dict[str, str] | None = None,
) -> None:
    parish_entries = _load_parish_entries(diocese, parish_links)
    if not parish_entries:
        return

    previous_viewer_path = _find_previous_viewer_path(diocese, bulletin_date)
    if previous_viewer_path:
        previous_text = _read_viewer_plain_text(previous_viewer_path)
        prior_missing = False
    else:
        previous_text = ""
        prior_missing = True

    summaries_disabled = os.getenv("PARISH_AI_SUMMARIES_DISABLE", "").strip() == "1"
    if summaries_disabled:
        print("AI bulletin summaries disabled via PARISH_AI_SUMMARIES_DISABLE=1")

    mistral_api_key = os.getenv("MISTRAL_API_KEY")
    parish_chunks = (
        split_ocr_by_parish(ocr_text, parish_entries)
        if mapped_parish_chunks is None
        else mapped_parish_chunks
    )
    previous_chunks = (
        split_ocr_by_parish(previous_text, parish_entries) if previous_text else {}
    )

    for idx, (parish_key, parish_name) in enumerate(parish_entries):
        parish_ocr = parish_chunks.get(parish_key) or ""
        prev_parish_ocr = previous_chunks.get(parish_key) or ""

        if not parish_ocr.strip():
            summary_payload = {"bullets": None, "error": "parish_text_missing"}
        elif summaries_disabled:
            summary_payload = {"bullets": None, "error": "ai_summaries_disabled"}
        else:
            # Only pace real calls: with no key this slept 0.5 s for each of
            # ~1,300 parishes per OCR run (≈11 minutes) for nothing.
            if idx > 0 and (mistral_api_key or "").strip():
                time.sleep(0.5)
            summary_result = summarise_bulletin(parish_ocr, parish_name, mistral_api_key)
            if summary_result is None:
                missing_api_key = not (mistral_api_key or "").strip()
                if missing_api_key:
                    error_reason = "missing_mistral_api_key"
                else:
                    error_reason = "summary_generation_failed"
                summary_payload = {"bullets": None, "error": error_reason}
            else:
                summary_payload = summary_result

        _write_json(SUMMARIES_DIR / diocese / f"{parish_key}.json", summary_payload)
        _update_bulletins_index(SUMMARIES_DIR, diocese, parish_key, bulletin_date)

        if prior_missing or not prev_parish_ocr.strip() or not parish_ocr.strip():
            diff_payload = {
                "added_lines": [],
                "removed_lines": [],
                "kept_count": 0,
                "note": "no_prior_bulletin_found" if parish_ocr.strip() else "parish_text_missing",
            }
        else:
            diff_payload = diff_bulletins(parish_ocr, prev_parish_ocr)
        _write_json(DIFFS_DIR / diocese / f"{parish_key}.json", diff_payload)
        _update_bulletins_index(DIFFS_DIR, diocese, parish_key, bulletin_date)

        text_sha = source_text_sha(parish_ocr) if parish_ocr.strip() else None
        saved = load_saved_events(REPO_ROOT, diocese, parish_key)
        if text_sha and reusable_saved_events(saved, bulletin_date, text_sha):
            # Same week, same text as the saved list: no AI call (saves the
            # free daily allowance for OCR of scanned pages).
            continue
        events, provider, error = (
            extract_events_with_status(parish_ocr, parish_name, parish_key, diocese)
            if parish_ocr.strip() else ([], None, "parish_text_missing")
        )
        if keep_saved_events_on_outage(saved, bulletin_date, error):
            print(f"[events_extractor] {parish_key}: no AI answered — kept this week's saved events.")
            continue
        write_events_json(
            events=events,
            parish_key=parish_key,
            parish_name=parish_name,
            diocese=diocese,
            bulletin_date=bulletin_date,
            ai_provider=provider,
            error=error,
            repo_root=REPO_ROOT,
            source_text_sha=text_sha,
        )

def render_parish_link_grid(
    parish_links: list[tuple[str, str]],
    internal_hrefs: dict[str, str] | None = None,
    diocese: str | None = None,
) -> str:
    """Searchable A–Z parish link grid — shared by every canonical viewer page.

    *internal_hrefs* optionally maps a normalised parish name (see
    :func:`_normalise_name`) to this diocese's own per-parish bulletin page
    (see :mod:`ocr.parish_pages`). When present, the parish name links to that
    bulletin page only (no separate external "Site" link). Parishes without a
    generated page keep the external bulletin URL as the name link.

    Every parish name opens in a new tab.
    """
    if not parish_links:
        return '<p class="empty-state">No parish newsletter links yet.</p>'
    sorted_links = collapse_named_links(list(parish_links), diocese=diocese)
    internal_hrefs = internal_hrefs or {}
    items = []
    seen: set[str] = set()
    blank = 'target="_blank" rel="noopener noreferrer"'
    for name, url in sorted_links:
        key = _normalise_name(name)
        if not key or key in seen:
            continue
        seen.add(key)
        name_key = html.escape(name.lower(), quote=True)
        safe_name = html.escape(name)
        href = lookup_internal_href(name, internal_hrefs) or url
        safe_href = html.escape(href, quote=True)
        items.append(
            f'<li class="parish-item" data-name="{name_key}">'
            f'<a class="parish-link" href="{safe_href}" {blank}>{safe_name}</a></li>'
        )
    return (
        '<div id="parish-empty" class="empty-state" hidden>No matching parishes found.</div>'
        f'<ul id="parish-grid" class="parish-grid">{"".join(items)}</ul>'
    )


def _short_name(display_name: str) -> str:
    """'Raphoe Diocese' -> 'Raphoe'; 'Down and Connor' -> 'Down & Connor'."""
    short = (display_name or "").replace(" Diocese", "").strip() or (display_name or "")
    return "Down & Connor" if short == "Down and Connor" else short


def _diocese_label(display_name: str) -> str:
    return display_name.replace(" Diocese", "").upper()


def format_uk_date(iso_date: str) -> str:
    match = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", str(iso_date or "").strip())
    if not match:
        return str(iso_date or "").strip()
    return f"{match.group(3)}/{match.group(2)}/{match.group(1)}"


def render_ocr_standalone_page(
    config: DioceseConfig,
    bulletin_date: str,
    ocr_fragment: str,
    viewer_href: str,
) -> str:
    """Mobile-friendly OCR-only page for opening bulletin text in a new tab."""
    diocese_label = _diocese_label(config.display_name)
    uk_bulletin_date = html.escape(format_uk_date(bulletin_date))
    title_date = f" — {uk_bulletin_date}" if uk_bulletin_date else ""
    line_date = f" · {uk_bulletin_date}" if uk_bulletin_date else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5" />
  <title>{html.escape(config.display_name)} text version{title_date}</title>
  {favicon_link_tags()}
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
      background: {OCR_PAPER};
      color: {OCR_INK};
      line-height: {OCR_LINE_HEIGHT};
      font-size: {OCR_BASE_SIZE};
      -webkit-text-size-adjust: 100%;
      text-size-adjust: 100%;
      overflow-x: hidden;
    }}
    a {{ color: {TEAL}; text-decoration: underline; font-weight: 600; }}
    .page {{
      max-width: {OCR_MEASURE};
      margin: 0 auto;
      padding: 14px 18px 40px;
    }}
    .top {{
      display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between;
      gap: 8px 14px;
      margin-bottom: 12px;
    }}
    .top-left {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px 14px; }}
    .back-link {{
      font-size: 0.9rem; font-weight: 700;
      color: {DEEP_TEAL}; text-decoration: none;
    }}
    .title-line {{
      font-size: 1rem; font-weight: 700; color: {OCR_INK};
    }}
    .font-size-controls {{ display: none; }}
    {sticky_search_css(OCR_PAPER)}
    {scroll_top_css()}
    .ocr-zoom-bar {{
      display: flex; justify-content: center; align-items: center; gap: 8px;
      margin: 0 0 10px; padding: 6px 10px;
      background: rgba(255, 255, 255, 0.92);
      border: 1px solid #d4ddd9; border-radius: 8px;
    }}
    .ocr-zoom-bar button {{
      min-width: 40px; min-height: 40px; border: 1px solid {TEAL}; border-radius: 6px;
      background: #fff; color: {TEAL}; font-weight: 700; font-size: 1.1rem; cursor: pointer;
      line-height: 1;
    }}
    .ocr-zoom-pct {{
      min-width: 3.25rem; text-align: center; font-weight: 700; font-size: 0.9rem; color: {DEEP_TEAL};
    }}
    .ocr-zoom-hint {{ display: none; font-size: 0.75rem; color: #5a6a68; }}
    @media (pointer: coarse) {{ .ocr-zoom-hint {{ display: inline; margin-left: 4px; }} }}
    {ocr_reading_css(".ocr-body")}
    .ocr-body {{
      padding: 4px 2px 8px;
    }}
    .search-panel {{
      margin: 0 0 12px;
      border: 1px solid #d4ddd9;
      border-radius: 8px;
      padding: 10px 12px;
      background: rgba(255, 255, 255, 0.85);
    }}
    .search-panel .ocr-search-bar {{ margin-bottom: 6px; }}
    .ocr-search-bar {{ position: relative; margin-bottom: 6px; }}
    .search-input {{
      width: 100%; min-height: 44px; border: 1px solid #c9d4cf; border-radius: 8px;
      padding: 8px 36px 8px 12px; font-size: 1rem;
      color: {OCR_INK}; background: #fff;
    }}
    .search-clear {{ position: absolute; right: 6px; top: 50%; transform: translateY(-50%); width: 32px; height: 32px; border: 0; background: transparent; color: #5a6a68; font-size: 1.1rem; cursor: pointer; }}
    .search-clear[hidden] {{ display: none; }}
    .ocr-search-tools {{
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
      flex-wrap: wrap;
    }}
    .ocr-search-tools button {{
      border: 1px solid {TEAL}; border-radius: 6px; background: #fff; color: {TEAL};
      font-weight: 600; min-height: 40px; padding: 6px 12px; cursor: pointer; font-size: 0.9rem;
    }}
    .ocr-search-tools button:disabled {{ color: #999; border-color: #d4ddd9; cursor: not-allowed; }}
    .match-count {{ color: #5a6a68; font-size: 0.85rem; font-weight: 600; }}
    .note-box {{
      margin-top: 18px;
      color: #5a6a68;
      font-weight: 400;
      font-size: 0.85rem;
      line-height: 1.5;
      padding: 0;
    }}
    .ocr-failed-banner {{
      margin: 12px 0;
      padding: 12px 14px;
      background: #fff4df;
      border: 1px solid #f5d08d;
      border-radius: 8px;
      color: #713f12;
      font-weight: 600;
      font-size: 0.9rem;
      line-height: 1.45;
    }}
    body.embed-mode .top {{ display: none !important; }}
    body.embed-mode .page {{ padding-top: 8px; }}
    @media (max-width: 600px) {{
      .page {{ padding: 12px 14px 32px; }}
      .ocr-search-tools button {{ min-height: 48px; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <div class="top" id="ocr-top">
      <div class="top-left">
        <a class="back-link" href="{html.escape(viewer_href, quote=True)}">← Viewer</a>
        <span class="title-line">{html.escape(diocese_label)} text version{line_date}</span>
      </div>
    </div>
    <div class="ocr-sticky-chrome">
    <div class="ocr-zoom-bar" role="group" aria-label="Text zoom">
      <button type="button" data-ocr-zoom="-1" aria-label="Zoom out">−</button>
      <span class="ocr-zoom-pct" id="ocr-zoom-pct">100%</span>
      <button type="button" data-ocr-zoom="1" aria-label="Zoom in">+</button>
      <span class="ocr-zoom-hint">or pinch to zoom</span>
    </div>
    <div class="search-panel" role="search">
      <div class="ocr-search-bar">
        <input id="ocr-search" class="search-input" type="search" placeholder="Search text (mass, bingo, parish…)" aria-label="Search bulletin text" />
        <button id="clear-search" class="search-clear" type="button" aria-label="Clear search" hidden>×</button>
      </div>
      <div class="ocr-search-tools">
        <span id="ocr-match-count" class="match-count">0 matches</span>
        <div>
          <button id="ocr-prev" type="button" disabled>← Prev</button>
          <button id="ocr-next" type="button" disabled>Next →</button>
        </div>
      </div>
    </div>
    </div>
    <div class="ocr-body" id="ocr-text">{ocr_fragment}</div>
    <p class="note-box">Made automatically from the newsletter PDF. Irish (Gaeilge) and English preserved as printed. Check mass times and names against the original PDF.</p>
  </div>
  <script>
    (function () {{
      try {{
        if (new URLSearchParams(window.location.search).get('embed') === '1') {{
          document.body.classList.add('embed-mode');
        }}
      }} catch (e) {{}}
    }})();
    (function () {{
      var KEY = 'ph_ocr_scale';
      var percents = [75, 85, 100, 115, 130, 150, 175, 200];
      var root = document.getElementById('ocr-text');
      var label = document.getElementById('ocr-zoom-pct');
      if (!root) return;
      function apply(pct) {{
        root.style.setProperty('--ocr-scale', String(pct / 100));
        if (label) label.textContent = pct + '%';
        try {{ localStorage.setItem(KEY, String(pct)); }} catch (e) {{}}
      }}
      var saved = 100;
      try {{
        var raw = localStorage.getItem(KEY);
        if (raw) {{
          var n = parseFloat(raw);
          if (n > 0 && n < 3) saved = Math.round(n * 100);
          else if (n >= 50 && n <= 250) saved = Math.round(n);
        }}
      }} catch (e) {{}}
      if (percents.indexOf(saved) < 0) {{
        saved = percents.reduce(function (best, p) {{
          return Math.abs(p - saved) < Math.abs(best - saved) ? p : best;
        }}, 100);
      }}
      apply(saved);
      document.querySelectorAll('[data-ocr-zoom]').forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          var dir = parseInt(btn.getAttribute('data-ocr-zoom'), 10) || 0;
          var idx = percents.indexOf(saved);
          if (idx < 0) idx = percents.indexOf(100);
          idx = Math.max(0, Math.min(percents.length - 1, idx + dir));
          saved = percents[idx];
          apply(saved);
        }});
      }});
    }})();
    (function () {{
      const ocrRoot = document.getElementById('ocr-text');
      const ocrSearch = document.getElementById('ocr-search');
      const clearSearch = document.getElementById('clear-search');
      const matchCount = document.getElementById('ocr-match-count');
      const prevMatchBtn = document.getElementById('ocr-prev');
      const nextMatchBtn = document.getElementById('ocr-next');
      if (!ocrRoot || !ocrSearch) return;
      const originalHtml = ocrRoot.innerHTML;
      let ocrMatches = [];
      let currentMatchIndex = -1;
      function escapeRegExp(text) {{
        return text.replace(/[.*+?^${{}}()|[\\]\\\\]/g, '\\\\$&');
      }}
      function scrollToMatch(idx) {{
        if (!ocrMatches.length || idx < 0 || idx >= ocrMatches.length) return;
        ocrMatches.forEach((mark) => mark.classList.remove('search-active'));
        ocrMatches[idx].classList.add('search-active');
        ocrMatches[idx].scrollIntoView({{ behavior: 'smooth', block: 'start' }});
      }}
      function updateMatchUi() {{
        const total = ocrMatches.length;
        if (!total) {{
          matchCount.textContent = '0 matches';
          prevMatchBtn.disabled = true;
          nextMatchBtn.disabled = true;
          return;
        }}
        matchCount.textContent = `${{currentMatchIndex + 1}} of ${{total}} matches`;
        prevMatchBtn.disabled = false;
        nextMatchBtn.disabled = false;
      }}
      function applySearch(query) {{
        ocrRoot.innerHTML = originalHtml;
        ocrMatches = [];
        currentMatchIndex = -1;
        if (!query) {{
          clearSearch.hidden = true;
          updateMatchUi();
          return;
        }}
        clearSearch.hidden = false;
        const regex = new RegExp(escapeRegExp(query), 'gi');
        const walker = document.createTreeWalker(ocrRoot, NodeFilter.SHOW_TEXT, null);
        const nodes = [];
        while (walker.nextNode()) {{
          const node = walker.currentNode;
          if (node.parentElement && node.parentElement.tagName !== 'MARK' && node.nodeValue.trim()) nodes.push(node);
        }}
        nodes.forEach((node) => {{
          const text = node.nodeValue;
          regex.lastIndex = 0;
          if (!regex.test(text)) return;
          regex.lastIndex = 0;
          const fragment = document.createDocumentFragment();
          let lastIndex = 0;
          let match;
          while ((match = regex.exec(text)) !== null) {{
            if (match.index > lastIndex) fragment.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
            const mark = document.createElement('mark');
            mark.textContent = match[0];
            fragment.appendChild(mark);
            ocrMatches.push(mark);
            lastIndex = match.index + match[0].length;
          }}
          if (lastIndex < text.length) fragment.appendChild(document.createTextNode(text.slice(lastIndex)));
          node.parentNode.replaceChild(fragment, node);
        }});
        ocrRoot.querySelectorAll('details.parish-block').forEach((details) => {{
          details.open = Boolean(details.querySelector('mark'));
        }});
        if (ocrMatches.length) {{
          currentMatchIndex = 0;
          scrollToMatch(currentMatchIndex);
        }}
        updateMatchUi();
      }}
      ocrSearch.addEventListener('input', (e) => applySearch(e.target.value.trim()));
      clearSearch.addEventListener('click', () => {{ ocrSearch.value = ''; applySearch(''); ocrSearch.focus(); }});
      prevMatchBtn.addEventListener('click', () => {{
        if (!ocrMatches.length) return;
        currentMatchIndex = (currentMatchIndex - 1 + ocrMatches.length) % ocrMatches.length;
        updateMatchUi();
        scrollToMatch(currentMatchIndex);
      }});
      nextMatchBtn.addEventListener('click', () => {{
        if (!ocrMatches.length) return;
        currentMatchIndex = (currentMatchIndex + 1) % ocrMatches.length;
        updateMatchUi();
        scrollToMatch(currentMatchIndex);
      }});
      ocrSearch.addEventListener('keydown', (e) => {{
        if (e.key === 'Enter' && ocrMatches.length) {{
          e.preventDefault();
          currentMatchIndex = (currentMatchIndex + 1) % ocrMatches.length;
          updateMatchUi();
          scrollToMatch(currentMatchIndex);
        }}
      }});
    }})();
    {sticky_search_js()}
    {scroll_top_js()}
  </script>
  {scroll_top_html()}
</body>
</html>
"""


def mega_pdf_week_query(week: str) -> str:
    """ISO week stamp so phones do not keep last week's mega at the same URL."""
    raw = (week or "").strip()
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", raw):
        day, month, year = raw.split("/")
        raw = f"{year}-{month}-{day}"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        return ""
    return f"d={raw}"


def mega_pdf_harvest_query(harvested_at: str) -> str:
    """Harvest clock stamp so a same-week re-run is a new URL on phones."""
    raw = (harvested_at or "").strip()
    match = re.match(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", raw)
    if not match:
        return ""
    return (
        f"h={match.group(1)}{match.group(2)}{match.group(3)}"
        f"T{match.group(4)}{match.group(5)}"
    )


def with_mega_pdf_week(url: str, week: str, harvested_at: str = "") -> str:
    """Append ?d=YYYY-MM-DD and ?h=harvest-time to a mega PDF href."""
    href = (url or "").strip()
    if not href or "mega_bulletin.pdf" not in href.split("?", 1)[0]:
        return href
    week_q = mega_pdf_week_query(week)
    harvest_q = mega_pdf_harvest_query(harvested_at)
    if week_q and not re.search(r"[?&]d=\d{4}-\d{2}-\d{2}(?:&|$)", href):
        href = f"{href}{'&' if '?' in href else '?'}{week_q}"
    if harvest_q:
        if re.search(r"[?&]h=\d{8}T\d{4}(?:&|$)", href):
            href = re.sub(r"([?&])h=\d{8}T\d{4}", rf"\1{harvest_q}", href, count=1)
        else:
            href = f"{href}{'&' if '?' in href else '?'}{harvest_q}"
    return href


def parish_status_generated_at() -> str:
    path = REPO_ROOT / "parishes" / "parish_status.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    if not isinstance(payload, dict):
        return ""
    return str(payload.get("generated_at") or "")


def _pdf_href(config: DioceseConfig, bulletin_date: str = "") -> str:
    return with_mega_pdf_week(
        f"../mega_pdf/{config.pdf_filename}",
        bulletin_date,
        harvested_at=parish_status_generated_at(),
    )


def _ocr_standalone_href(config: DioceseConfig, bulletin_date: str) -> str:
    return f"{config.key}-{bulletin_date}-ocr.html"


def _pdf_standalone_href(config: DioceseConfig, bulletin_date: str) -> str:
    return f"{config.key}-{bulletin_date}-pdf.html"


def prefers_native_pdf_js() -> str:
    """Detect phones/tablets where PDF-in-iframe usually shows a broken icon."""
    return """
      function prefersNativePdf() {
        var ua = navigator.userAgent || '';
        if (/Android/i.test(ua)) return true;
        if (/iPhone|iPod/i.test(ua)) return true;
        if (/iPad/i.test(ua)) return true;
        // iPadOS 13+ may report as Macintosh with touch points.
        if (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1) return true;
        return false;
      }
"""


PDF_INPAGE_VIEWER_VERSION = "20261130a"
PDF_INPAGE_VIEWER_SRC = f"/assets/pdf-inpage-viewer.js?v={PDF_INPAGE_VIEWER_VERSION}"


def pdf_first_page_preview_href(pdf_href: str) -> str:
    """Sibling phone-width JPEG of mega page 1 (``…_mega_bulletin_p1.jpg``)."""
    if "mega_bulletin.pdf" not in pdf_href:
        return ""
    return pdf_href.replace("mega_bulletin.pdf", "mega_bulletin_p1.jpg", 1)


def pdf_download_filename(pdf_href: str) -> str:
    name = (pdf_href or "").split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]
    return name if name.lower().endswith(".pdf") else "bulletin.pdf"


def pdf_first_page_preload_tag(pdf_href: str) -> str:
    preview = pdf_first_page_preview_href(pdf_href)
    if not preview:
        return ""
    return f'<link rel="preload" href="{html.escape(preview, quote=True)}" as="image">'


def pdf_iframe_tag(pdf_href: str, *, title: str, css_class: str | None = None) -> str:
    """Keep the iframe box. Do not set src — the browser would start a full
    PDF download before PDF.js runs (double pull; ~28s phone LCP)."""
    safe = html.escape(pdf_href, quote=True)
    safe_title = html.escape(title)
    cls = f' class="{html.escape(css_class, quote=True)}"' if css_class else ""
    return f'<iframe{cls} data-pdf-url="{safe}" title="{safe_title} bulletin PDF"></iframe>'


def desktop_viewer_height_lock_css() -> str:
    """Give every desktop-sized window the locked 850px boxes, not just ≥1025px.

    The 450px tablet/phone lock is written as ``max-width: 1024px``, which
    swallows real desktops: a half-screen browser window, Windows display
    scaling and browser zoom all report a CSS width under 1024px, so a mouse
    reader on a 960px-wide window was handed the 450px phone box. Anything
    wider than the phone layout (700px) and taller than a phone in landscape
    (500px) is a desktop reader and keeps 850px. Phones stay 450px in both
    orientations. Comes last so it beats the ``max-width: 1024px`` lock.
    """
    return """
    @media (min-width: 701px) and (min-height: 501px) {
      .pdf-frame-wrap,
      .pdf-standalone-shell,
      .pdf-frame-wrap.is-native-pdf,
      .pdf-standalone-shell.is-native-pdf,
      body.is-native-pdf .pdf-standalone-shell,
      .pdf-inpage-viewer,
      .pdf-mobile-fallback {
        height: 850px !important;
        min-height: 850px !important;
        max-height: 850px !important;
        overflow: hidden !important;
      }
      .pdf-inpage-pages,
      #ocr-panel,
      .pdf-frame-wrap iframe,
      .pdf-standalone-shell iframe.pdf-frame {
        height: 850px !important;
        min-height: 850px !important;
        max-height: 850px !important;
        overflow: auto !important;
        overflow-y: auto !important;
      }
      /* `overflow: auto` above resets both axes, so re-hide the horizontal one:
         a single stray PDF link annotation off the right edge of a page used to
         give the whole box a horizontal scrollbar. */
      .pdf-inpage-pages { overflow-x: hidden !important; }
      /* Nothing to enlarge — the box is already the locked 850px. */
      .az-expand { display: none; }
    }
""" + PAGE_SHAPED_VIEWER_CSS


# 11/12/2026 (Frank): the PDF and text boxes are as tall as a printed page
# (A4 shape, width x 1.41) on every screen, so a bulletin page reads in
# comfort. Comes last and beats the fixed 850px / 450px locks above.
PAGE_SHAPED_VIEWER_CSS = """
    html body .pdf-frame-wrap,html body .pdf-standalone-shell,html body .pdf-frame-wrap.is-native-pdf,html body .pdf-standalone-shell.is-native-pdf,html body.is-native-pdf .pdf-standalone-shell,html body .pdf-inpage-viewer,html body .pdf-mobile-fallback,html body #panel-pdf.az-expanded .pdf-inpage-viewer{height:auto!important;min-height:0!important;max-height:none!important}
    html body .pdf-inpage-pages,html body #panel-pdf.az-expanded .pdf-inpage-pages{height:auto!important;min-height:450px!important;max-height:none!important;aspect-ratio:210/305}
    html body #ocr-panel,html body #panel-ocr.az-expanded #ocr-panel{height:auto!important;min-height:450px!important;max-height:none!important;aspect-ratio:210/297}
    html body .az-expand{display:none!important}
    
"""


def pdf_inpage_viewer_css() -> str:
    """Hide the raw-PDF iframe on every device; show stacked PDF.js pages.

    The VISIBLE gray box is ``.pdf-inpage-pages`` (iframe is display:none).
    Desktop: locked 850px tall (height + min-height + max-height). Extra
    pages scroll INSIDE the box (overflow: auto). Never grow with the document.
    Never use viewport-height clipping.
    Tablet/phone (max-width 1024px): locked 450px, same inner scroll — then
    :func:`desktop_viewer_height_lock_css` hands 850px back to any window that
    is desktop-sized but narrower than 1025px.
    """
    return f"""
    .pdf-inpage-viewer,
    .pdf-mobile-fallback {{
      display: flex !important;
      flex-direction: column;
      height: 850px;
      min-height: 850px;
      max-height: 850px;
      overflow: hidden;
      flex: 1 1 auto;
      background: #3a3f42;
      color: #e8eeed;
      border: 1px solid #c9d4d3;
      box-sizing: border-box;
    }}
    .pdf-inpage-toolbar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: flex-start;
      gap: 8px;
      padding: 8px 10px;
      background: {DEEP_TEAL};
      color: #fff;
      flex: 0 0 auto;
    }}
    /* Open PDF (left) / Download (right) buttons; same rules as the
       pp-pdf-toolbar-style block that pdf-inpage-viewer.js injects. */
    .pdf-inpage-toolbar .pdf-inpage-backup{{display:flex;flex-wrap:nowrap;align-items:center;justify-content:space-between;gap:8px;width:100%}}
    html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-open-newtab,html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-force-download{{display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-width:44px;min-height:44px;padding:8px 18px;background:#166678;color:#fff;border:2px solid #fff;border-radius:8px;font-weight:700;font-size:1rem;line-height:1.2;text-decoration:none;white-space:nowrap;cursor:pointer}}
    html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-open-newtab:hover,html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-force-download:hover{{background:#fff;color:#166678}}
    html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-open-newtab:focus-visible,html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-force-download:focus-visible{{outline:3px solid #ffd89a;outline-offset:2px}}
    .pdf-inpage-status {{ padding: 10px 12px; background: #166678; color: #fff; font-size: 0.9rem; }}
    html body .pdf-inpage-viewer .pdf-inpage-status{{background:#166678;color:#fff;border-top:1px solid rgba(255,255,255,.2)}}
    html body .pdf-inpage-viewer .pdf-inpage-status.is-error{{background:#ffd89a;color:#3b1f00;border-top-color:#8a5a00}}
    .pdf-inpage-pages {{
      box-sizing: border-box;
      flex: 0 0 auto;
      height: 850px;
      min-height: 850px;
      max-height: 850px;
      overflow: auto;
      overflow-y: auto;
      overflow-x: hidden;
      /* Reserve the scrollbar gutter from the first paint. Without it the
         first page is sized to the full width, the vertical scrollbar then
         appears, and the page is suddenly ~16px too wide — a horizontal
         scrollbar under a strip of the bulletin. */
      scrollbar-gutter: stable;
      background: #525659;
      padding: 8px 0 16px;
    }}
    #ocr-panel {{
      box-sizing: border-box;
      height: 850px;
      min-height: 850px;
      max-height: 850px;
      overflow: auto;
      overflow-y: auto;
    }}
    .pdf-inpage-page-slot {{
      margin: 0 auto 10px;
      background: #3a3f42;
      min-height: 180px;
      max-width: 100%;
      position: relative;
    }}
    .pdf-inpage-page-slot canvas {{ display: block; width: 100%; height: auto; background: #fff; }}
    .pdf-first-preview {{ display: block; width: 100%; height: auto; background: #fff; }}
    /* `overflow: hidden` clips a link annotation whose PDF rect lands off the
       page — one of those used to stretch the box's scrollWidth to 2988px. */
    .pdf-link-layer {{
      position: absolute; left: 0; top: 0; width: 100%; height: 100%;
      overflow: hidden; pointer-events: none;
    }}
    .pdf-annot-link {{
      position: absolute; z-index: 2; pointer-events: auto;
      background: rgba(26, 107, 107, 0.08); border-radius: 2px;
    }}
    .pdf-frame-wrap,
    .pdf-standalone-shell {{
      display: flex;
      flex-direction: column;
      height: 850px;
      min-height: 850px;
      max-height: 850px;
      overflow: hidden;
      border: 1px solid #c9d4d3;
      box-sizing: border-box;
    }}
    .pdf-frame-wrap iframe,
    .pdf-standalone-shell iframe.pdf-frame,
    body.is-native-pdf iframe.pdf-frame {{
      display: none !important;
      height: 850px;
      min-height: 850px;
      max-height: 850px;
    }}
    .pdf-frame-wrap.is-native-pdf,
    .pdf-standalone-shell.is-native-pdf,
    body.is-native-pdf .pdf-standalone-shell {{
      display: flex;
      flex-direction: column;
      height: 850px !important;
      min-height: 850px !important;
      max-height: 850px !important;
      overflow: hidden !important;
      background: #3a3f42;
    }}
    @media (max-width: 1024px) {{
      .pdf-frame-wrap,
      .pdf-standalone-shell,
      .pdf-frame-wrap.is-native-pdf,
      .pdf-standalone-shell.is-native-pdf,
      body.is-native-pdf .pdf-standalone-shell {{
        height: 450px !important;
        min-height: 450px !important;
        max-height: 450px !important;
        overflow: hidden !important;
        display: flex;
        flex-direction: column;
        background: #3a3f42;
      }}
      .pdf-inpage-viewer,
      .pdf-mobile-fallback {{
        height: 450px !important;
        min-height: 450px !important;
        max-height: 450px !important;
        overflow: hidden !important;
      }}
      .pdf-inpage-pages,
      #ocr-panel,
      .pdf-frame-wrap iframe,
      .pdf-standalone-shell iframe.pdf-frame {{
        height: 450px !important;
        min-height: 450px !important;
        max-height: 450px !important;
        overflow: auto !important;
        overflow-y: auto !important;
      }}
      .pdf-inpage-pages {{ overflow-x: hidden !important; }}
      .pdf-inpage-page-slot {{ max-width: 100%; }}
      .pdf-frame-wrap iframe,
      .pdf-standalone-shell iframe.pdf-frame {{
        display: none !important;
      }}
    }}
{desktop_viewer_height_lock_css()}"""


def pdf_inpage_viewer_html(pdf_href: str) -> str:
    """In-page PDF.js host. Visible on desktop and phones.

    Open PDF / Download stay as backup. No Page X of Y navigator.
    Do not use the HTML ``hidden`` attribute — browsers apply
    ``[hidden] {{ display: none !important }}`` which fights flex layout.
    """
    safe = html.escape(pdf_href, quote=True)
    preview = pdf_first_page_preview_href(pdf_href)
    preview_attr = f' data-pdf-preview="{html.escape(preview, quote=True)}"' if preview else ""
    preview_img = ""
    if preview:
        safe_preview = html.escape(preview, quote=True)
        preview_img = (
            f'<div class="pdf-inpage-page-slot" data-page="1">'
            f'<img class="pdf-first-preview" src="{safe_preview}" alt="" style="display:block;width:100%;height:auto">'
            f"</div>"
        )
    backup_buttons = ""
    if str(pdf_href or "").strip():  # no PDF, no buttons (never href="")
        backup_buttons = (
            '<div class="pdf-inpage-backup">\n'
            f'              <a class="pdf-open-newtab" href="{safe}" target="_blank" rel="noopener noreferrer">Open PDF</a>\n'
            f'              <a class="pdf-force-download" href="{safe}" download="{html.escape(pdf_download_filename(pdf_href), quote=True)}">Download</a>\n'
            '            </div>'
        )
    return f"""
        <div class="pdf-inpage-viewer pdf-mobile-fallback" id="pdf-inpage-viewer" data-pdf-src="{safe}"{preview_attr}>
          <div class="pdf-inpage-toolbar">
            {backup_buttons}
          </div>
          <div class="pdf-inpage-status">Loading PDF… This file can take a few moments to open.</div>
          <div class="pdf-inpage-pages" role="document" aria-label="Bulletin PDF pages">{preview_img}</div>
        </div>"""


def pdf_inpage_viewer_boot_js() -> str:
    """Always load the stacked PDF.js viewer; hide the native iframe."""
    return f"""
    (function () {{
      function activateWrap(wrap) {{
        if (!wrap) return;
        wrap.classList.add('is-native-pdf');
        var iframe = wrap.querySelector('iframe');
        if (iframe) {{
          iframe.setAttribute('hidden', '');
          try {{ iframe.removeAttribute('src'); }} catch (e) {{}}
        }}
      }}

      document.querySelectorAll('.pdf-frame-wrap').forEach(activateWrap);

      var standalone = document.querySelector('iframe.pdf-frame');
      if (standalone && !standalone.closest('.pdf-frame-wrap')) {{
        document.body.classList.add('is-native-pdf');
        standalone.setAttribute('hidden', '');
        try {{ standalone.removeAttribute('src'); }} catch (e) {{}}
      }}

      if (!document.querySelector('script[src="{PDF_INPAGE_VIEWER_SRC}"]')) {{
        var s = document.createElement('script');
        s.src = '{PDF_INPAGE_VIEWER_SRC}';
        s.defer = true;
        document.head.appendChild(s);
      }}
    }})();
"""


def pdf_mobile_fallback_css() -> str:
    """Back-compat alias — mobile path is now the in-page PDF.js viewer."""
    return pdf_inpage_viewer_css()


def pdf_mobile_fallback_html(pdf_href: str) -> str:
    """Back-compat alias — mobile path is now the in-page PDF.js viewer."""
    return pdf_inpage_viewer_html(pdf_href)


def pdf_mobile_fallback_boot_js() -> str:
    """Back-compat alias — mobile path is now the in-page PDF.js viewer."""
    return pdf_inpage_viewer_boot_js()



def render_viewer_page(config: DioceseConfig, bulletin_date: str, page_count: int, ocr_fragment: str, parish_links: list[tuple[str, str]]) -> str:
    """Dated bulletin-archive viewer page (docs/bulletins/{diocese}-{date}.html).

    Thin wrapper around :func:`render_bulletin_viewer_shell`, the single
    canonical viewer design shared with the per-diocese "current" pages
    rendered by ``harvester.page_renderer.render_diocese_raphoe_page``.
    """
    diocese_label = _diocese_label(config.display_name)
    uk_bulletin_date = format_uk_date(bulletin_date)
    return render_bulletin_viewer_shell(
        page_title=f"{_short_name(config.display_name)} parish newsletters – {uk_bulletin_date} | Parish Press",
        diocese_label=diocese_label,
        display_name=config.display_name,
        headline=f"{_short_name(config.display_name)} parish newsletters",
        meta_line=f"Generated for {uk_bulletin_date}.",
        back_href="index.html",
        back_label="← Back to bulletin archive",
        pdf_href=_pdf_href(config, bulletin_date),
        pdf_download_href=_pdf_href(config, bulletin_date),
        pdf_standalone_href=_pdf_standalone_href(config, bulletin_date),
        ocr_standalone_href=_ocr_standalone_href(config, bulletin_date),
        ocr_fragment=ocr_fragment,
        parish_section_heading=f"{diocese_label} parishes: newsletter links",
        parish_links_html=render_parish_link_grid(parish_links, diocese=config.key),
        az_names=[name for name, _url in collapse_named_links(list(parish_links), diocese=config.key)],
    )


def render_pdf_standalone_page(config: DioceseConfig, bulletin_date: str, pdf_href: str, viewer_href: str) -> str:
    """Distraction-free, chrome-free full-page PDF view — mirrors render_ocr_standalone_page."""
    diocese_label = _diocese_label(config.display_name)
    uk_bulletin_date = html.escape(format_uk_date(bulletin_date))
    title_date = f" — {uk_bulletin_date}" if uk_bulletin_date else ""
    line_date = f" · {uk_bulletin_date}" if uk_bulletin_date else ""
    safe_pdf = html.escape(pdf_href, quote=True)
    open_pdf_link = f'<a class="download-link" href="{safe_pdf}">Open PDF</a>' if str(pdf_href or "").strip() else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(config.display_name)} PDF{title_date}</title>
  {favicon_link_tags()}
  {pdf_first_page_preload_tag(pdf_href)}
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{ height: 100%; }}
    body {{
      font-family: "Segoe UI", system-ui, sans-serif;
      background: #525659;
      color: {TEXT};
      display: flex;
      flex-direction: column;
    }}
    .top {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px 14px;
      padding: 8px 12px;
      background: #fff;
      border-bottom: 1px solid #d6ecea;
    }}
    .top-left {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px 14px; }}
    .back-link {{ font-weight: 700; color: {TEAL}; text-decoration: none; font-size: 0.9rem; }}
    .title-line {{ font-weight: 700; font-size: 0.9rem; color: {TEXT}; }}
    .download-link {{ font-weight: 700; color: {TEAL}; text-decoration: none; font-size: 0.85rem; white-space: nowrap; }}
    .pdf-standalone-shell {{
      flex: 1 1 auto;
      display: flex;
      flex-direction: column;
      min-height: 0;
      background: #525659;
    }}
    .pdf-frame {{ flex: 1 1 auto; border: 0; width: 100%; height: 100%; background: #525659; }}
    body.embed-mode .top {{ display: none !important; }}
    {pdf_inpage_viewer_css()}
    body.is-native-pdf {{ background: #3a3f42; }}
    body.is-native-pdf .pdf-standalone-shell {{ background: #3a3f42; }}
  </style>
  <script src="{PDF_INPAGE_VIEWER_SRC}" defer></script>
</head>
<body>
  <div class="top" id="pdf-top">
    <div class="top-left">
      <a class="back-link" href="{html.escape(viewer_href, quote=True)}">← Viewer</a>
      <span class="title-line">{html.escape(diocese_label)}{line_date}</span>
    </div>
    {open_pdf_link}
  </div>
  <div class="pdf-standalone-shell">
    {pdf_iframe_tag(pdf_href, title=config.display_name, css_class="pdf-frame")}
    {pdf_inpage_viewer_html(pdf_href)}
  </div>
  <script>
    (function () {{
      try {{
        if (new URLSearchParams(window.location.search).get('embed') === '1') {{
          document.body.classList.add('embed-mode');
        }}
      }} catch (e) {{}}
    }})();
    {pdf_inpage_viewer_boot_js()}
  </script>
</body>
</html>
"""


def render_az_jump_html(names: list[str], *, target: str) -> str:
    """One compact letter row for a viewer (PDF or OCR).

    Only letters that actually have a parish are shown, so the row stays a
    single line instead of the tall grouped A–Z list it replaced. Clicking a
    letter scrolls to that letter's first parish *inside* the locked viewer
    box. Every parish under the letter is carried in ``data-az-names`` so the
    click still lands when the first one is missing from this viewer (a parish
    can be in the OCR text but absent from the collated PDF, or the reverse).
    """
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in names:
        name = (raw or "").strip()
        key = _normalise_name(name)
        if not name or not key or key in seen:
            continue
        seen.add(key)
        cleaned.append(name)
    cleaned.sort(key=lambda item: item.lower())
    if not cleaned:
        return ""
    groups: dict[str, list[str]] = {}
    for name in cleaned:
        letter = name[0].upper()
        if not letter.isalpha():
            letter = "#"
        groups.setdefault(letter, []).append(name)
    buttons: list[str] = []
    for letter in sorted(groups, key=lambda item: ("Z" if item == "#" else item)):
        parishes = groups[letter]
        buttons.append(
            f'<button type="button" class="az-letter" '
            f'data-az-target="{html.escape(target, quote=True)}" '
            f'data-az-names="{html.escape("|".join(parishes), quote=True)}" '
            f'title="{html.escape(", ".join(parishes), quote=True)}" '
            f'aria-label="Jump to {html.escape(parishes[0], quote=True)}">'
            f"{html.escape(letter)}</button>"
        )
    return (
        f'<nav class="az-row" aria-label="Jump to a parish in the {html.escape(target)} viewer">'
        f'<span class="az-row-label">Jump to</span>'
        f'{"".join(buttons)}'
        "</nav>"
    )


def az_jump_css() -> str:
    return f"""
    .az-row {{
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 6px;
      margin: 0 0 10px;
      padding: 8px 10px;
      background: #f7fafa;
      border: 1px solid #dde5e4;
    }}
    .az-row-label {{
      margin-right: 2px;
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: {DEEP_TEAL};
    }}
    .az-letter {{
      min-width: 30px;
      height: 30px;
      padding: 0 6px;
      background: #fff;
      border: 1px solid #cfdedd;
      border-radius: 4px;
      color: {TEAL};
      font-weight: 700;
      font-size: 0.9rem;
      line-height: 1;
      cursor: pointer;
    }}
    .az-letter:hover,
    .az-letter:focus-visible {{
      background: {TEAL};
      border-color: {TEAL};
      color: #fff;
    }}
    /* Enlarge control removed. Hide any leftover .az-expand in old HTML. */
    .az-expand {{ display: none; }}
    /* A letter jump scrolls inside a locked box, so nothing moves on screen
       except the text. Flag the parish the reader landed on. */
    .az-landed {{
      background: #fff6da;
      box-shadow: 0 0 0 3px #f0d089;
      border-radius: 3px;
      transition: background 400ms ease, box-shadow 400ms ease;
    }}
    @media (prefers-reduced-motion: reduce) {{
      .az-landed {{ transition: none; }}
    }}
    .diocese-intro {{
      margin: 0 0 22px;
      padding: 18px 18px 16px;
      background: #fff;
      border: 1px solid #dde5e4;
    }}
    .diocese-intro p {{ margin: 0 0 10px; color: {TEXT}; }}
    .diocese-intro .intro-welcome {{ font-size: 1.05rem; }}
    .diocese-intro .intro-wip {{
      font-size: 0.92rem;
      color: #5a6a68;
      font-style: italic;
    }}
    .diocese-intro .intro-count {{ font-weight: 600; color: {DEEP_TEAL}; }}
    .diocese-intro h3 {{
      margin: 14px 0 8px;
      font-size: 0.92rem;
      color: {DEEP_TEAL};
    }}
    .diocese-intro .intro-stale-note {{ color: #5a6a68; font-size: 0.9rem; }}
    .diocese-intro .intro-names {{
      margin: 0;
      padding-left: 1.15em;
    }}
    .diocese-intro .intro-names li {{ margin: 0 0 4px; }}
    """


def az_jump_js() -> str:
    return """
    (function () {
      // Read the page index lazily: this script runs before the
      // #parish-page-index JSON later in the body exists, so reading it now
      // would leave every PDF jump with an empty index.
      var index = null;
      function pageIndex() {
        if (index) return index;
        index = {};
        var node = document.getElementById('parish-page-index');
        if (node) {
          try { index = JSON.parse(node.textContent || '{}') || {}; } catch (e) {}
        }
        return index;
      }
      function reduceMotion() {
        return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      }
      function norm(s) {
        return String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
      }
      function coreName(s) {
        return String(s || '').replace(/\\s*\\([^)]*\\)\\s*/g, ' ').trim();
      }
      function scrollBoxTo(box, el) {
        if (!box || !el) return false;
        var br = box.getBoundingClientRect();
        var er = el.getBoundingClientRect();
        var top = box.scrollTop + (er.top - br.top) - 8;
        if (box.scrollTo) {
          box.scrollTo({ top: Math.max(0, top), behavior: reduceMotion() ? 'auto' : 'smooth' });
        } else {
          box.scrollTop = Math.max(0, top);
        }
        return true;
      }
      function slugOf(s) {
        return String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
      }
      function findOcr(box, name) {
        if (!box) return null;
        var wanted = [norm(name), norm(coreName(name))];
        var nodes = box.querySelectorAll('.ocr-parish-masthead, [id^="ocr-parish-"]');
        for (var i = 0; i < nodes.length; i++) {
          var el = nodes[i];
          var label = el.getAttribute('data-parish-name') || ((el.querySelector('.ocr-parish-name') || el).textContent || '');
          var got = norm(label);
          if (wanted.indexOf(got) >= 0 || wanted.indexOf(norm(coreName(label))) >= 0) return el;
        }
        // The search box rebuilds #ocr-panel innerHTML, so fall back to the
        // masthead id the layout writes (ocr-parish-<slug>).
        var byId = box.querySelector('#ocr-parish-' + slugOf(name))
          || box.querySelector('#ocr-parish-' + slugOf(coreName(name)));
        return byId || null;
      }
      function flashLanding(el) {
        if (!el || !el.classList) return;
        el.classList.remove('az-landed');
        void el.offsetWidth;
        el.classList.add('az-landed');
        window.setTimeout(function () { el.classList.remove('az-landed'); }, 1800);
      }
      function landInBox(box, el) {
        // Move the box instantly (one smooth animation only — a second one on
        // the same scroll chain used to be cancelled halfway, which left the
        // reader in the middle of another parish), then bring the box itself
        // on screen, then re-check because zoom/fonts can reflow the text.
        var br = box.getBoundingClientRect();
        var er = el.getBoundingClientRect();
        box.scrollTop = Math.max(0, box.scrollTop + (er.top - br.top) - 8);
        showBox(box);
        var tries = 0;
        (function settle() {
          if (tries++ > 6) return;
          var b2 = box.getBoundingClientRect();
          var e2 = el.getBoundingClientRect();
          var off = Math.round(e2.top - b2.top - 8);
          if (Math.abs(off) > 3) box.scrollTop = Math.max(0, box.scrollTop + off);
          window.setTimeout(settle, 150);
        })();
        flashLanding(el);
      }
      function pageFor(name) {
        var map = pageIndex();
        if (map[name]) return map[name];
        var n = norm(name);
        var keys = Object.keys(map);
        for (var i = 0; i < keys.length; i++) {
          if (norm(keys[i]) === n || norm(coreName(keys[i])) === n || n === norm(coreName(keys[i]))) {
            var val = map[keys[i]];
            if (typeof val === 'number') return val;
          }
        }
        return 0;
      }
      function showBox(box) {
        // The jump happens inside the locked box, so make sure the box itself
        // is on screen first or a phone reader sees nothing move. Leave room
        // for the sticky search bar when a term is typed, otherwise it covers
        // the parish header the reader just asked for.
        if (!box || !box.getBoundingClientRect) return;
        var r = box.getBoundingClientRect();
        var h = window.innerHeight || document.documentElement.clientHeight || 0;
        var sticky = document.querySelector('.ocr-sticky-chrome.is-searching');
        var pad = sticky ? Math.round(sticky.getBoundingClientRect().height) + 8 : 0;
        if (r.top < pad || r.top > h - 120) {
          window.scrollTo({
            top: Math.max(0, (window.scrollY || window.pageYOffset || 0) + r.top - pad),
            behavior: reduceMotion() ? 'auto' : 'smooth',
          });
        }
      }
      function jumpPdf(names) {
        var pages = document.querySelector('.pdf-inpage-pages');
        if (!pages) return false;
        for (var i = 0; i < names.length; i++) {
          var page = pageFor(names[i]);
          if (!page) continue;
          showBox(pages);
          /* Lazy mega: slots after page 1 do not exist yet. Still start the
             jump — the viewer loads the mega and scrolls when the slot lands. */
          if (window.parishPressScrollPdfToPage) {
            window.parishPressScrollPdfToPage(page);
            return true;
          }
          var slot = pages.querySelector('[data-page="' + page + '"]');
          if (!slot) continue;
          scrollBoxTo(pages, slot);
          return true;
        }
        return false;
      }
      function jumpOcr(names) {
        var ocr = document.getElementById('ocr-panel') || document.getElementById('ocr-text');
        if (!ocr) return false;
        for (var i = 0; i < names.length; i++) {
          var hit = findOcr(ocr, names[i]);
          if (!hit) continue;
          landInBox(ocr, hit);
          return true;
        }
        return false;
      }
      function jump(target, names, tries) {
        var done = target === 'pdf' ? jumpPdf(names) : jumpOcr(names);
        // PDF.js paints page slots as it streams, so the slot may not exist
        // for a second or two after load; the OCR panel is rebuilt whenever a
        // search is cleared. Retry briefly instead of failing silently.
        if (!done && (tries || 0) < 12) {
          window.setTimeout(function () { jump(target, names, (tries || 0) + 1); }, 400);
        }
      }
      function namesOf(btn) {
        var raw = btn.getAttribute('data-az-names') || btn.getAttribute('data-parish-name') || '';
        var out = [];
        raw.split('|').forEach(function (part) {
          var name = String(part || '').trim();
          if (name) out.push(name);
        });
        return out;
      }
      document.addEventListener('click', function (ev) {
        if (!ev.target || !ev.target.closest) return;
        var btn = ev.target.closest('.az-letter');
        if (!btn) return;
        ev.preventDefault();
        jump(btn.getAttribute('data-az-target') || 'ocr', namesOf(btn), 0);
      });
    })();
    """


def render_bulletin_viewer_shell(
    *,
    page_title: str,
    diocese_label: str,
    display_name: str,
    headline: str,
    meta_line: str,
    back_href: str,
    back_label: str,
    pdf_href: str,
    pdf_download_href: str,
    pdf_standalone_href: str,
    ocr_standalone_href: str,
    ocr_fragment: str,
    parish_section_heading: str,
    parish_links_html: str,
    intro_html: str = "",
    az_names: list[str] | None = None,
    parish_page_index: dict[str, int] | None = None,
    stale_note: str = "",
    hero_image: str = "",
    hero_text: str = "",
    hero_credit: str = "",
    hero_place: str = "",
    hero_position: str = "center",
    download_label: str = "Download all (PDF)",
) -> str:
    """The single canonical PDF + text version viewer design for this project.

    Used for both the dated bulletin-archive pages
    (``docs/bulletins/{diocese}-{date}.html``, via :func:`render_viewer_page`)
    and the per-diocese "current" pages
    (``docs/dioceses/{key}/index.html``, via
    ``harvester.page_renderer.render_diocese_raphoe_page``) so Raphoe, Derry
    and Down & Connor always share one visual/structural design.

    Calm Parish Press teal/white layout shared by every diocese:
    serif title -> (mobile-only: jump to OCR + Download PDF) -> Original PDF
    and searchable OCR plain text (both min-height 850px desktop /
    450px tablet+phone) -> simple teal bullet parish links. No pro-tip
    callout; no separate Site links.
    Outbound links open in a new tab; the mobile OCR jump is same-tab scroll.
    """
    blank = 'target="_blank" rel="noopener noreferrer"'
    names = list(az_names or [])
    top_download_html = ""
    if str(pdf_download_href or "").strip():  # no PDF, no button (never href="")
        top_download_html = (
            f'<a class="download-link-top pdf-force-download" href="{html.escape(pdf_download_href, quote=True)}" '
            f'download="{html.escape(pdf_download_filename(pdf_download_href), quote=True)}">{html.escape(download_label)}</a>'
        )
    hero_url = str(hero_image or "").strip()
    if hero_url and not hero_url.startswith(("https://", "/", "assets/")):
        hero_url = ""
    if hero_url and not str(hero_credit or "").strip():
        hero_url = ""  # licensed photos are only shown with their credit
    header_class = "header has-hero" if hero_url else "header"
    # With a photo, "Back" sits on the photo in white and the white strip above goes (Frank 07/12/2026).
    back_link_html = f'<a class="back-link" href="{html.escape(back_href, quote=True)}">{html.escape(back_label)}</a>'
    header_style = ""
    if hero_url:
        safe_url = hero_url.replace("'", "%27").replace('"', "%22").replace(")", "%29").replace("(", "%28")
        safe_pos = re.sub(r"[^a-z0-9% .-]", "", str(hero_position or "center").lower()) or "center"
        header_style = (
            f' style="background-image:url(\'{html.escape(safe_url, quote=True)}\');'
            f'background-position:{safe_pos};"'
        )
    hero_text_html = (
        f'<p class="hero-text">{html.escape(hero_text)}</p>' if hero_url and hero_text else ""
    )
    credit_bits = [b for b in (str(hero_place or "").strip(), str(hero_credit or "").strip()) if b]
    hero_credit_html = (
        f'<p class="hero-credit">{html.escape(" — ".join(credit_bits))}</p>' if hero_url else ""
    )
    az_pdf_html = render_az_jump_html(names, target="pdf")
    az_ocr_html = render_az_jump_html(names, target="ocr")
    page_index_json = html.escape(
        json.dumps(parish_page_index or {}, ensure_ascii=True, separators=(",", ":")),
        quote=False,
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5" />
  <title>{html.escape(page_title)}</title>
  {favicon_link_tags()}
  {pdf_first_page_preload_tag(pdf_href)}
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      font-family: "Segoe UI", system-ui, sans-serif;
      background: #f4f6f6;
      color: {TEXT};
      line-height: 1.55;
    }}
    a {{ color: {TEAL}; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .page {{ max-width: 960px; margin: 0 auto; padding: 20px 18px 48px; }}
    .back-link {{ display: inline-block; margin-bottom: 16px; font-weight: 600; color: {TEAL}; font-size: 0.95rem; }}
    .header {{
      text-align: center;
      margin-bottom: 28px;
      background: #fff;
      border: 1px solid #dde5e4;
      padding: 28px 20px 22px;
    }}
    .diocese-label {{
      margin: 0 0 8px;
      color: {DEEP_TEAL};
      font-size: 0.8rem;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      font-weight: 700;
    }}
    h1 {{
      margin: 0 0 8px;
      color: {DEEP_TEAL};
      font-family: Georgia, "Times New Roman", serif;
      font-size: clamp(1.55rem, 3.2vw, 2.15rem);
      font-weight: 700;
      letter-spacing: 0.02em;
      text-transform: uppercase;
      line-height: 1.25;
    }}
    .meta {{ color: #6b7280; font-size: 0.92rem; margin-bottom: 10px; }}
    /* Hero photo behind the page title (diocese cathedral or parish church). */
    html, body {{ overflow-x: hidden; }}
    .page:has(> .header.has-hero) {{ padding-top: 0; }}
    .header.has-hero > a.back-link {{
      position: absolute; top: 14px; left: 18px; z-index: 1; margin: 0;
      color: #fff; text-shadow: 0 1px 3px rgba(0, 0, 0, 0.6);
    }}
    .header.has-hero {{
      margin-left: calc(50% - 50vw);
      margin-right: calc(50% - 50vw);
      position: relative;
      overflow: hidden;
      border: 0;
      background-color: {DEEP_TEAL};
      background-size: cover;
      background-repeat: no-repeat;
      padding: clamp(70px, 14vw, 150px) 20px 22px;
      color: #fff;
    }}
    .header.has-hero::before {{
      content: "";
      position: absolute;
      inset: 0;
      background: linear-gradient(180deg, rgba(8, 38, 36, 0.30) 0%, rgba(8, 38, 36, 0.62) 45%, rgba(8, 38, 36, 0.86) 100%);
    }}
    .header.has-hero > * {{ position: relative; }}
    .header.has-hero .diocese-label {{ color: #cfe8e6; }}
    .header.has-hero h1 {{ color: #fff; text-shadow: 0 1px 3px rgba(0, 0, 0, 0.45); }}
    .header.has-hero .meta {{ color: #dcecea; }}
    .header.has-hero .stale-note {{ color: #ffd89a; }}
    .header.has-hero .download-link-top {{
      background: #fff;
      color: {DEEP_TEAL};
      padding: 8px 18px;
      border-radius: 4px;
    }}
    .hero-text {{ color: #eef8f7; font-size: 1.05rem; margin: 0 auto 10px; max-width: 40rem; }}
    .hero-credit {{ color: #6b7686; font-size: 0.72rem; text-align: center; max-width: 960px; margin: 8px auto 22px; padding: 0 18px; }}
    .stale-note {{
      color: #7a3b00;
      font-size: 1rem;
      font-weight: 600;
      margin: 0.35rem 0 0.7rem;
    }}
    .download-link-top {{
      display: inline-block;
      margin-top: 4px;
      font-weight: 700;
      font-size: 1rem;
      color: {TEAL};
    }}

    /* Mobile-only jump + download (hidden on desktop) */
    .mobile-jump {{
      display: none;
      text-align: center;
      margin: 0 0 22px;
    }}
    .mobile-jump-btn {{
      display: block;
      width: 100%;
      max-width: 420px;
      margin: 0 auto 12px;
      padding: 12px 16px;
      border: 1px solid {TEAL};
      background: #fff;
      color: {TEAL};
      font-weight: 700;
      font-size: 0.98rem;
      text-decoration: none;
      border-radius: 2px;
    }}
    .mobile-jump-btn:hover {{ background: #f0f7f7; text-decoration: none; }}
    .mobile-jump-download {{
      display: inline-block;
      font-weight: 700;
      color: {TEAL};
      font-size: 1rem;
    }}

    .section-heading {{
      margin: 34px 0 14px;
      text-align: center;
      text-transform: uppercase;
      letter-spacing: 0.07em;
      font-weight: 700;
      font-size: 0.98rem;
      color: #4a5560;
      font-family: Georgia, "Times New Roman", serif;
    }}

    .viewer-block {{
      background: #fff;
      border: 1px solid #dde5e4;
      padding: 14px;
      margin-bottom: 4px;
    }}

    .ocr-open-text {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex: 0 0 auto;
      margin-left: 8px;
      padding: 8px 14px;
      background: #166678;
      color: #fff;
      font-weight: 700;
      font-size: 0.95rem;
      line-height: 1.2;
      text-decoration: none;
      border-radius: 6px;
      white-space: nowrap;
    }}
    .ocr-open-text:hover {{ background: #11525f; color: #fff; }}
    .pdf-wait-note {{
      display: none;
      margin: 0 0 10px;
      font-size: 0.88rem;
      color: #5a6a68;
      line-height: 1.45;
    }}

    .pdf-frame-wrap {{
      position: relative;
      height: 850px;
      min-height: 850px;
      max-height: 850px;
      overflow: hidden;
      border: 1px solid #c9d4d3;
      background: #3a3f42;
    }}
    .pdf-frame-wrap iframe {{
      width: 100%;
      height: 100%;
      border: 0;
      display: block;
    }}
    .fullscreen-btn {{
      position: absolute;
      top: 10px;
      right: 10px;
      z-index: 5;
      width: 34px;
      height: 34px;
      border: 1px solid {TEAL};
      border-radius: 4px;
      background: rgba(255, 255, 255, 0.92);
      color: {TEAL};
      font-size: 1rem;
      line-height: 1;
      cursor: pointer;
    }}
    .fullscreen-btn:hover {{ background: #fff; }}
    .pdf-frame-wrap .fullscreen-btn {{ display: none !important; }}
    {pdf_inpage_viewer_css()}

    /* Search comes first in the OCR block and reads like the JUMP TO bar, so
       a reader cannot scroll past it looking for "where is the search". */
    .ocr-search-bar {{
      position: relative;
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0 0 8px;
      padding: 8px 10px;
      background: #f7fafa;
      border: 1px solid #dde5e4;
    }}
    .ocr-search-label {{
      flex: 0 0 auto;
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: {DEEP_TEAL};
    }}
    .search-input {{
      flex: 1 1 auto;
      min-width: 0;
      width: auto;
      border: 1px solid {TEAL};
      border-radius: 4px;
      padding: 11px 42px 11px 14px;
      font-size: 1rem;
      background: #fff;
    }}
    .search-clear {{
      position: absolute;
      right: 16px;
      top: 50%;
      transform: translateY(-50%);
      width: 32px;
      height: 32px;
      border: 0;
      border-radius: 50%;
      background: transparent;
      color: #6b7280;
      font-size: 1.25rem;
      cursor: pointer;
    }}
    .search-clear[hidden] {{ display: none; }}
    .ocr-search-tools {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 12px;
      flex-wrap: wrap;
    }}
    .ocr-search-tools button {{
      border: 0;
      border-radius: 4px;
      background: {TEAL};
      color: white;
      font-weight: 600;
      padding: 7px 14px;
      cursor: pointer;
      font-size: 0.9rem;
    }}
    .ocr-search-tools button:disabled {{ background: #9bbfbd; cursor: not-allowed; }}
    .match-count {{ color: #6b7280; font-size: 0.9rem; font-weight: 600; }}
    .font-size-controls {{ display: none; }}
    {sticky_search_css("#fff")}
    {scroll_top_css()}
    {az_jump_css()}
    /* Letters and text size share ONE bar, so neither hides the other and
       neither pushes the search box off a short screen. The wrapper draws the
       box; the letter row and zoom group go transparent inside it. */
    .ocr-controls-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px 12px;
      margin: 0 0 10px;
      padding: 8px 10px;
      background: #f7fafa;
      border: 1px solid #dde5e4;
    }}
    .ocr-controls-row .az-row,
    .ocr-controls-row .ocr-zoom-bar {{
      margin: 0;
      padding: 0;
      background: transparent;
      border: 0;
    }}
    .ocr-controls-row .az-row {{ flex: 1 1 auto; }}
    .ocr-controls-row .ocr-zoom-bar {{ flex: 0 0 auto; margin-left: auto; }}
    .ocr-zoom-bar {{
      display: flex; justify-content: center; align-items: center; gap: 8px;
      margin: 0 0 10px; padding: 8px 10px;
      background: #f7fafa;
      border: 1px solid #dde5e4;
    }}
    .ocr-zoom-label {{
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: {DEEP_TEAL};
    }}
    .ocr-zoom-bar button {{
      min-width: 34px; height: 30px; border: 1px solid #cfdedd; border-radius: 4px;
      background: #fff; color: {TEAL}; font-weight: 700; font-size: 1.05rem; line-height: 1; cursor: pointer;
    }}
    .ocr-zoom-bar button:hover {{ background: {TEAL}; border-color: {TEAL}; color: #fff; }}
    .ocr-zoom-pct {{
      min-width: 3.2rem; text-align: center; font-weight: 700; font-size: 0.9rem; color: {DEEP_TEAL};
    }}
    .ocr-zoom-hint {{ display: none; font-size: 0.75rem; color: #5a6a68; }}
    @media (pointer: coarse) {{ .ocr-zoom-hint {{ display: inline; margin-left: 6px; }} }}
    {ocr_reading_css("#ocr-panel")}
    #ocr-panel {{
      box-sizing: border-box;
      height: 850px;
      min-height: 850px;
      max-height: 850px;
      overflow: auto;
      overflow-y: auto;
      border: 1px solid #d4ddd9;
      padding: 22px 24px 32px;
    }}
    .pdf-frame-wrap iframe {{
      height: 850px;
      min-height: 850px;
      max-height: 850px;
    }}
    .note-box {{
      margin-top: 12px;
      color: #8a3b3b;
      font-weight: 400;
      font-size: 0.82rem;
      line-height: 1.5;
    }}
    .ocr-failed-banner {{
      margin: 12px 0;
      padding: 12px 14px;
      background: #fff4df;
      border: 1px solid #f5d08d;
      border-radius: 4px;
      color: #713f12;
      font-weight: 600;
      font-size: 0.9rem;
      line-height: 1.45;
    }}
    .empty-state[hidden],
    #parish-empty[hidden] {{ display: none !important; }}
    .parish-section {{
      margin-top: 36px;
      padding: 8px 0 0;
      background: transparent;
      border: 0;
    }}
    .parish-section h2.section-heading {{
      color: {DEEP_TEAL};
      font-size: 1.15rem;
      margin-bottom: 16px;
    }}
    .parish-filter {{
      width: 100%;
      max-width: 420px;
      display: block;
      margin: 0 auto 18px;
      border: 1px solid #d0d8d7;
      border-radius: 4px;
      padding: 10px 12px;
      font-size: 0.95rem;
    }}
    ul.parish-grid {{
      list-style: none;
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px 28px;
      padding: 0;
      margin: 0;
    }}
    .parish-item {{
      margin: 0;
      padding: 2px 0 2px 1.1em;
      position: relative;
    }}
    .parish-item::before {{
      content: "•";
      position: absolute;
      left: 0;
      top: 2px;
      color: {TEAL};
      font-weight: 700;
    }}
    .parish-link {{
      color: {TEAL};
      font-size: 0.98rem;
      font-weight: 600;
      text-decoration: none;
      background: transparent;
      border: 0;
      padding: 0;
      min-height: 0;
      display: inline;
    }}
    .parish-link:hover {{ text-decoration: underline; }}
    .empty-state {{ margin: 0 0 12px; color: #6b7280; font-size: 0.95rem; text-align: center; }}

    {FOOTER_CSS}

    @media (max-width: 1024px) {{
      /* Harvest + OCR both call this generator — keep both panels here.
         Desktop: locked 850px visible boxes, inner scroll.
         Tablet/phone (max-width 1024px): locked 450px. Never grow with the document. */
      .pdf-frame-wrap,
      .pdf-inpage-viewer {{
        height: 450px;
        min-height: 450px;
        max-height: 450px;
        overflow: hidden;
      }}
      .pdf-frame-wrap iframe,
      .pdf-inpage-pages,
      #ocr-panel {{
        height: 450px;
        min-height: 450px;
        max-height: 450px;
        overflow: auto;
        overflow-y: auto;
      }}
      /* Enlarge control removed — never show a leftover button. */
      .az-expand {{ display: none !important; }}
      /* Tap targets big enough for a thumb. */
      .az-letter,
      .ocr-zoom-bar button {{
        min-width: 40px;
        height: 40px;
        font-size: 0.95rem;
      }}
      /* Only the panel the reader tapped grows — the other one stays 450px.
         Scoped to that panel's id so a phone never ends up with two 850px
         boxes stacked on one screen. */
      #panel-pdf.az-expanded .pdf-frame-wrap,
      #panel-pdf.az-expanded .pdf-inpage-viewer {{
        min-height: 850px !important;
      }}
      #panel-pdf.az-expanded .pdf-frame-wrap iframe,
      #panel-pdf.az-expanded .pdf-inpage-pages,
      #panel-ocr.az-expanded #ocr-panel {{
        height: 850px !important;
        min-height: 850px !important;
        max-height: 850px !important;
      }}
    }}
    @media (max-width: 900px) {{
      ul.parish-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 700px) {{
      .page {{ padding: 14px 12px 36px; }}
      .mobile-jump {{ display: block; }}
      .pdf-wait-note {{ display: block; }}
      .download-link-top {{ display: none; }}
      .ocr-open-text {{ margin-left: 0; width: 100%; }}
      ul.parish-grid {{ grid-template-columns: 1fr; gap: 6px 0; max-width: 320px; margin: 0 auto; }}
      #ocr-panel {{
        padding: 16px 14px 28px;
      }}
      .ocr-search-tools {{ flex-direction: column; }}
      .ocr-search-tools > div {{
        display: flex;
        flex-direction: column;
        gap: 8px;
        width: 100%;
      }}
      .ocr-search-tools button {{
        min-height: 44px;
        width: 100%;
      }}
      /* One column on a phone: letters, then text size. Neither covers the
         search box above them. */
      .ocr-controls-row {{ flex-direction: column; }}
      .ocr-controls-row .az-row,
      .ocr-controls-row .ocr-zoom-bar {{ flex: 1 1 auto; }}
      .ocr-search-bar {{ flex-wrap: wrap; }}
      .ocr-search-bar .search-input {{ flex: 1 1 100%; }}
    }}
  </style>
  <script src="{PDF_INPAGE_VIEWER_SRC}" defer></script>
</head>
<body>
  <div class="page">
    {"" if hero_url else back_link_html}
    <header class="{header_class}"{header_style}>
      {back_link_html if hero_url else ""}
      <p class="diocese-label">{html.escape(diocese_label)}</p>
      <h1>{html.escape(headline)}</h1>
      {hero_text_html}
      {f'<p class="stale-note">{html.escape(stale_note)}</p>' if stale_note else ""}
      <p class="meta">{html.escape(meta_line)}</p>
      {top_download_html}
    </header>
    {intro_html}

    <div class="mobile-jump" aria-label="Mobile bulletin shortcuts">
      <a class="mobile-jump-btn" href="#panel-ocr">Tap to read the text version ↓</a>
    </div>

    <h2 class="section-heading">Original PDF</h2>
    <div id="panel-pdf" class="viewer-block">
      {az_pdf_html}
      <p class="pdf-wait-note">This PDF is a large file. On a phone it can take a few moments to open. The box above shows how much has downloaded and says “PDF fully loaded” when it is ready.</p>
      <div class="pdf-frame-wrap" id="pdf-frame-wrap">
        <button type="button" class="fullscreen-btn" id="pdf-fullscreen-btn" aria-label="View PDF fullscreen" title="View fullscreen">⛶</button>
        {pdf_iframe_tag(pdf_href, title=display_name)}
        {pdf_inpage_viewer_html(pdf_href)}
      </div>
    </div>

    <h2 class="section-heading">Text version</h2>
    <div id="panel-ocr" class="viewer-block">
      <div class="ocr-sticky-chrome">
      <div class="ocr-search-bar">
        <label class="ocr-search-label" for="ocr-search">Search</label>
        <input id="ocr-search" class="search-input" type="search" placeholder="Search the text — a parish, a name, a Mass time" aria-label="Search the text" />
        <button id="clear-search" class="search-clear" type="button" aria-label="Clear search" hidden>×</button>
      </div>
      <div class="ocr-search-tools">
        <span id="ocr-match-count" class="match-count">0 matches</span>
        <div>
          <button id="ocr-prev" type="button" disabled aria-label="Previous search match">← Prev match</button>
          <button id="ocr-next" type="button" disabled aria-label="Next search match">Next match →</button>
        </div>
      </div>
      </div>
      <div class="ocr-controls-row">
        {az_ocr_html}
        <div class="ocr-zoom-bar" role="group" aria-label="Text zoom">
          <span class="ocr-zoom-label">Text size</span>
          <button type="button" data-ocr-zoom="-1" aria-label="Zoom out">−</button>
          <span class="ocr-zoom-pct" id="ocr-zoom-pct">100%</span>
          <button type="button" data-ocr-zoom="1" aria-label="Zoom in">+</button>
          <span class="ocr-zoom-hint">or pinch to zoom</span>
        </div>
        <a class="ocr-open-text" href="{html.escape(ocr_standalone_href, quote=True)}" {blank}>Open text in new tab</a>
      </div>
      <div id="ocr-panel">{ocr_fragment}</div>
      <div class="note-box">Note: The text version is made automatically from the PDF and may contain errors, so please check the original PDF.</div>
    </div>

    <section class="parish-section">
      <h2 class="section-heading">{html.escape(parish_section_heading)}</h2>
      <input id="parish-filter" class="parish-filter" type="search" placeholder="Filter parishes..." aria-label="Filter parishes" />
      {parish_links_html}
    </section>
  </div>
  {site_footer_html(blank=blank)}

  <script>
    // PDF fullscreen shortcut (the browser's own PDF viewer already
    // supplies page number / zoom / print controls inside the iframe).
    (function () {{
      var wrap = document.getElementById('pdf-frame-wrap');
      var btn = document.getElementById('pdf-fullscreen-btn');
      if (!wrap || !btn) return;
      btn.addEventListener('click', function () {{
        try {{
          if (wrap.requestFullscreen) {{
            wrap.requestFullscreen();
          }} else if (wrap.webkitRequestFullscreen) {{
            wrap.webkitRequestFullscreen();
          }}
        }} catch (e) {{}}
      }});
    }})();

    {pdf_inpage_viewer_boot_js()}

    (function () {{
      var KEY = 'ph_ocr_scale';
      var percents = [75, 85, 100, 115, 130, 150, 175, 200];
      var root = document.getElementById('ocr-panel');
      var label = document.getElementById('ocr-zoom-pct');
      if (!root) return;
      function apply(pct) {{
        root.style.setProperty('--ocr-scale', String(pct / 100));
        if (label) label.textContent = pct + '%';
        try {{ localStorage.setItem(KEY, String(pct)); }} catch (e) {{}}
      }}
      var saved = 100;
      try {{
        var raw = localStorage.getItem(KEY);
        if (raw) {{
          var n = parseFloat(raw);
          if (n > 0 && n < 3) saved = Math.round(n * 100);
          else if (n >= 50 && n <= 250) saved = Math.round(n);
        }}
      }} catch (e) {{}}
      if (percents.indexOf(saved) < 0) {{
        saved = percents.reduce(function (best, p) {{
          return Math.abs(p - saved) < Math.abs(best - saved) ? p : best;
        }}, 100);
      }}
      apply(saved);
      document.querySelectorAll('[data-ocr-zoom]').forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          var dir = parseInt(btn.getAttribute('data-ocr-zoom'), 10) || 0;
          var idx = percents.indexOf(saved);
          if (idx < 0) idx = percents.indexOf(100);
          idx = Math.max(0, Math.min(percents.length - 1, idx + dir));
          saved = percents[idx];
          apply(saved);
        }});
      }});
    }})();

    (function () {{
      const ocrPanel = document.getElementById('ocr-panel');
      const ocrSearch = document.getElementById('ocr-search');
      const clearSearch = document.getElementById('clear-search');
      const matchCount = document.getElementById('ocr-match-count');
      const prevMatchBtn = document.getElementById('ocr-prev');
      const nextMatchBtn = document.getElementById('ocr-next');
      const parishFilter = document.getElementById('parish-filter');
      const parishItems = Array.from(document.querySelectorAll('.parish-item'));
      const parishEmpty = document.getElementById('parish-empty');
      if (!ocrPanel || !ocrSearch) return;
      const originalOcrHtml = ocrPanel.innerHTML;
      let ocrMatches = [];
      let currentMatchIndex = -1;

      function escapeRegExp(text) {{
        const specials = new Set(['\\\\', '^', '$', '.', '|', '?', '*', '+', '(', ')', '[', ']', '{{', '}}']);
        return Array.from(text).map((ch) => specials.has(ch) ? `\\\\${{ch}}` : ch).join('');
      }}

      function scrollToMatch(idx) {{
        if (!ocrMatches.length || idx < 0 || idx >= ocrMatches.length) return;
        ocrMatches.forEach((mark) => mark.classList.remove('search-active'));
        const target = ocrMatches[idx];
        target.classList.add('search-active');
        const details = target.closest('details.parish-block');
        if (details) details.open = true;
        target.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
      }}

      function updateMatchUi() {{
        if (!matchCount || !prevMatchBtn || !nextMatchBtn) return;
        const total = ocrMatches.length;
        if (!total) {{
          matchCount.textContent = '0 matches';
          prevMatchBtn.disabled = true;
          nextMatchBtn.disabled = true;
          return;
        }}
        matchCount.textContent = `${{currentMatchIndex + 1}} / ${{total}} matches`;
        prevMatchBtn.disabled = false;
        nextMatchBtn.disabled = false;
      }}

      function applyOcrSearch(query) {{
        ocrPanel.innerHTML = originalOcrHtml;
        ocrMatches = [];
        currentMatchIndex = -1;
        if (!query) {{
          clearSearch.hidden = true;
          updateMatchUi();
          return;
        }}
        clearSearch.hidden = false;
        const regex = new RegExp(escapeRegExp(query), 'gi');
        const walker = document.createTreeWalker(ocrPanel, NodeFilter.SHOW_TEXT, null);
        const nodes = [];
        while (walker.nextNode()) {{
          const node = walker.currentNode;
          if (node.parentElement && node.parentElement.tagName !== 'MARK' && node.nodeValue.trim()) {{
            nodes.push(node);
          }}
        }}
        nodes.forEach((node) => {{
          const text = node.nodeValue;
          regex.lastIndex = 0;
          if (!regex.test(text)) {{
            return;
          }}
          regex.lastIndex = 0;
          const fragment = document.createDocumentFragment();
          let lastIndex = 0;
          let match = null;
          while ((match = regex.exec(text)) !== null) {{
            if (match.index > lastIndex) {{
              fragment.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
            }}
            const mark = document.createElement('mark');
            mark.textContent = match[0];
            fragment.appendChild(mark);
            ocrMatches.push(mark);
            lastIndex = match.index + match[0].length;
          }}
          if (lastIndex < text.length) {{
            fragment.appendChild(document.createTextNode(text.slice(lastIndex)));
          }}
          node.parentNode.replaceChild(fragment, node);
        }});
        ocrPanel.querySelectorAll('details.parish-block').forEach((details) => {{
          details.open = Boolean(details.querySelector('mark'));
        }});
        if (ocrMatches.length) {{
          currentMatchIndex = 0;
          scrollToMatch(currentMatchIndex);
        }}
        updateMatchUi();
      }}

      ocrSearch.addEventListener('input', function (event) {{
        applyOcrSearch(event.target.value.trim());
      }});
      clearSearch.addEventListener('click', function () {{
        ocrSearch.value = '';
        applyOcrSearch('');
        ocrSearch.focus();
      }});
      prevMatchBtn.addEventListener('click', function () {{
        if (!ocrMatches.length) return;
        currentMatchIndex = (currentMatchIndex - 1 + ocrMatches.length) % ocrMatches.length;
        updateMatchUi();
        scrollToMatch(currentMatchIndex);
      }});
      nextMatchBtn.addEventListener('click', function () {{
        if (!ocrMatches.length) return;
        currentMatchIndex = (currentMatchIndex + 1) % ocrMatches.length;
        updateMatchUi();
        scrollToMatch(currentMatchIndex);
      }});
      ocrSearch.addEventListener('keydown', function (event) {{
        if (event.key === 'Enter' && ocrMatches.length) {{
          event.preventDefault();
          currentMatchIndex = (currentMatchIndex + 1) % ocrMatches.length;
          updateMatchUi();
          scrollToMatch(currentMatchIndex);
        }}
      }});

      if (parishFilter) {{
        parishFilter.addEventListener('input', function (event) {{
          const term = event.target.value.trim().toLowerCase();
          let visibleCount = 0;
          parishItems.forEach((item) => {{
            const name = (item.dataset.name || '').toLowerCase();
            const matches = !term || name.includes(term);
            item.hidden = !matches;
            if (matches) {{
              visibleCount += 1;
            }}
          }});
          if (parishEmpty) {{
            parishEmpty.hidden = visibleCount !== 0;
          }}
        }});
      }}
      if (parishEmpty) {{
        parishEmpty.hidden = parishItems.length === 0 ? false : true;
      }}

      updateMatchUi();
    }})();

    // ── View Counter (localStorage) ──────────────────────────────────
    (function() {{
      var key = 'ph_views_' + location.pathname;
      var weekKey = 'ph_views_week';
      var now = new Date();
      var weekId = now.getFullYear() + '-W' + String(Math.ceil((now - new Date(now.getFullYear(),0,1)) / 86400000 / 7)).padStart(2,'0');
      try {{
        var views = JSON.parse(localStorage.getItem(key) || '{{}}'  );
        if (views.week !== weekId) {{ views = {{ week: weekId, count: 0 }}; }}
        views.count += 1;
        localStorage.setItem(key, JSON.stringify(views));
        // Update total weekly views across all pages
        var total = JSON.parse(localStorage.getItem(weekKey) || '{{}}'  );
        if (total.week !== weekId) {{ total = {{ week: weekId, count: 0 }}; }}
        total.count += 1;
        localStorage.setItem(weekKey, JSON.stringify(total));
        var el = document.getElementById('view-count');
        if (el) el.textContent = total.count;
      }} catch(e) {{}}
    }})();

    // ── Self-Check: Is this week's bulletin available? ───────────────
    (function() {{
      var generated = document.querySelector('.meta');
      if (!generated) return;
      // The latest date counts: "The bulletin of 20/12/2026 ... covers this Sunday too, 27/12/2026". Not the one in
      // "Latest bulletin we have: 13/12/2026 (not this Sunday 27/12/2026)".
      var text = (generated.textContent || '').replace(/\\(not [^)]*\\)/g, '');
      var dates = (text.match(/\\d{{4}}-\\d{{2}}-\\d{{2}}/g) || []).concat((text.match(/\\d{{2}}[/]\\d{{2}}[/]\\d{{4}}/g) || []).map(function(d) {{ return d.split('/').reverse().join('-'); }}));
      if (!dates.length) return;
      var daysSince = Math.floor((new Date() - new Date(dates.sort().pop())) / 86400000);
      if (daysSince > 8) {{
        var banner = document.createElement('div');
        banner.style.cssText = 'max-width:1100px;margin:12px auto;padding:0 16px;';
        banner.innerHTML = '<div style="background:#fef2f2;border:1px solid #fca5a5;border-radius:10px;padding:12px 16px;color:#991b1b;font-weight:600;text-align:center;">⚠️ This newsletter is ' + daysSince + ' days old. There may be a newer one: please check with the parish.</div>';
        var page = document.querySelector('.page');
        if (page) page.insertBefore(banner, page.firstChild);
      }}
    }})();
    {sticky_search_js()}
    {scroll_top_js()}
    {az_jump_js()}
  </script>
  <script type="application/json" id="parish-page-index">{page_index_json}</script>
  {hero_credit_html}
  {scroll_top_html()}
</body>
</html>
"""


def restamp_published_viewer_panels() -> list[Path]:
    """Bring the diocese OCR pages the site deploys into line with this Sunday.

    The collated-book title stays the harvest Sunday. A parish whose own
    text is dated before that week is not left in the reading. The harvest
    Sunday is not stamped on that body. The collated PDF file is left as it is.
    """
    from harvester.site_builder import OCR_DIOCESE_KEYS
    from ocr.bulletin_layout import restamp_masthead_dates, withhold_stale_issue_bodies

    changed: list[Path] = []

    def _swap(raw: str, pattern: re.Pattern[str], page_date: str) -> str | None:
        match = pattern.search(raw)
        if not match:
            return None
        fragment = restamp_masthead_dates(match.group(1), not_after=page_date)
        fragment = withhold_stale_issue_bodies(fragment, page_date)
        if fragment == match.group(1):
            return None
        return raw[: match.start(1)] + fragment + raw[match.end(1) :]

    newest: dict[str, tuple[str, Path]] = {}
    if BULLETINS_DIR.exists():
        for path in BULLETINS_DIR.glob("*.html"):
            match = VIEWER_FILE_PATTERN.match(path.name)
            if not match or match.group(1) not in DIOCESES:
                continue
            diocese, page_date = match.group(1), match.group(2)
            prev = newest.get(diocese)
            if prev is None or page_date > prev[0]:
                newest[diocese] = (page_date, path)
    for diocese, (page_date, path) in sorted(newest.items()):
        raw = path.read_text(encoding="utf-8")
        updated = _swap(raw, OCR_PANEL_PATTERN, page_date)
        if updated is not None:
            path.write_text(updated, encoding="utf-8")
            changed.append(path)
        ocr_path = path.with_name(f"{diocese}-{page_date}-ocr.html")
        if not ocr_path.exists():
            continue
        ocr_raw = ocr_path.read_text(encoding="utf-8")
        ocr_updated = _swap(ocr_raw, OCR_STANDALONE_BODY_PATTERN, page_date)
        if ocr_updated is not None:
            ocr_path.write_text(ocr_updated, encoding="utf-8")
            changed.append(ocr_path)
    for folder, ocr_key in OCR_DIOCESE_KEYS.items():
        found = newest.get(ocr_key)
        if not found:
            continue
        page_date, _bulletin = found
        index = DOCS_DIR / "dioceses" / folder / "index.html"
        if not index.is_file():
            continue
        raw = index.read_text(encoding="utf-8")
        updated = _swap(raw, OCR_PANEL_PATTERN, page_date)
        if updated is not None:
            index.write_text(updated, encoding="utf-8")
            changed.append(index)
    return changed


def _receipt_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _receipt_path(diocese: str, edition: str) -> Path:
    return BULLETINS_DIR / f"{diocese}-{edition}.receipt.json"


def _write_source_receipt(
    diocese: str,
    edition: str,
    pdf: Path,
    source_ocr: Path,
    viewer: Path,
    text_viewer: Path,
) -> None:
    """Record which exact input produced these diocesan text outputs."""
    page_map = pdf.with_suffix(".pages.json")
    path = _receipt_path(diocese, edition)
    try:
        index = json.loads(page_map.read_text(encoding="utf-8"))
        if (
            not isinstance(index, dict)
            or index.get("date") != edition
            or index.get("pdf") != pdf.name
            or not isinstance(index.get("parishes"), dict)
            or not index["parishes"]
        ):
            raise ValueError("the page map does not identify this edition and PDF")

        def artifact(file: Path) -> dict[str, str]:
            return {"name": file.name, "sha256": _receipt_sha256(file)}

        receipt = {
            "schema_version": 1,
            "diocese": diocese,
            "edition": edition,
            "pdf": artifact(pdf),
            "page_map": artifact(page_map),
            "ocr": {
                "input_sha256": _receipt_sha256(source_ocr),
                "run_id": os.environ.get("GITHUB_RUN_ID", ""),
                "viewer": artifact(viewer),
                "text": artifact(text_viewer),
            },
        }
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(receipt, sort_keys=True) + "\n", encoding="utf-8")
        temp.replace(path)
    except (OSError, ValueError):
        print(f"::warning::No OCR source receipt for {diocese} {edition}; input identity was not proved.")


def regenerate_viewer_from_existing(existing_path: Path) -> Path:
    """Rebuild a viewer page (and OCR-only page) from an older on-disk HTML file."""
    match = VIEWER_FILE_PATTERN.match(existing_path.name)
    if not match:
        raise ValueError(f"Not a viewer file: {existing_path.name}")
    diocese, bulletin_date = match.group(1), match.group(2)
    if not is_valid_weekly_bulletin_date(bulletin_date):
        raise ValueError(f"Cannot regenerate non-Sunday OCR viewer {existing_path.name}")
    if diocese not in DIOCESES:
        raise ValueError(f"Unknown diocese key in viewer file: {diocese}")
    config = DIOCESES[diocese]
    raw_html = existing_path.read_text(encoding="utf-8")
    page_match = re.search(r"Page 1 of (\d+)", raw_html)
    page_count = int(page_match.group(1)) if page_match else 1
    if page_count == 1:
        pdf_candidate = DOCS_DIR / "mega_pdf" / config.pdf_filename
        if pdf_candidate.exists():
            try:
                page_count = count_pdf_pages(pdf_candidate)
            except Exception:
                page_count = 1
    panel_match = OCR_PANEL_PATTERN.search(raw_html)
    if not panel_match:
        panel_match = re.search(
            r'<div class="ocr-panel">(.*?)</div>\s*<div class="note-box">',
            raw_html,
            re.DOTALL | re.IGNORECASE,
        )
    if not panel_match:
        raise ValueError(f"Could not find OCR panel in {existing_path}")
    raw_ocr_fragment = panel_match.group(1).strip()
    pdf_candidate = DOCS_DIR / "mega_pdf" / config.pdf_filename
    if not pdf_candidate.exists():
        pdf_candidate = REPO_ROOT / "mega_pdf" / config.pdf_filename
    if pdf_candidate.exists():
        from ocr.sparse_page_ocr import polish_ocr_html_from_pdf

        raw_ocr_fragment = polish_ocr_html_from_pdf(raw_ocr_fragment, pdf_candidate)
    parish_links = parse_parish_links(config.evidence_path)
    ocr_fragment = prepare_ocr_fragment(diocese, raw_ocr_fragment, parish_links, bulletin_date=bulletin_date)
    output_path = BULLETINS_DIR / existing_path.name
    # This fallback can rebuild from old HTML, not from original OCR input.
    # Withdraw its old attestation rather than claim this is the same text.
    _receipt_path(diocese, bulletin_date).unlink(missing_ok=True)
    output_path.write_text(
        render_viewer_page(config, bulletin_date, page_count, ocr_fragment, parish_links),
        encoding="utf-8",
    )
    ocr_only_path = BULLETINS_DIR / f"{diocese}-{bulletin_date}-ocr.html"
    ocr_only_path.write_text(
        render_ocr_standalone_page(config, bulletin_date, ocr_fragment, viewer_href=output_path.name),
        encoding="utf-8",
    )
    pdf_only_path = BULLETINS_DIR / f"{diocese}-{bulletin_date}-pdf.html"
    pdf_only_path.write_text(
        render_pdf_standalone_page(
            config,
            bulletin_date,
            pdf_href=_pdf_href(config, bulletin_date),
            viewer_href=output_path.name,
        ),
        encoding="utf-8",
    )
    if pdf_candidate.exists():
        _write_parish_bulletin_pages(
            diocese,
            bulletin_date,
            pdf_candidate,
            raw_ocr_fragment,
            preserve_existing_pdfs=True,
        )
    return output_path


def _primary_shared_name(display: str) -> str:
    """The first parish in a display name already verified as a shared bulletin."""
    return _normalise_name(display.split(" (", 1)[0].split(" & ", 1)[0])


def write_viewer_page(diocese: str, bulletin_date: str, pdf_path: Path, ocr_html_path: Path) -> Path:
    if not is_valid_weekly_bulletin_date(bulletin_date):
        raise ValueError(f"OCR viewer issue date must be a valid Sunday, got {bulletin_date!r}")
    config = DIOCESES[diocese]
    page_count = count_pdf_pages(pdf_path)
    raw_ocr_fragment = extract_ocr_fragment(ocr_html_path, tighten=False)
    if pdf_path and Path(pdf_path).exists():
        from ocr.sparse_page_ocr import polish_ocr_html_from_pdf

        raw_ocr_fragment = polish_ocr_html_from_pdf(raw_ocr_fragment, pdf_path)
        # Sponsor/advert pages stay in the PDF but are left out of the text
        # version (and so out of search, What's on and the Christmas pages).
        try:
            from ocr.parish_pages import advert_pages_from_meta, load_mega_page_meta
            from ocr.parish_splitter import drop_pages_from_fragment

            advert_pages = advert_pages_from_meta(load_mega_page_meta(pdf_path))
            if advert_pages:
                raw_ocr_fragment = drop_pages_from_fragment(raw_ocr_fragment, advert_pages)
                print(f"  📢 Text version: left out {len(advert_pages)} advert page(s): {sorted(advert_pages)}")
        except Exception as exc:
            print(f"  ⚠️  Advert-page filter skipped: {exc}")
    parish_links = parse_parish_links(config.evidence_path)
    from ocr.parish_pages import load_mega_page_index, load_mega_page_meta

    page_ranges = load_mega_page_index(pdf_path)
    page_meta = load_mega_page_meta(pdf_path) if page_ranges else {}
    entry_names = dict(_load_parish_entries(diocese, parish_links)) if page_ranges else {}
    page_spans: dict[str, tuple[int, int]] = {}
    names_to_index_keys: dict[str, list[str]] = {}
    for key, span in page_ranges.items():
        display = entry_names.get(key) or page_meta.get(key, {}).get("display_name")
        if isinstance(display, str) and display.strip():
            page_spans[display.strip()] = span
            names_to_index_keys.setdefault(_normalise_name(display), []).append(key)

    mapped_parish_chunks = None
    ocr_plain_text = ""
    if page_ranges:
        indexed_chunks = {
            key: re.sub(r"(?im)^Page\s+\d+$", "", _fragment_to_plain_text(chunk.html)).strip()
            for key, chunk in split_ocr_html_by_page_ranges(raw_ocr_fragment, page_ranges).items()
        }
        mapped_parish_chunks = {}
        mapped_index_keys = set()
        for key, display in entry_names.items():
            index_keys = names_to_index_keys.get(_normalise_name(display), [])
            # Reader and stitcher keys can differ. Bridge those catalogs
            # with a unique display-name match, not name inference from OCR.
            index_key = key if key in indexed_chunks else (index_keys[0] if len(index_keys) == 1 else "")
            if index_key:
                mapped_parish_chunks[key] = indexed_chunks[index_key]
                mapped_index_keys.add(index_key)
        # Explicit shared-bulletin catalog links alternative display names
        # to one original. If several directory entries resolve to it,
        # use only the primary name, not all of its alias parishes.
        aliases: dict[str, list[tuple[str, str]]] = {}
        for key, display in entry_names.items():
            if key not in mapped_parish_chunks:
                canonical = canonical_key_for_name(display)
                if canonical in indexed_chunks and canonical not in mapped_index_keys:
                    aliases.setdefault(canonical, []).append((key, display))
        for index_key, candidates in aliases.items():
            if len(candidates) > 1:
                index_display = page_meta.get(index_key, {}).get("display_name")
                primary = _primary_shared_name(index_display) if isinstance(index_display, str) else ""
                candidates = [
                    (key, display) for key, display in candidates
                    if primary and primary == _primary_shared_name(display)
                ]
            if len(candidates) == 1:
                mapped_parish_chunks[candidates[0][0]] = indexed_chunks[index_key]
    else:
        ocr_plain_text = _fragment_to_plain_text(tighten_ocr_paragraphs(raw_ocr_fragment))
    ocr_fragment = prepare_ocr_fragment(
        diocese, raw_ocr_fragment, parish_links, bulletin_date=bulletin_date,
        parish_page_spans=page_spans,
    )
    output_path = BULLETINS_DIR / f"{diocese}-{bulletin_date}.html"
    _receipt_path(diocese, bulletin_date).unlink(missing_ok=True)
    output_path.write_text(
        render_viewer_page(config, bulletin_date, page_count, ocr_fragment, parish_links),
        encoding="utf-8",
    )
    ocr_only_path = BULLETINS_DIR / f"{diocese}-{bulletin_date}-ocr.html"
    ocr_only_path.write_text(
        render_ocr_standalone_page(config, bulletin_date, ocr_fragment, viewer_href=output_path.name),
        encoding="utf-8",
    )
    pdf_only_path = BULLETINS_DIR / f"{diocese}-{bulletin_date}-pdf.html"
    pdf_only_path.write_text(
        render_pdf_standalone_page(
            config,
            bulletin_date,
            pdf_href=_pdf_href(config, bulletin_date),
            viewer_href=output_path.name,
        ),
        encoding="utf-8",
    )
    _write_parish_reader_outputs(
        diocese, bulletin_date, ocr_plain_text, parish_links,
        mapped_parish_chunks=mapped_parish_chunks,
    )
    _write_parish_bulletin_pages(diocese, bulletin_date, pdf_path, raw_ocr_fragment)
    _write_source_receipt(diocese, bulletin_date, pdf_path, ocr_html_path, output_path, ocr_only_path)
    return output_path


def _write_parish_bulletin_pages(
    diocese: str,
    bulletin_date: str,
    pdf_path: Path,
    raw_ocr_fragment: str,
    *,
    preserve_existing_pdfs: bool = False,
) -> None:
    """Best-effort per-parish page generation — never breaks the diocese
    viewer page if it fails (see ``ocr.parish_pages``)."""
    try:
        from ocr.parish_pages import write_parish_pages_for_diocese

        config = DIOCESES[diocese]
        written = write_parish_pages_for_diocese(
            diocese,
            bulletin_date,
            pdf_path,
            raw_ocr_fragment,
            diocese_pdf_href=with_mega_pdf_week(
                f"../../mega_pdf/{config.pdf_filename}",
                bulletin_date,
                harvested_at=parish_status_generated_at(),
            ),
            preserve_existing_pdfs=preserve_existing_pdfs,
        )
        if written:
            print(f"  📄 Wrote {len(written)} per-parish bulletin page(s) for {diocese}")
        else:
            print(f"  ℹ️  No 'ok' parishes found for {diocese} in parish_status.json — no per-parish pages written")
    except Exception as exc:
        print(f"  ⚠️  Per-parish bulletin pages failed for {diocese} (non-fatal): {exc}")


def is_valid_weekly_bulletin_date(value: str) -> bool:
    """Weekly collated viewers belong to the harvest Sunday, never Monday."""
    try:
        return date.fromisoformat(value).weekday() == 6
    except (TypeError, ValueError):
        return False


def scan_viewer_entries() -> list[ViewerEntry]:
    entries: list[ViewerEntry] = []
    if not BULLETINS_DIR.exists():
        return entries
    for path in BULLETINS_DIR.glob("*.html"):
        if path.name == "index.html":
            continue
        match = VIEWER_FILE_PATTERN.match(path.name)
        if not match:
            continue
        diocese = match.group(1)
        if diocese not in DIOCESES or not is_valid_weekly_bulletin_date(match.group(2)):
            continue
        entries.append(ViewerEntry(diocese=diocese, date=match.group(2), path=path))
    return sorted(entries, key=lambda entry: (entry.date, entry.diocese), reverse=True)


def write_bulletins_index(entries: list[ViewerEntry]) -> None:
    items = []
    for entry in entries:
        config = DIOCESES[entry.diocese]
        items.append(
            f"<li><a href=\"{entry.path.name}\" target=\"_blank\" rel=\"noopener noreferrer\">{html.escape(config.display_name)} — {html.escape(format_uk_date(entry.date))}</a></li>"
        )
    if not items:
        items.append("<li>No newsletter pages yet.</li>")
    BULLETINS_DIR.mkdir(parents=True, exist_ok=True)
    (BULLETINS_DIR / "index.html").write_text(
        f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Newsletter archive | Parish Press</title>
  <style>
    body {{ margin: 0; font-family: Arial, Helvetica, sans-serif; background: #f7faf9; color: {TEXT}; }}
    .page {{ max-width: 960px; margin: 0 auto; padding: 28px 20px 40px; }}
    h1 {{ margin: 0 0 10px; color: {TEAL}; }}
    p {{ color: #4b5563; }}
    .archive {{ margin-top: 24px; background: #fff; border: 1px solid #d6ecea; border-radius: 16px; padding: 20px; box-shadow: 0 12px 30px rgba(26, 122, 122, 0.06); }}
    ul {{ margin: 0; padding-left: 24px; }}
    li {{ margin: 10px 0; }}
    a {{ color: {TEAL}; font-weight: 700; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <div class="page">
    <a href="../index.html" target="_blank" rel="noopener noreferrer">← Back to dashboard</a>
    <h1>Newsletter archive</h1>
    <p>Newest newsletters appear first.</p>
    <div class="archive">
      <ul>{''.join(items)}</ul>
    </div>
  </div>
</body>
</html>
""",
        encoding="utf-8",
    )


def prune_old_viewers(keep_dates: dict[str, str] | None = None) -> list[Path]:
    """Delete dated diocese pages older than that diocese's newest date.

    ``ocr-bulletin.yml`` writes ``{diocese}-{TODAY}.html`` plus its ``-ocr``
    and ``-pdf`` twins on every run and commits the whole folder, so the
    published site gains another dated trio every week. Pruning is done **per
    diocese**: a diocese that was not regenerated on this run keeps its own
    newest trio, so ``docs/index.html`` and the diocese pages never lose a
    current-week link.

    ``index.html``, subfolders, and any file that is not a dated diocese page
    are never touched. Pass ``keep_dates`` ({diocese: date}) to spare a date
    that was deliberately rewritten. Set ``BULLETIN_PRUNE_DISABLE=1`` to keep
    every week.
    """
    if os.getenv("BULLETIN_PRUNE_DISABLE", "").strip().lower() in {"1", "true", "yes"}:
        return []
    if not BULLETINS_DIR.exists():
        return []

    pages: dict[str, dict[str, list[Path]]] = {}
    for path in BULLETINS_DIR.glob("*.html"):
        match = DATED_PAGE_PATTERN.match(path.name)
        if not match or not path.is_file():
            continue
        diocese, page_date = match.group(1), match.group(2)
        if diocese not in DIOCESES:
            continue
        pages.setdefault(diocese, {}).setdefault(page_date, []).append(path)

    removed: list[Path] = []
    for diocese, pages_by_date in sorted(pages.items()):
        sundays = [d for d in pages_by_date if is_valid_weekly_bulletin_date(d)]
        if not sundays:
            # Never erase the only existing viewers before a valid replacement
            # has been generated; exclude their bad dates from the archive index.
            continue
        keep = {max(sundays)}
        protected = (keep_dates or {}).get(diocese)
        if protected and is_valid_weekly_bulletin_date(protected):
            keep.add(protected)
        for page_date, paths in sorted(pages_by_date.items()):
            if page_date in keep:
                continue
            for path in sorted(paths):
                try:
                    path.unlink()
                except OSError as exc:
                    print(f"  ⚠️  Could not prune {path.name}: {exc}")
                    continue
                removed.append(path)
    if removed:
        print(f"  🧹 Pruned {len(removed)} old dated page(s) from docs/bulletins (newest kept per diocese)")
    return removed


def rebuild_indexes(keep_dates: dict[str, str] | None = None) -> None:
    prune_old_viewers(keep_dates)
    entries = scan_viewer_entries()
    write_bulletins_index(entries)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate side-by-side OCR bulletin viewer pages.")
    parser.add_argument("--diocese", choices=sorted(DIOCESES))
    parser.add_argument("--date")
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--ocr-html", type=Path)
    parser.add_argument("--rebuild-indexes", action="store_true")
    parser.add_argument("--regenerate-from", type=Path, help="Rebuild viewer HTML from an existing on-disk viewer file")
    parser.add_argument(
        "--write-parish-pages",
        action="store_true",
        help="Write per-parish PDF slices + HTML from --pdf and --ocr-html (or a published viewer).",
    )
    args = parser.parse_args()

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    BULLETINS_DIR.mkdir(parents=True, exist_ok=True)

    if args.rebuild_indexes:
        rebuild_indexes()
        return

    if args.regenerate_from:
        regenerated = regenerate_viewer_from_existing(args.regenerate_from.resolve())
        rewritten = VIEWER_FILE_PATTERN.match(regenerated.name)
        rebuild_indexes({rewritten.group(1): rewritten.group(2)} if rewritten else None)
        return

    if args.write_parish_pages:
        if not args.diocese or not args.date:
            parser.error("--write-parish-pages requires --diocese and --date.")
        pdf_path = args.pdf
        if pdf_path is None:
            pdf_path = DOCS_DIR / "mega_pdf" / DIOCESES[args.diocese].pdf_filename
        if args.ocr_html:
            raw_fragment = extract_ocr_fragment(args.ocr_html, tighten=False)
        else:
            viewer = BULLETINS_DIR / f"{args.diocese}-{args.date}.html"
            raw_fragment = extract_ocr_panel_from_viewer(viewer)
        _write_parish_bulletin_pages(args.diocese, args.date, pdf_path, raw_fragment)
        return

    if not all([args.diocese, args.date, args.pdf, args.ocr_html]):
        parser.error("--diocese, --date, --pdf, and --ocr-html are required unless --rebuild-indexes is used.")

    write_viewer_page(args.diocese, args.date, args.pdf, args.ocr_html)
    rebuild_indexes({args.diocese: args.date})


if __name__ == "__main__":
    main()
