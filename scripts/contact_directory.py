"""Parish and diocesan contact directories (Frank, 11/12/2026).

Reads the searchable text versions of the diocesan newsletters
(``bulletins/<diocese>-<date>-ocr.html``), finds every phone number, email
address and web link that a parish printed, and lays them out as directories:

* ``/directory/``            — every diocese, plus national helplines that turn
                                up in several dioceses (listed once, here only);
* ``/directory/<diocese>/``  — diocese-wide contacts (safeguarding office,
                                diocesan services, anything printed by several
                                parishes) listed once, then each parish with its
                                own office, priests, SVP, food bank, clubs and
                                groups.

Every contact appears once only. Web links open in a new tab.

Past weeks are kept in ``parishes/contact_directory.json`` so contacts from
the archive stay listed with the date they were last printed.

Usage::

    # add OCR pages (current or archived) to the stored data
    python scripts/contact_directory.py ingest parishes/contact_directory.json FILE_OR_DIR ...
    # Pages deploy: add this week's OCR pages, then write _site/directory/
    python scripts/contact_directory.py build _site [parishes/contact_directory.json]
"""
from __future__ import annotations

import html
import json
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "parishes" / "contact_directory.json"
DIOCESES_PATH = ROOT / "parishes" / "dioceses.json"

# OCR/data key -> (public slug, short name). Order = A-Z by name.
DIOCESES = {
    "achonry": ("achonry", "Achonry"),
    "ardagh": ("ardagh-and-clonmacnoise", "Ardagh & Clonmacnoise"),
    "armagh": ("armagh", "Armagh"),
    "cashel_and_emly": ("cashel-and-emly", "Cashel & Emly"),
    "clogher": ("clogher", "Clogher"),
    "clonfert": ("clonfert", "Clonfert"),
    "cloyne": ("cloyne", "Cloyne"),
    "cork_and_ross": ("cork-and-ross", "Cork & Ross"),
    "derry": ("derry", "Derry"),
    "down_and_connor": ("down-and-connor", "Down & Connor"),
    "dromore": ("dromore", "Dromore"),
    "dublin": ("dublin", "Dublin"),
    "elphin": ("elphin", "Elphin"),
    "ferns": ("ferns", "Ferns"),
    "galway": ("galway-kilmacduagh-and-kilfenora", "Galway, Kilmacduagh & Kilfenora"),
    "kerry": ("kerry", "Kerry"),
    "kildare_and_leighlin": ("kildare-and-leighlin", "Kildare & Leighlin"),
    "killala": ("killala", "Killala"),
    "killaloe": ("killaloe", "Killaloe"),
    "kilmore": ("kilmore", "Kilmore"),
    "limerick": ("limerick", "Limerick"),
    "meath": ("meath", "Meath"),
    "ossory": ("ossory", "Ossory"),
    "raphoe": ("raphoe", "Raphoe"),
    "tuam": ("tuam", "Tuam"),
    "waterford_and_lismore": ("waterford-and-lismore", "Waterford & Lismore"),
}
CONTACT_FILES = {
    "cork_and_ross": "cork_and_ross_contacts.json",
    "down_and_connor": "down_and_connor_contacts.json",
}

OCR_NAME_RE = re.compile(r"^([a-z_]+)-(\d{4}-\d{2}-\d{2})-ocr\.html$")

# ---------------------------------------------------------------- categories
# (key, heading, keyword regex). First match wins, so specific before general.
CATEGORIES = [
    ("safeguarding", "Safeguarding", r"safeguard|designated liaison|child protection|\btusla\b|towards healing|"
     r"protective services|welfare (?:and|&) safety of (?:a )?child|\bdlp\b|\bdsp\b"),
    ("svp", "St Vincent de Paul", r"vincent de paul|\bs\.?\s?v\.?\s?d?\.?\s?p\b|\bsvdp\b"),
    ("food", "Food banks & meals", r"food ?bank|food appeal|food parcel|meals on wheels|soup run|community fridge|"
     r"\bpantry\b|hot meals?|\bfood hub"),
    ("helplines", "Support & helplines", r"samaritans|pieta|\baware\b|\bgrow\b(?! in)|\balone\b|al-?anon|alcoholics anonymous|"
     r"\b(?:aa|na|ga)\b meeting|gamblers anonymous|narcotics anonymous|helpline|help line|bereavement|"
     r"counsell?ing|\baccord\b|cura\b|women'?s aid|men'?s aid|\bmabs\b|crisis pregnancy|\bfirst light\b|"
     r"suicide|mental health|addiction|\bsosad\b|rainbows|\blifeline\b|lifeline|childline|"
     r"senior ?line|seniorline|friends of the elderly|hospice|cancer support|dementia|alzheimer"),
    ("sheds", "Men's & Women's Sheds", r"(?:men|women|mens|womens)['’]?s? ?shed"),
    ("older", "Older people & active retirement", r"active (?:age|retire)|retirement group|senior citizens?|"
     r"day centre|over ?(?:55|60|65)s?|golden years|friendship club|lunch club|tea dance"),
    ("bingo", "Bingo, cards & bowls", r"\bbingo\b|\bbowls?\b|bowling|short mat|whist|card drive|\b45s?\b|forty[- ]?fives?|"
     r"\bbridge club"),
    ("youth", "Youth, schools & families", r"\byouth\b|scouts?\b|guides\b|cub|beavers|foróige|foroige|\bcamp\b|"
     r"parent and toddler|parents? (?:&|and) toddlers?|playgroup|mother and toddler|creche|preschool|"
     r"\bschool\b|holiday club|confirmation class|faith friends|do this in memory"),
    ("music", "Choirs, music & arts", r"\bchoir|choral|singers|music|ceili|céilí|comhaltas|drama|art class|"
     r"\bband\b|dance class|set dancing"),
    ("health", "Health, exercise & wellbeing", r"\byoga\b|pilates|walking group|men on the move|operation transformation|"
     r"parkrun|fitness|exercise|chair aerobics|tai chi|meditation|mindfulness|first aid|defibrillator|\baed\b"),
    ("community", "Community groups & centres", r"community (?:centre|center|group|hall|council|alert|association|"
     r"development|games|garden|cafe|café)|parish (?:centre|hall)|tidy towns|resource centre|family resource|"
     r"credit union|macra|\bica\b|country ?women|\bgaa\b|athletic|club\b|hall\b|men'?s group|women'?s group|"
     r"knitting|craft|library|coffee morning|social services|citizens information|meitheal"),
    ("church_groups", "Church groups & ministries", r"legion of mary|pioneer|knights of|apostolic work|"
     r"prayer group|rosary|divine mercy|charismatic|alpha\b|lourdes|knock|pilgrimage|medjugorje|"
     r"ministry|ministers|eucharistic|sacristan|altar|lector|readers|pastoral (?:council|area)|"
     r"finance committee|cemetery|graveyard|trócaire|trocaire|mission|catechist|rcia|baptism|"
     r"marriage|wedding|funeral|mass (?:card|book|intention)"),
    ("diocese", "Diocesan offices & services", r"\bdiocese\b|diocesan|bishop'?s? house|chancery|vocations|"
     r"pastoral centre|catholic communications|veritas|marriage tribunal"),
    ("priests", "Priests & religious", r"\bfr\.?\s|\bfather\b|\brev\.?\b|\bcanon\b|\bmsgr\b|monsignor|\bp\.?p\.?\b|"
     r"\bc\.?c\.?\b|\bcurate|parish priest|administrator|\bdeacon\b|\bsr\.?\s|\bsister\b|\bbrother\b|an t?áth|"
     r"sagart|\bpriest\b|chaplain|presbytery|parochial house|priests'? house"),
    ("office", "Parish office", r"parish office|parish secretary|secretary|office|oifig|reception|"
     r"bookings?|mass bookings|enquir|newsletter|bulletin|parish (?:phone|tel|email|e-mail|contact)|"
     r"website|web\b|facebook|instagram|parish of\b|parish\b"),
]
CATEGORY_ORDER = [c[0] for c in CATEGORIES] + ["other"]
CATEGORY_HEAD = {c[0]: c[1] for c in CATEGORIES}
CATEGORY_HEAD["other"] = "Other contacts printed in the newsletter"
CATEGORY_RES = [(c[0], re.compile(c[2], re.I)) for c in CATEGORIES]
# Pages for these categories sit at diocese level when a contact is shared.
DIOCESE_WORDS = re.compile(r"diocese|diocesan|safeguard|tusla|garda|helpline|samaritans|pieta|accord|bishop|"
                           r"vocations|towards healing|national|ireland", re.I)

