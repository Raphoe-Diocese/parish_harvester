"""Phone numbers and emails read from a parish newsletter PDF, box by box (29/12/2026).

Free rules only: no AI calls, no network. The boxes of print come from
``whats_on_notices.pdf_notices``. What a contact is for is only ever words printed
in its own line or box; when they do not say, we say just that it is printed.

A page that is a picture, or whose text is scrambled, is read with Tesseract (free).
A number or address from such a page is shown only when two separate readings have it
exactly: Tesseract at two sizes, or Tesseract once and the newsletter's own text
version already in the repo (``<parish>-ocr.html``).
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

try:
    import whats_on_notices as notices_
except ImportError:
    from scripts import whats_on_notices as notices_

UNNAMED = {"phone": "Number printed in the newsletter", "email": "Email address printed in the newsletter"}


def available() -> bool:
    return notices_.pymupdf is not None


# ---------------------------------------------------------------- numbers and addresses
# Northern Ireland numbers printed without 028 ("9000 0123"), and the short emergency lines beside their words.
_EIGHT = re.compile(r"(?<![\d€£/.,])(?<!\d[ \-])[2379]\d{3}[ \-]\d{4}(?![\d/]|[.,]\d|[ \-]\d)")
_SHORT = re.compile(r"(?<![\d€£/.,:\-])(?:999|112|101|111)(?![\d/%]|[.,:]\d| ?[ap]\.?m)")
_SHORT_CUE = re.compile(r"police|psni|garda|emergenc|ambulance|defib", re.I)
EMAIL_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._%+\-]*[ \n]?@[ \n]?[A-Za-z0-9][A-Za-z0-9\-]*"
    r"(?:(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,10}|(?:\.[ \n]?|[ \n]\.)(?:com|ie|net|org|co\.uk|uk|eu)\b)")
# where a number can start: +353, 00353, (353), a leading 0, or a freephone
_START = re.compile(r"(?<![\d€£$/])(?<!\d[.,])(?:\(\s?)?(?:\+\s?(?:353|44)|00[ \-]?(?:353|44)(?!\d\d\d\d\d\d\d\d\d\d)|"
                    r"\(\+?(?:353|44)\)|0|1[ \-]?8(?:00|50|90)|116[ \-]?(?=\d{3}(?!\d)))")
_GROUP = re.compile(r"([ \t\-.–()\n]{0,3})(\d+)")
_NOT_A_PHONE = re.compile(r"(?:\b(?:chy|rcn|cro|charity|registered|reg\.?|iban|bic|sort ?code|account|a/c|vat|roll)\b"
                          r"[^\n]{0,25}|[€£]\s?[\d,. ]*)$", re.I)
# Northern Ireland numbers run together ("90000123"), only beside words that say it is a number
_EIGHT_SOLID = re.compile(r"(?<![\d€£/.,\-])[2379]\d{7}(?![\d\-]|/\d|[.,]\d)")
_PHONE_WORDS = re.compile(r"sacrist|\btel\b|phone|\bcontact|\bring\b|\boffice\b|\bfr\b\.?", re.I)
# five-digit local numbers, only on a page that is a list of firms and societies
_FIVE = re.compile(r"(?<![\d€£/.,\-])(?<!\d )\d{5}(?![\d\-]|/(?!0)|[.,]\d| ?euro)")
_SLASHED = re.compile(r"(/)(\d{6,7})(?!\d)")
_CUE = re.compile(r"\b(?:tel|telephone|phone|ph|fón|fon|mob|mobile)\b\.?\s*(?:no\.?|number)?\s*[:.\-–]?\s*$", re.I)
_LOCAL = re.compile(r"(?<![\d€£/.,])\d{3}[ \-]?\d{4}(?![\d/]|[.,]\d)|(?<![\d€£/.,])\d{5}(?![\d/]|[.,]\d)")


def _limits(d: str) -> tuple[int, int]:
    """(fewest, most) digits for a number that begins like this."""
    if d.startswith(("00353", "353")):
        lead = 5 if d.startswith("00") else 3
        return lead + 7, lead + 10                       # one more than usual: "+353 (0)74 ..."
    if d.startswith(("0044", "44")):
        lead = 4 if d.startswith("00") else 2
        return lead + 10, lead + 11
    if d.startswith("116"):
        return 6, 6
    if d.startswith("080") or d.startswith("03"):
        return 10, 11                                    # UK freephone and 03 lines have eleven
    if d.startswith(("18", "08")):
        return 10, 10
    if d.startswith(("028", "048")):
        return 11 if d.startswith("048") else 8, 11      # 048 is also an area of the Republic
    if d.startswith("01"):
        return 9, 9
    if d.startswith("07"):
        return 10, 11
    return 8, 10


def key_of(digits: str, plus: bool = False) -> str | None:
    d = digits
    if d.startswith("00"):
        d, plus = d[2:], True
    if plus or d.startswith(("353", "44")):
        for code in ("353", "44"):
            if d.startswith(code):
                rest = d[len(code):].lstrip("0")
                return f"+{code}{rest}" if 7 <= len(rest) <= 10 else None
        return None
    if d.startswith(("116", "18")):
        return d
    if d.startswith(("028", "048")) and len(d) == 11:
        return "+4428" + d[3:]
    if d.startswith(("07", "03", "080")) and len(d) == 11:
        return "+44" + d[1:]
    return "+353" + d[1:] if 8 <= len(d) <= 10 else None


def phones_in(text: str, directory: bool = False) -> list[tuple[int, int, str, str]]:
    """[(start, end, key, as printed)]"""
    out: list[tuple[int, int, str, str]] = []
    done = 0
    for m in _START.finditer(text):
        if m.start() < done:
            continue
        if _NOT_A_PHONE.search(text[max(0, m.start() - 40):m.start()]):
            continue
        digits = re.sub(r"\D", "", m.group(0))
        pos = m.end()
        while True:
            g = _GROUP.match(text, pos) or (2 <= len(digits) <= 4 and _SLASHED.match(text, pos))  # "086/0000000"
            if not g:
                break
            sep, more = g.group(1), g.group(2)
            low, high = _limits(digits + more)           # "0" then "7700 900123": the kind shows with the next digits
            full = len(digits) >= low
            if len(digits) + len(more) > high or full and ("\n" in sep or more.startswith("0") and len(more) > 2):
                break
            digits += more
            pos = g.end()
        if re.match(r"(?:\d\d-){3}", text[m.start():pos]):      # "01-02-03-04": lotto numbers
            done = pos
            continue
        low, high = _limits(digits)
        if not low <= len(digits) <= high or re.match(r"\d|[.,:]\d\d|\s?(?:euro|[ap]\.?m\b)", text[pos:pos + 6], re.I):
            continue
        key = key_of(digits, "+" in m.group(0))
        if not key:
            continue
        raw = " ".join(text[m.start():pos].split())
        if raw.count("(") != raw.count(")"):
            raw = raw.replace("(", "").replace(")", "")
        out.append((m.start(), pos, key, raw))
        done = pos
        # "094 9000123 / 9000456": the second has the area code of the first
        second = re.compile(r"\s*(?:/|,|&|or)\s*(\d{3}[ \-]?\d{4})(?![\d/])").match(text, pos)
        area = re.match(r"\(?\s?(0\d{1,3})\)?[ \-.]", raw)
        if second and area and not area[1].startswith("08"):
            k = key_of(area[1] + re.sub(r"\D", "", second[1]))
            if k:
                out.append((second.start(1), second.end(1), k, second[1]))
                done = second.end(1)
    for m in _LOCAL.finditer(text):                      # "Tel: 9000123", no area code printed
        if _CUE.search(text[max(0, m.start() - 20):m.start()]) and \
                all(m.end() <= s or m.start() >= e for s, e, _, _ in out):
            out.append((m.start(), m.end(), re.sub(r"\D", "", m.group(0)), m.group(0)))
    for rx in (_EIGHT, _SHORT):
        for m in rx.finditer(text):
            before = text[max(0, m.start() - 40):m.start()]
            if _NOT_A_PHONE.search(before) or any(not (m.end() <= s or m.start() >= e) for s, e, _, _ in out):
                continue
            if rx is _SHORT and not _SHORT_CUE.search(before):
                continue
            out.append((m.start(), m.end(), re.sub(r"\D", "", m.group(0)), m.group(0)))
    for rx in (_EIGHT_SOLID, _FIVE) if directory else (_EIGHT_SOLID,):
        for m in rx.finditer(text):
            before = text[max(0, m.start() - 60):m.start()]
            if _NOT_A_PHONE.search(before) or any(not (m.end() <= s or m.start() >= e) for s, e, _, _ in out):
                continue
            if rx is _EIGHT_SOLID and not _PHONE_WORDS.search(before):
                continue
            out.append((m.start(), m.end(), m.group(0), m.group(0)))
    return sorted(out)


def contacts_in(text: str, directory: bool = False) -> list[tuple[int, int, str, str, str]]:
    """[(start, end, kind, key, as printed)] in printed order."""
    if directory:
        text = re.sub(r"(?<=\d{5})/(?=0\d)", " ", text)     # "00000/087 000 0000": two numbers
    mails = []
    for m in EMAIL_RE.finditer(text):
        addr = re.sub(r"\s", "", m.group(0)).rstrip(".")
        mails.append((m.start(), m.end(), "email", addr.lower(), addr))
    phones = [(s, e, "phone", k, raw) for s, e, k, raw in phones_in(text, directory)
              if all(e <= a or s >= b for a, b, *_ in mails)]
    return sorted(mails + phones)


# ---------------------------------------------------------------- what it is for
_EMPTY_WORDS = set("tel telephone phone ph mob mobile m t e w email mail fax fón fon r post ríomhphost riomhphost contact call "
                   "ring text whatsapp or and at on us our number no by to please the a an for more info information "
                   "details further is in of from with via you can be web website www ie com nó no ar ag glaoigh".split())
_TRAIL = re.compile(r"(?:[\s,;:.\-–—(/|@•*]|\b(?:tel|telephone|phone|ph|mob|mobile|m|t|e|email|e-mail|mail|fón|on|at|or|and|call|"
                    r"ring|text|via|is|by|to|number|no|address)\b\.?)+$", re.I)


def meaningful(words: str) -> bool:
    return any(w not in _EMPTY_WORDS and len(w) > 1 for w in re.findall(r"[^\W\d_]+", words.lower()))


def _tidy(words: str) -> str:
    words = re.sub(r"(?:https?://|www\.)\S+", " ", words)
    words = " ".join(words.split())
    words = _TRAIL.sub("", words).strip(" ,;:.-–—|•*/")
    words = re.sub(r"^(?:(?:and|or|agus|nó)\b\s*)+", "", words, flags=re.I)
    if words.count("(") < words.count(")"):
        words = words.lstrip(") ")
    elif words.count("(") > words.count(")"):
        words = " ".join(words.rsplit("(", 1))
    return " ".join(words.split()).strip(" ,;:.-–—|•*/")


def _shorten(words: str, room: int = 140) -> str:
    if len(words) <= room:
        return words
    cut = words[-room:]
    return "…" + cut[cut.find(" ") + 1:]


def _sentence_start(text: str, pos: int) -> int:
    start = 0
    for m in notices_.ENDS.finditer(text, 0, pos):
        start = m.end()
    return start


def _runs_on(above: str, below: str, width: int) -> bool:
    """True when the line below carries on the sentence of the line above."""
    above, below = above.rstrip(), below.lstrip()
    if not above or re.search(r"[.!?]\W?$", above):
        return False
    return bool(re.match(r"[a-z(&]", below) or re.search(r"(?:,|\b(?:to|on|at|or|and|contact|call|phone|ring|text|email|the|a|"
                                                         r"of|for|with|from|by|please|our|your))$", above, re.I)
                or len(above) >= 0.8 * width)


def words_for(lines: list[str], found: list, n: int, labels: list[str]) -> str:
    """The printed words that say what contact n of this box is for, or ""."""
    text = "\n".join(lines)
    starts = [0]
    for line in lines[:-1]:
        starts.append(starts[-1] + len(line) + 1)
    s, e = found[n][0], found[n][1]
    at = max(i for i, x in enumerate(starts) if x <= s)
    width = max(len(x) for x in lines)
    prev_end = found[n - 1][1] if n else 0
    taken = {max(i for i, x in enumerate(starts) if x <= f[0]) for f in found}

    def upwards(i: int) -> int:
        k = 0
        while i > 0 and k < 2 and i - 1 not in taken and starts[i] >= prev_end and _runs_on(lines[i - 1], lines[i], width):
            i, k = i - 1, k + 1
        return i

    begin = max(starts[at], prev_end)
    own = text[begin:s]
    if meaningful(own):
        if begin == starts[at]:
            begin = max(starts[upwards(at)], prev_end)
        begin = max(begin, _sentence_start(text, s))
        words = _tidy(text[begin:s])
        if meaningful(words):
            return words
    elif n and at - max(i for i, x in enumerate(starts) if x <= found[n - 1][0]) <= 1 and labels[n - 1]:
        return labels[n - 1]                             # "Email:" under a named number, or "... or 087 ..."
    elif at and at - 1 not in taken:
        above = upwards(at - 1)
        begin = max(starts[above], prev_end, _sentence_start(text, starts[at] - 1))
        words = _tidy(text[begin:starts[at]])
        if meaningful(words):
            return words
    after = text[e:found[n + 1][0] if n + 1 < len(found) else len(text)].split("\n")[0]
    if re.match(r"\s*[(\-–—,]", after):
        words = _tidy(re.split(r"[.!?](?:\s|$)", after.strip(" (-–—,"))[0])
        if meaningful(words) and len(words) <= 60:
            return words
    return ""


def heading_of(lines: list[str], bold: bool) -> str:
    """The box's own heading: a short first line in bold or capitals."""
    first = lines[0].strip(" :-–") if len(lines) > 1 else ""
    if not (3 <= len(first) <= 50) or contacts_in(first) or re.search(r"[.!?,]$", first) or not meaningful(first):
        return ""
    return first if bold or first.isupper() or lines[0].rstrip().endswith(":") else ""


