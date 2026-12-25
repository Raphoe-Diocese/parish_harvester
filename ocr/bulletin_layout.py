"""Turn mega-OCR dumps into a readable parish bulletin.

Promote topic lines that already exist in the text to real headings, and
insert a visible parish masthead so the reader knows whose bulletin this is.
Never invent events, names, times, or a bulletin date. Never translate Irish/Gaeilge.
"""

from __future__ import annotations

import html
import re
import unicodedata
from datetime import date
from typing import Iterable

from ocr.reader_pass import parse_printed_label, split_reader_blocks
from ocr.parish_splitter import (
    _cleaned_title,
    _line_matches_banner,
    _name_patterns,
    _next_line_is_url,
)

# Topic lines we may promote — only when the words are already on the page.
_HEADING_START = re.compile(
    r"^(?:"
    r"mass\s+times(?:\s+and\s+intentions?)?(?:\s+for\s+the\s+week)?"
    r"(?:\s*/\s*anniversar\w*)?(?:\s*/\s*intentions?)?"
    r"(?:\s+in\b[^.!?]{0,60})?"
    r"|sunday\s+mass(?:es)?"
    r"|weekday\s+mass(?:es)?"
    r"|daily\s+mass(?:es)?"
    r"|mass\s+(?:and\s+confessions?\s+)?schedule"
    r"|upcoming\s+mass\s+schedule"
    r"|amanna\s+(?:an\s+)?aifrinn"
    r"|aifrinn\s+na\s+seachtaine"
    r"|b[aá]s\s+le\s+gairid"
    r"|cuimhneach[aá]in\s+b[aá]is"
    r"|cruinni[uú]\s+airgid"
    r"|an\s+ch[eé]ad\s+l[eé]acht"
    r"|an\s+dara\s+l[eé]acht"
    r"|an\s+soisc[eé]al"
    r"|freagra\s+an\s+tsailm"
    r"|anniversar(?:y|ies)(?:\s*/\s*intentions?)?"
    r"|recent(?:ly)?\s+(?:deceased|dead|deaths?)"
    r"|rest\s+in\s+peace"
    r"|requiesca[nt]t?\s+in\s+pace"
    r"|faithful\s+departed"
    r"|month'?s?\s+mind"
    r"|we\s+pray\s+for\s+(?:the\s+)?(?:dead|deceased|faithful\s+departed)"
    r"|please\s+pray\s+for(?:\s+the\s+(?:dead|deceased|faithful\s+departed))?"
    r"|in\s+memoriam"
    r"|parish\s+child\s+safeguarding(?:\s+liaisons)?"
    r"|parish\s+notices?"
    r"|community\s+notices?"
    r"|this\s+week(?:'s)?\s+notices?"
    r"|notices?\s+for\s+(?:the\s+)?(?:week|newsletter)"
    r"|parish\s+news(?!letter\b)"
    r"|community\s+news"
    r"|fundraising"
    r"|sunday\s+collection"
    r"|parish\s+events?"
    r"|upcoming\s+events?"
    r"|bingo(?:\s+night)?"
    r"|parish\s+(?:contacts?|finances?)"
    r"|parish\s+office"
    r"|useful\s+numbers"
    r"|parochial\s+house(?:\s+tel(?:ephone)?\.?(?:\s+no\.?s?)?)?"
    r"|contacts?(?:\s+us)?"
    r")",
    re.IGNORECASE,
)

# Irish prayer used as a short section label only (not the full sentence).
_IRISH_RIP_HEADING = re.compile(
    r"^ar\s+dheis\s+d[eé](?:\s+go\s+raibh(?:\s+a\s+(?:anam|n-anamacha))?)?\.?$",
    re.IGNORECASE,
)

_BODY_AFTER_HEADING = re.compile(
    r"^(?:mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|thu(?:rs(?:day)?)?|"
    r"fri(?:day)?|sat(?:urday)?|sun(?:day)?|"
    r"vigil|"
    r"\d{1,2}(?:st|nd|rd|th)?\b|"
    r"january|february|march|april|june|july|august|september|october|november|december|"
    r"fr\.?\s|rev\.?\s|"
    r"please\s+keep)",
    re.IGNORECASE,
)

# Rest that still belongs in the section title (not body names / parish banners).
_HEADING_CONTINUATION = re.compile(
    r"^(?:anniversar\w*(?:\s*/\s*intentions?)?|intentions?|and\s+intentions?|"
    r"/\s*anniversar\w*|and\s+confessions?|schedule|for\s+the\s+week)$",
    re.IGNORECASE,
)

_REST_IS_BODY_WORD = re.compile(
    r"^(?:occurs?|are|is|was|were|will|every|please|open|tel|on|option|mobile)\b",
    re.IGNORECASE,
)

_MAX_HEADING_CHARS = 72

# Printed standalone section labels omitted by the legacy Mass/Anniversary
# pattern. These are only headings when they make up the WHOLE line; they
# must not turn an ordinary sentence, future-dated notice, or Mass intention
# into a fake heading. Preserve the original case and Irish spelling.
_STANDALONE_SECTION_HEADING = re.compile(
    r"^(?:"
    r"weekly\s+masses|mass\s+intentions?|"
    r"eucharistic\s+adoration|adoration\s+of\s+the\s+blessed\s+sacrament|"
    r"confessions?|sacrament\s+of\s+reconciliation|"
    r"november\s+masses\s+for\s+the\s+holy\s+souls|"
    r"newsletter\s+notices?|church\s+collections?|"
    r"pilgrim\s+statue\s+of\s+our\s+lady\s+of\s+fatima|"
    r"aifreann\s+cuimhneach[aá]in(?:\s*/\s*memorial\s+mass)?|"
    r"b[eé]al\s+an\s+phobail"
    r")\s*[:.]?$",
    re.IGNORECASE,
)

_URL_ONLY = re.compile(
    r"^(?:https?://|www\.)\S+$",
    re.IGNORECASE,
)
_BARE_DOMAIN = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$",
    re.IGNORECASE,
)

_TOKEN_RE = re.compile(
    r"(<header\b[^>]*class=\"[^\"]*ocr-parish-masthead[\s\S]*?</header>)"
    r"|(<details\b[\s\S]*?</details>)"
    r"|(<h[1-6]\b[^>]*>.*?</h[1-6]>)"
    r"|(<p\b[^>]*>.*?</p>)"
    r"|(<hr\s*/?>)"
    r"|(<table\b[\s\S]*?</table>)"
    r"|(<div\b[^>]*ocr-failed-banner[\s\S]*?</div>)",
    re.IGNORECASE | re.DOTALL,
)

_HEADING_TAG_RE = re.compile(
    r"<h([1-6])\b([^>]*)>(.*?)</h[1-6]>",
    re.IGNORECASE | re.DOTALL,
)

_BR_SPLIT_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")


def format_uk_date(iso_date: str) -> str:
    match = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", str(iso_date or "").strip())
    if not match:
        return str(iso_date or "").strip()
    return f"{match.group(3)}/{match.group(2)}/{match.group(1)}"


def _plain(fragment: str) -> str:
    text = _TAG_RE.sub(" ", fragment or "")
    text = html.unescape(text)
    return _SPACE_RE.sub(" ", text).strip()


