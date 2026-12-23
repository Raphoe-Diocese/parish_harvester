"""Check actual public files after release restoration and before compiling listings."""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from harvester.bulletin_freshness import future_sunday_heading
from harvester.diocese_intro import public_diocese_slug
from harvester import parish_links
from scripts.add_holding_pages import holding_page, lead_nowhere
from scripts.enrich_site import _status_diocese_folder
from scripts.offload_pdfs import _ATTR

EXCEPTIONS = Path(__file__).resolve().parents[1] / "parishes/publication_exceptions.json"
EMPTY = re.compile(r'<a\b(?=[^>]*\b(?:download|pdf-))[^>]*\bhref=["\']\s*["\'][^>]*>.*?</a>', re.I | re.S)
PANEL = re.compile(r'(?:<h2[^>]*>[^<]*PDF[^<]*</h2>\s*)?<div id="panel-pdf".*?(?=<h2[^>]*>[^<]*</h2>\s*<div id="panel-ocr"|<div id="panel-ocr")', re.S)
NOTICE = '<p class="pdf-unavailable">The original PDF is unavailable. The text is retained for reference.</p>'


def missing(site, page, text):
    for match in _ATTR.finditer(text):
        url = urlsplit(urljoin('/' + page.relative_to(site).as_posix(), html.unescape(match['url'])))
        if url.netloc and url.hostname not in ('www.parishpress.ie', 'parishpress.ie'):
            continue
        rel = unquote(url.path).lstrip('/')
        if rel.startswith('parishes/') and ('..' in Path(rel).parts or not (site / rel).is_file()):
            yield match['url']


def pdf_problem(pdf, record, target):
    import fitz
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest == record.get("sha256") and target.isoformat() < record.get("release_week", "9999-12-31"):
        return record["reason"]
    try:
        with fitz.open(pdf) as doc:
            if not doc.is_pdf or doc.needs_pass or not len(doc):
                return "Invalid document"
            if future_sunday_heading(doc[0].get_text(), target):
                return "Following edition"
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"Unreadable {pdf}: {exc}")
        return "Invalid document"
    return ""


def guard(site: Path, status: dict, rules=None):
    target = date.fromisoformat(status["target_date"])
    if target.weekday() != 6 or target > date.today():
        raise ValueError(f"Invalid or premature harvest target {target}")
    if rules is None:
        rules = json.loads(EXCEPTIONS.read_text())
    problems = {}
    root = site / "parishes"
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        keys = {p.stem for p in folder.glob("*.pdf")}
        keys.update(re.sub(r"-(?:pdf|ocr)$", "", p.stem) for p in folder.glob("*.html"))
        for key in sorted(keys):
            ref = f"{folder.name}/{key}"
            rule = rules.get(ref, {})
            row = status.get("parishes", {}).get(key, {})
            if _status_diocese_folder(row) != folder.name:
                row = {}  # A same-name parish in a different diocese owns this row.
            pdf = folder / (key + ".pdf")
            main = pdf.with_suffix(".html")
            alias = folder / (key + "-pdf.html")
            ocr = folder / (key + "-ocr.html")
            pages = {p: p.read_text(encoding="utf-8") for p in (main, alias, ocr) if p.is_file()}
            reason = pdf_problem(pdf, rule, target) if pdf.is_file() else ""
            if rule.get("host") and any(rule["host"] in text.lower() for text in pages.values()):
                reason = "Wrong parish link"
            if (row.get("last_pdf_week") or "") > target.isoformat() or (row.get("bulletin_date") or "") > target.isoformat():
                reason = "Following edition"
            if reason:
                problems[ref] = reason
                if row:
                    row.update(outcome="upcoming" if reason == "Following edition" else "failed",
                               url="", last_error=reason)
                name = row.get("display_name") or key.replace("-", " ").title()
                replacement = holding_page(name, public_diocese_slug(folder.name), "", links=parish_links.links(folder.name, key, row))
                pdf.unlink(missing_ok=True)
                for page in set(pages) | {main}:
                    page.write_text(replacement, encoding="utf-8")
                lead_nowhere(folder, key)
                continue
            for page, text in pages.items():
                absent = set(missing(site, page, text))
                if not absent and not EMPTY.search(text):
                    continue
                problems.setdefault(ref, "PDF unavailable")
                if page == alias:
                    text = f'<a href="{html.escape(main.name)}">Return to the parish newsletter</a>'
                else:
                    text = EMPTY.sub("", text)
                    text = PANEL.sub(NOTICE, text)
                    def remove_link(match):
                        href = re.search(r"""\bhref=["']([^"']*)""", match[0], re.I)
                        return "" if href and href[1].split("?")[0].split("#")[0] in absent else match[0]
                    text = re.sub(r"<a\b[^>]*>.*?</a>", remove_link, text, flags=re.I | re.S)
                if list(missing(site, page, text)):
                    raise ValueError(f"Unresolved PDF control on {page}")
                page.write_text(text, encoding="utf-8")
    return problems


def verify_generated_readers(site: Path) -> list[str]:
    """Catch PDF links reintroduced by later generators before either upload."""
    errors = []
    for section in ("parishes", "events", "christmas"):
        pages = sorted((site / section).rglob("*.html"))
        if section == "parishes" and not pages:
            errors.append("No parish readers in the staged site")
        for page in pages:
            text = page.read_text(encoding="utf-8")
            label = page.relative_to(site)
            if EMPTY.search(text):
                errors.append(f"{label}: empty PDF download")
            for url in sorted(set(missing(site, page, text))):
                errors.append(f"{label}: missing parish PDF {url}")
    return errors


def lead_to_the_page(site: Path) -> list[str]:
    """Links to a newsletter that is not on the site go to its parish's page. One such link on the Christmas pages would have kept the
    whole site from going live on Sunday 27/12/2026 (played through on 23/12/2026)."""
    mended = []
    for section in ("events", "christmas"):
        for page in sorted((site / section).rglob("*.html")):
            text = page.read_text(encoding="utf-8")
            new = text
            for url in set(missing(site, page, text)):
                there = urlsplit(urljoin("/" + page.relative_to(site).as_posix(), html.unescape(url))).path.rsplit(".", 1)[0] + ".html"
                if there.startswith("/parishes/") and (site / there.lstrip("/")).is_file():
                    new = new.replace(url, there)
                    mended.append(f"{page.relative_to(site)}: {url} -> {there}")
            if new != text:
                page.write_text(new, encoding="utf-8")
    return mended


if __name__ == "__main__":
    if sys.argv[1] == "verify-generated":
        for line in lead_to_the_page(Path(sys.argv[2])):
            print(f"::warning::{line}")
        failures = verify_generated_readers(Path(sys.argv[2]))
        for failure in failures:
            print(failure)
        raise SystemExit(bool(failures))
    path = Path(sys.argv[2])
    status = json.loads(path.read_text())
    problems = guard(Path(sys.argv[1]), status)
    path.write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(problems, indent=2))