# ---------------------------------------------------------------- what is left out (Frank)
_KEPT = re.compile(r"parish (?:office|secretary|priest|e-?mail|phone|cent(?:re|er)|safeguard)|(?<!box )\boffice\b|\bfr\b\.?|\brev\b|\bpriest|"
                   r"\bcurate|sacrist|safeguard|designated|liaison|vincent de paul|\bsvp\b|helpline|samaritans|dioces(?!\w* pilgrimage)|baptism|"
                   r"mass(?:es)? (?:booking|intention|card)|hall booking|bereavement|oifig|sagart", re.I)
_LEFT_OUT = re.compile(
    # tickets and trips
    r"\btickets?\b|\bbook(?:ing)? (?:your |a |my |the )?(?:seats?|places?)\b|\bseats? (?:on|for)\b|\bpilgrimage|\btrip\b|\btours?\b|"
    r"\bholiday to\b|\btravel|\bacademy\b|\bjoin our\b[^.]{0,25}\bteam\b|\blooking for\b[^.]{0,40}\bwork\b|"
    # businesses and adverts
    r"\bltd\b|\bgarages?\b|\btyres\b|heating oil|for sale|to let\b|for rent|free (?:quote|estimate)|plumb|electrician|roofing|paving|painter|decorator|landscap|"
    r"grass cutting|tree surge|window cleaning|\bgrinds\b|tuition|childminder|physio|chiropod|reflexology|\bsalon\b|"
    r"solicitor|accountant|auctioneer|funeral directors?|undertaker|\bhotel\b|restaurant|takeaway|oil (?:prices|delivery)|"
    r"\btutor\b|for (?:an )?appointments?\b|sponsored by|\bpublished by\b|\bto advertise\b|\bpurchas(?:e|ing)\b|"
    r"\bcalendars?\b(?=[^.]{0,80}(?:\bsale\b|available|purchas|[€£]))|fully (?:insured|qualified)|call[- ]?out|"
    # jobs
    r"\bvacanc|\bjob\b|\bcv\b|apply (?:to|by|in writing)|applications? (?:to|by|are|should|for)|closing date|salary|"
    r"(?:part|full)[- ]time (?:position|post|role)", re.I)


