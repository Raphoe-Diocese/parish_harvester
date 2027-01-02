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
    python scripts/contact_directory.py build _site [parishes/contact_directory.json [status.json]]

Since 29/12/2026 each parish's phone numbers and emails come from its own newsletter
PDF, box by box (scripts/contact_newsletters.py freeze, saved in
``parishes/contact_newsletters.json``). Without that file the page is
built from the stored data as before.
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
sys.path.insert(0, str(ROOT))
from harvester import parish_links  # noqa: E402
from harvester.discovery_identity import not_a_parish_site  # noqa: E402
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
     r"development|games|garden|cafe|café)|parish hall|tidy towns|resource centre|family resource|"
     r"credit union|macra|\bica\b|country ?women|\bgaa\b|athletic|club\b|hall\b|men'?s group|women'?s group|"
     r"knitting|craft|library|coffee morning|social services|citizens information|meitheal"),
    ("church_groups", "Church groups & ministries", r"legion of mary|pioneer|knights of|apostolic work|"
     r"prayer group|rosary|divine mercy|charismatic|alpha\b|lourdes|knock|pilgrimage|medjugorje|"
     r"ministry|ministers|eucharistic|sacristan|altar|lector|readers|pastoral (?:council|area)|"
     r"finance committee|cemetery|graveyard|trócaire|trocaire|mission|catechist|rcia|baptism|"
     r"marriage|wedding|funeral|undertaker|mass (?:card|book|intention)"),
    ("diocese", "Diocesan offices & services", r"\bdiocese\b|diocesan|bishop'?s? house|chancery|vocations|"
     r"pastoral centre|catholic communications|veritas|marriage tribunal"),
    ("priests", "Priests & religious", r"\bfr\.?\s|\bfather\b|\brev\.?\b|\bcanon\b|\bmsgr\b|monsignor|\bp\.?p\.?\b|"
     r"\bc\.?c\.?\b|\bcurate|parish priest|administrator|\bdeacon\b|\bsr\.?\s|\bsister\b|\bbrother\b|an t?áth|"
     r"sagart|\bpriest\b|chaplain|presbytery|parochial house|priests'? house"),
    ("lotto", "Parish lotto & fundraising", r"\blotto\b|weekly draw|development fund|parish fund|"
     r"ourfundraiser|clubforce|lottery"),
    ("office", "Parish office", r"parish office|parish secretary|parish cent(?:re|er)|secretary|office|oifig|"
     r"bookings?|mass bookings|enquir|newsletter|bulletin|parish (?:phone|tel|email|e-mail|contact)|"
     r"website|web\b|facebook|instagram|parish of\b|parish\b"),
]
CATEGORY_ORDER = [c[0] for c in CATEGORIES] + ["other"]
CATEGORY_HEAD = {c[0]: c[1] for c in CATEGORIES}
CATEGORY_HEAD["other"] = "Other regular contacts"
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
# Area codes that still have five-digit local numbers (8 digits in all).
# Until 23/12/2026 north and west Cork, Monaghan, Tuam and Mayo were left out, so no landline there was ever listed.
# With the dioceses they are in: "+353 97 21154" on Bagenalstown's page is 059 97 21154 with a slip in it, not a number in Belmullet.
SHORT_AREAS = {
    "022": "cloyne cork_and_ross kerry", "024": "cloyne waterford_and_lismore", "025": "cloyne cork_and_ross limerick waterford_and_lismore",
    "026": "cork_and_ross cloyne kerry", "027": "cork_and_ross kerry", "028": "cork_and_ross", "029": "cloyne kerry limerick", "047": "clogher kilmore armagh",
    "058": "waterford_and_lismore cloyne", "062": "cashel_and_emly waterford_and_lismore limerick", "063": "cloyne limerick",
    "067": "killaloe cashel_and_emly clonfert", "068": "kerry limerick", "069": "limerick kerry", "093": "tuam galway clonfert", "095": "tuam galway",
    "096": "killala tuam", "097": "killala", "098": "tuam", "099": "galway tuam"}


def far_from(key: str, diocese: str) -> bool:
    """True for a five-digit number of an area at the other end of the country."""
    m = re.fullmatch(r"\+353(\d\d)\d{5}", key or "")
    return bool(m) and diocese not in SHORT_AREAS.get("0" + m[1], diocese).split()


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
        if d.startswith("353") and (11 <= len(d) <= 12 or (len(d) == 10 and "0" + d[3:5] in SHORT_AREAS)):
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
    if len(d) == 8 and d[:3] in SHORT_AREAS and re.match(r"\(?0\d\d\)?(?:\D|\d{5}$)", raw.strip()):  # not the numbers of a draw
        return "+353" + d[1:]                      # five-digit local numbers: Tipperary 062 52727, Nenagh 067 …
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
NATIONAL_CATEGORIES = {"safeguarding", "svp", "helplines", "food"}


_LINK_NAMES = {"newsletter": "Newsletter page", "webcam": "Webcam page", "site": "Website", "village": "Local website", "facebook": "Facebook",
               "diocese": "Diocese page"}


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
        # The same honest links as on the parish's own page (harvester/parish_links.py): until 23/12/2026 a hotel stood here as
        # Lordship's website, and pages that are gone.
        said = parish_links.links(diocese, key)
        if not any(kind == "diocese" for kind, _ in said) and (card := parish_links.place(diocese, key, row.get("diocese_card"))):
            said.append(card)
        for kind, url in said:
            if kind in _LINK_NAMES and not re.search(r"//(?:drive|docs)\.google", url):
                ent["links"].append((_LINK_NAMES[kind], url))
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
# Well-known national lines, named here so a neighbouring heading in one newsletter
# ("Some useful phone numbers") never becomes their name. svp.ie checked 12/12/2026.
KNOWN_NATIONAL = {
    ("phone", "116123"): ("Samaritans (free, 24 hours)", "116 123"),
    ("phone", "1800303416"): ("Towards Healing confidential helpline", "1800 303 416"),
    ("phone", "1800677777"): ("St Vincent de Paul North East & Midlands freephone", "1800 677 777"),
    ("phone", "818176176"): ("St Vincent de Paul donations line", "0818 176 176"),
    ("phone", "+353818176176"): ("St Vincent de Paul donations line", "0818 176 176"),
    ("web", "accord.ie"): ("Accord marriage and relationship counselling", ""),
    ("email", "info@anamcara.ie"): ("Anam Cara bereaved parents support", ""),
}
VERIFIED_PHONE_DISPLAY = {
    "+35318732699": "01 873 2699",
    "+353818222024": "0818 222 024",
    "+353818445500": "0818 44 55 00",
}


# ---------------------------------------------------------------- regular contacts only (Frank 12/12/2026)
# "We need regular contacts that are handy for people, not contacts for one-off
# or temporary events." Core contacts may be listed after one sighting; everything
# else must be printed in two different weeks, and nothing event-like is listed.
CORE_CATEGORIES = {"safeguarding", "svp", "food", "helplines", "diocese", "priests", "office"}
NEVER_TEMPORARY = {"safeguarding", "priests", "office", "diocese", "helplines"}
STALE_WEEKS = 10            # core contact not printed for this long before the newest newsletter: dropped
STALE_WEEKS_OTHER = 6       # any other contact
REGULAR_WEEKS = 3           # a club, group or website must be printed in this many different weeks
TEMPORARY_RE = re.compile(
    r"\btickets?\b|booking essential|\braffle\b|\bconcerts?\b|\btalk\b|\bfundrais|\bappeal\b|sponsored|"
    r"auction|\bquiz\b|cake sale|sale of work|\bfair\b|christmas|xmas|advent|\bcarols?\b|nativity|"
    r"pantomime|\bpanto\b|\bparty\b|\bdinner\b|\bgala\b|\bball\b|\blaunch\b|exhibition|festival|fun run|"
    r"walk for|marathon|sleep ?out|coffee morning|re-?roof|restoration|building fund|\bproject\b|"
    r"\bcollection\b|\bdonations?\b|volunteers? (?:are )?(?:needed|wanted)|registration (?:is )?(?:now )?open|"
    r"register (?:by|before)|closing date|\bdeadline\b|this (?:year|week|weekend|sunday|month)|"
    r"next (?:week|weekend|sunday)|pilgrimage|\btrip\b|\btour\b|excursion|\bretreat\b|mission week|novena|"
    r"workshop|\bcourse\b|information (?:evening|night|session)|seminar|\bevents?\b|bonanza|hamper|"
    r"shoebox|blood donor|\bclinic\b|\bgaza\b|ukraine appeal|famine|emergency appeal|"
    r"booking (?:is )?(?:now )?(?:open|essential)|limited (?:places|spaces)|\bday (?:in|at|on)\b|\bweekend\b|"
    r"conference|\bconfe\b|international \w+ day|recycling day|open day|enrichment|\bhotel\b|sponsor|"
    # small ads: lost and found, trades, things for sale
    r"\b(?:job\s+)?vacanc(?:y|ies)\s+(?:for|at)\b|\bfound\b|\blost\b|for sale|to let|for rent|\bwanted\b|\bexpert\b|paving|plumb|electrician|roofing|"
    r"painter|decorat|landscap|grass cutting|repairs|free quote|tuition|\bgrinds\b|childminder|cleaning services|"
    r"cinema|show ?times", re.I)
_MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9,
           "oct": 10, "nov": 11, "dec": 12}
_MONTH_WORD = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|" \
              r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
_DAY_MONTH = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?(?:\s*(?:,|&|and|-|–|/)\s*\d{1,2}(?:st|nd|rd|th)?)*\s+(?:of\s+)?"
                        + _MONTH_WORD + r"(?![a-z])", re.I)
_MONTH_DAY = re.compile(r"(?<![a-z])" + _MONTH_WORD + r"\s+(\d{1,2})(?:st|nd|rd|th)?\b", re.I)
_NUM_DATE = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?:/(\d{2}|\d{4}))?(?![\d/])")


def dates_in(text: str, issue: str) -> list[date]:
    """Calendar dates printed in a notice ('Nov. 25th', '10th December', '27/11'), placed near the issue date."""
    try:
        base = date.fromisoformat(issue)
    except ValueError:
        return []
    found = []
    for m in _DAY_MONTH.finditer(text):
        found.append((int(m.group(1)), _MONTHS[m.group(2)[:3].lower()], None))
    for m in _MONTH_DAY.finditer(text):
        found.append((int(m.group(2)), _MONTHS[m.group(1)[:3].lower()], None))
    for m in _NUM_DATE.finditer(text):
        y = int(m.group(3)) if m.group(3) else None
        if y is not None and y < 100:
            y += 2000
        found.append((int(m.group(1)), int(m.group(2)), y))
    out = []
    for day, month, year in found:
        if not (1 <= month <= 12 and 1 <= day <= 31):
            continue
        try:
            d = date(year or base.year, month, day)
        except ValueError:
            continue
        if year is None:
            if (base - d).days > 120:
                d = date(d.year + 1, d.month, min(d.day, 28) if d.month == 2 else d.day)
            elif (d - base).days > 240:
                d = date(d.year - 1, d.month, min(d.day, 28) if d.month == 2 else d.day)
        out.append(d)
    return out


# Not listed at Frank's request (02/01/2027): Women's Aid campaigned for a Yes vote
# on repealing the Eighth Amendment in 2018.
NOT_LISTED_RE = re.compile(r"women[\u2019']?s ?aid", re.I)
NOT_LISTED_KEYS = {"1800341900", "+3531800341900", "womensaid.ie"}


def not_listed(row: dict) -> bool:
    return row.get("key") in NOT_LISTED_KEYS or bool(NOT_LISTED_RE.search(" ".join(
        str(row.get(f) or "") for f in ("label", "key", "value"))))


def scrub_not_listed(page: str) -> str:
    """Last check on a finished page: drop listings and printed quotes naming them."""
    def drop(m):
        t = html.unescape(m.group(0))
        return "" if NOT_LISTED_RE.search(t) or "1800341900" in t or "womensaid" in t.lower() else m.group(0)

    page = re.sub(r"<q>(?:(?!</q>).)*</q> ?", drop, page, flags=re.S)
    return re.sub(r"<li>(?:(?!<li>|</li>).)*</li>", drop, page, flags=re.S)


