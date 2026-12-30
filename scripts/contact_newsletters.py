"""Phone numbers and emails read from a parish newsletter PDF, box by box (29/12/2026).

Run by hand every few months: ``python3 scripts/contact_newsletters.py freeze`` reads every
newsletter PDF here, and the last weeks' copies in git, and saves the list in
``parishes/contact_newsletters.json``. The site build only shows that file.

Free rules only: no AI calls, no network. The boxes of print come from
``whats_on_notices.pdf_notices``. What a contact is for is only ever words printed
in its own line or box; when they do not say, we say just that it is printed.

A page that is a picture, or whose text is scrambled, is read with Tesseract (free).
A number or address from such a page is shown only when two separate readings have it
exactly: Tesseract at two sizes, or Tesseract once and the newsletter's own text
version already in the repo (``<parish>-ocr.html``).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from difflib import SequenceMatcher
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
_TLDS = {"com", "ie", "net", "org", "uk", "eu", "info", "church", "irish", "galway", "scot", "london", "cymru", "tv", "me",
         "co", "biz"}


def email_of(text: str, start: int, end: int) -> str | None:
    """The address printed at text[start:end], or None when it is a time, or is cut off or run into other words."""
    addr = re.sub(r"\s", "", text[start:end]).rstrip(".")
    addr = re.sub(r"^e-?mail[.:\-]+", "", addr, flags=re.I).lstrip(".-")
    local, _, domain = addr.partition("@")
    if not local or ".." in addr:
        return None
    cut = re.search(r"([^\W_]+)[._\-]\n ?$", text[max(0, start - 30):start])      # "quill-\nfern@": half a name
    if cut and not re.fullmatch(r"e-?mail|mail", cut[1], re.I):
        return None
    labels = domain.split(".")
    tld = labels[-1].lower()
    if tld not in _TLDS:                                    # "…ie.comand", "….COMTEL": the next word ran into it
        run_on = re.match(r"(com|ie|net|org|uk)(?=(?:and|or|tel|web|website|phone|ph|mob|email|to|for)$)", tld)
        if not run_on:
            return None
        addr = addr[:len(addr) - len(tld) + len(run_on[1])]
        tld = run_on[1]
    if not re.search(r"[^\W\d_]", labels[0]):
        return None
    if re.match(r"(?:gmail|yahoo|hotmail|outlook|eircom|icloud)\.", domain, re.I) and tld not in ("com", "ie", "net", "uk"):
        return None
    if tld not in ("com", "ie", "net", "org", "uk") and re.match(r"\n ?[a-z\-]+\.(?:ie|com)\b", text[end:end + 40]):
        return None                                         # "@parishes.galway\ndiocese.ie": the end is on the next line
    return addr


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
        groups = re.findall(r"\d+", text[m.start():pos])       # "01 - 02 - 03": lotto numbers, no phone is all pairs
        if len(groups) >= 3 and max(map(len, groups)) <= 2:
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
        addr = email_of(text, m.start(), m.end())
        if addr:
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


_MEASURE = set("per hour hours week weeks day days month months year years daily weekly monthly am pm noon mon monday tue tues "
               "tuesday wed wednesday thu thur thurs thursday fri friday sat saturday sun sunday only from until till "
               "open opening".split())
_EIRCODE = re.compile(r"\b(?:[AC-FHKNPRTV-Y]\d{2}|D6W) ?(?=[AC-FHKNPRTV-Y0-9]*\d)[AC-FHKNPRTV-Y0-9]{4}\b")


def says(words: str) -> bool:
    """The words name somebody or something: not only times and amounts ("1 hour per week")."""
    return meaningful(" ".join(w for w in re.findall(r"[^\W\d_]+", words) if w.lower() not in _MEASURE))


def _tidy(words: str) -> str:
    words = re.sub(r"(?:https?://|www\.)\S+", " ", words)
    words = " ".join(words.split())
    words = re.sub(r"\b([^\W\d_]{3,})(?::? \1\b)+", r"\1", words)     # print laid over itself: "Quill Quill Quill"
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
    text = _EIRCODE.sub(lambda m: " " * len(m[0]), "\n".join(lines))      # a postcode says nothing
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
        while i > 0 and k < 2 and i - 1 not in taken and starts[i] >= prev_end and _runs_on(lines[i - 1], lines[i], width) \
                and not (re.search(r"\b20\d\d\b", lines[i - 1]) and notices_.R_DM.search(lines[i - 1])):    # a masthead date
            i, k = i - 1, k + 1
        return i

    begin = max(starts[at], prev_end)
    own = text[begin:s]
    if meaningful(own):
        if begin == starts[at]:
            begin = max(starts[upwards(at)], prev_end)
        begin = max(begin, _sentence_start(text, s))
        words = _tidy(text[begin:s])
        if says(words):
            return words
    elif n and at - max(i for i, x in enumerate(starts) if x <= found[n - 1][0]) <= 1:
        # a new name printed since the last number ("…; Fr Quill,\n087 …") is this one's
        since = text[prev_end:s]
        words = _tidy(re.split(r";", since)[-1])
        if "\n" in since and says(words) and any(w[0].isupper() and w.lower() not in _EMPTY_WORDS | _MEASURE
                                                 for w in re.findall(r"[^\W\d_]{2,}", words)):
            return words
        if labels[n - 1]:
            return labels[n - 1]                         # "Email:" under a named number, or "... or 087 ..."
    elif at and at - 1 not in taken:
        above = upwards(at - 1)
        begin = max(starts[above], prev_end, _sentence_start(text, starts[at] - 1))
        words = _tidy(text[begin:starts[at]])
        if not says(words) and _EIRCODE.search(lines[at - 1]):      # "Quill Hall, Fern. A00 AA00": the whole address line
            words = _tidy(text[max(starts[above], prev_end):starts[at]])
        if says(words):
            return words
    after = text[e:found[n + 1][0] if n + 1 < len(found) else len(text)].split("\n")[0]
    if re.match(r"\s*[(\-–—,]", after):
        words = _tidy(re.split(r"[.!?](?:\s|$)", after.strip(" (-–—,"))[0])
        if says(words) and len(words) <= 60:
            return words
    return ""


def heading_of(lines: list[str], bold: bool) -> str:
    """The box's own heading: a short first line in bold or capitals."""
    first = lines[0].strip(" :-–") if len(lines) > 1 else ""
    if not (3 <= len(first) <= 50) or contacts_in(first) or re.search(r"[.!?,]$", first) or not meaningful(first):
        return ""
    if notices_.R_DM.search(first) or re.search(r"\d ?[ap]\.?m\b|\d[:.]\d\d|[€£]|\bcollection\b", first, re.I):
        return ""                                       # a date, opening hours or a collection is no heading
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
    r"\btenders?\b|advertis(?:e|ing) (?:board|space|sign)|"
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