# trades, as an advert names them: in a number's own line, or its web address
_TRADE = re.compile(
    r"builder|construction|joinery|carpentry|insulation|plumbing|heating|gutter|roofing|\bsolar\b|electrical|engineering|"
    r"\bmotors?\b|\btaxis?\b|\bbuses\b|coach hire|\bhire\b|veterinary|dental|dentist|optician|hearing|pharmacy|clinic\b|"
    r"insurance|financial|pension|mortgage|credit union|cleaners|valeting|\bcycles\b|supplies|supermarket|supervalu|centra\b|"
    r"furniture|flooring|kitchens|wardrobe|windows|glazing|hardware|florist|flowers by|butcher|bakery|hairdress|barber|"
    r"beauty|boutique|trainer|driving school|montessori|cr[eè]che|pre-? ?school|memorials|headstones|monumental|printers|"
    r"\bfuels?\b|\bcoal\b|\btyres\b|garage|hotel|restaurant|\bcaf[eé]\b|\bbar\b|auctioneer|solicitor|accountant|"
    r"undertaker|funeral|takeaway|salon|\bltd\b|restoration|design/|manufacturing|sports goods|stationery", re.I)
# what stays even on a page that is mostly adverts
_COMMUNITY = re.compile(r"\bclub\b|\bgaa\b|association|\bsociety\b|community (?:centre|council|group)|sports (?:centre|complex)|resource centre|\bfrc\b|frc\.|"
                        r"\binstitute\b|memorial centre|anonymous|al-?anon", re.I)


