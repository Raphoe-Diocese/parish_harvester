"""Which reader did each page — GAMEPLAN 14g (02/12/2026).

Free limits change without notice (Gemini went from 250 to 20 a day in
12/2025), so every OCR run counts, per diocese, how many pages came from
the PDF's own text and how many from each vision reader. The counts for
the last 8 weeks live in ``Bulletins/ocr_readers.json``; the OCR workflow
prints this week's totals in its run summary.

Usage from the workflow:
    python -m ocr.reader_count summary 2026-11-29
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

STATE_REL = Path("Bulletins") / "ocr_readers.json"
KEEP_WEEKS = 8
PDF_TEXT = "PDF text"
NO_READER = "No reader (Tesseract fill)"
SAVED = "Saved read (no request)"
_READERS = (
    ("saved read", SAVED),
    ("mistral", "Mistral"),
    ("gemini", "Gemini"),
    ("groq", "Groq"),
    ("github", "GitHub Models"),
    ("openai", "OpenAI"),
    ("ocr.space", "OCR.space"),
    ("tier0", PDF_TEXT),
)


def reader_label(provider: str | None) -> str:
    raw = (provider or "").lower()
    for key, label in _READERS:
        if key in raw:
            return label
    return provider or NO_READER


def page_counts(
    provider_used: str | None,
    total_pages: int,
    vision_indexes: list | None,
    vision_provider: str | list | None,
) -> dict[str, int]:
    """Pages per reader for one convert run.

    ``vision_provider`` is the reader of the sparse pages, or None when no
    reader answered (those pages are then left to the Tesseract fill).
    A whole-PDF reader (``provider_used`` without "Tier0") read every page.
    """
    total = max(0, int(total_pages or 0))
    if not total:
        return {}
    used = (provider_used or "").lower()
    if used and "tier0" not in used:
        return {reader_label(provider_used): total}
    sparse = len(vision_indexes or [])
    sparse = min(sparse, total)
    counts: dict[str, int] = {}
    if total - sparse:
        counts[PDF_TEXT] = total - sparse
    if sparse:
        if isinstance(vision_provider, (list, tuple)):
            # One reader per sparse page (page-by-page reading, 03/12/2026).
            who = list(vision_provider)[:sparse] + [None] * max(0, sparse - len(vision_provider))
            for reader in who:
                label = reader_label(reader) if reader else NO_READER
                counts[label] = counts.get(label, 0) + 1
        else:
            label = reader_label(vision_provider) if vision_provider else NO_READER
            counts[label] = counts.get(label, 0) + sparse
    return counts


def diocese_from_pdf(pdf_path: str) -> str:
    name = Path(pdf_path).name
    for suffix in ("_mega_bulletin.pdf", ".pdf"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def _state_path(root: Path) -> Path:
    return root / STATE_REL


def load(root: Path) -> dict:
    try:
        data = json.loads(_state_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def record(root: Path, week: str, diocese: str, counts: dict[str, int]) -> dict:
    """Replace this diocese's counts for *week* (a re-read replaces, not adds)."""
    data = load(root)
    weeks = data.setdefault("weeks", {})
    weeks.setdefault(week, {})[diocese] = {k: int(v) for k, v in counts.items() if v}
    for old in sorted(weeks)[:-KEEP_WEEKS]:
        del weeks[old]
    path = _state_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return data


def week_totals(data: dict, week: str) -> tuple[dict[str, int], dict[str, int]]:
    """(pages per reader, dioceses per reader) for one week."""
    pages: dict[str, int] = {}
    dioceses: dict[str, int] = {}
    for counts in (data.get("weeks", {}).get(week) or {}).values():
        for label, n in counts.items():
            pages[label] = pages.get(label, 0) + int(n)
            dioceses[label] = dioceses.get(label, 0) + 1
    return pages, dioceses


def summary_markdown(data: dict, week: str) -> str:
    pages, dioceses = week_totals(data, week)
    if not pages:
        return f"No reader counts recorded for the week of {week}.\n"
    y, m, d = week.split("-")
    total = sum(pages.values())
    lines = [
        f"#### Pages by reader, week of {d}/{m}/{y} ({total:,} pages)",
        "",
        "| Reader | Pages | Share | Dioceses |",
        "|---|---:|---:|---:|",
    ]
    for label in sorted(pages, key=lambda k: -pages[k]):
        share = pages[label] / total * 100
        lines.append(f"| {label} | {pages[label]:,} | {share:.0f}% | {dioceses[label]} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    if len(argv) == 2 and argv[0] == "summary":
        print(summary_markdown(load(root), argv[1]), end="")
        return 0
    print("usage: python -m ocr.reader_count summary YYYY-MM-DD", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
