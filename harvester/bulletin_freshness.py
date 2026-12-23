"""
bulletin_freshness.py — Stale bulletin detection and mega-PDF safety net.

When a downloaded PDF URL carries an explicit date outside the current harvest
week, the bulletin is rejected from the mega PDF and a retry strategy is
recorded for the crawler / operator.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Literal
from urllib.parse import parse_qsl, unquote, urlencode, urlparse, urlunparse

from .config import PARISH_STATUS_JSON as PARISH_STATUS_PATH
from .pdf_text_repair import restore_verified_fadas
from .utils import (
    _is_within_opaque_hash,
    _opaque_hash_spans,
    extract_date_from_slug,
    extract_date_from_string,
    yearless_slug_date,
)

if TYPE_CHECKING:
    from .fetcher import FetchResult, ParishEntry

# Candidate selection may look at midweek uploads but never advance
# to next Sunday merely because the clock or a workflow mode changed.
MAX_STALE_DAYS_FROM_TARGET = 6
MIDWEEK_MAX_AHEAD_DAYS = MAX_STALE_DAYS_FROM_TARGET


def ahead_grace_days() -> int:
    return MAX_STALE_DAYS_FROM_TARGET


# Bulletin week window used by fetcher candidate scoring (Sun − 6 … target Sun).
WEEK_LOOKBACK_DAYS = 6

_RETRY_QUEUE_PATH = Path(__file__).resolve().parent.parent / "parishes" / "retry_queue.json"

# ISO and compact patterns (shared with harvest_log for consistency).
_DDMMYY_RE = re.compile(r"(?<!\d)(\d{2})(\d{2})(\d{2})(?!\d)")
_DDMMYYYY_RE = re.compile(r"(?<!\d)(\d{2})(\d{2})((?:19|20)\d{2})(?!\d)")
_ISO_RE = re.compile(
    r"(?<!\d)(20\d{2})[-_/](0?[1-9]|1[0-2])[-_/](0?[1-9]|[12]\d|3[01])(?!\d)"
)
_DMY_ISO_RE = re.compile(
    r"(?<!\d)(0?[1-9]|[12]\d|3[01])[-_/](0?[1-9]|1[0-2])[-_/]((?:19|20)\d{2})(?!\d)"
)
# Matches the leading ordinal in "19th-Suday-in-ordinary-time...", "3rd-Sunday
# -of-Advent...", etc. — a liturgical Sunday-count, never a day-of-month. Must
# be followed by liturgical-season wording (not e.g. a month name) so genuine
# day-of-month filenames like "9th-August-2026.pdf" (antrimparish) aren't
# mistaken for a Sunday-count and lose their real day — that regression let
# antrimparish silently fall back to day=1 (2026-08-01 instead of 2026-08-09)
# Athlone letter-month weekly files: I-Sept2726.pdf / H-Aug3026.pdf / G-July2626.pdf
_ATHLONE_LETTER_MONTH_RE = re.compile(
    r"(?:^|[^a-z0-9])(?:[a-z]-)?"
    r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|"
    r"aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"(3[01]|[12]\d|0?[1-9])(\d{2})(?:\.pdf)?$",
    re.IGNORECASE,
)
_MONTH_NAME_TO_NUM = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}
# and only "passed" by accident, via the 8-day grace window, rather than the
# correct in_bulletin_week match (found 2026-08-10 while auditing every
# grace-window "ok" for hidden freshness bugs).
_LEADING_ORDINAL_RE = re.compile(
    r"^(\d{1,2})(?:st|nd|rd|th)[\s_-]*(?:sun|suday|sunday|ordinary|advent|lent|easter|christmas)",
    re.I,
)

# Ballymote Page-01-3.jpg / page-04-3.jpg — digits are page numbers, not day
# (found 27/09/2026: page-04 dated as 04/09 and rejected as stale).
_PAGE_SCAN_BASENAME_RE = re.compile(r"^page[-_]?\d+", re.IGNORECASE)



FreshnessStatus = Literal["fresh", "stale", "unknown"]


@dataclass(frozen=True)
class FreshnessVerdict:
    status: FreshnessStatus
    extracted_date: date | None = None
    reason: str = ""
    days_from_target: int | None = None


def week_window(target: date) -> tuple[date, date]:
    """Return (week_start, week_end) for the harvest target Sunday."""
    return target - timedelta(days=WEEK_LOOKBACK_DAYS), target


_MONTH_NUMBER_BY_ABBR = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7,
    "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def _month_word_number(name: str) -> int | None:
    """Month named in a file name (november, nov, sept…), else None."""
    m = re.search(r"(?<![a-z])(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*(?![a-z])", name or "", re.I)
    return _MONTH_NUMBER_BY_ABBR.get(m.group(1).lower()) if m else None


def _without_issue_stamp(url: str) -> str:
    """The URL with the harvester's ``bulletin_date=`` query value removed."""
    cleaned = re.sub(r"([?&])bulletin_date=[^&]*(?:&|$)", r"\1", url or "")
    return cleaned.rstrip("?&")


def extract_bulletin_date(url_or_text: str) -> date | None:
    """Extract the most likely bulletin date from a URL or link label."""
    # Wix's `/_files/ugd/<hash>.docx?dn=<original filename>` pattern (and
    # similar CDNs) puts the human-readable, dated filename in a URL-encoded
    # query parameter, e.g. "?dn=Bulletin%207th%20June%202026.docx" — without
    # decoding, "%20" breaks the ordinal/month/year apart so no date pattern
    # (including the slug matcher below) can match it (found 2026-08-09,
    # parishofhannahstown, after replay.py started returning the real Wix
    # file URL instead of the listing page — see _download_source_url).
    text = unquote(url_or_text or "")
    mcn_date = re.search(r"[?&]bulletin_date=(20\d{2}-\d{2}-\d{2})(?:&|$)", text)
    if mcn_date:
        try:
            stamped = date.fromisoformat(mcn_date.group(1))
            if abs(stamped.year - date.today().year) >= 2:
                # A stamp years away from today is a misread (Tullylish
                # "13.12.26" stamped 2013-12-26). Trust the file's own name
                # when that is a sane date; otherwise keep the stamp, so an
                # old file stays old.
                bare = _without_issue_stamp(text)
                own = extract_bulletin_date(bare) if bare != text else None
                if own is not None and abs(own.year - date.today().year) < 2:
                    return own
            return stamped
        except ValueError:
            pass

    # WordPress media folders are authoritative: /uploads/2026/06/file.pdf
    wp_uploads = re.search(r"/uploads/(20\d{2})/(0?\d{1,2})/", text, re.I)
    if wp_uploads:
        try:
            folder_year = int(wp_uploads.group(1))
            folder_month = int(wp_uploads.group(2))
            basename = text.rsplit("/", 1)[-1].lower()
            # Balally (05/12/2026) uploads every newsletter into /2020/06/:
            # "Newsletter-28th-29th-November.pdf" is not 28/06/2020. When the
            # name gives another month and no year, the folder proves nothing;
            # leave the date to the printed heading.
            named_month = _month_word_number(basename)
            if (
                named_month is not None
                and min((named_month - folder_month) % 12, (folder_month - named_month) % 12) > 1
                and not re.search(r"(?<!\d)20\d{2}(?!\d)", basename)
            ):
                # A neighbouring month (Dromod: 1st-November in /2026/10/) is
                # still read below; only a far-off folder is ignored.
                return None
            if re.search(r"sun.?ot|sunday|ordinary.?time", basename, re.I):
                bulletin_dm = re.search(r"bulletin(\d{2})(\d{2})", basename, re.I)
                if bulletin_dm:
                    day = int(bulletin_dm.group(1))
                    month = int(bulletin_dm.group(2))
                    if month == folder_month:
                        return _safe_date(folder_year, folder_month, day)
            # Bare YYYYMMDD filename with no separators at all, e.g.
            # "20260705.pdf" (kincasslagh.ie) — the WordPress upload
            # folder's own year/month are repeated verbatim as the
            # filename's leading digits, so read the day straight off the
            # trailing 2 digits. Without this the whole basename is one
            # contiguous 8-digit run with no isolated day-like substring for
            # day_match/day_match_4y/slug_day below to find, silently
            # falling through to the day=1 default (found 2026-08-10,
            # kincasslagh: misdated 20260705.pdf as 2026-07-01).
            yyyymmdd_match = re.match(
                rf"{folder_year}{folder_month:02d}(0[1-9]|[12]\d|3[01])$",
                basename.rsplit(".", 1)[0],
            )
            if yyyymmdd_match:
                day = int(yyyymmdd_match.group(1))
                return _safe_date(folder_year, folder_month, day)
            day_match = re.search(
                rf"(?<!\d)(0?[1-9]|[12]\d|3[01]){folder_month:02d}{folder_year % 100:02d}(?!\d)",
                basename,
            )
            if day_match:
                day = int(day_match.group(1))
                return _safe_date(folder_year, folder_month, day)
            # Same idea as day_match just above, but for a 4-digit year, e.g.
            # "Parish-Bulletin-09082026.pdf" (DDMMYYYY, contiguous digits).
            # Without this, the wp_uploads branch hard-returns via the day=1
            # fallback below before ever reaching the general _DDMMYYYY_RE
            # pattern later in this function, silently misdating a
            # perfectly well-formed DDMMYYYY filename as the 1st of the
            # month (found 2026-08-10, st-colmcilles: only "passed" by
            # accident via the grace-day window, not the correct
            # in_bulletin_week match).
            day_match_4y = re.search(
                rf"(?<!\d)(0?[1-9]|[12]\d|3[01]){folder_month:02d}{folder_year}(?!\d)",
                basename,
            )
            if day_match_4y:
                day = int(day_match_4y.group(1))
                return _safe_date(folder_year, folder_month, day)
            # ISO-dashed filename repeating the upload folder's own year/month,
            # e.g. "2026-07-26.pdf" (clonmanyparish.ie) inside .../uploads/2026/07/.
            # Without this, the generic slug_day fallback below finds "07" (the
            # MONTH segment, isolated by the hyphens on both sides) as the
            # leftmost 1-2 digit number in the string and returns it as if it
            # were the day-of-month — misdating this as the 7th instead of the
            # 26th (found 2026-08-10, clonmanyparish: reported "bulletin date
            # 2026-07-07" for a file plainly named 2026-07-26.pdf, wrongly
            # inflating how stale it looked).
            iso_dash_match = re.search(
                rf"{folder_year}-{folder_month:02d}-(0[1-9]|[12]\d|3[01])",
                basename,
            )
            if iso_dash_match:
                day = int(iso_dash_match.group(1))
                return _safe_date(folder_year, folder_month, day)
            # Enniskeane Newsletter-10-25-2026.pdf under /uploads/2026/10/ is
            # US MM-DD-YYYY (25/10/2026). Must run before extract_date_from_string
            # (UK DD-MM would invent 10/04 for Newsletter-10-04) and before
            # slug_day (leading "10" + folder month → false 10/10/2026).
            newsletter_mdy = re.search(
                r"newsletter-(\d{1,2})-(\d{1,2})-(20\d{2})",
                basename,
                re.I,
            )
            if newsletter_mdy:
                a = int(newsletter_mdy.group(1))
                b = int(newsletter_mdy.group(2))
                name_year = int(newsletter_mdy.group(3))
                for day, month in ((b, a), (a, b)):
                    if month != folder_month:
                        continue
                    parsed = _safe_date(name_year, month, day)
                    if parsed:
                        return parsed
            # Filename-first: 16.8.26-20th-Sunday.pdf, 2026-August-16-…,
            # Twentieth-Sunday-in-Ordinary-Time.pdf. Must run before the
            # day=1 folder default — that default dated Holy Family's
            # current Twentieth-Sunday file as 01/08/2026 and rejected it
            # as 15 days stale against 16/08/2026 (found 2026-08-18).
            filename_date = extract_date_from_string(basename)
            if filename_date:
                from .utils import prefer_upload_folder_year

                return prefer_upload_folder_year(text, filename_date)
            from .liturgical import liturgical_date_from_text

            name_year = re.search(r"(?<!\d)(20\d\d)(?!\d)", basename)
            liturgical = liturgical_date_from_text(
                basename, int(name_year.group(1)) if name_year else folder_year
            )
            if liturgical:
                return liturgical
            # Yearless "Dromod-1st-November-Newsletter.pdf" under /uploads/2026/10/
            # — month name is November, not the upload folder. Without this,
            # slug_day below takes the "1" from "1st" and returns 2026-10-01
            # (found 02/11/2026, dromod harvest 41460617752).
            # Do not trust an ancient folder year (Balally keeps recycling
            # /uploads/2020/06/Newsletter-31st-October-1st-November.pdf).
            yearless = yearless_slug_date(basename, folder_year)
            if yearless and folder_year >= date.today().year - 1:
                return yearless
            # UUID/hash scans (Iskaheen) have no day-of-month. Do not let
            # slug_day pick a hex digit out of the hash; freshness then
            # treats same-month hashes as current-month.
            if _opaque_hash_spans(basename):
                return _safe_date(folder_year, folder_month, 1)
            # "19th-Suday-in-ordinary-time-724x1024.png" style filenames lead
            # with the LITURGICAL Sunday-count ordinal (e.g. "19th Sunday in
            # Ordinary Time" — the 19th Sunday of the church year), not a
            # day-of-month, even though it's a 1-2 digit number that happens
            # to look like a valid day. The generic slug_day fallback below
            # was blindly treating that ordinal as the day, misdating this
            # filename as 2026-08-19 (10 days ahead of the actual 2026-08-09
            # target) and getting it wrongly rejected as stale (found
            # 2026-08-10, derriaghycatholicparish: the real content matched
            # "19th Sunday in Ordinary Time", which is genuinely correct for
            # 09/08/2026, but the filename's leading "19" isn't a date at
            # all). Skip slug_day when it matched that same leading ordinal.
            # Page-01 / page-04 scans: page index, not calendar day.
            if _PAGE_SCAN_BASENAME_RE.match(basename):
                return _safe_date(folder_year, folder_month, 1)
            ordinal_match = _LEADING_ORDINAL_RE.match(basename)
            slug_day = re.search(r"(?<!\d)(0?[1-9]|[12]\d|3[01])(?!\d)", basename)
            if slug_day and not (
                ordinal_match and slug_day.start(1) == ordinal_match.start(1)
            ):
                return _safe_date(folder_year, folder_month, int(slug_day.group(1)))
            # Athlone-style weekly files: I-Sept2726.pdf / H-Aug3026.pdf live
            # forever under /uploads/2024/11/. The folder year is not the
            # bulletin week — parse Month+Day+YY from the basename instead
            # (found 01/10/2026: folder day=1 → 2024-11-01 stale-rejected a
            # genuine 27/09/2026 PDF).
            letter_month = _ATHLONE_LETTER_MONTH_RE.search(basename)
            if letter_month:
                month = _MONTH_NAME_TO_NUM[letter_month.group(1).lower()]
                day = int(letter_month.group(2))
                year = 2000 + int(letter_month.group(3))
                parsed = _safe_date(year, month, day)
                if parsed:
                    return parsed
            # No day in the filename — do not invent the 1st of an old upload
            # folder (same Athlone trap). Fall through for body-text / unknown.
            return None
        except (TypeError, ValueError):
            pass

    basename = text.rsplit("/", 1)[-1]
    slug_source = basename.rsplit(".", 1)[0] if "." in basename else basename
    slug_date = extract_date_from_slug(slug_source)
    if slug_date:
        return slug_date

    parsed = extract_date_from_string(text)
    if parsed:
        return parsed

    from .liturgical import liturgical_date_from_text

    year_hint_match = re.search(r"/uploads/(20\d{2})/", text, re.I)
    year_hint = int(year_hint_match.group(1)) if year_hint_match else date.today().year
    liturgical = liturgical_date_from_text(text, year_hint)
    if liturgical:
        return liturgical

    patterns = (
        (_ISO_RE, lambda m: _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))),
        (_DMY_ISO_RE, lambda m: _safe_date(int(m.group(3)), int(m.group(2)), int(m.group(1)))),
        (_DDMMYY_RE, lambda m: _safe_parse_ddmmyy(m.group(1), m.group(2), m.group(3))),
        (_DDMMYYYY_RE, lambda m: _safe_parse("%d%m%Y", "".join(m.groups()))),
    )
    # Guard against opaque CDN hashes (Wix/Squarespace-style filenames) whose
    # random hex digits can coincidentally look like a DDMMYY/DDMMYYYY date.
    spans = _opaque_hash_spans(text)
    for pattern, parser in patterns:
        for match in pattern.finditer(text):
            if _is_within_opaque_hash(spans, match.start(), match.end()):
                continue
            result = parser(match)
            if result:
                return result
    return None


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _safe_parse(fmt: str, raw: str) -> date | None:
    try:
        return datetime.strptime(raw, fmt).date()
    except ValueError:
        return None


def _safe_parse_ddmmyy(day_s: str, month_s: str, year_s: str) -> date | None:
    """Parse DDMMYY using 2000+YY (matches harvester.utils)."""
    try:
        year = 2000 + int(year_s)
        return date(year, int(month_s), int(day_s))
    except ValueError:
        return None


_BULLETIN_HEADING_RE = re.compile(
    r"(?i)\b(?:parish\s+)?(?:bulletin|newsletter|parish\s+news)\b"
    r"|\bweek\s+beginning\b"
)
# Adjacent masthead date only (Raphoe Drive: "Sunday 19 July 2026" then
# "RAPHOE PARISH NEWSLETTER" on the next line). Long body/memorial lines
# stay out even when they sit next to the heading.
_ADJACENT_DATE_LINE_OFFSETS = (-1, 1, -2, 2)
# A notice ABOUT other newsletters is not this paper's heading. Leighlin
# 20/12/2026: "All Notices including Anniversaries for the newsletter dated
# 27th Dec and 3rd Jan 2027 must be into the Parish Office by ..." put 03/01/2027
# in the heading list and the 20 December paper was rejected as date-ahead.
_NOTICE_ABOUT_OTHER_ISSUE_RE = re.compile(
    r"(?i)\bfor\s+(?:the\s+|our\s+)?(?:next\s+|following\s+|coming\s+)?"
    r"(?:parish\s+)?(?:newsletter|bulletin)s?\b"
)
_MAX_ADJACENT_DATE_LINE_CHARS = 80
_MAX_ADJACENT_DATE_LINE_WORDS = 12
_ADJACENT_BODY_PARAGRAPH_RE = re.compile(
    r"(?i)\b(?:died|death|anniversary|anniversaries|in memory|deceased|"
    r"will take|recently)\b"
    r"|fuair.{0,60}b[aá]s"
    r"|\bb[aá]sanna\b|\bb[aá]s\b"
    r"|i ng?cuimhne|ar shl[ií] na f[ií]rinne"
)