def split_heading_prefix(plain: str) -> tuple[str | None, str]:
    """If *plain* starts with a known bulletin topic, return (heading, rest).

    Restores the original wording (including Irish). Returns ``(None, plain)``
    when the line is ordinary body text.
    """
    from ocr.convert_bulletin import collapse_ocr_spacing

    text = collapse_ocr_spacing(_SPACE_RE.sub(" ", (plain or "").strip()))
    if not text:
        return None, ""
    if _IRISH_RIP_HEADING.match(text) and len(text) <= 56:
        return text, ""
    if len(text) <= _MAX_HEADING_CHARS and _STANDALONE_SECTION_HEADING.fullmatch(text):
        return text.rstrip(".:"), ""
    match = _HEADING_START.match(text)
    if not match:
        return None, text
    head = match.group(0).strip()
    rest = text[match.end() :].lstrip(" \t")
    # "Sunday Mass at 10am" is one schedule line, not a heading and a
    # separate venue/time fragment. Keep explicit "Sunday Mass:" headings.
    if re.search(r"\bmass(?:es)?$", head, re.I) and re.match(r"at\s+\d", rest, re.I):
        return None, text
    # Keep "Cuimhneacháin báis & bás le gairid" as one heading.
    paired = re.match(
        r"^(?:[&/|]\s*)+"
        r"(b[aá]s\s+le\s+gairid|cuimhneach[aá]in\s+b[aá]is|anniversar\w*)"
        r"(.*)$",
        rest,
        re.IGNORECASE,
    )
    if paired:
        head = f"{head} & {paired.group(1)}".strip()
        rest = paired.group(2).lstrip(" \t:/|–—-&")
    else:
        rest = rest.lstrip(":/|–—-").lstrip()
    # "Parochial House, Upper Main St." is one address, not a section.
    if rest.startswith(","):
        return None, text
    # "souls of the faithful departed rest in peace" is the prayer, not a title.
    if re.fullmatch(r"faithful\s+departed", head, re.I) and re.match(
        r"rest\s+in\s+peace\b",
        rest,
        re.I,
    ):
        return None, text
    if not rest or re.fullmatch(r"[.:;]*", rest):
        return text.rstrip(".:;"), ""
    # Contact / office / bingo lines that continue with a phone or sentence
    # are body text, not section titles.
    if re.match(
        r"^(?:tel\b|on\b|option\b|every\b|will\b|open\b|\d|mobile\b)",
        rest,
        re.IGNORECASE,
    ):
        return None, text
    if _REST_IS_BODY_WORD.match(rest):
        return None, text
    # "Anniversary", "contact" and "bingo" are headings only when that
    # word is the whole line. "Anniversary Sunday 11th" and "contact the
    # parish office" are sentences, not new sections.
    if rest and re.fullmatch(
        r"contacts?(?:\s+us)?|anniversar(?:y|ies)|bingo(?:\s+night)?|notices?",
        head,
        re.IGNORECASE,
    ):
        return None, text
    if re.fullmatch(r"please\s+pray\s+for", head, re.IGNORECASE):
        if rest and not re.match(
            r"^(?:the\s+)?(?:dead|deceased|faithful\s+departed)\b",
            rest,
            re.IGNORECASE,
        ):
            return None, text
    # "MASS TIMES ANNIVERSARIES /INTENTIONS" — whole line is the title.
    if _HEADING_CONTINUATION.match(rest) and len(text) <= _MAX_HEADING_CHARS:
        return text.rstrip(".:;"), ""
    if _BODY_AFTER_HEADING.match(rest):
        return head, rest
    if re.search(r"\bwill\b|\bevery\b|\bplease\b", rest, re.I):
        return None, text
    # ALL-CAPS parish banner after "Sunday Mass …" stays body, not a heading.
    letters = re.sub(r"[^A-Za-zÀ-ÿ]", "", rest)
    if letters and letters.isupper() and len(rest) > 12:
        return None, text
    # "Recently Deceased: Kathleen Martin" → heading + the names, even when
    # the name list runs on. A long rest used to hide the heading entirely.
    if len(head) <= _MAX_HEADING_CHARS:
        return head.rstrip(".:;"), rest
    return None, text


_EMBEDDED_HEADING = re.compile(
    r"(?<![A-Za-zÀ-ÿ])" + _HEADING_START.pattern[1:],
    _HEADING_START.flags,
)
# A one-word label is a heading only on its own line, or after a full stop.
# "Pastoral contact any" and "Shiels Anniversary Mass" are not titles.
_SHORT_EMBEDDED_TITLE = re.compile(
    r"^(?:contacts?(?:\s+us)?|anniversar(?:y|ies)|bingo(?:\s+night)?|"
    r"notices?|parochial\s+house|please\s+pray\s+for|sunday\s+mass(?:es)?)$",
    re.IGNORECASE,
)
_WEEKDAY_LINE = re.compile(
    r"\s+(?=(?:Mon(?:day)?|Tue(?:s(?:day)?)?|Wed(?:nesday)?|"
    r"Thu(?:rs(?:day)?)?|Fri(?:day)?|Sat(?:urday)?|Sun(?:day)?)"
    r"\s+\d{1,2}(?:st|nd|rd|th)?\b)",
    re.IGNORECASE,
)
# Fr. Gerard and 6.30pm stay. "church. The next" becomes two sentences.
# "church. The next" and "11am). Adoration" both start a new sentence.
_SENTENCE_BREAK = re.compile(r"(?<=[a-z)\]])[.!?][\"'’)]?\s+(?=[A-ZÁÉÍÓÚ])")
_ABBREV_END = re.compile(
    r"(?:fr|rev|st|dr|sr|mr|mrs|ms|no|tel|pp|co|vol|dept|am|pm)\.$",
    re.IGNORECASE,
)


def split_sentences(text: str) -> list[str]:
    """Break a long notice into sentences. Do not invent words or headings."""
    if len(text) < 160:
        return [text] if text else []
    parts: list[str] = []
    start = 0
    for match in _SENTENCE_BREAK.finditer(text):
        word = text[max(0, match.start() - 8) : match.start() + 1]
        if _ABBREV_END.search(word.strip()) or re.search(r"[ir]\.n\.$", word, re.I):
            continue
        sentence = text[start : match.start() + 1].strip()
        if len(sentence) < 40:
            continue
        parts.append(sentence)
        start = match.end()
    rest = text[start:].strip()
    if rest:
        parts.append(rest)
    return parts or [text]


def split_readable_chunks(plain: str) -> list[str]:
    """Break one smashed paragraph at a printed label, a heading, or a Mass day.

    The same rules run for every parish. Nothing is invented.
    """
    text = (plain or "").strip()
    if not text:
        return []
    pieces: list[str] = []
    for block in split_reader_blocks(text):
        pieces.extend(_split_long_piece(block))
    return pieces or [text]


def _split_long_piece(text: str) -> list[str]:
    if len(text) < 90:
        return [text] if text else []
    cuts = [0]
    prev_end = 0
    for match in _EMBEDDED_HEADING.finditer(text):
        if match.start() <= 0:
            prev_end = match.end()
            continue
        head = match.group(0).strip()
        before = text[: match.start()].rstrip()
        after_stop = bool(before) and before[-1] in ".!?:;"
        # "Christmas Mass times in St John’s will be 4.30pm" is a sentence (St John's, Falls Road 20/12/2026). A title in the middle of a line that no
        # stop ends is printed in capitals.
        if not after_stop and (_SHORT_EMBEDDED_TITLE.match(head) or len(head) < 18 or not head.isupper()):
            prev_end = match.end()
            continue
        gap = text[prev_end:match.start()]
        # "Cuimhneachain bais & bas le gairid" is one title, not two.
        if prev_end and re.fullmatch(r"[\s&/|–—-]*", gap or ""):
            prev_end = match.end()
            continue
        cuts.append(match.start())
        prev_end = match.end()
    cuts.append(len(text))
    pieces: list[str] = []
    for start, end in zip(cuts, cuts[1:]):
        chunk = text[start:end].strip(" \t-–—")
        if not chunk:
            continue
        for bit in _lines_of_a_schedule(chunk) or [chunk]:
            if len(bit) > 90:
                pieces.extend(split_sentences(bit) or [bit])
            else:
                pieces.append(bit)
    return pieces or [text]


