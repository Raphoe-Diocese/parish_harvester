"""Validate curated Christmas data: parishes/christmas_2026/<diocese_folder>.json.

Each service/confession `source` must be a quote found in that parish's published newsletter text
(docs/parishes/<folder>/<key>-ocr.html, else <key>.html); its `time` (and `church`, if given) must
appear in the quote or within +-400 characters around it.

Usage:
    python scripts/check_christmas_curated.py [diocese_folder ...] [--dir parishes/christmas_2026]
                                              [--site docs] [--today YYYY-MM-DD]
Exit status 1 on any error.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import html
import importlib.util
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_spec = importlib.util.spec_from_file_location("enrich_site", HERE / "enrich_site.py")
es = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("enrich_site", es)
_spec.loader.exec_module(es)

STATUSES = {"complete", "partial", "none-printed"}
DAYS = {"Christmas Eve": "2026-12-24", "Christmas Day": "2026-12-25", "St Stephen's Day": "2026-12-26"}
DAY_VALUES = set(DAYS) | {"other"}
KINDS = {"Mass", "Vigil Mass", "Midnight Mass", "Family Mass", "Children's Mass", "Carol service", "Service"}
CONF_KINDS = {"Confession", "Penitential service"}
WINDOW = 400
HEADING_REACH = 1500  # folded letters: a column of one church's Masses, not another part of the newsletter
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def fold(text: str) -> str:
    """Case-, fada-, whitespace- and punctuation-insensitive form (letters and digits only)."""
    text = html.unescape(text or "").replace("’", "'")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", text.lower())


_NOT_A_NAME = {"church", "chapel", "parish", "the", "and", "saint", "saints", "sts", "our", "oratory", "cathedral"}


def _words(text: str) -> list[str]:
    """The words of a text: lower case, no accents, "St Mary's" -> st, marys."""
    text = unicodedata.normalize("NFKD", html.unescape(text or "").replace("’", "'").replace("'", ""))
    return re.findall(r"[a-z0-9]+", "".join(c for c in text if not unicodedata.combining(c)).lower())


def church_words(church: str) -> list[str]:
    """The words of a church's name that tell it from another: "St Mary's Church, Stewartstown" -> marys, stewartstown."""
    return [w for w in _words(church) if len(w) > 2 and w not in _NOT_A_NAME]


_A_CLOCK = re.compile(r"(?<![\d.:])(?:[01]?\d|2[0-4])(?:\s*[.:]\s*[0-5]\d)?\s*(?:[ap]\.?\s?m\b|noon\b)\.?"
                      r"|(?<![\d.:])(?:[01]?\d|2[0-3])\s*[.:]\s*[0-5]\d(?!\d)|\bmid-?night\b|\bnoon\b", re.I)
_A_CHURCH = re.compile(  # a church as a newsletter heads its column with it: "St Colman's Church", "Church of the Assumption"
    r"\b(?:Sts?|SS?|Ss|Saints?)\.?\s+[A-Z][\w’']+[^\n.;,]{0,40}?\b(?:Church|Chapel|Oratory|Cathedral)\b"
    r"|\bChurch of (?:the |Our |St\.? )?[A-Z][\w’']+(?:\s+[A-Z][\w’']+){0,3}"
    r"|\b(?:Our Lady|Sacred Heart|Holy \w+|Immaculate \w+|Christ the King|Star of the Sea)[^\n.;,]{0,25}\b(?:Church|Chapel|Oratory)\b")


def church_named(church: str, text: str) -> bool:
    """True when the church is printed in this text: its whole name, or every telling word of it, as whole words close together
    ("St Mary's, Stewartstown" for a printed "St Mary's Church, Stewartstown").  "St Ann" is not in "1st Anniversary", and
    "St Joseph's, Ballinakill" is not in "St Joseph's Looscaun 6pm, St Mary's Ballinakill 8pm"."""
    printed, name = _words(text), "".join(_words(church))
    if not name:
        return False
    joined = "".join(printed)
    ends, n = set(), 0
    starts = {0}
    for w in printed:
        n += len(w)
        ends.add(n)
        starts.add(n)
    at = joined.find(name)
    while at >= 0:
        if at in starts and at + len(name) in ends:
            return True
        at = joined.find(name, at + 1)
    words = church_words(church)
    if not words:
        return False

    def same(a: str, b: str) -> bool:  # "Broomfield's Christmas Mass" names Broomfield
        return a == b or a + "s" == b or b + "s" == a

    span = len(_words(church)) + 5
    for part in _A_CLOCK.split(html.unescape(text or "")):  # words on two sides of a clock time are about two Masses
        printed = _words(part)
        first = [i for i, w in enumerate(printed) if same(w, words[0])]
        if any(all(any(same(w, x) for x in printed[max(0, i - span):i + span + 1]) for w in words) for i in first):
            return True
    return False