_PLAIN_WORD = re.compile(r"(?:[A-ZÁÉÍÓÚ]?[a-záéíóú]+|[A-ZÁÉÍÓÚ]+|(?:Mc|Mac|O['’])[A-ZÁÉÍÓÚ][a-záéíóú]+)"
                         r"(?:['’\-](?:[A-ZÁÉÍÓÚ]?[a-záéíóú]+|[A-ZÁÉÍÓÚ]+))*$")


def plain_label(words: str, vocab: set[str] | None = None) -> bool:
    """A label read off a picture is shown only when it is plain words: no digits, no scraps of letters.

    ``vocab``: the words newsletters print as text; with it, every word must be one of them."""
    tokens = [t.strip(".,:;()[]\"“”‘’'!?…") for t in words.split()]
    tokens = [t for t in tokens if t and t not in ("&", "-", "–", "—", "/")]
    parts = [x for t in tokens for x in t.split("/")]
    if not parts or len(parts) > 14 or re.search(r"\d|[@|_=<>{}\\~^*+#€£$%]", words):
        return False
    if not all(_PLAIN_WORD.match(x) and (len(x) > 1 or x in "aAI" or x.isupper() and f"{x}." in words) for x in parts):
        return False
    if any(len(x) > 3 and not _VOWEL.search(x) and "y" not in x.lower() for x in parts):
        return False
    return meaningful(words) and (vocab is None or all(x.lower() in vocab for x in parts if len(x) > 1))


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
        if r is row or len(r["t"]) > 50 or contacts_in(r["t"]) or not says(r["t"]) or re.match(r"\W*[a-z]", r["t"]):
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