def is_temporary(row: dict, category: str | None = None) -> bool:
    """A contact for a one-off event, appeal, ticket sale or project — not a regular contact.

    ``category`` is what the printed name says. Event words in the notice's own sentence
    ("Tickets from Mary on 087…") always count, even under a "Parish Office" name carried
    over from the line above; only safeguarding contacts are never treated as temporary.
    Event words in the heading, and printed dates, don't count against a parish office,
    priest, diocesan or helpline contact."""
    cat = category if category is not None else row.get("category")
    if cat == "safeguarding":
        return False
    sentence = (row.get("context") or "").split(" | ", 1)[-1]
    if TEMPORARY_RE.search(sentence) or TEMPORARY_RE.search(row.get("label") or ""):
        return True                                   # the notice itself, or the name beside the number
    if cat in NEVER_TEMPORARY:
        return False
    text = " ".join(x for x in (row.get("label"), row.get("about"), row.get("context")) if x)
    if TEMPORARY_RE.search(text):
        return True
    return bool(dates_in(text, row.get("last") or ""))


CROPPED_EMAIL = re.compile(r"(?:parish|office|info|admin|secretary|church|pp|mail)@(?:gmail|yahoo|hotmail|outlook|"
                           r"eircom|live|icloud)\.[a-z.]+", re.I)
_PERSON = re.compile(r"(?:(?:Fr|Sr|Mr|Mrs|Ms|Dr|Br)\.?\s+)?[A-ZÁÉÍÓÚ][\w'’\-]+(?:\s+[A-ZÁÉÍÓÚ][\w'’\-]+){0,2}")
_LEAD_VERB = re.compile(r"^(?:please\s+)?(?:contact|call|ring|phone|text|email|e-mail|bookings?|book with|see)\s+", re.I)
_PARISH_OFFICE = re.compile(r"^(?:the\s+|our\s+)?(?:parish\s+(?:e-?mail|phone|tel(?:ephone)?|contact|office|secretary|mobile)|"
                            r"office|e-?mail|phone|tel(?:ephone)?|contact)"
                            r"(?:\s+(?:address|number|no|details|hours|e-?mail|phone|office))?$", re.I)
PURPOSES = [
    (r"baptism", "Baptisms"), (r"anniversary mass|mass (?:bookings?|intentions?|cards?)|book a mass", "Mass bookings"),
    (r"funeral", "Funerals"), (r"marriage|wedding", "Weddings"), (r"\blotto\b", "Parish lotto"),
    (r"\bbingo\b", "Bingo"), (r"\bchoir|singers", "Choir"), (r"men'?s shed", "Men's Shed"),
    (r"women'?s shed", "Women's Shed"), (r"vincent de paul|\bsvp\b", "St Vincent de Paul"),
    (r"safeguard|designated liaison", "Safeguarding"), (r"parish office|secretary", "Parish office"),
    (r"parish cent(?:re|er)", "Parish centre"), (r"sacristan", "Sacristan"), (r"cemetery|graveyard", "Cemetery"), (r"hall\b", "Hall bookings"),
    (r"youth|foroige|foróige|scouts", "Youth"), (r"food ?bank|meals on wheels", "Food bank"),
    (r"bereavement", "Bereavement support"), (r"active retirement|senior citizens", "Older people"),
]
PURPOSE_RES = [(re.compile(rx, re.I), text) for rx, text in PURPOSES]


def tidy_label(label: str) -> str:
    """The stored label if it reads as a name or title, else "" ('Hours) for Killenaule and', 'Contact 0504 – 35772')."""
    t = (label or "").strip(" .,:;-–—|")
    if not t:
        return ""
    t = _LEAD_VERB.sub("", t).strip()
    t = re.sub(r"^(?:ph|tel|mob|phone|mobile|m|t|e|email|e-mail)\s*[:.]\s*(?=\S)", "", t, flags=re.I).strip()
    if re.search(r"emergenc|urgent", t, re.I) and re.search(r"priest|call", t, re.I):
        return "Priest on duty (emergencies)"
    t = re.sub(r"^(?:glaoigh|glaoch|téacsáil|teacsail|r-?phost)(?:\s+(?:nó|no|ar|chuig)\s+(?:glaoigh|téacsáil|teacsail))?\s+",
               "", t, flags=re.I).strip()
    t = re.sub(r"\s+(?:ar|le|do|chuig|nó|agus)$", "", t, flags=re.I).strip()
    t = re.sub(r"^names? (?:to|with)\s+", "", t, flags=re.I).strip()
    t = re.sub(r"^(?:tuilleadh eolais|more info(?:rmation)?|further info(?:rmation)?|info|details)\s*[-–:]?\s*",
               "", t, flags=re.I).strip()
    m = re.match(r"(?:fr|rev|sr|canon|msgr)\.?\s+(.*)", t, re.I)
    if m and re.search(r"(?:^|\s)(?!(?:de|van|na|an|a|ó|ní|nic|mac|and|&)\b)[a-zà-ÿ]{2,}", m.group(1)) \
            and not re.search(r"\b(?:p\.?p|c\.?c|adm|parish|priest|curate|presbytery|house)\b", m.group(1), re.I):
        return ""                                      # "FR. Moladh duit, a Chríost" is a prayer line, not a priest
    if _PARISH_OFFICE.match(t):
        return "Parish office"
    if re.match(r"(?:to|for)\s", t, re.I):
        return purpose_of(t)                           # "To Book A Baptism Please" -> "Baptisms"; "For more info" -> ""
    if re.match(r"(?:sincere |many |a big )?thanks|thank you|congratulations|all (?:ages )?(?:are )?welcome|welcome\b|"
                r"medical\b|sympathy|rip\b", t, re.I):
        return ""
    t = re.sub(r"\s+(?!(?:PP|CC|NS|Fr|St|Sr|Co|Rd|Dr|Mr|Ms)\b)[A-Za-z]{1,2}$", "", t).strip()   # "… Programme Va"
    if re.match(r"parish office\b", t, re.I) and not re.search(r"\bin\b", t, re.I):
        return "Parish office"
    if "?" in t or re.search(r"[a-z]\.[a-z]", t, re.I) or \
            re.match(r"(?:join|listen|speakers?|watch|tune|follow|like|share|scan|download|a\s)", t, re.I):
        return ""                                      # a question, a web address, or an invitation
    if re.match(r"(?:revolut|iban|bic\b|bank|donat|paypal|lodge|sort code|account|newsletter sponsor|sponsor)", t, re.I):
        return ""
    if re.search(r",?\s*\bco\.?\s+[a-z]+$", t, re.I) or not re.search(r"[A-Za-zÀ-ÿ]{3}", t):
        return ""                                      # an address ("Donegal Town, Co. Donegal") or crumbs ("I fi")
    if t.count("(") != t.count(")") or "|" in t:
        # "Hours) for Killenaule and Majella Walsh": keep the full name at the end, if there is one
        m = re.search(r"(?:^|\band\b|\bor\b|,)\s*((?:(?:Fr|Sr|Mr|Mrs|Ms|Dr)\.?\s+)?[A-ZÁÉÍÓÚ][a-zà-ÿ'’]+"
                      r"(?:\s+(?:Mc|Mac|O['’])?[A-ZÁÉÍÓÚ][a-zà-ÿ'’\-]+){1,2})\s*$", t)
        t = m.group(1) if m else ""
    if not t or re.search(r"\d{3}", t):
        return ""
    if re.search(r"\b[A-Za-z]+\d+[A-Za-z]*\b|\b\d+[A-Za-z]+\b", re.sub(r"\b\d+(?:st|nd|rd|th)\b", "", t)):
        return ""                                      # OCR crumbs ("Pree D1 ESTE")
    if re.search(r"/[a-z]{1,3}\b", t) or re.search(r"(?:^|\s)[.,;]\w", t) or re.search(r"[^\w\s'’&.,:()\-–—/!?…éáíóúÉÁÍÓÚ]", t):
        return ""
    if re.search(r"\b(?:and|or|for|to|go|the|of|at|on|with|from|by|in|is|are|we|you|this|that|these|will|"
                 r"place|holy|our|your|their|a|an)\s*$", t, re.I) or t.startswith("…") or t.endswith("!") \
            or re.search(r"\btoday\b|\bget in touch\b|\bclick\b|\bvisit\b", t, re.I):
        return ""                                      # cut off mid-sentence, or a slogan
    if re.match(r"(?:to find out|for more|for further|find out|more info|if you|you can|we are|there will)", t, re.I):
        return ""
    if re.fullmatch(r"(?:weekends?|weekdays?|masses?|mass times|confessions|notices|information|info|details|"
                    r"contact|contacts|enquiries|bookings?)", t, re.I):
        return ""
    if re.search(r"\bmasses\b|\bmass times\b", t, re.I) and not re.search(r"booking|intention", t, re.I):
        return ""
    if t.isupper() and len(t) > 4:
        t = t.title()
    return t if _good_label(t) else ""


def purpose_of(text: str) -> str:
    for rx, name in PURPOSE_RES:
        if rx.search(text or ""):
            return name
    return ""


def display_label(r: dict, guess: bool = True) -> str:
    """What the contact is for, in a few words. "" when it can't be said.

    guess: allow a purpose read from the notice's sentence ("To book a Baptism … Malcolm Ryan").
    Not for web links or national lists, where the sentence is often about something else."""
    if r.get("kind") == "web":
        guess = False
    if (r.get("kind"), r.get("key")) in VERIFIED_PUBLIC_CONTACTS:
        return r.get("label") or ""
    if (r.get("kind"), r.get("key")) in KNOWN_NATIONAL:
        return KNOWN_NATIONAL[(r["kind"], r["key"])][0]
    if r.get("kind") == "email" and "newsletter" in r.get("key", "").split("@")[0]:
        return "Parish newsletter"
    label = tidy_label(r.get("label") or "")
    about = tidy_label(r.get("about") or "")
    sentence = (r.get("context") or "").split(" | ", 1)[-1]
    if label and about and _norm(about) not in _norm(label):
        if _PERSON.fullmatch(label) and category_for(label, "") == "other":
            return f"{about} — {label}"
        return label
    if label:
        if _PERSON.fullmatch(label) and category_for(label, "") == "other":
            why = (purpose_of(sentence) or purpose_of(r.get("context") or "")) if guess else ""
            return f"{label} — {why}" if why else ""   # a bare first name says nothing about what to ring for
        return label
    if about:
        return about
    if not guess:
        return ""
    why = purpose_of(sentence)
    if not why and r.get("kind") == "email" and re.search(r"parish|office|secretary|admin|presbytery|^pp\b|^pp\.",
                                                         r.get("key", "").split("@")[0]):
        why = "Parish office"
    return why


_NAME_STOP = {"parish", "parishes", "church", "saint", "union", "pastoral", "area", "cathedral", "and",
              "family", "grouping", "holy", "sacred", "heart", "mary", "marys", "patricks", "josephs"}


def _place_words(name: str) -> set[str]:
    return {w for w in _norm(name).split() if len(w) >= 5 and w not in _NAME_STOP}


def _not_other_parish(r: dict, own: str, names: list[str]) -> dict | None:
    """A label that is just another parish's name ('Killenaule …' over a Thurles number) says nothing
    true about the contact: say what it is from the notice, or leave the contact out."""
    if (r["kind"], r["key"]) in VERIFIED_PUBLIC_CONTACTS:
        return r
    words = _norm(r.get("label") or "").split()
    if not words or len(words) > 4 or category_for(r["label"], "") != "other":
        return r
    mine = _place_words(own)
    if words[0] in mine or not any(words[0] in _place_words(n) for n in names if n != own):
        return r
    sentence = (r.get("context") or "").split(" | ", 1)[-1]
    r = dict(r)
    r["label"] = purpose_of(sentence)
    if not r["label"]:
        return None
    r["category"] = category_for(r["label"], sentence)
    return r


def _digits_apart(a: str, b: str) -> int:
    if len(a) != len(b):
        return 99
    return sum(x != y for x, y in zip(a, b))


def _sentence_key(r: dict) -> str:
    s = (r.get("context") or "").split(" | ", 1)[-1]
    return _norm(re.sub(r"\S*\d\S*|\S+@\S+|(?:https?://|www\.)\S+", " ", s))


def _edits(a: str, b: str) -> int:
    """Levenshtein distance (short strings)."""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _email_twins(a: str, b: str) -> bool:
    """Two readings of one address: a letter or two misread, or the front cut off at a line break."""
    la, _, da = a.partition("@")
    lb, _, db = b.partition("@")
    if da != db:
        return False
    if la != lb and lb.endswith(la) and len(lb) - len(la) >= 2:
        return True                                   # "gallagher@" is "malachy.gallagher@" cut short
    return len(la) >= 6 and _edits(la, lb) <= 2