@functools.lru_cache(maxsize=16)
def _folded(text: str) -> tuple[str, tuple[int, ...]]:
    """fold(text), and where in the text each letter of it stands."""
    letters, at = [], []
    for i, char in enumerate(text):
        for c in unicodedata.normalize("NFKD", char).lower():
            if "a" <= c <= "z" or "0" <= c <= "9":
                letters.append(c)
                at.append(i)
    return "".join(letters), tuple(at)


def _under_heading(church: str, heading: str, text: str, folded_at: int, others=(), quote: str = "") -> bool:
    """True when the church's own printed heading is the last church named above this quote (folded_at), not far above it.
    The heading may give the place and the line itself the church: ANTRIM, then "St Joseph's 6pm"."""
    folded, at = _folded(text)
    head = fold(heading)
    if not head or not church_named(church, heading) and not church_named(church, f"{heading} {quote}"):
        return False
    start = folded.rfind(head, max(0, folded_at - HEADING_REACH), folded_at)
    if start < 0:
        return False
    between = text[at[start + len(head) - 1] + 1: at[folded_at]]
    if any(church_named(o, between) for o in others if o.strip() and not church_named(o, heading) and not church_named(church, o)):
        return False
    # another church's heading ends the column too, though none of its Masses was taken
    mine = set(church_words(f"{church} {heading}"))
    return not any((theirs := set(church_words(m.group(0)))) and not theirs & mine for m in _A_CHURCH.finditer(between))


def _time_in(time: str, window: str) -> bool:
    """`window` is raw text (lowercased, whitespace collapsed)."""
    t = time.lower().strip()
    if t in ("noon", "midnight") or re.fullmatch(r"(?:12\s*)?(?:noon|midnight)", t):
        return bool(re.search(t.split()[-1], window))
    m = re.match(r"(\d{1,2})(?:\s*[.:]?\s*(\d{2}))?", t)
    if not m:
        return fold(time) in fold(window)
    h, mi = int(m.group(1)), m.group(2)
    if mi and mi != "00":
        pat = rf"(?<![\d.:])0?{h}\s*[.:]?\s*{mi}(?!\d)"
    else:
        pat = rf"(?<![\d.:])0?{h}(?:\s*[.:]\s*00)?(?![\d]|\s*[.:]\s*[1-9]\d?)"
    return bool(re.search(pat, window))


MIN_ISSUE = date(2026, 11, 22)


def issue_text(site: Path, folder: str, key: str, issue: str) -> str | None:
    p = site / "parishes" / folder / f"{key}-issue-{issue}-ocr.txt"
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None


def newsletter_text(site: Path, folder: str, key: str) -> str | None:
    for name in (f"{key}-ocr.html", f"{key}.html"):
        p = site / "parishes" / folder / name
        if p.is_file():
            raw = p.read_text(encoding="utf-8", errors="replace")
            text = " ".join(es._paragraphs(raw, fix=False)) if name.endswith("-ocr.html") else raw
            text = re.sub(r"<[^>]+>", " ", text)
            return html.unescape(text)
    return None


_WD = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
_WD_DATE = re.compile(
    r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+(?:the\s+)?(2[3-7])(?:st|nd|rd|th)?\b"
    r"(?!\s*[:.]\s*\d|\s*[ap]\.?\s?m\b|\s*(?:of\s+)?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov))", re.I)


def weekday_problems(own: str, around: str = "", day_of_month: int | None = None) -> list[str]:
    """Weekday+day pairs for 23-27 December that do not match 2026 (Thu 24, Fri 25, Sat 26).

    Every pair in the item's own quote counts; a pair in the surrounding text counts only when it is for
    the same day of the month as the item (so a wrong 'Friday 26th' does not taint the 24th's Masses)."""
    out = []
    for text, only in ((own, None), (around, day_of_month)):
        for m in _WD_DATE.finditer(text):
            d = int(m.group(2))
            if only is not None and d != only:
                continue
            if _WD[m.group(1).lower()[:3]] != date(2026, 12, d).weekday():
                out.append(m.group(0).strip())
    return out


