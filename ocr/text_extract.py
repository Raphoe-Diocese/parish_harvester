from __future__ import annotations

"""Tier 0: extract text from born-digital PDFs before any vision OCR.

Returns None when the PDF looks scanned or image-only so callers can fall back
to Mistral / Gemini / OpenAI.
"""

import re
from pathlib import Path

from pypdf import PdfReader

from harvester.pdf_text_repair import restore_verified_fadas
from ocr import mass_tables

_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)

# Heuristic thresholds — tuned for parish newsletter PDFs (Word/InDesign exports).
MIN_CHARS_PER_PAGE = 80
MIN_TOTAL_CHARS = 200
# A real bulletin page is thousands of characters. Stitcher banners are a
# short name + URL (often 40–150 chars) sitting on an image-only page.
SPARSE_PAGE_CHARS = 200
BANNER_ONLY_CHARS = 400


def page_text_char_count(lines: list[str] | None) -> int:
    return len("\n".join(lines or []).strip())


def page_is_sparse(lines: list[str] | None) -> bool:
    """True when a page looks like a stitcher banner, not a real bulletin body."""
    text = "\n".join(ln.strip() for ln in (lines or []) if str(ln).strip()).strip()
    if not text:
        return True
    if len(text) < SPARSE_PAGE_CHARS:
        return True
    nonempty = [ln for ln in text.splitlines() if ln.strip()]
    if (
        len(text) < BANNER_ONLY_CHARS
        and len(nonempty) <= 4
        and _URL_RE.search(text)
    ):
        return True
    return False


def _lines_from_raw(raw: str) -> list[str]:
    return [line.strip() for line in (raw or "").splitlines() if line.strip()]


def _safe_pypdf_page_text(page) -> str:
    """One broken page must not lose the whole diocese.

    pypdf raises on some parish PDFs (``Odd-length string``,
    ``KeyError: '/Subtype'``). Before 30/11/2026 that exception escaped,
    so Ardagh, Armagh, Clogher, Cork & Ross and Dublin got no Tier-0 text
    at all, fell through to whole-PDF vision and kept last week's viewer.
    """
    try:
        return page.extract_text() or ""
    except Exception:
        return ""


def _extract_pypdf_pages(pdf_path: str | Path) -> list[list[str]] | None:
    try:
        reader = PdfReader(str(pdf_path))
        pages = list(reader.pages)
    except Exception:
        return None
    if not pages:
        return None
    return [_lines_from_raw(_safe_pypdf_page_text(page)) for page in pages]


_HAS_WORD_RE = re.compile(r"[A-Za-zÀ-ÿ]{3}")
_NOT_HEADING_START_RE = re.compile(r"^[\d~·•(\-–—*]")


def _span_is_bold(span: dict) -> bool:
    return bool(int(span.get("flags") or 0) & 16) or "bold" in str(span.get("font") or "").lower()


def _join_line_spans(spans: list[dict]) -> str:
    """Join a PDF line's spans, adding a space only for a real gap.

    A large first letter (drop cap / small caps: "B" + "IRTHS") is glued
    to the rest of its word instead of getting a space ("B IRTHS").
    """
    parts: list[str] = []
    prev: dict | None = None
    for span in spans:
        text = str(span.get("text") or "")
        if not text:
            continue
        if prev is not None and parts:
            prev_text = str(prev.get("text") or "").strip()
            size = float(span.get("size") or 0) or 1.0
            prev_size = float(prev.get("size") or 0) or 1.0
            drop_cap = (
                len(prev_text) == 1
                and prev_text.isalpha()
                and prev_text.isupper()
                and prev_size > size * 1.1
                and text.lstrip()[:1].isalpha()
            )
            if drop_cap:
                parts[-1] = parts[-1].rstrip()
                text = text.lstrip()
            else:
                gap = float(span["bbox"][0]) - float(prev["bbox"][2])
                if (
                    gap > 0.25 * min(size, prev_size)
                    and not parts[-1].endswith((" ", "\t"))
                    and not text.startswith((" ", "\t"))
                ):
                    parts.append(" ")
        parts.append(text)
        prev = span
    return re.sub(r"[ \t]+", " ", "".join(parts)).strip()


_LETTERS_APART_RE = re.compile(r"(?:(?<!\S)\S\s+){3}\S(?!\S)")