# Irish month names stay Irish. Used only to read a date, never to translate.
_IRISH_MONTHS: tuple[tuple[str, int], ...] = (
    ("deireadh fomhair", 10),
    ("mean fomhair", 9),
    ("eanair", 1),
    ("feabhra", 2),
    ("marta", 3),
    ("aibrean", 4),
    ("bealtaine", 5),
    ("meitheamh", 6),
    ("iuil", 7),
    ("lunasa", 8),
    ("samhain", 11),
    ("nollaig", 12),
)
_IRISH_MONTH_TO_NUM = {name: num for name, num in _IRISH_MONTHS}
_IRISH_MONTH_ALT = "|".join(
    re.escape(name) for name, _num in sorted(_IRISH_MONTHS, key=lambda item: -len(item[0]))
)
_IRISH_DAY_MONTH_YEAR_RE = re.compile(
    rf"(?<!\d)(\d{{1,2}})(?:st|nd|rd|th|u)?\s+({_IRISH_MONTH_ALT})\s+(20\d{{2}})(?!\d)",
    re.IGNORECASE,
)


def _fold_irish(text: str) -> str:
    folded = unicodedata.normalize("NFD", text or "")
    folded = "".join(ch for ch in folded if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", folded.lower())


def _irish_month_date_from_line(line: str) -> date | None:
    """Read 8 Samhain 2026 / 1ú Samhain 2026. The Irish words stay in the text."""
    match = _IRISH_DAY_MONTH_YEAR_RE.search(_fold_irish(line))
    if not match:
        return None
    month = _IRISH_MONTH_TO_NUM.get(match.group(2).lower())
    if month is None:
        return None
    return _safe_date(int(match.group(3)), month, int(match.group(1)))


def _nonempty_text_lines(text: str) -> list[str]:
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def _parse_short_adjacent_date_line(line: str) -> date | None:
    """Parse a short date/liturgical neighbour; skip long body paragraphs."""
    # Numbered parish diary entries can sit next to a liturgical heading.
    if re.match(r"^\d+[.)]\s+.*\b20\d{2}\s*:\s*\S", line):
        return None
    if len(line) > _MAX_ADJACENT_DATE_LINE_CHARS:
        return None
    if len(line.split()) > _MAX_ADJACENT_DATE_LINE_WORDS:
        return None
    if _ADJACENT_BODY_PARAGRAPH_RE.search(line):
        return None
    return extract_date_from_string(line) or _irish_month_date_from_line(line)


# Referee Brain slice 1 (stale harder, 29/09/2026): a masthead line that names
# the Sunday liturgically ("16TH SUNDAY OF ORDINARY TIME", "3rd Sunday of
# Advent") is a bulletin heading even when the word bulletin/newsletter is
# missing. Aughavas & Cloone NL1773.pdf ("19th July 2026 16TH SUNDAY OF
# ORDINARY TIME") reached the 27/09/2026 mega as "ok" because only the
# bulletin/newsletter word was accepted. Memorial lines ("died on 9th July
# 2023") carry no liturgical marker, so they still stay None.
_LITURGICAL_MASTHEAD_RE = re.compile(
    r"(?i)\b(?:\d{1,2}(?:st|nd|rd|th)?\s+sunday\s+(?:of|in)\b"
    r"|sunday\s+of\s+(?:advent|lent|easter|the\s+year)"
    r"|ordinary\s+time|palm\s+sunday|pentecost\s+sunday|trinity\s+sunday"
    r"|corpus\s+christi|christ\s+the\s+king|holy\s+family|baptism\s+of\s+the\s+lord)"
)
_FULL_YEAR_RE = re.compile(r"\b20\d{2}\b")


def extract_bulletin_date_from_text(text: str) -> date | None:
    """Parse a date from bulletin/newsletter heading lines in PDF text.

    Same-line heading dates win first (Holy Cross: ``Bulletin 11th & 12th
    July 2026``). If that heading has no date, look at the previous and next
    1–2 non-empty lines only when they are short date/liturgical lines.
    Does not scan the whole page, so a memorial such as ``died on 9th July
    2023`` with no nearby bulletin/newsletter word stays ``None``.

    Second pass: a liturgical masthead line ("16TH SUNDAY OF ORDINARY TIME")
    with a full dated (year-bearing) date on the same or an adjacent short
    line also counts. Yearless dates are never promoted here.
    """
    lines = _nonempty_text_lines(text)
    for index, line in enumerate(lines):
        if not _BULLETIN_HEADING_RE.search(line):
            continue
        parsed = extract_date_from_string(line) or _irish_month_date_from_line(line)
        if parsed:
            return parsed
        for offset in _ADJACENT_DATE_LINE_OFFSETS:
            neighbour_index = index + offset
            if 0 <= neighbour_index < len(lines):
                parsed = _parse_short_adjacent_date_line(lines[neighbour_index])
                if parsed:
                    return parsed
    for index, line in enumerate(lines):
        if not _LITURGICAL_MASTHEAD_RE.search(line):
            continue
        if _ADJACENT_BODY_PARAGRAPH_RE.search(line):
            continue
        if _FULL_YEAR_RE.search(line):
            parsed = extract_date_from_string(line) or _irish_month_date_from_line(line)
            if parsed:
                return parsed
        for offset in _ADJACENT_DATE_LINE_OFFSETS:
            neighbour_index = index + offset
            if 0 <= neighbour_index < len(lines):
                neighbour = lines[neighbour_index]
                if not _FULL_YEAR_RE.search(neighbour):
                    continue
                parsed = _parse_short_adjacent_date_line(neighbour)
                if parsed:
                    return parsed
    for line in lines:
        if _ADJACENT_BODY_PARAGRAPH_RE.search(line):
            continue
        if len(line) > _MAX_ADJACENT_DATE_LINE_CHARS:
            continue
        if len(line.split()) > _MAX_ADJACENT_DATE_LINE_WORDS:
            continue
        parsed = _irish_month_date_from_line(line)
        if parsed:
            return parsed
    return None


def heading_dates_in_text(text: str) -> list[date]:
    """Every bulletin heading date in the text, oldest first is not assumed.

    The first "newsletter" line is often an older notice. The issue date is
    the newest heading date, not whichever line the scanner hits first.
    """
    found: list[date] = []
    seen: set[date] = set()

    def add(parsed: date | None) -> None:
        if parsed is not None and parsed not in seen:
            seen.add(parsed)
            found.append(parsed)

    lines = _nonempty_text_lines(text)
    for index, line in enumerate(lines):
        if _NOTICE_ABOUT_OTHER_ISSUE_RE.search(line):
            continue
        if _BULLETIN_HEADING_RE.search(line):
            add(extract_date_from_string(line) or _irish_month_date_from_line(line))
            for offset in _ADJACENT_DATE_LINE_OFFSETS:
                neighbour_index = index + offset
                if 0 <= neighbour_index < len(lines):
                    add(_parse_short_adjacent_date_line(lines[neighbour_index]))
        if not _LITURGICAL_MASTHEAD_RE.search(line):
            if (
                not _ADJACENT_BODY_PARAGRAPH_RE.search(line)
                and len(line) <= _MAX_ADJACENT_DATE_LINE_CHARS
                and len(line.split()) <= _MAX_ADJACENT_DATE_LINE_WORDS
            ):
                add(_irish_month_date_from_line(line))
            continue
        if _ADJACENT_BODY_PARAGRAPH_RE.search(line):
            continue
        if _FULL_YEAR_RE.search(line):
            add(extract_date_from_string(line) or _irish_month_date_from_line(line))
        for offset in _ADJACENT_DATE_LINE_OFFSETS:
            neighbour_index = index + offset
            if 0 <= neighbour_index < len(lines) and _FULL_YEAR_RE.search(lines[neighbour_index]):
                add(_parse_short_adjacent_date_line(lines[neighbour_index]))
    return found


def verdict_for_extracted_date(
    extracted: date,
    target: date,
    *,
    today: date | None = None,
) -> FreshnessVerdict:
    """Compare an already-parsed bulletin date with the harvest Sunday."""
    week_start, week_end = week_window(target)
    if week_start <= extracted <= week_end:
        return FreshnessVerdict(
            status="fresh",
            extracted_date=extracted,
            reason="in_bulletin_week",
            days_from_target=(extracted - target).days,
        )

    days_from_target = (extracted - target).days
    if 0 < days_from_target <= ahead_grace_days():
        return FreshnessVerdict(
            status="fresh",
            extracted_date=extracted,
            reason="within_grace_days",
            days_from_target=days_from_target,
        )

    # 08/11/2026: a paper dated the previous Sunday was kept as fresh and
    # the diocese page then said this Sunday. Exactly 7 days behind is stale.
    # `today` stays in the signature so callers can still pass it.
    _ = today

    direction = "ahead" if days_from_target > 0 else "behind"
    return FreshnessVerdict(
        status="stale",
        extracted_date=extracted,
        reason=f"date_{direction}_of_target",
        days_from_target=days_from_target,
    )


_RANGE_MONTHS = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
_COVER_RANGE_RE = re.compile(
    rf"(?<!\d)(\d{{1,2}})(?:st|nd|rd|th)?(?:[\s_.-]*({_RANGE_MONTHS}))?"
    rf"[\s_.-]*?(?:-|–|—|&|&amp;|\band\b|\bto\b|\+)[\s_.-]*"
    rf"(\d{{1,2}})(?:st|nd|rd|th)?[\s_.-]*({_RANGE_MONTHS})(?![a-z])"
    rf"(?:[\s_.,-]*((?:19|20)\d{{2}}))?",
    re.IGNORECASE,
)


def range_covering_target(url_or_text: str, target: date) -> bool:
    """True when a dated range in a link or heading includes the harvest Sunday.

    07/12/2026: Kincasslagh's "Nesletter-4th-12th-Dec.pdf" was read as
    12/12 and refused as next week's; a two-week paper "6 & 13 December"
    reads as 13/12. Both are this week's bulletin. The range must be at most
    14 days long and contain ``target`` itself; no date is invented.
    """
    raw = unquote(url_or_text or "").replace("&amp;", "&")
    for m in _COVER_RANGE_RE.finditer(raw):
        end_month = _MONTH_NUMBER_BY_ABBR.get(m.group(4)[:3].lower())
        start_month = _MONTH_NUMBER_BY_ABBR.get((m.group(2) or m.group(4))[:3].lower())
        if not start_month or not end_month:
            continue
        end_year = int(m.group(5)) if m.group(5) else target.year
        if not m.group(5) and end_month == 1 and target.month == 12:
            end_year += 1
        if not m.group(5) and end_month == 12 and target.month == 1:
            end_year -= 1
        start_year = end_year - 1 if start_month > end_month else end_year
        try:
            start = date(start_year, start_month, int(m.group(1)))
            end = date(end_year, end_month, int(m.group(3)))
        except ValueError:
            continue
        if 0 < (end - start).days <= 14 and start <= target <= end:
            return True
    return False


def _weekend_range_names_target(url: str | None, target: date) -> bool:
    """Clondalkin "Sunday-20th-and-27th-December-2026.pdf": current on both Sundays.

    Only a range of whole weekends at most eight days long, with this year in the name or
    in the upload folder. "Penance-Services-14th-to-22nd-December" or a 2025 folder is not it.
    """
    path = unquote(urlparse(str(url or "")).path)
    name = path.rsplit("/", 1)[-1].replace("&amp;", "&")
    if not range_covering_target(name, target):
        return False
    if str(target.year) not in name and f"/{target:%Y/%m}/" not in path:
        return False
    for m in _COVER_RANGE_RE.finditer(name):
        days = {int(m.group(1)), int(m.group(3))}
        around = [target + timedelta(days=n) for n in range(-8, 9)]
        ends = [d for d in around if d.day in days and d.weekday() in (5, 6)]
        if {d.day for d in ends} == days and len({d for d in ends}) == 2 and (max(ends) - min(ends)).days <= 8:
            return True
    return False


def wrong_year_slip(name: str, target: date) -> bool:
    """Rathdrum named its 20/12/2026 paper "Sunday-20-December-2027".

    20 December 2027 is a Monday, so a name that says Sunday can only mean this year.
    """
    from .utils import extract_date_from_string

    said = extract_date_from_string(name)
    return (said is not None and (said.day, said.month, said.year) == (target.day, target.month, target.year + 1)
            and bool(re.search(r"(?i)sunday", name)))


def check_bulletin_freshness(url: str, target: date) -> FreshnessVerdict:
    """
    Decide whether *url* points at the current harvest week's bulletin.

    * unknown — no parseable date (do not auto-reject; parish may use undated URLs)
    * fresh   — date in the bulletin week, or up to MAX_STALE_DAYS ahead of target
    * stale   — date before the bulletin week, or more than MAX_STALE_DAYS ahead
    """
    if _weekend_range_names_target(url, target):
        return FreshnessVerdict("fresh", target, "file_name_range_covers_target", 0)
    if wrong_year_slip(unquote(urlparse(str(url or "")).path).rsplit("/", 1)[-1], target):
        return FreshnessVerdict("fresh", target, "sunday_in_file_name_is_this_year", 0)
    extracted = extract_bulletin_date(url)
    if extracted is None:
        # Yearless "Sunday-9th-August.pdf" / "5th-July.pdf" (no calendar
        # year in the filename). Use the harvest Sunday's year so these
        # can still be freshness-checked instead of silently passing as
        # unknown (found 2026-08-18, milfordrathmullanparishes: a pinned
        # July file was reported ok because extract_bulletin_date returned
        # None).
        extracted = yearless_slug_date(url, target.year, near=target)
    if extracted is None:
        return FreshnessVerdict(status="unknown", reason="no_date_in_url")

    # Hashed/UUID page scans (Iskaheen /2026/08/<uuid>-rotated.jpg) have no
    # day-of-month. extract_bulletin_date then uses the 1st of the upload
    # folder, which is 15 days behind a mid-month Sunday and fails the 8-day
    # grace window even when the parish posted this month's bulletin.
    basename = unquote(url or "").rsplit("/", 1)[-1]
    if (
        extracted.day == 1
        and extracted.year == target.year
        and extracted.month == target.month
        and (
            _opaque_hash_spans(basename)
            or _PAGE_SCAN_BASENAME_RE.match(basename)
        )
    ):
        return FreshnessVerdict(
            status="fresh",
            extracted_date=target,
            reason="upload_folder_matches_target_month",
            days_from_target=0,
        )

    return verdict_for_extracted_date(extracted, target)


def suggest_retry_strategy(
    result: FetchResult,
    entry: ParishEntry | None = None,
) -> str:
    """
    Return a machine-readable hint for the next harvest attempt.

    Strategies (in order of preference for operators):
      rescrape_bulletin_page — re-scan listing page for fresher links
      try_date_patterns      — URL prediction / pattern detect (A–H parishes)
      retrain_recipe         — extension recipe when replay was used
      manual_review          — undated URL or no bulletin page
    """
    url = (result.url or "").lower()
    pattern = (entry.pattern if entry else "") or ""
    has_bulletin_page = bool(entry and (entry.bulletin_page or "").strip())
    content_type = (entry.content_type if entry else "") or ""

    if "recipe" in (result.file_type or "") or pattern in {"learned", "recipe"}:
        return "retrain_recipe"
    # A Drive file has no listing page. Opening the download address in the
    # browser aborts (ERR_ABORTED) and the parish is then marked failed.
    if "drive.google.com" in url or "drive.usercontent.google.com" in url:
        return "manual_review"
    # Permanent newsletter redirects (e.g. /current-newsletter/) are the
    # bulletin itself. Rescraping the site homepage pulls admin PDFs.
    if "/current-newsletter" in url or "current-newsletter" in (
        (entry.bulletin_page if entry else "") or ""
    ).lower():
        return "manual_review"
    if has_bulletin_page and content_type != "html_link":
        return "rescrape_bulletin_page"
    if pattern and pattern not in {"html_link", "F", "greenlough", "clonleigh"}:
        return "try_date_patterns"
    if not extract_bulletin_date(url):
        return "manual_review"
    return "manual_review"


def mark_result_stale(
    result: FetchResult,
    verdict: FreshnessVerdict,
    *,
    entry: ParishEntry | None = None,
) -> FetchResult:
    """Convert an ok result into a stale rejection with retry metadata."""
    strategy = suggest_retry_strategy(result, entry)
    date_str = verdict.extracted_date.isoformat() if verdict.extracted_date else "unknown"
    result.is_stale = True
    result.stale_reason = verdict.reason
    result.retry_strategy = strategy
    result.status = "error"
    result.error = (
        f"Stale bulletin rejected for mega PDF "
        f"(bulletin date {date_str}, {verdict.reason})"
    )
    result.diagnosis = {
        **(result.diagnosis if isinstance(result.diagnosis, dict) else {}),
        "failure_stage": "stale_rejected",
        "bulletin_date": date_str,
        "stale_reason": verdict.reason,
        "recipe_worked": True,
    }
    # Keep the file. generate_report copies it to the stale folder and
    # leaves it out of the public this-week set. Do not delete a volunteer
    # bulletin just because it is last week's.
    return result


def _parse_iso_date(raw: object) -> date | None:
    text = str(raw or "").strip()
    if not text:
        return None
    try:
        parts = text.split("-")
        if len(parts) != 3:
            return None
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return None


# Body-year trap for undated /latest/ PDFs whose heading has no week stamp
# (Attymass 08/10/2026: only 2020–2022 years in the text, still marked ok).
_BODY_YEAR_RE = re.compile(r"\b(20\d{2})\b")
# Newest year in the PDF must be at least this many years behind target.
_ANCIENT_BODY_YEAR_GAP = 3


# "Sunday 8 November 10am" is a Mass time. The existing parser reads the
# "10" as the year 2010. That is not an issue date, and it is not this Sunday.
_CLOCK_RE = re.compile(
    r"(?i)(?<!\d)(?:[01]?\d|2[0-3])"
    r"(?:[:.][0-5]\d)?\s*(?:a\.?\s*m\.?|p\.?\s*m\.?|noon)\b"
    r"|(?<!\d)(?:[01]?\d|2[0-3])[:.][0-5]\d\b"
)
# Some three-column newsletters extract the masthead after the first 40 lines.
_KING_OF_UNIVERSE_HEADING_RE = re.compile(
    r"(?i)^\s*\d{1,2}(?:st|nd|rd|th)?\s*&\s*\d{1,2}(?:st|nd|rd|th)?"
    r"\s+[a-z]+\s+20\d{2}\s+our lord jesus christ king of the universe\s*$"
)
_SUNDAY_WORD_RE = re.compile(r"(?i)\bsunday\b")
# An announcement is not an issue masthead, even when it appears first on
# the page. Match the announcement wording, never the weekday/date itself.
_ISSUE_NOTICE_RE = re.compile(
    r"^\s*(?:(?:the\s+)?(?:next|following|forthcoming)\s+"
    r"(?:(?:weekly|parish|church)\s+){0,2}(?:newsletter|bulletin|issue)\b"
    r"|(?:the\s+)?(?:parish\s+)?(?:newsletter|bulletin)\s+"
    r"(?:will\s+|returns?\b|resumes?\b|(?:is|will be)\s+back\b)"
    r"|(?:(?:our|the|annual|upcoming|parish|community|christmas|advent)\s+){0,4}"
    r"(?:concert|carol\s+service|fundraiser|penitential\s+service)\b"
    r"|(?:please\s+)?(?:join us|come along|all are welcome|you are invited)\b)",
    re.I,
)



def _without_issue_notices(lines: list[str]) -> list[str]:
    """Discard a notice, or its date on the next line, without inventing a date."""
    kept: list[str] = []
    needs_date = False
    for line in lines:
        if _ISSUE_NOTICE_RE.match(line):
            needs_date = not _ISSUE_NOTICE_ALREADY_DATED.search(_fold_irish(line))
            continue
        if needs_date and (_ISSUE_NOTICE_ALREADY_DATED.search(_fold_irish(line)) and
                            re.match(r"^(?:(?:on|from)\s+)?(?:Sunday\b|\d{1,2}\b)", line, re.I)):
            needs_date = False
            continue
        needs_date = False
        kept.append(line)
    return kept
_ORDINARY_SUNDAY_RE = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)? sunday in ordinary time\b"
)