MAGAZINE = 12        # more pages than this: a magazine, mostly adverts
# what a number in a magazine must show to be kept
_OURS = re.compile(r"\bparish|church|dioces|\bsvp|every (?:mon|tues|wednes|thurs|fri|satur|sun)day|new members|\bgroup\b|"
                   r"\bchoir\b|ministr|\bcommittee\b", re.I)
_POLITICS = re.compile(r"councillor|\bcllr\b|\bt\.?d\b|oireachtas|senator|fianna|fine gael|sinn f|non[- ]party", re.I)


def ours(said: str) -> bool:
    return not _POLITICS.search(said) and any(rx.search(said) for rx in (
        _OURS, _KEPT, _STANDING, _COMMUNITY, notices_.SUPPORT, notices_.PARISH_GROUP))


def from_notices(notices: list[dict], confirmed: set[str] | None = None, magazine: bool = False,
                 vocab: set[str] | None = None) -> tuple[list[dict], int]:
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
                    or event_only(words, " ".join(sentence.split()), " ".join(f"{above} {text}".split())) \
                    or re.search(r"\b[A-ZÁÉÍÓÚ]\w+ (?:Tours|Travel)\b", own) \
                    or magazine and not ours(f"{words} {heading} {own} {raw}"):
                dropped.add(key)
                continue
            pictured = bool(notice.get("ocr"))
            label = words if not pictured or plain_label(words, vocab) else ""
            row = {"kind": kind, "key": key, "value": raw, "label": _shorten(label) or UNNAMED[kind],
                   "href": ("mailto:" if kind == "email" else "tel:") + (raw if kind == "email" else key),
                   "page": notice["page"], "how": "picture" if pictured else "text",
                   # the line as printed; from a picture it is not reliable enough to show
                   "line": "" if pictured else _shorten(" ".join(own.split()), 160)}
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


def read(path: Path, text_page: Path | None = None, vocab: set[str] | None = None) -> dict:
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
        rows, out = from_notices(sorted(printed + pictured, key=lambda n: n["page"]), agreed, pages > MAGAZINE, vocab)
    except Exception as exc:  # one broken PDF must not stop the directory
        print(f"::warning::Contacts: could not read {path.name}: {type(exc).__name__}")
        return {"state": "unreadable", "rows": [], "left_out": 0, "bad_pages": []}
    state = "read" if not bad else "partly" if rows else "unreadable"
    return {"state": state, "pictures": any(r["page"] in bad for r in rows), "rows": rows, "left_out": out, "bad_pages": bad, "words": words}


# ---------------------------------------------------------------- freeze: read once, save, show the saved list
WEEKS = 12          # how far back in git the newsletters are read
_ROLES = [("office", r"parish (?:office|secretary|e-?mail|phone)|(?<!box )\boffice\b"),
          ("parish priest", r"parish priest|\bP\.?P\b|\badministrator\b|\bmoderator\b"),
          ("curate", r"\bcurate\b|\bC\.?C\b"), ("sacristan", r"sacrist"),
          ("safeguarding", r"safeguard|designated liaison|\bDLP\b"), ("svp", r"vincent de paul|\bSVP\b|\bSVDP\b")]
_PERSON = re.compile(r"\b(?:Fr|Sr|Deacon|Rev)\b\.? +((?:[A-ZÁÉÍÓÚ][\w'’]+)(?: +[A-ZÁÉÍÓÚ][\w'’]+)?)")