def _letters_closed_up(spans: list[dict]) -> str | None:
    """"F l a n M c C a r t h y ( 2 n d A n n i v e r s a r y": a line set with a gap after every letter. The wider gaps stand between words.

    Balally's whole Mass list is set so (20/12/2026), and its names had run together on the reader's page. None when the line is an ordinary one.
    """
    line = "".join(str(span.get("text") or "") for span in spans)
    chars = [(char, float(span.get("size") or 0) or 1.0) for span in spans for char in span.get("chars", [])]
    if not _LETTERS_APART_RE.search(line) or line != "".join(char["c"] for char, _ in chars):
        return None
    tokens: list[tuple[str, float, float, float]] = []  # text, left, right, size
    fresh = True
    for char, size in chars:
        if char["c"].isspace():
            fresh = True
        elif fresh:
            tokens.append((char["c"], char["bbox"][0], char["bbox"][2], size))
            fresh = False
        else:
            text, left, _, big = tokens[-1]
            tokens[-1] = (text + char["c"], left, char["bbox"][2], max(big, size))
    out: list[str] = []
    changed = False
    i = 0
    while i < len(tokens):
        j = i
        while j < len(tokens) and len(tokens[j][0]) <= 2:
            j += 1
        run = tokens[i:j]
        if len(run) < 4 or sum(len(token[0]) == 1 for token in run) < 0.75 * len(run):
            out += [token[0] for token in tokens[i : max(j, i + 1)]]
            i = max(j, i + 1)
            continue
        gaps = [(b[1] - a[2]) / max(a[3], b[3]) for a, b in zip(run, run[1:])]
        usual = sorted(gaps)[len(gaps) // 2]
        words = [run[0][0]]
        for gap, token in zip(gaps, run[1:]):
            if gap > 1.6 * usual + 0.05:
                words.append(token[0])
            else:
                words[-1] += token[0]
        if len(words) == 1 and len(run) >= 10:
            words = _words_in(words[0])
        out += words
        changed = True
        i = j
    return " ".join(out) if changed else None


def _words_in(letters: str) -> list[str]:
    """"CONTRIBUTIONTOTHECOLLECTION", where every gap was the same: the dictionary's words."""
    from ocr.convert_bulletin import _segment_letters

    parts = re.findall(r"\d+(?:st|nd|rd|th)(?=[^a-z]|$)|\d+(?:ST|ND|RD|TH)|[€£]?\d[\d.,:]*|[A-Za-zÀ-ÿ]+(?:['’][A-Za-zÀ-ÿ]+)*[.,;:!?)]*|\S", letters)
    words: list[str] = []
    for part in parts:
        found = re.fullmatch(r"([A-Za-zÀ-ÿ]+)([.,;:!?)]*)", part)
        words += (_segment_letters(found[1]) + found[2] if found else part).split()
    return words


_ORDINAL_DAY_RE = re.compile(r"(?<![\w./:-])(?:[1-9]|[12]\d|3[01])(?![\w./:-])")
_ORDINAL_SUFFIXES = {1: "st", 2: "nd", 3: "rd"}


def _reattach_raised_ordinals(data: dict) -> None:
    """Reinsert isolated, raised ordinal glyphs using their printed position.

    Word PDFs sometimes return the suffix as its own line, after the rest of
    the sentence. Never infer it from nearby words or move a same-size "St".
    """
    digits: list[tuple[dict, int, str, float, float]] = []
    suffixes: list[tuple[dict, dict, str]] = []
    for block in data.get("blocks", []):
        for line in block.get("lines", []):
            spans = line.get("spans", [])
            for span in spans:
                span["text"] = "".join(c["c"] for c in span["chars"])
            if line.get("dir") != (1.0, 0.0):
                continue
            visible = [span for span in spans if span["text"].strip()]
            if len(visible) == 1 and visible[0]["text"].strip() in ("st", "nd", "rd", "th"):
                span = visible[0]
                suffixes.append((line, span, span["text"].strip()))
                continue
            for span in visible:
                for match in _ORDINAL_DAY_RE.finditer(span["text"]):
                    day = int(match[0])
                    expected = "th" if 11 <= day <= 13 else _ORDINAL_SUFFIXES.get(day % 10, "th")
                    glyph = span["chars"][match.end() - 1]
                    digits.append((span, match.end(), expected, glyph["bbox"][2], glyph["origin"][1]))

    edits: dict[int, list[tuple[int, str, dict]]] = {}
    for line, suffix, token in suffixes:
        glyph = next(c for c in suffix["chars"] if not c["c"].isspace())
        x, y = glyph["origin"]
        matches = []
        for span, offset, expected, end_x, baseline in digits:
            size = span["size"]
            if (
                token == expected
                and 0.35 * size <= suffix["size"] <= 1.05 * size  # Adamstown's are as big as the day, only raised
                and 0.15 * size <= baseline - y <= 0.65 * size
                and abs(x - end_x) <= 0.13 * size
            ):
                matches.append((span, offset))
        if len(matches) == 1:
            span, offset = matches[0]
            edits.setdefault(id(span), []).append((offset, token, line))

    for span, *_ in digits:
        pending = edits.pop(id(span), None)
        if not pending:
            continue
        offsets = [edit[0] for edit in pending]
        for offset, token, line in sorted(pending, key=lambda edit: edit[0], reverse=True):
            if offsets.count(offset) == 1:
                span["text"] = span["text"][:offset] + token + span["text"][offset:]
                line["spans"] = []


def _page_lines_with_headings(page) -> list[str]:
    """Lines of one born-digital page; printed headings get a ``## `` prefix.

    A line is a heading when it is short and either set clearly larger than
    the page's body text, or set in bold capitals. That gives the reader real
    section headings (gold-standard rule 3: printed sections as headings)
    instead of "WEEKDAY MASSES" run into the paragraph below it.
    """
    import statistics

    data = page.get_text("rawdict")
    _reattach_raised_ordinals(data)
    sizes: list[float] = []
    for block in data.get("blocks", []):
        for line in block.get("lines", []) or []:
            for span in line.get("spans", []) or []:
                stripped = str(span.get("text") or "").strip()
                if stripped:
                    sizes.extend([round(float(span.get("size") or 0), 1)] * len(stripped))
    median = statistics.median(sizes) if sizes else 0.0
    printed: list[list[dict]] = []
    for block in data.get("blocks", []):
        rows: list[dict] = []
        for line in block.get("lines", []) or []:
            spans = [s for s in (line.get("spans") or []) if str(s.get("text") or "")]
            text = _letters_closed_up(spans) or _join_line_spans(spans)
            if not text:
                continue
            visible = [s for s in spans if str(s.get("text") or "").strip()]
            words = text.split()
            heading = False
            if (
                visible
                and median
                and 1 <= len(words) <= 10
                and _HAS_WORD_RE.search(text)
                and not text.endswith((",", ";", "."))
                and not _NOT_HEADING_START_RE.match(text)
                and not text.startswith("#")
            ):
                biggest = max(float(s.get("size") or 0) for s in visible)
                letters = [c for c in text if c.isalpha()]
                capitals = bool(letters) and (
                    sum(1 for c in letters if c.isupper()) / len(letters) >= 0.8
                )
                bold = all(_span_is_bold(s) for s in visible)
                heading = biggest >= 1.2 * median or (bold and capitals and len(words) <= 6)
            rows.append(_row(text, heading, visible, line))
        printed.append(rows)
    lines, faults = _in_reading_order(printed)
    try:
        lines = _tables_by_row(page, printed, lines, faults)
    except Exception as exc:  # noqa: BLE001 - a strange table never costs the page its words
        print(f"  A table was left as it stands in the PDF ({type(exc).__name__}: {exc}).")
    return without_the_sites_menu(lines)


_MENU_WORDS = frozenset(
    "home|news|diary|church|churches|gallery|photo gallery|community|message board|our mission|contact us|contact|about us|about|history|links|events|calendar|newsletter|"
    "newsletters|parish newsletter|bulletin|mass times|sacraments|safeguarding|privacy policy|cookies policy|cookie policy|terms and conditions|sitemap|site map|admin|search|"
    "login|log in|donate|webcam|schools|location|services|resources".split("|"))


def without_the_sites_menu(lines: list[str]) -> list[str]:
    """A newsletter that is a page of the parish's website is printed with the site's menu and its last line (Achonry-Mullinabreena). Out goes only
    what is nothing else: five or more of a menu's words, one below the other from "Home" on or in one line with bars between them, and a
    line of copyright with the site's rules or its maker."""
    word = lambda line: re.sub(r"\s+", " ", line.lstrip("#").strip()).lower()  # noqa: E731
    out: list[str] = []
    n = 0
    while n < len(lines):
        end = n
        while end < len(lines) and word(lines[end]) in _MENU_WORDS:
            end += 1
        if word(lines[n]) == "home" and end - n >= 5:
            n = end
            continue
        parts = [part for part in (word(part) for part in re.split(r"[|•·]", lines[n])) if part]
        menu = len(parts) >= 4 and "home" in parts and all(part in _MENU_WORDS for part in parts)
        rights = re.search(r"copyright|©", lines[n], re.I) and re.search(r"all rights reserved", lines[n], re.I) and re.search(
            r"privacy policy|terms and conditions|design(?:ed)? by", lines[n], re.I) and len(lines[n]) < 220
        if not menu and not rights:
            out.append(lines[n])
        n += 1
    return out


def _tables_by_row(page, printed: list[list[dict]], lines: list[str], faults: int) -> list[str]:
    """*lines*, or the same with the tables of Masses read row by row where that leaves fewer *faults*: hours without a name (ocr/mass_tables.py)."""
    chosen = printed
    if faults or mass_tables.worth_a_look(printed, lines):
        tables = mass_tables.printed_tables(page)
        moved = mass_tables.at_their_place(printed, tables, page.rect.height)
        if moved is not printed:
            chosen = printed = moved
            lines, faults = _in_reading_order(moved)
        rows, churches = mass_tables.in_rows(tables, printed)
        better, left = _in_reading_order(rows)
        if left < faults or left == faults and (churches or mass_tables.lists(better) < mass_tables.lists(lines)):
            chosen = printed = rows
            lines, faults = better, left
        if faults or mass_tables.lists(lines):
            rows = mass_tables.in_columns(printed, tables)
            better, left = _in_reading_order(rows)
            if left < faults or left == faults and mass_tables.lists(better) < mass_tables.lists(lines):
                chosen, lines, faults = rows, better, left
    apart = mass_tables.hours_apart(chosen)
    if apart is not chosen:
        better, left = _in_reading_order(apart)
        if left <= faults:
            return better
    return lines


def _in_reading_order(printed: list[list[dict]]) -> tuple[list[str], int]:
    """The page's lines, and how many of them are hours and days in a pile, with nobody beside them."""
    blocks: list[list[dict]] = []
    for rows in _times_with_their_names([_whole_rows(rows) for rows in mass_tables.headings_to_their_text(_week_tables(printed))]):
        if blocks and _runs_on(blocks[-1], rows):
            blocks[-1] = _whole_rows(blocks[-1] + rows)
        else:
            blocks.append(rows)
    lefts = [(min(r["x0"] for r in rows), max(r["x1"] - r["x0"] for r in rows), len(rows)) for rows in blocks if rows]
    lines = [f"## {row['text']}" if row["heading"] else row["text"] for rows in blocks for row in _whole_sentences(rows, lefts)]
    return lines, mass_tables.piles(lines)


# ── Lines that belong together ──────────────────────────────────────────
#
# A newsletter breaks a sentence where the column ends. Until 25/12/2026 every printed line was a paragraph of its own on the reader's page:
# 13,900 sentences of the newsletters of 20/12 were cut, "Sunday" stood apart from its "10.00 am", and nobody could tell which hour was whose.

_ITEM_RE = re.compile(
    r"^(?:[•●▪◦■□➢➤✓✔*\uf0b7\uf0a7]|[-–—]\s|\(?(?:\d{1,2}|[a-z]|[ivx]{1,4})[).]\s|\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm|a\.m|p\.m|noon|r\.n|i\.n)\b|"
    r"(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?s?\b|(?:Dé|An)\s+[A-ZÁÉÍÓÚ]|\d{1,2}(?:st|nd|rd|th)\b|[A-Za-zÀ-ÿ’' -]{1,24}:\s?\S)", re.I)
# A line that is complete: an hour, a year, "(1st Anniv)", a telephone number, an address.
_CLOSED_END_RE = re.compile(
    r"(?:\d\s*(?:am|pm|a\.m\.?|p\.m\.?|noon|r\.n\.?|i\.n\.?)|\b\d{1,2}[.:]\d{2}|\)|_{4,}|\S@\S+|www\.\S+|\.(?:ie|com|org|net|uk|info|eu)|\d[\d ]{5,}\d|\b20\d\d)\W*$", re.I)
_HOUR_OR_DAY_RE = re.compile(
    r"\b\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm|a\.m|p\.m|noon)\b|\b\d{1,2}[.:]\d{2}\b|\b(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\b\.?\s*\d{1,2}|\((?:R\.?I\.?P|A|MM|M\.M|\d{1,2}(?:st|nd|rd|th))\b", re.I)
_OPEN_END_RE = re.compile(
    r"(?:\b(?:the|a|an|of|to|and|or|for|in|on|at|with|by|from|our|your|their|his|her|its|is|are|was|were|will|be|been|has|have|that|which|who|this|these|as|if|than|"
    r"until|between|please|contact|all|no|not|can|would|may|fr|st|sr|rev|mr|mrs|dr|agus|na|an|ar|ag|le|go|do|i)\.?|[,&(–—-])$", re.I)


def _row(text: str, heading: bool, spans: list[dict], line: dict) -> dict:
    chars = [c for span in spans for c in span.get("chars", [])]
    while chars and chars[0]["c"].isspace():
        chars.pop(0)
    word = []
    for char in chars:
        if char["c"].isspace():
            break
        word.append(char)
    boxes = [c["bbox"] for c in chars if not c["c"].isspace()] or [line["bbox"]]
    size = max((float(s.get("size") or 0) for s in spans), default=0.0) or 1.0
    return {"chars": [(c["c"], c["bbox"][0], c["bbox"][2]) for c in chars],  # a table's cells can be one printed line (ocr/mass_tables.py)
            "text": text, "heading": heading, "x0": min(b[0] for b in boxes), "x1": max(b[2] for b in boxes), "y0": line["bbox"][1], "y1": line["bbox"][3],
            "size": size, "level": line.get("dir") == (1.0, 0.0), "cells": 1,
            "word": word[-1]["bbox"][2] - word[0]["bbox"][0] if word else 0.0}


_A_DAY_RE = re.compile(
    r"(?:(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?\.?,?(?:\s*\d{1,2}(?:st|nd|rd|th)?)?(?:\s+[a-z]{3,9}\.?)?|\d{1,2}(?:st|nd|rd|th)(?:\s+[a-z]{3,9}\.?)?)", re.I)


def _week_tables(blocks: list[list[dict]]) -> list[list[dict]]:
    """A table with the days across its top, "Sun | Sun | Mon | Tue" over "Farran 9:30am | Ovens 11am | | Farran 9:30am", is read down each column.

    Read across, Monday had the Mass of Tuesday, for Monday has none (Ovens & Farran, 20/12/2026).
    """
    cells = [row for rows in blocks for row in rows if row["level"]]
    days = sorted((row for row in cells if _A_DAY_RE.fullmatch(row["text"])), key=lambda row: row["x0"])
    gone: set[int] = set()
    put: dict[int, list[dict]] = {}
    for first in days:
        head = [row for row in days if abs(row["y0"] + row["y1"] - first["y0"] - first["y1"]) < 0.7 * (first["y1"] - first["y0"])]
        if len(head) < 4 or head[0] is not first or id(first) in gone:
            continue
        numbers = [int(row["text"][:2].rstrip("stndrh")) for row in head if row["text"][:1].isdigit()]
        steps = [b - a for a, b in zip(numbers, numbers[1:])]
        weekly = len(numbers) == len(head) and all(step in (7, -21, -22, -23, -24) for step in steps)  # "19th Dec | 26th Dec | 2nd Jan" (Ovens)
        if numbers and not weekly and any(step != 1 for step in steps):
            continue  # "35th | 15th | 28th": anniversaries
        middle = [(row["x0"] + row["x1"]) / 2 for row in head]
        pitch = min(b - a for a, b in zip(middle, middle[1:]))
        said: list[list[dict]] = [[] for _ in head]
        bottom, high = max(row["y1"] for row in head), first["y1"] - first["y0"]
        below = sorted((row for row in cells if row["y0"] > bottom - 0.4 * high and middle[0] - pitch < (row["x0"] + row["x1"]) / 2 < middle[-1] + pitch / 2),
                       key=lambda row: row["y0"])
        for row in below:
            at = min(range(len(head)), key=lambda n: abs((row["x0"] + row["x1"]) / 2 - middle[n]))
            if (
                row["y0"] > bottom + 0.9 * high or abs((row["x0"] + row["x1"]) / 2 - middle[at]) > 0.3 * pitch
                or at and row["x0"] < middle[at - 1] or at + 1 < len(head) and row["x1"] > middle[at + 1]
            ):
                break
            said[at].append(row)
            bottom = max(bottom, row["y1"])
        if sum(map(bool, said)) < 0.6 * len(head):
            continue
        lines = []
        for day, own in zip(head, said):
            text = ""
            for row in own:
                text += (", " if text and re.match(r"\d", row["text"]) and re.search(r"[a-z]$", text) and re.search(r"\d", text) else " " if text else "") + row["text"]
            if text:
                lines.append({**day, "text": f"{day['text']}: {text}", "heading": False, "level": False})  # not level: nothing is joined to it
        if lines:
            lines[0]["area"] = (head[0]["x0"], first["y0"], head[-1]["x1"], bottom)
        put[id(first)] = lines
        gone |= {id(row) for row in [*head, *(row for own in said for row in own)]}
    if not put:
        return blocks
    out = []
    for rows in blocks:
        rest: list[dict] = []
        for row in rows:
            if id(row) in put:
                out += [rest, put[id(row)]]
                rest = []
            elif id(row) not in gone:
                rest.append(row)
        out.append(rest)
    out = [rows for rows in out if rows]
    for lines in put.values():
        at = next((n for n, rows in enumerate(out) if rows is lines), None)
        if at is not None:
            out = mass_tables.below_its_heading(out, [at], lines[0]["area"])
    return out


_A_TIME_CELL_RE = re.compile(r"\b\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm|a\.m|p\.m|noon)\b|\b\d{1,2}[.:]\d{2}\b|^(?:mon|tue|wed|thu|fri|sat|sun)", re.I)


def _times_with_their_names(blocks: list[list[dict]]) -> list[list[dict]]:
    """"Sat 6pm", "Sun 10am" in one column and the names they are said for in the next: one row each (Beaumont, Loughrea, Sallynoggin 20/12/2026)."""
    out = [list(rows) for rows in blocks]
    for a, printed in enumerate(blocks):
        times = mass_tables.day_over_hour(printed)
        if len(times) < 3 or not all(row["level"] for row in times) or sum(
                len(row["text"]) < 26 and bool(_A_TIME_CELL_RE.search(row["text"])) for row in times) < 0.7 * len(times):
            continue
        right = max(row["x1"] for row in times)
        for c, names in enumerate(out):
            if c == a or len(names) < len(times) or not all(row["level"] for row in names):
                continue
            pairs: dict[int, dict] = {}
            for row in times:
                own = [n for n, other in enumerate(names) if other["x0"] >= right - 1 and abs(row["y0"] + row["y1"] - other["y0"] - other["y1"]) < 0.7 * min(
                    row["y1"] - row["y0"], other["y1"] - other["y0"])]
                if len(own) == 1 and own[0] not in pairs:
                    pairs[own[0]] = row
            if len(pairs) < len(times):
                continue
            beside = [names[n] for n in pairs]
            first = min(pairs)
            if first and not names[first - 1]["heading"] and abs(names[first - 1]["x0"] - names[first]["x0"]) < 0.6 * times[0]["size"] and (
                    0 < names[first]["y0"] - names[first - 1]["y0"] < 1.6 * (names[first]["y1"] - names[first]["y0"])):
                continue  # a list of names that begins higher than the hours is a list of its own (Aghagallon's anniversaries)
            if (
                min(row["x0"] for row in beside) - right > 1.6 * max(row["size"] for row in times)
                or max(row["x0"] for row in beside) - min(row["x0"] for row in beside) > times[0]["size"]
                or sum(bool(re.match(r"(?:mon|tue|wed|thu|fri|sat|sun)", row["text"], re.I)) for row in beside) > 0.3 * len(beside)
                or sum(row["text"][:1].islower() or row["text"].endswith((",", "-", "&")) for row in beside) > 0.1 * len(beside)  # running text beside a list
            ):
                continue
            out[a] = []
            out[c] = [{**row, "text": f"{pairs[n]['text']} {row['text']}", "x0": pairs[n]["x0"], "cells": 2, "heading": False} if n in pairs else row
                      for n, row in enumerate(names)]
            break
    return [rows for rows in out if rows]


def _runs_on(above: list[dict], rows: list[dict]) -> bool:
    """Some papers (Melmount, Adamstown) give every printed line as a block of its own. One line right below the other, in one column, is one text."""
    if not above or not rows or min(len(above), len(rows)) != 1:
        return False
    last, first = above[-1], rows[0]
    if _on_one_height(last, first) and first["x0"] - last["x1"] <= 0.6 * max(first["size"], last["size"]):
        return True
    high = last["y1"] - last["y0"]
    left, middle = min(row["x0"] for row in above), (last["x0"] + last["x1"]) / 2
    return (
        last["level"] and first["level"] and not last["heading"] and not first["heading"]
        and abs(first["size"] - last["size"]) <= 0.1 * last["size"]
        and (abs(first["x0"] - left) <= 0.5 * last["size"] or abs((first["x0"] + first["x1"]) / 2 - middle) <= 0.4 * last["size"])  # or centred
        and -0.35 * high <= first["y0"] - last["y1"] <= 0.5 * high
    )


def _whole_rows(rows: list[dict]) -> list[dict]:
    """"Sunday" and "10.00 am" on one height are one row. Two long texts side by side are two columns, and stay apart."""
    by_the_word = _by_the_word(rows)
    if by_the_word:
        few = sum(not _on_one_height(a, b) for a, b in zip(rows, rows[1:])) < 3 and sum(row["heading"] for row in rows) >= 0.6 * len(rows)
        rows = [{**row, "heading": few} for row in rows]
    out: list[dict] = []
    for row in rows:
        last = out[-1] if out else None
        if last and _on_one_height(last, row):
            gap = (row["x0"] - last["x1"]) / max(row["size"], last["size"])
            near = gap <= (3 if by_the_word else 0.6)  # the next word of the line
            if near and (by_the_word or row["heading"] == last["heading"]) or (
                    not near and not row["heading"] and not last["heading"] and min(len(row["text"]), len(last["text"])) < 28
                    and (by_the_word or not _begins_a_name(last.get("tail", last["text"]), row["text"]))):
                out[-1] = {**last, "text": f"{last['text']}{'' if gap <= 0.08 else ' ' if near or by_the_word or not _two_names(last.get('tail', last['text']), row['text']) else ' | '}{row['text']}", "x1": row["x1"], "y1": max(last["y1"], row["y1"]),
                           "cells": last["cells"] + (0 if near else 1), "tail": f"{last.get('tail', last['text'])} {row['text']}" if near else row["text"]}
                continue
        out.append(row)
    return out


_NO_NAME_RE = re.compile(
    r"\b(?:mass(?:es)?|church|chapel|parish|feast|intentions?|office|centre|school|collection|tel|telephone|phone|mobile|email|christmas|readers?|ministers?|"
    r"servers?|sunday|monday|tuesday|wednesday|thursday|friday|saturday|street|road|saint|st|times?|weekend|service|people|holy|january|december)\b", re.I)
_WHOLE_NAME_RE = re.compile(r"[A-ZÁÉÍÓÚ][^\W\d_]*[^\W\d_’'.]\S*(?:\s+(?:&|and|née|nee|[A-ZÁÉÍÓÚ]\S*|[ií]|de|van|\(\S+\)))*\s+(?:O[’'])?[A-ZÁÉÍÓÚ][^\W\d_]*[^\W\d_]", re.U)


def _two_names(left: str, right: str) -> bool:
    """Names in two columns, "Mary Burke" and "John Walsh" with a wide gap between them, are two people: a bar goes between them, not only a space.
    Each side has a whole name. "Rosemary" and "O'Carroll", which a scanner set far apart, are one person."""
    if re.search(r"(?:[&,:–-]|\band)$", left) or re.match(r"(?:[&,–-]|and\b)", right):
        return False
    for part in (re.sub(r"\([^)]*\)", " ", side).strip() for side in (left, right)):
        if hour := mass_tables._TIME.match(part):  # "10.00am Cathal Bennett" in one piece (Tullogher's readers)
            part = part[hour.end():].strip()
        if re.match(r"(?:deceased |dec[’']?d\.? )?members of the [A-Z]", part, re.I):
            continue
        part = re.sub(r"\s[–-]\s\d{1,2}(?:st|nd|rd|th) Anniv\w*\.?$", "", part)
        part = re.sub(r",[^,]*\b(?:Road|Street)$", "", part)  # an address after the name
        if re.search(r"\d|[€£:@]", part) or _NO_NAME_RE.search(part) or not _mostly_names(part) or not _WHOLE_NAME_RE.match(part):
            return False
    return True


def _begins_a_name(left: str, right: str) -> bool:
    """"Helen Harte" and, in the next column, "Margaret" over "McLaughlin": the first name stays with what is printed below it (Strabane)."""
    return not re.match(r"(?:Anniv\w*|Remem\w*|Birth\w*|Deceased|Dec|Recent\w*|Intentions?)\b", right) and bool(re.fullmatch(r"[A-ZÁÉÍÓÚ][a-zà-ÿ]{2,}", right)) and _two_names(left, f"{right} {right}")


def _by_the_word(rows: list[dict]) -> bool:
    """Newry's and Lisburn's scanner gave every word or two by itself (20/12/2026), and each was a paragraph on the reader's page.

    The words of a sentence stand close together, and not below each other as the columns of a table do.
    """
    beside = [(a, b) for a, b in zip(rows, rows[1:]) if _on_one_height(a, b)]
    if len(rows) < 4 or len(beside) < 0.6 * len(rows):
        return False
    gaps = sorted((b["x0"] - a["x1"]) / max(a["size"], b["size"]) for a, b in beside)
    if gaps[len(gaps) // 2] > 1.7:
        return False
    lines: list[list[dict]] = [[rows[0]]]
    for a, b in zip(rows, rows[1:]):
        if _on_one_height(a, b):
            lines[-1].append(b)
        else:
            lines.append([b])
    under = 0
    for n, line in enumerate(lines):
        near = [other for m in (n - 1, n + 1) if 0 <= m < len(lines) for other in lines[m]]
        under += sum(any(abs(w["x0"] - o["x0"]) <= 1 or abs(w["x0"] + w["x1"] - o["x0"] - o["x1"]) <= 2 for o in near) for w in line[1:])
    return under < 0.5 * len(beside)


def _on_one_height(last: dict, row: dict) -> bool:
    return (
        row["level"] and last["level"] and row["x0"] >= last["x1"] - 1
        and abs((row["y0"] + row["y1"]) - (last["y0"] + last["y1"])) < 0.7 * min(row["y1"] - row["y0"], last["y1"] - last["y0"])
    )


def _whole_sentences(rows: list[dict], lefts: list[tuple[float, float, int]]) -> list[dict]:
    """Join a line to the next one when the paper broke it only for want of room: its next word would not have fitted."""
    if len(rows) < 2:
        return rows
    left, own = min(r["x0"] for r in rows), max(r["x1"] - r["x0"] for r in rows)
    even = sum(r["x1"] - r["x0"] >= 0.85 * own for r in rows[:-1]) >= 0.6 * (len(rows) - 1)
    room = own
    if len(rows) < 3 or not even:
        room = max([own, *(width for x, width, _ in lefts if abs(x - left) <= 8 and width <= 1.6 * own)])
    # A list of Masses or of names: each line is complete, however long.
    a_list = sum(bool(_HOUR_OR_DAY_RE.search(r["text"])) for r in rows) >= 0.5 * len(rows) or sum(_mostly_names(r["text"]) for r in rows) >= 0.6 * len(rows)
    verse = len(rows) >= 3 and all(re.match(r"\W*[A-ZÀ-Þ]", r["text"]) for r in rows) and sum(r["text"].endswith((",", ".", ";", "!", "?")) for r in rows) >= 0.6 * len(rows)
    a_list = a_list or verse
    out = [dict(rows[0])]
    end = rows[0]  # the last printed line of what is being put together
    for row in rows[1:]:
        text, last = row["text"], out[-1]["text"]
        beside = row["y0"] < end["y1"] - 0.5 * (end["y1"] - end["y0"])
        apart = row["y0"] - end["y1"] > 0.9 * (end["y1"] - end["y0"])
        if (
            row["heading"] or end["heading"] or beside or apart or not (row["level"] and end["level"]) or end["cells"] > 1 or last.endswith(":")
            or abs(row["size"] - end["size"]) > 0.15 * end["size"]
        ):
            joined = False
        elif text[:1].islower() and not re.match(r"(?:www\.|\S+@)", text):
            joined = not last.endswith((".", "!", "?")) or not a_list
        elif _CLOSED_END_RE.search(last) or _spaced_out(last) or _spaced_out(text):
            joined = False
        elif _OPEN_END_RE.search(last) and not (last.endswith(",") and text[:1].isupper()):  # a verse has its commas at the end of the line
            joined = True
        elif a_list or _ITEM_RE.match(text) or row["cells"] > 1 or last.endswith((".", "!", "?")) and not (even and len(rows) >= 3):
            joined = False
        else:
            joined = end["x1"] - end["x0"] + 0.25 * end["size"] + row["word"] > 0.985 * room
        if joined:
            out[-1]["text"] = last[:-1] + text if last.endswith("-") and last[-2:-1].isalpha() and text[:1].islower() and _one_word(last, text) else f"{last} {text}"
        else:
            out.append(dict(row))
        end = row
    return out


def _mostly_names(text: str) -> bool:
    words = [w for w in re.findall(r"[A-Za-zÀ-ÿ’']{3,}", text) if w.lower() not in ("and", "the", "agus")]
    return len(text) < 70 and bool(words) and sum(w[:1].isupper() for w in words) >= 0.7 * len(words)


def _spaced_out(text: str) -> bool:
    """"M O N K S T O W N"."""
    return len(re.findall(r"(?<!\S)\w(?!\S)", text)) >= 4


def _one_word(line: str, following: str) -> bool:
    """"Satur-" and "day" are one word, "prize-" and "winning" keep their hyphen."""
    try:
        from wordfreq import zipf_frequency
    except Exception:  # pragma: no cover - optional dependency
        return False
    head, tail = re.search(r"([A-Za-zÀ-ÿ]+)-$", line), re.match(r"[A-Za-zÀ-ÿ]+", following)
    return bool(head and tail) and zipf_frequency(head[1] + tail[0], "en") >= 2.0


def _extract_pymupdf_pages(pdf_path: str | Path) -> list[list[str]] | None:
    try:
        import pymupdf
    except ImportError:
        return None
    try:
        doc = pymupdf.open(str(pdf_path))
    except Exception:
        return None
    try:
        if doc.page_count == 0:
            return None
        out: list[list[str]] = []
        for index in range(doc.page_count):
            page = doc[index]
            try:
                out.append(_page_lines_with_headings(page))
                continue
            except Exception:
                pass
            try:
                out.append(_lines_from_raw(page.get_text("text") or ""))
            except Exception:
                out.append([])
        return out
    finally:
        try:
            doc.close()
        except Exception:
            pass


def prefer_pymupdf_page_lines(
    pymu: list[list[str]] | None,
    pypdf: list[list[str]] | None,
) -> list[list[str]]:
    """PyMuPDF first; pypdf only where PyMuPDF has nothing usable.

    pypdf often glues words across line ends ("4thDecember",
    "AnnouncedYouth") and splits ligatures ("cof fee", "dif ficult",
    "1 1am"). The old "richer page wins" rule picked pypdf whenever it
    had more characters, which put those errors on the public viewer.
    """
    pymu = list(pymu or [])
    pypdf = list(pypdf or [])
    n = max(len(pymu), len(pypdf))
    out: list[list[str]] = []
    for i in range(n):
        a = pymu[i] if i < len(pymu) else []
        b = pypdf[i] if i < len(pypdf) else []
        if a and any("Ø" in line for line in b):
            independent = "\n".join(a)
            b = [restore_verified_fadas(line, independent) for line in b]
        a_chars = page_text_char_count(a)
        b_chars = page_text_char_count(b)
        a_usable = bool(a) and not page_text_is_garbage(a)
        b_usable = bool(b) and not page_text_is_garbage(b)
        if a_usable and (a_chars >= 0.6 * b_chars or not b_usable):
            out.append(a)
        elif b_usable and (not a_usable or b_chars > a_chars):
            out.append(b)
        elif (a or b) and not a_usable and not b_usable and _has_no_words(a or b):
            # Only scraps: a scanner's own reading of a page lying sideways (Clonduff, Castlepollard,
            # Ardagh-Carrickerry 20/12/2026). No words at all, so the page is read properly instead.
            out.append([])
        else:
            out.append(a if a_chars >= b_chars else b)
    return out


_ORDINARY_WORD_RE = re.compile(r"[A-Za-zÀ-ÿ][a-zà-ÿ'’]{3,}|[A-ZÀ-Ý]{4,}")


def _has_no_words(lines: list[str]) -> bool:
    """True when fewer than one piece in twenty is an ordinary word.

    The three scans above have none in a hundred. A page of names and "(A)" for anniversaries has one in three
    (Adamstown 20/12/2026), and a design set in single letters, "B R I A N , H E L E N" (Balally), is words too.
    """
    tokens = " ".join(lines).split()
    if sum(len(token) == 1 for token in tokens) > 0.6 * len(tokens):
        return False
    words = sum(1 for token in tokens if _ORDINARY_WORD_RE.fullmatch(token.strip(".,;:!?()[]\"“”&/-–…*"))
                and re.search(r"[aeiouyáéíóú]", token, re.I))
    return words < 0.05 * len(tokens)


def pick_richer_page_lines(
    first: list[list[str]] | None,
    second: list[list[str]] | None,
) -> list[list[str]]:
    """Choose legible text per page before using character count as a tie-break.

    PDF glyph maps can yield *more* text that is mostly symbol scraps.
    Previously the longer extract always won, even when the alternative
    parser extracted coherent notices. Never reward extra garbage solely
    because it has more characters. If both look legible (or both look
    suspect), preserve the existing richer-page rule.
    """
    first = list(first or [])
    second = list(second or [])
    n = max(len(first), len(second))
    out: list[list[str]] = []
    for i in range(n):
        a = first[i] if i < len(first) else []
        b = second[i] if i < len(second) else []
        if a and b:
            a_garbage = page_text_is_garbage(a)
            b_garbage = page_text_is_garbage(b)
            if a_garbage != b_garbage:
                out.append(b if a_garbage else a)
                continue
        out.append(a if page_text_char_count(a) >= page_text_char_count(b) else b)
    return out


def extract_all_page_lines(pdf_path: str | Path) -> list[list[str]] | None:
    """Return per-page lines from PyMuPDF + pypdf, keeping the richer page.

    Does not reject mixed megas (image pages + born-digital pages).
    """
    path = Path(pdf_path)
    if not path.is_file():
        return None
    from ocr.ocr_cache import cached_pdf_result

    return cached_pdf_result("page-lines-17", path, "", lambda: _extract_all_page_lines_uncached(path))


def _extract_all_page_lines_uncached(path: Path) -> list[list[str]] | None:
    pymu = _extract_pymupdf_pages(path)
    pypdf = _extract_pypdf_pages(path)
    if not pymu and not pypdf:
        return None
    return prefer_pymupdf_page_lines(pymu, pypdf)


def extract_text_pages(pdf_path: str | Path) -> list[list[str]] | None:
    """Return per-page line lists if the PDF has enough embedded text.

    Parameters
    ----------
    pdf_path:
        Path to a PDF file.

    Returns
    -------
    list[list[str]] | None
        One list of lines per page, or ``None`` if text density is too low.
    """
    page_lines = extract_all_page_lines(pdf_path)
    if not page_lines:
        return None

    total_chars = sum(len("\n".join(lines)) for lines in page_lines)
    if total_chars < MIN_TOTAL_CHARS:
        return None

    non_empty = [lines for lines in page_lines if lines]
    if not non_empty:
        return None

    avg_chars = total_chars / max(len(page_lines), 1)
    if avg_chars < MIN_CHARS_PER_PAGE:
        return None

    return page_lines


def all_pages_have_embedded_text(pages: list[list[str]] | None) -> bool:
    """True iff *pages* is non-empty and no page looks sparse/banner-only."""
    if not pages:
        return False
    return all(not page_is_sparse(lines) for lines in pages)


# Words that are real in a bulletin. A photo page is mostly other scraps.
_KEEP_WORDS = frozenset({
    "a", "i", "o", "am", "an", "as", "at", "be", "by", "do", "go", "he", "if", "in",
    "is", "it", "me", "my", "no", "of", "on", "or", "so", "to", "up", "us", "we",
    "the", "and", "for", "you", "can", "now", "all", "who", "our", "are", "was",
    "not", "but", "his", "her", "has", "had", "any", "its", "out", "may", "let",
    "one", "two", "per", "new", "old", "day", "god", "see", "ask", "na", "ar",
    "ag", "le", "mo", "sa", "gan", "mar", "se", "si", "ni", "ma", "mas", "fiu",
    "aon", "don", "den", "seo", "sin", "agus", "ach",
    "mass", "masses", "sunday", "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "parish", "church", "priest", "office", "email",
    "phone", "vigil", "funeral", "anniversary", "anniversaries", "intention",
    "intentions", "collection", "newsletter", "bulletin", "rosary", "adoration",
    "baptism", "confession", "confessions", "novena", "sympathy", "family",
    "families", "please", "welcome", "thank", "thanks", "holy", "time", "times",
    "ordinary", "week", "morning", "evening", "night", "this", "that", "with",
    "from", "your", "have", "will", "been", "were", "they", "them", "their",
    "there", "here", "when", "what", "which", "after", "before", "about",
    "into", "over", "also", "only", "more", "some", "than", "then", "every",
    "each", "other", "people", "lord", "jesus", "mary", "saint", "rest",
    "peace", "soul", "souls", "dead", "deceased", "recently", "month", "mind",
    "pray", "prayer", "prayers", "notice", "notices", "news", "community",
    "bingo", "contact", "website", "online", "donation", "donations",
    "safeguarding", "children", "child", "october", "september", "november",
    "december", "january", "february", "march", "april", "june", "july",
    "august", "may", "sides", "story", "candle", "remembrance", "cross",
    "coming", "memory", "two", "are", "there", "every", "both", "such",
    "would", "could", "should", "today", "open", "closed", "special",
    "private", "public", "reading", "gospel", "fr", "pp", "st", "cc", "rip",
    "am", "pm", "rev", "lit", "tel",
})
_ACCENTED = re.compile(r"[áéíóúÁÉÍÓÚ]")
_VOWEL = re.compile(r"[aeiouáéíóú]", re.I)
_CONSONANT_RUN = re.compile(r"[bcdfghjklmnpqrstvwxyz]{3}", re.I)


_SHORT_OK = frozenset({
    "a", "i", "o", "am", "an", "as", "at", "be", "by", "do", "go", "he", "if", "in",
    "is", "it", "me", "my", "no", "of", "on", "or", "so", "to", "up", "us", "we",
    "na", "ar", "ag", "le", "mo", "sa",
})
_ABBREV_OK = frozenset({
    "fr", "pp", "st", "cc", "am", "pm", "rev",
    "gal", "ps", "lk", "jn", "mt", "mk",
})
# A short word with none of these is not ordinary English. Used only to
# spot photo leftovers such as jeboi. Real words are still kept unless
# they sit in a run of leftovers.
_COMMON_TRIGRAM = frozenset({
    "the", "and", "ing", "ion", "ent", "tio", "for", "her", "ter", "ate",
    "ver", "all", "wit", "thi", "tha", "hat", "his", "ere", "rea", "com",
    "ome", "man", "any", "ive", "pro", "res", "est", "ati", "str", "tre",
    "day", "sun", "mas", "ass", "par", "ari", "ris", "ish", "chu", "hur",
    "rch", "tim", "ime", "wee", "eek", "ord", "pri", "rie", "not", "ice",
    "ple", "lea", "eas", "ase", "wil", "ill", "hav", "ave", "bee", "een",
    "fro", "rom", "whi", "hic", "ich", "out", "int", "nto", "ove", "als",
    "onl", "nly", "mor", "som", "eve", "sid", "ide", "des", "lov", "vin",
    "hol", "oly", "cro", "ros", "mem", "ory", "can", "dle", "sto", "tor",
    "who", "ear", "yea", "ann", "way", "she", "ash",
})
_GOOD_ENDING = re.compile(
    r"(?:ed|es|er|ly|ing|ion|day|ous|ent|ant|est|ist|ity|ate|ful|ness|ment|ments|ship|th|mas)$",
    re.I,
)


def _letters_of(token: str) -> str:
    return re.sub(r"[^A-Za-zÀ-ÿ]", "", token or "")


def _token_is_scrap(token: str) -> bool:
    """A one-to-three letter leftover, not a real short word or Fr/PP/St."""
    if re.search(r"\d", token or ""):
        return False
    if re.fullmatch(r"[&/|~–—.+]+", token or ""):
        return False
    if _ACCENTED.search(token or ""):
        return False
    letters = _letters_of(token)
    if not letters or len(letters) > 3:
        return False
    low = letters.lower()
    if low in _ABBREV_OK or low in _KEEP_WORDS or low in _SHORT_OK:
        return False
    return True


# "gd" inside kingdom is a real word. egdirae has gd that is not after n.
_BAD_BIGRAM = re.compile(
    r"(?<!n)gd|gk|gq|gx|jx|qx|vx|zx|bq|cx|fq|hx|kx|pq|qj|qk|qy|qz|xj",
    re.I,
)
# ala, ece: a scrap shaped like a vowel, a consonant, the same vowel.
_ABA_SCRAP = re.compile(r"^([aeiou])[bcdfghjklmnpqrstvwxyz]\1$", re.I)


def _junk_kind(token: str) -> str:
    """'hard' photo scrap, 'soft' odd token, or '' for a real word.

    Soft tokens are removed only when they sit beside a hard scrap.
    Two ordinary words that merely look odd are left alone.
    """
    if re.fullmatch(r"[&/|~–—.+]+", token or ""):
        return ""
    low_all = (token or "").lower()
    if "@" in (token or "") or "http" in low_all or low_all.startswith("www"):
        return ""
    if _ACCENTED.search(token or ""):
        return ""
    if re.search(r"[{}|\\^<>]", token or ""):
        return "hard"
    if re.search(r"\d", token or ""):
        return ""
    letters = _letters_of(token)
    # Initials ("T & B Marron", "P J Rooney"), "2 x €10", and a word cut at the end of the line ("Au-") are no scraps (Loughguile, Letterkenny 20/12/2026).
    if not letters or len(letters) == 1 and (letters.isupper() or letters == "x") or re.search(r"[A-Za-zÀ-ÿ][-–]$", token):
        return ""
    low = letters.lower()
    if low in _KEEP_WORDS or low in _ABBREV_OK or low in _SHORT_OK:
        return ""
    if token[:1].isupper() and len(letters) >= 3 and _VOWEL.search(low):
        return ""
    if not re.search(r"[bcdfghjklmnpqrstvwxyz]", low):
        return "hard"
    if _BAD_BIGRAM.search(low):
        return "hard"
    if _ABA_SCRAP.fullmatch(low):
        return "hard"
    if len(letters) <= 2:
        return "hard"
    if token[:1].isupper() or len(letters) > 8 or _GOOD_ENDING.search(low):
        return ""
    grams = {low[i:i + 3] for i in range(max(0, len(low) - 2))}
    if len(letters) >= 4 and grams and not grams & _COMMON_TRIGRAM:
        return "soft"
    if len(letters) == 3:
        return "soft"
    return ""


def _is_address_like(token: str) -> bool:
    return bool(re.search(r"@|://|^www\.|\w\.(?:ie|com|org|net|uk|eu)\b", token, re.I))


def _cluster_transparent(token: str) -> bool:
    """A single digit, a mark, or a two-letter capital between scraps.

    It stays. Real words such as the, of, and new split the run, so a
    sentence is not pulled into the scrap beside it.
    """
    if re.fullmatch(r"\d", token or ""):
        return True
    letters = _letters_of(token)
    if not letters:
        return True
    return letters.isupper() and len(letters) <= 2


def drop_photo_junk_tokens(text: str) -> str:
    """Drop a photo leftover only when it sits beside another leftover.

    One odd token in a real sentence stays. Irish with fadas stays.
    Phones, emails and capital names stay.
    """
    tokens = (text or "").split()
    if len(tokens) < 4 or not any(
        re.search(r"[{}\\^<>]|\w\||\|\w", token) or _BAD_BIGRAM.search(_letters_of(token)) and not _is_address_like(token) or _ABA_SCRAP.fullmatch(_letters_of(token))
        for token in tokens
    ):
        return text or ""  # Typed, with nothing in it that only a photo leaves: "Maire Uí", "po polsku", "These ae now available" stay.
    kinds = [_junk_kind(tok) for tok in tokens]
    for i, token in enumerate(tokens[:-1]):  # "Pa Jo Linnane"
        if kinds[i] and re.fullmatch(r"[A-Z][a-z]", token) and re.match(r"[A-Z][a-z]", tokens[i + 1]):
            kinds[i] = ""
    drop = [False] * len(tokens)
    i = 0
    while i < len(tokens):
        if not kinds[i] and not _cluster_transparent(tokens[i]):
            i += 1
            continue
        j = i
        while j < len(tokens) and (kinds[j] or _cluster_transparent(tokens[j])):
            j += 1
        run = [k for k in range(i, j) if kinds[k]]
        hard = [k for k in run if kinds[k] == "hard"]
        strong = [
            k for k in hard
            if re.search(r"[{}|\\^<>]", tokens[k])
            or _BAD_BIGRAM.search(_letters_of(tokens[k]))
            or _ABA_SCRAP.fullmatch(_letters_of(tokens[k]) or "")
            or (
                _letters_of(tokens[k])
                and not re.search(
                    r"[bcdfghjklmnpqrstvwxyz]", _letters_of(tokens[k]), re.I
                )
            )
        ]
        # A symbol, a nonsense bigram, or a vowel-only scrap can take the
        # odd tokens beside it. A stray "n" or "HT" must not.
        if strong and len(run) >= 2:
            for k in run:
                drop[k] = True
        elif len(hard) >= 2:
            for k in hard:
                drop[k] = True
        else:
            for k in strong:
                # A lone "eve" is a word. "ala" beside racy is a photo scrap.
                if _ABA_SCRAP.fullmatch(_letters_of(tokens[k]) or ""):
                    continue
                drop[k] = True
        i = j
    for k, gone in enumerate(drop):
        if not gone or k == 0 or drop[k - 1]:
            continue
        letters = _letters_of(tokens[k - 1])
        if letters.isupper() and 3 <= len(letters) <= 6:
            drop[k - 1] = True
    if not any(drop):
        return text
    return " ".join(tok for tok, gone in zip(tokens, drop) if not gone)


def page_text_is_garbage(lines: list[str] | None) -> bool:
    """True when a page is mostly photo scraps, not a readable bulletin."""
    tokens = " ".join(lines or []).split()
    if len(tokens) < 12:
        return False
    if sum(1 for tok in tokens if _ACCENTED.search(tok)) >= 4:
        return False
    scraps = sum(
        1
        for tok in tokens
        if _token_is_scrap(tok) or re.search(r"[{}|\\^]|ffi!", tok)
    )
    return scraps / len(tokens) >= 0.18


def pictures_below_a_heading(pdf_path: str | Path, pages: list[list[str]] | None) -> list[int]:
    """The pages (from 0) where a picture holds the newsletter and only a few words beside it are typed.

    St Pappin's of 20/12/2026 is the parish's web page with the newsletter as a photo on it. Its 227 typed letters, "Parish Newsletter New Roof on
    Holy Spirit Church", made it a typed page, and nobody read the photo: no Christmas Mass of that parish stood in the text.
    """
    few = [n for n, lines in enumerate(pages or []) if not page_is_sparse(lines) and page_text_char_count(lines) < 400]
    if not few:
        return []
    found = []
    try:
        import pymupdf

        with pymupdf.open(str(pdf_path)) as doc:
            for n in few:
                page = doc[n]
                boxes = [pymupdf.Rect(image["bbox"]) & page.rect for image in page.get_image_info()]
                if max((box.width * box.height for box in boxes if not box.is_empty), default=0) >= 0.4 * page.rect.width * page.rect.height:
                    found.append(n)
    except Exception as exc:  # noqa: BLE001 - then these pages are typed ones, as before
        print(f"  Pictures below a heading could not be looked for ({type(exc).__name__}: {exc}).")
    return found


def prefer_embedded_page_text(
    pdf_path: str | Path,
    pages_text: list[list[str]] | None,
) -> list[list[str]]:
    """Replace vision OCR with native PDF text on pages that are not sparse."""
    native = extract_all_page_lines(pdf_path) or []
    vision = [list(lines or []) for lines in (pages_text or [])]
    n = max(len(native), len(vision))
    out: list[list[str]] = []
    for i in range(n):
        nat = native[i] if i < len(native) else []
        vis = vision[i] if i < len(vision) else []
        if nat and vis[: len(nat)] == nat:
            out.append(vis)  # its typed words, and below them those of the picture
        elif nat and not page_is_sparse(nat) and not page_text_is_garbage(nat):
            out.append(nat)
        elif vis:
            out.append(vis)
        else:
            out.append(nat)
    return out