def drop_misreads(rows: list[dict]) -> list[dict]:
    """One number per notice: an OCR misread of a number (one digit off, or the same notice
    with a different number in another week) is dropped in favour of the reading printed most."""
    keep = list(rows)
    rank = lambda r: (r.get("weeks", 1), r["last"])   # noqa: E731
    changed = True
    while changed:
        changed = False
        for a in keep:
            for b in keep:
                if a is b or a["kind"] != b["kind"]:
                    continue
                if a["kind"] == "email" and _email_twins(a["key"], b["key"]) and (
                        rank(a) < rank(b) or b["key"].partition("@")[0].endswith(a["key"].partition("@")[0])):
                    keep.remove(a)              # "parisho0niskeel@" beside "parishofiniskeel@": one address
                    changed = True
                    break
                if set(a.get("issues_all", [])) & set(b.get("issues_all", [])):
                    continue
                same_notice = len(_sentence_key(a)) >= 12 and _sentence_key(a) == _sentence_key(b) \
                    and a["kind"] == "phone"
                near = a["kind"] == "phone" and _digits_apart(a["key"], b["key"]) <= 1
                if (same_notice or near) and rank(a) < rank(b):
                    keep.remove(a)
                    changed = True
                    break
            if changed:
                break
    return keep


def _host_of(r: dict) -> str:
    if r["kind"] == "email":
        return r["key"].rsplit("@", 1)[-1].removeprefix("www.")
    if r["kind"] == "web":
        return r["key"].split("/")[0]
    return ""


_SITE_OWNERS: dict[str, set] | None = None


def site_owners() -> dict[str, set]:
    """Parish website host -> {(diocese, key)} across every diocese (hosts used by 3+ parishes left out)."""
    global _SITE_OWNERS
    if _SITE_OWNERS is None:
        owners: dict[str, set] = defaultdict(set)
        for dio in DIOCESES:
            path = ROOT / "parishes" / CONTACT_FILES.get(dio, f"{dio}_diocese_contacts.json")
            try:
                rows = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            for key, row in rows.items():
                if not isinstance(row, dict):
                    continue
                for field in ("website", "website_alt"):
                    url = str(row.get(field) or "")
                    if re.match(r"https?://", url):
                        h = _site_root(url)
                        if h and not SKIP_HOSTS.search(h) and "diocese" not in h:
                            owners[h].add((dio, key))
        _SITE_OWNERS = {h: ks for h, ks in owners.items() if len(ks) <= 2}
    return _SITE_OWNERS


def others_site(r: dict, dio: str, keys: list[str]) -> bool:
    """True when an email or link is on another parish's own website ('www.dunmanwayparish.org' under Killenaule)."""
    h = _host_of(r)
    owners = site_owners().get(h)
    return bool(owners) and not any((dio, k) in owners for k in keys)


# ---------------------------------------------------------------- St Vincent de Paul regional offices
# Every parish gets SVP: its own conference if its newsletter prints one, else the
# regional office. Official sources checked 12/12/2026.
SVP_REGIONS = {
    "north_west": ("North West Region", "Donegal, Leitrim & Sligo", "074 917 3933", "info.northwest@svp.ie",
                   "https://svp.ie/what-we-do/local-offices/north-west-region.aspx"),
    "mid_west": ("Mid West Region", "Clare, Limerick, Offaly & Tipperary", "061 317 327", "info.midwest@svp.ie",
                 "https://www.svp.ie/stores/mid-west-region-clare-limerick-offaly-tipperary/"),
    "north_east": ("North East & Midlands Region", "Cavan, Longford, Louth, Meath, Monaghan & Westmeath",
                   "041 987 3331", "info.northeast@svp.ie",
                   "https://svp.ie/what-we-do/local-offices/north-east-region.aspx"),
    "north": ("North Region", "Antrim, Armagh, Derry, Down, Fermanagh & Tyrone", "028 9035 1561",
              "info@svpni.co.uk", "https://www.svp.ie/northern-ireland/"),
    "west": ("West Region", "Galway, Mayo & Roscommon", "091 563 233", "info.west@svp.ie",
             "https://www.roscommoncoco.ie/en/Services/Community/Healthy-Roscommon/Keeping-Well/Local-Resources/"
             "Local%20Services/SVP%20Assistance.pdf"),
    "east": ("East Region", "Dublin, Kildare & Wicklow", "01 855 0022", "info.east@svp.ie",
             "https://www.hse.ie/eng/services/list/4/mental-health-services/connecting-for-life/strategy-implementation/"
             "local-action-plans/numbers-when-you-need-them-july-25.pdf"),
    "south_east": ("South East Region", "Carlow, Kilkenny, Laois, Waterford & Wexford", "051 350 725",
                   "info.southeast@svp.ie",
                   "https://www.roscommoncoco.ie/en/Services/Community/Healthy-Roscommon/Keeping-Well/Local-Resources/"
                   "Local%20Services/SVP%20Assistance.pdf"),
    "south_west": ("South West Region", "Cork & Kerry", "021 427 0444", "info.southwest@svp.ie",
                   "https://www.roscommoncoco.ie/en/Services/Community/Healthy-Roscommon/Keeping-Well/Local-Resources/"
                   "Local%20Services/SVP%20Assistance.pdf"),
}
SVP_HELP_URL = "https://www.svp.ie/get-help/"
# Counties each diocese covers -> SVP regions (largest part first).
DIOCESE_SVP = {
    "achonry": ["west", "north_west"], "ardagh": ["north_east", "north_west", "west", "mid_west"],
    "armagh": ["north", "north_east"], "cashel_and_emly": ["mid_west"],
    "clogher": ["north_east", "north", "north_west"], "clonfert": ["west", "mid_west"],
    "cloyne": ["south_west"], "cork_and_ross": ["south_west"], "derry": ["north", "north_west"],
    "down_and_connor": ["north"], "dromore": ["north"], "dublin": ["east"], "elphin": ["west", "north_west"],
    "ferns": ["south_east", "east"], "galway": ["west", "mid_west"], "kerry": ["south_west"],
    "kildare_and_leighlin": ["east", "south_east", "mid_west"], "killala": ["west", "north_west"],
    "killaloe": ["mid_west", "south_east"], "kilmore": ["north_east", "north_west", "north"],
    "limerick": ["mid_west"], "meath": ["north_east", "mid_west"], "ossory": ["south_east", "mid_west"],
    "raphoe": ["north_west"], "tuam": ["west"], "waterford_and_lismore": ["south_east", "mid_west", "south_west"],
}


def svp_rows(region: str) -> list[dict]:
    name, counties, phone, email, src = SVP_REGIONS[region]
    label = f"St Vincent de Paul {name} ({counties})"
    pk = phone_key(phone)
    return [{"kind": "phone", "key": pk, "value": phone, "href": tel_href(pk), "label": label, "source": src,
             "category": "svp", "official": "svp.ie"},
            {"kind": "email", "key": email, "value": email, "href": "mailto:" + email, "label": label,
             "source": src, "category": "svp", "official": "svp.ie"}]


SVP_REGION_KEYS = {phone_key(v[2]) for v in SVP_REGIONS.values()} | {v[3] for v in SVP_REGIONS.values()}


# ---------------------------------------------------------------- official parish office contacts
OFFICE_PATH = ROOT / "parishes" / "parish_office_contacts.json"


NOT_PARISH_OFFICE = re.compile(r"accord|principal|\bschool|\bn\.?\s?s\b|national school|scoil|col[aá]iste|cookie|privacy|"
                               r"\btusla\b|garda|\bfax\b|gdpr|webmaster|web design|funeral home|funerals\.ie|sponsored by", re.I)
OFFICE_WORDS = re.compile(r"parish (?:office|centre|center|secretary)|secretary|parochial|presbytery|priest|"
                          r"\bp\.?p\b|\bfr\.?\s|\brev\b|office", re.I)


# The schools of a parish on five dioceses' websites: "T: 045 433230 Email us Go to our website". The parish's own lines there say
# "Tel:", "E-mail office:" or "Email Us". Until 23/12/2026 many a school stood here as "Parish office".
_SCHOOL_BLOCK = re.compile(r"^(?:T: .*)?\bEmail us(?: Go to our website)?$|\bGo to our website$")
# A school by its address: "office@dromleighns.ie", "stfrancisns@gmail.com", "info@scoilchriostri.ie". Not St John's, and not
# people called Burns, Kearns or Flynn.
_SCHOOL_MAIL = re.compile(
    r"\.sch\.uk$|school|scoil|(?<!recovery)college|montessori|^principal@"
    r"|(?:[bcdfghjklpstvy]|-)(?<!joh)(?:s|j)?ns(?:\d*|\.ias)@|@[\w-]*(?:[bcdfghjklpstvy]|-)(?<!joh)(?:s|j)?ns\.(?:ie|com|org|net)$"
    r"|^(?:lackamorens|driminans3)@gmail\.com$", re.I)


# Words beside a number that say it is the parish's: "Office hours: Tuesday 9:30-12:30", "The Presbytery, Rochestown, Cork".
_SAYS_WHOSE = re.compile(r"office|presbytery|parochial|parish (?:phone|tel|cent(?:re|er))|emergency|priest|secretary|curate|sacrist|\bfr\b|\brev\b|\bp\.?p\b", re.I)


# A number with no name beside it is called "Parish office" only when its line holds nothing but the number and words like these.
# "Revolut Instalment To Kevin at 087 ..." and "MABS - (0761) 07 20 00" stood there as well until 23/12/2026.
_PLAIN_LINE = re.compile(
    r"^(?:tel(?:ephones?)?|phones?|ph|mob(?:ile)?|mbl|e-?mail|mail|landline|locall|numbers?|nos?|web(?:site)?|parish|duty|house|home|cell|personal|call|us|on|now"
    r"|button|click|get|in|touch|can|we|help|contact|map|address|reception|emergenc(?:y|ies)|welcome|mass|times|directions|complete|form|below|temporary|option"
    r"|into|open|this|from|diocese|pastoral|area|protected|being|spambots|need|javascript|enabled|view|it|mon-?(?:day)?-?(?:fri)?(?:day)?|tue(?:sday)?s?|wed(?:nesday)?|thu(?:rsday)?s?|fri(?:day)?|sat(?:urday)?"
    r"|sun(?:day)?|am-\d*pm?|co(?:unty)?|street|road|rd|avenue|ave|dublin|cork|kerry|galway|mayo|sligo|clare|limerick|tipperary|waterford|kilkenny|wexford"
    r"|wicklow|carlow|kildare|laois|offaly|(?:west)?meath|louth|longford|cavan|monaghan|donegal|leitrim|roscommon|antrim|armagh|derry|down|tyrone|fermanagh"
    r"|ireland|\w{1,3})$", re.I)
_FOR_A_PURPOSE = re.compile(r"\bcontact (?!us|details|number|no|info)[a-z]|\binterested\b|\bjoin\b|\brevolut\b|\bhistorian\b|\bfolk\b|\bbook (?:a|seats)\b|\bbooking\b"
                            r"|\bchairperson\b|\bcouncil\b|\bsupport\b|\bcrisis\b|\baccount\b|\b(?:hse|aa|na|svp|gaa|ica)\b", re.I)


def said_plainly(c: dict, name: str) -> bool:
    """True when nothing beside a number says that it is somebody else's: "Tel: 021 4778055", "31 Herbert Avenue, Dublin 4, Mobile: ..."."""
    line = re.sub(r"\S+@\S+|\[email.?protected\]|https?://\S+|www\.\S+|\binfo\(at\)\S+", " ", html.unescape(str(c.get("context") or "")))
    if _FOR_A_PURPOSE.search(f'{c.get("raw_label", c.get("label")) or ""} | {line}'):  # its label may have been made "Parish office" by now
        return False
    words = re.findall(r"[^\W\d_][\w'’\-]*", line)
    left = [w for w in words if not _PLAIN_LINE.match(w) and _norm(w) not in _norm(name)]
    first = re.match(r"\W*(?:tel(?:ephone)?|phone)\W", line, re.I) or any(len(w) > 3 and _norm(w) in _norm(name) for w in words)  # "Tel: ..." or its own name
    return len(left) <= (2 if first else 0) or (len(left) <= 4 and bool(re.search(r"\b(?:street|road|avenue|co\.? \w)", line, re.I)))


