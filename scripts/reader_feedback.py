"""Attach local, edition-specific context only on builds with a feedback service."""
import hashlib
import html
import json
import re
from pathlib import Path


def fingerprint(path):
    if not path.is_file():
        return ""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()[:20]


ENDPOINT = re.compile(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec")


def attach(site: Path, status, folder_for) -> bool:
    """Add the feedback form; never raise. Any problem means publishing without it."""
    path = site / "assets/feedback-endpoint.txt"
    if not path.is_file():
        return False
    try:
        endpoint = path.read_text(encoding="utf-8").strip()
        if not ENDPOINT.fullmatch(endpoint):
            print("::warning::Reader feedback skipped: assets/feedback-endpoint.txt is empty or not a valid Apps Script /exec URL.")
            return False
        week = status["target_date"]
        if not isinstance(week, str) or not re.fullmatch(r"\d{4}-\d\d-\d\d", week):
            raise ValueError("status has no valid target_date")
        _attach(site, status, folder_for, endpoint, week)
        return True
    except Exception as error:  # the Monday deploy must never fail because of this pilot
        print(f"::warning::Reader feedback skipped: {type(error).__name__}: {error}")
        return False


def _attach(site, status, folder_for, endpoint, week):
    # The email box appears only once the Apps Script stores it (reader_feedback/README.md): Frank adds this file.
    reply = (site / "assets/feedback-reply-enabled.txt").is_file()
    folders = {}
    for key, row in status["parishes"].items():
        folders.setdefault(folder_for(row), {})[key] = row.get("display_name") or key

    def insert(page, context):
        if not page.exists():
            return
        text = page.read_text(encoding="utf-8")
        if "</body>" not in text or 'id="pp-feedback"' in text:
            return
        context["endpoint"] = endpoint
        context["reply"] = reply
        context["missing"] = any(marker in text for marker in (
            'class="holding"', 'class="stale-note"', 'class="pdf-unavailable"'
        ))
        data = html.escape(json.dumps(context), quote=True)
        tag = ('<link rel="stylesheet" href="/assets/reader-feedback.css">'
               f'<script defer id="pp-feedback" src="/assets/reader-feedback.js" data-context="{data}"></script>')
        page.write_text(text.replace("</body>", tag + "</body>", 1), encoding="utf-8")

    for page in (site / "parishes").glob("*/*.html"):
        if page.stem.endswith(("-ocr", "-pdf")):
            continue
        folder, key = page.parent.name, page.stem
        name = folders.setdefault(folder, {}).setdefault(key, key.replace("-", " ").title())
        edition = fingerprint(page.with_suffix(".pdf")) or fingerprint(page)
        for suffix in ("", "-ocr", "-pdf"):
            insert(page.with_name(page.stem + suffix + ".html"),
                   dict(folder=folder, week=week, edition=edition, names={key: name}, mega=False))

    def collection(folder):
        pdf = site / "mega_pdf" / (folder + "_mega_bulletin.pdf")
        names = dict(folders.get(folder, {}))
        ranges = {}
        try:
            index = json.loads(pdf.with_suffix(".pages.json").read_text())
        except (OSError, ValueError):
            index = {}
        if index.get("date") == week and index.get("pdf") == pdf.name and pdf.exists():
            for key, row in index["parishes"].items():
                names[key] = row.get("display_name") or key
                ranges[key] = [row["start_page"], row["end_page"]]
        edition = fingerprint(pdf) or None
        return names, ranges, edition

    for page in (site / "bulletins").glob(f"*-{week}.html"):
        folder = page.stem.removesuffix("-" + week)
        names, ranges, edition = collection(folder)
        edition = edition or fingerprint(page)
        for suffix in ("", "-ocr", "-pdf"):
            insert(page.with_name(page.stem + suffix + ".html"),
                   dict(folder=folder, week=week, edition=edition, names=names, mega=True, ranges=ranges))

    # Diocese pages embed the same combined book; its folder is named by the page's own PDF link.
    for page in site.glob("dioceses/*/index.html"):
        text = page.read_text(encoding="utf-8", errors="replace")
        found = re.search(r"mega_pdf/([A-Za-z0-9_-]+)_mega_bulletin\.pdf", text)
        folder = found[1] if found else page.parent.name.replace("-", "_")
        if not found and not (site / "mega_pdf" / (folder + "_mega_bulletin.pages.json")).is_file():
            if not re.search(r'http-equiv=["\']refresh', text, re.I):
                print(f"::warning::Reader feedback: no combined book found for {page.relative_to(site).as_posix()}; no form added.")
            continue
        names, ranges, edition = collection(folder)
        insert(page, dict(folder=folder, week=week, edition=edition or fingerprint(page),
                          names=names, mega=True, ranges=ranges))