def _raw_context(text: str, src: str) -> str:
    """The quote's raw text plus ~400 chars either side (falls back to the quote alone)."""
    flat = re.sub(r"\s+", " ", text)
    words = [w for w in re.split(r"\s+", src.strip()) if w]
    if words:
        m = re.search(r"\s+".join(re.escape(w) for w in words), flat, re.I)
        if m:
            return flat[max(0, m.start() - WINDOW): m.end() + WINDOW]
    return src


def _pdf_pages(site: Path, folder: str, key: str, issue: str = ""):
    """(page_count, fitz_doc) or (None, None) when the PDF is missing/unreadable."""
    p = site / "parishes" / folder / (f"{key}-issue-{issue}.pdf" if issue else f"{key}.pdf")
    if not p.is_file():
        return None, None
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(p)
        return doc.page_count, doc
    except Exception:  # noqa: BLE001
        return None, None


def _check_pdf_item(svc: dict, where: str, pdf, errs: list[str], warns: list[str]) -> None:
    n, doc = pdf
    pg, q = svc.get("pdf_page"), svc.get("pdf_quote")
    if not isinstance(pg, int) or isinstance(pg, bool) or pg < 1:
        errs.append(f"{where}: pdf_verified needs pdf_page (1-based integer)")
        return
    if not isinstance(q, str) or not q.strip():
        errs.append(f"{where}: pdf_verified needs a non-empty pdf_quote")
        return
    if n is None:
        errs.append(f"{where}: pdf_verified but the parish PDF is missing/unreadable")
        return
    if pg > n:
        errs.append(f"{where}: pdf_page {pg} beyond the PDF's {n} pages")
        return
    if not _time_in(svc["time"], q.lower()) and re.sub(r"\D", "", svc["time"]) not in re.sub(r"\D", "", q):
        errs.append(f"{where}: time {svc['time']!r} not in pdf_quote")
    if svc["church"].strip() and not church_named(svc["church"], q):
        errs.append(f"{where}: church {svc['church']!r} not in pdf_quote")
    try:
        ptxt = fold(doc[pg - 1].get_text())
    except Exception:  # noqa: BLE001
        ptxt = ""
    if len(ptxt) < 40:
        warns.append(f"{where}: PDF page {pg} has no text layer (image-only); pdf_quote not machine-checked")
    elif not all(fold(part) in ptxt for part in q.split("…")):
        warns.append(f"{where}: pdf_quote not found in PDF page {pg} text (soft check)")


def _check_service(svc, where: str, conf: bool, text: str, errs: list[str], seen: set,
                   pdf=(None, None), warns: list[str] | None = None, others=()) -> None:
    warns = [] if warns is None else warns
    if not isinstance(svc, dict):
        errs.append(f"{where}: not an object")
        return
    pdfv = svc.get("pdf_verified") is True
    for f in ("day", "date", "time", "time_24", "church", "kind", "source"):
        if not isinstance(svc.get(f), str):
            errs.append(f"{where}: missing/non-string '{f}'")
            return
    if svc.get("note") is not None and not isinstance(svc["note"], str):
        errs.append(f"{where}: 'note' must be a string")
    if svc["day"] not in DAY_VALUES:
        errs.append(f"{where}: bad day {svc['day']!r}")
    if not _ISO.fullmatch(svc["date"]):
        errs.append(f"{where}: bad date {svc['date']!r}")
    elif svc["day"] in DAYS and svc["date"] != DAYS[svc["day"]]:
        errs.append(f"{where}: day {svc['day']!r} does not match date {svc['date']}")
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", svc["time_24"]):
        errs.append(f"{where}: bad time_24 {svc['time_24']!r}")
    if not re.search(r"\d|noon|midday|midnight", svc["time"], re.I):
        errs.append(f"{where}: time {svc['time']!r} has no digits")
    if svc["kind"] not in (CONF_KINDS if conf else KINDS):
        errs.append(f"{where}: bad kind {svc['kind']!r}")
    src = svc["source"]
    focus = svc.get("source_focus")
    if focus is not None and (not isinstance(focus, str) or not focus.strip() or
                              not es._matching_span(src, focus) or pdfv):
        errs.append(f"{where}: source_focus must be a single excerpt inside its OCR source")
    own = " ".join([src, svc.get("pdf_quote") or ""])
    around = _raw_context(text, src) if text and src.strip() else ""
    try:
        dom = date.fromisoformat(svc["date"]).day
    except ValueError:
        dom = None
    if wrong := weekday_problems(own, around, dom):
        errs.append(f"{where}: weekday does not match 2026 ({', '.join(sorted(set(wrong)))}) - possibly last year's "
                    "schedule; move this item to 'held' unless the parish confirms")
    ident = (svc["date"], svc["time_24"], fold(svc["church"]), svc["kind"], conf)
    if ident in seen:
        errs.append(f"{where}: duplicate of an identical service")
    seen.add(ident)
    if pdfv:
        _check_pdf_item(svc, where, pdf, errs, warns)
        if not src.strip():
            return
    elif not src.strip():
        errs.append(f"{where}: empty source")
        return
    if len(src) > 300:
        errs.append(f"{where}: source longer than 300 chars")
    if text is None:
        return
    fsrc, (ftext, letters) = fold(src), _folded(text)
    at = ftext.find(fsrc) if fsrc else -1
    if at < 0 and pdfv:
        warns.append(f"{where}: source quote not found in OCR text (pdf_quote used instead)")
        return
    if at < 0:
        errs.append(f"{where}: source quote not found in the newsletter text: {src[:80]!r}")
        return
    if pdfv:
        return
    if not _time_in(svc["time"], src.lower()):
        # search around the quote, in compact space then raw text
        start, end = max(0, at - WINDOW), at + len(fsrc) + WINDOW
        near = ftext[start:end]
        digits = re.sub(r"\D", "", svc["time"])
        if not (fold(svc["time"]) in near or (digits and digits in re.sub(r"[^0-9]", "", near))):
            errs.append(f"{where}: time {svc['time']!r} not in or near the source quote")
    if svc["church"].strip():
        start, end = max(0, at - WINDOW), min(len(ftext), at + len(fsrc) + WINDOW)
        near = text[letters[start]: letters[end - 1] + 1]
        # A heading further up the column may name the church; then that printed line is quoted as well.
        if not church_named(svc["church"], near) and not _under_heading(svc["church"], svc.get("church_source") or "", text, at, others, src):
            errs.append(f"{where}: church {svc['church']!r} not in or near the source quote")