# "after Mass on Sunday 20th December", "from Wednesday 23rd", "Fri 25th & Sat 26th": the day belongs to the words before it.
_DAY_IN_A_SENTENCE = re.compile(
    r"(?:\b(?:on|from|until|till|to|and|or|of|for|by|before|after|since|between|this|next|last|every|each|the|our|is|a|at|in|with|tonight|today|tomorrow|evening|morning|"
    r"commencing|beginning|starting|weekend|no\s+mass)|[,&/(–—-])$", re.I)


def _lines_of_a_schedule(chunk: str) -> list[str]:
    """A Mass list that came as one line gets a line for each day. A sentence that names a day stays whole.

    Until 25/12/2026 every long line was cut before "Sunday 20th", and 1,000 sentences of 360 newsletters were in two halves.
    """
    marks = list(_WEEKDAY_LINE.finditer(chunk))
    cuts = [m for m in marks if not _DAY_IN_A_SENTENCE.search(chunk[: m.start()]) and (len(marks) >= 3 or chunk[: m.start()][-1:] in ".!?:;")]
    pieces, start = [], 0
    for m in cuts:
        pieces.append(chunk[start : m.start()].strip())
        start = m.end()
    pieces.append(chunk[start:].strip())
    return [piece for piece in pieces if piece]


def classify_heading_line(plain: str) -> str | None:
    """Return the heading text when the whole line should become an h3."""
    head, rest = split_heading_prefix(plain)
    if head and not rest:
        return head
    return None


def parish_anchor_id(display_name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (display_name or "").lower()).strip("-")
    return f"ocr-parish-{slug}" if slug else "ocr-parish"


def render_parish_masthead(
    display_name: str,
    bulletin_date: str = "",
    *,
    website: str = "",
) -> str:
    """Visible header so the reader knows whose bulletin this is."""
    raw_name = (display_name or "").strip() or "Parish bulletin"
    name = html.escape(raw_name)
    date_label = format_uk_date(bulletin_date)
    date_html = (
        f'<p class="ocr-parish-date">{html.escape(date_label)}</p>' if date_label else ""
    )
    link_html = ""
    href = (website or "").strip()
    if href.startswith(("http://", "https://")):
        safe_href = html.escape(href, quote=True)
        link_html = (
            f'<p class="ocr-parish-link"><a href="{safe_href}" target="_blank" '
            f'rel="noopener noreferrer">{html.escape(href)}</a></p>'
        )
    anchor = html.escape(parish_anchor_id(raw_name), quote=True)
    name_attr = html.escape(raw_name, quote=True)
    return (
        f'<header class="ocr-parish-masthead" id="{anchor}" '
        f'data-parish-name="{name_attr}">'
        f'<h2 class="ocr-parish-name">{name}</h2>'
        f"{date_html}{link_html}"
        f"</header>"
    )


# A printed issue line. Mass lists, memorials, and file-name Sundays are not this.
_ISSUE_STAMP_RE = re.compile(
    r"(?i)(?:"
    r"\b(?:parish\s+)?(?:bulletins?|newsletters?|parishioner|parish\s+news)\b"
    r"|\bweek\s+beginning\b"
    r"|\bvol(?:ume)?\.?\b"
    r"|\ball\s+saints\b"
    r"|\bsolemnity\b"
    r"|\bordinary\s+time\b"
    r"|\bfeast\s+of\b"
    r")"
)
_LEADING_SUNDAY_DATE_RE = re.compile(
    r"(?i)^(?:sunday|dé\s+domhnaigh|de\s+domhnaigh|domhnach)\b.{0,48}?\b20\d{2}\b"
)
# A line that is the date itself: "1 Samhain 2026", "8th November 2026".
_MOSTLY_DATE_LINE_RE = re.compile(
    r"(?i)^(?:(?:sunday|saturday|dé\s+domhnaigh|de\s+domhnaigh|domhnach)\s+)?"
    r"\d{1,2}(?:st|nd|rd|th|ú|u)?(?:\s+of)?\s+"
    r"[A-Za-zÀ-ÿ][\wÀ-ÿ'’.\-]*"
    r"(?:\s+[A-Za-zÀ-ÿ][\wÀ-ÿ'’.\-]*){0,3}"
    r",?\s+20\d{2}\s*$"
)
# The same with the Sunday's name after it: "20th December 2026 – Fourth Sunday of Advent", "20 December 2026 (Cycle B)".
_DATE_AND_NAME_RE = re.compile(
    r"(?P<date>.*20\d{2})\s*[-–—(,]+\s*[^-–—(,]{0,30}\b(?:sunday|advent|christmas|lent|easter|ordinary|feast|solemnity|week|year|cycle)\b"
    r"[^.:;]{0,30}$", re.I
)
_TOP_LINES = 12
# The weekend itself as a line: "Saturday 19th & Sunday 20th December 2026".
_WEEKEND_DATE_LINE_RE = re.compile(
    r"(?i)^(?:sat(?:urday)?|vigil)\.?,?\s+\d{1,2}(?:st|nd|rd|th)?(?:\s+[a-z]{3,9})?\s*(?:&|and|/|–|-|to)\s*"
    r"sun(?:day)?\.?,?\s+\d{1,2}(?:st|nd|rd|th)?(?:\s+of)?\s+[a-z]{3,9}\.?,?\s+20\d{2}\s*$"
)
_MEMORIAL_DATE_RE = re.compile(
    r"(?i)\b(?:died|death|anniversar(?:y|ies)|in\s+memory|deceased|\brip\b)\b"
)
_ENDS_ON_A_DEATH_RE = re.compile(
    r"(?i)\b(?:died|death|passed\s+away|buried|anniversar(?:y|ies)|born)(?:\s+(?:on|of|was|occurs|is))?\s*:?\s*$"
)
_WEEK_BEGINNING_NUMERIC_RE = re.compile(
    r"(?i)\bweek\s+beginning\b\D{0,20}(\d{1,2})[./-](\d{1,2})[./-](20\d{2})"
)
# A concert or cemetery notice is not the paper's date. "Next Sunday's
# readings" glued onto the same OCR line is not this issue either.
_EVENT_NOT_ISSUE_RE = re.compile(
    r"(?i)\b(?:doors?\s+open|curtain|tickets?|box office|cemetery|graveyard|market square)\b"
)
_NEXT_ISSUE_SPLIT_RE = re.compile(r"(?i)\bnext\s+(?:sunday|week)\b")


def _line_is_issue_stamp(line: str) -> bool:
    """True when this line is the paper's own date, not a later notice.

    A memorial word glued onto the same OCR line does not hide a real
    newsletter or All Saints date.
    """
    line = _tidy_issue_source(line)
    has_issue = bool(
        _ISSUE_STAMP_RE.search(line) or _LEADING_SUNDAY_DATE_RE.search(line)
    )
    if _MEMORIAL_DATE_RE.search(line) and not has_issue:
        return False
    if _EVENT_NOT_ISSUE_RE.search(line) and not _ISSUE_STAMP_RE.search(line):
        return False
    if _ISSUE_STAMP_RE.search(line):
        return True
    if _MOSTLY_DATE_LINE_RE.match(line):
        return True
    if _LEADING_SUNDAY_DATE_RE.search(line):
        return True
    return False