def _front_page_lines(text: str) -> list[str]:
    lines = _nonempty_text_lines(text)[:40]
    if not lines and text:
        lines = [text[:500]]
    return lines


def _clock_stole_the_year(line: str, parsed: date) -> bool:
    """True when the year digits are the Mass clock, not a printed year."""
    if not _CLOCK_RE.search(line or ""):
        return False
    printed = {int(year) for year in _FULL_YEAR_RE.findall(line or "")}
    return parsed.year not in printed


_MONTH_WORDS = (
    "January|February|March|April|May|June|July|August|September|October|"
    "November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec"
)
_ISSUE_NOTICE_ALREADY_DATED = re.compile(
    rf"\b\d{{1,2}}(?:st|nd|rd|th)?\.?\s*(?:{_MONTH_WORDS}|{_IRISH_MONTH_ALT})\b"
    rf"|\b(?:{_MONTH_WORDS})\.?\s+\d{{1,2}}\b"
    r"|\b\d{1,2}[./-]\d{1,2}\b",
    re.I,
)
_NUMERIC_MONTHS = (
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
)
_HEADING_DATE_TIDY = (
    # Ashbourne 06/12/2026 printed “6h December”. Restore only the
    # missing ordinal letter; never change any printed day or month.
    (re.compile(rf"\b(\d{{1,2}})h(?=\s+({_MONTH_WORDS})\b)", re.I), r"\1th"),
    # Some PDF generators place a separate space before superscript ordinals.
    (re.compile(rf"\b(\d{{1,2}})[ \t]+(st|nd|rd|th)(?=\s+({_MONTH_WORDS})\b)", re.I), r"\1\2"),
    # "29th. November 2026" / "29Nov 2026" -> "29th November 2026"
    (re.compile(rf"\b(\d{{1,2}}(?:st|nd|rd|th)?)\.?\s*({_MONTH_WORDS})\b\.?", re.I), r"\1 \2"),
    # "29th November, 2026" -> "29th November 2026"
    (re.compile(rf"\b({_MONTH_WORDS})\.?\s*,\s*(20\d\d)\b", re.I), r"\1 \2"),
    # "November 28th & 29th 2026" / "November 29th, 2026" -> "29th November 2026"
    (
        re.compile(
            rf"\b({_MONTH_WORDS})\s+(?:\d{{1,2}}(?:st|nd|rd|th)?\s*(?:&|and|-|–)\s*)?"
            r"(\d{1,2}(?:st|nd|rd|th)?),?\s+(20\d\d)\b",
            re.I,
        ),
        r"\2 \1 \3",
    ),
)
_HEADING_DAY_RANGE_RE = re.compile(
    rf"\b\d{{1,2}}(?:st|nd|rd|th)?\.?\s*(?:{_MONTH_WORDS})?\.?\s*[–—-]\s*\d{{1,2}}(?!\d)", re.I
)
_NUMERIC_HEADING_DATE_RE = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(20\d\d)\s*$")


_FINGLAS_MASTHEAD = re.compile(r"^(?:the )?greater finglas parish newsletter(?: (?=vol(?:ume)?\b)|$)", re.I)
_FINGLAS_VOLUME_DATE = re.compile(
    rf"^vol(?:ume)?\.?\s*[0-9]+\s*[:.·-]?\s*({_MONTH_WORDS})\.?\s+"
    r"([0-9]{1,2})(?:st|nd|rd|th)?\.?,?\s+(20[0-9]{2})\b", re.I,
)


def greater_finglas_issue_date(text: str) -> date | None:
    """Read the exact shared publisher's volume line, not a calendar mention.

    The genuine PDF's text stream may put its physical masthead after body
    columns. Keep the two lines together, and require one unambiguous date.
    """
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    dates = set()
    for i, line in enumerate(lines):
        heading = _FINGLAS_MASTHEAD.match(line)
        if heading is None:
            continue
        volume = line[heading.end():] or (lines[i + 1] if i + 1 < len(lines) else "")
        match = _FINGLAS_VOLUME_DATE.match(volume)
        if match:
            month, day, year = match.groups()
            issue = _line_issue_date(f"{day} {month} {year}")
            if issue and issue.weekday() == 6:
                dates.add(issue)
    return next(iter(dates)) if len(dates) == 1 else None


def _tidy_heading_date_text(line: str) -> str:
    """Heading spellings the shared parser misses (GAMEPLAN 13 gold set).

    Found on 02/12/2026 in real front pages: "29th November, 2026",
    "29th. November 2026", "29Nov 2026", "November 28th & 29th 2026" and a
    line that is only "29/11/2026".
    """
    text = line or ""
    # Headings only: a short line, not a date range ("30th Nov – 5thDec
    # 2026" is a Mass-times week, not the issue date).
    if len(" ".join(text.split())) > 60 or _HEADING_DAY_RANGE_RE.search(text):
        return text
    m = _NUMERIC_HEADING_DATE_RE.match(text)
    if m and 1 <= int(m.group(2)) <= 12:
        return f"{int(m.group(1))} {_NUMERIC_MONTHS[int(m.group(2)) - 1]} {m.group(3)}"
    for pattern, repl in _HEADING_DATE_TIDY:
        text = pattern.sub(repl, text)
    return text


def _line_issue_date(line: str) -> date | None:
    """Potential issue date, never a body notice, memorial or Mass clock."""
    if _ISSUE_NOTICE_RE.match(line or "") or _ADJACENT_BODY_PARAGRAPH_RE.search(line or ""):
        return None
    parsed = extract_date_from_string(line) or _irish_month_date_from_line(line)
    if parsed is None:
        tidy = _tidy_heading_date_text(line)
        if tidy != line:
            parsed = extract_date_from_string(tidy)
    if parsed is None or _clock_stole_the_year(line, parsed):
        return None
    return parsed

def _adjacent_issue_date(line: str) -> date | None:
    parsed = _parse_short_adjacent_date_line(line)
    if parsed is None or _clock_stole_the_year(line, parsed):
        return None
    return parsed


_MONTH_NUMBER = {
    name[:3].lower(): number
    for number, name in enumerate(_NUMERIC_MONTHS, start=1)
}
_WEEKDAY_WORD = r"(?:mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)[a-z]*\.?,?\s+"
# "29 Nov – 5 Dec 2026", "Sat. 28th Nov. 2026 – Sun. 6th Dec. 2026",
# "Sunday 29th November - 6th December 2026" (front pages, 03/12/2026).
_ISSUE_RANGE_RE = re.compile(
    rf"(?:{_WEEKDAY_WORD})?\b(\d{{1,2}})(?:st|nd|rd|th)?\.?\s*(?:({_MONTH_WORDS})\.?,?\s*)?(20\d\d|[’']\d\d)?"
    rf"\s*(?:[–—-]|to)\s*(?:{_WEEKDAY_WORD})?(\d{{1,2}})(?:st|nd|rd|th)?\.?\s*({_MONTH_WORDS})\.?,?\s*(20\d\d|[’']\d\d)\b",
    re.IGNORECASE,
)


def _issue_range_start(line: str) -> date | None:
    """First day of a printed week range on one line, or None."""
    m = _ISSUE_RANGE_RE.search(line or "")
    if not m:
        return None
    end_month = _MONTH_NUMBER.get(m.group(5)[:3].lower())
    start_month = _MONTH_NUMBER.get((m.group(2) or m.group(5))[:3].lower())
    def _year(raw: str) -> int:
        digits = raw.lstrip("’'")
        return int(digits) + 2000 if len(digits) == 2 else int(digits)  # ’26

    end_year = _year(m.group(6))
    start_year = _year(m.group(3)) if m.group(3) else end_year
    if start_month and end_month and start_month > end_month and not m.group(3):
        start_year -= 1  # "28 Dec – 3 Jan 2027"
    try:
        start = date(start_year, start_month, int(m.group(1)))
        end = date(end_year, end_month, int(m.group(4)))
    except (TypeError, ValueError):
        return None
    if not 0 < (end - start).days <= 8:
        return None
    # Only a weekend start is an issue range. "30th Nov – 5th Dec" starts
    # on a Monday: that is next week's Mass list in last Sunday's paper.
    if start.weekday() not in (5, 6):
        return None
    # A Saturday vigil start is that weekend's Sunday paper.
    return start + timedelta(days=1) if start.weekday() == 5 else start


def _front_page_issue_dates(text: str) -> list[date]:
    """Every issue date in the first 40 front-page lines, any week."""
    found: list[date] = []
    for line in _without_issue_notices(_front_page_lines(text)):
        parsed = _line_issue_date(line)
        if parsed is not None:
            found.append(parsed)
        # A week range names its first day too: "29 Nov – 5 Dec 2026" is
        # this Sunday's paper, not only 5 December's.
        start = _issue_range_start(line)
        if start is not None and start not in found:
            found.append(start)
    if not found:
        for line in _nonempty_text_lines(text):
            if _KING_OF_UNIVERSE_HEADING_RE.fullmatch(line):
                parsed = _line_issue_date(line)
                if parsed is not None:
                    found.append(parsed)
    return found


def _pick_in_week(found: list[date], target: date) -> date | None:
    week_start, week_end = week_window(target)
    in_week = [item for item in found if week_start <= item <= week_end]
    if not in_week:
        return None
    if target in in_week:
        return target
    return max(in_week)


_WHOLE_WEEK_RE = re.compile(
    r"(?<![\d./])(?P<d1>\d{1,2})(?P<s1>\s?(?:st|nd|rd|th))?(?:\s+(?P<m1>[a-z]{3,9}))?\s*(?:–|—|-|\bto\b|\buntil\b)\s*"
    r"(?:sat(?:urday)?\.?,?\s+)?(?P<d2>\d{1,2})\s?(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m2>[a-z]{3,9})\.?,?\s*(?P<y>20\d\d)", re.I
)


def _its_sunday(m: re.Match, target: date) -> date | None:
    """The Sunday of a printed Sunday to Saturday, when that is this week or last week."""
    end_month = _MONTH_NUMBER_BY_ABBR.get(m["m2"][:3].lower())
    start_month = _MONTH_NUMBER_BY_ABBR.get((m["m1"] or m["m2"])[:3].lower())
    if not start_month or not end_month:
        return None
    year = int(m["y"])
    start = _safe_date(year - 1 if start_month > end_month else year, start_month, int(m["d1"]))
    end = _safe_date(year, end_month, int(m["d2"]))
    return start if start in (target, target - timedelta(days=7)) and end == start + timedelta(days=6) else None


def whole_week_is_its_sunday(text: str, target: date) -> str:
    """"Parish Newsletter 13th – 19th December 2026" is the paper of Sunday the 13th, not of the weekend it ends on.

    Fairview's went up as the newsletter of 20/12/2026 because the 19th is that weekend's Saturday. Only this week and
    last week, printed from their Sunday to the Saturday after it, are shortened to their first day.
    """
    return _WHOLE_WEEK_RE.sub(
        lambda m: f"{m['d1']}{(m['s1'] or '').strip()} {m['m1'] or m['m2']} {sunday.year}" if (sunday := _its_sunday(m, target)) else m[0], text)


def _printed_for_last_week(path: Path, target: date) -> bool:
    """True when the paper says it runs from last Sunday to yesterday: listing this Sunday's Masses does not make it this week's."""
    return any(_its_sunday(m, target) == target - timedelta(days=7)
               for page in read_pdf_page_texts(path, 2) for m in _WHOLE_WEEK_RE.finditer(page))


def front_page_issue_date(text: str, target: date) -> date | None:
    """This week's date on the front page. The word newsletter is not required.

    "Sunday 8th November 2026" counts. "died on 9th July 2023" does not.
    A photo of a page has no text, so this returns nothing.
    """
    return _pick_in_week(_front_page_issue_dates(whole_week_is_its_sunday(text, target)), target)


def _later_page_issue_dates(text: str) -> list[date]:
    """Issue-style dates on one later page.

    A Sunday line, a newsletter/bulletin heading, or a liturgical masthead
    with a year. A Mass clock is not a year. A memorial line is not an issue.
    """
    lines = _without_issue_notices(_nonempty_text_lines(text))
    found: list[date] = []
    seen: set[date] = set()

    def add(parsed: date | None) -> None:
        if parsed is not None and parsed not in seen:
            seen.add(parsed)
            found.append(parsed)

    for index, line in enumerate(lines):
        if _SUNDAY_WORD_RE.search(line):
            add(_line_issue_date(line))
        if _BULLETIN_HEADING_RE.search(line):
            add(_line_issue_date(line))
            for offset in _ADJACENT_DATE_LINE_OFFSETS:
                neighbour = index + offset
                if 0 <= neighbour < len(lines):
                    add(_adjacent_issue_date(lines[neighbour]))
        if not _LITURGICAL_MASTHEAD_RE.search(line):
            continue
        if _ADJACENT_BODY_PARAGRAPH_RE.search(line):
            continue
        if _FULL_YEAR_RE.search(line):
            add(_line_issue_date(line))
        for offset in _ADJACENT_DATE_LINE_OFFSETS:
            neighbour = index + offset
            if 0 <= neighbour < len(lines) and _FULL_YEAR_RE.search(lines[neighbour]):
                add(_adjacent_issue_date(lines[neighbour]))
    return found


def _text_without_memorial_lines(text: str) -> str:
    kept: list[str] = []
    for line in (text or "").splitlines():
        if line.strip() and _ADJACENT_BODY_PARAGRAPH_RE.search(line):
            continue
        kept.append(line)
    return "\n".join(kept)


def _liturgical_date_in_week(page: str, target: date) -> date | None:
    """Map a liturgical Sunday on this page onto the year printed on this page.

    Thirty-Second Sunday in Ordinary Time plus 2026 is 08/11/2026.
    A bare "32nd Sunday", or a year that is not 2026, does not become that Sunday.
    """
    from .liturgical import liturgical_date_from_text, normalize_liturgical_phrase

    text = _text_without_memorial_lines(page)
    years = {int(year) for year in _FULL_YEAR_RE.findall(text)}
    if not years:
        return None
    needle = normalize_liturgical_phrase(text)
    weeks = [int(match.group(1)) for match in _ORDINARY_SUNDAY_RE.finditer(needle)]
    if not weeks:
        return None
    found: list[date] = []
    for number in weeks:
        phrase = f"{number} Sunday in Ordinary Time"
        for year in years:
            parsed = liturgical_date_from_text(phrase, year)
            if parsed is not None:
                found.append(parsed)
    return _pick_in_week(found, target)


def masthead_issue_date(text: str, target: date) -> date | None:
    """This week's date from a masthead line: a liturgical Sunday name plus a printed year.

    Cherry Orchard's front page reads "6th November 2026, Second Sunday of Advent" (month typo)
    and also has a lottery line "Sunday 29th Nov 2026" and a collection date. The liturgical
    name names the real Sunday (06/12/2026); body notices must not decide the issue date.
    Only a masthead that falls inside the harvest week is returned.
    """
    from .liturgical import liturgical_date_from_text

    lines = _without_issue_notices(_nonempty_text_lines(text)[:60])
    for line in lines:  # name and year must be on the same line
        flat = " ".join(line.split())
        if len(flat) > 160 or not _LITURGICAL_MASTHEAD_RE.search(flat):
            continue
        if _ADJACENT_BODY_PARAGRAPH_RE.search(flat):
            continue
        years = [int(y) for y in _FULL_YEAR_RE.findall(flat)]
        if not years:
            continue
        for year in years:
            parsed = liturgical_date_from_text(flat, year)
            if parsed is not None and _pick_in_week([parsed], target) is not None:
                return parsed
    return None


