from __future__ import annotations

"""Per-parish bulletin pages — one page per currently-working ("ok") parish.

Scoped-down siblings of the diocese "big bulletin" viewer page
(:func:`ocr.generate_bulletin_pages.render_bulletin_viewer_shell`), showing
just *that* parish's own PDF pages and OCR text instead of the whole
diocese's collated mega bulletin.

Reuses the "OCR once, reuse everywhere" pipeline end to end — no re-OCR, no
re-fetch. The diocese's mega PDF and its single OCR pass are sliced per
parish using :func:`ocr.parish_splitter.split_ocr_html_by_parish`, which
locates each parish's own name-marker line in the already-generated OCR HTML
and reports the mega-PDF page range it spans (every mega-PDF page is added
whole to exactly one parish's block by
:func:`harvester.stitcher.stitch_mega_pdf`, so page-label boundaries are
exact once the name marker is found).

Parishes are sourced from ``parishes/parish_status.json`` — the single
source of truth for "is this parish currently working?" — filtered to
``outcome == "ok"``. This list is expected to drift week to week, so nothing
here is hardcoded to a fixed parish roster.
"""

import filecmp
import html
import io
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from ocr.picture_words import carry_over
from ocr.text_extract import all_pages_have_embedded_text, extract_all_page_lines, pictures_below_a_heading