def advert_pages(notices: list[dict]) -> set[int]:
    """Pages where many numbers stand beside a trade: a page of sponsors."""
    count: dict[int, int] = {}
    for n in notices:
        lines = n["lines"]
        if any(contacts_in(line) for line in lines) and _TRADE.search(" ".join(lines)):
            count[n["page"]] = count.get(n["page"], 0) + sum(bool(contacts_in(line)) for line in lines)
    return {page for page, k in count.items() if k >= 8}


# a dated or one-off event, sale, course, trip or booking: these belong on What's on, not here (Frank 29/12/2026)
_ONE_OFF = re.compile(r"\btickets?\b|booking (?:is )?essential|\bbook (?:a |your |my )?(?:place|seat|spot)|\bto book\b|\bbook now\b|"
                      r"\bregist(?:er|ration)\b|\badmission\b|entry fee|per person|all proceeds|proceeds (?:to|will|go)|fundrais|"
                      r"for sale|\bcourse\b|\bclasses\b|\bworkshop\b|fun run|\bsale\b|\braffle\b|\bconcert\b|\bfestival\b|"
                      r"\bpilgrimages?\b", re.I)
_REGULAR = re.compile(r"\b(?:every|each|weekly|monthly|fortnightly)\b|new members", re.I)
# who stays even when an event is in the same box
_STANDING = re.compile(r"(?<!box )\boffice\b|safeguard|vincent de paul|\bsvp conference|helpline|help ?line|samaritans|anonymous|"
                       r"al-?anon|support group|\bgroup\b|\bchoir\b|ministr|\bcommittee\b|\bsociety\b|\blegion\b|dioces", re.I)