def retained_evidence_errors(p: dict, site: Path, folder: str, key: str, where: str) -> list[str]:
    """A parish flagged keep_until_newer must name its issue and committed copies, with matching SHA-256s.

    The copies are docs/parishes/<folder>/<key>-issue-<YYYY-MM-DD>.pdf and ...-ocr.txt (dated names, so a later
    harvest of the parish's current PDF or text cannot replace them)."""
    errs: list[str] = []
    ev = p.get("evidence")
    issue = p.get("newsletter_date")
    if not isinstance(ev, dict):
        return [f"{where}: keep_until_newer needs an 'evidence' object"]
    if ev.get("issue") != issue or not (isinstance(issue, str) and _ISO.fullmatch(issue)):
        errs.append(f"{where}: evidence.issue must equal newsletter_date ({issue!r})")
        return errs
    if not (isinstance(ev.get("origin"), str) and ev["origin"].strip()):
        errs.append(f"{where}: evidence.origin (where the issue came from) is required")
    for field, name in (("source_pdf", f"{key}-issue-{issue}.pdf"), ("source_text", f"{key}-issue-{issue}-ocr.txt")):
        want = ev.get(field + "_sha256")
        if ev.get(field) != f"parishes/{folder}/{name}":
            errs.append(f"{where}: evidence.{field} must be 'parishes/{folder}/{name}'")
            continue
        f = site / "parishes" / folder / name
        if not f.is_file():
            errs.append(f"{where}: evidence file {name} is missing from the site")
        elif not (isinstance(want, str) and re.fullmatch(r"[a-f0-9]{64}", want)):
            errs.append(f"{where}: evidence.{field}_sha256 must be a SHA-256")
        elif hashlib.sha256(f.read_bytes()).hexdigest() != want:
            errs.append(f"{where}: evidence file {name} does not match its SHA-256")
    return errs


def the_paper_that_was_read(key: str, row: dict, listed: Path = ROOT / "parishes" / "also_for_later_sundays.json") -> bool:
    """True when the paper that is up was kept from the Sunday before, by exact file (harvester/keep_this_week.py).

    Its text is read again for the new week, and one letter read differently is no reason to doubt a Mass that was read in the
    very same file: Borris's "Saturday 26th December" came back as "Saturday 26'4", and the whole site would not have gone live
    on Sunday 27/12/2026 (played through on 23/12/2026).
    """
    try:
        note = json.loads(listed.read_text(encoding="utf-8")).get(str(row.get("last_pdf_week") or "")) or {}
    except (OSError, ValueError):
        return False
    return bool(row.get("last_pdf_sha256")) and (note.get(key) or {}).get("sha256") == row["last_pdf_sha256"]