def _palmerstown_weekend_issue(pages: list[str]) -> date | None:
    """Read St Philomena's first schedule weekend, anchored by its dated collection."""
    if len(pages) < 2:
        return None
    front = [" ".join(line.split()).casefold() for line in _nonempty_text_lines(pages[0])[:8]]
    if front[:3] != ["parish bulletin", "the parish of st philomena", "palmerstown"]:
        return None
    body = pages[1]
    collections = re.findall(
        r"^Sunday,?[ \t]+(\d{1,2}-[A-Za-z]{3}-\d{2})[ \t]+€",
        body, re.I | re.M,
    )
    if not collections or len(set(map(str.casefold, collections))) != 1:
        return None
    try:
        collection = datetime.strptime(collections[0], "%d-%b-%y").date()
    except ValueError:
        return None
    if collection.weekday() != 6:
        return None
    schedule = re.findall(
        r"^(Saturday|Sunday),[ \t]+(\d{1,2})[ \t]+([A-Za-z]{3})"
        r"[ \t]+\d{1,2}(?:[.:]\d{2})?[ \t]*(?:am|pm)\b",
        body, re.I | re.M,
    )
    issue = collection + timedelta(days=7)
    vigil = issue - timedelta(days=1)
    expected = [("saturday", vigil.day, vigil.strftime("%b").lower()),
                ("sunday", issue.day, issue.strftime("%b").lower())]
    first = [(day.lower(), int(number), month.lower()) for day, number, month in schedule[:2]]
    return issue if first == expected else None


_CHURCH_HEADING_FILLER_RE = re.compile(
    r"(?i)\b(?:\d+(?:st|nd|rd|th|h|ú)?|20\d\d|sun(?:day)?s?|sat(?:urday)?|weekend|week|beginning|ending|of|in|the|and|to|for"
    r"|year|cycle|[abc]|i{1,3}|psalter|time|season|ordinary|advent|christmas|lent|easter|parish(?:es)?|news|newsletter|bulletin"
    r"|no|vol(?:ume)?|issue|jan\w*|feb\w*|mar(?:ch)?|apr\w*|may|june?|july?|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*)\b"
)
_CHURCH_NOTICE_RE = re.compile(
    r"(?i)\b(?:next|last|will|on\s+the|collection|draw|tradition|carol|concert|anniversar\w*|baptisms?\s+(?:on|take)|we|our\s+first"
    r"|is|are|was|has|be|celebrat\w*|mass(?:es)?|vigil|readings?|rota|ministers?|readers?)\b"
    r"|\b\d{1,2}[.:]\d{2}\b|\b\d{1,2}\s*(?:am|pm|noon)\b"
)


def church_sunday_on_page(page: str, target: date) -> tuple[date | None, str]:
    """Is the church Sunday printed as a heading on this page the harvest Sunday?

    Returns (target, "church_name") only when a heading names this church Sunday, no
    heading names a different one, and the title itself rules out another year: it
    prints this year, or the right reading year (A, B or C) with this weekend's
    date. The name alone comes round every year. "church_name" is never strong
    enough to overrule a source dated in another week.
    (None, "other") when the headings name only a different Sunday, (None, "ahead")
    when they name only one of the next two. (None, "") when the page does not say. A Sunday mentioned inside a sentence is ignored.
    """
    from .liturgical import (
        church_sundays_named, cycle_letters_named, is_church_sunday, liturgical_cycle_letter,
    )

    lines = [" ".join(line.split()) for line in _nonempty_text_lines(page)]
    this_week: list[int] = []
    other = ahead = False
    for i, line in enumerate(lines):
        named = church_sundays_named(line)
        if not named or len(line) > 140 or _CHURCH_NOTICE_RE.search(line):
            continue
        # "Holy Family" is a church's name, and next week's feast is announced a
        # week early (Blackrock, 20/12/2026). A feast counts only with its year.
        if all(season == "feast" for season, _ in named) and not (
            _FULL_YEAR_RE.search(line) or cycle_letters_named(line)
        ):
            continue
        if len(re.findall(r"[^\W\d_]{2,}", _CHURCH_HEADING_FILLER_RE.sub(" ", line))) > 6:
            continue
        if any(is_church_sunday(item, target) for item in named):
            this_week.append(i)
        elif not any(is_church_sunday(item, target + timedelta(days=7 * n)) for item in named for n in (1, 2)):
            other = True  # not one of the next two Sundays, which a current paper announces
        elif all(season != "feast" for season, _ in named):
            ahead = True
    if not this_week:
        return None, "other" if other else "ahead" if ahead else ""
    if other:
        return None, ""  # the page names two Sundays: it proves neither
    letter = liturgical_cycle_letter(target)
    this_weekend = {(day.day, day.strftime("%b").lower()) for day in (target - timedelta(days=1), target)}
    for i in this_week:
        # The title block: the line with the name, and the lines beside it that
        # hold nothing but a date, a year or a reading year. "Carol Service 19th
        # December" or "envelopes for 2026" beside it says nothing about the issue.
        title = [lines[i]] + [
            line for line in lines[max(0, i - 2):i] + lines[i + 1:i + 3]
            if not re.search(r"[^\W\d_]{2,}", _CHURCH_HEADING_FILLER_RE.sub(" ", line))
        ]
        block = " \n ".join(title)
        years = {int(year) for year in _FULL_YEAR_RE.findall(block)}
        letters = cycle_letters_named(lines[i]) | cycle_letters_named(
            " \n ".join(line for line in title[1:] if re.search(r"(?i)\b(?:year|cycle)\b", line)))
        days = {(int(a or d), (b or c)[:3].lower()) for a, b, c, d in _DAY_AND_MONTH_RE.findall(block)}
        near = " \n ".join(lines[max(0, i - 2):i + 3])
        near_years = {int(year) for year in _FULL_YEAR_RE.findall(near)}
        if (years and target.year not in years) or (letters and letter not in letters):
            continue
        # Four Derry parishes printed "Third Sunday of Advent, Year B, 6th December
        # 2026" (06/12/2026). A day in the title that is not this weekend wins.
        if days and not days & this_weekend:
            continue
        if any(int(year) == target.year for year in _TITLE_YEAR_RE.findall(block)):
            return target, "church_name"
        # Year B comes round every three years, so it needs this weekend's date too.
        if letters and days and not (near_years and target.year not in near_years):
            return target, "church_name"
    return None, ""


# A year that belongs to a date or to the church Sunday, not "envelopes for 2026".
_TITLE_YEAR_RE = re.compile(
    rf"(?i)(?:\b(?:{_MONTH_WORDS})|\b(?:advent|christmas|lent|easter|time|sunday)|\b(?:year|cycle)\s+[abc]|\([abc]\)"
    r"|\d{1,2}[./-]\d{1,2}[./-]|\d(?:st|nd|rd|th)?)[\s,.:()\u2013-]*(20\d{2})\b"
)


def _dated_this_weekend(page: str, target: date) -> bool:
    """True when the page prints this Saturday's or Sunday's date anywhere."""
    text = " ".join(page.split())
    months = {name[:3].lower(): number for number, name in enumerate(_MONTH_WORDS.split("|")[:12], start=1)}
    weekend = {(day.day, day.month) for day in (target - timedelta(days=1), target)}
    dated = {(int(a or d), months[(b or c)[:3].lower()]) for a, b, c, d in _DAY_AND_MONTH_RE.findall(text)}
    # "19th/20th December": the first day has no month of its own.
    dated |= {(int(a), months[b[:3].lower()]) for a, b in re.findall(
        rf"(?i)\b(\d{{1,2}})(?:st|nd|rd|th)?\s*(?:/|&|and|-|\u2013)\s*\d{{1,2}}(?:st|nd|rd|th)?\s+({_MONTH_WORDS})\b", text)}
    dated |= {(int(a), int(b)) for a, b in re.findall(r"\b(\d{1,2})[./-](\d{1,2})[./-](?:20)?\d{2}\b", text)}
    # "Sunday 20th 10am" in a monthly issue. Not "Sat 19.00" and not "Sunday 20th September".
    bare = {int(day) for day in re.findall(
        rf"(?i)\b(?:sat|sun)(?:urday|day)?\.?,?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?![.:]\d)(?!\s*(?:am|pm|{_MONTH_WORDS})\b)",
        text)}
    # "Sunday the 20th", "20th - 10am Mass": a day with no month beside it.
    bare |= {int(day) for day in re.findall(
        rf"(?i)\b(\d{{1,2}})(?:st|nd|rd|th)\b(?!\s*(?:of\s+)?(?:{_MONTH_WORDS}|sun|week|anniv|birthday)\w*)", text)}
    return bool(dated & weekend or bare & {day for day, _ in weekend})


def church_sunday_refusal(page: str, target: date) -> str:
    """Why the church calendar shows this front page is not the harvest Sunday's paper, or "".

    Killimor's paper on the site for 20/12/2026 read "Sat 16th/Sun 17th December,
    Third Sunday of Advent": the 2023 issue. In 2026, 17 December is a Thursday.
    Refused when the only church Sunday in the headings is a different one and either
    (a) the "Sunday" printed beside it is not a Sunday this year, or
    (b) nothing on the page is dated this weekend.
    A paper dated this weekend with last week's name left in (Rivermount,
    "December 20th 2026, 3rd Sunday Advent") is kept.
    """
    if church_sunday_on_page(page, target)[1] != "other":
        return ""
    from .liturgical import church_sundays_named

    lines = [" ".join(line.split()) for line in _nonempty_text_lines(page)]
    months = {name[:3].lower(): number for number, name in enumerate(_MONTH_WORDS.split("|")[:12], start=1)}
    for line in lines[:40]:
        if not church_sundays_named(line) or len(line) > 140:
            continue
        for match in _SUNDAY_DAY_MONTH_RE.finditer(line):
            try:
                printed = date(target.year, months[match[2][:3].lower()], int(match[1]))
            except ValueError:
                continue
            if printed.weekday() != 6 and not _FULL_YEAR_RE.search(line):
                return f"church Sunday beside Sunday {printed.day}/{printed.month}, which is not a Sunday in {target.year}"
    if not _dated_this_weekend(page, target):
        return "names a different church Sunday and nothing is dated this weekend"
    return ""


_SUNDAY_DAY_MONTH_RE = re.compile(
    rf"(?i)\bsun(?:day)?\.?,?\s+(\d{{1,2}})\s*(?:st|nd|rd|th)?\s*(?:of\s+)?({_MONTH_WORDS})\b"
)
_DAY_AND_MONTH_RE = re.compile(
    rf"(?i)(?<![.\w])(?:(\d{{1,2}})\s*(?:st|nd|rd|th)?\s*(?:of\s+)?({_MONTH_WORDS})(?!\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+20\d\d)|({_MONTH_WORDS})\s+(\d{{1,2}})(?:st|nd|rd|th)?)(?![^\W_])"
)


def issue_date_from_pages(
    pages: list[str],
    target: date,
    *,
    url: str | None = None,
) -> tuple[date | None, str]:
    """Issue date for one saved bulletin, in the agreed order.

    1. Front page, this week.
    2. Later pages, this week, only when the front page has no issue date.
       An issue date already on the front page and outside this week stays
       the fact. A later Mass time does not replace it.
    3. The file URL, when the PDF text has no issue date and the existing
       parser reads a date inside this week. 09-11-08.pdf stays 2009-11-08.
    4. Liturgical name plus the year printed on that same page.
    Returns (None, "front_outside") when the front page is dated outside
    this week, so the caller does not keep looking.
    A this-week file name still wins when the front page only has a leftover
    date older than last Sunday (Cathedral 8th November.pdf with
    week beginning 25 October). Last Sunday's own paper (1 November when
    harvest Sunday is 8 November) still stays out.
    """
    pages = [whole_week_is_its_sunday(page, target) for page in pages]
    front = pages[0] if pages else ""
    finglas_issue = greater_finglas_issue_date(front)
    if finglas_issue is not None:
        return (finglas_issue, "front_page") if finglas_issue == target else (None, "front_outside")
    front_dates = _front_page_issue_dates(front)
    in_week = _pick_in_week(front_dates, target)
    if in_week is not None:
        return in_week, "front_page"
    masthead = masthead_issue_date(front, target)
    if masthead is not None:
        return masthead, "masthead"
    if front_dates:
        if url:
            parsed = extract_bulletin_date(url)
            url_in_week = (
                _pick_in_week([parsed], target) if parsed is not None else None
            )
            last_sunday = target - timedelta(days=7)
            if url_in_week is not None and all(
                item < last_sunday for item in front_dates
            ):
                return url_in_week, "url"
        return None, "front_outside"
    palmerstown_issue = _palmerstown_weekend_issue(pages)
    if palmerstown_issue is not None:
        if _pick_in_week([palmerstown_issue], target):
            return palmerstown_issue, "later_page"
        return None, "front_outside"
    for page in pages[1:]:
        later = _pick_in_week(_later_page_issue_dates(page), target)
        if later is not None:
            return later, "later_page"
    if url:
        parsed = extract_bulletin_date(url)
        if parsed is not None and _pick_in_week([parsed], target) is not None:
            return parsed, "url"
    for page in pages:
        liturgical = _liturgical_date_in_week(page, target)
        if liturgical is not None:
            return liturgical, "liturgical"
    found, way = church_sunday_on_page(front, target)
    if found is not None and file_name_dated_elsewhere(url, target):
        return None, ""
    return found, way


def file_name_dated_elsewhere(url: str | None, target: date) -> bool:
    """True when the file's own name (not its upload folder) carries a full date from another week."""
    from .utils import extract_date_from_string

    path = unquote(urlparse(str(url or "")).path)
    name = path.rsplit("/", 1)[-1]
    named = extract_date_from_string(name) if name else None
    if wrong_year_slip(name, target):
        return False
    if named is not None and re.search(r"(?<!\d)\d{6}(?!\d)", name):
        named = extract_date_from_string(path)  # the folder settles 261220 (year first)
    return named is not None and abs((named - target).days) > 6


def _pdf_page_texts(reader: object, max_pages: int | None, source: Path | bytes | None = None) -> list[str]:
    pages = getattr(reader, "pages", [])
    chosen = pages if max_pages is None else pages[:max_pages]
    chunks: list[str] = []
    failed = []
    for index, page in enumerate(chosen):
        try:
            chunks.append(page.extract_text() or "")
        except Exception:
            failed.append(index)
            chunks.append("")
    retry = set(failed) | {i for i, text in enumerate(chunks) if "Ø" in text}
    if retry and source is not None:
        # Keep the original reading order and corroborate the affected words.
        try:
            import pymupdf

            with (pymupdf.open(stream=source, filetype="pdf") if isinstance(source, bytes) else pymupdf.open(source)) as doc:
                for index in sorted(retry):
                    try:
                        independent = doc[index].get_text()
                    except (RuntimeError, ValueError, IndexError):
                        continue
                    if index in failed:
                        chunks[index] = independent
                    else:
                        chunks[index] = restore_verified_fadas(chunks[index], independent)
        except (ImportError, OSError, RuntimeError, ValueError):
            pass
    return chunks


def _ocr_first_page_text(path: Path) -> str:
    """First page only, and only when the tesseract binary is on PATH."""
    import shutil

    if shutil.which("tesseract") is None:
        return ""
    try:
        from ocr.sparse_page_ocr import ocr_pdf_page_lines

        lines = ocr_pdf_page_lines(path, 0)
    except Exception:
        return ""
    return "\n".join(lines or [])


def church_calendar_refusal(path: Path, target: date) -> str:
    """church_sunday_refusal for a saved PDF; a picture's first page is read with the free local reader."""
    pages = read_pdf_page_texts(path, max_pages=1)
    front = pages[0] if pages else ""
    if not front.strip():
        front = _ocr_first_page_text(path)
    return church_sunday_refusal(front, target) if front.strip() else ""


def saved_bulletin_issue_date(
    path: Path,
    *,
    target: date | None = None,
    url: str | None = None,
) -> tuple[date | None, str]:
    """Date a saved PDF. The second value names which way fired.

    Image-only PDFs are OCR'd on the first page when tesseract is installed.
    A date from that OCR text is kept only when it falls inside the harvest week.
    No paid API and no Gemini call.
    """
    if target is None:
        text = read_pdf_text_head(path, max_pages=2)
        if not text.strip():
            return None, ""
        found = _date_from_pdf_text(text, None)
        return found, "legacy" if found is not None else ""
    pages = read_pdf_page_texts(path)
    if any(page.strip() for page in pages) and weighed_as_this_week(pages, target, url)[0]:
        return target, "weighed"
    found, way = issue_date_from_pages(pages, target, url=url)
    if found is not None or way == "front_outside":
        return found, way
    if any(page.strip() for page in pages):
        return None, ""
    ocr_text = _ocr_first_page_text(path)
    if not ocr_text.strip():
        return None, ""
    if weighed_as_this_week([ocr_text], target, url)[0]:
        return target, "weighed"
    ocr_found, ocr_way = issue_date_from_pages([ocr_text], target, url=None)
    if ocr_way == "church_name":
        return (None, "") if file_name_dated_elsewhere(url, target) else (ocr_found, ocr_way)
    if ocr_found is not None and ocr_way in {"front_page", "liturgical"}:
        return ocr_found, "ocr"
    return None, ""


def _date_from_pdf_text(text: str, target: date | None) -> date | None:
    if target is not None:
        hit = front_page_issue_date(text, target)
        if hit is not None:
            return hit
    found = extract_bulletin_date_from_text(text)
    if found is None or target is None:
        return found
    week_start, week_end = week_window(target)
    if week_start <= found <= week_end:
        return found
    return None


def heading_date_in_pdf_bytes(
    data: bytes,
    *,
    max_pages: int = 2,
    target: date | None = None,
    url: str | None = None,
) -> date | None:
    """Date from the heading text inside a PDF. Empty when the PDF is a photo scan.

    Photo scans have no embedded text. This does not invent a date from a
    memorial line. The caller decides whether the date is this Sunday.
    With a harvest Sunday, later pages, the URL, and a liturgical name are
    read the same way as a file on disk. Bytes are not sent to OCR.
    """
    if not data or not data.startswith(b"%PDF"):
        return None
    try:
        from io import BytesIO

        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data))
    except Exception:
        return None
    if target is None:
        return _date_from_pdf_text("\n".join(_pdf_page_texts(reader, max_pages, data)), None)
    found, _way = issue_date_from_pages(
        _pdf_page_texts(reader, None, data),
        target,
        url=url,
    )
    return found