def roles(label: str) -> set[str]:
    """The jobs and priests a label names."""
    if label in UNNAMED.values():
        return set()
    got = {name for name, rx in _ROLES if re.search(rx, label, re.I)}
    return got | {m[1].split()[-1].lower() for m in _PERSON.finditer(label)}


def _near(a: str, b: str) -> bool:
    return a != b and (_one_off(a, b) or "@" in a and len(a) > 8 and SequenceMatcher(None, a, b).ratio() >= 0.93
                       and abs(len(a) - len(b)) <= 1)


def superseded(old: dict, newer: list[dict]) -> bool:
    """A newer week prints another number or address for the same job or person."""
    name = lambda r: "" if r["label"] in UNNAMED.values() else " ".join(re.findall(r"[^\W\d_]+", r["label"].lower()))
    mine = roles(old["label"])
    after = lambda r: r.get("current") and not old.get("current") or r["when"] > old["when"]  # noqa: E731
    return any(r["kind"] == old["kind"] and r["key"] != old["key"] and after(r)
               and (name(old) and name(old) == name(r) or mine & roles(r["label"])
                    or _near(old["key"], r["key"]) and (not name(old) or not name(r)))
               for r in newer)


_PASSING = re.compile(r"\bthis (?:coming )?(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day|week(?:end)?)\b|pilgrimage|closing date", re.I)


def merge(versions: list[tuple[date, list[dict], bool]]) -> tuple[list[dict], Counter]:
    """One parish's copies, [(date of the newsletter, rows, is it the one up now)], into one list: the newest print wins.

    The newsletter up now is the newest whatever date it is given. A contact missing from it is kept only if nothing newer
    has taken its place, and it was printed in two weeks or says it is a parish job (_KEPT)."""
    best: dict[str, dict] = {}
    for when, rows, current in sorted(versions, key=lambda v: (v[2], v[0]), reverse=True):
        for r in rows:
            if r["key"] not in best:
                best[r["key"]] = dict(r, when=when, seen={when}, current=current)
                continue
            kept = best[r["key"]]
            kept["seen"].add(when)
            if kept["label"] in UNNAMED.values() and r["label"] not in UNNAMED.values() \
                    and not (kept.get("how") == "picture" and re.search(r"\d", r["label"])):
                kept.update(label=r["label"])
    out, counts = [], Counter()
    for r in best.values():
        if not r["current"]:
            if superseded(r, list(best.values())):
                counts["superseded"] += 1
                continue
            if _PASSING.search(f"{r['label']} {r.get('line', '')}"):        # a notice for that week only
                counts["passing"] += 1
                continue
            if len(r["seen"]) < 2 and not _KEPT.search(r["label"]):
                counts["seen_once"] += 1
                continue
            counts["from_history"] += 1
        row = dict(r, seen=len(r["seen"]), date=f"{r['when']:%d/%m/%Y}")
        del row["when"], row["current"]
        out.append(row)
    return out, counts


def words_of(pdf: Path) -> set[str]:
    """The words in the newsletter's text."""
    try:
        with notices_.pymupdf.open(pdf) as doc:
            text = notices_.clean(" ".join(page.get_text() for page in doc))
    except Exception:
        return set()
    return set(re.findall(r"[^\W\d_]{2,}", text.lower()))


def _git(root: Path, *args: str, stdin: bytes | None = None) -> bytes:
    try:
        return subprocess.run(["git", "-C", str(root), *args], input=stdin, capture_output=True, check=True,
                              timeout=600).stdout
    except (OSError, subprocess.SubprocessError):
        return b""


