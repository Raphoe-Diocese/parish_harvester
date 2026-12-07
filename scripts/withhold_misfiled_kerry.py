"""Remove the proven 6 December Milltown copies from a Pages staging tree.

Kept at publish time as well as preventing unsafe media selection in the
harvester: GitHub Pages can rebuild from a previously generated artifact.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.add_holding_pages import holding_page

KEYS = frozenset(
    "adrigole ballylongford ballymacelligott brosna eyeries glengarriff "
    "knocknagoshel listowel sneem".split()
)
ISSUE = "2026-12-06"
DIGEST = "3e56c20ee04afb9fec903e02e5c6832baa0ee1daddcbc24374eb4cfff942cb7d"
NAMES = {
    "adrigole": "Adrigole", "ballylongford": "Ballylongford",
    "ballymacelligott": "Ballymacelligott", "brosna": "Brosna", "eyeries": "Eyeries",
    "glengarriff": "Glengarriff", "knocknagoshel": "Knocknagoshel",
    "listowel": "Listowel", "sneem": "Sneem",
}
MASTHEAD = re.compile(r'<header class="ocr-parish-masthead"[^>]*data-parish-name="([^"]*)"[^>]*>.*?</header>', re.S)
PAGELABEL = re.compile(r'(<p class="page-label">Page )(\d+)(</p>)')
PAGEINDEX = re.compile(r'(<script type="application/json" id="parish-page-index">)(.*?)(</script>)', re.S)


def milltown_copy(text: str) -> bool:
    text = " ".join(html.unescape(text).lower().split())
    return "milltown@dioceseofkerry.ie" in re.sub(r"\s+", "", text) and (
        "milltownlistryparish.com" in text or "milltown monthly prayer meeting" in text
    )


def strip_ocr(text: str, names: set[str], page_map: dict[int, int],
              without_pdf: set[str] = frozenset()) -> tuple[str, set[str]]:
    """Remove only proven copy bodies, never a later genuine parish issue."""
    marks = list(MASTHEAD.finditer(text))
    parts: list[tuple[int, int, str]] = []
    removed = set()
    for i, head in enumerate(marks):
        name = html.unescape(head[1])
        if name not in names:
            continue
        if i + 1 < len(marks):
            end = marks[i + 1].start()
        else:
            # Final parish text ends at its panel boundary, not the document.
            end = text.index("</div>", head.end())
        if name in without_pdf or milltown_copy(text[head.end():end]):
            parts.append((head.start(), end, ""))
            removed.add(name)
    for start, end, replacement in reversed(parts):
        text = text[:start] + replacement + text[end:]
    if page_map and removed:
        text = PAGELABEL.sub(
            lambda m: f"{m[1]}{page_map.get(int(m[2]), int(m[2]))}{m[3]}", text
        )
    return text, removed


def clean_pdf(folder: Path) -> tuple[dict[int, int], dict]:
    index = folder / "kerry_mega_bulletin.pages.json"
    pdf = folder / "kerry_mega_bulletin.pdf"
    if not (index.is_file() and pdf.is_file()):
        return {}, {}
    layout = json.loads(index.read_text(encoding="utf-8"))
    ranges = layout["parishes"]
    if layout.get("date") != ISSUE or not (KEYS & ranges.keys()):
        return {}, {}
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(pdf)
    candidates = {}
    for key in KEYS & ranges.keys():
        row = ranges[key]
        pages = range(row["start_page"], row["end_page"] + 1)
        if milltown_copy(" ".join(reader.pages[i - 1].extract_text() or "" for i in pages)):
            candidates[key] = set(pages)
    if not candidates:
        return {}, {}
    dropped = set().union(*candidates.values())
    if any(dropped.intersection(range(v["start_page"], v["end_page"] + 1))
           for k, v in ranges.items() if k not in candidates):
        raise ValueError("Kerry quarantine has overlapping parish page ranges")
    keep = [i for i in range(1, len(reader.pages) + 1) if i not in dropped]
    page_map = {old: new for new, old in enumerate(keep, 1)}
    writer = PdfWriter()
    writer.append(reader, pages=[p - 1 for p in keep], import_outline=True)
    metadata = {k: v for k, v in (reader.metadata or {}).items() if isinstance(v, str)}
    if metadata:
        writer.add_metadata(metadata)
    temp = pdf.with_suffix(".tmp")
    with temp.open("wb") as stream:
        writer.write(stream)
    temp.replace(pdf)
    layout["parishes"] = {
        key: {**v, "start_page": page_map[v["start_page"]], "end_page": page_map[v["end_page"]]}
        for key, v in ranges.items() if key not in candidates
    }
    index.write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kerry: removed {len(dropped)} misattributed pages from combined PDF.")
    return page_map, candidates


def apply(site: Path, status: dict) -> set[str]:
    rows = status.get("parishes", {})
    page_map, dropped = clean_pdf(site / "mega_pdf")
    folder = site / "parishes" / "kerry"
    held = set()
    for key in KEYS:
        row = rows.get(key, {})
        ocr = folder / f"{key}-ocr.html"
        viewer = folder / f"{key}.html"
        pdf = folder / f"{key}.pdf"
        readers = [p for p in (ocr, viewer) if p.is_file()]
        old_status = row.get("last_pdf_sha256") == DIGEST
        stale_body = any(milltown_copy(p.read_text(encoding="utf-8")) for p in readers)
        if not (old_status or stale_body or key in dropped):
            continue
        # A newer genuine OCR and different source must not be hidden just
        # because an older collated artifact still carried the wrong page.
        if ocr.is_file() and not stale_body and not old_status:
            continue
        name = NAMES[key]
        url = ("https://listowelparish.com/" if key == "listowel" else
               f"https://www.dioceseofkerry.ie/parish/{key}/")
        folder.mkdir(parents=True, exist_ok=True)
        viewer.write_text(holding_page(name, "kerry", url), encoding="utf-8")
        for path in (ocr, pdf):
            path.unlink(missing_ok=True)
        held.add(key)
        if row:
            row.update(outcome="failed", url=url, last_error="Wrong parish bulletin withheld")
    names = set(NAMES.values())
    without_pdf = {NAMES[k] for k in dropped}
    if dropped:
        clean_index = site / "mega_pdf" / "kerry_mega_bulletin.pages.json"
        published_count = len(json.loads(clean_index.read_text(encoding="utf-8"))["parishes"])
    for path in (site / "bulletins" / f"kerry-{ISSUE}-ocr.html",
                 site / "dioceses" / "kerry" / "index.html"):
        if not path.is_file():
            continue
        original = path.read_text(encoding="utf-8")
        cleaned, removed = strip_ocr(original, names, page_map, without_pdf)
        if page_map:
            def map_index(m: re.Match) -> str:
                indexes = {k: page_map[v] for k, v in json.loads(m[2]).items() if v in page_map}
                return f"{m[1]}{json.dumps(indexes, separators=(',', ':'), ensure_ascii=True)}{m[3]}"
            cleaned = PAGEINDEX.sub(map_index, cleaned)
        absent = {NAMES[k] for k in dropped} | removed
        if absent:
            # The A–Z navigation derives its list from this pipe-separated
            # attribute in both views; the parish directory links stay.
            def prune(m: re.Match) -> str:
                return m[1] + "|".join(n for n in m[2].split("|") if html.unescape(n) not in absent) + m[3]
            cleaned = re.sub(r'(data-az-names=")([^"]*)(")', prune, cleaned)
        if dropped and path.parent.name == "kerry":
            cleaned = re.sub(
                r'(<p class="intro-count">(?:[^<]*?: )?)(\d+)( of \d+ parish[^<]*</p>)',
                lambda m: f"{m[1]}{published_count}{m[3]}",
                cleaned, count=1,
            )
        if dropped:
            # Previously cached combined downloads used the same issue date.
            cleaned = re.sub(
                r'(kerry_mega_bulletin\.pdf\?[^"\s#]+)(?=["#])',
                lambda m: m[1] + "&amp;source-check=1" if "source-check=" not in m[1] else m[1],
                cleaned,
            )
        if cleaned != original:
            path.write_text(cleaned, encoding="utf-8")
    print(f"Kerry: withheld {len(held)} wrongly attributed parish viewers.")
    return held


if __name__ == "__main__":
    status = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    apply(Path(sys.argv[1]), status)
    Path(sys.argv[3]).write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")