def check_file(path: Path, site: Path, today: date, status_keys: set[str] | None = None, *, public_status: dict | None = None) -> tuple[list[str], dict]:
    errs: list[str] = []
    warns: list[str] = []
    stats = {"parishes": 0, "services": 0, "confessions": 0, "held": 0, "warnings": warns}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"{path.name}: cannot read JSON: {exc}"], stats
    folder = path.stem
    if not isinstance(data, dict) or not isinstance(data.get("parishes"), dict):
        return [f"{path.name}: needs an object with a 'parishes' object"], stats
    if data.get("diocese") != folder:
        errs.append(f"{path.name}: 'diocese' must be {folder!r}, got {data.get('diocese')!r}")
    if not isinstance(data.get("edition"), str) or not _ISO.fullmatch(data["edition"]):
        errs.append(f"{path.name}: 'edition' must be YYYY-MM-DD")
    cutoff = es.recent_cutoff(today)
    for key, p in data["parishes"].items():
        w = f"{folder}/{key}"
        stats["parishes"] += 1
        if not isinstance(p, dict):
            errs.append(f"{w}: not an object")
            continue
        if p.get("native_source_url"):
            # Only the same exact staged main-page evidence gate used by the
            # production renderer can select this source-only reviewed issue.
            row = (public_status or {}).get(key, {})
            native_page = site / "parishes" / folder / f"{key}.html"
            if ((public_status is None or es._status_diocese_folder(row) == folder)
                    and es._native_christmas_source(native_page, folder, key, p, today, es.christmas_year(today))):
                stats["services"] += len(p["services"])
                stats["confessions"] += len(p["confessions"])
            else:
                warns.append(f"{w}: native Christmas evidence incomplete or not current; withheld")
            continue
        carried = False
        retained = p.get("keep_until_newer") is True
        if retained:
            if public_status is not None:
                row = public_status.get(key)
                if (not row or es._status_diocese_folder(row) != folder
                        or not (site / "parishes" / folder / f"{key}.html").is_file()):
                    continue  # es._add_kept_times would not select it either: nothing is published, nothing to check
            # Kept until a newer newsletter has times: shown whatever the current file is (withheld, older,
            # wrong), so it is checked against its own committed issue, never the current page.
            errs += retained_evidence_errors(p, site, folder, key, w)
            kept = es.kept_times_entry(p, today, es.christmas_year(today))
            if kept is None:
                errs.append(f"{w}: keep_until_newer entry is not keepable (needs this Christmas year, an issue "
                            f"from {MIN_ISSUE} to today, matching evidence, and not none-printed)")
                continue
            p, carried = kept, True
        elif public_status is not None:
            row = public_status.get(key, {})
            if (row.get("outcome") != "ok" or p.get("status") == "none-printed"
                    or ((row_folder := es._status_diocese_folder(row)) and row_folder != folder)
                    or not (site / "parishes" / folder / f"{key}-ocr.html").is_file()):
                continue  # not selected by the production Christmas renderer
            page = site / "parishes" / folder / f"{key}-ocr.html"
            if es.bulletin_withheld(page.read_text(encoding="utf-8", errors="replace")):
                warns.append(f"{w}: no bulletin on the reader, Christmas entries withheld")
                continue
            if es._curated_issue_problem(p, row, today, es.christmas_year(today)):
                # An earlier checked issue carried over beside a newer newsletter: the renderer shows it
                # labelled with its issue, so check it against THAT issue's text, not the new one.
                p = es._curated_carryover(p, row, today, es.christmas_year(today))
                if p is None:
                    continue
                carried = True
        found: list[str] = []  # what the text, as it reads now, does not bear out
        text = newsletter_text(site, folder, key)
        if text is None:
            errs.append(f"{w}: no published newsletter text (docs/parishes/{folder}/{key}-ocr.html) - unknown parish key?")
        nd = p.get("newsletter_date")
        if nd is None and p.get("status") == "none-printed":
            pass  # no newsletter date needed when nothing is printed
        elif not isinstance(nd, str) or not _ISO.fullmatch(nd):
            errs.append(f"{w}: newsletter_date must be YYYY-MM-DD")
        else:
            try:
                d = date.fromisoformat(nd)
                if carried:
                    pass  # checked against its own issue below (CARRYOVER_MIN_ISSUE applies)
                elif d < cutoff:
                    errs.append(f"{w}: newsletter_date {nd} is older than the last 2 Sundays (cutoff {cutoff})")
                elif d > today:
                    errs.append(f"{w}: newsletter_date {nd} is in the future")
            except ValueError:
                errs.append(f"{w}: invalid newsletter_date {nd!r}")
        st = p.get("status")
        if st not in STATUSES:
            errs.append(f"{w}: status must be one of {sorted(STATUSES)}")
        services, confs, held = (p.get(k) or [] for k in ("services", "confessions", "held"))
        for name, v in (("services", services), ("confessions", confs), ("held", held)):
            if not isinstance(v, list):
                errs.append(f"{w}: '{name}' must be a list")
                services = confs = held = []
        if st == "none-printed" and (services or confs):
            errs.append(f"{w}: status none-printed but services/confessions listed")
        if st == "complete" and not services:
            errs.append(f"{w}: status complete but no services")
        seen: set = set()
        cache: dict = {}

        def ctx_for(svc, where):
            issue = (svc.get("from_issue") if isinstance(svc, dict) else None) or p.get("from_issue") or ""
            if issue in cache:
                return cache[issue]
            itext, ipdf = text, None
            if issue:
                if not (isinstance(issue, str) and _ISO.fullmatch(issue)):
                    errs.append(f"{where}: bad from_issue {issue!r}")
                    cache[issue] = (None, (None, None))
                    return cache[issue]
                if date.fromisoformat(issue) < MIN_ISSUE:
                    errs.append(f"{where}: from_issue {issue} is older than {MIN_ISSUE}")
                itext = issue_text(site, folder, key, issue)
                ipdf = _pdf_pages(site, folder, key, issue)
                if itext is None and ipdf[0] is None and carried and not retained:
                    warns.append(f"{where}: carried-over issue {issue} has no saved text or PDF on the site; "
                                 "it was checked when it was current, not re-checked now")
                elif itext is None and ipdf[0] is None:
                    errs.append(f"{where}: from_issue {issue} but neither {key}-issue-{issue}-ocr.txt nor the -issue PDF exists")
            elif any(isinstance(x, dict) and x.get("pdf_verified") for x in services + confs):
                ipdf = _pdf_pages(site, folder, key)
            cache[issue] = (itext, ipdf or (None, None))
            return cache[issue]

        focused = any(isinstance(item, dict) and item.get("source_focus") for item in services + confs)
        embedded = []
        if public_status is not None and focused:
            main_page = site / "parishes" / folder / f"{key}.html"
            if main_page.is_file():
                embedded = es._source_records(main_page, main_page.read_text(encoding="utf-8"),
                                              embedded=True, write=False)
        churches = {x["church"] for x in services + confs if isinstance(x, dict) and isinstance(x.get("church"), str)}
        for lst, name, conf in ((services, "services", False), (confs, "confessions", True)):
            for i, svc in enumerate(lst):
                w2 = f"{w} {name}[{i}]"
                t_i, pdf_i = ctx_for(svc, w2)
                if isinstance(svc, dict) and (svc.get("from_issue") or p.get("from_issue")) and t_i is None:
                    # issue has only a PDF: quotes must be verified against it
                    if not svc.get("pdf_verified") and not carried:
                        errs.append(f"{w2}: from_issue item without an issue OCR text needs pdf_verified/pdf_page/pdf_quote")
                if carried and not retained and t_i is None and pdf_i[0] is None:
                    continue  # nothing saved for that older issue (warned above); validated when it was current
                _check_service(svc, w2, conf, t_i, found, seen, pdf_i, warns, churches)
                if public_status is not None and isinstance(svc, dict):
                    focus, quote = svc.get("source_focus"), svc.get("source")
                    if isinstance(focus, str) and isinstance(quote, str) and focus:
                        # Older citations open a separate issue. The current
                        # reader can neither prove nor disprove their focus.
                        records, location = embedded, "main parish viewer"
                        if svc.get("from_issue") or p.get("from_issue"):
                            records = [(str(n), line) for n, line in enumerate((t_i or "").splitlines())]
                            location = "archived newsletter"
                        if not es._contextual_source_focus(records, quote, focus):
                            found.append(f"{w2}: no unique reviewed source line in the {location}")
        if public_status is not None and not carried and the_paper_that_was_read(key, public_status.get(key) or {}):
            warns += [f"{line} (the very paper that was read for it; only its text was read again)" for line in found]
        else:
            errs += found
        # a back-dated item must not conflict with a current-issue item for the same church/day
        cur_items = [x for x in services if isinstance(x, dict) and not (x.get("from_issue") or p.get("from_issue"))]
        for i, x in enumerate(services):
            if not (isinstance(x, dict) and (x.get("from_issue") or p.get("from_issue"))):
                continue
            for c in cur_items:
                same_church = not (fold(c.get("church", "")) and fold(x.get("church", ""))) or fold(c["church"]) == fold(x["church"])
                if c.get("day") == x.get("day") and same_church and c.get("time_24") != x.get("time_24"):
                    errs.append(f"{w} services[{i}]: back-dated item ({x.get('time')}) conflicts with current-issue "
                                f"{c.get('day')} {c.get('time')} for the same church; the current issue wins")
                    break
        for i, h in enumerate(held if public_status is None else []):
            if not (isinstance(h, dict) and isinstance(h.get("reason"), str) and isinstance(h.get("source"), str)):
                errs.append(f"{w} held[{i}]: needs string 'reason' and 'source'")
            elif text is not None and h["source"].strip() and fold(h["source"]) not in fold(text):
                errs.append(f"{w} held[{i}]: source quote not found in the newsletter text")
        stats["services"] += len(services)
        stats["confessions"] += len(confs)
        stats["held"] += len(held)
    return errs, stats