def a_schools_mail(c: dict) -> bool:
    return c.get("kind") == "email" and bool(_SCHOOL_MAIL.search(str(c.get("key") or c.get("value") or "").strip()))


def not_the_office(c: dict, key: str = "") -> bool:
    """A school, a cookie notice, an agency or a hotel on the page an office's number was looked for. The parish's own address
    (sacredheartparishcork@mscmissions.ie) stays, whoever's website it is on."""
    context = " ".join(str(c.get("context") or "").split())
    mail = str(c.get("value") or "").lower() if c.get("kind") == "email" else ""
    name = re.split(r"[-_]", key)[0]
    if name and "parish" in mail.split("@")[0] and name in mail.split("@")[0]:
        return False
    where = [str(c.get("source") or ""), "https://" + mail.rsplit("@", 1)[-1] if mail else ""]
    return bool(NOT_PARISH_OFFICE.search(f'{c.get("label") or ""} {context}') or _SCHOOL_BLOCK.search(context)
                or any(_SCHOOL_MAIL.search(m) for m in [mail, *EMAIL_RE.findall(context)]) or any(map(not_a_parish_site, where)))


def best_office(rows: list[dict], phones: int = 3, emails: int = 2) -> list[dict]:
    """The parish office first, then priests; a few numbers, not every one on the page."""
    def score(r):
        text = f'{r.get("raw_label", r.get("label")) or ""} {r.get("context") or ""}'
        return (0 if re.search(r"parish (?:office|centre|center|secretary)|secretary", text, re.I) else
                1 if OFFICE_WORDS.search(text) else 2)
    # same-line email takes the name of the phone printed with it ("Fr X PP Tel … E-mail …")
    for r in rows:
        if r["kind"] == "email" and r["label"] == "Parish office":
            line = re.sub(r"\D", "", r.get("context") or "")
            for ph in rows:
                digits = re.sub(r"\D", "", ph["value"])
                if ph["kind"] == "phone" and ph["label"] != "Parish office" and len(digits) >= 7 and digits in line:
                    r["label"] = ph["label"]
                    break
    rows = sorted(rows, key=score)                    # stable: page order within each group
    return [r for r in rows if r["kind"] == "phone"][:phones] + [r for r in rows if r["kind"] == "email"][:emails]


