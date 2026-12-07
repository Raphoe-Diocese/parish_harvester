"""Refuse confirmed mismatches in staged OCR before touching public HTML."""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path

KEY_RE = re.compile(r"[a-z][a-z0-9_]*")
DAY_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
SHA_RE = re.compile(r"[a-f0-9]{64}")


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


def _pending(path: Path, dio: str, edition: str) -> None:
    name = html.escape(dio.replace("_", " ").title())
    date = html.escape(edition)
    target = html.escape(f"/dioceses/{dio.replace('_', '-')}/", quote=True)
    path.write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{name} newsletter text temporarily unavailable</title>'
        f'<h1>Searchable text for {name}, {date}, is being checked</h1>'
        '<p>The text does not match the newsletter PDF for this edition. '
        f'<a href="{target}">Open the diocese page for the original PDF</a>.</p></html>\n',
        encoding="utf-8",
    )


def apply(site: Path) -> tuple[int, int, int]:
    verified = withheld = legacy = 0
    bulletins = site / "bulletins"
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
        if actual == wanted:
            verified += 1
            continue
        bound = actual[2] == wanted[2] or actual[3] == wanted[3]
        if not bound:
            # A legacy output can have been regenerated without the receipt.
            # Do not hide text on the strength of a receipt for neither file.
            legacy += 1
            print(f"::warning::{dio} {edition} receipt does not identify either staged text file.")
            continue
        withheld += 1
        print(f"::warning::{dio} {edition} OCR identity conflict; original PDF remains published.")
        for i, path in enumerate((viewer, text), start=2):
            if path.exists() and (actual[:2] != wanted[:2] or actual[i] != wanted[i]):
                _pending(path, dio, edition)
    print(f"OCR sources: {verified} verified, {withheld} conflicts withheld, {legacy} not yet verified.")
    return verified, withheld, legacy


if __name__ == "__main__":
    if sys.argv[1] == "--candidate":
        raise SystemExit(0 if candidate_is_bound(Path(sys.argv[2]), Path(sys.argv[3])) else 1)
    apply(Path(sys.argv[1]))