def history(root: Path, site: Path, weeks: int) -> dict[tuple[str, str], list[tuple[str, str, str]]]:
    """{(diocese, parish key): [(PDF blob, page blob, date committed)]}, the last copy of each week in git.

    Dated copies ("<parish>-issue-2026-12-13.pdf") are the same parish's. In a shallow clone run first:
    git fetch --shallow-since="13 weeks ago" origin main"""
    try:
        folder = (site / "parishes").resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return {}
    since = (date.today() - timedelta(weeks=weeks)).isoformat()
    log = _git(root, "log", "--no-renames", "--raw", "--no-abbrev", f"--since={since}", "--format=@%cs", "--", folder)
    blobs: dict[tuple, str] = {}
    for line in log.decode("utf-8", "replace").splitlines():
        if line.startswith("@"):
            when = line[1:]
        elif line.startswith(":"):
            meta, name = line.split("\t", 1)
            blob = meta.split()[3]
            if set(blob) != {"0"}:
                blobs.setdefault((name, date.fromisoformat(when).isocalendar()[:2]), (blob, when))
    out: dict[tuple, list] = {}
    for (name, week), (blob, when) in blobs.items():
        parts = name[len(folder) + 1:].split("/")
        if len(parts) == 2 and parts[1].endswith(".pdf"):
            key = re.sub(r"-issue-\d{4}-\d{2}-\d{2}$", "", parts[1][:-4])
            page = blobs.get((name[:-4] + ".html", week), ("", ""))[0]
            out.setdefault((parts[0], key), []).append((blob, page, when))
    return out


def _holding(page: Path) -> bool:
    return page.exists() and bool(re.search(r'name="pp-holding-page"|\sdata-no-bulletin\s*=\s*["\']1',
                                            page.read_text(encoding="utf-8", errors="replace")))


def _same_series(readings: list[tuple[date, dict, bool]], common: set[str]) -> list[tuple[date, list[dict], bool]]:
    """Leaves out an old copy that is another parish's paper: it shares no number of its own with the other weeks."""
    keys = [{r["key"] for r in reading["rows"]} - common for _, reading, _ in readings]
    now = set().union(set(), *(k for k, (_, _, current) in zip(keys, readings) if current))
    out = []
    for i, (when, reading, current) in enumerate(readings):
        others = now or set().union(set(), *(k for j, k in enumerate(keys) if j != i))
        if current or keys[i] & others:
            out.append((when, reading["rows"], current))
    return out


