#!/usr/bin/env python3
"""Lay out one week of Parish Press for the Google Drive archive, so a person
browsing Drive can find a parish by name (GAMEPLAN C2, Frank 02/12/2026).

    Parish Press archive/
      Read me.txt
      Raphoe Diocese/
        Ardara/
          2026-11-29 Ardara newsletter.pdf
          2026-11-29 Ardara newsletter - text.txt
        Whole diocese each week/
          2026-11-29 Raphoe Diocese - all parishes.pdf
        Contents/
          2026-11-29 Raphoe Diocese contents.txt
      Technical data (for the website team)/
        2026-11-29/ report.json, parish_status.json, events/ ...

File names start with the date as year-month-day so Drive lists them in
order; the contents files show dates as DD/MM/YYYY.

    python scripts/build_drive_archive.py --week 2026-11-29 --mega-dir mega \\
        --out _archive [--parish-files]

``--parish-files`` adds each parish's own PDF and its readable text (from
the OCR page). Only use it when the repo's files are for that week.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

WHOLE_DIOCESE = "Whole diocese each week"
CONTENTS = "Contents"
TECHNICAL = "Technical data (for the website team)"

OUTCOME_WORDS = {
    "ok": "Found",
    "stale": "Not found this week (the parish website still had an older newsletter)",
    "failed": "Not found this week (could not get the newsletter)",
    "skipped": "Not collected (no newsletter online, Facebook only, or shared with another parish)",
    "no_evidence": "Not collected (no website on record)",
    "disabled": "Not collected (switched off)",
}


def uk(day: date) -> str:
    return day.strftime("%d/%m/%Y")


def safe_name(text: str) -> str:
    """A Drive-friendly name: no slashes or control characters."""
    text = re.sub(r"[\\/:*?\"<>|\x00-\x1f]+", " ", str(text or "")).strip()
    return re.sub(r"\s+", " ", text)[:120] or "Unnamed"


class _OcrText(HTMLParser):
    """Readable text from a parish OCR page's <div id="ocr-text">."""

    BLOCKS = {"p", "h1", "h2", "h3", "h4", "li", "div", "header"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.inside = False
        self.lines: list[str] = []
        self.buf: list[str] = []
        self.heading = False

    def _flush(self) -> None:
        text = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        self.buf = []
        if text:
            if self.heading:
                self.lines += ["", text.upper(), ""]
            else:
                self.lines.append(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if not self.inside:
            if tag == "div" and attrs.get("id") == "ocr-text":
                self.inside = True
                self.depth = 1
            return
        if tag == "div":
            self.depth += 1
        if tag in self.BLOCKS:
            self._flush()
            self.heading = tag in {"h1", "h2", "h3", "h4"}
        if tag == "br":
            self._flush()
        if tag == "hr":
            self._flush()
            self.lines += ["", "-" * 40, ""]

    def handle_endtag(self, tag):
        if not self.inside:
            return
        if tag in self.BLOCKS:
            self._flush()
            self.heading = False
        if tag == "div":
            self.depth -= 1
            if self.depth == 0:
                self._flush()
                self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.buf.append(data)


def ocr_page_text(path: Path) -> str:
    parser = _OcrText()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    text = "\n".join(parser.lines).strip()
    return re.sub(r"\n{3,}", "\n\n", text)


class _Diocese:
    def __init__(self, entry: dict) -> None:
        self.key = str(entry["key"])
        self.display_name = str(entry["display_name"])
        self.pdf_filename = str(entry["pdf_filename"])


def _dioceses() -> dict:
    """parishes/dioceses.json, the same list the OCR pages use (stdlib only)."""
    data = json.loads((REPO / "parishes" / "dioceses.json").read_text(encoding="utf-8"))
    return {str(e["key"]): _Diocese(e) for e in data.get("dioceses") or []}


def _status_rows() -> dict:
    path = REPO / "parishes" / "parish_status.json"
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("parishes", {})
    except (OSError, ValueError):
        return {}


def _contacts(slug: str) -> dict:
    for name in (f"{slug}_diocese_contacts.json", f"{slug}_contacts.json"):
        path = REPO / "parishes" / name
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                return data if isinstance(data, dict) else {}
            except ValueError:
                return {}
    return {}


def build_week(week: date, out: Path, mega_dir: Path | None, parish_files: bool) -> dict:
    """Lay out one week. ``summary["folders"]`` maps diocese key → its folder
    name and {parish key: parish folder name}, so the website can link each
    page to its archive folder (05/12/2026, Frank)."""
    dioceses = _dioceses()
    status = _status_rows() if parish_files else {}
    iso = week.isoformat()
    summary = {"week": iso, "dioceses": 0, "parish_pdfs": 0, "text_files": 0, "whole_diocese_pdfs": 0,
               "folders": {}}
    week_lines = [f"Parish Press — Sunday {uk(week)}", ""]

    for slug, cfg in sorted(dioceses.items(), key=lambda kv: kv[1].display_name):
        dname = safe_name(cfg.display_name)
        ddir = out / dname
        mega = (mega_dir / cfg.pdf_filename) if mega_dir else None
        found_rows: list[str] = []
        missing_rows: list[str] = []
        used_names: dict[str, str] = {}

        if mega and mega.exists():
            target = ddir / WHOLE_DIOCESE / f"{iso} {dname} - all parishes.pdf"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(mega, target)
            summary["whole_diocese_pdfs"] += 1

        if parish_files:
            keys = set(_contacts(slug)) | {
                k for k, r in status.items()
                if str(r.get("diocese") or "").strip().lower() == cfg.display_name.lower()
            }
            pages = REPO / "docs" / "parishes" / slug
            def order(k: str) -> tuple[str, int]:
                r = status.get(k) or {}
                has_file = r.get("outcome") == "ok" and (pages / f"{k}.pdf").exists()
                return (str(r.get("display_name") or k).lower(), 0 if has_file else 1)

            for key in sorted(keys, key=order):
                row = status.get(key) or {}
                pname = safe_name(row.get("display_name") or key)
                outcome = str(row.get("outcome") or "")
                pdf = pages / f"{key}.pdf"
                if outcome == "ok" and pdf.exists():
                    # Only parishes that get a folder claim a name; a second
                    # parish with the same name gets its key added.
                    if pname in used_names and used_names[pname] != key:
                        pname = safe_name(f"{pname} ({key})")
                    used_names[pname] = key
                    pdir = ddir / pname
                    pdir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(pdf, pdir / f"{iso} {pname} newsletter.pdf")
                    summary["parish_pdfs"] += 1
                    ocr = pages / f"{key}-ocr.html"
                    text = ocr_page_text(ocr) if ocr.exists() else ""
                    if text:
                        header = f"{pname} — {cfg.display_name} — newsletter for Sunday {uk(week)}\n"
                        header += "Text read from the PDF by computer; check the PDF for exact wording.\n\n"
                        (pdir / f"{iso} {pname} newsletter - text.txt").write_text(header + text + "\n", encoding="utf-8")
                        summary["text_files"] += 1
                    source = str(row.get("url") or "")
                    found_rows.append(f"  {pname}  —  folder \"{pname}\"" + (f"\n      source: {source}" if source else ""))
                elif outcome == "ok":
                    found_rows.append(f"  {pname}  —  in the whole-diocese PDF (no separate file)")
                elif row and pname not in used_names:
                    words = OUTCOME_WORDS.get(outcome, outcome or "Not collected")
                    missing_rows.append(f"  {pname}  —  {words}")

        if not ddir.exists():
            continue
        summary["dioceses"] += 1
        summary["folders"][slug] = {"name": dname, "parishes": {k: n for n, k in used_names.items()}}
        lines = [f"{cfg.display_name} — newsletters for Sunday {uk(week)}", ""]
        if mega and mega.exists():
            lines.append(f"Every parish found this week in one PDF: folder \"{WHOLE_DIOCESE}\".")
        if parish_files:
            lines += ["", f"Found this week ({len(found_rows)}):", *(found_rows or ["  none"])]
            lines += ["", f"Not found this week ({len(missing_rows)}):", *(missing_rows or ["  none"])]
        else:
            lines += ["", "For this week only the whole-diocese PDF was kept."]
        (ddir / CONTENTS).mkdir(parents=True, exist_ok=True)
        (ddir / CONTENTS / f"{iso} {dname} contents.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        week_lines.append(
            f"{cfg.display_name}: {len(found_rows)} parish newsletters" if parish_files
            else f"{cfg.display_name}: whole-diocese PDF"
        )

    if parish_files:
        tech = out / TECHNICAL / iso
        tech.mkdir(parents=True, exist_ok=True)
        for rel in ("Bulletins/report.json", "parishes/parish_status.json", "docs/manifest.json", "docs/reliability.json"):
            src = REPO / rel
            if src.exists():
                shutil.copy2(src, tech / src.name)
        events = REPO / "Bulletins" / "events"
        if events.is_dir():
            shutil.copytree(events, tech / "events", dirs_exist_ok=True)

    write_readme(out)
    summary["week_lines"] = week_lines
    return summary


def write_readme(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "Read me.txt").write_text(
        "Parish Press archive — weekly parish newsletters from across Ireland\n"
        "https://www.parishpress.ie/\n\n"
        "How to find a newsletter:\n"
        "  1. Open the diocese folder (e.g. \"Raphoe Diocese\").\n"
        "  2. Open the parish folder (e.g. \"Ardara\").\n"
        "  3. Each Sunday's newsletter is there as a PDF, with a .txt copy of its text\n"
        "     you can search or copy from.\n\n"
        "In each diocese folder:\n"
        f"  \"{WHOLE_DIOCESE}\" — every parish found that Sunday in one PDF.\n"
        f"  \"{CONTENTS}\" — for each Sunday, which parishes were found and which were not.\n\n"
        "File names start with the date as year-month-day (2026-11-29 = Sunday 29/11/2026)\n"
        "so they list in order.\n\n"
        "Weeks before 29/11/2026 have the whole-diocese PDF only.\n"
        f"\"{TECHNICAL}\" holds the raw data files; most people can ignore it.\n"
        "Nothing here is ever deleted: a new copy is added every Monday morning.\n",
        encoding="utf-8",
    )


def merge_folder_map(path: Path, folders: dict) -> dict:
    """Merge this week's folder names into *path*; earlier parishes are kept."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    for slug, entry in folders.items():
        row = data.setdefault(slug, {"name": entry["name"], "parishes": {}})
        row["name"] = entry["name"]
        row.setdefault("parishes", {}).update(entry.get("parishes") or {})
    path.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--week", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--mega-dir", default="")
    parser.add_argument("--parish-files", action="store_true")
    parser.add_argument("--map", default="", help="JSON file: diocese/parish keys → folder names (merged)")
    args = parser.parse_args()
    week = date.fromisoformat(args.week)
    summary = build_week(week, Path(args.out), Path(args.mega_dir) if args.mega_dir else None, args.parish_files)
    folders = summary.pop("folders")
    if args.map:
        merge_folder_map(Path(args.map), folders)
    print("\n".join(summary.pop("week_lines")))
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