def event_only(words: str, sentence: str, box: str) -> bool:
    """The number stands only in a notice about an event: not the office, a priest or a standing group."""
    said = f"{words} {sentence}"
    if _KEPT.search(words) or _STANDING.search(said) or notices_.PARISH_GROUP.search(box) or notices_.SUPPORT.search(box):
        return False
    if not any(notices_.is_event_sentence(x, box) for x in notices_.sentences(box)):
        return False
    return bool(_ONE_OFF.search(box) or notices_.R_DM.search(box) and not _REGULAR.search(box))


def left_out(label: str, around: str) -> bool:
    return not _KEPT.search(label) and bool(_LEFT_OUT.search(f"{label} {around}"))


# ---------------------------------------------------------------- the newsletter
# a word, a number or a time as print has them; scrambled text layers are mostly something else
_WORD = re.compile(r"\W*(?:[A-ZÁÉÍÓÚ]?[a-záéíóú]+(?:['’\-][A-Za-zÁÉÍÓÚáéíóú]+)*|[A-ZÁÉÍÓÚ’']{2,}|[\d.:/€,\-]+(?:am|pm|st|nd|rd|th)?)\W*$")
_VOWEL = re.compile(r"[aeiouáéíóú\d]", re.I)


_EVERYDAY = set("the and of to in for on at is be will all please our this from with are we you mass parish church "
                "an na ar go agus aifreann le do".split())