def freeze(site: Path, out: Path, weeks: int = WEEKS, status_path: Path | None = None, root: Path | None = None) -> dict:
    """Read every newsletter under site/parishes, and its last weeks in git, and save the list to ``out``."""
    try:
        from scripts import contact_directory as directory
    except ImportError:
        import contact_directory as directory
    if not available():
        raise SystemExit("No PDF reader (pip install pymupdf): nothing saved.")
    if not ocr_available():
        raise SystemExit("No Tesseract: newsletters that are pictures could not be read. Nothing saved.")
    root = root or directory.ROOT
    try:
        status = json.loads((status_path or directory.STATUS_PATH).read_text(encoding="utf-8")).get("parishes") or {}
    except (OSError, ValueError):
        status = {}
    now: dict[tuple, Path] = {}
    for dio in directory.DIOCESES:
        for pdf in sorted((site / "parishes" / dio).glob("*.pdf")):
            if not re.search(r"-issue-\d{4}-\d{2}-\d{2}$", pdf.stem) and not _holding(pdf.with_suffix(".html")):
                now[dio, pdf.stem] = pdf
    past: dict[tuple, list] = {}
    for (dio, key), versions in (history(root, site, weeks) if weeks > 1 else {}).items():
        k = (dio, f"{key}-full") if (dio, f"{key}-full") in now else (dio, key)     # one parish, one list
        # an old copy under a name that is no parish's now is not used
        if dio in directory.DIOCESES and (k in now or (status.get(key) or {}).get("display_name")):
            past.setdefault(k, []).extend(versions)
    papers = sorted(set(now) | set(past))
    if not papers:
        raise SystemExit(f"No newsletters under {site / 'parishes'}: nothing saved.")
    dioceses: dict[str, dict] = {}
    counts: Counter = Counter()
    with tempfile.TemporaryDirectory() as folder, ProcessPoolExecutor() as pool:
        jobs: list[tuple[tuple, Path, Path | None, date | None]] = []       # (paper, pdf, text version, None = current)
        current_bytes = {k: hashlib.sha256(p.read_bytes()).digest() for k, p in now.items()}
        for k, pdf in now.items():
            jobs.append((k, pdf, pdf.with_name(pdf.stem + "-ocr.html"), None))
        dates = {k: set() for k in past}                  # one copy of each dated newsletter is enough
        for k, pdf in now.items():
            if k in dates:
                dates[k].add(directory._newsletter_date(status.get(k[1]) or {}, pdf.with_suffix(".html")))
        for k, versions in past.items():
            for i, (blob, page_blob, committed) in enumerate(sorted(versions, key=lambda v: v[2], reverse=True)):
                raw = _git(root, "cat-file", "blob", blob)
                if not raw or hashlib.sha256(raw).digest() == current_bytes.get(k):
                    continue
                old = Path(folder) / f"{k[0]}-{k[1]}-{i}.pdf"
                old.write_bytes(raw)
                page = old.with_suffix(".html")
                page.write_bytes(_git(root, "cat-file", "blob", page_blob) if page_blob else b"")
                if _holding(page):
                    continue
                printed = directory._newsletter_date({}, page)
                if (printed or committed) in dates[k]:
                    continue
                dates[k].add(printed or committed)
                d, m, y = (printed or "/".join(reversed(committed.split("-")))).split("/")
                jobs.append((k, old, None, date(int(y), int(m), int(d))))
        vocab_counts = Counter(w for words in pool.map(words_of, list(now.values())) for w in words)
        vocab = {w for w, n in vocab_counts.items() if n >= 3}
        print(f"Reading {len(jobs)} newsletters…", flush=True)
        readings = list(pool.map(read, [j[1] for j in jobs], [j[2] for j in jobs], [vocab] * len(jobs), chunksize=4))
    weeks_of: dict[tuple, list] = {}
    latest: dict[tuple, dict] = {}
    for (k, pdf, _, when), reading in zip(jobs, readings):
        if when is None:
            latest[k] = reading
            row = status.get(k[1]) or {}
            printed = directory._newsletter_date(row, pdf.with_suffix(".html"))
            d, m, y = (printed or f"{date.today():%d/%m/%Y}").split("/")
            when, current = date(int(y), int(m), int(d)), True
        else:
            current = False
        weeks_of.setdefault(k, []).append((when, reading, current))
    used = Counter(key for v in weeks_of.values() for key in {r["key"] for _, n, _ in v for r in n["rows"]})
    common = {key for key, n in used.items() if n > 3}          # diocese and national numbers prove nothing
    words_by: dict[str, list[tuple[str, list[str]]]] = {}
    for k in papers:
        if k not in weeks_of:
            continue
        dio, key = k
        base = re.sub(r"-full$", "", key)
        row = status.get(key) or {}
        named = row.get("display_name") or (status.get(base) or {}).get("display_name")
        kept = _same_series(weeks_of[k], common)
        counts["other_papers_skipped"] += len(weeks_of[k]) - len(kept)
        rows, got = merge(kept)
        counts.update(got)
        reading = latest.get(k)
        if reading is None and not rows:
            continue
        when = next((w for w, _, current in weeks_of[k] if current), max(w for w, _, _ in weeks_of[k]))
        reading = reading or {"state": "read", "bad_pages": [], "left_out": 0}
        # one newsletter saved under two parishes gets one "paper" name, so it is shown once
        words = reading.get("words") or []
        paper = next((other_key for other_key, other in words_by.get(dio, []) if same_words(words, other)), key)
        words_by.setdefault(dio, []).append((key, words))
        dioceses.setdefault(dio, {})[key] = {
            "name": html.unescape(str(named or base.replace("-", " ").title())), "base": base, "date": f"{when:%d/%m/%Y}",
            "paper": paper, "state": reading["state"], "pictures": bool(reading.get("pictures")),
            "bad_pages": reading["bad_pages"], "left_out": reading["left_out"], "rows": rows}
    data = {"version": 1, "frozen": date.today().isoformat(),
            "note": "Made by: python3 scripts/contact_newsletters.py freeze", "dioceses": dioceses}
    counts.update(scrub(dioceses))
    save(data, out)
    return dict(counts, papers=sum(map(len, dioceses.values())), older_versions=sum(j[3] is not None for j in jobs),
                contacts=sum(len(n["rows"]) for d in dioceses.values() for n in d.values()))