# Never list these: Parish Press itself, generic platforms.
SKIP_EMAILS = re.compile(r"@parishpress\.|@raphoepastoral\.ie$|^(?:noreply|no-reply)@|@example\.", re.I)
SKIP_HOSTS = re.compile(
    r"(?:^|\.)(?:parishpress\.(?:ie|net)|github\.io|google\.[a-z.]+|goo\.gl|forms\.gle|bit\.ly|tinyurl\.com|"
    r"youtube\.com|youtu\.be|vimeo\.com|mcn\.live|churchservices\.tv|churchmedia\.tv|twitter\.com|x\.com|"
    r"wa\.me|whatsapp\.com|zoom\.us|eventbrite\.[a-z.]+|ticketsource\.[a-z.]+|paypal\.[a-z.]+|"
    r"gofundme\.com|idonate\.ie|amazon\.[a-z.]+|apple\.com|maps\.app\.goo\.gl|drive\.google\.com|"
    r"docs\.google\.com|dropbox\.com|wixsite\.com|wordpress\.com|canva\.site)$", re.I)
TLDS = ("ie", "com", "org", "net", "uk", "eu", "info", "church", "irish", "co")

PHONE_RE = re.compile(
    r"(?<![\d/€£.,])(?:"
    r"\+\s?353[\s\-.]*\(?0?\)?[\s\-.]*\d{1,3}(?:[\s\-.]*\d){5,8}"
    r"|\+\s?44[\s\-.]*\(?0?\)?[\s\-.]*\d{2,4}(?:[\s\-.]*\d){6,8}"
    r"|00\s?(?:353|44)(?:[\s\-.]*\d){8,11}"
    r"|\(?0\d{1,4}\)?(?:[\s\-.]*\d){5,9}"
    r"|1[\s\-]?8[05]0(?:[\s\-.]*\d){6}"
    r"|116[\s\-]?123"
    r")(?![\d/])")
EMAIL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._%+\-]*@[A-Za-z0-9][A-Za-z0-9\-]*(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,10}")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"'()]+", re.I)
GENERIC_LABEL = re.compile(
    r"^(?:tel|telephone|phone|ph|t|m|mob|mobile|mobile no|landline|fax|e-?mail|email address|e|w|web|website|"
    r"web site|contact|contacts|contact us|call|ring|text|or|and|at|on|to|by|no|number|tel no|phone no|"
    r"enquiries|info|details|facebook|fb|instagram|online|visit|see|whatsapp|for more information|"
    r"for more info|for further information|for information|further information|more information|"
    r"please contact|please call|please ring|or contact|or call|contact details|reg|office)$", re.I)
TRAIL_WORDS = re.compile(r"(?:[\s,;:\-–—(/|@]|\b(?:tel|telephone|phone|ph|mob|mobile|m|t|e|w|fax|email|e-mail|"
                         r"on|at|or|call|ring|text|contact|contacting|via|is|by|to|number|no|web|website)\b\.?)+$", re.I)
LEAD_WORDS = re.compile(r"^(?:[\s,;:\-–—)|•·*]|\b(?:and|or|also|tel|email)\b)+", re.I)


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


# ---------------------------------------------------------------- contacts in text
def phone_key(raw: str) -> str | None:
    """Digits in one international form, or None if it isn't a usable number."""
    d = re.sub(r"\D", "", raw)
    if d.startswith(("00353", "0044")):
        raw, d = "+" + d[2:], d[2:]
    if raw.strip().startswith("+"):
        if d.startswith("3530"):
            d = "353" + d[4:]
        if d.startswith("440"):
            d = "44" + d[3:]
        if d.startswith("353") and 11 <= len(d) <= 12:
            return "+" + d
        if d.startswith("44") and len(d) == 12:
            return "+" + d
        return None
    if d == "116123":
        return "116123"
    if re.fullmatch(r"18[05]0\d{6}", d):
        return d
    if not d.startswith("0") or d.startswith("00"):
        return None
    if d.startswith("028") and len(d) == 11:       # Northern Ireland from NI
        return "+44" + d[1:]
    if d.startswith("048") and len(d) == 11:       # Northern Ireland from the Republic
        return "+44" + "28" + d[3:]
    if d.startswith("07") and len(d) == 11:        # UK mobile
        return "+44" + d[1:]
    if d.startswith("08") and len(d) == 10:        # Irish mobile or 0818
        return "+353" + d[1:]
    if len(d) in (9, 10) and not d.startswith("08"):
        return "+353" + d[1:]                      # Irish landline (01, 021, 074 …)
    return None


def tel_href(key: str) -> str:
    return "tel:" + key


def email_ok(addr: str) -> bool:
    if SKIP_EMAILS.search(addr):
        return False
    host = addr.rsplit("@", 1)[-1].lower()
    tld = host.rsplit(".", 1)[-1]
    return tld in TLDS and ".." not in host and len(addr) <= 80


def url_info(raw: str) -> tuple[str, str] | None:
    """(key, href) for a web link worth listing, else None."""
    url = raw.rstrip(".,;:!?)]’'\"")
    href = url if re.match(r"https?://", url, re.I) else "https://" + url
    m = re.match(r"https?://([^/?#]+)(/[^?#]*)?", href, re.I)
    if not m:
        return None
    host = m.group(1).lower().split("@")[-1].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    if "." not in host or host.rsplit(".", 1)[-1] not in TLDS + ("ie",) and not host.endswith(".co.uk"):
        return None
    if SKIP_HOSTS.search(host):
        return None
    path = (m.group(2) or "/").rstrip("/")
    if host in ("facebook.com", "m.facebook.com", "fb.com", "instagram.com"):
        if not path or path.count("/") > 2 or re.search(r"/(?:events|photos|posts|videos|share|watch|story)", path):
            return None
        host = "facebook.com" if "facebook" in host or host == "fb.com" else host
    elif path.count("/") > 2 or re.search(r"\.(?:pdf|jpe?g|png|docx?)$", path, re.I):
        return None   # a document or deep article, not a contact page
    key = (host + path).lower()
    return key, href