def _no_everyday_words(text: str) -> bool:
    """A font with its letters swapped gives words, but never "the" or "agus"."""
    words = re.findall(r"[^\W\d_]{2,}", text.lower())
    return len(words) >= 60 and sum(w in _EVERYDAY for w in words) < 0.02 * len(words)


def _covered(page) -> float:
    """How much of the page is pictures."""
    return sum(abs((notices_.pymupdf.Rect(i["bbox"]) & page.rect).get_area()) for i in page.get_image_info()) \
        / abs(page.rect.get_area())


def unreadable_pages(path: Path) -> tuple[list[int], int]:
    """([pages that are a picture or scrambled], number of pages)"""
    bad = []
    with notices_.pymupdf.open(path) as doc:
        for n, page in enumerate(doc, 1):
            text = notices_.clean(page.get_text())
            tokens = [t for t in text.split() if re.search(r"[^\W_]", t) and not re.fullmatch(r"[^\W\d_]", t)]  # spaced-out titles are not scramble
            if len(text) < 120:
                if page.get_images() or len(page.get_drawings()) > 60:
                    bad.append(n)
            elif len(text) < 300 and _covered(page) >= 0.5:   # a picture under its masthead or web address
                bad.append(n)
            elif len(tokens) >= 30 and \
                    sum(bool(_WORD.match(t) and _VOWEL.search(t)) for t in tokens) < 0.55 * len(tokens) \
                    or _no_everyday_words(text):
                bad.append(n)
        return bad, doc.page_count


def _side_label(rows: list[dict], every: list[dict]) -> str:
    """A number alone in its box: the short label beside it on the same line, or plainly attached just above."""
    row = rows[0]
    size = row["size"]
    beside, above = [], []
    for r in every:
        if r is row or len(r["t"]) > 50 or contacts_in(r["t"]) or not meaningful(r["t"]):
            continue
        if notices_._same_row(r, row) and 0 <= row["x0"] - r["x1"] < 6 * size:
            beside.append((row["x0"] - r["x1"], r["t"]))
        elif 0 <= row["y0"] - r["y1"] + 1 < 0.6 * size and min(r["x1"], row["x1"]) - max(r["x0"], row["x0"]) > 0 \
                and abs((r["x0"] + r["x1"]) - (row["x0"] + row["x1"])) / 2 < 4 * size \
                and not re.search(r"[.!?]$", r["t"]):
            above.append((row["y0"] - r["y1"], r["t"]))
    near = min(beside, default=None) or min(above, default=None)
    return _tidy(near[1]) if near else ""


# "For further information contact ...": a short box that is about the boxes just above it
_FOLLOWS = re.compile(r"\b(?:further|more) (?:information|details|info)\b|^\W*(?:to book\b|booking)", re.I)