def check_all(curated: Path, site: Path, today: date, only: list[str] | None = None, *, public_status: dict | None = None) -> tuple[dict[str, list[str]], dict[str, dict]]:
    errors: dict[str, list[str]] = {}
    stats: dict[str, dict] = {}
    for f in sorted(Path(curated).glob("*.json")):
        if only and f.stem not in only:
            continue
        errors[f.stem], stats[f.stem] = check_file(f, site, today, public_status=public_status)
    return errors, stats


def report(errors: dict[str, list[str]], stats: dict[str, dict]) -> str:
    lines = ["Curated Christmas data check"]
    for folder in sorted(errors):
        s, e = stats[folder], errors[folder]
        lines.append(f"  {folder:32} parishes {s['parishes']:3} services {s['services']:3} confessions "
                     f"{s['confessions']:3} held {s['held']:3} | {'OK' if not e else f'{len(e)} ERROR(S)'}")
        lines += [f"      ERROR {m}" for m in e]
        lines += [f"      WARN  {m}" for m in s.get("warnings", [])]
    if not errors:
        lines.append("  (no curated files found)")
    n = sum(len(e) for e in errors.values())
    lines.append(f"TOTAL curated errors: {n}")
    return "\n".join(lines)


def _same_clock(printed: str, time_24: str) -> bool:
    """'6.30pm' is 18:30, '12 noon' is 12:00, 'midnight' is 00:00."""
    low = printed.lower().strip()
    if low in ("midnight", "12 midnight"):
        return time_24 in ("00:00", "24:00")
    if low in ("noon", "12 noon"):
        return time_24 == "12:00"
    m = re.fullmatch(r"(\d{1,2})(?:[.:]([0-5]\d))?\s?([ap])m", low)
    return bool(m) and time_24 == f"{int(m[1]) % 12 + (12 if m[3] == 'p' else 0):02d}:{m[2] or '00'}"


