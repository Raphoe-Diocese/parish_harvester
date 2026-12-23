"""Christmas and New Year services read in full out of the newsletters, and turned into the checked data files.

Why: until 22/12/2026 rules written as patterns picked the Mass times out of the text. 185 of 505 newsletters printed
Christmas Masses the site did not show ("Thursday 24th / 7pm / Christmas Eve" on three lines beat them). Now a reader
(a person or an AI helper) goes through every newsletter and writes one short line per service, naming the printed
line it came from. This script does the rest by machine, so nothing reaches the site that is not printed.

  python -m scripts.season_services cut  OUT_DIR              numbered text of this week's newsletters, in piles
  python -m scripts.season_services look OUT_DIR KEY…         the same for a second look, with the paper's columns kept
  python -m scripts.season_services take READ_DIR [READ_DIR…] readers' lists -> parishes/christmas_2026/*.json
                                                              (a parish in a later folder replaces the earlier reading)
  python -m scripts.season_services keep COMMIT KEY DATE READ_DIR
                                                              an earlier newsletter of this December that the site no longer
                                                              holds: a dated copy out of the site's own history, and its services,
                                                              which stay until a newer newsletter of the parish gives its own
  python -m scripts.season_services receipt                   strict check against this week's newsletters, then their
                                                              fingerprints for tests/fixtures/christmas_review_receipts.json

A reader's line is  code|HH:MM|church|kind|line|note  under a heading  == parish key
In a second look a line is quoted as page:line. A church printed on another line adds its own: 1:45@1:30, or 45@30
A timetable that is a picture inside the PDF is read by eye: eye:page as the line, and the printed words after the note.
Codes: E 24 Dec, C 25 Dec, S 26 Dec, H 27 Dec, N 31 Dec, Y 1 Jan, V 5 Jan evening, P 6 Jan, W 23 Dec, K22 K23 K24 confessions.
A line marked UNSURE is never published.
"""
from __future__ import annotations

import html
import collections
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts import check_christmas_curated as check  # noqa: E402
from scripts import enrich_site as es  # noqa: E402

YEAR = 2026
DAYS = {"E": (date(YEAR, 12, 24), "Christmas Eve"), "C": (date(YEAR, 12, 25), "Christmas Day"),
        "S": (date(YEAR, 12, 26), "St Stephen's Day"), "H": (date(YEAR, 12, 27), "other"),
        "N": (date(YEAR, 12, 31), "other"), "Y": (date(YEAR + 1, 1, 1), "other"),
        "V": (date(YEAR + 1, 1, 5), "other"), "P": (date(YEAR + 1, 1, 6), "other"), "W": (date(YEAR, 12, 23), "other")}
KINDS = {"mass": "Mass", "vigil mass": "Vigil Mass", "vigil": "Vigil Mass", "family mass": "Family Mass", "children's mass": "Children's Mass",
         "midnight mass": "Midnight Mass", "carol service": "Carol service", "service": "Service"}
_SEASON = re.compile(
    r"christmas|nollaig|nollag|\bxmas\b|\beve\b|midnight|\bcarol|st\.?\s*stephen|stiof|new\s+year|bliain|epiphany|eipeaf|holy\s+family"
    r"|\b2[4-7](?:st|nd|rd|th|ú)?\b(?![:.]\d)(?!\s*(?:am|pm))|\b31(?:st|ú)?\b|\b0?[156](?:st|th|ú)?\s*(?:of\s+)?(?:jan|ean)|jan(?:uary)?\.?\s*0?[156]\b"
    r"|\bthu(?:rs?)?(?:day)?s?\b|\bfri(?:day)?\b|d[ée]ardaoin|d[ée]\s*h?aoine", re.I)
_STRONG = re.compile(r"christmas|nollaig|nollag|new year|midnight|epiphany", re.I)
_CONF = re.compile(r"confession|reconcil|penitential|faoist", re.I)
_CONF_DAY = re.compile(r"\b2[234](?:nd|rd|th)?\b|\btue|\bwed|\bthu|christmas eve", re.I)
_CLOCK = re.compile(r"\b(?:1[0-2]|0?[1-9])(?:\s*[.:]\s*[0-5]\d)?\s*(?:[ap]\s*\.?\s*m\b|i\.?n\b|r\.?n\b|o'?clock|noon)|\bmidnight\b|\bnoon\b"
                    r"|\b(?:1[0-2]|0?[1-9])[.:][0-5]\d\b", re.I)


