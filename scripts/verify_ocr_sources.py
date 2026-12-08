"""Refuse confirmed mismatches in staged OCR before touching public HTML."""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from harvester.diocese_intro import public_diocese_slug, recipe_folder_name

KEY_RE = re.compile(r"[a-z][a-z0-9_]*")
DAY_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
SHA_RE = re.compile(r"[a-f0-9]{64}")
_EMBEDDED_TEXT = re.compile(
    r'(<div id="ocr-panel">)\s*(.*?)\s*(</div>\s*<div class="note-box">)',
    re.IGNORECASE | re.DOTALL,
)
_STANDALONE_TEXT = re.compile(
    r'<div class="ocr-body(?:\s[^"]*)?"[^>]*>\s*(.*?)\s*</div>\s*'
    r'(?:<p class="note-box">|</main>)',
    re.IGNORECASE | re.DOTALL,
)
_READER_PDF = re.compile(r'\bdata-pdf-(?:src|url)="([^"]+)"', re.IGNORECASE)
_READER_TEXT = re.compile(r'<a class="ocr-open-text" href="([^"]+)"', re.IGNORECASE)
_HOLDING = '<p class="ocr-pending">Searchable text is being checked against the original newsletter PDF above.</p>'
_STANDALONE_HOLDING = "The text does not match the newsletter PDF for this edition."


def sha(path: Path) -> str:
    try:
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError:
        return ""


def _json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _reference(reference: object, name: str) -> str:
    if not isinstance(reference, dict) or reference.get("name") != name:
        return ""
    value = reference.get("sha256")
    return value if isinstance(value, str) and SHA_RE.fullmatch(value) else ""


def candidate_is_bound(pdf: Path, bulletins: Path) -> bool:
    dio = pdf.name.removesuffix("_mega_bulletin.pdf")
    index = pdf.with_suffix(".pages.json")
    edition = _json(index).get("date")
    if not (KEY_RE.fullmatch(dio) and isinstance(edition, str) and DAY_RE.fullmatch(edition)):
        return False
    viewer = bulletins / f"{dio}-{edition}.html"
    text = bulletins / f"{dio}-{edition}-ocr.html"
    receipt = _json(bulletins / f"{dio}-{edition}.receipt.json")
    if receipt.get("schema_version") != 1 or receipt.get("diocese") != dio or receipt.get("edition") != edition:
        return False
    ocr = receipt.get("ocr")
    if not isinstance(ocr, dict):
        return False
    checks = ((pdf, receipt.get("pdf")), (index, receipt.get("page_map")),
              (viewer, ocr.get("viewer")), (text, ocr.get("text")))
    for path, ref in checks:
        wanted = _reference(ref, path.name)
        if not wanted or sha(path) != wanted:
            return False
    return True


def _pending(path: Path, dio: str, edition: str, current: Path | None) -> None:
    name = html.escape(dio.replace("_", " ").title())
    date = html.escape(edition)
    slug = current.parent.name if current else public_diocese_slug(dio)
    target = html.escape(f"/dioceses/{slug}/", quote=True)
    path.write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{name} newsletter text temporarily unavailable</title>'
        f'<h1>Searchable text for {name}, {date}, is being checked</h1>'
        f'<p class="ocr-pending">{_STANDALONE_HOLDING} '
        f'<a href="{target}">Open the diocese page for the original PDF</a>.</p></html>\n',
        encoding="utf-8",
    )


def _reader_paths(source: str, pattern: re.Pattern[str]):
    for link in pattern.findall(source):
        try:
            yield urlsplit(html.unescape(link))
        except ValueError:
            continue


def _is_current_issue(source: str, dio: str, edition: str) -> bool | None:
    """Use generated reader URLs to identify the issue; never search prose."""
    pdf_dates = [
        parse_qs(url.query).get("d", [])
        for url in _reader_paths(source, _READER_PDF)
        if url.path.endswith(f"/{dio}_mega_bulletin.pdf")
    ]
    dates = {day for values in pdf_dates for day in values}
    if dates:
        return dates == {edition}
    titles = [Path(url.path).name for url in _reader_paths(source, _READER_TEXT)]
    for title in titles:
        match = re.fullmatch(rf"{re.escape(dio)}-(\d{{4}}-\d{{2}}-\d{{2}})(?:-ocr)?\.html", title)
        if match:
            return match[1] == edition
    return None


def _identified_fragments(*sources: tuple[Path, re.Pattern[str], int]):
    for path, pattern, group in sources:
        artifact = pattern.search(path.read_text(encoding="utf-8"))
        if artifact and artifact[group].strip():
            yield artifact[group].strip()