def _clock_words(minutes: int) -> str:
    hour, minute = divmod(minutes % 1440, 60)
    if (hour, minute) in ((0, 0), (12, 0)):
        return "midnight" if hour == 0 else "12 noon"
    return f"{(hour - 1) % 12 + 1}{f'.{minute:02d}' if minute else ''}{'am' if hour < 12 else 'pm'}"


def check_lists(table: Path, today: date, parishes: dict, *, staged: bool = False) -> list[str]:
    """The lists the dioceses publish and the parishes' own websites (parishes/christmas_lists_YEAR.json).

    Every Mass must stand in the words it was read from: its time, and its church when one is named.  A Christmas Day Mass
    at night, a day that is not Christmas and a parish we do not know are refused.  ``staged``: the site being built may have lost or
    moved a parish since; its row is then not shown (enrich_site.add_lists leaves it out too) and only a warning is given."""
    errs: list[str] = []
    try:
        data = json.loads(table.read_text(encoding="utf-8"))
        lists, rows, year = data["lists"], data["parishes"], data["year"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [f"{table.name}: cannot be read ({exc})"]
    for key, src in lists.items():
        if not (str(src.get("url", "")).startswith("https://") and str(src.get("name", "")).strip()):
            errs.append(f"lists/{key}: needs a name and an https address")
        try:
            if not date(year, 11, 15) <= date.fromisoformat(src["dated"]) <= today:
                errs.append(f"lists/{key}: dated {src['dated']} is not in this Christmas")
        except (KeyError, TypeError, ValueError):
            errs.append(f"lists/{key}: needs the date it was printed or read")
    for place, row in rows.items():
        folder, _, key = place.partition("/")
        if row.get("from") not in lists:
            errs.append(f"{place}: from an unknown list")
        known = parishes.get(key)
        if not row.get("name") if known is None else es._status_diocese_folder(known) != folder:
            if staged:
                print(f"      WARN  {place}: not a parish on this site, its Masses are left out")
                continue
            errs.append(f"{place}: not a parish we know, and no name given")
        printed = re.sub(r"\s+", " ", row.get("printed") or "")
        if not row.get("services"):
            errs.append(f"{place}: no Masses")
        seen = set()
        for part, kinds in (("services", KINDS), ("confessions", CONF_KINDS)):
            for n, s in enumerate(row.get(part) or []):
                where = f"{place} {part}[{n}]"
                same = (part, s.get("date"), s.get("time_24"), s.get("church"), s.get("kind"))
                if same in seen:
                    errs.append(f"{where}: given twice")
                seen.add(same)
                if s.get("kind") not in kinds:
                    errs.append(f"{where}: kind {s.get('kind')!r}")
                if not (f"{year}-12-22" <= str(s.get("date")) <= f"{year + 1}-01-10"):
                    errs.append(f"{where}: {s.get('date')} is not in the Christmas season")
                if not _same_clock(str(s.get("time")), str(s.get("time_24"))):
                    errs.append(f"{where}: {s.get('time')} is not {s.get('time_24')}")
                elif s.get("camera"):  # the camera's own time is what is printed; the Mass begins with it or up to a quarter of an hour later
                    begins, on = (int(x[:2]) * 60 + int(x[3:]) for x in (str(s["time_24"]), str(s["camera"])))
                    if not 0 <= (begins - on) % 1440 <= 60 or (begins - on) % 1440 > 15 and not _time_in(str(s["time"]), printed.lower()):
                        errs.append(f"{where}: {s['time']} is too long after the camera comes on at {s['camera']}")
                    if not _time_in(_clock_words(on), printed.lower()):
                        errs.append(f"{where}: the camera's {_clock_words(on)} is not in the printed words")
                elif not _time_in(str(s["time"]), printed.lower()):
                    errs.append(f"{where}: {s['time']} is not in the printed words")
                elif part == "services" and s["date"] == f"{year}-12-25" and not "00:00" < s["time_24"] < "20:00":
                    errs.append(f"{where}: a Christmas Day Mass at {s['time']} is a misprint")
                if s.get("url") and not str(s["url"]).startswith("https://"):
                    errs.append(f"{where}: needs an https address")
                if s.get("church") and not church_named(s["church"], re.sub(r"\([^)]*Mass[^)]*\)", " ", printed)) and not all(
                        any(w == x or w + "s" == x or w == x + "s" for x in _words(printed)) for w in church_words(s["church"])):
                    errs.append(f"{where}: {s['church']!r} is not in the printed words")
    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dioceses", nargs="*", help="diocese folder names (default: all curated files)")
    ap.add_argument("--dir", default=str(ROOT / "parishes" / "christmas_2026"))
    ap.add_argument("--site", default=str(ROOT / "docs"))
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--public-status", type=Path, help="Verify only the reviewed rows eligible for the staged site")
    a = ap.parse_args(argv)
    today = date.fromisoformat(a.today)
    if a.public_status and not es.season_is_on(today):
        return 0
    public_status = None
    if a.public_status:
        public_status = json.loads(a.public_status.read_text(encoding="utf-8"))["parishes"]
        if not isinstance(public_status, dict) or not public_status:
            raise ValueError("Staged public parish status is not a nonempty object")
    errors, stats = check_all(Path(a.dir), Path(a.site), today, a.dioceses or None, public_status=public_status)
    print(report(errors, stats))
    table = Path(a.dir).parent / f"christmas_lists_{es.christmas_year(today)}.json"
    wrong = []
    if table.is_file() and not a.dioceses:
        known = public_status or json.loads((ROOT / "parishes" / "parish_status.json").read_text(encoding="utf-8"))["parishes"]
        wrong = check_lists(table, today, known, staged=public_status is not None)
        print("\n".join(f"      ERROR {e}" for e in wrong) + ("\n" if wrong else "") + f"TOTAL errors in the dioceses' lists: {len(wrong)}")
    return 1 if any(errors.values()) or wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