from ocr.parish_splitter import (
    split_ocr_by_parish,
    split_ocr_html_by_page_ranges,
    split_ocr_html_by_parish,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
PARISHES_OUT_DIR = DOCS_DIR / "parishes"
PARISH_STATUS_PATH = REPO_ROOT / "parishes" / "parish_status.json"

SLICE_MISSING_LINE = (
    "We couldn't show this week's newsletter for {name} here. "
    "The parish may have updated it since we last checked"
)
SLICE_MISSING_LINK_TEXT = "View the newsletter on the parish website"
RECIPES_DIR = REPO_ROOT / "parishes" / "recipes"


def parish_newsletter_page(diocese_key: str, parish_key: str, fallback: str = "") -> str:
    """The parish's own newsletter page (its recipe's start_url), else *fallback*."""
    for path in (RECIPES_DIR / diocese_key / f"{parish_key}.json", *RECIPES_DIR.glob(f"*/{parish_key}.json")):
        try:
            url = str(json.loads(path.read_text(encoding="utf-8")).get("start_url") or "").strip()
        except Exception:
            continue
        if url.startswith(("http://", "https://")):
            return url
    fb = (fallback or "").strip()
    return fb if fb.startswith(("http://", "https://")) else ""


def slice_missing_html(name: str, link: str) -> str:
    """The plain message plus a new-tab link to the parish's own newsletter page."""
    text = html.escape(SLICE_MISSING_LINE.format(name=name)) + "."
    if not link:
        return text
    return (
        f'{text} <a href="{html.escape(link, quote=True)}" target="_blank" rel="noopener noreferrer">'
        f"{SLICE_MISSING_LINK_TEXT} &rarr;</a>"
    )

# parish_status.json's `diocese` field uses the full display name; map the
# short config keys used everywhere else in ocr/generate_bulletin_pages.py.
def _diocese_status_names() -> dict[str, str]:
    """Every diocese key -> the ``diocese`` label parish_status.json uses.

    This used to be a hand-written table of seven dioceses, so the other 18
    never got parish pages (their key never matched a status row). Use the
    same table that writes parish_status.json, so the two cannot drift.
    """
    try:
        from harvester.parish_status import _RECIPE_FOLDER_DIOCESE

        return dict(_RECIPE_FOLDER_DIOCESE)
    except Exception:  # pragma: no cover - import guard for slim OCR envs
        return {
            "raphoe": "Raphoe Diocese",
            "derry": "Derry Diocese",
            "down_and_connor": "Down & Connor Diocese",
            "clogher": "Clogher Diocese",
            "cork_and_ross": "Cork and Ross Diocese",
            "achonry": "Achonry Diocese",
            "ardagh": "Ardagh and Clonmacnoise Diocese",
        }


DIOCESE_STATUS_NAMES = _diocese_status_names()

# Parishes that never get a page of their own. Dunfanaghy was here from August 2026 for its July papers with
# invented dates; the harvest now proves every date, and its 20/12/2026 paper is real, so the list is empty.
SKIP_OK_PARISH_KEYS: frozenset[str] = frozenset()

_THIS_WEEK_META = re.compile(
    r'(<p class="meta">)\s*This week(?:&#x27;|\'|&apos;)s bulletin for [^<]+</p>',
    re.IGNORECASE,
)
_STALE_NOTE_RE = re.compile(r'<p class="stale-note">')
_H1_RE = re.compile(r"(<h1>[^<]*</h1>)", re.IGNORECASE)
_META_CSS_RE = re.compile(r"(\.meta \{[^}]*\}\s*)")


def stale_parish_caption(bulletin_date: str = "", usual_day: str = "") -> tuple[str, str]:
    """Honest leftover caption. Never uses the harvest Sunday as the date.

    ``usual_day`` (harvester/arrivals.py): parishes that regularly post after the
    weekend get "This parish usually posts its newsletter by Tuesday." (Frank 07/12/2026).
    """
    from harvester.utils import format_uk_date

    raw = (bulletin_date or "").strip()
    uk = format_uk_date(raw) if raw else ""
    if uk and re.match(r"^\d{2}/\d{2}/\d{4}$", uk):
        note = f"This is the newsletter from {uk} \u2014 this week's isn't online yet"
    else:
        note = "Latest bulletin we have is not from this week"
    if usual_day:
        return f"{note}. This parish usually posts its newsletter by {usual_day}.", (
            f"{note} — this parish usually posts by {usual_day}; we check again then"
        )
    return f"{note}.", note


def apply_stale_caption_to_html(page_html: str, meta_line: str, stale_note: str) -> str:
    """Rewrite a leftover parish page so it cannot say this week."""
    text = page_html or ""
    if not text:
        return text
    meta_html = f'<p class="meta">{html.escape(meta_line)}</p>'
    if _THIS_WEEK_META.search(text):
        text = _THIS_WEEK_META.sub(meta_html, text, count=1)
    else:
        text = re.sub(r'<p class="meta">[^<]*</p>', meta_html, text, count=1)
    if stale_note and not _STALE_NOTE_RE.search(text):
        note_html = f'<p class="stale-note">{html.escape(stale_note)}</p>'
        text = _H1_RE.sub(rf"\1\n      {note_html}", text, count=1)
    if ".stale-note" not in text and _META_CSS_RE.search(text):
        extra = (
            ".stale-note { color: #7a3b00; font-size: 1rem; "
            "font-weight: 600; margin: 0.35rem 0 0.7rem; }\n    "
        )
        text = _META_CSS_RE.sub(rf"\1{extra}", text, count=1)
    return text


def relabel_leftover_parish_pages(
    out_root: Path,
    parish_status_path: Path | None = None,
    ok_keys: set[str] | None = None,
) -> list[str]:
    """Fix leftover parish HTML that is no longer ok this week."""
    keep = ok_keys or set()
    path = parish_status_path or PARISH_STATUS_PATH
    rows: dict = {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and isinstance(payload.get("parishes"), dict):
            rows = payload["parishes"]
    except (OSError, json.JSONDecodeError):
        rows = {}
    if not out_root.exists():
        return []
    from harvester.arrivals import load_log

    arrival_log = load_log()
    relabelled: list[str] = []
    for html_path in sorted(out_root.glob("*.html")):
        name = html_path.name
        if name.endswith("-ocr.html") or name.endswith("-pdf.html"):
            continue
        key = html_path.stem
        if key in keep:
            continue
        row = rows.get(key)
        iso = ""
        if isinstance(row, dict):
            iso = str(row.get("bulletin_date") or "").strip()
        from harvester.arrivals import usual_day as _usual_day

        meta_line, note = stale_parish_caption(iso, _usual_day(key, arrival_log))
        original = html_path.read_text(encoding="utf-8")
        updated = apply_stale_caption_to_html(original, meta_line, note)
        if updated != original:
            _write_text(html_path, updated)
            relabelled.append(key)
        # Drop leftover parish PDF slices — they keep last week's pages after
        # the mega no longer includes the parish (08/10/2026 Ardara.pdf).
        pdf_left = out_root / f"{key}.pdf"
        if pdf_left.exists():
            try:
                pdf_left.unlink()
            except OSError:
                pass
        for sibling in (out_root / f"{key}-ocr.html", out_root / f"{key}-pdf.html"):
            if not sibling.exists():
                continue
            try:
                body = sibling.read_text(encoding="utf-8")
            except OSError:
                continue
            stamped = apply_stale_caption_to_html(body, meta_line, note)
            if stamped != body:
                _write_text(sibling, stamped)
    return relabelled


def _write_text(path: Path, text: str) -> None:
    """Write UTF-8 HTML, stripping NULs, with an atomic replace and retries."""
    cleaned = (text or "").replace("\x00", "")
    dest = Path(path)
    tmp = dest.with_name(dest.name + ".tmp")
    last_err: OSError | None = None
    try:
        for _attempt in range(3):
            try:
                tmp.write_text(cleaned, encoding="utf-8")
                tmp.replace(dest)
                return
            except OSError as exc:
                last_err = exc
                time.sleep(0.05 * (_attempt + 1))
        if last_err is not None:
            raise last_err
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def ocr_html_from_embedded_pdf(pdf_path: Path | str) -> str | None:
    """Build OCR HTML from the PDF text layer when every page is born-digital."""
    pages = extract_all_page_lines(pdf_path)
    if not all_pages_have_embedded_text(pages) or pictures_below_a_heading(pdf_path, pages):
        return None  # St Pappin's: a typed heading, and the newsletter itself a photo below it
    from ocr.convert_bulletin import build_html_content

    return build_html_content(pages)


def _page_index_candidates(pdf_path: Path) -> list[Path]:
    """Where a mega PDF's stitcher page index may live.

    The OCR workflow stages mega PDFs in a temp directory and OCRs from
    there, so the sibling lookup found nothing and every parish fell back to
    name-banner matching — which image-only banner pages (Annagry) never
    match, leaving a blank page. The committed copy under ``docs/mega_pdf/``
    is the same stitcher output, so accept it too, but only when that
    directory holds a byte-identical copy of the PDF being sliced.
    """
    name = f"{pdf_path.stem}.pages.json"
    candidates = [pdf_path.with_name(name)]
    if not pdf_path.is_file():
        return candidates
    for folder in (DOCS_DIR / "mega_pdf", REPO_ROOT / "mega_pdf"):
        twin = folder / pdf_path.name
        try:
            same = twin.is_file() and filecmp.cmp(pdf_path, twin, shallow=False)
        except OSError:
            same = False
        if same:
            candidates.append(folder / name)
    return candidates


def load_mega_page_index(pdf_path: Path | None) -> dict[str, tuple[int, int]]:
    """Read the stitcher ``*.pages.json`` for a mega PDF, if present."""
    if not pdf_path:
        return {}
    for candidate in _page_index_candidates(Path(pdf_path)):
        if candidate.exists():
            index_path = candidate
            break
    else:
        return {}
    try:
        data = json.loads(index_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    parishes = data.get("parishes") if isinstance(data, dict) else None
    if not isinstance(parishes, dict):
        return {}
    out: dict[str, tuple[int, int]] = {}
    for key, row in parishes.items():
        if not isinstance(row, dict):
            continue
        start, end = row.get("start_page"), row.get("end_page")
        try:
            start_i, end_i = int(start), int(end)
        except (TypeError, ValueError):
            continue
        if start_i >= 1 and end_i >= start_i:
            out[str(key)] = (start_i, end_i)
    return out


def load_mega_page_meta(pdf_path: Path | None) -> dict[str, dict]:
    """Raw per-parish rows of the stitcher ``*.pages.json`` (advert pages, shortened info)."""
    if not pdf_path:
        return {}
    for candidate in _page_index_candidates(Path(pdf_path)):
        if candidate.exists():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
            except Exception:
                return {}
            rows = data.get("parishes") if isinstance(data, dict) else None
            return {str(k): v for k, v in rows.items() if isinstance(v, dict)} if isinstance(rows, dict) else {}
    return {}


def advert_pages_from_meta(meta: dict[str, dict]) -> set[int]:
    """All mega-PDF page numbers (1-indexed) the stitcher flagged as sponsor/advert pages."""
    out: set[int] = set()
    for row in meta.values():
        for n in row.get("advert_pages") or []:
            try:
                out.add(int(n))
            except (TypeError, ValueError):
                continue
    return out


def add_shortened_note(page_html: str, shortened_from: int, left_out: str, full_href: str) -> str:
    """One visible line under the meta line: nothing is hidden from readers."""
    if not shortened_from or not full_href or "shortened-note" in page_html:
        return page_html
    note = (
        '<p class="shortened-note">Shortened from '
        f"{int(shortened_from)} pages: {html.escape(left_out or 'extra pages')} left out.</p>\n      "
        f'<a class="hero-full-link" href="{html.escape(full_href)}" target="_blank" rel="noopener">'
        f"Full newsletter ({int(shortened_from)} pages)</a>"
    )
    match = re.search(r'<p class="meta">.*?</p>', page_html, re.DOTALL)
    if not match:
        return page_html
    return page_html[: match.end()] + "\n      " + note + page_html[match.end():]


def write_missing_slice_pdf(parish_name: str, reason: str) -> bytes:
    """A real one-page PDF explaining why this parish could not be sliced."""
    buf = io.BytesIO()
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas as rl_canvas
    except ImportError:
        # Minimal valid PDF so the viewer never 404s.
        return (
            b"%PDF-1.1\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R>>endobj\n"
            b"4 0 obj<</Length 44>>stream\nBT /F1 12 Tf 72 770 Td (Parish PDF unavailable) Tj ET\nendstream\nendobj\n"
            b"xref\n0 5\n0000000000 65535 f \ntrailer<</Size 5/Root 1 0 R>>\nstartxref\n0\n%%EOF\n"
        )
    c = rl_canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 780, f"{parish_name} — PDF slice unavailable")
    c.setFont("Helvetica", 11)
    y = 740
    for line in (reason or "No page range could be determined.").splitlines() or [reason]:
        c.drawString(50, y, line[:110])
        y -= 16
        if y < 80:
            break
    c.setFont("Helvetica", 10)
    c.drawString(50, y - 12, "This is not the whole diocese newsletter. See the parish's own website for this week's copy.")
    c.save()
    return buf.getvalue()


@dataclass(frozen=True)
class OkParish:
    key: str
    display_name: str
    url: str
    bulletin_date: str = ""


def parish_page_date_bits(
    harvest_iso: str,
    parish_iso: str,
    display_name: str,
    diocese_name: str,
    also: bool = False,
) -> tuple[str, str, str]:
    """Return (title date, meta line, masthead ISO) for one parish page.

    *also*: the paper of an earlier Sunday that is for this Sunday too (parishes/also_for_later_sundays.json).

    ``parish_iso`` is the date printed on that bulletin. A different day is
    the latest bulletin we have, not this Sunday. A blank date is left blank.
    Hiding the body is a separate decision: an English issue date before this
    harvest week drops the text, and 08/11/2026 is not written onto that body.
    """
    from ocr.generate_bulletin_pages import format_uk_date

    harvest = (harvest_iso or "").strip()[:10]
    parish = (parish_iso or "").strip()[:10]
    harvest_uk = format_uk_date(harvest) if harvest else ""
    name = (display_name or "").strip() or "this parish"
    diocese = (diocese_name or "").strip() or "this diocese"
    if also and parish and harvest and parish != harvest:
        parish_uk = format_uk_date(parish)
        meta = (
            f"The bulletin of {parish_uk} for {name}. We found no newer one, and it covers this Sunday too, {harvest_uk}. "
            f"Also in the {diocese} newsletters."
        )
        return parish_uk, meta, parish
    if parish and harvest and parish != harvest:
        parish_uk = format_uk_date(parish)
        meta = (
            f"Latest bulletin we have for {name}: {parish_uk} "
            f"(not this Sunday {harvest_uk}). "
            f"Also in the {diocese} newsletters."
        )
        return parish_uk, meta, parish
    if parish and (not harvest or parish == harvest):
        shown = format_uk_date(parish)
        when = "This week's bulletin" if harvest and parish == harvest else "Bulletin"
        meta = (
            f"{when} for {name} — {shown}. "
            f"Also in the {diocese} newsletters."
        )
        return shown, meta, parish
    meta = f"Bulletin for {name}. Also in the {diocese} newsletters."
    return "", meta, ""


def load_ok_parishes(diocese_key: str, parish_status_path: Path | None = None) -> list[OkParish]:
    """Every parish in *diocese_key* with ``outcome == "ok"`` this week, A-Z."""
    path = parish_status_path or PARISH_STATUS_PATH
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    parishes = data.get("parishes")
    if not isinstance(parishes, dict):
        return []
    target_diocese = DIOCESE_STATUS_NAMES.get(diocese_key, diocese_key)
    out: list[OkParish] = []
    for key, row in parishes.items():
        if not isinstance(row, dict):
            continue
        if row.get("outcome") != "ok":
            continue
        if str(key) in SKIP_OK_PARISH_KEYS:
            continue
        if row.get("diocese") != target_diocese:
            continue
        display_name = str(row.get("display_name") or key).strip() or str(key)
        url = str(row.get("url") or "").strip()
        bulletin_date = str(row.get("bulletin_date") or "").strip()[:10]
        out.append(
            OkParish(
                key=str(key),
                display_name=display_name,
                url=url,
                bulletin_date=bulletin_date,
            )
        )
    out.sort(key=lambda p: p.display_name.lower())
    return out


def slice_pdf_pages(pdf_path: Path, start_page: int, end_page: int) -> bytes | None:
    """Extract 1-indexed inclusive pages ``[start_page, end_page]`` from
    *pdf_path* into a small standalone PDF. Returns ``None`` on any error
    (missing/corrupt PDF) so callers can fall back gracefully."""
    try:
        reader = PdfReader(str(pdf_path))
    except Exception:
        return None
    total = len(reader.pages)
    if total == 0:
        return None
    start = max(1, min(int(start_page), total))
    end = max(start, min(int(end_page), total))
    writer = PdfWriter()
    for idx in range(start - 1, end):
        writer.add_page(reader.pages[idx])
    buf = io.BytesIO()
    try:
        writer.write(buf)
    except Exception:
        return None
    return buf.getvalue()


def _render_other_parishes_grid(parishes: list[OkParish], current_key: str) -> str:
    """Internal A-Z link grid to this diocese's other parish pages (same
    directory, relative hrefs) — the per-parish sibling of
    :func:`ocr.generate_bulletin_pages.render_parish_link_grid`."""
    others = [p for p in parishes if p.key != current_key]
    if not others:
        return '<p class="empty-state">No other parish bulletin pages are available yet for this diocese.</p>'
    items = []
    blank = 'target="_blank" rel="noopener noreferrer"'
    for parish in others:
        href = f"{parish.key}.html"
        items.append(
            (
                '<li class="parish-item" data-name="{name_key}">'
                '<a class="parish-link" href="{href}" {blank}>{name}</a></li>'
            ).format(
                name_key=html.escape(parish.display_name.lower(), quote=True),
                href=html.escape(href, quote=True),
                name=html.escape(parish.display_name),
                blank=blank,
            )
        )
    return (
        '<div id="parish-empty" class="empty-state" hidden>No matching parishes found.</div>'
        f'<ul id="parish-grid" class="parish-grid">{"".join(items)}</ul>'
    )


def write_parish_pages_for_diocese(
    diocese_key: str,
    bulletin_date: str,
    pdf_path: Path,
    raw_ocr_fragment: str,
    diocese_pdf_href: str,
    out_dir: Path | None = None,
    parish_status_path: Path | None = None,
    preserve_existing_pdfs: bool = False,
    given_words: dict[str, str] | None = None,
    read_by_a_person: set[str] | None = None,
) -> list[str]:
    """Generate one bulletin page per currently-"ok" parish in *diocese_key*.

    *given_words* holds the text of a scanned paper that a person read, by parish key. A paper in
    *read_by_a_person* is this week's even when its heading still has an older date (Greenhills printed
    "20 November" on its Fourth Sunday of Advent paper), so it is not hidden for that date. Left out, they
    are the ones noted for this week in parishes/read_by_a_person.json.

    *pdf_path* is the diocese's local mega PDF and *raw_ocr_fragment* is its
    OCR HTML **before** ``tighten_ocr_paragraphs`` regroups paragraphs (see
    :func:`ocr.generate_bulletin_pages.write_viewer_page`, which has both on
    hand already) — both come from the single existing harvest+OCR run, no
    re-fetch or re-OCR happens here.

    Page ranges come first from the stitcher's ``*.pages.json`` (authoritative),
    then from name-marker matching in the mega OCR HTML. If a parish is ``ok``
    but cannot be sliced, the page says so with a real reason and a local
    one-page explanation PDF — it does **not** pretend the diocese mega is
    this parish's bulletin, and it does not link to a missing 404 file.

    Returns the list of parish keys a page was written for.
    """
    from ocr.generate_bulletin_pages import (
        DIOCESES,
        DioceseConfig,
        _fragment_to_plain_text,
        count_pdf_pages,
        render_bulletin_viewer_shell,
        render_ocr_standalone_page,
        render_pdf_standalone_page,
        tighten_ocr_paragraphs,
    )

    from harvester.hero_images import parish_hero
    from harvester.keep_this_week import papers_for_this_sunday_too, read_papers
    from harvester.parish_aliases import canonical_key

    config = DIOCESES[diocese_key]
    parishes = load_ok_parishes(diocese_key, parish_status_path)
    if read_by_a_person is None:
        read_by_a_person = set(read_papers(bulletin_date, parish_status_path or PARISH_STATUS_PATH))
    also = papers_for_this_sunday_too(bulletin_date, parish_status_path or PARISH_STATUS_PATH)
    out_root = out_dir or (PARISHES_OUT_DIR / diocese_key)
    if not parishes:
        relabel_leftover_parish_pages(
            out_root,
            parish_status_path=parish_status_path,
            ok_keys=set(),
        )
        return []

    entries = [(p.key, p.display_name) for p in parishes]
    page_index = load_mega_page_index(pdf_path)
    page_meta = load_mega_page_meta(pdf_path)
    if page_index:
        html_chunks = split_ocr_html_by_page_ranges(raw_ocr_fragment, page_index)
        for key, (start, end) in page_index.items():
            chunk = html_chunks.get(key)
            if chunk is None:
                continue
            if chunk.start_page is None:
                html_chunks[key] = chunk._replace(start_page=start, end_page=end)
    else:
        html_chunks = split_ocr_html_by_parish(raw_ocr_fragment, entries)
    # A missing OCR slice must not be substituted with another parish's
    # notice that happens to mention this parish. Use name matching only
    # for legacy runs without a stitcher page map.
    text_chunks = {}
    if not page_index:
        plain_text = _fragment_to_plain_text(tighten_ocr_paragraphs(raw_ocr_fragment or ""))
        text_chunks = split_ocr_by_parish(plain_text, entries)

    mega_exists = bool(pdf_path and Path(pdf_path).exists())
    try:
        total_pages = count_pdf_pages(pdf_path) if mega_exists else 0
    except Exception:
        total_pages = 0
        mega_exists = False

    out_root = out_dir or (PARISHES_OUT_DIR / diocese_key)
    out_root.mkdir(parents=True, exist_ok=True)

    diocese_label = config.display_name.replace(" Diocese", "").upper()
    written: list[str] = []
    sliced_keys: list[str] = []
    missing_keys: list[str] = []

    for parish in parishes:
        try:
            # One newsletter for several parishes is in the book once, under the parish that publishes it.
            # The others show those same pages: Touraneena said "we couldn't show it" while Ardfinnan had it (20/12/2026).
            book_key = parish.key if parish.key in page_index else canonical_key(parish.key)
            chunk = html_chunks.get(book_key)
            indexed = page_index.get(book_key)
            start_page = (indexed[0] if indexed else None) or (chunk.start_page if chunk else None)
            end_page = (indexed[1] if indexed else None) or (chunk.end_page if chunk else None)
            has_range = bool(start_page and end_page)
            pdf_bytes = (
                slice_pdf_pages(pdf_path, start_page, end_page)
                if (has_range and mega_exists and total_pages)
                else None
            )
            if pdf_bytes is not None and len(pdf_bytes) < 32:
                pdf_bytes = None

            if pdf_bytes:
                pdf_out = out_root / f"{parish.key}.pdf"
                existing_ok = (
                    preserve_existing_pdfs
                    and pdf_out.exists()
                    and pdf_out.stat().st_size > 2048
                )
                if not existing_ok:
                    pdf_out.write_bytes(pdf_bytes)
                pdf_href = f"{parish.key}.pdf"
                fail_reason = ""
                fail_link = ""
                sliced_keys.append(parish.key)
            else:
                fail_reason = SLICE_MISSING_LINE.format(name=parish.display_name)
                fail_link = parish_newsletter_page(diocese_key, parish.key, parish.url.split("?")[0])
                stub = out_root / f"{parish.key}.pdf"
                if stub.exists():
                    stub.unlink()
                pdf_href = ""
                missing_keys.append(parish.key)

            slice_pdf = out_root / f"{parish.key}.pdf"
            embedded_html = None
            if slice_pdf.exists() and not fail_reason:
                embedded_html = (given_words or {}).get(parish.key)
                if not embedded_html and (embedded_html := ocr_html_from_embedded_pdf(slice_pdf)):
                    embedded_html = carry_over(embedded_html, chunk.html if chunk else "", start_page)

            if embedded_html:
                # Sponsor/advert pages stay in the PDF but not in the text.
                meta_row = page_meta.get(book_key) or {}
                if start_page and meta_row.get("advert_pages"):
                    from ocr.parish_splitter import drop_pages_from_fragment

                    local = {int(n) - int(start_page) + 1 for n in meta_row["advert_pages"]}
                    embedded_html = drop_pages_from_fragment(embedded_html, local)
                ocr_fragment = embedded_html
            elif chunk and chunk.html.strip():
                ocr_fragment = chunk.html
            else:
                fallback_text = (text_chunks.get(parish.key) or "").strip()
                if fallback_text:
                    lines = [html.escape(ln) for ln in fallback_text.splitlines() if ln.strip()]
                    ocr_fragment = (
                        '<div class="ocr-failed-banner" role="status">'
                        "ℹ️ Matched by parish name only (not exact PDF pages) this week — check the "
                        "PDF above for the definitive version.</div>\n"
                        "<p>" + "<br>\n".join(lines) + "</p>"
                    )
                else:
                    why_html = (
                        slice_missing_html(parish.display_name, fail_link)
                        if fail_reason
                        else html.escape(
                            "No searchable text was found for this parish in this week's text version."
                        )
                    )
                    ocr_fragment = (
                        '<div class="ocr-failed-banner" role="status">'
                        f"ℹ️ {why_html}</div>"
                    )

            from ocr.bulletin_layout import (
                NO_BULLETIN_THIS_SUNDAY,
                leading_parish_issue_iso,
                mark_seen,
                read_parish_issue_date,
                structure_ocr_html,
            )

            seen = parish.key in read_by_a_person or parish.key in also
            shown = also.get(parish.key) or bulletin_date
            ocr_fragment = structure_ocr_html(
                tighten_ocr_paragraphs(ocr_fragment),
                bulletin_date="" if seen else bulletin_date,
                single_parish_name=parish.display_name,
            )
            if seen:
                head, close, rest = ocr_fragment.partition("</header>")
                ocr_fragment = mark_seen(head + close, bulletin_date, shown) + rest
            # The date on the paper, not the file name or the harvest Sunday.
            # A withheld body no longer contains that date, so read the masthead mark.
            printed_iso = shown if seen else leading_parish_issue_iso(ocr_fragment)
            if not printed_iso:
                printed_iso = read_parish_issue_date(
                    _fragment_to_plain_text(ocr_fragment),
                    not_after=bulletin_date,
                )
            uk_date, base_meta, masthead_iso = parish_page_date_bits(
                bulletin_date,
                printed_iso,
                parish.display_name,
                config.display_name,
                also=parish.key in also,
            )
            # structure_ocr_html marks an English issue date before this week.
            # An Irish date line, or no date, is not marked and the body stays.
            stale_issue = 'data-no-bulletin="1"' in ocr_fragment
            if stale_issue:
                uk_date, base_meta, masthead_iso = "", NO_BULLETIN_THIS_SUNDAY, ""
                meta_line = base_meta
                pdf_href = ""
                stale_pdf = out_root / f"{parish.key}.pdf"
                if stale_pdf.exists():
                    try:
                        stale_pdf.unlink()
                    except OSError:
                        pass
            elif fail_reason:
                meta_line = f"{base_meta} {fail_reason}."
            else:
                meta_line = base_meta

            parish_config = DioceseConfig(
                key=parish.key,
                display_name=parish.display_name,
                headline=f"{parish.display_name} Parish Bulletin",
                evidence_path=config.evidence_path,
                pdf_filename=f"{parish.key}.pdf",
            )
            pdf_standalone_href = f"{parish.key}-pdf.html"
            ocr_standalone_href = f"{parish.key}-ocr.html"
            viewer_filename = f"{parish.key}.html"

            page_title = f"{parish.display_name} Bulletin"
            if uk_date:
                page_title = f"{page_title} — {uk_date}"
            hero = parish_hero(parish.key, diocese_key)
            page_html = render_bulletin_viewer_shell(
                page_title=page_title,
                diocese_label=diocese_label,
                display_name=parish.display_name,
                headline=f"{parish.display_name} Parish Bulletin",
                meta_line=meta_line,
                back_href=f"../../dioceses/{diocese_key}/index.html",
                back_label=f"← Back to {config.display_name.removesuffix(' Diocese').strip()} newsletters",
                download_label="Download (PDF)",
                pdf_href=pdf_href,
                pdf_download_href=pdf_href,
                pdf_standalone_href=pdf_standalone_href,
                ocr_standalone_href=ocr_standalone_href,
                ocr_fragment=ocr_fragment,
                parish_section_heading=f"Other {diocese_label} Parishes",
                parish_links_html=_render_other_parishes_grid(parishes, parish.key),
                stale_note="" if stale_issue else fail_reason,
                hero_image=hero.image if hero else "",
                hero_text=f"Mass times, notices and parish news from {parish.display_name}.",
                hero_credit=hero.credit if hero else "",
                hero_place=hero.place if hero else "",
                hero_position=hero.position if hero else "center",
            )
            if fail_reason and not stale_issue:
                plain_note = f'<p class="stale-note">{html.escape(fail_reason)}</p>'
                page_html = page_html.replace(
                    plain_note,
                    f'<p class="stale-note">{slice_missing_html(parish.display_name, fail_link)}</p>',
                    1,
                )
            if stale_issue:
                page_html = detach_parish_pdf(page_html)
            else:
                meta_row = page_meta.get(parish.key) or {}
                full_rel = str(meta_row.get("full_pdf") or "")
                full_src = (Path(pdf_path).parent / full_rel) if full_rel else None
                if meta_row.get("shortened_from") and full_src and full_src.exists() and pdf_href:
                    full_out = out_root / f"{parish.key}-full.pdf"
                    full_out.write_bytes(full_src.read_bytes())
                    page_html = add_shortened_note(
                        page_html,
                        int(meta_row["shortened_from"]),
                        str(meta_row.get("left_out") or ""),
                        full_out.name,
                    )
            _write_text(out_root / viewer_filename, page_html)
            pdf_page = render_pdf_standalone_page(
                parish_config,
                masthead_iso,
                pdf_href=pdf_href,
                viewer_href=viewer_filename,
            )
            if stale_issue:
                pdf_page = detach_parish_pdf(pdf_page)
            _write_text(out_root / f"{parish.key}-pdf.html", pdf_page)
            _write_text(
                out_root / f"{parish.key}-ocr.html",
                render_ocr_standalone_page(
                    parish_config,
                    masthead_iso,
                    ocr_fragment,
                    viewer_href=viewer_filename,
                ),
            )
            written.append(parish.key)
        except Exception as exc:
            print(f"Skipped {parish.key} ({type(exc).__name__}: {exc})")
            continue

    from harvester.parish_status import apply_slice_missing

    apply_slice_missing(
        sliced_keys=sliced_keys,
        missing_keys=missing_keys,
        status_path=parish_status_path or PARISH_STATUS_PATH,
    )

    leftover = relabel_leftover_parish_pages(
        out_root,
        parish_status_path=parish_status_path,
        ok_keys={p.key for p in parishes},
    )
    if leftover:
        print(f"  Relabelled {len(leftover)} leftover parish page(s) as not this week")
    return written


_PANEL_RE = re.compile(
    r'(<div id="ocr-panel">\s*)(.*?)(\s*</div>\s*<div class="note-box">)',
    re.DOTALL | re.IGNORECASE,
)
_OCR_BODY_RE = re.compile(
    r'(<div class="ocr-body"[^>]*>\s*)(.*?)(\s*</div>\s*<p class="note-box">)',
    re.DOTALL | re.IGNORECASE,
)
_TITLE_DATE_RE = re.compile(
    r"\s+(?:—|–|&mdash;|&#8212;)\s+\d{2}/\d{2}/\d{4}\s*$"
)
_LINE_DATE_RE = re.compile(r"\s*·\s*\d{2}/\d{2}/\d{4}\s*$")


def _parish_display_name(page_html: str, fallback: str) -> str:
    match = re.search(r"<h1>(.*?)</h1>", page_html, re.DOTALL | re.IGNORECASE)
    if not match:
        return fallback
    text = html.unescape(re.sub(r"<[^>]+>", "", match.group(1))).strip()
    text = re.sub(r"\s+Parish Bulletin\s*$", "", text).strip()
    return text or fallback


def _replace_meta(page_html: str, meta: str) -> str:
    repl = f'<p class="meta">{html.escape(meta)}</p>'
    if not re.search(r'<p class="meta">', page_html):
        return page_html
    return re.sub(r'<p class="meta">.*?</p>', repl, page_html, count=1, flags=re.DOTALL)


def _replace_title_date(page_html: str, uk: str) -> str:
    def repl(match: re.Match[str]) -> str:
        inner = _TITLE_DATE_RE.sub("", match.group(1))
        if uk:
            inner = f"{inner} — {uk}"
        return f"<title>{inner}</title>"

    return re.sub(r"<title>(.*?)</title>", repl, page_html, count=1, flags=re.DOTALL)


def _replace_title_line_date(page_html: str, uk: str) -> str:
    def repl(match: re.Match[str]) -> str:
        inner = _LINE_DATE_RE.sub("", match.group(1))
        if uk:
            inner = f"{inner} · {uk}"
        return f'<span class="title-line">{inner}</span>'

    return re.sub(
        r'<span class="title-line">(.*?)</span>',
        repl,
        page_html,
        count=1,
        flags=re.DOTALL,
    )


_PDF_ANCHOR_RE = re.compile(
    r'<a\b[^>]*\b(?:href="[^"]*\.pdf[^"]*"|class="[^"]*pdf[^"]*")[^>]*>.*?</a>',
    re.IGNORECASE | re.DOTALL,
)
_PDF_ATTR_RE = re.compile(r'(data-pdf-url|data-pdf-src)="[^"]*"', re.IGNORECASE)
_PDF_PREVIEW_ATTR_RE = re.compile(r'\sdata-pdf-preview="[^"]*"', re.IGNORECASE)
_PDF_PREVIEW_IMG_RE = re.compile(r'<img class="pdf-first-preview"[^>]*>', re.IGNORECASE)
_PDF_LOADING_RE = re.compile(
    r"Loading PDF.+?to open\.",
    re.DOTALL,
)


def detach_parish_pdf(page_html: str) -> str:
    """Stop a current-week page from opening a bulletin that is not this Sunday."""
    from ocr.bulletin_layout import NO_BULLETIN_THIS_SUNDAY

    text = _PDF_ANCHOR_RE.sub("", page_html or "")
    text = _PDF_ATTR_RE.sub(r'\1=""', text)
    text = _PDF_PREVIEW_ATTR_RE.sub("", text)
    text = _PDF_PREVIEW_IMG_RE.sub("", text)
    text = _PDF_LOADING_RE.sub(NO_BULLETIN_THIS_SUNDAY, text, count=1)
    return text


def refresh_parish_page_html(
    page_html: str,
    harvest_iso: str,
    display_name: str,
    diocese_name: str,
) -> tuple[str, str]:
    """Return the page for this Sunday. An older body is not left on the page."""
    match = _PANEL_RE.search(page_html or "")
    if not match:
        return page_html, ""
    from ocr.bulletin_layout import (
        NO_BULLETIN_THIS_SUNDAY,
        _html_to_issue_text,
        also_printed,
        body_should_be_hidden,
        read_parish_issue_date,
        restamp_masthead_dates,
        seen_for,
        withhold_stale_issue_bodies,
    )

    structured = restamp_masthead_dates(match.group(2), not_after=harvest_iso)
    plain = _html_to_issue_text(structured)
    seen = seen_for(structured, harvest_iso)
    also = also_printed(structured, harvest_iso)
    printed = (also or harvest_iso) if seen else read_parish_issue_date(plain, not_after=harvest_iso)
    already_hidden = (
        'data-no-bulletin="1"' in structured and NO_BULLETIN_THIS_SUNDAY in plain
    )
    hide = not seen and (body_should_be_hidden(plain, harvest_iso) or already_hidden)
    if hide:
        uk, meta = "", NO_BULLETIN_THIS_SUNDAY
    else:
        uk, meta, _iso = parish_page_date_bits(
            harvest_iso,
            printed,
            display_name,
            diocese_name,
            also=bool(also),
        )
    structured = withhold_stale_issue_bodies(structured, harvest_iso)
    updated = page_html[: match.start(2)] + structured + page_html[match.end(2) :]
    updated = _replace_meta(updated, meta)
    updated = _replace_title_date(updated, uk)
    if hide:
        updated = detach_parish_pdf(updated)
    return updated, uk


def restamp_published_parish_pages(
    harvest_iso: str,
    root: Path | None = None,
) -> list[Path]:
    """Rewrite parish HTML already on disk so the caption matches the printed date."""
    from ocr.generate_bulletin_pages import DIOCESES

    out_root = root or PARISHES_OUT_DIR
    changed: list[Path] = []
    if not out_root.exists():
        return changed
    for viewer in sorted(out_root.glob("*/*.html")):
        if viewer.name.endswith(("-ocr.html", "-pdf.html")):
            continue
        config = DIOCESES.get(viewer.parent.name)
        if config is None:
            continue
        original = viewer.read_text(encoding="utf-8")
        name = _parish_display_name(original, viewer.stem)
        updated, uk = refresh_parish_page_html(
            original,
            harvest_iso,
            name,
            config.display_name,
        )
        if updated != original:
            _write_text(viewer, updated)
            changed.append(viewer)
        panel = _PANEL_RE.search(updated)
        structured = panel.group(2) if panel else ""
        stale_page = 'data-no-bulletin="1"' in updated
        for suffix in ("-ocr.html", "-pdf.html"):
            sibling = viewer.with_name(viewer.stem + suffix)
            if not sibling.exists():
                continue
            sib = sibling.read_text(encoding="utf-8")
            new = _replace_title_date(sib, uk)
            new = _replace_title_line_date(new, uk)
            if suffix == "-ocr.html" and structured:
                body = _OCR_BODY_RE.search(new)
                if body:
                    new = new[: body.start(2)] + structured + new[body.end(2) :]
            if stale_page and suffix == "-pdf.html":
                new = detach_parish_pdf(new)
            if new != sib:
                _write_text(sibling, new)
                changed.append(sibling)
    return changed