def _is_named_date_line(line: str) -> bool:
    """A date with the Sunday's name after it, or a whole weekend as a line. A notice further down can look the same
    ("13th December 2026, 3rd Sunday of Advent" over last week's collections), so see _is_a_notices_date."""
    line = _tidy_issue_source(line)
    named = _DATE_AND_NAME_RE.match(line)
    return bool(_WEEKEND_DATE_LINE_RE.match(line) or (named and _MOSTLY_DATE_LINE_RE.match(named["date"])))


def _tidy_issue_source(line: str) -> str:
    """Normalise OCR punctuation and a masthead URL fused with its date."""
    text = (line or "").replace("’", "'").replace("‘", "'")
    text = re.sub(r"[“”„]", " ", text)
    text = re.sub(r"(\d)\s*[*]+\s*", r"\1 ", text)
    text = re.sub(r"([A-Za-z]),\s*(20\d{2})\b", r"\1 \2", text)  # "20th December, 2026"
    return re.sub(
        r"(?i)^\s*(?:https?://|www\.)\S+\s+(?=sunday\s+\d)",
        "",
        text,
    )


def _issue_line_for_date(line: str) -> str:
    """Keep the paper's date when next Sunday's readings are glued on.

    A death notice glued in front of the newsletter line is not the issue date.
    """
    text = _tidy_issue_source(line)
    if _MEMORIAL_DATE_RE.search(text):
        starts = []
        stamp = _ISSUE_STAMP_RE.search(text)
        lead = _LEADING_SUNDAY_DATE_RE.search(text)
        if stamp:
            starts.append(stamp.start())
        if lead:
            starts.append(lead.start())
        if starts:
            text = text[min(starts) :]
    if not _ISSUE_STAMP_RE.search(text):
        return text
    head = _NEXT_ISSUE_SPLIT_RE.split(text, maxsplit=1)[0].strip()
    if head and _ISSUE_STAMP_RE.search(head):
        return head
    return text


def _first_parsed_date(source: str):
    """First year-bearing date on this text, or None."""
    from harvester.utils import extract_date_from_string

    numeric = _WEEK_BEGINNING_NUMERIC_RE.search(source)
    parsed = None
    if numeric:
        try:
            parsed = date(int(numeric.group(3)), int(numeric.group(2)), int(numeric.group(1)))
        except ValueError:
            parsed = None
    if parsed is None:
        parsed = extract_date_from_string(source)
    if parsed is None or str(parsed.year) not in source:
        return None
    if parsed.year < 2020 or parsed.year > 2035:
        return None
    return parsed


def _remove_parsed_date(source: str, parsed: date) -> str:
    """Drop one printed date so a later date on the same line can be read."""
    year = str(parsed.year)
    return re.sub(rf"\b\d{{1,2}}\b(?:st|nd|rd|th)?(?:\D{{0,24}}){year}", " ", source, count=1, flags=re.I)


def _date_on_issue_line(line: str, ceiling: date | None = None):
    """A year-bearing date on an issue line, or None.

    The year digits must actually be on the line. "11 a.m." is not 2011.
    A course dated after the harvest Sunday is not this paper's date.
    """
    source = _issue_line_for_date(line)
    for _attempt in range(5):
        parsed = _first_parsed_date(source)
        if parsed is None:
            return None
        if ceiling and parsed > ceiling:
            source = _remove_parsed_date(source, parsed)
            continue
        return parsed
    return None


def read_parish_issue_date(text: str, *, not_after: str = "") -> str:
    """ISO date printed on this parish's bulletin, or "" when none is printed.

    Does not guess the harvest Sunday. Irish month names stay as printed
    in the body; this returns the calendar day only for the masthead label.
    ``not_after`` is a ceiling (the harvest Sunday). A later date is a
    notice, not this paper.
    """
    ceiling = None
    raw_ceiling = (not_after or "").strip()[:10]
    if raw_ceiling:
        try:
            ceiling = date.fromisoformat(raw_ceiling)
        except ValueError:
            ceiling = None
    found = _winning_issue_line(text, raw_ceiling if ceiling else "")
    return found[1] if found else ""


# Shown instead of a bulletin dated before this harvest week.
# Not a translation of the parish's own text.
NO_BULLETIN_THIS_SUNDAY = "There is no bulletin for this Sunday."


def printed_issue_is_before_this_week(printed_iso: str, harvest_iso: str) -> bool:
    """True when the paper's own date is older than this harvest week.

    The week is the harvest Sunday and the six days before it. For Sunday
    08/11/2026 that starts on 02/11/2026, so 01/11/2026 is before the week.
    A blank date is not treated as old.
    """
    raw_printed = (printed_iso or "").strip()[:10]
    raw_harvest = (harvest_iso or "").strip()[:10]
    if not raw_printed or not raw_harvest:
        return False
    try:
        printed = date.fromisoformat(raw_printed)
        harvest = date.fromisoformat(raw_harvest)
    except ValueError:
        return False
    from harvester.bulletin_freshness import week_window

    start, _end = week_window(harvest)
    return printed < start


def _winning_issue_line(text: str, not_after: str = "") -> tuple[str, str] | None:
    """The first issue line and its ISO date, or None when none is printed."""
    ceiling = None
    raw_ceiling = (not_after or "").strip()[:10]
    if raw_ceiling:
        try:
            ceiling = date.fromisoformat(raw_ceiling)
        except ValueError:
            ceiling = None
    lines = [_SPACE_RE.sub(" ", line).strip() for line in (text or "").splitlines()]
    for idx, line in enumerate(lines):
        if not line or not (_line_is_issue_stamp(line) or _is_named_date_line(line)):
            continue
        # "... who died on" / "13 December 2026": the day a person died, broken over two lines (Adamstown 20/12/2026).
        if _MOSTLY_DATE_LINE_RE.match(line) and idx and _ENDS_ON_A_DEATH_RE.search(lines[idx - 1]):
            continue
        parsed = _date_on_issue_line(line, ceiling)
        if parsed is None:
            continue
        if not _line_is_issue_stamp(line) and _is_a_notices_date(lines, idx, parsed, ceiling):
            continue
        later = _joined_second_sunday(lines, idx, parsed, ceiling)
        if later is not None:
            return later[0], later[1].isoformat()
        return line, parsed.isoformat()
    return None


_MONEY_RE = re.compile(r"(?i)\b(?:collections?|offertory|offerings?|envelopes?|lotto|total)\b|[€£]\s?\d")


def _is_a_notices_date(lines: list[str], idx: int, parsed: date, ceiling: date | None) -> bool:
    """A date with a Sunday's or a feast's name after it dates a paper from its top only.

    "16th December 2026 (Christmas concert)" is a notice, and so is last Sunday's name over its collections or
    anywhere below the top of the paper.
    """
    if parsed.weekday() < 5:
        return True
    if parsed == ceiling:
        return False
    after = [line for line in lines[idx + 1:] if line][:2]
    return sum(map(bool, lines[:idx])) >= _TOP_LINES or bool(_MONEY_RE.search(" ".join([lines[idx], *after])))


_ISSUE_JOINER_ONLY_RE = re.compile(r"^\s*(?:&|and|to|–|-)\s*$", re.I)