def read_pdf_page_texts(path: Path, max_pages: int | None = None) -> list[str]:
    """Embedded text of each page, in order. Empty when the PDF cannot be read."""
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
    except Exception:
        return []
    return _pdf_page_texts(reader, max_pages, path)


def heading_date_in_pdf(
    path: Path,
    *,
    target: date | None = None,
    url: str | None = None,
) -> date | None:
    """Date from a PDF already saved on disk.

    With a harvest Sunday this is the shared reader: front page, later pages,
    the file URL, the liturgical name, then first-page OCR when the PDF has
    no embedded text.
    """
    found, _way = saved_bulletin_issue_date(path, target=target, url=url)
    return found


def read_pdf_text_head(path: Path, max_pages: int = 4) -> str:
    """Embedded PDF text from the first pages (same text born-digital OCR sees).

    Uses pypdf, which requirements.txt installs (GAMEPLAN 19, 02/12/2026:
    PyPDF2 is retired). Importing a PDF library CI did not install once
    returned empty text and let Ardara/Attymass skip the stale gate.
    """
    return "\n".join(read_pdf_page_texts(path, max_pages))


def verdict_from_ancient_body_years(
    text: str, target: date
) -> FreshnessVerdict | None:
    """Stale when the PDF only mentions years far behind the harvest year.

    Does not invent a week stamp from story text. Requires at least two year
    hits and no year in target.year-1 .. future, so a current bulletin that
    mentions an old fundraising year plus 2026 stays unknown/fresh elsewhere.
    """
    years = [int(match) for match in _BODY_YEAR_RE.findall(text or "")]
    if len(years) < 2:
        return None
    newest = max(years)
    if newest >= target.year - 1:
        return None
    if newest > target.year - _ANCIENT_BODY_YEAR_GAP:
        return None
    extracted = date(newest, 12, 31)
    return FreshnessVerdict(
        status="stale",
        extracted_date=extracted,
        reason="body_years_only_ancient",
        days_from_target=(extracted - target).days,
    )


def printed_year_typo_date(printed: date, target: date, *, url: str | None, text: str) -> date | None:
    """This Sunday's date when the printed issue date is last year's by a typo.

    Ballymoney printed "29th November 2025 First Sunday of Advent" on its
    29/11/2026 newsletter (template not updated). Accept the corrected date
    only when ALL hold, so a genuinely old bulletin never passes:
      - the printed date is exactly one year before a day in this harvest week;
      - the file's own address is dated in this harvest week;
      - the newsletter mentions this year somewhere else.
    """
    if url is None or printed.year != target.year - 1:
        return None
    try:
        corrected = printed.replace(year=target.year)
    except ValueError:  # 29 February
        return None
    start, end = week_window(target)
    if not (start <= corrected <= end):
        return None
    url_date = extract_bulletin_date(url)
    if url_date is None or not (start <= url_date <= end):
        return None
    if str(target.year) not in (text or ""):
        return None
    return corrected


def pdf_body_heading_verdict(
    path: Path, target: date, url: str | None = None
) -> FreshnessVerdict | None:
    """Newest heading date in the PDF, or an ancient-years stale verdict."""
    text = whole_week_is_its_sunday(read_pdf_text_head(path), target)
    if not text.strip():
        return None
    # Page by page: Murragh's later pages (20/12/2026) name other Sundays; the first two decide.
    if weighed_as_this_week(read_pdf_page_texts(path, 2), target, url)[0]:
        return FreshnessVerdict(status="fresh", extracted_date=target, reason="whole_paper_weighed", days_from_target=0)
    finglas_issue = greater_finglas_issue_date(text)
    if finglas_issue is not None:
        return verdict_for_extracted_date(finglas_issue, target)
    # 07/12/2026 Dunboyne: a "13 February 2027" event heading was the newest
    # date, so the 06/12 paper was refused as next year's. A heading weeks
    # after the harvest Sunday is a notice, not the issue date.
    # 08/12/2026 Cherry Orchard: masthead "6th November 2026, Second Sunday of Advent" (month
    # typo) read as 06/11. The liturgical Sunday in the masthead names the real week.
    masthead = masthead_issue_date(text, target)
    if masthead is not None:
        return FreshnessVerdict(
            status="fresh",
            extracted_date=masthead,
            reason="masthead_liturgical_sunday",
            days_from_target=(masthead - target).days,
        )
    dates = [d for d in heading_dates_in_text(text) if d <= target + timedelta(days=14)]
    if dates:
        newest = max(dates)
        corrected = printed_year_typo_date(newest, target, url=url, text=text)
        if corrected is not None:
            return FreshnessVerdict(
                status="fresh",
                extracted_date=corrected,
                reason="printed_year_typo_previous_year",
                days_from_target=(corrected - target).days,
            )
        return verdict_for_extracted_date(newest, target)
    return verdict_from_ancient_body_years(text, target)


def pdf_body_stale_verdict(path: Path, target: date) -> FreshnessVerdict | None:
    """Return stale when PDF heading or ancient-only years prove the file is old.

    Harvest-time referee uses embedded PDF text here — the same characters a
    later OCR pass would read on born-digital pages. Vision OCR still runs
    after the mega for image-only scans; those stay unknown until a heading
    date appears.
    """
    verdict = pdf_body_heading_verdict(path, target)
    if verdict is not None and verdict.status == "stale":
        return verdict
    return None


def issue_date_verdict(
    url_verdict: FreshnessVerdict,
    body_verdict: FreshnessVerdict | None,
) -> FreshnessVerdict:
    """Pick the issue date. An older date inside the PDF does not replace the link.

    Inver's file is named 3–4 October 2026. The PDF text also contains
    2 May 2011. That inside date must not become the bulletin date.
    A this-week heading inside the PDF still counts: a later line that says
    11 October beats an earlier "week beginning 27 September".
    """
    if body_verdict is None:
        return url_verdict
    if body_verdict.status != "stale":
        # A this-week heading beats an older date on the link.
        # An undated link stays unknown — do not invent "fresh".
        # A later notice (14 December inside an 18 October file) does not
        # replace a file name that is already this Sunday.
        if url_verdict.extracted_date is not None:
            body_date = body_verdict.extracted_date
            if (
                url_verdict.status == "fresh"
                and body_date is not None
                and body_date > url_verdict.extracted_date
            ):
                # A later notice must not replace this Sunday's filename.
                # A this-Sunday heading still beats a previous-Sunday filename.
                if (
                    url_verdict.reason == "previous_sunday_still_current"
                    and body_verdict.status == "fresh"
                ):
                    return body_verdict
                return url_verdict
            return body_verdict
        return url_verdict
    url_date = url_verdict.extracted_date
    body_date = body_verdict.extracted_date
    if url_date is not None and body_date is not None and body_date < url_date:
        return url_verdict
    if (
        url_verdict.status == "fresh"
        and url_date is not None
        and body_date is not None
        and body_date > url_date
        and body_verdict.reason == "date_ahead_of_target"
    ):
        return url_verdict
    return body_verdict


def _printed_issue_stamp_dates(text: str) -> list[date]:
    """Dates on issue lines (All Saints, week beginning, Sunday date, newsletter).

    A memorial, a cemetery notice, or a bare "2 May 2011" inside the file
    is not an issue line. No line means no date. This does not fill in the
    harvest Sunday.
    """
    from ocr.bulletin_layout import (
        _SPACE_RE,
        _date_on_issue_line,
        _line_is_issue_stamp,
    )

    finglas_issue = greater_finglas_issue_date(text)
    if finglas_issue is not None:
        return [finglas_issue]
    found: list[date] = []
    seen: set[date] = set()
    lines = [
        _SPACE_RE.sub(" ", line).strip()
        for line in (text or "").splitlines()
        if line.strip()
    ]
    for line in lines:
        if not _line_is_issue_stamp(line):
            continue
        parsed = _date_on_issue_line(line)
        if parsed is None or parsed in seen:
            continue
        seen.add(parsed)
        found.append(parsed)
    return found


def text_date_before_harvest_week(text: str, target: date) -> date | None:
    """Issue date that is before this harvest week, or None.

    The week is the harvest Sunday and the six days before it. For Sunday
    08/11/2026 the week starts on 02/11/2026, so 01/11/2026 is before it.
    A this-week issue line on the same page keeps the paper. No issue date
    returns None, and None is not the harvest Sunday.
    """
    dates = _printed_issue_stamp_dates(text)
    if not dates:
        return None
    if masthead_issue_date(text, target) is not None:
        return None  # the masthead names this week; a body notice date does not
    if any(verdict_for_extracted_date(item, target).status == "fresh" for item in dates):
        return None
    start, _end = week_window(target)
    before = [item for item in dates if item < start]
    if not before:
        return None
    return max(before)


def pdf_date_before_harvest_week(path: Path, target: date, url: str | None = None) -> date | None:
    """Own printed date when this PDF must stay out of the collated book.

    The front page decides. A later page does not replace a front page that
    is already dated before this week. When the front page has no issue
    date, a later page can still show that the paper is old. No printed
    date returns None. The harvest Sunday is not used; the file name only helps weigh the paper.
    """
    try:
        pages = read_pdf_page_texts(Path(path), max_pages=4)
    except OSError:
        return None
    if not pages or not any(page.strip() for page in pages):
        return None
    if weighed_as_this_week(pages, target, url)[0]:
        return None
    front = text_date_before_harvest_week(pages[0], target)
    if front is not None:
        return front
    if _printed_issue_stamp_dates(pages[0]):
        # Front page already has a this-week (or later) issue date.
        return None
    for page in pages[1:]:
        found = text_date_before_harvest_week(page, target)
        if found is not None:
            return found
        if _printed_issue_stamp_dates(page):
            return None
    return None


_CACHE_BUSTER_QUERY_KEYS = {
    "t",
    "v",
    "ver",
    "version",
    "cb",
    "cache",
    "cachebust",
    "timestamp",
    "ts",
    "_",
    "nocache",
    "rnd",
    "random",
    "r",
    "time",
}


def canonical_bulletin_url(url: str | None) -> str:
    """Compare form of a bulletin URL: unquoted, no cache-buster query, lower path."""
    raw = unquote(str(url or "")).strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    kept = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if key.lower() not in _CACHE_BUSTER_QUERY_KEYS
        and not key.lower().startswith("utm_")
    ]
    path = parsed.path.rstrip("/").lower()
    return urlunparse(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            path,
            parsed.params,
            urlencode(kept, doseq=True),
            "",
        )
    )


def bulletin_url_changed(previous: str | None, current: str | None) -> bool:
    """True when both URLs exist and their canonical forms differ."""
    prev = str(previous or "").strip()
    curr = str(current or "").strip()
    if not prev or not curr:
        return False
    return canonical_bulletin_url(prev) != canonical_bulletin_url(curr)


def _parish_status_row(key: str, status_path: Path | None = None) -> dict | None:
    path = Path(status_path) if status_path is not None else PARISH_STATUS_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError, json.JSONDecodeError):
        return None
    parishes = data.get("parishes") if isinstance(data, dict) else None
    if not isinstance(parishes, dict):
        return None
    row = parishes.get(str(key or "").strip())
    return row if isinstance(row, dict) else None


def pdf_sha256(path: Path) -> str | None:
    """Fingerprint the saved PDF without loading the entire file into memory."""
    try:
        with path.open("rb") as pdf:
            return hashlib.file_digest(pdf, "sha256").hexdigest()
    except OSError:
        return None


def pdf_text_sha256(path: Path) -> str | None:
    """Fingerprint substantive embedded text, ignoring whitespace and PDF metadata."""
    text = " ".join(unicodedata.normalize("NFC", " ".join(read_pdf_page_texts(path))).split())
    if len(text) < 200 or len(text.split()) < 30:
        return None
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def previous_harvest_url(key: str, status_path: Path | None = None) -> str:
    """Last harvest's saved URL for this parish. Empty when missing or first harvest."""
    row = _parish_status_row(key, status_path=status_path)
    if row is None:
        return ""
    return str(row.get("url") or "").strip()


def previous_harvest_file_bytes(key: str, status_path: Path | None = None) -> int | None:
    """Last harvest's saved PDF size. None when missing or first harvest."""
    row = _parish_status_row(key, status_path=status_path)
    if row is None:
        return None
    raw = row.get("file_bytes")
    if raw is None or raw == "":
        return None
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return None
    if value < 0:
        return None
    return value


def bulletin_size_changed(
    previous_bytes: int | None, current_bytes: int | None
) -> bool:
    """True when integer KB (file_bytes // 1024) differs. Missing size is not a signal."""
    if previous_bytes is None or current_bytes is None:
        return False
    try:
        previous_kb = int(previous_bytes) // 1024
        current_kb = int(current_bytes) // 1024
    except (TypeError, ValueError):
        return False
    return previous_kb != current_kb


def _pdf_file_bytes(path: Path | None) -> int | None:
    if path is None:
        return None
    try:
        file_path = Path(path)
        if file_path.is_file():
            return int(file_path.stat().st_size)
    except OSError:
        return None
    return None


def _this_week_url_or_unknown(
    verdict: FreshnessVerdict, target: date
) -> FreshnessVerdict:
    """Keep a parseable in-week URL date. Never stamp harvest Sunday."""
    extracted = verdict.extracted_date
    if extracted is not None:
        week_start, week_end = week_window(target)
        # Changed bytes or a different link are reasons to inspect, not to
        # drop a known wrong-week date (including next Sunday's midweek).
        if verdict.status == "stale":
            return verdict
        if week_start <= extracted <= week_end or verdict.status == "fresh":
            return verdict
    if verdict.status == "unknown":
        return verdict
    return FreshnessVerdict(status="unknown", reason="no_date_in_url")


def _heading_date_before_harvest_week(
    body_verdict: FreshnessVerdict | None, target: date
) -> bool:
    if body_verdict is None or body_verdict.status != "stale":
        return False
    extracted = body_verdict.extracted_date
    if extracted is None:
        return False
    start, _end = week_window(target)
    return extracted < start


def _issue_schedule_covers_target_sunday(
    path: Path, target: date, issue_date: date | None
) -> bool:
    """Prove a Sunday bulletin covers the target Sunday with its printed schedule.

    Parishes may date a bulletin at either end of a weekly range. A bulletin
    dated within seven days of the target is current only when the PDF explicitly
    pairs the target date with Sunday and a Mass time. Textless scans are checked
    with local Tesseract using the same strict wording check as born-digital PDFs.
    """
    if (
        target.weekday() != 6
        or issue_date is None
        or abs((issue_date - target).days) > 7
    ):
        return False
    pages = read_pdf_page_texts(path, max_pages=8)
    if not pages:
        pages = [read_pdf_text_head(path, max_pages=8)]
    schedule_pages: list[str] = []
    try:
        import shutil
        if shutil.which("tesseract"):
            from ocr.sparse_page_ocr import ocr_pdf_page_lines

            for index, page_text in enumerate(pages[:8]):
                if page_text.strip():
                    schedule_pages.append(page_text)
                else:
                    try:
                        schedule_pages.append("\\n".join(ocr_pdf_page_lines(path, index)))
                    except Exception:
                        schedule_pages.append("")
        else:
            schedule_pages = list(pages[:8])
    except Exception:
        schedule_pages = list(pages[:8])
    text = " ".join(
        unicodedata.normalize("NFKC", " ".join(schedule_pages))
        .lower()
        .split()
    )
    day = target.day
    day_token = rf"{day}(?:st|nd|rd|th)?"
    month = target.strftime("%B").lower()
    month_token = rf"(?:{month}|{month[:3]})"
    weekday = r"sun(?:day)?"
    time = (
        r"(?:\b(?:[01]?\d|2[0-3])(?:[:.]\d{2})?\s*[ap]\.?m\.?\b"
        r"|\b(?:[01]?\d|2[0-3]):[0-5]\d\b|\bnoon\b)"
    )
    word_date = (
        rf"(?:\b{weekday}\b.{{0,16}}\b{day_token}\s+{month_token}\b"
        rf"|\b{day_token}\s+{month_token}\b.{{0,16}}\b{weekday}\b)"
        rf"(?P<lead_in>.{{0,24}}?){time}"
    )
    numeric_date = target.strftime("%d/%m/%Y")
    numeric_date_alt = target.strftime("%d-%m-%Y")
    numeric = (
        rf"(?:\b{weekday}\b.{{0,16}}\b{re.escape(numeric_date)}\b"
        rf"|\b{re.escape(numeric_date)}\b.{{0,16}}\b{weekday}\b"
        rf"|\b{weekday}\b.{{0,16}}\b{re.escape(numeric_date_alt)}\b"
        rf"|\b{re.escape(numeric_date_alt)}\b.{{0,16}}\b{weekday}\b)"
        rf"(?P<lead_in>.{{0,24}}?){time}"
    )
    # Tabular parish schedules often put the Mass intention and church
    # between the date and time columns (for example, "Sun 22nd | Pat
    # Gillespie, Teelin | 10.00a.m. | Carrick"). The issue date is already
    # constrained to within one week, and the date/time must remain within a
    # single schedule row's short text span.
    day_schedule = (
        rf"(?:\b{weekday}\b.{{0,10}}\b{day_token}\b"
        rf"|\b{day_token}\b.{{0,10}}\b{weekday}\b)"
        rf"(?P<lead_in>.{{0,120}}?){time}"
    )
    # A notice such as "Cemetery prayers after 11.15am Mass" cites a
    # time without giving the Sunday Mass timetable.
    relative_time = re.compile(r"\b(?:after|before|following)\s+(?:the\s+)?$")
    return any(
        not relative_time.search(match["lead_in"])
        for pattern in (word_date, numeric, day_schedule)
        for match in re.finditer(pattern, text)
    )