# ---------------------------------------------------------------- last check before a saved list is published
_YEARS = re.compile(r"\W*(?:19|20)\d\d(?:\s*[\-–/ ]\s*(?:19|20)?\d\d)?\W*")
_CHARITY = re.compile(r"(?:\b(?:RCN|CHY)|charity\s+(?:regist\w+\s+)?(?:no|number|reg)\b)[^\d\n]{0,12}(\d{5,8})", re.I)
_LOST = r"(?:[A-Za-z�\ue000-\uf8ff\x00-\x08]|[A-Za-z]…)"      # what a lost "ti", "fi" or "ft" leaves in front
_AFTER = re.compile(r"[ \-.]{0,2}([1-9]\d{0,3})(?![\d]|[.:]\d|\s?(?:[ap]\.?m\b|noon))", re.I)
_NAME = r"(?:(?:Fr|Sr|Rev|Deacon|Canon|Very Rev|Mr|Mrs|Ms)\b\.? )?[A-ZÁÉÍÓÚ][\w'’\-]+(?: [A-ZÁÉÍÓÚ][\w'’\-]+){0,3}"
_TWO_NAMES = re.compile(rf"({_NAME}) ?[•●]? ?(?:Tel|Ph|Phone|Mob|Mobile)\b[.:]? ?([+\d(][\d ()\-]{{5,}}\d) ?, ?({_NAME}):? ?"
                        r"(?:Tel\b[.:]? ?)?([+\d(][\d ()\-]{5,}\d)")
_SCHOOL_EMAIL = re.compile(r"@[\w.\-]*(?<!fer)(?<!joh)ns\.ie$|@[\w.\-]*(?:school|scoil|college)|^[\w.\-]*(?:school|scoil|college)[\w.\-]*@|\.sch\.uk$", re.I)
_SCHOOL_WORDS = re.compile(r"school|scoil|\bN\.?S\b|national|college|enrol|pupil|principal|gael", re.I)
_DEATH = re.compile(r"(?i:rest in peace|\bR\.I\.P\b|\b\d+(?:st|nd|rd|th) anniversary\b|month['’]?s['’]? mind\b|suaimhneas)|\bRIP\b|"
                    r"(?i:^(?:anniversar\w*|recent(?:ly)? (?:deaths?|deceased)|deaths?))\s*[:\-–]\s*(?!Please\b|To\b)[A-ZÁÉÍÓÚ]")
_HOUSING = re.compile(r"accommodation (?:wanted|needed|required|sought)|\bwanted\s*:.{0,80}(?:suitable place|\brent|\broom|house|"
                      r"apartment|accommodation)|\bto[- ]rent\b|\bfor rent\b|\bto let\b|"
                      r"looking (?:for|to) (?:rent\b|accommodation|an? (?:house|room|apartment|flat)\b)|"
                      r"\b(?:house|room|apartment|flat) wanted", re.I)
_PAYING = re.compile(r"\brevolut\b|\btickets?\b|\b(?:sponsor(?:ship)?|gift|draw|raffle|lotto) (?:cards?|tickets?)\b|"
                     r"\blotto\b|\braffle\b|to book in advance", re.I)