def _joined_second_sunday(lines: list[str], idx: int, first: date, ceiling: date | None):
    """A two-week issue: 'Sunday 22nd November 2026 & Sunday 29th November 2026'.

    Portumna (05/12/2026) prints both Sundays a few lines apart with a lone
    '&' between them; the paper covers the later one, so the first date alone
    hid a current newsletter. Only a later issue line within 14 days, joined
    by '&' / 'and' / 'to' / a dash, counts.
    """
    between = [lines[idx]]
    for nxt in lines[idx + 1: idx + 6]:
        if not nxt:
            continue
        if _line_is_issue_stamp(nxt):
            second = _date_on_issue_line(nxt, ceiling)
            joined = (
                any(_ISSUE_JOINER_ONLY_RE.match(part) for part in between[1:])
                or bool(re.search(r"(?:&|\band|\bto|[–-])\s*$", lines[idx], re.I))
                or bool(re.match(r"\s*(?:&|and\b|to\b|[–-])", nxt, re.I))
            )
            if second and 0 < (second - first).days <= 14 and joined:
                return nxt, second
            return None
        between.append(nxt)
    return None


def body_should_be_hidden(text: str, harvest_iso: str) -> bool:
    """Hide a body when its *own* printed issue predates this harvest week.

    Apply the same rule to English and Irish dated editions; preserving
    Gaeilge must not silently preserve stale parish bulletins. Date-less
    text stays available for review instead of inventing an issue date.
    """
    found = _winning_issue_line(text, harvest_iso)
    if found is None:
        return False
    _line, iso = found
    return printed_issue_is_before_this_week(iso, harvest_iso)