def load_office(path: Path | None = None) -> dict:
    try:
        return json.loads((path or OFFICE_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def newsletter_here(site: Path | None, page: str | None) -> tuple[str, str] | None:
    """(words, address) of this week's newsletter when it can be read on the parish's page, or on the page of the neighbour it
    shares one with. Until 23/12/2026 705 of 1,271 parishes had a link "This week's newsletter" to a page without one."""
    if not page:
        return None
    if site is None:
        return "This week’s newsletter", page
    from scripts.diocese_links import classify

    held = classify(site / page.lstrip("/"), "", {})
    if held.kind == "week":
        return "This week’s newsletter", page
    if held.kind == "shared" and held.out:
        return f"This week’s newsletter (with {held.out[0]})", page.rsplit("/", 1)[0] + "/" + held.out[1]
    return None


# ---------------------------------------------------------------- newsletter contacts, saved by contact_newsletters.py freeze
STATUS_PATH = ROOT / "parishes" / "parish_status.json"
FROZEN_PATH = ROOT / "parishes" / "contact_newsletters.json"


def _newsletter_date(row: dict, page: Path) -> str:
    """DD/MM/YYYY of the newsletter, or ""."""
    if row.get("bulletin_date_uk"):
        return str(row["bulletin_date_uk"])
    week = str(row.get("last_pdf_week") or row.get("bulletin_date") or "")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", week):
        return uk(week)
    try:
        m = re.search(r"<title>[^<]*?(\d\d/\d\d/\d{4})", page.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return ""
    return m[1] if m else ""


def read_newsletters(site: Path | None = None, path: Path | None = None) -> dict[str, dict]:
    """{diocese: {parish key: reading}} from the saved list. No PDF is read here.

    Empty when the file is missing or broken: the directory is then built as before."""
    try:
        data = json.loads((path or FROZEN_PATH).read_text(encoding="utf-8"))
        if data["version"] != 1:
            raise ValueError("unknown version")
        out: dict[str, dict] = {}
        for dio, readings in data["dioceses"].items():
            for key, n in readings.items():
                rows = [{f: r[f] for f in ("kind", "key", "value", "href", "label", "page", "how", "line", "date", "seen")}
                        for r in n["rows"]]
                if dio not in DIOCESES or n["state"] not in ("read", "partly", "unreadable") \
                        or not re.fullmatch(r"[\w\-]+", key + str(n["base"])) or any(
                            r["kind"] not in ("phone", "email") or not r["href"].startswith(("tel:", "mailto:"))
                            or not all(isinstance(r[f], str) for f in ("key", "value", "label", "how", "line", "date"))
                            for r in rows):
                    raise ValueError("not as freeze writes it")
                # the newsletter's PDF is overwritten every week: link to the parish's newsletter page
                pages = [f"/parishes/{dio}/{stem}.html" for stem in (key, str(n["base"]))]
                link = next((p for p in pages if site is None or (site / p.lstrip("/")).exists()),
                            f"/dioceses/{DIOCESES[dio][0]}/")
                out.setdefault(dio, {})[key] = {
                    "url": link, "rows": rows, "name": str(n["name"]), "base": str(n["base"]), "date": str(n["date"]),
                    "paper": str(n["paper"]), "state": n["state"], "pictures": bool(n["pictures"]),
                    "bad_pages": [int(x) for x in n["bad_pages"]], "left_out": int(n["left_out"])}
        return out
    except Exception as exc:  # the old page stays
        print(f"::warning::Contacts: saved newsletter list not used ({type(exc).__name__}: {exc}); the old directory is built")
        return {}


def _newsletter_rows(readings: list[dict]) -> list[dict]:
    rows: dict[str, dict] = {}
    for n in readings:
        for c in n["rows"]:
            if c["key"] in rows or (c["kind"] == "email" and SKIP_EMAILS.search(c["key"])):
                continue
            about = "" if c["label"].endswith("printed in the newsletter") else c["label"]
            category = category_for(about, "")
            if a_schools_mail(c) and category in ("office", "priests", "other"):
                category = "other"
            rows[c["key"]] = dict(c, category=category, newsletter=n["url"], last="", weeks=1)
    return list(rows.values())


def _same_paper(a: dict, b: dict) -> bool:
    """One newsletter saved under two parishes: the same newsletter and the same contacts."""
    return bool(a.get("paper")) and a["paper"] == b.get("paper") \
        and {r["key"] for r in a["contacts"]} == {r["key"] for r in b["contacts"]}


# Frank, 02/01/2027: only regular numbers. Everything but the parish office, priests, safeguarding,
# SVP and helplines must have been printed in three different weeks, with a name that says what it is for.
ALWAYS_LISTED = {"office", "priests", "safeguarding", "svp", "helplines"}


def still_regular(row: dict, weeks: set) -> bool:
    if (row["kind"], row["key"]) in VERIFIED_PUBLIC_CONTACTS or row.get("category") in ALWAYS_LISTED:
        return True
    label = row.get("label") or ""
    if not label or "printed in the newsletter" in label:
        return False
    notice = dict(row, context=row.get("line") or "", last="")
    return len(weeks) >= REGULAR_WEEKS and not is_temporary(notice, row.get("category"))


# Not a name anyone could use (Frank, 02/01/2027).
JUNK_LABEL = re.compile(r"^to |\bto (?:book|enrol|donate|find)\b|diocesan society|\bRDS\b|enrolled|mary.?s meals|"
                        r"current offerings|shoebox|enrichment|\bweekend\b|if you|are you", re.I)
# No one could say who these are: a bare "number", or a verb and a first name.
UNKNOWN_LABEL = re.compile(r"printed in the newsletter|^\W*(?:(?:please|or|to)\s+)*(?:tele?phone|phone|tel|e-?mail|text|call|ring|"
                           r"contact|number|mobile|mob|whatsapp)\b(?:\s*(?:no\.?|number))?\W*(?:(?!office\b|parish\b)[\w’']+)?\W*$", re.I)
NOT_A_SITE = re.compile(r"facebook|google|parishpress|churchservices|churchmedia|mcnmedia|wordpress\.com|youtube")


def own_website(links: list, name: str) -> str:
    """The front page of the parish's own site, when a link we hold is on a domain named for the parish."""
    words = [w for w in re.findall(r"[a-z]{5,}", name.lower()) if w not in ("parish", "saint")]
    for _, url in links:
        m = re.match(r"(https?://([^/]+))", url)
        if m and not NOT_A_SITE.search(m[2]) and ("parish" in m[2] or any(w[:6] in m[2] for w in words)) \
                and _link_key(m[1]) not in DIOCESE_HOSTS.get("all", set()):
            return m[1] + "/"
    return ""


# Long or run-together names: a known service gets its plain name, otherwise the row is left out.
KNOWN_NAMES = [(re.compile(a, re.I), b) for a, b in (
    (r"vincent de paul|\bsvp\b|\bsvdp\b", "St Vincent de Paul"), (r"towards healing", "Towards Healing"),
    (r"towards peace", "Towards Peace"), (r"\balone\b(?! or)", "ALONE (older people)"), (r"samaritan", "Samaritans"),
    (r"childline", "Childline"), (r"pieta", "Pieta House"), (r"\baccord\b", "Accord (marriage)"),
    (r"al-?\s?anon|alnon", "Al-Anon"), (r"alcoholics anonymous", "Alcoholics Anonymous"), (r"\baware\b", "Aware"),
    (r"\btusla\b", "Tusla"), (r"seniorline", "SeniorLine"), (r"food ?bank", "Food bank"),
    (r"bereavement", "Bereavement support"),
    (r"designated (?:liaison )?person|\bDLP\b|safeguard|child protection", "Safeguarding contact"),
    (r"sacrist", "Sacristy"), (r"parish (?:office|centre)|pastoral centre", "Parish office"))]
PERSON = re.compile(r"(?:(?:Rev|Fr|Very Rev|V Rev|Canon|Sr|Mr|Mrs|Ms)\.? )?[A-Z][\w’'.]+(?: (?:Mc |Mac |O’ ?|O')?[A-Z][\w’'.]*){1,3}(?: (?:P\.?P|Adm)\.?)?$")


NOT_A_NAME = re.compile(r"readings|accessibility|notices|welcome|admission|bulletin|newsletter|certificate|priesthood|"
                        r"diocese, ireland|faith,|\bmeetings\b|^e ?-?mail$|^view\b|^request\b|^contact\b|deanery", re.I)


def plain_name(label: str) -> str:
    """"" when no plain name can be made of it."""
    t = label.strip(" .,:;-–…~=")
    tail = re.split(r":-?\s*| [-–—] ", t)[-1].strip(" .()")
    role = next((w for w in ("Safeguarding", "Secretary") if w.lower() in t.lower()), "")
    if tail != t and PERSON.match(tail) and not re.search(r"parish|office|helpline|centre|church|service", tail, re.I):
        return f"{tail} ({role.lower()})" if role else tail
    if NOT_A_NAME.search(t):
        return ""
    if re.search(r"\b(?:to|you|your|please|if|our|can|may|for further)\b", t, re.I):
        return next((name for rx, name in KNOWN_NAMES if rx.search(t)), "")
    if len(t) <= 40 and ":" not in t and not label.startswith("…") \
            and (len(t.split()) > 1 or re.match(r"(?:Samaritans|ALONE|Accord|Aware|Childline|Lifeline|Sacristy)$", t, re.I)):
        return t
    return next((name for rx, name in KNOWN_NAMES if rx.search(t)), "")


def tidy_rows(rows: list[dict], name: str) -> list[dict]:
    """Drop rows that would only puzzle a reader; give office addresses a plain name."""
    out, own = [], _norm(name)
    for r in rows:
        r = dict(r)
        label = r.get("label") or ""
        r.setdefault("said", label)
        if r.get("category") in ("office", "priests") and re.search(r"website|\bto book\b|\bemail\b|please", label, re.I) \
                and (r.get("category") == "office" or "parish" in r["key"]):
            r["label"] = label = "Parish office"
        if r.get("category") != "safeguarding" and (r["kind"], r["key"]) not in VERIFIED_PUBLIC_CONTACTS:
            if JUNK_LABEL.search(label) or UNKNOWN_LABEL.search(label):
                continue
            place = re.search(r"\(([A-Z][\w’' -]{3,})\)\s*:?$", label)
            if place and re.match(r"(?:Fr|Canon|Dean|Very Rev|Rev)\b", label) and _norm(place[1]) not in own:
                continue                      # a neighbouring parish's priest
        if (r["kind"], r["key"]) not in VERIFIED_PUBLIC_CONTACTS and (r["kind"], r["key"]) not in KNOWN_NATIONAL:
            if label.lower() in ("office", "parish", "parish office"):
                r["label"] = "Parish office"
            elif label and not (r.get("official") == "svp.ie"):
                r["label"] = plain_name(label)
                if not r["label"]:
                    continue
        if r["kind"] == "phone":
            shown, dialled = (re.sub(r"\D", "", str(x)) for x in (r.get("value", ""), r.get("href", "")))
            if len(shown) < 8 or (dialled and shown[-6:] != dialled[-6:]):
                continue                      # no area code, or the number shown is not the number dialled
        out.append(r)
    return out


PARISH_PRIEST = re.compile(r"\bP\.?P\b|parish priest|\badm(?:in|inistrator)?\b|moderator", re.I)
SENTENCE = re.compile(r"please|contact|e-?mail|booking|arrangement|hours|address|^parish$", re.I)


CURATE = re.compile(r"\bC\.?C\.?\b|\bcurate\b|\bdeacon\b", re.I)


def keep_useful(p: dict) -> None:
    """Frank, 02/01/2027: office or secretary, SVP, safeguarding, helplines and regular groups only. The parish
    priest stands in where there is no office contact; curates, deacons and unexplained "other" rows go."""
    has_office = any(r["category"] == "office" for r in p["contacts"] + p["official"])
    for field in ("contacts", "official"):
        kept = []
        for r in p[field]:
            if field == "official":
                if SENTENCE.search(r.get("label") or ""):
                    r = dict(r, label="Parish office")
                kept.append(r)
                continue
            if r["category"] == "priests" and not has_office and PARISH_PRIEST.search(r.get("label") or ""):
                r = dict(r, category="office")
            if r["category"] in ("priests", "other"):
                continue
            label = r.get("label") or ""
            if r["category"] == "office" and (len(label) > 60 or SENTENCE.search(label)):
                r = dict(r, label="Parish office")
            elif r["category"] not in ("safeguarding", "svp", "helplines") and SENTENCE.search(label):
                continue
            kept.append(r)
        p[field] = kept
    rows = p["contacts"] + p["official"]
    emails = {r["key"] for r in rows if r["kind"] == "email"}
    office_phone = any(r["category"] == "office" and not CURATE.search(r.get("label") or "") for r in rows)
    for field in ("contacts", "official"):
        p[field] = [r for r in p[field]
                    if not (office_phone and CURATE.search(r.get("label") or ""))
                    # "arishoffice@gmail.com" beside "parishoffice@gmail.com": the front was cut off
                    and not (r["kind"] == "email" and any(e != r["key"] and e.endswith(r["key"]) for e in emails))
                    and not (r["kind"] == "email" and r["key"].startswith("arishoffice@"))]
        named = [dict(r, label=clear_name(r, p.get("name", ""))) for r in p[field]]
        # an office row filed under "groups" or "diocese" joins the one Parish office line
        p[field] = [dict(r, category="office") if field == "contacts" and r["label"] in ("Parish office", "Parish secretary")
                    else r for r in named if r["label"]]


# Names a reader can understand (Frank, 02/01/2027): say what the number is for, or leave it out.
SERVICES = [(rx, name) for rx, name in KNOWN_NAMES if name not in ("Safeguarding contact", "Sacristy", "Parish office")]
SERVICES += [(re.compile(r"(?<!cancer )\blife-?line\b", re.I), "Lifeline")]
OWN_MAIL = re.compile(r"parish|office|church|secretary|info@|admin@", re.I)
GROUP_WORD = re.compile(r"club|group|choir|shed|legion|society|centre|center|hall|library|association|team|society|"
                        r"enquiries|bank|project|support|library|gaa|scouts|guides|ministry|council|committee|pioneer|school|"
                        r"helpline|line\b|service|games|festival|fund|trust|care|youth|band|counselling|alone|foundation|anonymous|lifeline|samaritans|women|men", re.I)


def clear_name(r: dict, parish: str) -> str:
    """The plain name for a row, or "" when nobody could tell who it is."""
    label, cat, official = (r.get("label") or "").strip(" .,:;-–…~="), r.get("category"), r.get("official")
    if (r["kind"], r["key"]) in VERIFIED_PUBLIC_CONTACTS:            # a hand-checked number keeps its checked name
        return VERIFIED_PUBLIC_CONTACTS[(r["kind"], r["key"])][0]
    if official == "svp.ie":
        return r.get("label") or ""
    if cat != "safeguarding":
        plain = next((n for rx, n in SERVICES if rx.search(label)), "")
        if plain:
            return plain
    if (r["kind"], r["key"]) in VERIFIED_PUBLIC_CONTACTS or (r["kind"], r["key"]) in KNOWN_NATIONAL:
        return r.get("label") or ""
    if label.isupper():
        label = label.title()
    said = f'{r.get("said") or ""} {label}'
    if re.search(r"vetting", said, re.I):
        return "Vetting office"
    if re.search(r"childline", said, re.I):
        return "Childline"
    if re.search(r"tuesday.s child", said, re.I):
        return "Tuesday’s Child"
    if re.search(r"\bPIPS\b", said):
        return "PIPS suicide prevention"
    if re.search(r"bereaved by suicide", said, re.I):
        return "Bereaved by suicide support"
    if re.search(r"\bMABS\b", said):
        return "MABS (money advice)"
    if cat != "safeguarding" and re.search(r"safeguarding|designated (?:liaison )?person", said, re.I):
        return "Safeguarding contact"
    if cat == "safeguarding":
        who = re.sub(r"\s*\(safeguarding\)|safeguarding.*|^(?:mr|mrs|ms)\.? ", "", label, flags=re.I).strip(" .,:;-–—")
        if PERSON.match(who) and not re.search(r"parish|contact|person|diocese|officer|deputy|designated|liaison|tusla|towards|child", who, re.I):
            return f"{who.title() if who.isupper() else who} (safeguarding)"
        return next((n for rx, n in SERVICES if n in ("Tusla", "Towards Healing", "Towards Peace") and rx.search(label)),
                    "Safeguarding contact")
    if cat == "svp":
        return "St Vincent de Paul"
    known = next((n for rx, n in SERVICES if rx.search(label)), "")
    if known:
        return known
    if re.search(r"secretary", said, re.I) and not re.search(r"finance", said, re.I):
        return "Parish secretary"
    if re.search(r"priest on duty|emergenc|sick call|priest on call", label, re.I):
        return "Emergencies (priest on duty)"
    if re.search(r"sacrist", label, re.I) and not re.search(r"office", label, re.I):
        return "Sacristy"
    if re.search(r"parochial house|presbytery", label, re.I):
        return "Parochial house"
    if re.search(r"(?:parish|pastoral) cent(?:re|er)", label, re.I) and not re.search(r"office", label, re.I):
        return "Parish centre"
    if re.search(r"parish office", said, re.I):
        return "Parish office"
    if re.search(r"parish contact", said, re.I):
        return "Parish contact"
    if cat in ("office", "priests"):
        if re.search(r"parish o\S{0,3}ce\b", label, re.I) or re.search(r"offi", label, re.I):
            return "Parish office"
        if PARISH_PRIEST.search(label):
            return "Parish priest"
        if r["kind"] == "email" and OWN_MAIL.search(r["key"]):
            return "Parish office"
        if re.match(r"(?:Very |V |Rt |Right )?(?:Rev|Fr|Canon|Mgr)\b", label):
            return "Parish contact" if official and not CURATE.search(label) else ""
        # listed as the parish's contact on its own or the diocese's website
        return "Parish contact" if official or "parish" in label.lower() else ""
    label = re.sub(r"\s*\(\d{5,}\)", "", label)
    if re.match(r"(?:or|and)\b|\(|pastoral area fr|mass cards|meetings in|diocesan website|confidential helplines", label, re.I):
        return ""
    if not label or PERSON.match(label) and not GROUP_WORD.search(label):
        return ""
    if len(label) > 40 or re.search(r"\b(?:please|you|your|if|if using|donate|call|contact|helpline available)\b|:", label, re.I):
        return ""
    return label


def another_office(r: dict, own: str, names: list[str]) -> bool:
    """"Stradbally Parish Office" printed by a neighbour, where Stradbally has a card of its own."""
    m = re.match(r"(?:the )?([\w’']{4,}) parish office$", r.get("said") or "", re.I)
    if not m or _norm(m[1]) in _norm(own):
        return False
    return any(_norm(n) == _norm(m[1]) for n in names)


def _listed_inside(a: dict, b: dict) -> bool:
    """a has no newsletter of its own and is named as part of b: "Streete (bulletin with Rathowen)" in
    "Rathowen & Streete", "Rathmullan" in "Milford, Rathmullan & Kerrykeel"."""
    if a.get("newsletters") or not b.get("newsletters"):
        return False
    words = lambda n: _norm(re.sub(r"\bparish\b", "", n, flags=re.I))  # noqa: E731
    own = words(re.sub(r"\(.*?\)", "", a["name"]))
    parts = [words(x) for x in re.split(r"&|,|/|\band\b", re.sub(r"\(.*?\)", "", b["name"]))]
    host = re.search(r"\(bulletin with (.*?)\)", a["name"])
    return bool(own) and (len(parts) > 1 and own in parts or bool(host) and words(host[1]) == words(b["name"]))


def join_same(plist: list[dict]) -> list[dict]:
    """One section for a parish (or a set of parishes) that would otherwise be shown twice."""
    groups: list[list[dict]] = []
    for p in sorted(plist, key=lambda p: not p.get("newsletters")):
        home = [g for g in groups if _same_paper(p, g[0]) or _listed_inside(p, g[0])]
        if len(home) == 1:
            home[0].append(p)
        else:
            groups.append([p])
    out = []
    for g in groups:
        if len(g) == 1:
            out.append(g[0])
            continue
        g = sorted(g, key=lambda p: (not p.get("newsletters"), _norm(p["name"])))
        one = dict(g[0])
        inside = [p for p in g[1:] if _listed_inside(p, g[0])]
        one["name"] = " / ".join(p["name"] for p in g if p not in inside)
        for field, key in (("contacts", "key"), ("official", "key"), ("svp", "key")):
            rows: dict = {}
            for p in g:
                for r in p[field]:
                    rows.setdefault(r[key], r)
            one[field] = list(rows.values())
        one["svp_local"] = any(p["svp_local"] for p in g)
        if one["svp_local"]:
            one["svp"] = []
        links = [(f"{p['name']} page", p["page"]) for p in g if p["page"]] + [x for p in g for x in p["links"]]
        one["links"] = list({u: (lab, u) for lab, u in links}.values())
        out.append(one)
    return sorted(out, key=lambda p: _norm(p["name"]))


def build_model(data: dict, site: Path | None = None, office: dict | None = None,
                newsletters: dict | None = None) -> dict:
    """Decide which contacts are national, diocese-wide or parish-only. Each contact listed once.

    Old OCR pages sometimes filed a page under the wrong parish header, so:
    * a contact is diocese-wide only if several parishes printed it in the SAME
      week's file (a misfiled page moves text, it doesn't copy it);
    * a parish-only contact goes to the parish that printed it in the most weeks.

    Regular contacts only (Frank 12/12/2026): event, appeal, ticket and project
    contacts are left out; anything but core contacts (parish office, priests,
    SVP, safeguarding, food banks, helplines, diocese) must be printed in two
    different weeks; nothing unprinted for STALE_WEEKS weeks; another parish's
    website or email is never filed under a parish; OCR misreads of the same
    number are listed once. Each parish also gets its basic contacts: parish
    office from its diocese page / website (``office``), Facebook, and St Vincent
    de Paul (its own conference, else the regional office).
    """
    newsletters = newsletters or {}
    model = {"national": [], "dioceses": {}, "svp_regions": list(SVP_REGIONS)}
    office = load_office() if office is None else office
    latest = max((i for p in data["dioceses"].values() for c in p.values() for r in c.values() for i in r["issues"]),
                 default=date.today().isoformat())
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
        known = KNOWN_NATIONAL.get((r["kind"], key))
        if known:
            r["label"], r["about"] = known[0], ""
            r["value"] = known[1] or r["value"]
        r["category"] = category_for((r.get("label") or "") + " " + (r.get("about") or ""), r.get("context", ""))
        return r

    def weeks_before(ref: str, n: int) -> str:
        return date.fromordinal(date.fromisoformat(ref).toordinal() - 7 * n).isoformat()

    def regular(r, verified, printed_cat, ref) -> bool:
        """printed_cat: category of the name printed beside the number (not the section heading).
        ref: the newest newsletter read for the parish (or diocese) the contact is listed under."""
        if verified:
            return True
        if not_listed(r) or is_temporary(r, printed_cat):
            return False
        lasting = {printed_cat, r["category"]} & {"safeguarding", "helplines", "svp", "food"}
        if r["last"] <= weeks_before(ref, STALE_WEEKS if lasting else STALE_WEEKS_OTHER):
            return False                                  # not printed for weeks: likely out of date
        core = bool({printed_cat, category_for(r["label"], "")} & ALWAYS_LISTED)
        if r["kind"] == "web" or not core:
            return r["weeks"] >= REGULAR_WEEKS
        return True

    nat_rows: dict[str, list] = defaultdict(list)
    for dio in DIOCESES:
        parishes = data["dioceses"].get(dio, {})
        idx = _parish_index(dio)
        canon = _canonical_names(parishes, idx)
        by_key: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
        per_file: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
        dio_latest = ""
        parish_latest: dict[str, str] = defaultdict(str)
        for name, contacts in parishes.items():
            cname = canon[name]
            for key, row in contacts.items():
                by_key[key][cname].append(row)
                for iss in row["issues"]:
                    per_file[key][iss].add(cname)
                    dio_latest = max(dio_latest, iss)
                    parish_latest[cname] = max(parish_latest[cname], iss)
        dio_rows, parish_rows = {}, defaultdict(dict)
        def make_row(rows, key, ref, guess=True):
            """One listing from every sighting of a contact, or None if it isn't a regular, named contact."""
            best = newest(rows)
            verified = (best["kind"], key) in VERIFIED_PUBLIC_CONTACTS or (best["kind"], key) in KNOWN_NATIONAL
            if not verified and CROPPED_EMAIL.fullmatch(key):
                return None                               # "parish@gmail.com": the front of the address was cut off
            if not verified and not any(display_label(finish(x, key), guess) for x in rows):
                return None                               # can't say what it's for
            if not verified and not display_label(finish(best, key), guess):
                best = max((x for x in rows if display_label(finish(x, key), guess)), key=lambda x: x["last"])
            r = finish(best, key)
            printed_cat = category_for(f'{r.get("label") or ""} {r.get("about") or ""}', "")
            r["label"] = display_label(r, guess)
            r["about"] = ""
            if not verified:            # what the name and its own sentence say, not the heading above
                r["category"] = category_for(r["label"], (r.get("context") or "").split(" | ", 1)[-1])
            if a_schools_mail(r) and r["category"] in ("office", "priests", "other"):
                return None                               # "enrol at office@dromleighns.ie" is the school's, not the parish office
            r["weeks"] = len({week_of(i) for x in rows for i in x["issues"]})
            r["first"] = min(x["first"] for x in rows)
            r["last"] = max(x["last"] for x in rows)
            r["issues_all"] = sorted({i for x in rows for i in x["issues"]})
            return r if regular(r, verified, printed_cat, ref) else None

        hosts = site_owners()
        for key, owners in by_key.items():
            if key in SVP_REGION_KEYS:
                continue                                  # the SVP regional office is listed for every parish
            rows = [r for rs in owners.values() for r in rs]
            together = max((len(ps) for ps in per_file[key].values()), default=1)
            if len(in_dioceses[key]) >= 3 or together >= 2:
                national = len(in_dioceses[key]) >= 3
                r = make_row(rows, key, latest if national else dio_latest, guess=not national)
                if r is None:
                    continue
                if len(in_dioceses[key]) >= 3:
                    if (r["kind"], key) not in VERIFIED_PUBLIC_CONTACTS and (r["kind"], key) not in KNOWN_NATIONAL and (
                            r["kind"] == "web" or r["category"] not in NATIONAL_CATEGORIES):
                        continue                  # national list: helplines and services only, named by the provider
                    r["count"] = len(owners)
                    nat_rows[key].append(r)
                    continue
                wide_words = DIOCESE_WORDS.search(r.get("label", "") + " " + r.get("context", ""))
                if together >= 3 or wide_words:
                    r["count"] = together
                    dio_rows[key] = r
                    continue
            # one parish's contact: an address on a parish's own website is that parish's;
            # otherwise the parish that printed it in the most weeks (a misfiled page is a one-off)
            site_owner = [p for p in owners if any((dio, k) in hosts.get(_host_of({"kind": rows[0]["kind"], "key": key}), ())
                                                   for k in (idx.get(_norm(p)) or {}).get("keys", []))]
            owner = site_owner[0] if site_owner else max(
                owners, key=lambda p: (len({week_of(i) for x in owners[p] for i in x["issues"]}),
                                       max(x["last"] for x in owners[p])))
            r = make_row(owners[owner], key, parish_latest.get(owner) or dio_latest)
            if r is not None and r["category"] != "other":   # a parish lists what it is for, or not at all
                parish_rows[owner][key] = r
        # official parish office contacts (diocese page / parish website), keyed by parish key
        off_by_key = (office.get("dioceses") or {}).get(dio) or {}
        regions = DIOCESE_SVP.get(dio, [])
        read = newsletters.get(dio) or {}
        by_name: dict[str, list] = defaultdict(list)
        for key, n in read.items():
            ent = next((e for e in idx.values() if key in e["keys"] or n.get("base") in e["keys"]), None)
            by_name[ent["name"] if ent else n["name"]].append(n)
        new_keys = {c["key"] for n in read.values() for c in n["rows"]}
        if read:        # each newsletter line now sits under its own parish: the old shared list goes
            dio_rows = {k: r for k, r in dio_rows.items()
                        if (r["kind"], k) in VERIFIED_PUBLIC_CONTACTS and k not in new_keys}
        names = set(parish_rows) | {e["name"] for e in idx.values()} | set(by_name)
        all_names = sorted(names)
        plist = []
        for name in sorted(names, key=_norm):
            ent = idx.get(_norm(name), {"name": name, "keys": [], "links": []})
            links, seen = [], set()
            facebook = [u for lab, u in ent["links"] if lab == "Facebook"]
            for key in ent["keys"]:
                facebook += [u for u in (off_by_key.get(key) or {}).get("facebook") or [] if parish_links.place(dio, key, u)]
            have_fb = False
            for label, url in ent["links"] + [("Facebook", u) for u in facebook]:
                k = _link_key(url)
                if k in seen or (label == "Facebook" and have_fb):
                    continue
                seen.add(k)
                have_fb = have_fb or label == "Facebook"
                links.append((label, url))
            page = None
            for pkey in ent["keys"]:
                rel = f"parishes/{dio}/{pkey}.html"
                if site is None or (site / rel).exists():
                    page = "/" + rel
                    break
            news = list(parish_rows.get(name, {}).values())
            if not have_fb:             # the parish Facebook page its newsletter prints goes with its links
                fb = next((r for r in news if r["kind"] == "web" and r["key"].startswith("facebook.com/")), None)
                if fb:
                    links.append(("Facebook", fb["href"]))
            link_roots = {_site_root(u) for lab, u in links if lab != "Facebook"} | \
                         {_link_key(u) for lab, u in links if lab == "Facebook"}
            contacts = [r for r in news
                        if not (r["kind"] == "web" and (_site_root(r["href"]) in link_roots
                                                        or _link_key(r["href"]) in link_roots))
                        and not others_site(r, dio, ent["keys"])]
            contacts = [r for r in (_not_other_parish(r, name, all_names) for r in contacts) if r]
            contacts = drop_misreads(contacts)
            readings = by_name.get(name) or []
            state = ""
            if readings:
                states = {n["state"] for n in readings}
                state = "unreadable" if states == {"unreadable"} else "partly" if states != {"read"} else "read"
                # the new reading replaces the old newsletter rows, and an unread paper's are not shown as current
                # (they all stay in the data)
                contacts = [r for r in contacts if (r["kind"], r["key"]) in VERIFIED_PUBLIC_CONTACTS]
                found = [r for r in _newsletter_rows(readings)
                         if still_regular(r, max(({week_of(i) for i in (rows.get(r["key"]) or {}).get("issues", [])}
                                                  for rows in data["dioceses"].get(dio, {}).values()),
                                                 key=len, default=set()))]
                keys = {r["key"] for r in found}
                contacts = found + [r for r in contacts if r["key"] not in keys]
            news_keys = {r["key"] for r in contacts}
            official, off_sources, checked = [], [], ""
            for key in ent["keys"]:
                row = off_by_key.get(key) or {}
                checked = max(checked, row.get("checked") or "")
                for c in row.get("contacts") or []:
                    if c["key"] in news_keys or c["key"] in {o["key"] for o in official} \
                            or c["key"] in SVP_REGION_KEYS:
                        continue
                    if not_the_office(c, key) or (c["kind"] == "phone" and far_from(c["key"], dio)):
                        continue
                    o = dict(c)
                    o["raw_label"] = c.get("label") or ""
                    lab = tidy_label(c.get("label") or "")
                    if _norm(lab) in idx and _norm(lab) != _norm(name):
                        continue                          # "The Lough" beside a number on Ballyphehane's page: another parish's
                    if not lab or re.match(r"(?:address|ireland|dublin|parish|contact|office hours|opening hours|"
                                           r"please note|(?:call )?now button)\b", lab, re.I) or \
                            re.fullmatch(r"[A-ZÁÉÍÓÚ][\w'’\-]+", lab) or \
                            ("," in lab and re.search(r"\d|\broad\b|\brd\b|street|avenue|lane|dublin|cork\b|\bco\.",
                                                      lab, re.I)):
                        lab = "Parish office"              # an address or a bare place name says nothing more
                        o["guessed"] = not _SAYS_WHOSE.search(f'{c.get("label") or ""} {c.get("context") or ""}')
                    o["label"] = lab
                    o["category"] = "office"
                    o["checked"] = row.get("checked") or ""
                    o["official"] = "diocese website" if _site_root(c.get("source") or "") in DIOCESE_HOSTS.get(dio, ()) \
                        else "parish website"
                    official.append(o)
            def elses(o: dict) -> bool:                     # a number that is only guessed to be the office's, on a line that says it is not
                return o["kind"] == "phone" and bool(o.get("guessed")) and not said_plainly(o, name)

            # Where the office's own lines are known, no other number on that website is guessed to be it: those are the schools'.
            known = {_site_root(o.get("source") or "") for o in official if o.get("own") and o["kind"] == "phone"}
            if known:
                official = best_office([o for o in official if not elses(o) and not (
                    o["kind"] == "phone" and o.get("guessed") and _site_root(o.get("source") or "") in known)], phones=4, emails=3)
            else:                                          # nothing moves up into the place of a number that goes
                official = [o for o in best_office(official) if not elses(o)]
            local_svp = any(r["category"] == "svp" for r in contacts)
            if not readings and not contacts and not links and not page and not official and _norm(name) not in idx:
                continue                                  # a parish of the diocese has a card, even when we know nothing but its name
            plist.append({"name": name, "page": page, "here": newsletter_here(site, page), "links": links, "contacts": contacts,
                          "official": official, "checked": checked,
                          "svp": [] if local_svp else (svp_rows(regions[0]) if len(regions) == 1 else []),
                          "svp_local": local_svp, "state": state,
                          "newsletters": [(n["url"], n["date"]) for n in readings],
                          "pictures": any(n.get("pictures") for n in readings),
                          "bad_pages": sorted({p for n in readings for p in n["bad_pages"]}),
                          "left_out": sum(n["left_out"] for n in readings),
                          "latest": max((r["last"] for r in contacts), default=""),
                          "paper": next((n.get("paper") for n in readings), None)})
        plist = join_same(plist)
        for p in plist:
            before = p["contacts"] + p["official"]
            for field in ("contacts", "official", "svp"):
                p[field] = tidy_rows(p[field], p["name"])
            keep_useful(p)
            p["contacts"] = [r for r in p["contacts"] if not another_office(r, p["name"], [q["name"] for q in plist])]
            site_url = own_website(p["links"], p["name"])
            if site_url and not any(lab == "Website" for lab, _ in p["links"]):
                p["links"] = [("Parish website", site_url)] + p["links"]
            northern = any(r["kind"] == "phone" and "2" == r["key"].removeprefix("+44")[:1] and r["key"].startswith("+44")
                           for r in before)
            if northern and not p["svp"] and not p["svp_local"] and "north" in regions:
                p["svp"] = svp_rows("north")
        model["dioceses"][dio] = {"slug": DIOCESES[dio][0], "name": DIOCESES[dio][1], "latest": dio_latest,
                                  "wide": [dict(r, label=n) for r in tidy_rows(list(dio_rows.values()), "")
                                           if r["category"] not in ("priests", "other") and (n := clear_name(r, ""))], "parishes": plist, "regions": regions,
                                  "read": bool(read)}
    for key, rows in nat_rows.items():
        if newsletters and (rows[0]["kind"], key) not in VERIFIED_PUBLIC_CONTACTS \
                and (rows[0]["kind"], key) not in KNOWN_NATIONAL:
            continue                              # old rows named from a neighbouring heading
        r = dict(newest(rows))
        r["count"] = sum(x["count"] for x in rows)
        r["dioceses"] = len(in_dioceses[key])
        model["national"].append(r)
    return model


def _diocese_hosts() -> dict[str, set]:
    """Host(s) of each diocese's own website, from its parishes' diocese cards."""
    out: dict[str, set] = defaultdict(set)
    for dio in DIOCESES:
        path = ROOT / "parishes" / CONTACT_FILES.get(dio, f"{dio}_diocese_contacts.json")
        try:
            rows = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        for row in rows.values():
            if isinstance(row, dict):
                for field in ("diocese_card", "website"):
                    url = str(row.get(field) or "")
                    h = _site_root(url) if re.match(r"https?://", url) else ""
                    if h and (field == "diocese_card" or "diocese" in h):
                        out[dio].add(h)
    return out


DIOCESE_HOSTS = _diocese_hosts()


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


def _group_rows(rows: list[dict], by_notice: bool = False) -> list[tuple[str, list[dict], str]]:
    """One line per name: (label, contacts, last printed). Phone, then email, then web.

    by_notice: diocese-wide and national lists, where the same name ("Parochial House")
    printed by different parishes is not the same contact — only one notice's
    numbers share a line."""
    groups: dict[str, list[dict]] = {}
    order = []
    for r in rows:
        lab = r.get("label") or ""
        k = _norm(lab) or f"__{r['key']}"
        if r.get("newsletter") and by_notice:
            k += f"|{r['newsletter']}|{r.get('page')}|{r.get('date')}"
        if by_notice and k and not r.get("official"):
            k += "|" + (_sentence_key(r) or r["key"])
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(r)
    out = []
    for k in order:
        g = sorted(groups[k], key=lambda r: (("phone", "email", "web").index(r["kind"]), r["key"]))
        label = max((r.get("label") or "" for r in g), key=len)
        g.sort(key=lambda r: (("phone", "email", "web").index(r["kind"]), r["key"]))
        out.append((label, g, max(r.get("last") or "" for r in g)))
    out.sort(key=lambda t: (_norm(t[0]) == "", _norm(t[0])))
    return out


def _source(g: list[dict], page: str | None, show_count: str) -> str:
    """One short proof line: where the contact was printed."""
    if not show_count:
        printed_in = [r for r in g if r.get("newsletter")]
        listed_on = [r for r in g if r.get("official")]
        older = [r for r in g if not r.get("official") and not r.get("newsletter")]
        if older and listed_on:
            return _source(older, page, "") + " · " + _source(listed_on, page, "")
        if printed_in and listed_on:
            return _source(printed_in, page, "") + " · " + _source(listed_on, page, "")
        if len({r.get("source") for r in listed_on}) > 1:
            return " · ".join(dict.fromkeys(_source([r], page, "") for r in listed_on))
    if any(r.get("official") for r in g):
        r = next(r for r in g if r.get("official"))
        text = "svp.ie" if r["official"] == "svp.ie" else r["official"]
        return f"Source: {_a(r['source'], text) if r.get('source') else esc(text)}"
    if g[0].get("newsletter"):
        r = g[0]
        # the printed line is kept here because next week's newsletter replaces this one
        lines = list(dict.fromkeys(x["line"] for x in g if x.get("line")))
        printed = "".join(f"<q>{esc(x)}</q> " for x in lines) or ("Read from a picture. " if r.get("how") == "picture" else "")
        if lines and any(x.get("how") == "picture" and not x.get("line") for x in g):
            printed += "Also read from a picture. "
        return printed + _a(r["newsletter"], "Newsletter page")
    sources = sorted({r["provider_source"] for r in g if r.get("provider_source")})
    last = max(r.get("last") or "" for r in g)
    proof = " · " + _a(sources[0], "Official source") if sources else ""
    if show_count:
        n = max(r.get("count", 0) for r in g)
        where = f"{n} {show_count}" if n else "parish newsletters"
        return f"Source: {esc(where)}{proof}"
    paper = _a(page, "newsletter") if page else "newsletter"
    return f"Source: {paper}{proof}"


def _rows_html(rows: list[dict], show_count: str = "", page: str | None = None) -> str:
    parts = []
    for label, g, last in _group_rows(rows, by_notice=bool(show_count)):
        links = " ".join(f'<span class="c-{r["kind"]}"><span aria-hidden="true">{ICON[r["kind"]]}</span> '
                         f'{_a(r["href"], r["value"])}</span>' for r in {(x["kind"], x["key"]): x for x in g}.values())
        lab = f'<span class="c-label">{esc(label)}</span>' if label else ""
        parts.append(f'<li>{lab}<span class="c-links">{links}</span>'
                     f'<details class="c-more"><summary>Details</summary><small>{_source(g, page, show_count)}</small></details></li>')
    return "<ul class=\"c-list\">" + "".join(parts) + "</ul>"


def _by_category(rows: list[dict], show_count: str = "", level: int = 3, collapse_other: bool = True,
                 page: str | None = None, skip: tuple = ()) -> str:
    cats = defaultdict(list)
    for r in rows:
        if r["category"] not in skip:
            cats[r["category"]].append(r)
    out = []
    for c in CATEGORY_ORDER:
        if not cats.get(c):
            continue
        body = _rows_html(cats[c], show_count, page)
        head = CATEGORY_HEAD[c]
        if c == "other" and collapse_other:
            out.append(f'<details class="c-other"><summary>{esc(head)} ({len(_group_rows(cats[c]))})</summary>{body}</details>')
        else:
            out.append(f'<h{level} class="c-cat">{esc(head)}</h{level}>{body}')
    return "".join(out)


CSS = """
.c-par>summary{cursor:pointer;min-height:44px}.c-par>summary h2{display:inline;font-family:Georgia,serif;color:#14524f;font-size:1.15rem}
section.box:has(>.c-par:not([open])){padding:8px 16px;margin-bottom:8px}
.c-more summary{cursor:pointer;color:#166678;font-size:.85rem;padding:4px 0}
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
.c-none{font-weight:400;color:#7a8785;font-size:.9rem;margin:2px 0 4px}
.p-status{margin:2px 0 6px;font-size:.85rem;font-weight:600}
.p-status.ok{color:#1f6b3a}
.p-status.basic{color:#8a6d1e}
section.box.basic{background:#fbfbf8}
section.box.extra{border:2px solid #a87d1f;border-left-width:10px;background:#fffaf0}
.c-hours{margin:4px 0 8px;font-size:1.05rem}
.c-extra{display:block;margin:2px 0 0 18px;color:#6b4e0e;font-weight:700;font-size:.95rem}
.toc a.toc-basic{color:#7a8785;border-style:dashed}
.c-more{margin-top:4px}
.c-links{display:flex;flex-wrap:wrap;gap:2px 14px;flex:2 1 18em}
.c-links span{white-space:nowrap}
.c-list small{flex-basis:100%;color:#7a8785;font-size:.76rem}
.c-list small a{color:#5d7a78}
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
 var par=sec.querySelector('details.c-par');if(par)par.open=!!q&&(hitSec||any);
 sec.classList.toggle('hidden',!(hitSec||any));});});
function go(){var e=location.hash&&document.getElementById(location.hash.slice(1));var d=e&&e.querySelector('details.c-par');if(d)d.open=true}
addEventListener('hashchange',go);go();})();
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
        "<meta name=\"robots\" content=\"noindex, nofollow, noarchive, noai, noimageai\" />\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, maximum-scale=5\" />\n"
        f"<title>{esc(title)} | Parish Press</title>\n"
        f"<meta name=\"description\" content=\"{esc(desc)}\" />\n"
        f"<link rel=\"canonical\" href=\"https://www.parishpress.ie{canonical}\" />\n"
        "<link rel=\"icon\" type=\"image/png\" href=\"/favicon.png\" />\n"
        "<link rel=\"apple-touch-icon\" href=\"/apple-touch-icon.png\" />\n"
        f"<style>{CSS}{fcss}</style>\n</head>\n<body>\n<div class=\"page\">\n{body}\n</div>\n{foot}\n{FIND_JS}</body>\n</html>\n"
    )


NOTE = ("Regular contacts printed in parish newsletters, plus each parish office from its diocese page or website. "
        "Contacts for one-off events, appeals and ticket sales are left out. Numbers can change, so each one shows "
        "where it came from under Details.")
BASIC_CATS = ("office", "svp")


def _saved(name: str) -> dict:
    try:
        return json.loads((ROOT / "parishes" / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _for_parish(saved: dict, dio: str, p: dict) -> list[tuple[str, object]]:
    """[(key used, entry)] a small hand-kept file holds for this parish card.

    A card is matched by its name ("name:Shankill") or by a newsletter page's file name."""
    name = "name:" + p["name"]
    if name in saved.get(dio, {}):
        return [(name, saved[dio][name])]
    found = []
    urls = [u for u, _ in p.get("newsletters") or []] + [(p.get("here") or ("", ""))[0], p.get("page") or ""]
    for u in urls:
        m = re.match(r"/parishes/([\w-]+)/([\w-]+)\.html", u or "")
        if m and m[1] == dio:
            stem = re.sub(r"-(ocr|pdf)$", "", m[2])
            if stem in saved.get(dio, {}) and stem not in [k for k, _ in found]:
                found.append((stem, saved[dio][stem]))
    return found


def add_hours_and_cafes(model: dict) -> None:
    """Office opening times and community cafés, matched by the parish's newsletter page."""
    for field, name in (("hours", "office_hours.json"), ("cafe", "community_cafes.json")):
        saved = _saved(name)
        for dio, d in model["dioceses"].items():
            for p in d["parishes"]:
                if found := _for_parish(saved, dio, p):
                    p[field] = found[0][1]


def apply_fixes(model: dict, saved: dict | None = None) -> list[str]:
    """Hand-checked corrections (parishes/directory_fixes.json), each touching one parish card only.

    Returns the entries that matched no parish."""
    saved = _saved("directory_fixes.json") if saved is None else saved
    unused = {f"{dio}/{k}" for dio, v in saved.items() if dio != "note" for k in v}
    for dio, d in model["dioceses"].items():
        for p in d["parishes"]:
            for stem, fix in _for_parish(saved, dio, p):
                unused.discard(f"{dio}/{stem}")
                gone = set(fix.get("remove") or [])
                for field in ("contacts", "official", "svp"):
                    p[field] = [r for r in p[field] if r["key"] not in gone]
                for category, label, value in fix.get("add") or []:
                    kind = "email" if "@" in value else "phone"
                    key = value.lower() if kind == "email" else phone_key(value)
                    if any(r["key"] == key and r["category"] == category for r in p["contacts"]):
                        continue
                    href = "mailto:" + value if kind == "email" else tel_href(key)
                    p["contacts"].append({"kind": kind, "key": key, "value": value, "href": href,
                                          "label": label, "category": category, "last": ""})
    return sorted(unused)


def apply_names(model: dict, rows: list | None = None) -> int:
    """Clearer names (parishes/name_fixes.json); a row is renamed only while it still has the old name."""
    rows = _saved("name_fixes.json").get("names", []) if rows is None else rows
    wanted = {(d, p, k, old): new for d, p, k, old, new in rows}
    done = 0
    for dio, d in model["dioceses"].items():
        for p in d["parishes"]:
            slug = re.sub(r"[^a-z0-9]+", "-", p["name"].lower().replace("’", "-")).strip("-")
            for field in ("contacts", "official", "svp"):
                for i, r in enumerate(p.get(field) or []):
                    new = wanted.get((dio.replace("_", "-"), slug, r["key"], r.get("label")))
                    if new:
                        p[field][i] = {**r, "label": new}
                        done += 1
    return done


def add_missing_offices(model: dict, rows: list | None = None) -> int:
    """Office contacts (parishes/office_extra.json) for a parish that shows none; never replaces one."""
    rows = _saved("office_extra.json").get("offices", []) if rows is None else rows
    simple = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    wanted = {(simple(d), simple(p)): (ph, em) for d, p, ph, em in rows}
    done = 0
    for dio, d in model["dioceses"].items():
        for p in d["parishes"]:
            found = wanted.get((simple(dio), simple(p["name"])))
            if not found or p["official"] or any(r["category"] == "office" for r in p["contacts"]):
                continue
            for kind, value in zip(("phone", "email"), found):
                if value:
                    key = value.lower() if kind == "email" else phone_key(value)
                    if not key:                       # not a number we can dial: leave it out
                        continue
                    href = "mailto:" + value if kind == "email" else tel_href(key)
                    p["contacts"].append({"kind": kind, "key": key, "value": value, "href": href,
                                          "label": "Parish office", "category": "office", "last": ""})
            done += 1
    return done


def _basic_html(p: dict, d: dict) -> str:
    """Parish office, St Vincent de Paul and Facebook — shown for every parish, newsletter or not."""
    office_rows = [r for r in p["contacts"] if r["category"] == "office"] + p["official"]
    svp_rows_ = [r for r in p["contacts"] if r["category"] == "svp"] + p["svp"]
    parts = ['<h3 class="c-cat">Parish office</h3>']
    if p.get("hours"):
        parts.append(f'<p class="c-hours"><b>Office open:</b> {esc(p["hours"])}</p>')
    if office_rows:
        parts.append(_rows_html(office_rows, page=(p["here"] or ("", ""))[1]))
    else:
        card = next((u for lab, u in p["links"] if lab == "Diocese page"), "")
        where = f" — see its {_a(card, 'diocese page')}" if card else ""
        parts.append(f'<p class="c-none">No parish office number found yet{where}.</p>')
    parts.append('<h3 class="c-cat">St Vincent de Paul</h3>')
    if svp_rows_:
        parts.append(_rows_html(svp_rows_, page=(p["here"] or ("", ""))[1]))
    else:
        parts.append('<p class="c-none">Ask your nearest SVP regional office — '
                     '<a href="#svp-offices">see the SVP offices for this diocese</a> or '
                     + _a(SVP_HELP_URL, "ask for help online") + ".</p>")
    if p.get("cafe"):
        parts.append(f'<h3 class="c-cat">Community café</h3><p class="c-hours">{esc(p["cafe"])}</p>')
    return "".join(parts)


BASIC_ONLY = ("office", "priests", "svp", "safeguarding")


def has_extras(p: dict) -> bool:
    """More than office, SVP and safeguarding is listed: a club, group, helpline or food help."""
    return bool(p.get("cafe")) or any(r["category"] not in BASIC_ONLY for r in p["contacts"])


def _status(p: dict) -> str:
    if p.get("state"):
        links = " · ".join(_a(u, f"newsletter of {d}" if d else "newsletter page") for u, d in p["newsletters"])
        if p["state"] == "unreadable":
            earlier = " The contacts below are from earlier weeks." if any(r.get("newsletter") for r in p["contacts"]) else ""
            return ('<p class="p-status basic">Their newsletter could not be read (it is a picture or its text is '
                    f'scrambled). Please open the {links}.{earlier}</p>')
        part = ""
        if p["state"] == "partly":
            pages = ", ".join(str(n) for n in p["bad_pages"])
            part = f" Part of it could not be read{' (page ' + pages + ')' if pages else ''}."
            if p.get("pictures"):
                part = (f" Part of it is a picture{' (page ' + pages + ')' if pages else ''}: from that part only what was "
                        "read the same way twice is shown, so please check the newsletter too.")
        if any(r.get("newsletter") for r in p["contacts"]):
            return f'<p class="p-status ok">Newest: {links}.{part}</p>'
        said = ("No parish or community contact found" if p["left_out"] else "No phone number or email found")
        return f'<p class="p-status basic">{said} in the text of the {links}.{part}</p>'
    if p["contacts"]:
        return ''
    if p["here"]:
        return '<p class="p-status basic">Newsletter read — no regular contacts printed in it. Basic contacts only.</p>'
    return '<p class="p-status basic">We couldn’t find this week’s newsletter — basic contacts only.</p>'


def render_diocese(d: dict, today: str) -> str:
    wide = d["wide"]
    parishes = d["parishes"]
    with_news = sum(1 for p in parishes if p["contacts"])
    extras = sum(1 for p in parishes if has_extras(p))
    toc = "".join(f'<li><a href="#{esc(_slug(p["name"]))}"{"" if p["contacts"] else " class=toc-basic"}>'
                  f'{esc(p["name"])}</a></li>' for p in parishes)
    parts = [
        '<header class="top">',
        f'<a href="/directory/">&larr; All dioceses</a>',
        f'<h1>{esc(d["name"])} directory</h1>',
        f'<p class="lead">Parish offices, priests, St Vincent de Paul, food banks, clubs and groups across the '
        f'Diocese of {esc(d["name"])}. '
        + ('Each newsletter contact is shown under the parish that printed it.</p>' if d.get("read") else
           'Each contact is listed once: numbers used by several parishes are under “Diocese-wide”.</p>'),
        f'<p class="lead"><a href="/dioceses/{d["slug"]}/" target="_blank" rel="noopener">This week’s {esc(d["name"])} newsletters</a> · '
        '<a href="/directory/#national" target="_blank" rel="noopener">National helplines</a></p>',
        f'<p class="note">{esc(NOTE)}</p>',
        f'<p class="lead"><b>{len(parishes)} parishes:</b> {with_news} with contacts from their newsletters, '
        f'{len(parishes) - with_news} with basic contacts only (shown in grey below).</p>',
        f'<p class="lead"><b>{extras} parishes have local groups and more.</b> They have a gold edge below.</p>' if extras else "",
        '<div class="find"><label for="c-find"><b>Search this directory</b></label><br>'
        '<input id="c-find" type="search" placeholder="Parish, group or name — e.g. Vincent, bingo, Men’s Shed" autocomplete="off"></div>',
        f'<ul class="toc"><li><a href="#diocese-wide"><b>Diocese-wide</b></a></li>{toc}</ul>',
        "</header>",
    ]
    svp = [r for reg in d.get("regions", []) for r in svp_rows(reg)]
    wide_html = _by_category(wide, "parish newsletters") if wide else \
        '<p class="c-none">No contact has been printed by several parishes yet.</p>'
    svp_html = ('<h3 class="c-cat" id="svp-offices">St Vincent de Paul regional offices</h3>'
                + _rows_html(svp) + '<p class="c-none">Or ' + _a(SVP_HELP_URL, "ask SVP for help online") + ".</p>"
                if svp else "")
    parts.append('<section class="box" id="diocese-wide"><h2>Diocese-wide</h2>' + svp_html + wide_html + "</section>")
    for p in parishes:
        links = [_a(p["here"][1], p["here"][0])] if p["here"] else []
        links += [_a(u, lab) for lab, u in p["links"]]
        more = _by_category(p["contacts"], page=(p["here"] or ("", ""))[1], skip=BASIC_CATS,
                            collapse_other=not p.get("state"))
        more = f'<div class="c-more">{more}</div>' if more else ""
        extra = has_extras(p)
        cls = "box extra" if extra else "box" if p["contacts"] else "box basic"
        label = '<span class="c-extra">★ Local groups and more</span>' if extra else ""
        parts.append(f'<section class="{cls}" id="{esc(_slug(p["name"]))}"><details class="c-par"><summary><h2>{esc(p["name"])}</h2>{label}</summary>'
                     f'{_status(p)}<div class="p-links">{" · ".join(links)}</div>{_basic_html(p, d)}{more}</details></section>')
    parts.append(f'<p><small>Updated {uk(today)}. Wrong or missing? Email '
                 '<a href="mailto:bulletins@parishpress.ie">bulletins@parishpress.ie</a>.</small></p>')
    return _page(f"{d['name']} parish directory",
                 f"Phone numbers, emails and websites for parishes, St Vincent de Paul, food banks and groups in the "
                 f"Diocese of {d['name']}.", "\n".join(parts), f"/directory/{d['slug']}/")


def render_index(model: dict, today: str) -> str:
    cards = []
    for dio, d in model["dioceses"].items():
        n = sum(len(_group_rows(p["contacts"] + p["official"])) for p in d["parishes"]) + len(_group_rows(d["wide"]))
        cards.append(f'<li><a href="/directory/{d["slug"]}/" target="_blank" rel="noopener"><b>{esc(d["name"])}</b>'
                     f'<small>{len(d["parishes"])} parishes · {n} contacts</small></a></li>')
    nat = model["national"]
    parts = [
        '<header class="top">',
        '<h1>Parish directory</h1>',
        '<p class="lead">Parish offices, priests, St Vincent de Paul, food banks, Men’s Sheds, bingo, bowls, choirs, '
        'support groups and more, for every parish in Ireland. Pick a diocese.</p>',
        f'<p class="note">{esc(NOTE)}</p>',
        "</header>",
        '<section class="box"><h2><a href="/phone-book/">Parish Phone Book</a></h2>'
        '<p class="lead">Find your parish and tap a number to ring it.</p></section>',
        f'<ul class="dio-grid">{"".join(cards)}</ul>',
    ]
    svp = [r for reg in model.get("svp_regions", []) for r in svp_rows(reg)]
    if svp:
        parts.append('<section class="box" id="svp"><h2>St Vincent de Paul regional offices</h2>'
                     + _rows_html(svp) + '<p class="c-none">Or ' + _a(SVP_HELP_URL, "ask SVP for help online")
                     + ".</p></section>")
    parts.append('<section class="box" id="pregnancy"><h2>Pregnancy help (pro-life)</h2><ul class="c-list">'
                 '<li>Gianna Care (Republic, free, day or night): <a href="tel:1800111141">1800 111 141</a></li>'
                 '<li>Stanton Healthcare, Belfast: <a href="tel:02890332882">028 9033 2882</a></li>'
                 '<li>Every Life Counts (baby loss, serious diagnosis): <a href="tel:018733819">01 873 3819</a></li>'
                 '<li>Healing after abortion: ' + _a("https://www.rachelsvineyard.ie/", "Rachel’s Vineyard") + '</li></ul></section>')
    if nat:
        parts.append('<section class="box" id="national"><h2>National helplines & services</h2>'
                     '<p class="lead">Printed by parishes in three or more dioceses, so listed here once.</p>'
                     + _by_category(nat, "parish newsletters") + "</section>")
    parts.append(f'<p><small>Updated {uk(today)}.</small></p>')
    return _page("Parish directory",
                 "Phone numbers, emails and websites for parishes, St Vincent de Paul, food banks, clubs and "
                 "groups in every Irish diocese.", "\n".join(parts), "/directory/")


def _slug(name: str) -> str:
    return "p-" + (_norm(name).replace(" ", "-") or "parish")


def write_site(site: Path, model: dict, today: str) -> int:
    out = site / "directory"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(scrub_not_listed(render_index(model, today)), encoding="utf-8")
    n = 1
    for d in model["dioceses"].values():
        p = out / d["slug"]
        p.mkdir(parents=True, exist_ok=True)
        (p / "index.html").write_text(scrub_not_listed(render_diocese(d, today)), encoding="utf-8")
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
    newsletters = read_newsletters(site)
    model = build_model(data, site, newsletters=newsletters)
    add_hours_and_cafes(model)
    print("offices added", add_missing_offices(model))
    print("renamed", apply_names(model), "of", len(_saved("name_fixes.json").get("names", [])))
    for missed in apply_fixes(model):
        print(f"::warning::Contacts: no parish card for the fix {missed}")
    n = write_site(site, model, date.today().isoformat())
    print(f"Contacts directory: {n} pages ({pages} current OCR pages added).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