_NOT_PERSONAL = re.compile(r"\bfr\b\.?|priest|\bP\.?P\b|sacrist|helpline|vincent de paul|\bsvp\b|samaritans|\bchoir\b|"
                           r"\bclub\b|\bgroup\b|\bschool\b", re.I)


def _mobile(key: str) -> bool:
    return key.startswith(("+3538", "+447"))


def _unfit(row: dict, charities: set[str]) -> str:
    """Why this saved contact must not be published, or ""."""
    value, label, line = row["value"], row["label"], row.get("line", "")
    said = f"{label} {line}"
    if _HOUSING.search(said):
        return "housing_advert"
    if row["kind"] == "email":
        low = value.lower()
        if low.partition("@")[2].startswith("www.") or re.match(r"e-?mail", low) \
                or re.search(_LOST + re.escape(low), line.lower()):
            return "broken_email"
        return ""
    digits = re.sub(r"\D", "", value)
    if _YEARS.fullmatch(value):
        return "year"
    if digits in charities or row.get("how") == "picture" and value == digits and re.fullmatch(r"20[01]\d{5}", digits):
        return "charity_number"
    at = line.find(value)
    if at >= 0 and len(digits) <= 8:
        after = _AFTER.match(line, at + len(value))
        if after and len(digits + after[1]) <= 11:
            return "truncated_phone"
    if _mobile(row["key"]) and _PAYING.search(said) and not _NOT_PERSONAL.search(said) \
            and not re.search(r"parish office\W{0,4}" + re.escape(value), line, re.I):
        return "payment_number"
    return ""


def scrub(dioceses: dict) -> Counter:
    """Takes out of the saved list, in place, what must not be published; returns what was removed or relabelled."""
    papers = [paper for d in dioceses.values() for paper in d.values()]
    charities = {m[1] for p in papers for r in p["rows"] for m in _CHARITY.finditer(f"{r['label']}\n{r.get('line', '')}")}
    counts: Counter = Counter()
    for paper in papers:
        whys = [_unfit(r, charities) for r in paper["rows"]]
        # the other numbers and addresses of a dropped advert go with it
        adverts = {r["label"] for r, why in zip(paper["rows"], whys)
                   if why == "housing_advert" and r["label"] not in UNNAMED.values()}
        rows = []
        for r, why in zip(paper["rows"], whys):
            why = why or ("housing_advert" if r["label"] in adverts else "")
            if why:
                counts[why] += 1
                continue
            label, rule = r["label"], ""
            two = _TWO_NAMES.search(r.get("line", ""))
            if two and r["value"] in (two[2], two[4]):
                label, rule = two[1] if r["value"] == two[2] else two[3], "two_names"
            if r["kind"] == "email" and _SCHOOL_EMAIL.search(r["value"]) and label != UNNAMED["email"] \
                    and not _SCHOOL_WORDS.search(label.split(":")[0]):
                label, rule = UNNAMED["email"], "school_heading"
            if _DEATH.search(label):
                label, rule = UNNAMED[r["kind"]], "death_label"
            if label != r["label"]:
                counts[rule] += 1
                r = dict(r, label=label)
            rows.append(r)
        paper["rows"] = rows
    return counts


def save(data: dict, out: Path) -> None:
    part = out.with_suffix(".part")
    part.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    part.replace(out)


def same_words(a: list[str], b: list[str]) -> bool:
    if len(a) < 100 or len(b) < 100:
        return False
    m = SequenceMatcher(None, a, b, autojunk=False)
    return m.quick_ratio() >= 0.98 and m.ratio() >= 0.97


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description="Read the newsletters' contacts once and save them.")
    ap.add_argument("command", choices=["freeze"])
    ap.add_argument("--weeks", type=int, default=WEEKS, help="weeks of each PDF to read from git history (1: none)")
    ap.add_argument("--site", type=Path, default=root / "docs")
    ap.add_argument("--out", type=Path, default=root / "parishes" / "contact_newsletters.json")
    args = ap.parse_args(argv[1:])
    print(json.dumps(freeze(args.site, args.out, args.weeks)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