def _first_seen_late_in_prior_week(
    previous: dict, previous_week: date | None, target: date
) -> bool:
    """The "last week's" file first appeared on Friday or later of that week.

    Then it is this Sunday's paper posted early (Kilbarron, Friday 04/12),
    not a leftover: an "unchanged since last week" refusal would be wrong.
    """
    seen = _parse_iso_date(previous.get("last_pdf_first_seen"))
    return (
        seen is not None
        and previous_week is not None
        and previous_week == target - timedelta(days=7)
        and previous_week + timedelta(days=5) <= seen <= target
    )


def in_the_christmas_break(sunday: date) -> bool:
    """The Sundays from St Stephen's Day to 5 January: most parishes bring out one paper before Christmas for all of them."""
    return (sunday.month, sunday.day) >= (12, 26) or (sunday.month, sunday.day) <= (1, 5)


def _an_earlier_weeks_file(path: Path, url: str, previous: dict, target: date) -> bool:
    """True for a file we already had by the Wednesday before this Sunday: a new name does not make it this week's.

    Moville put its paper of 13/12/2026 online again as 201226.pdf, and it went up as the paper of the 20th. Only a paper
    that is dated this Sunday on its front, or says there or in its name that it is for this Sunday too, stays. In the
    Christmas break the last paper is still the parish's newest when it gives this Sunday's Masses.
    """
    seen = _parse_iso_date(previous.get("last_pdf_first_seen"))
    if seen is None or seen > target - timedelta(days=4):
        return False
    if pdf_sha256(path) != previous.get("last_pdf_sha256") and (
        not previous.get("last_pdf_text_sha256") or pdf_text_sha256(path) != previous["last_pdf_text_sha256"]
    ):
        return False
    printed, way = saved_bulletin_issue_date(path, target=target)
    if printed == target and way in {"front_page", "masthead", "weighed", "liturgical", "church_name", "ocr"}:
        return False
    if in_the_christmas_break(target) and _issue_schedule_covers_target_sunday(path, target, target - timedelta(days=7)):
        return False
    top = _nonempty_text_lines("\n".join(read_pdf_page_texts(path, 1)))[:12]
    return not any(range_covering_target(words, target) for words in [url.rsplit("/", 1)[-1], *top])


def _publisher_scan_masthead_date(path: Path, url: str) -> date | None:
    """Read a standalone front-page date on our stable publisher-upload URLs."""
    source = urlparse(url)
    if (
        source.scheme != "https"
        or source.hostname not in {"www.parishpress.net", "parishpress.net"}
        # Frank's permanent links: /bulletin/raphoe/gort-a-choirce hands over the paper itself.
        or not re.fullmatch(r"/wp-content/uploads/parish-bulletins/.+/bulletin\.pdf|/bulletin/[\w-]+/[\w-]+/?", source.path)
    ):
        return None
    # Embedded text follows the established path. OCR is only needed for scans.
    pages = read_pdf_page_texts(path, max_pages=1)
    if not pages or pages[0].strip():
        return None
    opening = _nonempty_text_lines(_ocr_first_page_text(path))[:8]
    found = set(_front_page_issue_dates("\n".join(opening)))
    if len(found) != 1:
        return None
    printed = next(iter(found))
    # Require the date alone on a masthead line, not an upcoming Mass notice.
    for line in opening:
        folded = _fold_irish(line.strip())
        if re.fullmatch(rf"\d{{1,2}}(?:st|nd|rd|th|u)?\s+(?:{_MONTH_WORDS}|{_IRISH_MONTH_ALT})\s+20\d{{2}}", folded, re.I):
            if _line_issue_date(line) == printed:
                return printed
    return None


# Require the issue label and a complete date at the top of the front page.
# Later dates in notices, collection returns and Christmas schedules are common.
_EXPLICIT_SUNDAY_ISSUE = re.compile(
    rf"(?:(?:(?:St\.?|Saint)\s+(?:[^\W\d_][\w’'·.-]*\s+){{1,6}})?parish\s+)?(?:newsletter|bulletin)[\s:·–—-]+"
    rf"(Sunday,?\s+\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{_MONTH_WORDS})\.?,?\s+20\d{{2}})\.?",
    re.I,
)

# The publication gate requires positive proof for a future hold. The general
# freshness parser can use loose dates as clues; its hits alone cannot remove
# a PDF from the site.
_ADVANCE_DATE_LINE = re.compile(
    rf"(?:Sunday,?\s+|D[eé]\s+Domhnaigh,?\s+)?"
    rf"(?:\d{{1,2}}\s*(?:st|nd|rd|th|[uú])?\.?\s*(?:{_MONTH_WORDS}|{_IRISH_MONTH_ALT})\.?,?\s+20\d{{2}}"
    rf"|(?:{_MONTH_WORDS})\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+20\d{{2}}"
    r"|\d{1,2}/\d{1,2}/20\d{2})\.?",
    re.I,
)


_ADVANCE_TITLE = re.compile(
    r"(?:(?:[^\W\d_][\w’'.·-]*)(?:[ \t]+)){0,8}(?:newsletter|bulletin)\s*[:·–—-]?",
    re.I,
)
_ADVANCE_VOLUME = re.compile(r"(?:vol(?:ume)?\.?\s*[0-9]+)(?:\s*(?:no|issue)\.?\s*[0-9]+)?", re.I)


def _advance_masthead_date(lines: list[str], future: date) -> bool:
    for i, line in enumerate(lines):
        prev = lines[i - 1] if i else ""
        logo_or_title = bool(_ADVANCE_TITLE.fullmatch(prev) and not _ISSUE_NOTICE_RE.match(prev))
        if i >= 2 and _ADVANCE_VOLUME.fullmatch(prev):
            title = lines[i - 2]
            logo_or_title = bool(_ADVANCE_TITLE.fullmatch(title) and not _ISSUE_NOTICE_RE.match(title))
        tied_to_masthead = i == 0 or logo_or_title
        if tied_to_masthead and _ADVANCE_DATE_LINE.fullmatch(_fold_irish(line)):
            # Use the same calendar parser as freshness. Do not repair/change
            # any day or month, or infer a future year from a clock.
            if _line_issue_date(line) == future:
                return True
        if tied_to_masthead and _ISSUE_RANGE_RE.fullmatch(line) and _issue_range_start(line) == future:
            return True
        # A printed date followed by a liturgical masthead is accepted, but a
        # prose line mentioning a Sunday or a Mass is not.
        fields = re.split(r"\s*[–—]\s*", line, maxsplit=1)
        if len(fields) == 2 and _ADVANCE_DATE_LINE.fullmatch(_fold_irish(fields[0])):
            if masthead_issue_date(line, future) == future:
                return True
    return False


def future_sunday_heading(text: str, target: date) -> bool:
    """A later event in a current bulletin is not an advance issue."""
    lines = _nonempty_text_lines(text)[:12]
    for title in (lines[:1], lines[:2]):
        match = _EXPLICIT_SUNDAY_ISSUE.fullmatch(" ".join(title))
        if match:
            printed = _line_issue_date(match[1])
            if printed is not None and printed.weekday() == 6:
                return printed > target
    possible_masthead = _without_issue_notices(lines)
    header = "\n".join(possible_masthead)
    future = target + timedelta(days=7)
    if front_page_issue_date(header, target) or masthead_issue_date(header, target):
        return False
    return _advance_masthead_date(lines, future)


def freshness_verdict_for_ok_result(
    result: FetchResult,
    target: date,
    *,
    report_bulletin_date: date | None = None,
) -> FreshnessVerdict:
    """URL / report date / PDF-body freshness for one ok download.

    Report ``bulletin_date`` or URL date is the first guess. A this-week
    heading inside the PDF wins. An older date that is not the paper's own
    issue line does not replace a newer date written in the link (Inver:
    file name 4 October 2026, text also contains 2 May 2011).

    The paper's own issue date does. A front page dated before this harvest
    week stays out of the collated PDF even when the file name says this
    Sunday. For 08/11/2026 that means a date before 02/11/2026. No printed
    date is not rewritten as the harvest Sunday.

    A different URL vs last harvest, or the same URL with a 1 KB+ size
    change, is treated as this week's file for picking/freshness only.
    That does not invent harvest Sunday as ``bulletin_date``. A printed
    date before this week still stays stale.
    """
    url = (result.url or "").strip()
    pdf_path = result.file_path
    candidates: list[Path] = []
    key = str(getattr(result, "key", "") or "").strip()
    if pdf_path is not None and Path(pdf_path).exists():
        # Judge THIS download only. Falling back to the saved copy below
        # judged a fresh download by an older file: Arklow's 29/11/2026
        # newsletter was rejected as "04/10/2026" because the raw download
        # had moved and Bulletins/arklow.pdf was still the 4 October issue
        # (a stale verdict never refreshes that copy, so it stuck for weeks).
        candidates.append(Path(pdf_path))
    elif key:
        # Stitch stubs rebuilt from disk have no download of their own:
        # this harvest's promoted copy in current/ is the file being judged.
        # Never the proof copy Bulletins/<key>.pdf — it is only refreshed on
        # success, so it can be an older issue.
        root = Path(__file__).resolve().parent.parent
        candidates.append(root / "Bulletins" / "current" / f"{key}.pdf")

    if report_bulletin_date is not None and abs(report_bulletin_date.year - target.year) >= 2:
        # A recorded date years away from the harvest (Tullylish 2013-12-26,
        # Drogheda 2020-12-13) does not outrank a sane date in the file's own
        # address. With no sane address date it is kept, so old stays old.
        own = extract_bulletin_date(url) if url else None
        if own is not None and abs(own.year - target.year) < 2:
            report_bulletin_date = None
    if report_bulletin_date is not None:
        verdict = verdict_for_extracted_date(report_bulletin_date, target)
    elif url:
        verdict = check_bulletin_freshness(url, target)
    else:
        verdict = FreshnessVerdict(status="unknown", reason="no_date_in_url")

    previous = _parish_status_row(key) or {}
    previous_week = _parse_iso_date(previous.get("last_pdf_week"))
    previous_digest = previous.get("last_pdf_sha256")
    saved_pdf = next((path for path in candidates if path.is_file()), None)
    early_next_issue = _first_seen_late_in_prior_week(previous, previous_week, target)
    if saved_pdf is not None and _an_earlier_weeks_file(saved_pdf, url, previous, target):
        return FreshnessVerdict(status="stale", reason="same_file_as_an_earlier_week")
    if saved_pdf is not None:
        scan_date = _publisher_scan_masthead_date(saved_pdf, url)
        # A masthead from last week is just as clear: Gortahork's link kept 13/12 up on 20/12/2026.
        if scan_date is not None and (scan_date >= target or scan_date <= target - timedelta(days=7)):
            return verdict_for_extracted_date(scan_date, target)
        # A rolling URL or a changed file size must never promote next
        # Sunday's printed edition into the previous harvest.
        next_sunday = target + timedelta(days=7)
        first = read_pdf_page_texts(saved_pdf, max_pages=1)
        finglas_issue = greater_finglas_issue_date(first[0]) if first else None
        if finglas_issue is not None:
            return verdict_for_extracted_date(finglas_issue, target)
        if first and future_sunday_heading(first[0], target):
            return FreshnessVerdict("stale", next_sunday, "date_ahead_of_target", 7)
    if (
        verdict.status == "unknown"
        and not early_next_issue
        and previous_week is not None
        and previous_week < target
        and previous_digest
        and saved_pdf is not None
        and pdf_sha256(saved_pdf) == previous_digest
    ):
        body_issue_date = pdf_date_before_harvest_week(saved_pdf, target)
        # Scanned PDFs sometimes hide their issue date from PDF text extraction.
        # In that case, the last successful harvest date can anchor the schedule
        # check, but only when this is the identical PDF and it was last current
        # exactly one week ago.
        schedule_issue_date = body_issue_date
        if schedule_issue_date is None and previous_week == target - timedelta(days=7):
            schedule_issue_date = previous_week
        if _issue_schedule_covers_target_sunday(
            saved_pdf, target, schedule_issue_date
        ):
            return FreshnessVerdict(
                status="fresh",
                extracted_date=schedule_issue_date,
                reason="weekly_issue_contains_target_schedule",
                days_from_target=(schedule_issue_date - target).days,
            )
        return FreshnessVerdict(status="stale", reason="unchanged_pdf_from_prior_week")

    url_changed = bulletin_url_changed(previous_harvest_url(key), url)
    current_bytes = None
    for path in candidates:
        size = _pdf_file_bytes(path)
        if size is not None:
            current_bytes = size
            break
    size_changed = bulletin_size_changed(
        previous_harvest_file_bytes(key), current_bytes
    )

    # Do not stop at the first path that exists but has no heading date.
    for path in candidates:
        if not path.exists():
            continue
        too_old = pdf_date_before_harvest_week(path, target, url or None)
        if too_old is not None:
            if not _printed_for_last_week(path, target) and _issue_schedule_covers_target_sunday(path, target, too_old):
                return FreshnessVerdict(
                    status="fresh",
                    extracted_date=too_old,
                    reason="previous_sunday_issue_contains_target_schedule",
                    days_from_target=-7,
                )
            url_date = extract_bulletin_date(url) if url else None
            week_start, week_end = week_window(target)
            last_sunday = target - timedelta(days=7)
            if (
                url_date is not None
                and week_start <= url_date <= week_end
                and too_old < last_sunday
            ):
                return verdict_for_extracted_date(url_date, target)
            return verdict_for_extracted_date(too_old, target)
        if church_calendar_refusal(path, target):
            return FreshnessVerdict(status="stale", reason="church_calendar_names_another_sunday")
        # A permanent overwritten weekly PDF can live under an old uploads
        # directory (Balally: /uploads/2020/06/Newsletter-14th-15th-November.pdf).
        # The archive folder is not its ISSUE date. When the shared PDF reader
        # confirms an issue stamp printed on the paper for this exact week,
        # accept that proof over the stale URL/report date. Do not allow a
        # year merely mentioned in a notice, or a URL-derived date, to do this.
        if verdict.status == "stale":
            printed, proof = saved_bulletin_issue_date(
                path, target=target, url=url or None
            )
            if printed is not None and proof in {
                "front_page", "later_page", "liturgical", "ocr", "weighed"
            }:
                printed_verdict = verdict_for_extracted_date(printed, target)
                if printed_verdict.status == "fresh" and printed <= target:
                    return FreshnessVerdict(
                        status="fresh",
                        extracted_date=printed,
                        reason="printed_current_issue_overrides_old_source",
                        days_from_target=(printed - target).days,
                    )
            # Some newsletters are dated at the end of their coverage range
            # (for example 20–28 November) but contain this Sunday's schedule.
            # The PDF may not expose a parseable date in its text, so use the
            # URL/report date only as a bounded hint; the downloaded PDF must
            # still name the target Sunday and a Mass time.
            schedule_date = printed or verdict.extracted_date
            if schedule_date is not None and not _printed_for_last_week(path, target) and _issue_schedule_covers_target_sunday(
                path, target, schedule_date
            ):
                return FreshnessVerdict(
                    status="fresh",
                    extracted_date=schedule_date,
                    reason="printed_weekly_schedule_covers_target",
                    days_from_target=(schedule_date - target).days,
                )
        body_verdict = pdf_body_heading_verdict(path, target, url=url or None)
        if body_verdict is not None and body_verdict.status == "fresh":
            return issue_date_verdict(verdict, body_verdict)
        if body_verdict is not None and _heading_date_before_harvest_week(
            body_verdict, target
        ):
            return body_verdict
        heading_undated = body_verdict is None or (
            body_verdict.status == "unknown" or body_verdict.extracted_date is None
        )
        previous_text_digest = previous.get("last_pdf_text_sha256")
        if (
            verdict.status == "unknown"
            and heading_undated
            and not early_next_issue
            and previous_week is not None
            and previous_week < target
            and previous_text_digest
            and path == saved_pdf
            and pdf_text_sha256(path) == previous_text_digest
        ):
            return FreshnessVerdict(status="stale", reason="unchanged_pdf_text_from_prior_week")
        if url_changed and (verdict.status == "unknown" or heading_undated):
            # A parseable URL date before this week is still stale. Only an
            # unknown URL, or an undated heading, is kept as this week.
            if verdict.status == "stale" and verdict.extracted_date is not None:
                start, _end = week_window(target)
                if verdict.extracted_date < start:
                    return verdict
            return _this_week_url_or_unknown(verdict, target)
        if (not url_changed) and size_changed:
            return _this_week_url_or_unknown(verdict, target)
        if body_verdict is None:
            continue
        return issue_date_verdict(verdict, body_verdict)
    if url_changed and (verdict.status == "unknown"):
        return _this_week_url_or_unknown(verdict, target)
    if (not url_changed) and size_changed:
        return _this_week_url_or_unknown(verdict, target)
    return verdict


def accepted_this_week_elsewhere(item: dict, target: date) -> bool:
    """A downloaded row proved by this week's harvest that saved its file.

    ``last_pdf_week`` is written only by the run that downloaded the file
    for ``target``. A later run without that file cannot judge it again.
    """
    return (
        str(item.get("last_pdf_week") or "") == target.isoformat()
        and bool(item.get("last_pdf_sha256"))
    )