def _html_to_issue_text(fragment: str) -> str:
    """Plain lines for the issue-date reader. Tags become line breaks."""
    text = _TAG_RE.sub("\n", fragment or "")
    text = html.unescape(text)
    lines = [_SPACE_RE.sub(" ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def _masthead_issue_iso(header: str, body: str, harvest_iso: str) -> str:
    """Issue date for one parish block. The body wins. The masthead is a fallback."""
    printed = read_parish_issue_date(_html_to_issue_text(body), not_after=harvest_iso)
    if printed:
        return printed
    match = re.search(
        r'data-issue-iso="(\d{4}-\d{2}-\d{2})"',
        header or "",
    )
    if match:
        return match.group(1)
    uk = re.search(
        r'class="ocr-parish-date">(\d{2})/(\d{2})/(\d{4})<',
        header or "",
    )
    if not uk:
        return ""
    return f"{uk.group(3)}-{uk.group(2)}-{uk.group(1)}"


def _mark_withheld_header(header: str, iso: str) -> str:
    """Drop the visible date. Keep the issue date on the tag for the generator."""
    cleaned = _set_masthead_date(header, "")
    extra = ""
    if "data-issue-iso=" not in cleaned:
        extra += f' data-issue-iso="{iso}"'
    if "data-no-bulletin=" not in cleaned:
        extra += ' data-no-bulletin="1"'
    if not extra:
        return cleaned
    return cleaned.replace("<header", "<header" + extra, 1)


_MASTHEAD_RE = re.compile(r'<header class="ocr-parish-masthead"[^>]*data-parish-name="([^"]*)"[^>]*>.*?</header>', re.S)


def seen_for(header: str, harvest_iso: str) -> bool:
    """A person read this paper for this Sunday: a slip in its own heading does not hide it (Greenhills 20/12/2026)."""
    day = (harvest_iso or "").strip()[:10]
    return bool(day) and f'data-seen-for="{day}"' in (header or "")


def mark_seen(header: str, harvest_iso: str, printed: str = "") -> str:
    """The masthead of a paper a person read: this Sunday's date, and the mark that says so.

    *printed*: the date on the front of an earlier paper that is for this Sunday too; that date is shown, not this Sunday's.
    """
    day = harvest_iso.strip()[:10]
    shown = (printed or day).strip()[:10]
    clean = _set_masthead_date(re.sub(r' data-(?:seen-for|also-printed)="[^"]*"', "", header), shown)
    also = f' data-also-printed="{shown}"' if shown != day else ""
    return re.sub(r"(<header\b[^>]*)>", rf'\1 data-seen-for="{day}"{also}>', clean, count=1)


def also_printed(header: str, harvest_iso: str) -> str:
    """The date on the front of an earlier paper that is for this Sunday too; '' for any other paper."""
    found = re.search(r'data-also-printed="(\d{4}-\d\d-\d\d)"', header or "")
    return found[1] if found and seen_for(header, harvest_iso) else ""


def withhold_stale_issue_bodies(fragment: str, harvest_iso: str) -> str:
    """Drop a parish body whose own date is before this harvest week.

    The parish name stays. The page says there is no bulletin for this Sunday.
    The harvest Sunday is not stamped onto that body. Current Irish wording
    stays untouched; a genuinely older Irish issue is withheld too.
    """
    harvest = (harvest_iso or "").strip()[:10]
    source = fragment or ""
    if not harvest or not source:
        return source
    note = (
        '<p class="stale-note" data-no-bulletin="1">'
        f"{html.escape(NO_BULLETIN_THIS_SUNDAY)}</p>"
    )
    parts = re.split(r"(?=<header\b[^>]*\bocr-parish-masthead\b)", source, flags=re.I)
    out: list[str] = []
    for part in parts:
        if not part:
            continue
        if not re.match(r"<header\b[^>]*\bocr-parish-masthead\b", part, flags=re.I):
            plain = _html_to_issue_text(part)
            if body_should_be_hidden(plain, harvest):
                out.append(note)
            else:
                out.append(part)
            continue
        end = part.lower().find("</header>")
        if end < 0:
            out.append(part)
            continue
        end += len("</header>")
        header, body = part[:end], part[end:]
        if seen_for(header, harvest):
            out.append(part)
            continue
        # The body's own dated issue line decides, irrespective of language.
        # A date already stamped on the masthead is not enough.
        plain = _html_to_issue_text(body)
        if not body_should_be_hidden(plain, harvest):
            out.append(part)
            continue
        printed = read_parish_issue_date(plain, not_after=harvest)
        out.append(_mark_withheld_header(header, printed) + "\n" + note)
    return "".join(out)


def leading_parish_issue_iso(fragment: str) -> str:
    """Issue date of the first parish masthead, including a withheld one."""
    match = re.search(
        r"<header\b[^>]*ocr-parish-masthead[\s\S]*?</header>",
        fragment or "",
        flags=re.I,
    )
    if not match:
        return ""
    return _masthead_issue_iso(match.group(0), "", "")


def _masthead_display_name(part: str) -> str:
    match = re.search(r'data-parish-name="([^"]*)"', part)
    if match:
        return html.unescape(match.group(1)).strip()
    match = re.search(r"ocr-parish-name[^>]*>(.*?)</h2>", part, re.I | re.S)
    return _plain(match.group(1)) if match else ""


def restamp_masthead_dates(fragment: str, *, not_after: str = "") -> str:
    """Set each existing masthead from the date printed under it.

    Does not rewrite the bulletin text.
    """
    if "ocr-parish-masthead" not in (fragment or ""):
        return fragment or ""
    parts = re.split(r"(?=<header\b[^>]*ocr-parish-masthead)", fragment)
    out: list[str] = []
    for part in parts:
        if "ocr-parish-masthead" not in part[:400]:
            out.append(part)
            continue
        end = part.lower().find("</header>")
        if end < 0:
            out.append(part)
            continue
        end += len("</header>")
        header, body = part[:end], part[end:]
        if seen_for(header, not_after):
            out.append(part)
            continue
        text = re.sub(r"<[^>]+>", "\n", body)
        text = html.unescape(text)
        lines = [_SPACE_RE.sub(" ", line).strip() for line in text.splitlines()]
        iso = read_parish_issue_date("\n".join(line for line in lines if line), not_after=not_after)
        out.append(_set_masthead_date(header, iso) + body)
    return "".join(out)


def _set_masthead_date(part: str, iso: str) -> str:
    """Put the printed issue date on the masthead, or leave the date off."""
    cleaned = re.sub(
        r"\s*<p class=\"ocr-parish-date\">.*?</p>",
        "",
        part,
        count=1,
        flags=re.I | re.S,
    )
    if not iso:
        return cleaned
    label = html.escape(format_uk_date(iso))
    return cleaned.replace(
        "</header>",
        f'<p class="ocr-parish-date">{label}</p></header>',
        1,
    )


def _drop_name_repeat_before_masthead(parts: list[str]) -> list[str]:
    """A parish name line that is also the masthead is not a second heading."""
    cleaned: list[str] = []
    for part in parts:
        if cleaned and "ocr-parish-masthead" in part:
            prev = cleaned[-1].strip()
            match = re.fullmatch(r"<p>(.*?)</p>", prev, flags=re.I | re.S)
            name = _masthead_display_name(part)
            if match and name:
                plain = html.unescape(re.sub(r"<[^>]+>", "", match.group(1))).strip()
                if plain.lower() == name.lower():
                    cleaned.pop()
        cleaned.append(part)
    return cleaned


def _stamp_issue_dates_on_mastheads(
    parts: list[str],
    prefixes: dict[str, list[str]],
    *,
    not_after: str = "",
) -> list[str]:
    """Each masthead shows the date read from that parish's own text."""
    indexes = [i for i, part in enumerate(parts) if "ocr-parish-masthead" in part]
    chosen: dict[int, str] = {}
    for n, index in enumerate(indexes):
        nxt = indexes[n + 1] if n + 1 < len(indexes) else len(parts)
        name = _masthead_display_name(parts[index])
        forward = "\n".join(_plain(part) for part in parts[index + 1 : nxt])
        # The body under this header wins. The name line is only a fallback
        # when that line was the issue date and was not copied into the body.
        iso = read_parish_issue_date(forward, not_after=not_after)
        if not iso:
            prefix = "\n".join(prefixes.get(name.lower(), []))
            iso = read_parish_issue_date(prefix, not_after=not_after)
        chosen[index] = iso
    stamped: list[str] = []
    for index, part in enumerate(parts):
        if index in chosen:
            part = _set_masthead_date(part, chosen[index])
        stamped.append(part)
    return stamped


def _notice_before_trailing_parish(plain: str, display_name: str) -> str | None:
    """If a long notice ends with the parish name, return the leftover prefix.

    Stitcher banners sometimes glue the parish name onto the last body line.
    A leftover of at least 40 characters is real notice text, not a title.
    """
    text = _SPACE_RE.sub(" ", (plain or "").strip())
    name = (display_name or "").strip()
    if not text or not name:
        return None
    candidates = [name]
    if name.lower().endswith(" parish"):
        short = name[:-7].strip()
        if short:
            candidates.append(short)
    else:
        candidates.append(f"{name} Parish")
    for cand in candidates:
        if not cand or len(text) <= len(cand):
            continue
        if text.lower().endswith(cand.lower()):
            leftover = text[: len(text) - len(cand)].rstrip()
            leftover = leftover.rstrip(" *-").strip()
            if len(leftover) >= 40:
                return leftover
    return None


def _looks_like_parish_name(plain: str, entries: list[tuple[str, str, list[str], list[str]]], next_plain: str) -> tuple[str, str] | None:
    cleaned = _cleaned_title(plain)
    self_has_url = bool(_URL_ONLY.match(cleaned) or "http" in cleaned.lower() or cleaned.lower().startswith("www."))
    next_is_url = _next_line_is_url(next_plain) or _URL_ONLY.match(_plain(next_plain) or "")
    for key, display_name, strong, weak in entries:
        patterns = strong + weak
        if _line_matches_banner(
            cleaned,
            patterns,
            next_is_url=bool(next_is_url),
            self_has_url=self_has_url,
        ):
            return key, display_name
        # Long notice + trailing parish name (URL may be the next <p>).
        if _notice_before_trailing_parish(plain, display_name):
            return key, display_name
    return None


def _match_entry_name(
    name: str, entries: list[tuple[str, str]]
) -> str:
    """Map a stitcher-index parish name onto the evidence file's spelling."""
    base = (name or "").strip()
    for _key, display in entries:
        other = (display or "").strip()
        if other.lower() == base.lower():
            return other
    for _key, display in entries:
        other = (display or "").strip()
        long, short = (other, base) if len(other) > len(base) else (base, other)
        if short and long.lower().startswith(short.lower()) and long[len(short)] in " (":
            return other
    return base


def _name_belongs_on_page(
    display_name: str, page: int, spans: dict[str, tuple[int, int]]
) -> bool:
    """True when a matched parish name may head the page being read.

    Parish names get printed in other parishes' notices, so a bare name match
    is not a section boundary. When the stitcher told us the page span, honour
    it. Directory-only entries cannot claim pages assigned to another parish.
    Keep legacy inference on pages the stitcher did not map.
    """
    marker = (display_name or "").lower()
    if not page:
        return not spans
    span = spans.get(marker)
    if span:
        return span[0] <= page <= span[1]
    return not any(start <= page <= end for start, end in spans.values())


def _is_url_only_line(plain: str) -> bool:
    text = (plain or "").strip().rstrip("/")
    if not text:
        return False
    # Spacing cleanup may leave "parish. website" — glue dotted TLDs for the check.
    text = re.sub(r"\.\s+([A-Za-z]{2,})\b", r".\1", text)
    if text.lower().startswith(("http://", "https://", "www.")):
        # An address with gaps in it ("www. parish. ie") is one word. "www.killavullenparish.ie Fr. Gerard Condon PP. Tel.: 022-46578"
        # is not: until 25/12/2026 it went as an address, and the priest's number with it.
        first, *more = text.split()
        for word in more:
            joined = first[-1] in ".-_=?&" or word[0] in "./-_=?&" or (first[-1] == "/" and re.search(r"[./_=?&%\d-]", word))
            if re.search(r"[A-Z]", word) or not joined:
                return False
            first += word
        text = first
    if _URL_ONLY.match(text):
        return True
    compact = text.lower().replace("https://", "").replace("http://", "").rstrip(".")
    if not compact or " " in compact or len(compact) >= 80:
        return False
    return bool(_BARE_DOMAIN.match(compact))


def _only_the_head_so_far(out: list[str]) -> bool:
    """Does the last thing written belong to the head of a parish's newsletter: its name, or "Page 1"?"""
    last = next((part for part in reversed(out) if part.strip()), "")
    return not last or "ocr-parish-masthead" in last or 'class="page-label"' in last


def _emit_paragraph(lines: list[str]) -> str:
    kept = [ln for ln in lines if ln.strip()]
    if not kept:
        return ""
    return "<p>" + "<br>\n".join(kept) + "</p>"


def _heading_html(text: str) -> str:
    return f'<h3 class="b-head">{html.escape(text)}</h3>'


def _subhead_html(text: str) -> str:
    return f'<h4 class="b-sub">{html.escape(text)}</h4>'


def _should_keep_existing_heading(inner: str) -> bool:
    """Keep short real section titles; demote OCR dumps and spaced banners."""
    from ocr.convert_bulletin import collapse_ocr_spacing

    plain = collapse_ocr_spacing(_plain(inner))
    if not plain or len(plain) > _MAX_HEADING_CHARS:
        return False
    # Still letter-spaced after cleanup → not a usable subheading.
    if re.search(r"\b[A-Za-zÀ-ÿ]\s+[A-Za-zÀ-ÿ]\s+[A-Za-zÀ-ÿ]\b", plain):
        return False
    if classify_heading_line(plain):
        return True
    # Short title-case / ALL CAPS labels without a long tail.
    if len(plain) <= 48 and plain.count(" ") <= 6:
        return True
    return False


def _reset_reader_markup(fragment: str) -> str:
    """Undo a previous structure pass so we can re-apply rules safely."""

    def _masthead_to_name(match: re.Match[str]) -> str:
        inner = match.group(0)
        name_m = re.search(r"ocr-parish-name[^>]*>(.*?)</h2>", inner, re.I | re.S)
        name = _plain(name_m.group(1)) if name_m else ""
        return f"<p>{html.escape(name)}</p>" if name else ""

    text = re.sub(
        r"<header\b[^>]*ocr-parish-masthead[\s\S]*?</header>",
        _masthead_to_name,
        fragment or "",
        flags=re.I,
    )
    text = re.sub(r'<h3 class="b-head">(.*?)</h3>', r"<p>\1</p>", text, flags=re.I | re.S)
    return text


def structure_ocr_html(
    fragment: str,
    *,
    parish_entries: Iterable[tuple[str, str]] | None = None,
    bulletin_date: str = "",
    parish_dates: dict[str, str] | None = None,
    parish_urls: dict[str, str] | None = None,
    single_parish_name: str | None = None,
    parish_page_spans: dict[str, tuple[int, int]] | None = None,
    seen_names: Iterable[str] | dict[str, str] = (),
) -> str:
    """Idempotent reader layout: parish mastheads + real section headings.

    ``seen_names``: parishes whose paper a person read for this Sunday, so a slip in its printed date does not hide it.
    With a date beside the name, an earlier paper that is for this Sunday too: that date is shown.

    Page order is preserved. No accordion / ``<details>``. Existing
    ``ocr-parish-masthead`` blocks are kept. Topic headings already marked
    ``b-head`` / ``b-title`` are left alone.

    ``parish_page_spans`` maps a display name to its ``(start, end)`` pages in
    the stitched mega PDF. Without it a masthead lands wherever the parish name
    happens to be printed, which is not the page boundary: Killybegs was named
    in a page 3 notice and headed the panel there instead of at its own page
    19, and Tawnawilly's header sat on its Alpha page so its Mass times read
    under the previous parish. With it, headers go on the page the stitcher
    assigned and a name printed outside that span is left as body text.

    The masthead date is the date printed in that parish's bulletin. The
    harvest Sunday (``bulletin_date``) is only a ceiling: a later notice is
    not this paper. ``parish_dates`` from a file name are not used. No
    printed date means no masthead date.

    A printed date before this harvest week is not this Sunday's reading.
    That parish's body is replaced with a line that there is no bulletin for
    this Sunday. The harvest Sunday is not written onto that body.
    """
    del parish_dates
    source = _reset_reader_markup(fragment or "")
    entries_raw = list(parish_entries or [])
    packed: list[tuple[str, str, list[str], list[str]]] = []
    for key, display_name in entries_raw:
        strong, weak = _name_patterns(display_name)
        packed.append((key, display_name, strong, weak))
    urls = parish_urls or {}
    # Lines swallowed as the parish name can still carry the issue date.
    issue_prefix: dict[str, list[str]] = {}
    # The stitcher index and the evidence file can spell a parish differently
    # ("Drumholm" vs "Drumholm (Ballintra)"); without this both get a header.
    resolved = {name: _match_entry_name(name, entries_raw) for name in parish_page_spans or {}}
    spans = {
        resolved[name].lower(): span for name, span in (parish_page_spans or {}).items()
    }
    starts: dict[int, str] = {}
    for name, (start, _end) in (parish_page_spans or {}).items():
        starts.setdefault(start, resolved[name])
    seen_parish: set[str] = set()
    out: list[str] = []
    current_page = 0

    if single_parish_name and "ocr-parish-masthead" not in source:
        out.append(render_parish_masthead(single_parish_name, ""))
        seen_parish.add(single_parish_name.lower())

    def add_masthead(display_name: str, key: str = "", source_line: str = "") -> None:
        marker = display_name.lower()
        if marker in seen_parish:
            return
        if source_line.strip():
            issue_prefix.setdefault(marker, []).append(source_line.strip())
        seen_parish.add(marker)
        website = urls.get(key) or urls.get(display_name) or ""
        out.append(render_parish_masthead(display_name, ""))
        _ = website  # name only — the date is read from this parish's text

    def process_plain_lines(raw_lines: list[str], *, allow_parish: bool) -> None:
        nonlocal current_page
        body: list[str] = []

        def flush() -> None:
            nonlocal body
            chunk = _emit_paragraph(body)
            if chunk:
                out.append(chunk)
            body = []

        expanded: list[tuple[str, str]] = []
        for raw in raw_lines:
            from ocr.convert_bulletin import collapse_ocr_spacing

            plain0 = collapse_ocr_spacing(_plain(raw))
            chunks = split_readable_chunks(plain0) or ([plain0] if plain0 else [])
            keep_markup = len(chunks) == 1 and bool(
                re.search(r"<(?:a|strong|em)\b", raw, re.I)
            )
            for chunk in chunks:
                expanded.append((chunk, raw if keep_markup else chunk))

        for idx, (plain, raw) in enumerate(expanded):
            if not plain:
                flush()
                continue
            page_label = re.fullmatch(r"Page\s+(\d+)", plain, re.IGNORECASE)
            if page_label:
                current_page = int(page_label.group(1))
                flush()
                owner = starts.get(current_page)
                if owner:
                    owner_key = next(
                        (key for key, name, _strong, _weak in packed if name == owner),
                        "",
                    )
                    add_masthead(owner, owner_key)
                out.append(f'<p class="page-label">{html.escape(plain)}</p>')
                continue
            nxt = expanded[idx + 1][0] if idx + 1 < len(expanded) else ""
            if allow_parish and packed:
                hit = _looks_like_parish_name(plain, packed, nxt)
                if hit and _name_belongs_on_page(hit[1], current_page, spans):
                    leftover = _notice_before_trailing_parish(plain, hit[1])
                    if leftover:
                        body.append(html.escape(leftover))
                    flush()
                    add_masthead(hit[1], hit[0], source_line=plain)
                    continue
            if allow_parish and _is_url_only_line(plain) and seen_parish and not body and _only_the_head_so_far(out):
                # Stitcher banner URL already shown as the parish header / grid. Further down it is the parish's own:
                # "on the parish webcam at" had nothing after it in 359 newsletters of 20/12/2026.
                continue
            head, rest = split_heading_prefix(plain)
            if head and not rest:
                piece = _heading_html(head)
                if out and out[-1] == piece:
                    continue
                flush()
                out.append(piece)
                continue
            if head and rest:
                flush()
                out.append(_heading_html(head))
                body.append(html.escape(rest))
                continue
            label = parse_printed_label(plain)
            if label:
                flush()
                out.append(_subhead_html(label[0]))
                if label[1]:
                    body.append(html.escape(label[1]))
                continue
            if re.fullmatch(r"date\s+time\s+intention", plain, re.IGNORECASE):
                flush()
                out.append(_subhead_html(plain))
                continue
            # Each block is its own paragraph so the gap between them shows.
            # A phone link used to freeze the raw line, so the stray Ardara 2 stayed.
            flush()
            if re.search(r"<(?:a|strong|em)\b", raw, re.I):
                kept = re.sub(r"\b2\s+(?=ardara@)", "", raw.strip())
                body.append(kept)
            else:
                body.append(html.escape(plain))
        flush()

    pos = 0
    for match in _TOKEN_RE.finditer(source):
        if match.start() > pos:
            gap = source[pos : match.start()].strip()
            if gap:
                out.append(gap)
        token = match.group(0)
        if match.group(1):
            out.append(token)
            name = _plain(re.sub(r"<[^>]+>", " ", token))
            if name:
                seen_parish.add(name.split("\n")[0].lower())
        elif match.group(2):
            # Legacy accordion — flatten to masthead + body.
            name_m = re.search(r'class="parish-name"[^>]*>(.*?)</span>', token, re.I | re.S)
            body_m = re.search(r'class="parish-body"[^>]*>(.*?)</div>', token, re.I | re.S)
            if name_m:
                add_masthead(_plain(name_m.group(1)))
            if body_m:
                process_plain_lines(_BR_SPLIT_RE.split(body_m.group(1)), allow_parish=False)
            else:
                out.append(token)
        elif match.group(3):
            hm = _HEADING_TAG_RE.match(token)
            if hm:
                inner = _plain(hm.group(3))
                parish_hit = _looks_like_parish_name(inner, packed, "") if packed else None
                if parish_hit and not _name_belongs_on_page(parish_hit[1], current_page, spans):
                    parish_hit = None
                if parish_hit:
                    leftover = _notice_before_trailing_parish(inner, parish_hit[1])
                    if leftover:
                        out.append(f"<p>{html.escape(leftover)}</p>")
                    add_masthead(parish_hit[1], parish_hit[0], source_line=inner)
                elif "ocr-parish-name" in (hm.group(2) or ""):
                    out.append(token)
                elif hm.group(1) == "4":
                    from ocr.convert_bulletin import collapse_ocr_spacing

                    title = collapse_ocr_spacing(inner)
                    if title and len(title) <= 60:
                        out.append(_subhead_html(title))
                    else:
                        out.append(f"<p>{html.escape(title)}</p>")
                elif classify_heading_line(inner) or _should_keep_existing_heading(inner):
                    # Re-emit as a clean b-head so spacing cleanup applies.
                    title = classify_heading_line(inner) or _plain(inner)
                    from ocr.convert_bulletin import collapse_ocr_spacing

                    out.append(_heading_html(collapse_ocr_spacing(title)))
                else:
                    # Demote oversized / junk markdown headings to body text.
                    from ocr.convert_bulletin import collapse_ocr_spacing

                    out.append(f"<p>{html.escape(collapse_ocr_spacing(inner))}</p>")
            else:
                out.append(token)
        elif match.group(4):
            inner = re.sub(r"^<p\b[^>]*>|</p>$", "", token, flags=re.I).strip()
            parts = [p for p in re.split(r"(?:<br\s*/?>|\n)", inner) if p.strip() or p == ""]
            # Keep blank-line splits but drop totally empty leading/trailing.
            process_plain_lines([p.strip() for p in parts if p.strip()], allow_parish=True)
        else:
            out.append(token)
        pos = match.end()
    if pos < len(source):
        gap = source[pos:].strip()
        if gap:
            out.append(gap)
    from ocr.convert_bulletin import linkify_html

    parts = [
        part
        for part in _drop_empty_directory_mastheads(_stick_comma_after_heading(out))
        if part
    ]
    parts = _drop_name_repeat_before_masthead(parts)
    linked = linkify_html(
        "\n".join(
            _stamp_issue_dates_on_mastheads(
                parts,
                issue_prefix,
                not_after=(bulletin_date or "")[:10],
            )
        )
    )
    harvest = (bulletin_date or "").strip()[:10]
    if not harvest:
        return linked
    if names := {name.strip(): seen_names[name] if isinstance(seen_names, dict) else "" for name in seen_names}:
        linked = _MASTHEAD_RE.sub(
            lambda m: mark_seen(m[0], harvest, names[name]) if (name := html.unescape(m[1]).strip()) in names else m[0], linked)
    return withhold_stale_issue_bodies(linked, harvest)


def _stick_comma_after_heading(parts: list[str]) -> list[str]:
    """Keep "Parochial House, Upper Main St." as one sentence.

    The address comma often lands in the next paragraph. A heading there is wrong.
    Phone links in that paragraph stay.
    """
    joined: list[str] = []
    i = 0
    while i < len(parts):
        part = parts[i]
        nxt = parts[i + 1] if i + 1 < len(parts) else ""
        if (
            part.startswith('<h3 class="b-head">')
            and nxt.startswith("<p>")
            and _plain(nxt).startswith(",")
        ):
            title = _plain(part)
            inner = nxt[len("<p>") :]
            if inner.endswith("</p>"):
                inner = inner[: -len("</p>")]
            joined.append(f"<p>{html.escape(title)}{inner}</p>")
            i += 2
            continue
        joined.append(part)
        i += 1
    return joined


def _drop_empty_directory_mastheads(parts: list[str]) -> list[str]:
    """Drop name+URL-only blocks (mega-PDF missing-parish index), keep real bulletins."""
    kept: list[str] = []
    i = 0
    while i < len(parts):
        part = parts[i]
        if "ocr-parish-masthead" not in part:
            kept.append(part)
            i += 1
            continue
        j = i + 1
        filler = True
        while j < len(parts) and "ocr-parish-masthead" not in parts[j]:
            plain = _plain(parts[j])
            # A failure banner is the honest "we could not read this" message
            # on a single-parish page. Dropping it left a blank OCR panel.
            if plain and not _is_url_only_line(plain):
                filler = False
                break
            j += 1
        if filler:
            i = j
            continue
        kept.append(part)
        i += 1
    return kept


def ocr_masthead_css(selector: str) -> str:
    """Newspaper-section masthead + heading rhythm for the OCR pane."""
    return f"""
    {selector} .ocr-parish-masthead {{
      margin: 2.1em 0 1.15em;
      padding: 0.85em 0 0.7em;
      border-top: 3px solid #166678;
      border-bottom: 1px solid #c5d0c9;
    }}
    {selector} .ocr-parish-masthead:first-child {{
      margin-top: 0;
    }}
    {selector} h2.ocr-parish-name,
    {selector} .ocr-parish-name {{
      font-family: Georgia, "Iowan Old Style", "Palatino Linotype", Palatino, "Times New Roman", Times, serif;
      font-size: 1.45em;
      font-weight: 700;
      letter-spacing: 0.02em;
      color: #166678;
      margin: 0 0 0.2em;
      line-height: 1.25;
      border: 0;
      padding: 0;
      text-transform: none;
    }}
    {selector} .ocr-parish-date {{
      margin: 0;
      font-size: 0.88rem;
      font-weight: 600;
      letter-spacing: 0.04em;
      color: #5a6a68;
      font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
    }}
    {selector} .ocr-parish-link {{
      margin: 0.25em 0 0;
      font-size: 0.88rem;
    }}
    {selector} h3.b-head {{
      margin-top: 1.45em;
      margin-bottom: 0.5em;
      padding-bottom: 0.2em;
      border-bottom: 1px solid #d4ddd9;
      color: #0f3d3d;
    }}
"""