def newsletter_lines(page: Path) -> list[str]:
    """Every printed line of a parish text page, in order. The line numbers readers quote are positions in this list."""
    raw = re.sub(r"(?s)<(script|style|head).*?</\1>", "", page.read_text(encoding="utf-8", errors="ignore"))
    start = raw.find("ocr-parish-masthead")
    raw = raw[start:] if start > 0 else raw
    raw = re.sub(r"</(p|div|h\d|li|tr|header|section)>|<br\s*/?>", "\n", raw)
    raw = re.sub(r"</t[dh]>", " | ", raw)
    lines = [re.sub(r"\s+", " ", x).strip() for x in html.unescape(re.sub(r"<[^>]+>", "", raw)).splitlines()]
    return [x for x in lines if x]


def season_part(lines: list[str]) -> str:
    """The numbered lines that could hold a service of the season, with their neighbours; '…' where lines are left out."""
    keep: set[int] = set()
    for i, line in enumerate(lines):
        strong = bool(_STRONG.search(line))
        if _SEASON.search(line) and (_CLOCK.search(line) or any(_CLOCK.search(x) for x in lines[i + 1:i + (6 if strong else 3)])):
            keep |= set(range(max(0, i - (3 if strong else 2)), min(len(lines), i + (9 if strong else 4))))
        elif _CONF.search(line) and _CLOCK.search(" ".join(lines[i:i + 3])) and _CONF_DAY.search(" ".join(lines[max(0, i - 1):i + 3])):
            keep |= set(range(max(0, i - 1), min(len(lines), i + 3)))
    out, last = [], -2
    for i in sorted(keep):
        if i != last + 1 and out:
            out.append("…")
        out.append(f"{i}: {lines[i][:260]}")
        last = i
    return "\n".join(out)


def cut(out_dir: Path, docs: Path = ROOT / "docs", pile: int = 72_000) -> int:
    parishes = json.loads((ROOT / "parishes" / "parish_status.json").read_text(encoding="utf-8"))["parishes"]
    out_dir.mkdir(parents=True, exist_ok=True)
    text, number, done = "", 1, 0
    for key, row in sorted(parishes.items(), key=lambda kv: (es._status_diocese_folder(kv[1]), kv[0])):
        page = docs / "parishes" / es._status_diocese_folder(row) / f"{key}-ocr.html"
        if row.get("outcome") != "ok" or not page.is_file():
            continue
        part = season_part(newsletter_lines(page))
        if not part:
            continue
        block = f"\n== {key} | {html.unescape(row.get('display_name') or key)} | {page.parent.name}\n{part}\n"
        if text and len(text) + len(block) > pile:
            (out_dir / f"pile-{number:02d}.txt").write_text(text, encoding="utf-8")
            text, number = "", number + 1
        text, done = text + block, done + 1
    if text:
        (out_dir / f"pile-{number:02d}.txt").write_text(text, encoding="utf-8")
    print(f"{done} newsletters in {number} piles")
    return done


def layout_lines(pdf: Path, page: int) -> list[str]:
    """One page of a typed PDF as printed, its columns side by side."""
    run = subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(pdf), "-"], capture_output=True, text=True, check=False)
    return run.stdout.splitlines()


