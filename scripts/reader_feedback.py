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


def attach(site: Path, status, folder_for):
    endpoint = (site / "assets/feedback-endpoint.txt").read_text().strip()
    if not re.fullmatch(r"https://script\.google\.com/macros/s/[\w-]+/exec", endpoint):
        raise ValueError("Check feedback endpoint")
    week = status["target_date"]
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
        context["missing"] = any(marker in text for marker in (
            'class="holding"', 'class="stale-note"', 'class="pdf-unavailable"'
        ))
        data = html.escape(json.dumps(context), quote=True)
        tag = f'<script defer id="pp-feedback" src="/assets/reader-feedback.js" data-context="{data}"></script>'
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

    for page in (site / "bulletins").glob(f"*-{week}.html"):
        folder = page.stem.removesuffix("-" + week)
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
        edition = fingerprint(pdf) or fingerprint(page)
        for suffix in ("", "-ocr", "-pdf"):
            insert(page.with_name(page.stem + suffix + ".html"),
                   dict(folder=folder, week=week, edition=edition, names=names, mega=True, ranges=ranges))