def reclassify_stale_downloaded_in_report(
    report: dict,
    target: date,
    *,
    current_dir: Path | None = None,
) -> list[dict[str, object]]:
    """Move stale ``downloaded`` rows to ``stale_rejected``; delete their PDFs.

    Catches rows that kept a dated URL / ``bulletin_date`` as ok (e.g. Cork
    20/09 still in downloaded for week 04/10) before the mega stitch stubs
    every file on disk as ok.
    """
    from .keep_this_week import is_read_paper
    from .report import _recompute_summary, _remove_parish_from_sections
    from .utils import format_uk_date

    downloaded = [
        item
        for item in (report.get("downloaded") or [])
        if isinstance(item, dict) and item.get("parish")
    ]
    rejected: list[dict[str, object]] = []
    kept: list[dict] = []
    stale_dir = (current_dir.parent / "stale") if current_dir else None
    if stale_dir is not None:
        stale_dir.mkdir(parents=True, exist_ok=True)

    for item in downloaded:
        key = str(item.get("parish") or "").strip()
        url = str(item.get("url") or "").strip()
        report_date = _parse_iso_date(item.get("bulletin_date"))
        pdf_path: Path | None = None
        if current_dir is not None:
            file_name = str(item.get("file") or f"{key}.pdf").strip() or f"{key}.pdf"
            for candidate in (
                current_dir / file_name,
                current_dir / f"{key}.pdf",
            ):
                if candidate.exists():
                    pdf_path = candidate
                    break
            if pdf_path is None:
                # The proof copy Bulletins/<key>.pdf may be an older issue
                # (it is only refreshed on success). Use it only when it is
                # byte-for-byte the file this report row was made from.
                proof = current_dir.parent / f"{key}.pdf"
                row_digest = str(item.get("last_pdf_sha256") or "")
                if proof.exists() and row_digest and pdf_sha256(proof) == row_digest:
                    pdf_path = proof

        if is_read_paper(key, str(item.get("last_pdf_sha256") or ""), target.isoformat()):
            kept.append(item)  # a person read this very file and found it to be this week's
            continue

        if pdf_path is None and accepted_this_week_elsewhere(item, target):
            # 07/12/2026: a late pickup for Clonfert/Derry re-judged Raphoe's
            # rows without Raphoe's PDFs on disk; Glenfin and Kincasslagh
            # flipped from ok to "too old"/"next week" on the date alone.
            # The run that had the file already proved it this week.
            kept.append(item)
            continue

        from .fetcher import FetchResult

        stub = FetchResult(
            key=key,
            display_name=str(item.get("display_name") or key),
            status="ok",
            url=url,
            file_path=pdf_path,
            file_type=str(item.get("file_type") or "pdf"),
        )
        verdict = freshness_verdict_for_ok_result(
            stub, target, report_bulletin_date=report_date
        )
        if verdict.status != "stale":
            if (
                verdict.reason == "printed_current_issue_overrides_old_source"
                and verdict.extracted_date is not None
            ):
                # A reused 2020 WordPress path must not leave a 2020 date on
                # the 2026 website after its actual weekly PDF was verified.
                from .utils import format_uk_date as _format_issue_date

                actual_date = verdict.extracted_date.isoformat()
                item["bulletin_date"] = actual_date
                item["bulletin_date_uk"] = _format_issue_date(actual_date)
            elif not item.get("bulletin_date") and pdf_path is not None:
                # 03/12/2026: Carnlough's file name has no date, so its row
                # had none although its front page prints "29th November
                # 2026". Record a date only from the paper's own front page
                # (not a later notice), and only inside this week.
                printed, proof = saved_bulletin_issue_date(pdf_path, target=target, url=url or None)
                if (
                    printed is not None
                    and proof == "front_page"
                    and _pick_in_week([printed], target) is not None
                ):
                    from .utils import format_uk_date as _format_issue_date

                    printed_date = printed.isoformat()
                    item["bulletin_date"] = printed_date
                    item["bulletin_date_uk"] = _format_issue_date(printed_date)
            kept.append(item)
            continue

        date_str = (
            verdict.extracted_date.isoformat() if verdict.extracted_date else "unknown"
        )
        error = (
            f"Stale bulletin rejected for mega PDF "
            f"(bulletin date {date_str}, {verdict.reason})"
        )
        kept_name = None
        if pdf_path is not None and pdf_path.exists() and stale_dir is not None:
            dest = stale_dir / pdf_path.name
            try:
                pdf_path.replace(dest)
                kept_name = dest.name
            except OSError:
                kept_name = pdf_path.name
        elif pdf_path is not None and pdf_path.exists():
            kept_name = pdf_path.name

        stale_row = {
            "parish": key,
            "display_name": stub.display_name,
            "url": url,
            "reason": verdict.reason,
            "retry_strategy": suggest_retry_strategy(stub),
            "error": error,
            "bulletin_date": date_str if date_str != "unknown" else None,
            "bulletin_date_uk": (
                format_uk_date(date_str) if date_str != "unknown" else None
            ),
        }
        if kept_name:
            stale_row["file"] = kept_name
        _remove_parish_from_sections(report, key)
        if not isinstance(report.get("stale_rejected"), list):
            report["stale_rejected"] = []
        report["stale_rejected"].append(
            {k: v for k, v in stale_row.items() if v is not None}
        )
        rejected.append(
            {
                "key": key,
                "display_name": stub.display_name,
                "url": url,
                "extracted_date": date_str if date_str != "unknown" else None,
                "reason": verdict.reason,
                "retry_strategy": stale_row["retry_strategy"],
            }
        )

    report["downloaded"] = kept
    _recompute_summary(report)
    return rejected


def build_mega_stitch_results(
    report: dict,
    current_dir: Path,
    target: date,
) -> list[FetchResult]:
    """Build mega stitch inputs from report ``downloaded`` only (not every PDF).

    Orphan PDFs left on disk from older weeks never become empty-URL ok stubs.
    Re-runs the safety net and syncs any new stale rejects back into *report*.
    """
    from .fetcher import FetchResult
    from .report import _recompute_summary, _remove_parish_from_sections
    from .utils import format_uk_date

    results: list[FetchResult] = []
    by_key: dict[str, dict] = {}
    for item in report.get("downloaded") or []:
        if not isinstance(item, dict):
            continue
        key = str(item.get("parish") or "").strip()
        if not key:
            continue
        by_key[key] = item
        file_name = str(item.get("file") or f"{key}.pdf").strip() or f"{key}.pdf"
        pdf_path = current_dir / file_name
        if not pdf_path.exists():
            pdf_path = current_dir / f"{key}.pdf"
        if not pdf_path.exists():
            continue
        results.append(
            FetchResult(
                key=key,
                display_name=str(item.get("display_name") or key),
                status="ok",
                url=str(item.get("url") or ""),
                file_path=pdf_path,
                file_type=str(item.get("file_type") or "pdf"),
                # Which accepted file this is: a kept copy has other bytes than the download it came from.
                diagnosis={"kept_evidence": {"last_pdf_sha256": item["last_pdf_sha256"]}} if item.get("last_pdf_sha256") else {},
            )
        )
    apply_freshness_safety_net(results, target)
    from .keep_this_week import result_is_read_paper

    # Last gate (08/12/2026): an OLD newsletter never goes into the collated PDF, whatever
    # the earlier "its schedule covers the target Sunday" guesses said.
    for result in results:
        if result.status != "ok" or result.is_stale or not result.file_path or not Path(result.file_path).exists():
            continue
        if result_is_read_paper(result, target.isoformat()):
            continue  # listed by exact file for this Sunday: read by a person, or a paper for two or three Sundays
        item = by_key.get(result.key) or {}
        old = old_issue_for_mega(Path(result.file_path), target, _parse_iso_date(item.get("bulletin_date")))
        if old is not None:
            mark_result_stale(result, FreshnessVerdict(
                status="stale", extracted_date=old, reason="date_behind_of_target",
                days_from_target=(old - target).days))
            result.error = f"Old newsletter dated {old.strftime('%d/%m/%Y')} kept out of the collated PDF"
            log.warning("OLD newsletter kept out of the collated PDF: %s printed %s (target %s)", result.key, old.isoformat(), target.isoformat())

    ok: list[FetchResult] = []
    for result in results:
        if result.status == "ok" and not result.is_stale:
            ok.append(result)
            continue
        # Safety net rejected (e.g. undated URL + old PDF heading) — sync report.
        item = by_key.get(result.key) or {}
        date_str = None
        if isinstance(result.diagnosis, dict):
            date_str = result.diagnosis.get("bulletin_date")
        stale_row = {
            "parish": result.key,
            "display_name": result.display_name,
            "url": result.url or item.get("url") or "",
            "reason": result.stale_reason or "date_behind_of_target",
            "retry_strategy": result.retry_strategy or "manual_review",
            "error": result.error
            or "Stale bulletin rejected for mega PDF",
        }
        if date_str and date_str != "unknown":
            stale_row["bulletin_date"] = date_str
            stale_row["bulletin_date_uk"] = format_uk_date(str(date_str))
        if result.file_path and Path(result.file_path).exists():
            stale_dir = current_dir.parent / "stale"
            stale_dir.mkdir(parents=True, exist_ok=True)
            dest = stale_dir / Path(result.file_path).name
            try:
                Path(result.file_path).replace(dest)
                stale_row["file"] = dest.name
                result.file_path = dest
            except OSError:
                stale_row["file"] = Path(result.file_path).name
        _remove_parish_from_sections(report, result.key)
        if not isinstance(report.get("stale_rejected"), list):
            report["stale_rejected"] = []
        report["stale_rejected"].append(stale_row)

    _recompute_summary(report)
    return ok


def safety_net_verdict(result: FetchResult, target: date) -> FreshnessVerdict | None:
    """What the last gate below says of one parish's paper; None when it has nothing to look at."""
    from .keep_this_week import picture_without_a_newsletter, result_is_read_paper

    has_pdf = result.file_path is not None and Path(result.file_path).exists()
    if result.is_stale or result.status != "ok" or (not (result.url or "").strip() and not has_pdf):
        return None
    verdict = freshness_verdict_for_ok_result(result, target)
    own = result.diagnosis if isinstance(result.diagnosis, dict) else {}
    if verdict.status != "stale" and has_pdf and own.get("source") != "parish_upload" and picture_without_a_newsletter(Path(result.file_path)):
        verdict = FreshnessVerdict(status="stale", reason="a_picture_not_a_newsletter")
    if verdict.status == "stale" and result_is_read_paper(result, target.isoformat()):
        return None  # a person read this very file and found it to be this week's
    return verdict


def apply_freshness_safety_net(
    results: list[FetchResult],
    target: date,
    *,
    entries_by_key: dict[str, ParishEntry] | None = None,
    retry_queue_path: Path | None = None,
) -> dict[str, object]:
    """
    Second-pass gate before mega PDF stitch.

    Catches stale ok results that slipped past in-fetch recovery (e.g. undated
    URL that was actually old, empty-URL stitch stubs rebuilt from disk, or
    results rebuilt from cache).

    Uses ``freshness_verdict_for_ok_result`` so a this-week URL or report date
    cannot keep a PDF whose own issue date is before this harvest week
    (for 08/11/2026, before 02/11/2026), or whose body is only ancient years.
    No printed date is not treated as the harvest Sunday. A this-week body
    heading does not invent ``fresh`` over an unknown URL.
    """
    entries_by_key = entries_by_key or {}
    queue_path = retry_queue_path or _RETRY_QUEUE_PATH
    rejected: list[dict[str, object]] = []
    retry_items: list[dict[str, object]] = []

    for result in results:
        verdict = safety_net_verdict(result, target)
        if verdict is None or verdict.status != "stale":
            continue

        entry = entries_by_key.get(result.key)
        mark_result_stale(result, verdict, entry=entry)
        rejected.append(
            {
                "key": result.key,
                "display_name": result.display_name,
                "url": result.url,
                "extracted_date": (
                    verdict.extracted_date.isoformat() if verdict.extracted_date else None
                ),
                "reason": verdict.reason,
                "retry_strategy": result.retry_strategy,
            }
        )
        retry_items.append(
            {
                "key": result.key,
                "display_name": result.display_name,
                "strategy": result.retry_strategy,
                "url": result.url,
                "bulletin_page": (entry.bulletin_page if entry else "") or "",
                "pattern": (entry.pattern if entry else "") or "",
                "message": (
                    f"Stale bulletin ({verdict.extracted_date}) — "
                    f"try {result.retry_strategy}"
                ),
            }
        )

    payload: dict[str, object] = {
        "generated_at": datetime.now(timezone.utc)
        .replace(tzinfo=None)
        .isoformat(timespec="seconds"),
        "harvest_target": target.isoformat(),
        "rejected_from_mega": rejected,
        "retry": retry_items,
    }
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    queue_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return payload


log = logging.getLogger(__name__)
_MONTHS_RE = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"


def despaced_header_date(text: str) -> date | None:
    """Issue date from a front page whose text is letter-spaced ("Nov e mbe r 2026"):
    the first 900 characters with all spaces removed, ``29thNovember2026``. Only a full
    day + month + year counts. ``None`` when there is none."""
    flat = re.sub(r"\s+", "", (text or "")[:900]).lower()
    found = []
    for m in re.finditer(rf"(?<!\d)(\d{{1,2}})(?:st|nd|rd|th)?{_MONTHS_RE}(20\d\d)", flat):
        parsed = _safe_date(int(m.group(3)), _MONTH_NUMBER_BY_ABBR[m.group(2)], int(m.group(1)))
        if parsed is not None:
            found.append(parsed)
    return max(found) if found else None


def header_names_target(text: str, target: date, chars: int = 500) -> bool:
    """True when the top of the front page names the harvest Sunday itself
    (a range that includes it, "6th December", "06/12/2026")."""
    head = re.sub(r"\s+", " ", (text or "")[:chars])
    if range_covering_target(head, target):
        return True
    day = target.day
    month = target.strftime("%B")
    word = rf"(?<!\d){day}(?:st|nd|rd|th)?\s*(?:of\s+)?(?:{month}|{month[:3]})\b"
    word_rev = rf"\b(?:{month}|{month[:3]})\.?\s*{day}(?:st|nd|rd|th)?(?!\d)"
    numeric = rf"(?<!\d)0?{day}[/.-]0?{target.month}(?:[/.-](?:{target.year}|{target.year % 100:02d}))?(?!\d)"
    if any(re.search(p, head, re.I) for p in (word, word_rev, numeric)):
        return True
    flat = re.sub(r"\s+", "", head).lower()
    return bool(re.search(rf"(?<!\d){day}(?:st|nd|rd|th)?(?:{month.lower()}|{month[:3].lower()})", flat))


def old_issue_for_mega(path: Path, target: date, report_date: date | None = None) -> date | None:
    """Printed issue date when this paper is an OLD newsletter that must stay out of the
    collated PDF (Frank 08/12/2026: Ardara's 29/11 paper sat in the Raphoe book on 06/12).

    Old = its own printed issue date (front page; letter-spaced text read too), or, when
    nothing is printed, the date recorded for the harvest, is before this harvest week --
    unless the top of the front page names the harvest Sunday itself (a "4th-12th Dec"
    range, "6th December"). A later "Sunday 6th December" notice in the body does not
    make a 29/11 paper this week's. Returns None for current, undated or implausible
    (more than a year back) dates, so nothing is excluded without a printed reason.
    """
    try:
        pages = read_pdf_page_texts(Path(path), max_pages=4)
    except OSError:
        pages = []
    return old_issue_from_pages(pages, target, report_date)


def old_issue_from_pages(pages: list[str], target: date, report_date: date | None = None) -> date | None:
    """``old_issue_for_mega`` on already-extracted page texts."""
    start, _end = week_window(target)
    front = pages[0] if pages else ""
    # A Sunday in the Mass schedule may fall in an explicitly announced
    # gap between editions. Use the printed masthead and publisher's notice.
    header = _nonempty_text_lines(front)
    for line in header:
        next_issue = re.search(
            r"\bnext (?:parish )?(?:newsletter|bulletin|issue) will "
            r"(?:issue|appear|be (?:published|issued)) on (.{1,55})", line, re.I)
        if next_issue:
            following = _line_issue_date(next_issue[1])
            heading = next((_line_issue_date(entry) for entry in header[:4]
                            if re.search(r"\b(?:vol\.|volume)\s*\d", entry, re.I)), None)
            if heading and following and heading < start <= target < following:
                return heading
    if not _front_page_issue_dates(front) and not _printed_issue_stamp_dates(front):
        palmerstown_issue = _palmerstown_weekend_issue(pages)
        if palmerstown_issue is not None:
            return palmerstown_issue if palmerstown_issue < start else None
    printed = text_date_before_harvest_week(front, target) if front.strip() else None
    if printed is None and front.strip() and not _printed_issue_stamp_dates(front):
        hd = despaced_header_date(front)
        if hd is not None and hd < start:
            printed = hd
        elif hd is not None:
            return None
    if printed is None and front.strip() and not _printed_issue_stamp_dates(front):
        # "20 September, 2026" style front-page dates, all of them before this week.
        dates = _front_page_issue_dates(front)
        if dates and max(dates) < start:
            printed = max(dates)
    if printed is None and report_date is not None and report_date < start and not _printed_issue_stamp_dates(front):
        printed = report_date
    if printed is None or (target - printed).days > 400 or printed >= start:
        return None
    if header_names_target(front, target):
        return None
    return printed


# --- Weighing the whole paper (Frank, 22/12/2026) -----------------------------
# 20/12/2026: about 20 parishes' real papers were refused because the date sat in a
# two-column line ("Newsletter Sunday 20th Dec 2026 Priests of the Parish"). A person
# looks at the whole page: this Sunday's date, the church Sunday, the file's name, the
# week's Mass dates, and nothing from last weekend but the collection.
_MONEY_LINE_RE = re.compile(
    r"(?i)[€£]|\b(?:collections?|offertory|envelopes?|contributions?|donations?|lotto|lottery|draw|jackpot|winners?|raffle"
    r"|bingo|results?|thank(?:s| you)|last\s+(?:week|sunday|weekend)|recent|svp|vincent\s+de\s+paul"
    # rotas run over several weeks; "were lit on Sunday 13th" is news of what happened
    r"|readers?|ministers?|servers?|counters?|rota|cleaning|were|was)\b"
)
_PAID_RE = re.compile(r"(?i)[€£]|\b(?:collections?|offertory|envelopes?|svp|vincent\s+de\s+paul)\b")
_AMOUNT_AFTER_DATE_RE = re.compile(
    r"(?i)\b\d{1,2}/\d{1,2}/(?:20)?\d\d\s*:?\s*(?:offertory|collections?|envelopes?)?\s*[€£]\s?\d"
    rf"|(?:\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{_MONTH_WORDS})|(?:{_MONTH_WORDS})\s+\d{{1,2}}(?:st|nd|rd|th)?)(?:\s+20\d\d)?\s*:?\s*(?:[€£]\s?\d|for\s+the\s+svp\b)"
)
_ROTA_LINE_RE = re.compile(r"(?i)^(?:readers?|ministers?(?:\s+of\s+\w+)?|eucharistic\s+ministers?|servers?|counters?|collectors?)\s*[:–-]")
_SPOKEN_OF_RE = re.compile(r"(?i)\b(?:on|for|from|until|before|after|since)\s+the\s+(?:[\w-]+\s+){1,2}sunday\b")
_ANNOUNCED_RE = re.compile(
    r"(?i)\b(?:next\s+(?:week|sunday|weekend)|readings?\s+for|(?:on|for|from|until|before)\s+the\s+(?:[\w-]+\s+){1,2}sunday)\b"
)
_NUMERIC_DATE_RE = re.compile(r"(?<![\d./-])(\d{1,2})[./-](\d{1,2})[./-](20\d\d|\d\d)(?![\d./-])")
_LONG_DATE_RE = re.compile(
    rf"(?i)(?<![.\w])(?:(\d{{1,2}})\s*(?:st|nd|rd|th|ú)?\s*(?:of\s+)?({_MONTH_WORDS}|(?:m[ií]\s+na\s+)?noll(?:aig|ag)|eanáir|eanair)"
    rf"|({_MONTH_WORDS})\s+(\d{{1,2}})(?:st|nd|rd|th)?)\s*,?\s*(20\d\d)?(?![^\W_])"
)
_PAIR_DATE_RE = re.compile(
    rf"(?i)\b(\d{{1,2}})(?:st|nd|rd|th)?\s*(?:/|&|and|-|–)\s*(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTH_WORDS})\b(?:,?\s+(20\d\d)\b)?"
)