def _page_count(pdf: Path) -> int:
    m = re.search(r"^Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=False).stdout, re.M)
    return int(m[1]) if m else 0


def _squeeze(lines: list[str]) -> list[str]:
    """Take out the wide white strips that run down every line, so the columns stay but the text is shorter."""
    width = max((len(x) for x in lines), default=0)
    blank = [all(len(x) <= i or x[i] == " " for x in lines) for i in range(width)]
    keep, run = [], 0
    for i, empty in enumerate(blank):
        run = run + 1 if empty else 0
        if run <= 4:
            keep.append(i)
    return ["".join(x[i] for i in keep if i < len(x)).rstrip() for x in lines]


def laid_out(pdf: Path, room: int = 5_000) -> str:
    """The parts of a typed newsletter about Christmas, columns kept, every line numbered page:line; '' for pictures."""
    parts = []
    for page in range(1, min(_page_count(pdf), 40) + 1):
        lines = layout_lines(pdf, page)
        spots = {}
        for i, line in enumerate(lines):
            if _STRONG.search(line) or re.search(r"\b2[45](?:st|nd|rd|th)?\b", line):
                clocks = sum(len(_CLOCK.findall(x)) for x in lines[i:i + 10])
                if clocks:
                    spots[i] = clocks * (3 if re.search(r"\b(?:eve|2[45])|christmas day|nollag", line, re.I) else 1)
        # the richest lines first, until the page's share of the room is used
        keep: set[int] = set()
        for i in sorted(spots, key=lambda i: -spots[i]):
            more = keep | set(range(max(0, i - 4), min(len(lines), i + 14)))
            if keep and sum(len(lines[n].strip()) for n in more) > room:
                break
            keep = more
        rows = [i for i in sorted(keep) if lines[i].strip()]
        if rows:
            shown = [f"{page}:{i}| {text[:220]}" for i, text in zip(rows, _squeeze([lines[i] for i in rows]))]
            parts.append((max(spots.values()), page, "\n".join(shown)))
    out, used = [], 0
    for best, page, text in sorted(parts, key=lambda p: -p[0]):
        if not out or (used + len(text) <= room and best > 5):
            out.append((page, text))
            used += len(text)
    return "\n".join(text for _, text in sorted(out))


def look(out_dir: Path, keys: list[str], docs: Path = ROOT / "docs", pile: int = 60_000) -> list[str]:
    """Write the second-look piles; returns the parishes whose paper is a picture and must be looked at as one."""
    parishes = json.loads((ROOT / "parishes" / "parish_status.json").read_text(encoding="utf-8"))["parishes"]
    out_dir.mkdir(parents=True, exist_ok=True)
    text, number, pictures = "", 1, []
    for key in keys:
        folder = es._status_diocese_folder(parishes[key])
        part = laid_out(docs / "parishes" / folder / f"{key}.pdf")
        if not part:
            pictures.append(key)
            continue
        block = f"\n== {key} | {html.unescape(parishes[key].get('display_name') or key)} | {folder}\n{part}\n"
        if text and len(text) + len(block) > pile:
            (out_dir / f"look-{number:02d}.txt").write_text(text, encoding="utf-8")
            text, number = "", number + 1
        text += block
    if text:
        (out_dir / f"look-{number:02d}.txt").write_text(text, encoding="utf-8")
    return pictures


def read_lists(folder: Path) -> dict[str, list[list[str]]]:
    out: dict[str, list[list[str]]] = {}
    for f in sorted(folder.glob("*.txt")):
        key = None
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("=="):
                key = line.strip("= ").split("|")[0].strip()
                out.setdefault(key, [])
            elif key and line.count("|") >= 4:
                parts = [x.strip() for x in line.split("|")]
                out[key].append((parts + [""] * 7)[:7])
    return out


def _printed_time(hhmm: str, text: str) -> str:
    """The clock as this line prints it ('7.00pm', '6 00pm', '18:00', 'midnight'), or '' when that time is not on the line."""
    hour, minute = int(hhmm[:2]), hhmm[3:5]
    low = text.lower()

    def first(*patterns: str) -> str:
        for pattern in patterns:
            if m := re.search(pattern, low):
                return re.sub(r"\s+", " ", m.group(0)).strip()
        return ""

    # A stray dot before the time is no part of it: "next at .7.30p.m." (Greenhills), "3-4.p.m.8.15.p.m." (Castlepollard).
    zero = r"(?:\s*[.:]\s*00|\s00)"
    if hour in (0, 24):
        return first(rf"12{zero}?\s*mid-?night|mid-?night", rf"(?<!\d)(?<!\d[.:])12{zero}?\s*a\s*\.?\s*m\b\.?") if minute == "00" else ""
    twelve = hour if hour <= 12 else hour - 12
    half = "p" if hour >= 12 else "a"
    mins = rf"\s*[.:]?\s*{minute}" if minute != "00" else rf"(?:{zero})?(?!\s*[.:]\s*\d)(?!\d)"
    noon = (rf"(?<!\d)(?<!\d[.:])12{zero}?\s*(?:noon|mid-?day)", r"\bnoon\b", r"\bmid-?day\b") if hour == 12 and minute == "00" else ()
    return first(*noon,
                 rf"(?<!\d)(?<!\d[.:])0?{twelve}{mins}\s*{half}\s*\.?\s*m\b\.?",
                 rf"(?<!\d)(?<!\d[.:])0?{twelve}{mins}(?!\d)(?!\s*(?:[ap]\s*\.?\s*m\b|(?:st|nd|rd|th)\b|mid-?night|noon))",
                 *((rf"(?<!\d)(?<!\d[.:]){hour}[.:]{minute}(?!\d)",) if hour > 12 else ()))


def _quote(lines: list[str], n: int, whole: str) -> str:
    """The printed words around line n: long enough to be found once in the newsletter, at most 300 characters."""
    for before, after in ((0, 0), (1, 0), (0, 1), (2, 0), (1, 1), (3, 0), (2, 1), (0, 2), (3, 1), (4, 0), (4, 1)):
        text = " ".join(lines[max(0, n - before):n + after + 1])
        if len(text) > 300:
            continue
        folded = check.fold(text)
        if len(folded) >= 18 and whole.count(folded) == 1:
            return text
    line = lines[n]
    if len(line) > 300:
        return ""
    return line if check.fold(line) in whole else ""


def _church_as_printed(church: str, quote: str, text: str, own_name: str) -> str:
    """The part of the reader's church name that is printed beside the time; '' for the parish's own name; else unchanged."""
    if check.fold(church) and (check.fold(church) in own_name or own_name and own_name in check.fold(church)):
        return ""  # the parish's name stands above its Masses anyway
    whole, letters = check._folded(text)
    at, size = whole.find(check.fold(quote)), len(check.fold(quote))
    near = text[letters[max(0, at - check.WINDOW)]: letters[min(len(letters), at + size + check.WINDOW) - 1] + 1] if at >= 0 and size else ""
    parts = [p.strip() for p in church.split(",") if p.strip()]
    kept = [p for p in parts if check.church_words(p) and check.church_named(p, near)]
    # "Sacred Heart Church, Omagh" with only the church beside the time: the church. Both far apart: the church as well.
    return kept[0] if kept and len(parts) > 1 else church


def _columns(line: str) -> list[str]:
    return [re.sub(r"\s+", " ", x).strip(" |") for x in re.split(r" {3,}", line) if x.strip(" |")]


def _from_text(clock: str, church: str, kind_conf: bool, item: dict, number: str, lines: list[str], text: str, own_name: str,
               others=()) -> str:
    """Fill in the item from the newsletter's text; returns the problem, '' when the newsletter bears it out."""
    m = re.fullmatch(r"(\d+)(?:@(\d+))?", number)
    n = int(m[1]) if m else -1
    at = next((i for i in (n, n + 1, n - 1) if 0 <= i < len(lines) and _printed_time(clock, lines[i])), None)
    if at is None:
        return "that time is not printed there" if 0 <= n < len(lines) else "cannot be read"
    quote = _quote(lines, at, check.fold(text))
    if not quote:
        return "no quote"
    item.update(time=_printed_time(clock, lines[at]), source=quote, church=church)
    if m and m[2] and church and int(m[2]) < len(lines) and (
            check.church_named(church, lines[int(m[2])]) or check.church_named(church, f"{lines[int(m[2])]} {quote}")):
        item["church_source"] = lines[int(m[2])][:300]
    errs: list[str] = []
    check._check_service(item, "", kind_conf, text, errs, set(), others=others)
    if errs and church and all("church" in e for e in errs):
        item["church"], errs = _church_as_printed(church, quote, text, own_name), []
        if item["church"] == church:
            return "the church is not named near that time"
        check._check_service(item, "", kind_conf, text, errs, set(), others=others)
    return errs[0].strip(": ") if errs else ""


def _from_layout(clock: str, church: str, item: dict, number: str, pdf: Path, pages: dict[int, list[str]], own_name: str) -> str:
    """The same for a second-look line, 1:45 or 1:45@1:30: the time on one printed line, the church on that line or on the heading."""
    m = re.fullmatch(r"(\d+):(\d+)(?:@(\d+):(\d+))?", number)
    if not m:
        return "cannot be read"

    def line(page: str, n: str) -> str:
        page, n = int(page), int(n)
        if page not in pages:
            pages[page] = layout_lines(pdf, page)
        return pages[page][n] if 0 <= n < len(pages[page]) else ""

    def flat(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    parts = [x for x in _columns(line(m[1], m[2])) if _printed_time(clock, x)]
    if not parts:
        return "that time is not printed there"
    quote = parts[0]
    if church:
        heading = line(m[3], m[4]) if m[3] else ""
        # the narrowest printed words that name the church: its own column, the heading, then the whole line
        tries = [*parts, *(f"{h} … {parts[0]}" for h in [*_columns(heading), flat(heading)] if h), flat(line(m[1], m[2])),
                 f"{flat(heading)} … {flat(line(m[1], m[2]))}"]
        good = next((q for q in tries if check.church_named(church, q)), "")
        if good:
            quote = good
        else:
            named = [p.strip() for p in church.split(",") if check.church_words(p) and check.church_named(p, tries[-1])]
            # as much of the name as one printed line bears out: both parts of it, else the first that is there
            told = next(((c, q) for c in dict.fromkeys([", ".join(named), *named]) if c for q in tries if check.church_named(c, q)), None)
            if told:
                church, quote = told
            elif own_name and check.fold(church) and (check.fold(church) in own_name or own_name in check.fold(church)):
                church = ""
            else:
                return "the church is not named there"
    item.update(time=_printed_time(clock, parts[0]), source="", church=church, pdf_verified=True, pdf_page=int(m[1]), pdf_quote=quote[:400])
    return ""


_DAY_WORDS = {
    (12, 24): re.compile(r"christmas eve|o[ií]che nollag|\b24\s?(?:th)?\b(?!\s*[.:]\s*\d)|\bthu(?:rs?)?(?:day)?\b", re.I),
    (12, 25): re.compile(r"christmas (?:day|morning)|l[áa] nollag|\b25\s?(?:th)?\b(?!\s*[.:]\s*\d)|\bfri(?:day)?\b", re.I),
    (12, 26): re.compile(r"st\.? stephen|st\.? stephan|\b26\s?(?:th)?\b(?!\s*[.:]\s*\d)|\bsat(?:urday)?\b", re.I),
    (12, 27): re.compile(r"holy family|\b27\s?(?:th)?\b(?!\s*[.:]\s*\d)|\bsun(?:day)?\b", re.I),
    (12, 22): re.compile(r"\b22\s?(?:nd)?\b(?!\s*[.:]\s*\d)|\btue(?:s(?:day)?)?\b", re.I),
    (12, 23): re.compile(r"\b23\s?(?:rd)?\b(?!\s*[.:]\s*\d)|\bwed(?:nesday)?\b", re.I),
}


def _wrong_day(day: date, words: str) -> str:
    """The words a reader copied off a picture name another day and not this one."""
    if (day.month, day.day) not in _DAY_WORDS:
        return ""
    named = {d for d, rx in _DAY_WORDS.items() if rx.search(words)}
    after = day + timedelta(days=1)
    if (after.month, after.day) in named and re.search(r"vigil|midnight", words, re.I):
        return ""  # the vigil of Sunday 27th is printed under that Sunday
    return "the printed words are for another day" if named and (day.month, day.day) not in named else ""


def services_of(rows: list[list[str]], lines: list[str], text: str, parish: str = "", *, pdf: Path | None = None,
                shared: bool = False) -> tuple[list[dict], list[dict], list[str]]:
    """(services, confessions, what was left out and why) for one newsletter; ``shared``: other parishes use the same paper."""
    own_name = "" if shared else check.fold(parish)
    pages: dict[int, list[str]] = {}
    churches = sorted({row[2] for row in rows if row[2] not in ("", "-")})
    services, confessions, left = [], [], []
    seen: set[tuple] = set()
    for code, clock, church, kind, number, note, words in rows:
        if clock == "none":
            continue
        shown = "|".join((code, clock, church, kind, number, note))
        doubtful, clock = clock.endswith("?"), clock.rstrip("?")
        m = re.fullmatch(r"(\d{2}):([0-5]\d)", clock)
        conf = code in ("K22", "K23", "K24")
        if doubtful or "UNSURE" in note.upper() or not m or not (conf or code in DAYS):
            left.append(f"{shown}: {'reader not sure' if m else 'cannot be read'}")
            continue
        church = "" if church in ("-", "") else church.strip(" .,:;")
        day, label = DAYS[code] if not conf else (date(YEAR, 12, int(code[1:])), "Christmas Eve" if code == "K24" else "other")
        hour = int(m[1]) % 24
        if conf:
            what = "Penitential service" if re.search(r"penit|reconcil|service", kind, re.I) else "Confession"
        else:
            what = KINDS.get(kind.lower().replace("’", "'"), "Mass" if "mass" in kind.lower() else "Service")
        item = {"day": label, "date": day.isoformat(), "time": "", "church": church, "kind": what, "source": "",
                "time_24": f"{hour:02d}:{m[2]}", "note": note if len(note) <= 60 else ""}
        if number.startswith("eye:") and number[4:].isdigit():
            item.update(time=_printed_time(clock[:5], words), pdf_verified=True, pdf_page=int(number[4:]), pdf_quote=words)
            problem = ("" if item["time"] else "that time is not in the printed words") or (
                "" if not church or check.church_named(church, words) else "the church is not in the printed words") or _wrong_day(day, words)
        elif ":" in number and pdf is not None:
            problem = _from_layout(clock[:5], church, item, number, pdf, pages, own_name)
        else:
            problem = _from_text(clock[:5], church, conf, item, number, lines, text, own_name, churches)
        if not problem and (wrong := check.weekday_problems(item.get("pdf_quote") or "")):
            problem = f"the newsletter's weekday and date do not go together ({', '.join(wrong)})"
        if not problem and shared and not item["church"]:
            problem = "several parishes share this newsletter and the church is not named"
        if problem:
            left.append(f"{shown}: {problem}")
            continue
        ident = (day, hour, m[2], check.fold(item["church"]), what)
        if ident not in seen:
            seen.add(ident)
            (confessions if conf else services).append(item)
    order = (lambda s: (s["date"], s["time_24"] if s["time_24"] != "00:00" else "24:00", s["church"].lower()))
    return sorted(services, key=order), sorted(confessions, key=order), left


def _is(item: dict, *days: str) -> bool:
    return item["day"] in days


def take(read_dirs: list[Path], docs: Path = ROOT / "docs", data_dir: Path = ROOT / "parishes" / f"christmas_{YEAR}", *, checked_by: str) -> dict:
    parishes = json.loads((ROOT / "parishes" / "parish_status.json").read_text(encoding="utf-8"))["parishes"]
    files = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in data_dir.glob("*.json")}
    left_out, done, added = {}, 0, 0
    lists: dict[str, list[list[str]]] = {}
    for folder in read_dirs:
        lists.update(read_lists(folder))
    papers = collections.Counter(p.get("last_pdf_sha256") for p in parishes.values() if p.get("outcome") == "ok")
    for key, rows in lists.items():
        row = parishes.get(key)
        folder = es._status_diocese_folder(row) if row else ""
        page = docs / "parishes" / folder / f"{key}-ocr.html"
        if not row or row.get("outcome") != "ok" or not page.is_file():
            left_out[key] = ["not one of this week's newsletters"]
            continue
        services, confessions, left = services_of(
            rows, newsletter_lines(page), check.newsletter_text(docs, folder, key) or "", html.unescape(row.get("display_name") or ""),
            pdf=page.with_name(f"{key}.pdf"), shared=papers[row.get("last_pdf_sha256")] > 1)
        if left:
            left_out[key] = left
        if not services and not confessions:
            continue
        issue = es.newsletter_date(row)
        data = files.setdefault(folder, {"diocese": folder, "edition": f"{YEAR}-12-20", "parishes": {}})
        old = data["parishes"].get(key)
        newer = bool(old and issue) and old.get("newsletter_date", "") < issue.isoformat()  # what was kept "until newer" ends here
        if old and not newer and (old.get("keep_until_newer") or old.get("native_source_url") or "by eye" in (old.get("checked_by") or "")):
            left_out.setdefault(key, []).append("kept as it was: already checked against the original by eye")
            continue
        entry = {"newsletter_date": (issue or date.fromisoformat(row["last_pdf_week"])).isoformat(), "status": "complete" if services else "partial",
                 "checked_by": checked_by}
        if issue is None:  # an undated file: the reading belongs to exactly these bytes
            entry["source_pdf_sha256"] = row.get("last_pdf_sha256") or ""
        # A day this newsletter does not give stays as an earlier newsletter of the same parish gave it.
        for day in ("Christmas Eve", "Christmas Day"):
            if old and old.get("status") != "none-printed" and not any(_is(s, day) for s in services):
                was = old.get("from_issue") or old.get("newsletter_date")
                services += [{**s, "from_issue": s.get("from_issue") or was} for s in old.get("services") or []
                             if _is(s, day) and was < entry["newsletter_date"]]
        entry["services"], entry["confessions"] = services, confessions
        data["parishes"][key] = entry
        done += 1
        added += len(services)
    for folder, data in files.items():
        data["parishes"] = dict(sorted(data["parishes"].items()))
        (data_dir / f"{folder}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{done} parishes written, {added} services; {sum(map(len, left_out.values()))} lines left out")
    return left_out


def _not_on_the_page(item: dict, pages: dict[int, str], pdf: Path) -> bool:
    """The words a reader quoted are not in the typed text of that page ('…' where words are left out; the heading may stand at the
    foot of the page before). A picture cannot be compared."""
    for number in (item["pdf_page"] - 1, item["pdf_page"]):
        if number not in pages:
            run = subprocess.run(["pdftotext", "-f", str(number), "-l", str(number), str(pdf), "-"], capture_output=True, text=True, check=False)
            pages[number] = check.fold(run.stdout + " " + " ".join(layout_lines(pdf, number))) if number else ""
    typed, before = pages[item["pdf_page"]], pages[item["pdf_page"] - 1]
    *headings, words = [check.fold(part) for part in item["pdf_quote"].split("…")]
    return len(typed) >= 40 and not (words in typed and all(part in typed or part in before for part in headings))


def keep(commit: str, key: str, issue: str, read_dir: Path, docs: Path = ROOT / "docs", data_dir: Path = ROOT / "parishes" / f"christmas_{YEAR}",
         *, repo: Path = ROOT) -> list[str]:
    """An earlier newsletter that a late, wrong or missing one has pushed off the site; returns what was left out and why.

    Frank, 14/12/2026: times that were printed stay until a newer newsletter updates them. When the parish has a newer
    checked newsletter that gives only one of the two days, just the other day is taken from this one."""
    row = json.loads((ROOT / "parishes" / "parish_status.json").read_text(encoding="utf-8"))["parishes"][key]
    folder, name = es._status_diocese_folder(row), html.unescape(row.get("display_name") or key)
    raw = subprocess.run(["git", "show", f"{commit}:docs/parishes/{folder}/{key}.pdf"], cwd=repo, capture_output=True, check=True).stdout
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "issue.pdf"
        copy.write_bytes(raw)
        printed = subprocess.run(["pdftotext", str(copy), "-"], capture_output=True, text=True, check=True).stdout
        services, confessions, left = services_of(read_lists(read_dir).get(key) or [], printed.splitlines(), printed, name, pdf=copy)
        pages: dict[int, str] = {}
        for part in (services, confessions):
            for item in [x for x in part if x.get("pdf_quote") and _not_on_the_page(x, pages, copy)]:
                part.remove(item)
                left.append(f"{item['date']} {item['time']} {item['church']}: those words are not on page {item['pdf_page']}")
    if not services:
        return left or ["no services"]
    path = data_dir / f"{folder}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    old = data["parishes"].get(key) or {}
    base = docs / "parishes" / folder / f"{key}-issue-{issue}"
    pdf, text = base.with_name(base.name + ".pdf"), base.with_name(base.name + "-ocr.txt")
    pdf.write_bytes(raw)
    text.write_text(f"{name} newsletter, {issue[8:]}/{issue[5:7]}/{issue[:4]} (typed text of the PDF; e-mail addresses left out)\n\n"
                    + re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[e-mail]", printed), encoding="utf-8")
    if (old.get("newsletter_date") or "") > issue and old.get("services"):
        for day in ("Christmas Eve", "Christmas Day"):
            if not any(_is(s, day) and "Mass" in s["kind"] for s in old["services"]):
                old["services"] += [{**s, "from_issue": issue} for s in services if _is(s, day)]
    else:
        data["parishes"][key] = {
            "newsletter_date": issue, "status": "complete", "checked_by": "read in full from this earlier newsletter", "keep_until_newer": True,
            "evidence": {"issue": issue, "origin": f"docs/parishes/{folder}/{key}.pdf at git {commit}: the {name} newsletter of {issue}, before a later file replaced it",
                         **{f"source_{what}{end}": value for what, f in (("pdf", pdf), ("text", text))
                            for end, value in (("", f"parishes/{folder}/{f.name}"), ("_sha256", hashlib.sha256(f.read_bytes()).hexdigest()))},
                         "rule": "Frank 14/12/2026: keep published Christmas times unless a newer newsletter updates them"},
            "services": services, "confessions": confessions}
    data["parishes"] = dict(sorted(data["parishes"].items()))
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{key}: {len(services)} services from {issue}")
    return left


def receipt(docs: Path = ROOT / "docs", data_dir: Path = ROOT / "parishes" / f"christmas_{YEAR}",
            receipts: Path = ROOT / "tests" / "fixtures" / "christmas_review_receipts.json", *, today: date | None = None) -> int:
    """Note the fingerprints of the entries read from the current newsletters and of the kept ones, only when the strict check finds nothing wrong.

    The next harvest replaces the newsletters. The tests then know these entries were checked against the right ones."""
    today = today or date.today()
    parishes = json.loads((ROOT / "parishes" / "parish_status.json").read_text(encoding="utf-8"))["parishes"]
    fresh, evidence = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for path in sorted(data_dir.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            rows = {}
            for key, entry in data["parishes"].items():
                row = parishes.get(key) or {}
                page = docs / "parishes" / path.stem / f"{key}-ocr.html"
                pinned = entry.get("source_pdf_sha256")
                issue = es.newsletter_date(row) if row else None
                current = pinned == row.get("last_pdf_sha256") if pinned else bool(issue) and issue.isoformat() == entry.get("newsletter_date")
                if entry.get("keep_until_newer") is True:  # an earlier newsletter: checked against its own dated copy
                    rows[key] = entry
                    evidence[f"{path.stem}/{key}"] = [entry["evidence"]["source_text_sha256"], entry["evidence"]["source_pdf_sha256"]]
                elif row.get("outcome") == "ok" and current and page.is_file():
                    rows[key] = entry
                    evidence[f"{path.stem}/{key}"] = [hashlib.sha256(page.read_bytes()).hexdigest(), row.get("last_pdf_sha256")]
            part = Path(tmp) / path.name
            part.write_text(json.dumps({**data, "parishes": rows}, ensure_ascii=False), encoding="utf-8")
            errors, _ = check.check_file(part, docs, today)
            if errors:
                print("\n".join(errors))
                return 1
            fresh.update({f"{path.stem}/{key}": hashlib.sha256(json.dumps(e, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                          for key, e in rows.items()})
    book = json.loads(receipts.read_text(encoding="utf-8"))
    changed = {place: mark for place, mark in fresh.items() if book["rows"].get(place) != mark}  # the rest are noted already
    if changed:
        book["rows"] = dict(sorted({**book["rows"], **changed}.items()))
        batch = book.setdefault("batches", {}).setdefault(today.isoformat(), {"what": "text page and PDF fingerprints each entry was checked against", "evidence": {}})
        batch["evidence"].update({place: evidence[place] for place in changed})
        receipts.write_text(json.dumps(book, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(fresh)} entries checked, {len(changed)} new or changed noted")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[0] == "cut":
        return 0 if cut(Path(argv[1])) else 1
    if len(argv) >= 3 and argv[0] == "look":
        print("to be looked at as pictures:", " ".join(look(Path(argv[1]), argv[2:])) or "none")
        return 0
    if argv[:1] == ["receipt"]:
        return receipt()
    if len(argv) == 5 and argv[0] == "keep":
        left = keep(*argv[1:4], Path(argv[4]))
        print("\n".join(f"  left out: {x}" for x in left))
        return 0
    if len(argv) >= 2 and argv[0] == "take":
        left = take([Path(a) for a in argv[1:]], checked_by="read in full from this newsletter")
        for key, why in sorted(left.items()):
            for w in why:
                print(f"  {key}: {w}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