class Found:
    __slots__ = ("kind", "key", "value", "href", "label", "context", "about")

    def __init__(self, kind, key, value, href, label, context, about=""):
        self.about = about
        self.kind, self.key, self.value, self.href = kind, key, value, href
        self.label, self.context = label, context


LIGATURES = {"ĸ": "ffi", "ī": "ff", "Į": "fi", "Ĳ": "fl", "ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "□": ""}


def fix_ocr(text: str) -> str:
    for a, b in LIGATURES.items():
        text = text.replace(a, b)
    return re.sub(r"(?<=[a-z])%(?=[a-z])|(?<=\b)%(?=on|ons|onal|ve)", "ti", text)


NAME_AFTER_VERB = re.compile(
    r"(?i:contact(?:ing)?|call(?:ing)?|phone|phoning|ring(?:ing)?|text(?:ing)?|e-?mail(?:ing)?|speak to|talk to|"
    r"tickets? (?:are )?(?:available )?from|available from|names? to|give (?:your|their) names? to|"
    r"in touch with|organiser|organizer|coordinator|co-ordinator|secretary|chairperson|treasurer)\s*:?\s+"
    r"(?:either\s+|our\s+|the\s+)?"
    r"((?:(?:Fr|Sr|Rev|Mr|Mrs|Ms|Dr|Br|Canon|Msgr)\.?\s+)?[A-ZÁÉÍÓÚ][\w'’.\-]+(?:\s+(?:[A-ZÁÉÍÓÚ][\w'’.\-]+|Ó|Ní|Nic|Mac|de|O’\w+|O'\w+)){0,3})"
    r"(?:\s+(?:at|in|of)\s+([A-Z][\w'’&\-]+(?:\s+[A-Z][\w'’&\-]+){0,3}))?"
    r"(?:\s*[,(\-–]?\s*(?:on|at|by|via|tel\.?|phone|ph|mob(?:ile)?|m|t|e|email|e-mail|number|no\.?)\b)?\s*\W*$")
JUNK_HEAD = re.compile(
    r"anniversar|deceased|\brip\b|requiescant|month'?s mind|mass(?:es)? (?:times|intentions|this week)|intentions|"
    r"readings?\b|psalm|alleluia|gospel|collection|^notices?$|parish notices|community notices|weekly notices|"
    r"recently|confessions?$|we pray|pray for|cuimhneach|freagra|^sunday|^saturday|^monday|^tuesday|"
    r"^wednesday|^thursday|^friday|week beginning|ordinary time|advent|lent\b|easter|christmas|"
    r"adoration|baptisms?$|^masses?$|^weekend mass|eternal rest|sympathy|condolence|^dublin$|^belfast$|"
    r"^contact any|^the following|^addresses$|^page \d|scan to|donate$|^parish$|^confidential$|"
    r"^notices for|\bdeadline\b|^\d", re.I)
ABBREV = re.compile(r"\b(tAth|Ath|Áth|Fr|Rev|Sr|Dr|St|Mr|Mrs|Ms|Br|No|Tel|Co|Msgr|Ph|Mob|Ext|Rd|Ave|Pl|P\.P|C\.C|Adm|Ltd|Mt|Nr)\.", re.I)
SENTENCEY_RAW = re.compile(r"[.!?]\s|\b(?:please|will|would|for more|further|you|your|if|we|our|is|are|the|can|"
                       r"anyone|wishing|interested|like to|who|when|available|tickets?|book|booking)\b", re.I)


class _Sentencey:
    def search(self, text):
        return SENTENCEY_RAW.search(ABBREV.sub(r"\1", text))


SENTENCEY = _Sentencey()


def _who(prefix: str) -> str:
    """A name just before the number in a sentence: 'please contact Mary on' -> 'Mary'."""
    m = NAME_AFTER_VERB.search(prefix[-120:])
    if not m:
        return ""
    who = m.group(1).rstrip(".")
    if m.group(2):
        who += ", " + m.group(2)
    return who


def _clean_label(text: str) -> str:
    text = fix_ocr(re.sub(r"\s+", " ", text).strip())
    for _ in range(3):
        text = TRAIL_WORDS.sub("", text).strip()
        text = LEAD_WORDS.sub("", text).strip()
    text = text.strip(" .,:;-–—()[]|/•·*'\"")
    if len(text) > 70:   # keep the end of a long sentence: the name is usually last
        cut = text[-70:]
        sp = cut.find(" ")
        text = "…" + (cut[sp + 1:] if 0 <= sp < 20 else cut)
    return text


def _good_label(text: str) -> bool:
    t = text.strip(" .…")
    if re.match(r"[a-z]", t) and not re.match(r"(?:c/o|an t|na |www\.)", t):
        return False                                   # a sentence fragment: "to register WhatsApp"
    if re.fullmatch(r"[A-Z]\d{2}\s?[A-Z0-9]{4}", t):  # an Eircode
        return False
    return len(re.sub(r"[^A-Za-zÀ-ÿ]", "", t)) >= 3 and not GENERIC_LABEL.match(t)


def _sentence_around(line: str, s: int, e: int) -> str:
    """The sentence(s) holding a token, for the quote under each contact."""
    starts = [0] + [m.end() for m in re.finditer(r"[.!?](?=\s+[A-Z(])\s+", line) if m.end() <= s]
    k = len(starts) - 1
    while k > 0 and s - starts[k] < 140 and e - starts[k - 1] < 230:   # keep earlier sentences that set the scene
        k -= 1
    st = starts[k]
    m = re.search(r"[.!?](?=\s+[A-Z(])", line[e:])
    en = e + m.end() if m else len(line)
    out = line[st:en].strip()
    if len(out) > 220:
        out = out[:217].rsplit(" ", 1)[0] + "…"
    return out


def _name_from_line(text: str) -> str:
    """A short line above the number that names something; 'St Vincent de Paul: If you…' -> the bit before ':'."""
    if EMAIL_RE.search(text) or URL_RE.search(text) or PHONE_RE.search(text):
        return ""
    head = text.split(":", 1)[0] if ":" in text else text
    cand = _clean_label(head)
    if _good_label(cand) and len(cand.split()) <= 7 and not SENTENCEY.search(cand) and not JUNK_HEAD.search(cand):
        return cand
    return ""


def _title_like(text: str) -> str:
    """A heading-like line: what a notice is about ('Service of Remembrance', 'Ardara Bingo')."""
    if EMAIL_RE.search(text) or URL_RE.search(text) or PHONE_RE.search(text):
        return ""
    t = text.split(":", 1)[0] if ":" in text and len(text.split(":", 1)[0].split()) <= 8 else text
    t = _clean_label(t)
    if not _good_label(t) or JUNK_HEAD.search(t) or GENERIC_LABEL.match(t) or len(t.split()) > 9:
        return ""
    if SENTENCEY.search(t) and not t.isupper():
        return ""
    return t


def _is_heading(lines, j) -> bool:
    return lines[j][1] == lines[j][0]


def _ends_sentence(text: str) -> bool:
    return bool(re.search(r"[.!?]['’\")]?\s*$", text))


def _topic(lines: list[tuple[str, str]], i: int, label: str) -> str:
    """What a notice is about: its heading, or a title line at the start of the same notice.

    Stops at the end of the previous notice (a line ending '.') so a title is never
    borrowed from the notice above."""
    for j in range(i - 1, max(-1, i - 7), -1):
        text = lines[j][1]
        if _is_heading(lines, j):
            t = _title_like(text)
            return t if t and _norm(t) not in _norm(label) else ""
        if _ends_sentence(text) or EMAIL_RE.search(text) or PHONE_RE.search(text):
            return ""                                  # the notice above ended (or was another contact)
        t = _title_like(text)
        if t and (t.isupper() or text.rstrip().endswith(":")) and _norm(t) not in _norm(label):
            return t
    return ""


CONNECT_END = re.compile(r"(?:,|\b(?:to|on|at|or|and|contact|contacting|call|phone|ring|text|email|the|a|of|for|"
                         r"with|from|by|please|is|are|be|in|our|your|their|via))\s*$", re.I)


def _continues(prev: str, nxt: str) -> bool:
    """True when nxt carries on the same sentence as prev (OCR line breaks)."""
    if _ends_sentence(prev) or prev.rstrip().endswith(":"):
        return False
    return bool(re.match(r"[a-z(&]", nxt.lstrip())) or bool(CONNECT_END.search(prev)) or len(prev) > 70


def _paragraph(lines: list[tuple[str, str]], i: int) -> tuple[str, int]:
    """The sentence text around line i (OCR splits sentences over lines) and line i's offset in it."""
    start = i
    while start - 1 >= 0 and i - start < 3 and not _is_heading(lines, start - 1) \
            and _continues(lines[start - 1][1], lines[start][1]):
        start -= 1
    end = i
    while end + 1 < len(lines) and end - i < 2 and not _is_heading(lines, end + 1) \
            and _continues(lines[end][1], lines[end + 1][1]):
        end += 1
    parts = [lines[k][1] for k in range(start, end + 1)]
    offset = sum(len(x) + 1 for x in parts[: i - start])
    return " ".join(parts), offset


def contacts_in_lines(lines: list[tuple[str, str]]) -> list[Found]:
    """lines: (heading, text) pairs in reading order for one parish section."""
    found: list[Found] = []
    last_label, last_i = "", -10
    for i, (heading, line) in enumerate(lines):
        spans = []
        for m in EMAIL_RE.finditer(line):
            spans.append(("email", m.start(), m.end(), m.group(0)))
        taken = [(s, e) for _, s, e, _ in spans]

        def free(s, e):
            return all(e <= a or s >= b for a, b in taken)

        for m in URL_RE.finditer(line):
            if free(m.start(), m.end()):
                spans.append(("web", m.start(), m.end(), m.group(0)))
                taken.append((m.start(), m.end()))
        for m in re.finditer(r"(?:facebook\.com|fb\.com)/[A-Za-z0-9.\-_/?=]+", line, re.I):
            if free(m.start(), m.end()):
                spans.append(("web", m.start(), m.end(), "https://www." + m.group(0)))
                taken.append((m.start(), m.end()))
        for m in PHONE_RE.finditer(line):
            if free(m.start(), m.end()):
                before = line[max(0, m.start() - 12):m.start()].lower()
                if re.search(r"(?:chy|rcn|cro|charity|reg(?:istered)?\.?|no\.?)\s*$", before) and "tel" not in before:
                    continue
                if re.search(r"\b(?:iban|bic|bofi|aib|sort code|account|a/c)\b", line[max(0, m.start() - 45):m.start()], re.I):
                    continue                                  # bank details, not a phone number
                spans.append(("phone", m.start(), m.end(), m.group(0)))
                taken.append((m.start(), m.end()))
        # "Facebook" heading followed by an @handle
        if heading.strip().lower() == "facebook" and not spans:
            m = re.fullmatch(r"\s*@([A-Za-z0-9.]{3,60})\s*", line)
            if m:
                h = m.group(1)
                found.append(Found("web", f"facebook.com/{h.lower()}", f"facebook.com/{h}",
                                   f"https://www.facebook.com/{h}", last_label if i - last_i <= 8 else "",
                                   "Facebook"))
        if not spans:
            continue
        spans.sort(key=lambda s: s[1])
        near = heading and heading != line and any(i - b >= 0 and lines[i - b][1] == heading for b in range(1, 3))
        head = _clean_label(heading) if near else ""
        generic_head = bool(near and (GENERIC_LABEL.match(head) or head.lower() in ("web", "email", "e-mail")))
        if not _good_label(head) or len(head) > 60 or JUNK_HEAD.search(head) or generic_head:
            head = ""
        prev_end = 0
        for kind, s, e, raw in spans:
            if kind == "phone":
                key = phone_key(raw)
                if not key:
                    continue
                value, href = re.sub(r"\s+", " ", raw).strip().strip("()").strip(), tel_href(key)
                if value.count("(") != value.count(")"):
                    value = value.replace("(", "").replace(")", "")
            elif kind == "email":
                if not email_ok(raw):
                    continue
                key = raw.lower()
                value, href = raw, "mailto:" + raw
            else:
                info = url_info(raw)
                if not info:
                    continue
                key, href = info
                value = re.sub(r"^https?://(?:www\.)?", "", raw, flags=re.I).rstrip("/.,;:")
            prefix = line[prev_end:s]
            own = _clean_label(prefix)
            if not (_good_label(own) and len(own.split()) <= 7 and not SENTENCEY.search(own)
                    and not own.startswith("…") and not JUNK_HEAD.search(own)):
                own = ""
            who = "" if own else _who(prefix)
            label = own or who
            if head and (not label or (who and _norm(who) not in _norm(head))):
                label = f"{head} — {who}" if who else head
            if not label and i >= 1:
                label = _name_from_line(lines[i - 1][1])
            if not label:
                # "Facebook"/"Email" sub-headings under one block: same name as the line before
                if (generic_head or not prefix.strip(" :-–")) and i - last_i <= 4 and last_label:
                    label = last_label
            if not label:
                for back in range(2, 4):
                    if i - back < 0:
                        break
                    label = _name_from_line(lines[i - back][1])
                    if label:
                        break
            if label:
                last_label, last_i = label, i
            para, off = _paragraph(lines, i)
            window = _sentence_around(para, off + s, off + e)
            section = _clean_label(heading) if heading and heading != line else ""
            if not _good_label(section) or JUNK_HEAD.search(section) or GENERIC_LABEL.match(section):
                section = ""
            context = fix_ocr((section + " | " if section else "") + window)[:240]
            namey = bool(re.fullmatch(r"(?:(?:Fr|Sr|Mr|Mrs|Ms|Dr)\.?\s+)?[A-ZÁÉÍÓÚ][\w'’\-]+(?:\s+[A-ZÁÉÍÓÚ][\w'’\-]+){0,2}",
                                      label or "")) and category_for(label, "") == "other"
            about = _topic(lines, i, label) if (namey or not label) else ""
            if not label and about:
                label, about = about, ""
            if not label and not about and len(re.sub(r"[^A-Za-z]", "", window.replace(raw, ""))) < 25:
                prev_end = e
                continue                                  # nothing says what this number is for
            found.append(Found(kind, key, value, href, label, context, about))
            prev_end = e
    return found


def category_for(label: str, context: str) -> str:
    for text in (label, context):
        for key, rx in CATEGORY_RES:
            if text and rx.search(text):
                return key
    return "other"


# ---------------------------------------------------------------- OCR pages
BODY_START = re.compile(r'id="ocr-text"[^>]*>')
MASTHEAD_RE = re.compile(r'<header class="ocr-parish-masthead"[^>]*data-parish-name="([^"]*)"[^>]*>.*?</header>', re.S)
BLOCK_RE = re.compile(r"<(h[1-6]|p|li|td|th)\b([^>]*)>(.*?)</\1>", re.S)


def _block_text(inner: str) -> str:
    # keep hrefs of mailto/http links whose text is shortened
    inner = re.sub(r"<br\s*/?>", "\n", inner)
    inner = re.sub(r'<a [^>]*href="mailto:([^"]+)"[^>]*>(.*?)</a>',
                   lambda m: m.group(2) if "@" in m.group(2) else html.unescape(m.group(1)), inner, flags=re.S)
    inner = re.sub(r"<[^>]+>", "", inner)
    return html.unescape(inner)


def parse_ocr(page: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """[(parish display name, [(heading, line), ...])] — empty if no parish headers."""
    m = BODY_START.search(page)
    if not m:
        return []
    body = page[m.end():]
    end = body.find('<button class="scroll-top-btn"')
    if end > 0:
        body = body[:end]
    heads = list(MASTHEAD_RE.finditer(body))
    out = []
    for n, h in enumerate(heads):
        chunk = body[h.end(): heads[n + 1].start() if n + 1 < len(heads) else len(body)]
        name = html.unescape(h.group(1)).strip()
        lines: list[tuple[str, str]] = []
        heading = ""
        for b in BLOCK_RE.finditer(chunk):
            tag, attrs, inner = b.groups()
            if 'class="page-label"' in attrs:
                continue
            text = _block_text(inner)
            if tag[0] == "h" or "b-head" in attrs or "b-sub" in attrs:
                heading = re.sub(r"\s+", " ", text).strip()
                lines.append((heading, heading))
                continue
            for line in text.split("\n"):
                line = re.sub(r"[ \t ]+", " ", line).strip()
                if line:
                    lines.append((heading, line))
        out.append((name, lines))
    return out


# ---------------------------------------------------------------- data store
def load_data(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"note": "Contacts printed in parish newsletters. Built by scripts/contact_directory.py.",
            "pages_seen": {}, "dioceses": {}}


def save_data(data: dict, path: Path) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def ingest_page(data: dict, diocese: str, issue: str, page: str) -> int:
    """Add one OCR page's contacts. Newer issues win the label. Returns contacts seen."""
    if diocese not in DIOCESES:
        return 0
    seen = 0
    dio = data["dioceses"].setdefault(diocese, {})
    for parish, lines in parse_ocr(page):
        if not parish:
            continue
        pdata = dio.setdefault(parish, {})
        for f in contacts_in_lines(lines):
            row = pdata.get(f.key)
            if row is None:
                row = pdata[f.key] = {"kind": f.kind, "value": f.value, "href": f.href, "label": f.label,
                                      "context": f.context, "about": f.about,
                                      "first": issue, "last": issue, "issues": [issue]}
            else:
                if issue not in row["issues"]:
                    row["issues"].append(issue)
                    row["issues"].sort()
                if issue >= row["last"]:
                    row["last"] = issue
                    row.update(value=f.value, href=f.href)
                    if f.label or not row["label"]:   # name, topic and quote always from the same sighting
                        row.update(label=f.label, context=f.context, about=f.about)
                elif not row["label"] and f.label:
                    row.update(label=f.label, context=f.context, about=f.about)
                row["first"] = min(row["first"], issue)
            seen += 1
    return seen


def ingest_paths(data: dict, paths: list[Path]) -> tuple[int, int]:
    files = []
    for p in paths:
        files += sorted(p.glob("*-ocr.html")) if p.is_dir() else [p]
    pages = contacts = 0
    for f in files:
        m = OCR_NAME_RE.match(f.name)
        if not m:
            continue
        diocese, issue = m.groups()
        text = f.read_text(encoding="utf-8", errors="replace")
        if "ocr-parish-masthead" not in text:
            continue   # early pages with no parish headers: can't tell whose contacts they are
        n = ingest_page(data, diocese, issue, text)
        data["pages_seen"][f.name] = n
        pages += 1
        contacts += n
    return pages, contacts


# ---------------------------------------------------------------- parish names / links
def _parish_index(diocese: str) -> dict[str, dict]:
    """normalised display name -> {'keys': [...], 'website', 'facebook', 'card', 'name'}"""
    fname = CONTACT_FILES.get(diocese, f"{diocese}_diocese_contacts.json")
    path = ROOT / "parishes" / fname
    idx: dict[str, dict] = {}
    if not path.exists():
        return idx
    for key, row in json.loads(path.read_text(encoding="utf-8-sig")).items():
        name = (row.get("display_name") or key).strip()
        ent = idx.setdefault(_norm(name), {"name": name, "keys": [], "links": []})
        ent["keys"].append(key)
        for field, label in (("website", "Website"), ("website_alt", "Website"), ("facebook", "Facebook"),
                             ("diocese_card", "Diocese page")):
            url = row.get(field)
            if not url or not re.match(r"https?://", url):
                continue
            if re.search(r"parishpress\.(?:net|ie)|mcn\.live|churchservices|drive\.google|docs\.google", url):
                continue
            if "facebook.com" in url:
                label = "Facebook"
            ent["links"].append((label, url))
    return idx


def _link_key(url: str) -> str:
    u = re.sub(r"^https?://(?:www\.|m\.)?", "", url.lower()).rstrip("/")
    return u.split("?")[0].split("#")[0]


def _site_root(u: str) -> str:
    return _link_key(u).split("/")[0]


# ---------------------------------------------------------------- building the directory model
def week_of(issue: str) -> str:
    """The Sunday on or before a file date (several OCR runs make one week)."""
    d = date.fromisoformat(issue)
    return date.fromordinal(d.toordinal() - (d.weekday() + 1) % 7).isoformat()


def _canonical_names(names, idx: dict) -> dict[str, str]:
    """Old header spellings -> today's parish name ('Milford Kilkeel' -> 'Milford, Rathmullan & Kerrykeel')."""
    canon = {}
    keys = list(idx)
    for name in names:
        n = _norm(name)
        ent = idx.get(n)
        if ent is None:
            toks = set(n.split())
            subset = [k for k in keys if toks and toks <= set(k.split())]
            prefix = [k for k in keys if k.startswith(n + " ") or n.startswith(k + " ")]
            first = [k for k in keys if n.split() and n.split()[0] in k.split()] if n else []
            for cands in (subset, prefix, first):
                if len(cands) == 1:
                    ent = idx[cands[0]]
                    break
        canon[name] = ent["name"] if ent else name
    return canon


# Editorially verified public contacts. Exact kind/key only: layout and OCR
# can place an unrelated heading above a valid number. Keep the original
# archive untouched; label these rows from the provider, not a neighbour.
VERIFIED_PUBLIC_CONTACTS = {
    ("phone", "+35318732699"): ("Al-Anon Family Groups", "Confidential support for people affected by someone else's drinking", "https://al-anonuk.org.uk/getting-help/"),
    ("phone", "+353818222024"): ("ALONE", "National Support and Referral Line for older people", "https://alone.ie/contact/"),
    ("web", "alone.ie"): ("ALONE", "Support for older people", "https://alone.ie/"),
    ("email", "volunteer@alone.ie"): ("ALONE volunteering", "Volunteer enquiries", "https://alone.ie/wp-content/uploads/2026/01/ALONE-Volunteer-Programme-Survey-Report-2025.pdf#page=19"),
    ("phone", "+353818445500"): ("Tusla Birth Information and Tracing", "Help with a birth information or tracing application", "https://www.birthinfo.ie/en/apply-for-a-tracing-service"),
    ("web", "birthinfo.ie"): ("Birth Information and Tracing", "Find out how to apply for information or tracing", "https://www.birthinfo.ie/en"),
}
VERIFIED_PHONE_DISPLAY = {
    "+35318732699": "01 873 2699",
    "+353818222024": "0818 222 024",
    "+353818445500": "0818 44 55 00",
}


def build_model(data: dict, site: Path | None = None) -> dict:
    """Decide which contacts are national, diocese-wide or parish-only. Each contact listed once.

    Old OCR pages sometimes filed a page under the wrong parish header, so:
    * a contact is diocese-wide only if several parishes printed it in the SAME
      week's file (a misfiled page moves text, it doesn't copy it);
    * a parish-only contact goes to the parish that printed it in the most weeks.
    """
    model = {"national": [], "dioceses": {}}
    latest = max((i for p in data["dioceses"].values() for c in p.values() for r in c.values() for i in r["issues"]),
                 default=date.today().isoformat())
    recent = date.fromordinal(date.fromisoformat(latest).toordinal() - 35).isoformat()
    in_dioceses: dict[str, set] = defaultdict(set)
    for dio, parishes in data["dioceses"].items():
        for contacts in parishes.values():
            for key in contacts:
                in_dioceses[key].add(dio)

    def newest(rows):
        return max(rows, key=lambda r: (r["last"], len(r.get("label") or "")))

    def finish(r, key):
        r = dict(r)
        r["key"] = key
        verified = VERIFIED_PUBLIC_CONTACTS.get((r["kind"], key))
        if verified:
            r["label"], r["about"], r["provider_source"] = verified
            r["context"] = ""
            if r["kind"] == "phone":
                r["value"] = VERIFIED_PHONE_DISPLAY[key]
                r["href"] = tel_href(key)
        r["category"] = category_for((r.get("label") or "") + " " + (r.get("about") or ""), r.get("context", ""))
        return r

    nat_rows: dict[str, list] = defaultdict(list)
    for dio in DIOCESES:
        parishes = data["dioceses"].get(dio, {})
        idx = _parish_index(dio)
        canon = _canonical_names(parishes, idx)
        # key -> parish -> rows ; key -> file -> parishes
        by_key: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
        per_file: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
        for name, contacts in parishes.items():
            cname = canon[name]
            for key, row in contacts.items():
                by_key[key][cname].append(row)
                for iss in row["issues"]:
                    per_file[key][iss].add(cname)
        dio_rows, parish_rows = {}, defaultdict(dict)
        for key, owners in by_key.items():
            rows = [r for rs in owners.values() for r in rs]
            best = newest(rows)
            together = max((len(ps) for ps in per_file[key].values()), default=1)
            weeks = {week_of(i) for r in rows for i in r["issues"]}
            if (best["kind"], key) not in VERIFIED_PUBLIC_CONTACTS and not any(
                (x.get("label") or x.get("about")) for x in rows
            ):
                continue                                  # no name, no topic: can't say what it's for
            if (best["kind"], key) not in VERIFIED_PUBLIC_CONTACTS and not best.get("label") and not best.get("about"):
                best = max((x for x in rows if x.get("label") or x.get("about")), key=lambda x: x["last"])
            r = finish(best, key)
            r["weeks"] = len(weeks)
            r["first"] = min(x["first"] for x in rows)
            if len(in_dioceses[key]) >= 3:
                r["count"] = len(owners)
                nat_rows[key].append(r)
                continue
            wide_words = DIOCESE_WORDS.search(r.get("label", "") + " " + r.get("context", ""))
            if together >= 3 or (together >= 2 and wide_words):
                r["count"] = together
                dio_rows[key] = r
                continue
            # one-off, unnamed odds and ends from the archive are mostly noise
            if r["category"] == "other" and len(weeks) < 2 and r["last"] < recent:
                continue
            owner = max(owners, key=lambda p: (len({week_of(i) for x in owners[p] for i in x["issues"]}),
                                               max(x["last"] for x in owners[p])))
            parish_rows[owner][key] = r
        # parish header links from the contacts files; drop newsletter rows repeating them
        names = set(parish_rows) | {e["name"] for e in idx.values()}
        plist = []
        for name in sorted(names, key=_norm):
            ent = idx.get(_norm(name), {"name": name, "keys": [], "links": []})
            links, seen = [], set()
            for label, url in ent["links"]:
                k = _link_key(url)
                if k not in seen:
                    seen.add(k)
                    links.append((label, url))
            page = None
            for pkey in ent["keys"]:
                rel = f"parishes/{dio}/{pkey}.html"
                if site is None or (site / rel).exists():
                    page = "/" + rel
                    break
            link_keys = {_link_key(u) for _, u in links}
            contacts = [r for r in parish_rows.get(name, {}).values()
                        if not (r["kind"] == "web" and _link_key(r["href"]) in link_keys)]
            if not contacts and not links and not page:
                continue
            plist.append({"name": name, "page": page, "links": links, "contacts": contacts})
        model["dioceses"][dio] = {"slug": DIOCESES[dio][0], "name": DIOCESES[dio][1],
                                  "wide": list(dio_rows.values()), "parishes": plist}
    for key, rows in nat_rows.items():
        r = dict(newest(rows))
        r["count"] = sum(x["count"] for x in rows)
        r["dioceses"] = len(in_dioceses[key])
        model["national"].append(r)
    return model


# ---------------------------------------------------------------- HTML
def uk(d: str) -> str:
    try:
        y, m, dd = d.split("-")
        return f"{dd}/{m}/{y}"
    except ValueError:
        return d


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def _a(href: str, text: str, cls: str = "") -> str:
    c = f' class="{cls}"' if cls else ""
    if href.startswith(("http://", "https://")) or href.startswith("/"):
        return f'<a{c} href="{esc(href)}" target="_blank" rel="noopener">{esc(text)}</a>'
    return f'<a{c} href="{esc(href)}">{esc(text)}</a>'


ICON = {"phone": "☎", "email": "✉", "web": "🔗"}


def _group_rows(rows: list[dict]) -> list[tuple[str, list[dict], str]]:
    """Merge contacts with the same label into one line: (label, contacts, last seen)."""
    groups: dict[str, list[dict]] = {}
    order = []
    for r in rows:
        lab = r.get("label") or ""
        sentence = (r.get("context") or "").split(" | ", 1)[-1]
        listing = len(re.sub(r"[^A-Za-zÀ-ÿ]", "", sentence.replace(r["value"], "").replace(lab, ""))) < 25
        # merge only plain listing lines ("Parish Office 074…", "Email …"); notices keep their own row
        k = (_norm(lab) + "|" + _norm(r.get("about") or "")) if lab and listing else f"__{r['key']}"
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(r)
    out = []
    for k in order:
        g = sorted(groups[k], key=lambda r: ("phone", "email", "web").index(r["kind"]))
        label = max((r.get("label") or "" for r in g), key=len)
        out.append((label, g, max(r["last"] for r in g)))
    out.sort(key=lambda t: (_norm(t[0]) == "", _norm(t[0])))
    return out


def _rows_html(rows: list[dict], show_count: str = "") -> str:
    parts = []
    for label, g, last in _group_rows(rows):
        links = " ".join(f'<span class="c-{r["kind"]}"><span aria-hidden="true">{ICON[r["kind"]]}</span> '
                         f'{_a(r["href"], r["value"])}</span>' for r in g)
        extra = []
        if show_count:
            n = max(r.get("count", 0) for r in g)
            if n:
                extra.append(f"printed by {n} {show_count}")
        also = sorted({p for r in g for p in r.get("also", [])})
        if also:
            extra.append("also printed by " + ", ".join(also))
        extra.append(f"last printed {uk(last)}")
        about = max((r.get("about") or "" for r in g), key=len)
        snippet = ""
        ctx = max((r.get("context") or "" for r in g), key=len)
        line = ctx.split(" | ", 1)[-1]
        rest = line
        for r in g:
            rest = rest.replace(r["value"], "")
        for word in (label, about):
            rest = re.sub(re.escape(word), "", rest, flags=re.I) if word else rest
        if len(re.sub(r"[^A-Za-zÀ-ÿ]", "", rest)) >= 12:   # the sentence says more than the name
            snippet = line if len(line) <= 200 else line[:197].rsplit(" ", 1)[0] + "…"
        if not label and not snippet:
            snippet = line
        lab = f'<span class="c-label">{esc(label)}</span>' if label else ""
        ab = f'<span class="c-about">About: {esc(about)}</span>' if about else ""
        snip = f'<q>{esc(snippet)}</q>' if snippet else ""
        sources = sorted({r["provider_source"] for r in g if r.get("provider_source")})
        proof = " " + " ".join(_a(u, "Official source") for u in sources) if sources else ""
        parts.append(f'<li>{lab}<span class="c-links">{links}</span>{ab}{snip}<small>{esc(" · ".join(extra))}{proof}</small></li>')
    return "<ul class=\"c-list\">" + "".join(parts) + "</ul>"


def _by_category(rows: list[dict], show_count: str = "", level: int = 3, collapse_other: bool = True) -> str:
    cats = defaultdict(list)
    for r in rows:
        cats[r["category"]].append(r)
    out = []
    for c in CATEGORY_ORDER:
        if not cats.get(c):
            continue
        body = _rows_html(cats[c], show_count)
        head = CATEGORY_HEAD[c]
        if c == "other" and collapse_other:
            out.append(f'<details class="c-other"><summary>{esc(head)} ({len(_group_rows(cats[c]))})</summary>{body}</details>')
        else:
            out.append(f'<h{level} class="c-cat">{esc(head)}</h{level}>{body}')
    return "".join(out)


CSS = """
*{box-sizing:border-box}
body{margin:0;font-family:"Segoe UI",system-ui,-apple-system,sans-serif;background:#f4f6f6;color:#1a1a2e;line-height:1.5}
a{color:#166678}
.page{max-width:960px;margin:0 auto;padding:20px 18px 48px}
.top h1{font-family:Georgia,"Times New Roman",serif;color:#166678;font-size:clamp(1.5rem,3.2vw,2.1rem);margin:8px 0 6px}
.lead{color:#34464f;margin:0 0 10px;max-width:70ch}
.note{background:#fff8e6;border:1px solid #ecd9a4;border-radius:8px;padding:10px 14px;font-size:.92rem;color:#5a4a1e;margin:12px 0 18px}
.toc{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 22px;padding:0;list-style:none}
.toc a{display:inline-block;padding:5px 10px;border:1px solid #c9dcd9;border-radius:999px;background:#fff;text-decoration:none;font-size:.9rem}
.toc a:hover{background:#eef8f7}
.find{margin:8px 0 14px}
.find input{width:100%;max-width:480px;font:inherit;padding:10px 12px;border:1px solid #b9cfcc;border-radius:8px;background:#fff}
section.box{background:#fff;border:1px solid #dde5e4;border-radius:10px;padding:16px 18px;margin:0 0 16px}
section.box>h2{font-family:Georgia,serif;color:#14524f;margin:0 0 4px;font-size:1.35rem}
section.box>h2 a{color:inherit;text-decoration:none}
.p-links{display:flex;flex-wrap:wrap;gap:6px 14px;margin:4px 0 6px;font-size:.93rem}
.c-cat{font-size:.82rem;letter-spacing:.08em;text-transform:uppercase;color:#166678;margin:14px 0 4px;border-bottom:1px solid #e3ecea;padding-bottom:3px}
.c-list{list-style:none;margin:0;padding:0}
.c-list li{padding:6px 0;border-bottom:1px dashed #e8eeed;display:flex;flex-wrap:wrap;gap:2px 12px;align-items:baseline}
.c-list li:last-child{border-bottom:0}
.c-label{font-weight:600;min-width:12em;flex:1 1 14em}
.c-none{font-weight:400;color:#7a8785;font-style:italic}
.c-links{display:flex;flex-wrap:wrap;gap:2px 14px;flex:2 1 18em}
.c-links span{white-space:nowrap}
.c-list small{flex-basis:100%;color:#7a8785;font-size:.78rem}
.c-about{flex-basis:100%;color:#14524f;font-size:.88rem;font-weight:600}
.c-list q{flex-basis:100%;color:#4b5b59;font-size:.86rem;quotes:"“" "”"}
details.c-other{margin:12px 0 0}
details.c-other summary{cursor:pointer;color:#166678;font-weight:600;font-size:.92rem}
.dio-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px;padding:0;list-style:none}
.dio-grid a{display:block;background:#fff;border:1px solid #dde5e4;border-radius:10px;padding:12px 14px;text-decoration:none}
.dio-grid a b{display:block;color:#14524f;font-family:Georgia,serif;font-size:1.1rem}
.dio-grid a small{color:#6b7a78}
.hidden{display:none!important}
@media print{.find,.toc{display:none}section.box{break-inside:avoid}}
"""

FIND_JS = """
<script>
(function(){var i=document.getElementById('c-find');if(!i)return;
function n(s){s=String(s).toLowerCase();try{s=s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')}catch(e){}return s}
i.addEventListener('input',function(){var q=n(i.value.trim());
document.querySelectorAll('section.box').forEach(function(sec){
 var hitSec=!q||n(sec.querySelector('h2').textContent).indexOf(q)>=0;var any=false;
 sec.querySelectorAll('.c-list li').forEach(function(li){var h=hitSec||n(li.textContent).indexOf(q)>=0;li.classList.toggle('hidden',!h);if(h)any=true});
 sec.querySelectorAll('.c-list').forEach(function(ul){var h=ul.previousElementSibling;var vis=!!ul.querySelector('li:not(.hidden)');
  if(h&&h.classList.contains('c-cat'))h.classList.toggle('hidden',!vis);});
 sec.querySelectorAll('details.c-other').forEach(function(d){var vis=!!d.querySelector('li:not(.hidden)');d.classList.toggle('hidden',!vis);if(q&&vis)d.open=true});
 sec.classList.toggle('hidden',!(hitSec||any));});});})();
</script>
"""


def _footer() -> tuple[str, str]:
    try:
        sys.path.insert(0, str(ROOT))
        from harvester.site_chrome import FOOTER_CSS, site_footer_html
        return FOOTER_CSS, site_footer_html(blank='target="_blank" rel="noopener"')
    except Exception:  # the directory still works without the shared footer
        return "", ""


def _page(title: str, desc: str, body: str, canonical: str) -> str:
    fcss, foot = _footer()
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\" />\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, maximum-scale=5\" />\n"
        f"<title>{esc(title)} | Parish Press</title>\n"
        f"<meta name=\"description\" content=\"{esc(desc)}\" />\n"
        f"<link rel=\"canonical\" href=\"https://www.parishpress.ie{canonical}\" />\n"
        "<link rel=\"icon\" type=\"image/png\" href=\"/favicon.png\" />\n"
        "<link rel=\"apple-touch-icon\" href=\"/apple-touch-icon.png\" />\n"
        f"<style>{CSS}{fcss}</style>\n</head>\n<body>\n<div class=\"page\">\n{body}\n</div>\n{foot}\n{FIND_JS}</body>\n</html>\n"
    )


NOTE = ("These contacts were printed in parish newsletters and read from them automatically, "
        "so a number may be out of date or misread. Each one shows when it was last printed. "
        "Please check with the parish before relying on it.")


def render_diocese(d: dict, today: str) -> str:
    wide = d["wide"]
    parishes = d["parishes"]
    toc = "".join(f'<li><a href="#{esc(_slug(p["name"]))}">{esc(p["name"])}</a></li>' for p in parishes)
    parts = [
        '<header class="top">',
        f'<a href="/directory/">&larr; All dioceses</a>',
        f'<h1>{esc(d["name"])} contacts directory</h1>',
        f'<p class="lead">Parish offices, priests, St Vincent de Paul, food banks, clubs and groups across the '
        f'Diocese of {esc(d["name"])} — taken from the parish newsletters. Each contact is listed once: '
        f'numbers used by several parishes are under “Diocese-wide”.</p>',
        f'<p class="lead"><a href="/dioceses/{d["slug"]}/" target="_blank" rel="noopener">This week’s {esc(d["name"])} newsletters</a> · '
        '<a href="/directory/#national">National helplines</a></p>',
        f'<p class="note">{esc(NOTE)}</p>',
        '<div class="find"><label for="c-find"><b>Search this directory</b></label><br>'
        '<input id="c-find" type="search" placeholder="Parish, group or name — e.g. Vincent, bingo, Men’s Shed" autocomplete="off"></div>',
        f'<ul class="toc"><li><a href="#diocese-wide"><b>Diocese-wide</b></a></li>{toc}</ul>',
        "</header>",
    ]
    if wide:
        parts.append('<section class="box" id="diocese-wide"><h2>Diocese-wide</h2>'
                     '<p class="lead">Printed by several parishes in the diocese.</p>'
                     + _by_category(wide, "parishes") + "</section>")
    else:
        parts.append('<section class="box" id="diocese-wide"><h2>Diocese-wide</h2>'
                     '<p class="lead">No contact has been printed by several parishes yet.</p></section>')
    for p in parishes:
        links = [_a(p["page"], "This week’s newsletter")] if p["page"] else []
        links += [_a(u, lab) for lab, u in p["links"]]
        body = _by_category(p["contacts"]) if p["contacts"] else \
            '<p class="lead"><small>No phone numbers or emails found in its newsletters yet.</small></p>'
        parts.append(f'<section class="box" id="{esc(_slug(p["name"]))}"><h2>{esc(p["name"])}</h2>'
                     f'<div class="p-links">{" · ".join(links)}</div>{body}</section>')
    parts.append(f'<p><small>Updated {uk(today)}. Wrong or missing? Email '
                 '<a href="mailto:bulletins@parishpress.ie">bulletins@parishpress.ie</a>.</small></p>')
    return _page(f"{d['name']} parish contacts directory",
                 f"Phone numbers, emails and websites for parishes, St Vincent de Paul, food banks and groups in the "
                 f"Diocese of {d['name']}.", "\n".join(parts), f"/directory/{d['slug']}/")


def render_index(model: dict, today: str) -> str:
    cards = []
    for dio, d in model["dioceses"].items():
        n = sum(len(_group_rows(p["contacts"])) for p in d["parishes"]) + len(_group_rows(d["wide"]))
        cards.append(f'<li><a href="/directory/{d["slug"]}/"><b>{esc(d["name"])}</b>'
                     f'<small>{len(d["parishes"])} parishes · {n} contacts</small></a></li>')
    nat = model["national"]
    parts = [
        '<header class="top">',
        '<h1>Parish contacts directory</h1>',
        '<p class="lead">Phone numbers, emails and websites printed in parish newsletters across Ireland — '
        'parish offices, priests, St Vincent de Paul, food banks, Men’s Sheds, bingo, bowls, choirs, '
        'support groups and more. Pick a diocese.</p>',
        f'<p class="note">{esc(NOTE)}</p>',
        "</header>",
        f'<ul class="dio-grid">{"".join(cards)}</ul>',
    ]
    if nat:
        parts.append('<section class="box" id="national"><h2>National helplines & services</h2>'
                     '<p class="lead">Printed by parishes in three or more dioceses, so listed here once.</p>'
                     + _by_category(nat, "parishes") + "</section>")
    parts.append(f'<p><small>Updated {uk(today)}.</small></p>')
    return _page("Parish contacts directory",
                 "Phone numbers, emails and websites for parishes, St Vincent de Paul, food banks, clubs and "
                 "groups in every Irish diocese.", "\n".join(parts), "/directory/")


def _slug(name: str) -> str:
    return "p-" + (_norm(name).replace(" ", "-") or "parish")


def write_site(site: Path, model: dict, today: str) -> int:
    out = site / "directory"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(render_index(model, today), encoding="utf-8")
    n = 1
    for d in model["dioceses"].values():
        p = out / d["slug"]
        p.mkdir(parents=True, exist_ok=True)
        (p / "index.html").write_text(render_diocese(d, today), encoding="utf-8")
        n += 1
    return n


# ---------------------------------------------------------------- CLI
def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[1] not in ("ingest", "build"):
        print(__doc__, file=sys.stderr)
        return 2
    if argv[1] == "ingest":
        path = Path(argv[2])
        data = load_data(path)
        pages, n = ingest_paths(data, [Path(a) for a in argv[3:]])
        save_data(data, path)
        print(f"Read {pages} OCR pages, {n} contacts. Saved {path}.")
        return 0
    site = Path(argv[2])
    path = Path(argv[3]) if len(argv) > 3 else DATA_PATH
    data = load_data(path)
    pages, _ = ingest_paths(data, [site / "bulletins"])   # this week's text, not saved back
    model = build_model(data, site)
    n = write_site(site, model, date.today().isoformat())
    print(f"Contacts directory: {n} pages ({pages} current OCR pages added).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