def _reconcile_embedded(
    current: Path | None, dio: str, edition: str, *, pair_matches: bool, fragments: list[str],
) -> None:
    """Publish exactly the receipt-bound body, or hold this issue's text.

    The current diocese renderer can reformat or omit headings, so byte
    equality of the HTML fragment is not a reliable mismatch guard. Only
    rewrite pages demonstrably using this edition (or a literal copied body
    on old templates with no issue marker). Keep the actual PDF and the
    parish reader pages available.
    """
    if current is None:
        return
    source = current.read_text(encoding="utf-8")
    embedded = _EMBEDDED_TEXT.search(source)
    if not embedded:
        return
    issue = _is_current_issue(source, dio, edition)
    body = embedded[2].strip()
    if issue is False or (issue is None and body not in fragments):
        return
    replacement = fragments[0] if pair_matches and fragments else _HOLDING
    if body == replacement:
        return
    start, end = embedded.span(2)
    current.write_text(source[:start] + replacement + source[end:], encoding="utf-8")


def apply(site: Path) -> tuple[int, int, int]:
    verified = withheld = legacy = 0
    bulletins = site / "bulletins"
    current_pages = {
        recipe_folder_name(p.parent.name): p
        for p in sorted((site / "dioceses").glob("*/index.html"))
    }
    for index in sorted((site / "mega_pdf").glob("*_mega_bulletin.pages.json")):
        dio = index.name.removesuffix("_mega_bulletin.pages.json")
        edition = _json(index).get("date")
        if not (KEY_RE.fullmatch(dio) and isinstance(edition, str) and DAY_RE.fullmatch(edition)):
            continue
        pdf = index.with_suffix("").with_suffix(".pdf")
        viewer = bulletins / f"{dio}-{edition}.html"
        text = bulletins / f"{dio}-{edition}-ocr.html"
        if not (viewer.is_file() or text.is_file()):
            continue
        sidecar = bulletins / f"{dio}-{edition}.receipt.json"
        receipt = _json(sidecar)
        ocr = receipt.get("ocr")
        if not isinstance(ocr, dict):
            ocr = {}
        wanted = (
            _reference(receipt.get("pdf"), pdf.name),
            _reference(receipt.get("page_map"), index.name),
            _reference(ocr.get("viewer"), viewer.name),
            _reference(ocr.get("text"), text.name),
        )
        if (receipt.get("schema_version") != 1 or receipt.get("diocese") != dio
                or receipt.get("edition") != edition or not all(wanted)):
            legacy += 1
            if sidecar.exists():
                print(f"::warning::{dio} {edition} has an unrecognised OCR receipt; no validation asserted.")
            continue
        actual = (sha(pdf), sha(index), sha(viewer), sha(text))
        pair_matches = actual[:2] == wanted[:2]
        identified_sources = [
            (path, pattern, group)
            for i, (path, pattern, group) in enumerate(
                ((viewer, _EMBEDDED_TEXT, 2), (text, _STANDALONE_TEXT, 1)), start=2
            )
            if actual[i] == wanted[i]
        ]
        # A repeat/stale deployment may already carry the dated hold pages.
        # Those are explicit evidence of a previous conflict, unlike HTML
        # that simply has no matching receipt (which stays a legacy result).
        already_held = any(
            path.is_file() and _STANDALONE_HOLDING in path.read_text(encoding="utf-8")
            for path in (viewer, text)
        )
        if not identified_sources and not already_held:
            legacy += 1
            print(f"::warning::{dio} {edition} receipt does not identify either staged text file.")
            continue

        current = current_pages.get(dio)
        fragments = list(_identified_fragments(*identified_sources))
        # A verified but unusually formatted legacy body does not supply
        # enough structure to replace another confirmed matching result.
        if not pair_matches or fragments or (already_held and not identified_sources):
            _reconcile_embedded(current, dio, edition, pair_matches=pair_matches, fragments=fragments)
        if actual == wanted:
            verified += 1
            continue
        withheld += 1
        print(f"::warning::{dio} {edition} OCR identity conflict; original PDF remains published.")
        for i, path in enumerate((viewer, text), start=2):
            if path.exists() and (not pair_matches or actual[i] != wanted[i]):
                _pending(path, dio, edition, current)
    print(f"OCR sources: {verified} verified, {withheld} conflicts withheld, {legacy} not yet verified.")
    return verified, withheld, legacy


if __name__ == "__main__":
    if sys.argv[1] == "--candidate":
        raise SystemExit(0 if candidate_is_bound(Path(sys.argv[2]), Path(sys.argv[3])) else 1)
    apply(Path(sys.argv[1]))