def _dates_on_line(line: str) -> list[tuple[int, int, int | None]]:
    """(day, month, year or None) for every date on the line."""
    months = {name[:3].lower(): number for number, name in enumerate(_MONTH_WORDS.split("|")[:12], start=1)}
    months |= {"nol": 12, "ean": 1, "mí ": 12, "mi ": 12}
    found = [(int(a or d), months[(b or c)[:3].lower()], int(y) if y else None)
             for a, b, c, d, y in _LONG_DATE_RE.findall(line)]
    found += [(int(a), months[m[:3].lower()], int(y) if y else None) for a, _b, m, y in _PAIR_DATE_RE.findall(line)]
    for a, b, y in _NUMERIC_DATE_RE.findall(line):
        day, month = (int(b), int(a)) if int(b) > 12 else (int(a), int(b))  # 12/13/2026 is month first
        if month <= 12:
            found.append((day, month, int(y) if len(y) == 4 else 2000 + int(y)))
    return found


_WEEKDAY_DATE_RE = re.compile(
    rf"(?i)\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+(?:the\s+)?(\d{{1,2}})(?!\s*[.:]\s*\d)(?!\s*(?:am|pm)\b)\s*(?:st|nd|rd|th)?\b"
    rf"(?:\s*(?:of\s+)?({_MONTH_WORDS})\b)?"
)
_DATE_WEEKDAY_RE = re.compile(
    rf"(?i)\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTH_WORDS})\s+(mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)day\b"
)
_WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _weekdays_fit(lines: list[str], target: date) -> tuple[int, int]:
    """(right, wrong) for "Sunday 20th", "Thurs 24th Dec" from this Saturday to eight days on.

    A day of the week with a date belongs to one year in five or six, so last year's
    Fourth Sunday of Advent paper ("Sunday 21st December") cannot pass for this one.
    """
    months = {name[:3].lower(): number for number, name in enumerate(_MONTH_WORDS.split("|")[:12], start=1)}
    window = [target + timedelta(days=n) for n in range(-1, 9)]
    right = wrong = 0
    for line in lines:
        # Caherconlish prints "20th December Sunday 10.30am".
        turned = [(w, n, m) for n, m, w in _DATE_WEEKDAY_RE.findall(line)]
        for weekday, number, month in _WEEKDAY_DATE_RE.findall(line) + turned:
            for day in window:
                if day.day == int(number) and (not month or months[month[:3].lower()] == day.month):
                    if _WEEKDAYS[day.weekday()] == weekday[:3].lower():
                        right += 1
                    elif month:
                        wrong += 1
    return right, wrong


_NEWSLETTER_SIGNS = tuple(re.compile(rx, re.I) for rx in (
    r"\b(?:newsletter|bulletin|nuachtlitir|parish\s+(?:notes|news|notices))\b",
    r"\b(?:tel|phone|mob(?:ile)?|email|e-mail)\b|@\w|\b0\d{1,3}[\s-]?\d{5,7}\b",
    r"\bmass(?:es)?\b[^\n]{0,40}\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm|a\.m|p\.m|noon)|\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm|a\.m|p\.m)\.?[^\n]{0,40}\bmass\b",
    r"\b(?:anniversar\w+|anniv|month'?s\s*mind|intentions?|recently\s+deceased|repose|r\.?i\.?p)\b",
    r"[€£]|\bcollections?\b|\benvelopes?\b",
    r"\b(?:confessions?|baptisms?|reconciliation|adoration|rosary|novena)\b",
    r"\b(?:lotto|bingo|raffle|parish\s+(?:office|centre|hall|team)|readers|ministers)\b",
))


def _signs_of_a_newsletter(text: str) -> int:
    """A Mass leaflet, poster or Christmas schedule has a date too, but not the makings of a parish paper."""
    return sum(bool(rx.search(text)) for rx in _NEWSLETTER_SIGNS)


_EVENT_LINE_RE = re.compile(
    r"(?i)\b(?:carols?|services?|clos(?:ed|ing|es)|no\s+(?:newsletter|bulletin)|concert|crib|blessing|penance|confessions?|sale"
    r"|party|raffle|draw|meeting|collections?|choir|pantomime|deadline|bingo|lotto|office|workshop|retreat|appeal|novena|event)\b"
)
_TITLE_WORDS_RE = re.compile(
    r"(?i)\b(?:sun(?:day)?|sat(?:urday)?|week(?:end|s)?|parish|news(?:letter)?|bulletin|date|year|of|the|for|from|to|and|st|nd|rd|th|\d+)\b"
    rf"|\b(?:{_MONTH_WORDS})\b"
)


def _only_dates(line: str) -> bool:
    """A date line or range with nothing said about it ("Saturday 19th December 2026 – Sunday 27th December 2026")."""
    rest = re.sub(r"\d+(?:st|nd|rd|th)", " ", line)
    return not re.search(r"[^\W\d_]", _TITLE_WORDS_RE.sub(" ", rest))


def _range_ends_on(line: str, day: int) -> bool:
    return bool(re.search(rf"(?i)(?:\bto|\buntil|\btill|\d(?:st|nd|rd|th)?\s*[–-])\s*(?:sun\w*\s+)?{day}(?:st|nd|rd|th)?\b", line))


def weighed_as_this_week(
    pages: list[str], target: date, url: str | None = None, *, schedule_is_enough: bool = False,
) -> tuple[bool, str]:
    """True when the whole paper, taken together, can only be the harvest Sunday's.

    Either this Sunday's full date (with the year) and one more sign, or the church
    Sunday with days of the week that fit this year. Refused by anything that points
    elsewhere: a file name dated in another week, this weekend's date in another year,
    last weekend's date outside money and thanks, another church Sunday as a heading,
    or no mention of this year or next.
    """
    from .liturgical import church_sundays_named, is_church_sunday
    from .utils import extract_date_from_string

    # Youghal's own site: publisher_scoped_bulletin only ever takes its "This week's" link.
    schedule_is_enough = schedule_is_enough or urlparse(str(url or "")).hostname == "www.youghalcatholicparish.com"
    lines = [" ".join(line.split()) for page in pages[:2] for line in _nonempty_text_lines(page)]
    text = " ".join(lines)
    if len(re.sub(r"\W", "", text)) < 400:
        return False, ""
    saturday, week_ago = target - timedelta(days=1), {target - timedelta(days=n) for n in (7, 8)}
    weekend = {(d.day, d.month) for d in (saturday, target)}
    name = unquote(urlparse(str(url or "")).path).rstrip("/").rsplit("/", 1)[-1].replace("_", " ").replace("-", " ")
    name_dates = [] if _range_ends_on(name, target.day) else _dates_on_line(name)
    named_day = any((d, m) in weekend and y in (None, target.year) for d, m, y in name_dates)
    named_full = any((d, m) in weekend and y == target.year for d, m, y in name_dates) or bool(name_dates) and (
        extract_date_from_string(name.replace(" ", "-")) in (target, saturday)
        # Loughlinstown /2026/12/Dec-20th.pdf: the folder it was uploaded to gives the year.
        or (named_day and f"/{target:%Y/%m}/" in str(url or "")))
    # In December the only year printed is often the new one ("A happy 2027").
    printed_years = {target.year, target.year + 1} if target.month == 12 else {target.year}
    if not named_full and not {int(y) for y in _FULL_YEAR_RE.findall(text)} & printed_years:
        return False, "this year is not printed"
    if _signs_of_a_newsletter(text) < 3:
        return False, "not the makings of a parish newsletter"

    def is_near(named, weeks) -> bool:
        return any(is_church_sunday(named, target + timedelta(days=7 * n)) for n in weeks)

    ahead = {(d.day, d.month) for d in (target + timedelta(days=n) for n in range(1, 8))}
    last_week = [target - timedelta(days=n) for n in range(1, 9)]
    days_gone: set[date] = set()
    full_date = church = heading = False
    coming: set[tuple[int, int]] = set()
    against = lotto = titled = ""
    for number, line in enumerate(lines):
        # News, money and rotas can carry last Sunday's date. The top of the paper is
        # its masthead, where nothing excuses it; and a full date with the year needs
        # the money word on its own line ("13/12/2026 Offertory €763").
        # Only an amount straight after the date, or a rota line, is plainly not a masthead.
        top = number < 12 and not _AMOUNT_AFTER_DATE_RE.search(line) and not _ROTA_LINE_RE.match(line)
        excused = not top and bool(_MONEY_LINE_RE.search(" ".join(lines[max(0, number - 1):number + 1])))
        paid = not top and bool(_PAID_RE.search(line))  # a rota line with a year is not excused
        money = bool(_MONEY_LINE_RE.search(line))
        # "Readers next weekend:" also speaks for the date on the line below it.
        before = lines[number - 1] if number else ""
        told = bool(_ANNOUNCED_RE.search(line) or (len(before) < 45 and before.endswith(":") and _ANNOUNCED_RE.search(before)))
        # A feast (Holy Family) is announced a week early and is also a church's name.
        here = [n for n in church_sundays_named(line) if n[0] != "feast"]
        this_church = any(is_church_sunday(n, target) for n in here) and not told
        church = church or this_church
        # A heading is short, or is at the top. In a sentence the same words may be an event.
        placed = len(line) < 45 or number < 12
        heading = heading or (this_church and placed)
        dates = _dates_on_line(line)
        # "20th December 2026, Fourth Sunday of Advent", on one line or two: a title and
        # nothing else, wherever the file keeps it. Booterstown prints it without the year.
        beside = f"{line} {lines[number + 1] if number + 1 < len(lines) else ''}"
        # "No newsletter on 20th & 27th December 2026", "Carol Service: Sunday 20th December 2026".
        event = bool(_EVENT_LINE_RE.search(line))
        if len(line) < 80 and not told and not event and not _ANNOUNCED_RE.search(beside) and not _MONEY_LINE_RE.search(line):
            if this_church and any((d, m) in weekend and y in (None, target.year) for d, m, y in dates):
                heading = True
            pair = line if this_church else beside if len(beside) < 60 else ""
            if (any((d, m) == (target.day, target.month) and y == target.year for d, m, y in _dates_on_line(pair))
                    and any(is_church_sunday(n, target) for n in church_sundays_named(pair) if n[0] != "feast")):
                titled = line
        # Caherconlish dates its paper by the Thursday it comes out, just before the weekend.
        if number < 5 and len(dates) == 1 and len(line) < 25 and not money:
            issued = target - timedelta(days=1), target - timedelta(days=2), target - timedelta(days=3)
            # The weekend itself must be named too, so a stray date cannot do it.
            days_named = _weekdays_fit([other for other in lines if re.search(rf"\b(?:{saturday.day}|{target.day})", other)], target)
            if _only_dates(line) and days_named[0] >= 2 and dates[0] in {(d.day, d.month, d.year) for d in issued}:
                full_date = heading = True
        for day, month, year in dates:
            if (day, month) in weekend and year is not None:
                if year != target.year:
                    return False, f"prints {day}/{month}/{year}"
                # "14th to 20th December 2026" ends here; it does not start here.
                ends = _range_ends_on(line, day)
                # Lower down, "Christmas Fair: Sunday 20th December 2026" is an event, not the title.
                title = number < 12 or this_church or _only_dates(line)
                if day == target.day and not money and not told and not ends and not event and title:
                    full_date = heading = True
                # Dunboyne: "Saturday 19th December 2026 - Sunday 27th December 2026".
                if day == saturday.day and len(dates) == 2 and dates[1][2] is not None and _only_dates(line):
                    last = dates[1]
                    ends_on = [d for d in (target + timedelta(days=n) for n in range(5, 22))
                               if (d.day, d.month, d.year) == last]
                    if dates[0][0] == saturday.day and ends_on:
                        full_date = heading = True
            if (day, month) in ahead and year in (None, target.year, target.year + 1):
                coming.add((day, month))
            if not (paid if year else excused) and not against and (day, month) in {(d.day, d.month) for d in week_ago} and year in (None, target.year):
                # Beside its lotto numbers or collections it is last week's money; anywhere else it is a masthead.
                near = lines[max(0, number - 1):number] + lines[number + 1:number + 2]
                if not top and any(_MONEY_LINE_RE.search(x) or "winning" in x.lower() for x in near):
                    lotto = f"dated last weekend: {line[:60]}"
                else:
                    against = f"dated last weekend: {line[:60]}"
        # "Sunday 13th", "Mon 14th": the week that is over.
        for weekday, day, month in _WEEKDAY_DATE_RE.findall(line):
            for gone in last_week:
                if (gone.day == int(day) and _WEEKDAYS[gone.weekday()] == weekday[:3].lower()
                        and (not month or month[:3].lower() == gone.strftime("%b").lower())):
                    days_gone.add(gone)
                    if gone in week_ago and not excused and not against:
                        near = lines[max(0, number - 1):number] + lines[number + 1:number + 2]
                        # Clontuskert: "Sunday 13th: Padraic Colohan; Sunday 20th: Jim Stephenson" is a rota.
                        rota = (len({d for w, d, _m in _WEEKDAY_DATE_RE.findall(line) if w[:3].lower() == "sun"}) >= 2
                                and not re.search(r"20\d\d", line) and not _only_dates(line))
                        if rota or (not top and any(_MONEY_LINE_RE.search(x) or "winning" in x.lower() for x in near)):
                            lotto = f"dated last weekend: {line[:60]}"
                        else:
                            against = f"dated last weekend: {line[:60]}"
        # "Third Sunday" / "of Advent" can be split over two lines; Gaudete is Advent 3, Laetare is Lent 4.
        after = lines[number + 1] if number + 1 < len(lines) else ""
        split = [n for n in church_sundays_named(f"{line} {after}")
                 if n[0] != "feast" and n not in here and n not in church_sundays_named(after)]
        rose = [("advent", 3)] if re.search(r"(?i)\bgaud[ea]te\b", line) else []
        rose += [("lent", 4)] if re.search(r"(?i)\blaetare\b", line) else []
        spoken_of = not top and bool(_SPOKEN_OF_RE.search(line))
        for named in here + split + rose:
            if not spoken_of and not is_near(named, range(4)) and not against:
                against = f"names another church Sunday: {line[:60]}"
    # Under a full title, last weekend's date beside lotto, collections or a rota is allowed
    # (Cherry Orchard, Downpatrick, Clontuskert). The paper must still run into the coming week.
    # Another church Sunday, or last weekend as a heading, is never excused.
    # Cherry Orchard's file is "Advent-4-Sunday-2026.pdf": that names the week just as well.
    advent = re.search(rf"(?i)\badvent\s+([1-4])\b.*\b{target.year}\b", name)
    named_advent = bool(advent) and is_church_sunday(("advent", int(advent[1])), target)
    if lotto and not against and not (titled and (len(coming) >= 3 or named_advent)):
        against = lotto
    # This Saturday belongs to this weekend; two other days of last week are last week's Masses.
    if not against and len({d for d in days_gone if d < saturday}) >= 2:
        against = "its Mass days are last week's"
    # Rathdrum named its 20/12/2026 paper "20-December-2027": only next year's date on
    # the same day, and this Sunday's full date on the paper, is taken as a slip.
    if file_name_dated_elsewhere(url, target):
        slip = full_date and any((d, m) in weekend and y == target.year + 1 for d, m, y in name_dates)
        if not slip:
            return False, "the file name is dated in another week"
    if against:
        return False, against
    right, wrong = _weekdays_fit(lines, target)
    if wrong > right:
        return False, "its days of the week belong to another year"
    this_sunday = any(
        weekday[:3].lower() == "sun" and int(day) == target.day and (not month or month[:3].lower() == target.strftime("%b").lower())
        for line in lines for weekday, day, month in _WEEKDAY_DATE_RE.findall(line)
    )
    # A masthead that is a picture leaves only the body to go by (Faughart, Donaghmede,
    # tried 22/12/2026): then the paper must also run through the coming week.
    if not heading and not named_full and len(coming) < 3:
        return False, "no heading names this Sunday"
    signs = [label for label, on in (
        ("full date", full_date), ("church Sunday", church), ("file name", named_day or named_full),
        ("days of the week fit", right >= 1), ("the week ahead", len(coming) >= 2)) if on]
    proved = (
        (full_date and len(signs) >= 2)
        or (church and right >= 1 and not wrong)
        # Youghal: no title date at all, but its Masses start this Sunday and run on day by day.
        # Only where the publisher itself labels the link "This week's": elsewhere last
        # week's paper with a Christmas timetable could pass (Sandymount, tried 22/12/2026).
        or (schedule_is_enough and this_sunday and right >= 4 and len(coming) >= 4 and not wrong)
        # Clara, Mohill, Bonnybrook: the date and year are only in the paper's own file name.
        or (named_full and right >= 2 and not wrong)
    )
    return proved, " + ".join(signs)