def from_notices(notices: list[dict], confirmed: set[str] | None = None) -> tuple[list[dict], int]:
    """(contacts, how many were left out). One entry per number or address.

    From a box read off a picture (``ocr``) only the ``confirmed`` numbers and addresses are taken."""
    best: dict[str, tuple[int, int, dict]] = {}
    dropped: set[str] = set()
    sponsors = advert_pages(notices)
    for order, notice in enumerate(notices):
        mend = _lost_dot if notice.get("ocr") else join_broken
        lines = mend("\n".join(notice["lines"])).split("\n")
        text = "\n".join(lines)
        found = contacts_in(text, notice["page"] in sponsors)
        if not found:
            continue
        heading = heading_of(lines, notice.get("bold", False))
        labels: list[str] = []
        advert = False
        for n, (s, e, kind, key, raw) in enumerate(found):
            words = words_for(lines, found, n, labels)
            if not words and notice["rows"] and len(lines) <= 2 and not meaningful(EMAIL_RE.sub(" ", text)):
                words = _side_label(notice["rows"], notice.get("every") or [])
            if heading and heading.lower() not in words.lower():
                words = _tidy(f"{heading}: {words}" if words else heading)
            labels.append(words)
            if notice.get("ocr") and key not in (confirmed or ()):
                continue
            end = notices_.ENDS.search(text, e)
            # an advert or a trip says so higher up its box, and its number comes at the foot
            above = ""
            if len(text) < 200 and _FOLLOWS.search(text):
                above = "\n".join(line for other in notices[max(0, order - 3):order] if other["page"] == notice["page"]
                                  for line in other["lines"])
            around = f"{above[-700:]} {heading} {text[max(0, s - 700):end.start() if end else len(text)]}"
            own = text[text.rfind("\n", 0, s) + 1:(text + "\n").find("\n", e)]
            said = f"{words} {own}"
            kept = _KEPT.search(said)
            listed = notice["page"] in sponsors
            since = text[found[n - 1][1] if n else 0:s]
            if listed:                # a list of firms: only the words since the last number or address are this one's
                said = f"{since} {raw}"
                kept = _KEPT.search(re.sub(r"(?<!parish )\boffice\b", " ", said, flags=re.I))   # "Office Supplies" is a shop
            if not (listed and n and kind == "phone" and not meaningful(since)):    # a number straight after: as the one before
                advert = not kept and not _COMMUNITY.search(said) \
                    and (listed or notice.get("adverts", False) or bool(_TRADE.search(said)))
            last = notices_.ENDS.search(text, e)
            sentence = text[_sentence_start(text, s):last.start() if last else len(text)]
            if advert or left_out(words, " ".join(around.split())) \
                    or event_only(words, " ".join(sentence.split()), " ".join(f"{above} {text}".split())):
                dropped.add(key)
                continue
            row = {"kind": kind, "key": key, "value": raw, "label": _shorten(words) or UNNAMED[kind],
                   "href": ("mailto:" if kind == "email" else "tel:") + (raw if kind == "email" else key),
                   "page": notice["page"]}
            score = 2 if _KEPT.search(words) else 1 if words else 0
            if key not in best or score > best[key][0]:
                best[key] = (score, order, row)
    rows = [r for _, _, r in sorted(best.values(), key=lambda b: b[1])]
    return rows, len(dropped - set(best))


def join_broken(text: str) -> str:
    """An address broken over two lines inside its domain: "name@gmail.co / m.", "name@parishof / fern.ie"."""
    text = re.sub(r"(@[\w.\-]+\.c)\n(om)\b|(@[\w.\-]+\.co)\n(m)\b", lambda m: "".join(x for x in m.groups() if x), text)
    return re.sub(r"(@[A-Za-z0-9\-]+)\n([a-z0-9\-]*\.(?:ie|com|net|org|co\.uk)\b)", r"\1\2", text)


# ---------------------------------------------------------------- pages that are pictures or scrambled
OCR_SIZES = (2200, 1700)      # width in dots of the page's short side, for the two readings
OCR_PAGES = 20                # most pages read in one newsletter


def ocr_available() -> bool:
    return shutil.which("tesseract") is not None


def _tesseract(page, width: int, folder: str, key: str = "") -> list[list[str]]:
    """The page's blocks of print, each a list of lines. Empty when it cannot be read.

    With CONTACTS_OCR_CACHE set, a page already read (same PDF) is not read again."""
    cache = os.environ.get("CONTACTS_OCR_CACHE")
    kept = Path(cache) / f"{key}-{page.number + 1}-{width}.json" if cache and key else None
    if kept:
        try:
            return json.loads(kept.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    image = Path(folder) / "page.png"
    try:
        dpi = round(width / (min(page.rect.width, page.rect.height) / 72))
        page.get_pixmap(dpi=dpi, colorspace=notices_.pymupdf.csGRAY).save(image)
        out = subprocess.run(["tesseract", str(image), "stdout", "-l", "eng", "--psm", "3", "tsv"], capture_output=True,
                             text=True, errors="replace", timeout=60, check=True,
                             env={**os.environ, "OMP_THREAD_LIMIT": "1"}).stdout
    except (OSError, RuntimeError, ValueError, ZeroDivisionError, subprocess.SubprocessError):
        return []
    paras: dict[tuple, dict[str, list[str]]] = {}
    for row in out.splitlines()[1:]:
        cell = row.split("\t")
        if len(cell) == 12 and cell[0] == "5" and re.search(r"[^\W_]|[@(+/&.,:\-–]", cell[11]):
            paras.setdefault(cell[2], {}).setdefault((cell[3], cell[4]), []).append(cell[11])
    result = [[" ".join(words) for words in lines.values()] for lines in paras.values()]
    if kept:
        try:
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_text(json.dumps(result), encoding="utf-8")
        except OSError:
            pass
    return result


def _lost_dot(text: str) -> str:
    return re.sub(r"(@[A-Za-z0-9\-]+) (ie|com|net|org|co\.uk)\b", r"\1.\2", join_broken(text))


def _found_keys(paras: list[list[str]]) -> set[str]:
    return {c[3] for lines in paras for c in contacts_in(_lost_dot("\n".join(lines)), True)}


def text_version_keys(path: Path | None) -> set[str]:
    """Numbers and addresses in the newsletter's text version."""
    try:
        page = path.read_text(encoding="utf-8", errors="replace") if path else ""
    except OSError:
        return set()
    page = re.sub(r"<(style|script)\b.*?</\1>", " ", page, flags=re.S | re.I)
    page = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(?:br|/p|/div|/li|/h\d)\b[^>]*>", "\n", page)))
    return {c[3] for c in contacts_in(_lost_dot(page), True)}


def _one_off(a: str, b: str) -> bool:
    return "@" not in a and len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1


def ocr_notices(path: Path, bad: list[int], text_keys: set[str]) -> tuple[list[dict], set[str]]:
    """(boxes read off the bad pages, the numbers and addresses two readings agree on)"""
    notices: list[dict] = []
    agreed: set[str] = set()
    if not bad or not ocr_available():
        return notices, agreed
    paper = hashlib.sha256(path.read_bytes()).hexdigest()[:32]
    with tempfile.TemporaryDirectory() as folder, notices_.pymupdf.open(path) as doc:
        for number in bad[:OCR_PAGES]:
            first = _tesseract(doc[number - 1], OCR_SIZES[0], folder, paper)
            one = _found_keys(first)
            sure = one & text_keys
            # a second reading only when something still needs a witness
            again = one - sure or len(bad) == 1 and text_keys - one
            second = _tesseract(doc[number - 1], OCR_SIZES[1], folder, paper) if again else []
            two = _found_keys(second)
            sure |= (one & two) | (two & text_keys)
            unread = text_keys - one - two          # in the text version, one digit off what Tesseract saw: in doubt
            sure = {k for k in sure if k in text_keys or not any(_one_off(k, other) for other in unread)}
            agreed |= sure
            firms = {m.lower() for lines in first for m in _TRADE.findall(" ".join(lines))}
            if not sure:
                continue
            # every block of the first reading (a heading says what a number below it is for), and those of the
            # second that hold what the first missed
            extra = [lines for lines in second if (sure - one) & _found_keys([lines])]
            notices += [dict(page=number, lines=lines, bold=False, rows=[], every=[], ocr=True, adverts=len(firms) >= 5)
                        for lines in first + extra]
    return notices, agreed


def read(path: Path, text_page: Path | None = None) -> dict:
    """{"state": "read" | "partly" | "unreadable", "rows": [...], "left_out": n, "bad_pages": [...]}"""
    try:
        bad, pages = unreadable_pages(path)
        with notices_.pymupdf.open(path) as doc:
            words = " ".join(page.get_text() for page in doc).lower().split()
        printed = [] if len(bad) == pages else [n for n in notices_.pdf_notices(path) if n["page"] not in bad]
        try:
            seen = _found_keys([n["lines"] for n in printed]) if bad else set()
            pictured, agreed = ocr_notices(path, bad, text_version_keys(text_page) - seen if bad else set())
        except Exception as exc:  # the text pages are still read
            print(f"::warning::Contacts: could not read the pictures of {path.name}: {type(exc).__name__}")
            pictured, agreed = [], set()
        rows, out = from_notices(sorted(printed + pictured, key=lambda n: n["page"]), agreed)
    except Exception as exc:  # one broken PDF must not stop the directory
        print(f"::warning::Contacts: could not read {path.name}: {type(exc).__name__}")
        return {"state": "unreadable", "rows": [], "left_out": 0, "bad_pages": []}
    state = "read" if not bad else "partly" if rows else "unreadable"
    return {"state": state, "pictures": any(r["page"] in bad for r in rows), "rows": rows, "left_out": out, "bad_pages": bad, "words": words}
