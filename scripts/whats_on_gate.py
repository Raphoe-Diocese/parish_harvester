"""The last gate before a card is shown on a "What's on" page (28/12/2026, for every diocese).

whats_on_notices.py takes out what is clearly not an event. Raphoe's newsletters needed no more, but
470 newsletters from 25 dioceses hold far more that is neither: Mass names in a dozen shorthands, feast days,
reflections, office and bulletin notices. So a card must also SAY what is on: the heading, or the sentence with
the day, has to name an activity. Free, no AI. Since 28/12/2026 it is the spare for newsletters the reader (whats_on_reader.py) has not read. How it was tested: notes/WHATS_ON.md.
"""
from __future__ import annotations

import re

try:
    from scripts import whats_on_notices as notices_
except ImportError:
    import whats_on_notices as notices_

# Something a person could go to.
ACTIVITY = re.compile(r"""\b(?:bingo|quiz\w*|concerts?|coirm|ceolchoirm|recitals?|gala|ball|musicals?|panto\w*|drama|theatre|comedy|performances?|performing|festival|fleadh|f[ée]ile|
    c[ée]il[ií]\w*|danc\w+|disco|damhsa|social|soc[ií]al|part(?:y|ies)|cóisir|get[- ]together|gathering|homecoming|reunion|celebration\ (?:night|evening)|little\ christmas|nollaig\ na\ mban|
    lunch\w*|dinner|breakfasts?|supper|afternoon\ tea|coffee|cuppa|cupán|tea\ (?:dance|party|and|&)|teas|caf[eé]s?|(?:card|25|45|twenty.?five|forty.?five|whist|poker)\s?(?:drives?|games?|nights?|cards|classic)|
    progressive\ \d\d|(?<!mass\ )(?<!bouquet\ )(?<!christmas\ )(?<!greeting\ )(?<!memorial\ )cards(?!\ (?:are|available|can|for|from))|whist|poker|bridge|chess|bowls|bowling|badminton|pickleball|table\ tennis|basketball|yoga|pilates|chairobics|zumba|kettlebells?|aerobics|aer[oó]b\w+|exercises?|excercises?|fitness|keep\ fit|bootcamp|
    walk(?:s|ers)?(?!\W+in\b)|walking\ (?:group|club|tours?|football|day)|(?:fun|charity|day|tractor|truck|vintage|memorial|santa|park|night|5k|10k|car|bike|road|annual)\ run|run\ (?:in\ (?:aid|memory)|for)|5k\w*|10k\w*|parkrun|swims?|dip|cycle|golf|tournament|presentations?|awards?|fun\ day|sports\ day|
    young\ adults|solstice|ann?ointing\ (?:of|service|mass)|aisteoirí|gníomhaíocht\w*|inspiration\ evening|gospel\ (?:night|evening|choir|concert)|(?:christmas|school)\ nativity|markets|fairs?|fayres?|market(?!\ (?:drayton|street|square|place|house|hill))|bazaar|auction|(?<!for\ )(?<!on\ )sale|christmas\ experience|jumble|car\ boot|exhibitions?|launch|open\ (?:days?|nights?|evenings?|mornings?)|information\ (?:evening|night|session|meeting|day)|parents.{0,3}\ information|
    class(?:es)?|(?<!golf\ )courses?|c[uú]rsa[ií]?|rang(?:anna)?|workshops?|ceardlann|(?<!tv\ )programmes?|training|talks?|caint|lectures?|seminars?|conference|webinar|discussion|demonstration|lessons|tuition|academy|camps?|
    meetings?|meets?|cruinniú|a\.?g\.?m\b\.?|clinics?|blood\ (?:donation|donor|doning)|give\ blood|sheds?|toddlers?|playgroup|stay\ and\ play|youth|clubs?|active\ (?:retire\w*|age\w*)|retirement\ group|senior\ citizens?|
    choir|crochet|knit\w*|crafts?|art|writers?|book\ club|photography|camino|pilgrimages?|oilithreacht|turas|tours?|trips?|outing|retreats?|novenas?|n[oó]na|adoration|exposition|adhradh|holy\ hour|rosary|paidrín|
    devotions|devotion(?!\ to\b)|saturday\ devotion|chaplet|benediction|prayer\ (?:groups?|meetings?|services?|evenings?|vigil|time)|night\ prayer|evening\ prayer|meditation|lectio|taiz[eé]|healing|alpha|bible|scripture|cursillo|ultreya|cenacle|
    blessings?|beannú|remembrance\ (?:service|mass|ceremony|night|evening|tree|walk|event|sunday)|(?:service|night|evening|tree|afternoon)\ of\ remembrance|(?<!communion\ )services?(?!\ of\ (?:the\ )?word)|vigil\ (?:of\ prayer|celebration|for\ peace)|confirmations?|first\ (?:holy\ )?communions?|c[ée]ad\ chomaoineach|graveyards?|cemetery\ (?:sunday|mass|devotions|blessing)|patron|pattern|
    pre-?\s?marriage|marriage\ encounter|cribs?|carols?|tree\ of\ (?:light|hope|remembrance)|santa\w*|light(?:s|ing)\ up|relics?|mission|catechesis|film|movie|screening|drop[- ]in|raffle|sessions?|seisiún|trad|rambling\ house|
    table\ (?:quiz|top)|mart|show|circus|flag\ day|fundraiser|fundraising|tractor|truck|vintage|rally|swap|sing\w*|music|ceol|ladies.{0,2}\ night|women.{0,3}\ night|night\ out|variety|scór|drumming|line\ up|legion\ of\ mary|
    (?:enrichment|encounter|marriage|healing|prayer|activity)\ weekend|(?:afternoon|evening|morning|night|day)\ of\ (?!the\b)\w+|(?:monastic|living|wellness|wellbeing|appreciation|sensory|taster|heritage|culture|discovery|experience|craic)\ (?:experience\ )?(?:day|evening|night|morning|weekend)|
    move\ to\ the|tutoring|sunday\ school|depart(?:s|ing|ure)?(?=.{0,30}\d)|(?:cllr|councillor|senator)\b(?=.{0,60}\b(?:office|available|clinic|surgery))|clean[- ]?up|cleaning\ (?:day|night|evening)|(?:church|chapel|cathedral|graveyard)\ cleaning|o[íi]che\ ch?eoil|blood\ drive|showcase|recycling\ day|consultation|(?:live|animal|school|children.?s)\ nativity|nativity\ (?:play|display|pageant|show|concert|scene)|pole\ walking|wreath\ making|tree\ lighting|
    kickers|darts|triduum|pilgrim\ statue|recollection|commemoration|patr[uú]n|evening\ with|enrichment|memory\ bulbs|toy\ appeal\ night|regatta|races|derby|match|league|open\ mic|storytelling|sc[ée]ala[ií]ocht|farming\ for|get-?togethers?|divine\ mercy|stations\ of\ the\ cross|astro|gymnastics|ballet|hip\ hop|tai\ chi|karate|judo|taekwon\w*|boxing|martial\ arts|slimming\ world|unislim|weight\ watchers|jiving|mindfulness|swimming|players|comed(?:y|ies)|card\ playing|hospitality\ morning|principal.?s\ address|over.?\ ?(?:50|55|60|65).?s|activity\ hub|community\ celebration|comhr[áa]|residential\ weekend|pilgrim\ route|
    (?:one|1)\ hour\ with|medjugorje|special\ mass|mass\ of\ thanksgiving|midnight\ mass|(?:liturgy\ of\ the\ word\ for\ children|children.?s\ liturgy)|toast\ to\ the|tea\ (?:and|&)|refreshments|memories)\b""", re.I | re.X)

# Office and bulletin business, feast-day lore, prayers and reflections: never a card, whatever day they name.
_ADMIN = re.compile(r"""\b(?:the\ requirements\ are|graveyard\ registration|mass\ intentions?|we\ wish\b|by\ appointment|christmas\ opening|opening\ over|(?:has|have)\ a\ notice|wish(?:es|ing)?\ (?:to\ be\ included|all\ (?:our|their|of)|you|everyone)|appreciates?\ your|generosity|delivers\ meals|(?:communion|eucharistic)\ service\b|
    liturgy\ of\ the\ word\ with|service\ of\ (?:the\ )?word|(?:centre|caf[eé]|hall|dock|club)\ (?:is\ now\ |is\ |will\ be\ |now\ )?(?:closed|re-?opens?|will\ re-?open)|(?:confessions?|(?:weekday\ |daily\ |morning\ )?mass(?:es)?|normal\ hours)\ (?:will\ )?resumes?|celebrant:|on\ sale|copies\ of|sponsorship|part\ payments?|(?:looking|call)\ for\ volunteers|volunteers?\ (?:needed|required|wanted)|would\ you\ like\ someone|mass\ (?:cards?|bouquets?)|
    (?:no|next|the|this|our|parish|weekly)\ (?:parish\ |weekly\ |sunday\ )?(?:bulletin|newsletter)s?\b|(?:bulletin|newsletter)\ (?:deadline|notices?|will)|items?\ (?:for|to\ be\ included)|deadline\ (?:for|-)|
    (?:parish|pastoral|friary|credit\ union|park)?\s?(?:offices?|shops?|repository|library)\b.{0,60}\b(?:close[sd]?|open(?:s|ing)?|re-?opens?|hours|closure)|opening\ (?:hours|times)|office\ hours|oifig\ an\ phar[oó]iste|
    accepting\ applications|applications?\ (?:for|are|is|process)|admissions?\ (?:policy|process|notice)|enrol(?:l?ment|ling)|vacanc(?:y|ies)|sick\ calls|housebound\ visit|visits?\ (?:to|for)\ (?:the\ )?(?:sick|housebound)|priest\ on\ (?:duty|call)|
    envelopes?|weekly\ offering|christmas\ dues|contributions?|sponsorship|direct\ debit|iban|meals\ on\ wheels|christmas\ trees?\ (?:collection|recycl\w*)|crib\ appeal|food\ ?bank|garda\ (?:station|clinic)|
    child\ protection|safeguarding\ (?:contact|officer|rep)|parish\ (?:team|clergy)\s*[:-]|ministers?\ (?:of|rota)|(?:readers?|eucharistic\ ministers?|collectors?|altar\ servers?)\ (?:rota|for)|web\ ?cam)\b""", re.I | re.X)
_LORE = re.compile(r"""\b(?:wor?l?d\ day\ (?:of|for)\ (?:prayer\ for\ )?peace|thoughts?\ for\ the|pope.{0,12}\ (?:monthly\ |prayer\ )?intentions?|(?:monthly|prayer)\ intention|(?:first|second|third|\d+(?:st|nd|rd|th))\ day\ (?:in|of|within)\ the\ octave|octave\ of\ christmas|
    holy\ innocents|feast\ days?\ (?:this|for|during|week|of)|feasts?\ (?:during|this|of\ the\ week)|saints?\ of\ the\ (?:day|week)|(?:first|second)\ reading|readings\ (?:for|of)|responsorial|gospel\ (?:reading|reflection)|thought\ for|reflection\ for|message\ (?:for|from)|christmas\ message|
    invocation|litany|a\ prayer\ (?:for|to)|prayer\ for\ (?:our|the|peace|families)|did\ you\ know|holy\ day\ of\ obligation|sunday\ (?:after|of|in)\ (?:christmas|advent|ordinary)|baptism\ of\ (?:the|our)\ lord)\b""", re.I | re.X)
_FEAST = re.compile(r"^\W*(?:(?:\w+day|the|vigil(?: of)?|\d{1,2}(?:st|nd|rd|th)?|\w+)[\s,:–-]+){0,5}(?:feast|solemnity|epiphany|holy family|mary,? (?:the )?(?:holy )?mother|new year.?s (?:day|eve)\W*$|st\.? \w+\W*$)\b", re.I)
_HELP = re.compile(r"""\b(?:bereave\w*\ (?:support|drop)|grief|anam\ cara|seniorline|senior\ line|rape\ crisis|domestic\ (?:abuse|violence)|counselling|listening\ service|nar-?anon|(?:cocaine|narcotics|gamblers|overeaters|alcoholics)\ anonymous|\bC\.?A\.?\ meet|(?:new\ )?recovery\ (?:ireland|group|meeting)|grow\ (?:meetings?|mental|in\ your|is\ a)|self[-\ ]?help|
    peer\ support|support\ (?:group|service|line)|helpline|freephone|samaritans|pieta|stop\ (?:gambling|drinking)|addiction\ (?:support|service|counsel\w*)|family\ support\ drop|suicide|grieving|bethany\ (?:session|group|support)|rainbows\ (?:group|programme)|(?-i:\bNA:)|mindspace|mental\ health\ (?:service|support)|recovery\s?ireland(?:\.org)?|AA\ meet\w*)\b""", re.I | re.X)
_DRAW = re.compile(r"\b(?:next week £|no £|flyover|50/50|split the|lotto|jackpot|split the pot|(?:parish|weekly|monthly|next|first|december|january|silver circle)\W+(?:\w+\W+){0,2}draw|draw (?:will )?(?:takes?|take) place|numbers? drawn|winning numbers|lucky dip|play on-?line|bonus ball|winners?\b.{0,20}€|lines? for)\b", re.I)
_GROUPS = re.compile(r"\b(?:s\.?v\.?d?\.?p\.?|vincent de paul|pastoral (?:council|area council)|finance (?:committee|council)|parish finance|liturgy (?:group|committee)|baptism team|choir practice|rehearsals?|parish assembly committee)\b", re.I)

# The shorthands used beside the names a Mass is offered for.
NAMES = re.compile(r"""\(\s?(?:\d{0,2}(?:st|nd|rd|th)?\s?)?(?:a(?:nn?|nniv\w*|nv)?|r|rip|remb?|rec\.?\ dec\.?|mm|m\.m\.|b(?:irth)?day\ rem\w*|christmas\ int)\.?\)|\b(?:anniv|annv?|1st\ ann|r\.\s?i\.\s?p|rip|dec.?d|decd|dfm|remb)\b\.?|\bm\.m\.|\bdec(?:eased)?\.?\ (?:members|mems?|family|relatives|parents)|
    \ba/v\b|\+\ ?(?=[a-z]{3,}\ [a-z])|altar\ list|list\ of\ the\ dead|[-–]\ ?(?:birthday\ )?remembrance\W*$|(?<!for\ the\ )\bholy\ souls\b(?!.{0,40}(?:novena|rosary|service))|people\ of\ the\ parish|pro\ populo|(?:private|special|donor.?s)\ intentions?|month.?s\ (?:mind|memory)|,\s?\d{1,2}(?:st|nd|rd|th)\ anniversary\b(?!\ (?:of|concert|celebration))|birthday\ remembrance|birth(?:day)?\ remem\w*|anniversary\ mass|(?:rosary|mass(?:es)?)\ for\ .{0,12}\banniversar|\banniversaries\b|rec(?:ently)?\.?\ dec(?:eased|d)?\b|remembering\ (?:her|his|their)|
    \bdec\.\ ?$|&\ (?:dec\.|family|families)|requiem\ mass|passed\ away|please\ pray\ for\ (?:all\ )?(?:those\ who|[A-Z]{3,}|[A-Z][a-z]+\ [A-Z])|funeral\ (?:arrangements|mass|details)""", re.I | re.X)
_MASS_ROW = re.compile(r"^\W*(?:(?:vigil|" + notices_.WDX + r")\W+)?(?:\d{1,2}(?:st|nd|rd|th)?\W+)?(?:" + notices_.MON + r"\W+)?(?:20\d\d\W+)?(?:" + notices_.R_TIME.pattern + r")\W*(?:mass\b|$)", re.I)
_PRAYERFUL = re.compile(r"\b(?:god|lord|jesus|christ|holy spirit|amen|faith|grace|heaven|prayer|pray|bless\w*|gospel|scripture|soul|mercy|saviou?r|bethlehem|incarnation|disciples?)\b", re.I)
_GO = re.compile(r"\b(?:join us|all (?:are )?welcome|everyone (?:is )?welcome|will (?:be held|take place|start|begin|commence|run|resume|host|hold)|takes? place|(?:is|are) hosting|tickets?|admission|register|registration|booking|book\b|refreshments|doors|contact|come along|resum\w+|starting|begins?|starts?|fáilte|every|each|weekly|phone|call|tel)\b", re.I)


_MASS_TIMES = re.compile(r"\b(?:mass(?:es)?,? (?:confessions? )?(?:& |and )?(?:\w+ )?times?|times of mass(?:es)?|mass schedule|(?:weekday|weekend|morning|evening|sunday) mass(?:es)?(?! (?:followed|with))|(?<!novena of )(?<!triduum of )masses (?:for|this|during))\b", re.I)


_MASS_FOR = re.compile(r"\b([Mm]ass(?:es)?)\s*[:~–-]\s*((?:[A-ZÁÉÍÓÚ][\w’'.-]*(?:,?\s+(?:&|and|agus|nee|of)?\s*|$)){2,})")


_HOUR_NAME = re.compile(r"(\d\s?[.]?\s?[ap]\.?m\b\.?)\s+([A-ZÁÉÍÓÚ][a-záéíóú’']+[A-Za-záéíóú]*(?: (?:and|&) [A-ZÁÉÍÓÚ][a-záéíóú’']+)? [A-ZÁÉÍÓÚ][a-záéíóú’']+[A-Za-záéíóú]*)(?:,(?:\s[A-ZÁÉÍÓÚ][\w’']+)+|(?=\s*(?:&|$)))")


def _without_mass_names(line: str, masses: bool = False) -> str:
    """"7.00pm: Mass: Mary Boyle, Main Street" without whom the Mass is for."""
    if masses or re.search(r"\bmass\b", line, re.I):  # "Mass Ovens: 11am Ann Ward, Main Street"
        line = _HOUR_NAME.sub(lambda m: m[1] if _whose(m[2]) else m[0], line)
    return _MASS_FOR.sub(lambda m: m[0] if _act(m[2]) or notices_._PLACE.search(m[2]) or notices_.DATED(m[2]) else f"{m[1]} ", line)


# "7.30pm-Ann Ward.", "10pm: E. Ward": an hour and whom that Mass is for
_AT_NAME = re.compile(r"\d\s*(?:[ap]\.?\s?m\b\.?|noon)\s*[-–:]\s*((?:[A-ZÁÉÍÓÚ]\.\s?|[A-ZÁÉÍÓÚ][a-záéíóú’']+\s(?:(?:&|and)\s)?)(?:[A-ZÁÉÍÓÚ][\w’']+)(?:\s[A-ZÁÉÍÓÚ][\w’']+)?)(?=\s*(?:[.,&;]|$|\d|(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)))")


def _whose(name: str) -> bool:
    name = re.sub(rf"\s(?:{notices_.WDX})\.?$", "", name, flags=re.I)
    return notices_.only_names(name) and not (re.search(r"\bmass\b", name, re.I) or notices_.R_WD.search(name) or _act(name) or notices_._PLACE.search(name) or notices_.PRAYER.search(name))


_SCHOOL = re.compile(r"\b(?:college|academy|grammar|grammer|c\.?b\.?s|gaa|gaelscoil|playschool|cr[eè]che)\b", re.I)


def names_row(line: str) -> bool:
    """"6pm John & Mary Boyle", "Sat 2nd 6pm Vigil Pat Duffy, Ann Boylan": a Mass and whom it is for."""
    if ACTIVITY.search(_CAROL.sub(" ", line)) or notices_._PLACE.search(line) or _SCHOOL.search(line) or not (notices_.R_TIME.search(line) or notices_.DAY.match(line)):
        return False
    line = re.sub(r"\([^)]*\)|\b\w+ week (?:in|of) (?:advent|lent|easter|ordinary time)\b|\b(?:her|his|their|father|mother|parents|husband|wife|sons?|daughters?|brothers?|sisters?|grandparents|grand(?:son|daughter|children)|baby|infant|uncle|aunt|late)\b", " ", line, flags=re.I)
    rest = re.sub(r"\b(?:\d+(?:st|nd|rd|th)?|vigil|mass|20\d\d|[ap]\.?m|at|on|the|month.s memory)\b", " ", notices_.R_TIME.sub(" ", notices_.R_DM.sub(" ", notices_.R_WD.sub(" ", line))), flags=re.I)
    words = re.findall(r"[^\W\d_][\w’']+", rest)
    return 2 <= len(words) <= 30 and notices_.only_names(rest) and bool(re.search(r"[&,.;]", rest.strip(" .")) or len(words) <= 5)


_CHURCH = re.compile(r"\b(?:our lady of (?:the )?(?:holy |most holy )?rosary|(?:most )?holy rosary|church of the (?:holy )?rosary|(?:church of the )?nativity of (?:our|the) (?:blessed )?(?:lady|lord|virgin|virgin mary|b\.?v\.?m\.?))\b(?!\W+(?:is|will|every|each|at \d|on|before|after|recited))", re.I)


_CAROL = re.compile(r"(?<=& )Carol\b|(?<=and )Carol\b(?= [A-Z])(?! S)|\bCarol(?= (?:&|and|O[’']|Mc|Mac)\s?[A-Z])")  # a woman's name


def _act(text: str):
    """Does it name something to go to? A church called Holy Rosary is not a rosary."""
    return ACTIVITY.search(_CAROL.sub(" ", _CHURCH.sub(" ", text)))


def acts(text: str) -> list[str]:
    """Everything to go to that it names: "Friday Rosary and Adoration" is two."""
    return [m[0] for m in ACTIVITY.finditer(_CAROL.sub(" ", _CHURCH.sub(" ", text)))]


def _firm(text: str) -> bool:
    return bool(notices_.R_DM.search(text) or notices_.R_WD.search(text) or notices_.R_TIME.search(text))


_OPENS_WITH_DAY = re.compile(rf"\W*(?:(?:every|each|on|this|next|starting|starts|from|resum\w+|returns?|date|when|time)\W+){{0,2}}(?:the\s+)?(?:{notices_.WDX}s?\b|\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{notices_.MON}\b|{notices_.R_TIME.pattern})", re.I)
_GOES_ON_BELOW = re.compile(r"(?:\b(?:the|and|on|at|in|of|for|with|to|from|a|an|our|your|their|is|are|will|be|by|invites?|presents?)|[,&–-])\s*$", re.I)


def joined(found: list[dict]) -> list[dict]:
    """A heading in one box of print and its day in the box under it, put together: "Over 55's" / "Every Wednesday 11.30am"."""
    if not found or not found[0].get("rows"):
        return found
    boxes = [dict(n, lines=list(n["lines"]), at=(min(r["x0"] for r in n["rows"]), min(r["y0"] for r in n["rows"]), max(r["x1"] for r in n["rows"]), max(r["y1"] for r in n["rows"])),
                  size=max(r["size"] for r in n["rows"])) for n in found]

    def under(a: dict) -> dict | None:
        """The box straight under it, if near and in the same column or centred on the same line."""
        x0, y0, x1, y1 = a["at"]
        near = [b for b in boxes if b is not a and b["page"] == a["page"] and -4 <= b["at"][1] - y1 < 2.2 * max(a["size"], b["size"])
                and (min(x1, b["at"][2]) - max(x0, b["at"][0]) > 0.5 * min(x1 - x0, b["at"][2] - b["at"][0]) or abs((x0 + x1) - (b["at"][0] + b["at"][2])) < 40)]
        return min(near, key=lambda b: b["at"][1], default=None)
    for a in list(boxes):
        if a not in boxes:
            continue
        for _ in range(3):
            b, text = under(a), " ".join(a["lines"])
            if b is None or len(text) > 700:
                break
            below = " ".join(b["lines"])
            if len(text.split()) == 1 and len(text) > 5 and text.isalpha() and text[0].isupper() and len(b["lines"]) == 1 and b["at"][1] - a["at"][3] < 0.8 * a["size"] and _act(f"{text} {below}") and not _firm(below):
                a["lines"] = [f"{text} {below}"]; a["at"] = (min(a["at"][0], b["at"][0]), a["at"][1], max(a["at"][2], b["at"][2]), b["at"][3]); boxes.remove(b)
                continue  # "Eucharistic" / "Adoration", each word in a box of its own
            head = not _firm(text) and len(text.split()) <= 30 and not re.search(r"[.!?]\W*$", text) and (_act(text) or _GOES_ON_BELOW.search(text)) and not NAMES.search(text)
            if not (head and (_OPENS_WITH_DAY.match(below) or len(b["lines"]) > 1 and len(b["lines"][0].split()) < 4 and not _act(b["lines"][0]) and _OPENS_WITH_DAY.match(b["lines"][1]) or _GOES_ON_BELOW.search(text) or not _firm(below) and len(below.split()) <= 12 and not _act(below))) or NAMES.search(below) or _MASS_TIMES.search(below[:70]) or names_row(b["lines"][0]):
                break
            a["lines"] += b["lines"]
            a["at"] = (min(a["at"][0], b["at"][0]), a["at"][1], max(a["at"][2], b["at"][2]), b["at"][3])
            boxes.remove(b)
        b = under(a)
        last = a["lines"][-1]
        if b and len(a["lines"]) > 1 and _firm(" ".join(a["lines"][:-1])) and not _firm(last) and 8 < len(last) < 70 and last[:1].isupper() and not re.search(r"[.!?,]$", last) \
                and notices_.DAY.match(b["lines"][0]) and not _act(b["lines"][0]) and (_SCHOOL.search(last) or notices_._PLACE.search(last) or not notices_.only_names(last)) and not _CONTACT.search(last):
            b["lines"].insert(0, last); a["lines"].pop()  # "St Dominic's School" at the foot of one box, its open day in the next
    return boxes


_CONTACT = re.compile(r"\b(?:contact|phone|tel|email|admission|tickets?|refreshments|welcome|info\w*)\b", re.I)
_MASTHEAD = re.compile(r"\W*(?!no\b)(?:[\w’'.&-]+\s+){0,6}(?:newsletter|bulletin)\b(?:\W*\d{1,2}(?:st|nd|rd|th)?\W+\w+\W+20\d\d)?\W*", re.I)


def apart(lines: list[str]) -> list[list[str]]:
    """The notice cut at a printed line ("-------"), without the newsletter's own name on top."""
    lines = [re.sub(r"^\W*FOR TODAY\s+(?=[A-Z])", "", lines[0]), *lines[1:]]
    if len(lines) > 1 and _MASTHEAD.fullmatch(lines[0]):
        lines = lines[1:]
        while len(lines) > 1 and not re.search(r"[^\W\d_]{3,}", notices_.R_DM.sub(" ", re.sub(r"christmas day", " ", lines[0], flags=re.I))):
            lines = lines[1:]  # its date
    out: list[list[str]] = [[]]
    for l in lines:
        first, *more = re.split(r"[-_=~*—–]{8,}", l)
        out[-1] += [first] if first.strip() else []
        out += [[x] if x.strip() else [] for x in more]
    return [x for x in out if x]


def without_names(lines: list[str]) -> list[str]:
    """The notice without the lines and sentences that carry Mass names."""
    masses = bool(re.search(r"\bmass(?:es)?\b", " ".join(lines), re.I)); lines = [_without_mass_names(l, masses) for l in lines]
    while len(lines) > 1 and re.search(r"[,&]", lines[0]) and notices_.only_names(lines[0]) and not (_act(lines[0]) or notices_._PLACE.search(lines[0]) or notices_.DATED(lines[0]) or re.search(r"[A-ZÁÉÍÓÚ]{4,}|\d|:", lines[0])):
        lines = lines[1:]  # the end of a Mass list printed above
    parts = notices_.sentences(" ".join(lines))
    listing = sum(map(names_row, lines)) > 1 or sum(map(names_row, parts)) > 1 or re.search(r"\b(?:mass(?:es)?|vigil|intentions?|anniversar\w+|month.s (?:mind|memory))\b", " ".join(lines), re.I) or NAMES.search(" ".join(lines)) or any("&" in x and notices_.DAY.match(x) and names_row(x) for x in [*lines, *parts])
    if listing and any(map(names_row, lines)):
        lines = [l for l in lines if not names_row(l)]
    if listing and any(map(names_row, notices_.sentences(" ".join(lines)))):
        lines = [x for x in notices_.sentences(" ".join(lines)) if not names_row(x) and not (len(x.split()) > 1 and notices_.only_names(x) and not _act(x) and not notices_._PLACE.search(x) and not notices_.DATED(x))]
    if lines and (m := _act(lines[0])) and len(before := lines[0][:m.start()]) > 20 and notices_.only_names(before) and re.search(r"[,&]", before) and not notices_._PLACE.search(before) and not re.search(r"[A-ZÁÉÍÓÚ]{4,}|\d|:|\b(?:Fr|Sr|St|Holy|Well|Our|Saint|Blessed|Sacred|Every)\b|[’']s\b", before):
        lines = [lines[0][m.start():], *lines[1:]]  # "Mary Boyle, John Boyle Adoration of the Blessed Sacrament"
    if len(lines) > 1 and (m := _act(whole := " ".join(lines))) and 20 < m.start() < 260 and notices_.only_names(before := whole[:m.start()]) and len(re.findall(r"[A-ZÁÉÍÓÚ][a-záéíóú’']+[A-Za-záéíóú]* [A-ZÁÉÍÓÚ]", before)) > 2 and re.search(r"[,&]", before) and not notices_._PLACE.search(before) and not re.search(r"[A-ZÁÉÍÓÚ]{4,}|\d|:|\b(?:Fr|Sr|St|Holy|Well|Our|Saint|Blessed|Sacred|Every)\b|[’']s\b", before):
        lines = [whole[m.start():]]  # the same, over several lines
    parts = notices_.sentences(" ".join(lines))
    if len(parts) > 1 and any(map(_HELP.search, parts)):  # a support group printed in the same box as something else
        left = [x for x in parts if not _HELP.search(x)]
        if all(notices_.DAY.search(x) for x in parts if _HELP.search(x)) and _act(day_sentences(left)) and any(notices_.STRONG.search(x) and notices_.DAY.search(x) for x in left):
            lines = left
    if not NAMES.search(" ".join(lines)):
        return lines
    kept = [l for l in lines if not NAMES.search(l)]
    if len(kept) == len(lines) or not kept or len(lines) == 1:
        kept = [s for s in notices_.sentences(" ".join(lines)) if not NAMES.search(s) and not ("&" in s and notices_.only_names(s) and not _act(s))]
    return kept if _act(" ".join(kept)) else []


def without_time(title: str) -> str:
    """"9.10am Rosary" without the time, which is shown on the line below."""
    rest = re.sub(r"^\W*(?:(?:\d{1,2}(?:[.:]\d\d)?(?:\s*[ap]\.?m\b)?|[ap]m\b)[\s.,:–—-]*)+(?=(?!Weeks?|Days?|Nights?|Hours?|Part|Mile|Months?|Years?|Session)[A-Z])", "", title)
    return rest if re.search(r"[^\W\d_]{4,}", rest) and not re.match(r"\W*\d+ (?!am|pm)[A-Z]", title) else title


def reflection(text: str) -> bool:
    """A sermon, a prayer or the life of a saint: many holy words, nothing to go to."""
    words = len(text.split())
    return words > 45 and len(_PRAYERFUL.findall(text)) >= max(3, words // 40) and not _GO.search(text)


def dated_early(text: str) -> bool:
    return bool(notices_.R_DM.search(text[:140]) or notices_.R_WD.search(text[:140]))


# "Venue:", "Time:" and the like go on with the notice; any other "Label:" starts another one.
_MORE = r"(?:venue|when|where|time|times|date|dates|day|days|cost|price|contact|tel|phone|email|e-mail|web|website|admission|tickets?|booking|bookings|doors|music|details|info|information|note|please note|eircode|entry|starting|speaker|theme|title|topic|registration|facebook)"
_LABEL = re.compile(rf"(?<![\w,’'-])(?!(?i:{_MORE}|(?:{notices_.WDX}|{notices_.MON})\b[^:]*)\s*:)(?:(?:St|Fr|Sr)\.\s)?[A-ZÁÉÍÓÚ][\w’'&-]*(?:\s+(?:of|the|and|&|for|in|to|St\.|Fr\.|[A-ZÁÉÍÓÚ(][\w’')&-]*)){{0,7}}\s?:\s")
_EVERY_DAY = re.compile(r"(?<!meal )(?<!meals )(?<!food )\b(?:daily|(?:every|each) (?:day|morning|afternoon|evening|night))\b(?! (?:for \d|life|lives))", re.I)
_OTHER = re.compile(r"\b(?:mass(?:es)?|office|newsletter items?|mass bookings?|rota|lotto|collectors?|readers?|ministers?|baptisms?|confessions?|repairs|closed?|closes|re-?opens?|applications?|funeral)\b", re.I)
_SHUT = re.compile(r"\b(?:closed?|closes|closing (?!with|prayer|rosary|benediction|mass|hymn|date)|re-?open\w*|opening (?:hours|times))\b", re.I)
_ON_AGAIN = re.compile(r"\b(?:resum\w+|re-?commenc\w+|returns?|back|starts?|class\w*|bingo|adoration (?:from|at|on|will|every|each|in)|coffee morning|danc\w+|quiz|concert|party|open (?:day|night|evening|morning))\b", re.I)


_DAY_LABEL = re.compile(rf"(?<=[\w.)!?])\s+(?=(?i:{notices_.WDX}),?\s+(?:the\s+)?\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?(?i:{notices_.MON})(?:,?\s+20\d\d)?\s*(?::|\s[–-]\s)\s*[A-Z])|(?<=[\w.)!?;])\s+(?=(?i:{notices_.WDX})\s+\d{{1,2}}(?:st|nd|rd|th):\s)")  # "Tuesday 20th October: Open Evening"
_ENDED = re.compile(r"(?:\d{6,}|\S+@\S+|\S+\.(?:com|ie|org)\S*|[!?;]|(?<!\bSt)(?<!\bFr)(?<!\bSr)(?<!\bDr)(?<!\bCo)(?<!\bMr)(?<!\bMrs)(?<!\bRev)(?<!\bNo)(?<!\bTel)\.)[\s)”\"’]*$")


_GOES_WITH = re.compile(r"\b(?:no|overnight|weekly|monthly|daily|all[- ]day|eucharistic|perpetual)\s+$", re.I)  # "no overnight Adoration:" is one label


def _labels(text: str) -> list[str]:
    """"Novena: Wednesday 7pm Divine Mercy: Friday 3pm": cut where another "Label:" starts."""
    text = re.sub(r"(?<=[a-z]) (?=[A-ZÁÉÍÓÚ]{5,}(?: [A-ZÁÉÍÓÚ]{2,}){0,4}: )", " \n", text)
    if "\n" in text:
        return [x for part in text.split("\n") for x in _labels(part.strip()) if x]
    cuts = [0, *(m.start() for m in _LABEL.finditer(text) if m.start() and not text[:m.start()].rstrip().endswith((",", ":", "-", "–", "&", "(")) and not _GOES_WITH.search(text[:m.start()])), len(text)]
    return [text[x:y].strip() for x, y in zip(cuts, cuts[1:])]


_CAPS_RUN = re.compile(r"(?<=[a-z\d.)!?])\s+(?=[A-ZÁÉÍÓÚ][A-ZÁÉÍÓÚ’'.-]+\s+(?:[A-ZÁÉÍÓÚ][A-ZÁÉÍÓÚ’'.-]*,?\s+){2,})")  # "... Monday 4th January ST PIUS X COLLEGE, MAGHERAFELT: Open Day"
_ROW = re.compile(rf"(?<!\band)(?<!&)(?<!\bto)(?<!\bon)(?<!,)(?<![–-])(?<!\bfrom)(?<!\buntil)(?<!\btill)(?<!\bnext)(?<!\bthis)(?<!\bthe)(?<!\bor)\s+(?=(?i:{notices_.WDX})\.?\s+\d{{1,2}}(?:(?:st|nd|rd|th)\b|\s+[–-]\s|\s+(?:{notices_.MON})\b(?:,?\s+20\d\d)?\s*(?:,|at\b|[–-])))")


def _rows(text: str) -> list[str]:
    """"Wed 16th 10.30-12 Adoration Thurs 17th 10am ...": one line for each day, when it opens with a day."""
    parts = _ROW.split(text)
    return parts if len(parts) > 2 or len(parts) == 2 and re.match(rf"\W*(?:{notices_.WDX})\.?\s+\d", text, re.I) else [text]


def _whole(parts: list[str]) -> list[str]:
    """"Mon." / "14th Dec. 8pm": a day cut at its own full stop, put together again."""
    out: list[str] = []
    for p in parts:
        if out and re.search(rf"\b(?:{notices_.WDX}|{notices_.MON})\.$", out[-1], re.I) and re.match(r"\d", p):
            out[-1] += " " + p
        elif out and notices_.R_TIME.search(out[-1][-9:]) and (m := re.match(r"(?:daily|each day|every day)\b[\s.]*", p, re.I)):  # "from 11a.m. to 7p.m." / "Daily"
            out[-1] += " " + m[0].strip()
            out += [p[m.end():]] if p[m.end():].strip() else []
        else:
            out.append(p)
    return out


def units(lines: list[str]) -> list[str]:
    """The notice cut at its sentences, at each new "Label:", after a line that ends with a phone number and before a line with the next day."""
    lines = [x for l in lines if (x := re.sub(r"(?<=[\w.]) (?:st|nd|rd|th)(?= |$)", "", l)).strip()]  # small letters that fell off their number
    pieces: list[str] = []
    before = ""
    for l in lines:
        if pieces and not (_ENDED.search(pieces[-1]) and re.match(r"\W*[A-ZÁÉÍÓÚ]", l) or notices_.R_TIME.search(pieces[-1][-9:]) and re.match(r"\W*[A-ZÁÉÍÓÚ]", l) and notices_.R_WD.search(l) or notices_.DAY.match(l.lstrip(" *•")) and re.search(r"\d", l) and (notices_.R_TIME.search(pieces[-1][-40:]) or notices_.R_TIME.search(before) and notices_.R_TIME.search(l)) and not re.search(r"\b(?:on|and|to|from|&|every|each|until)$|[,–-]$", pieces[-1], re.I)):
            pieces[-1] += " " + l
        else:
            pieces.append(l)
        before = l
    pieces = [x for piece in pieces for x in re.split(r"[-_=~*—]{6,}", piece)]
    pieces = [x for piece in pieces for x in re.split(r"(?<=\d{6})\s+(?=[A-ZÁÉÍÓÚ][\w’']+\s+(?:of\s+(?:the\s+)?)?[A-ZÁÉÍÓÚ])", piece)]
    return [x for piece in pieces for p in _whole(notices_.sentences(piece)) for d in _DAY_LABEL.split(p) for u in _labels(d) for c in _CAPS_RUN.split(u) for x in _rows(c) if x.strip()]


def _dated(unit: str) -> bool:
    return bool(notices_.R_DM.search(unit) or notices_.R_WD.search(unit) or _EVERY_DAY.search(unit) or re.search(r"\b(?:new year.?s (?:eve|day)|tonight|tomorrow|\d{1,2}(?:st|nd|rd|th))\b", unit, re.I))


def _things(text: str) -> set[str]:
    return {'reme' if 'remembrance' in m[0].lower() else m[0].lower()[:4] for m in ACTIVITY.finditer(_CHURCH.sub(" ", text)) if not re.match(r"services?$", m[0], re.I) or text[m.end():].startswith(" of")} - {"club"}


def _other(unit: str) -> bool:
    """Is this sentence about Masses, the office or a rota?"""
    return bool(_OTHER.search(re.sub(r"\b(?:followed by|after|before|following)\W+(?:\S+\W+){0,4}?mass(?:es)?\b", " ", unit, flags=re.I)))


_GOES_ON = re.compile(r"\W*(?:it|this|these|they|the|starting|starts|beginning|begins|commencing|every|each|on|from|takes?|will|runs?|held|classes|we|join|come|all)\b", re.I)


def window(title: str, parts: list[str], later: bool = False) -> tuple[str, int, int]:
    """The heading's own sentence, and on to the first one with a day when that is about the same thing: (words, first, one after the last)."""
    start = re.sub(r"\W+", " ", title.strip("…"))[:22].strip().lower()
    plain = [re.sub(r"\W+", " ", p).lower() for p in parts]
    at = next((n for n, p in enumerate(plain) if start in p), None)
    if at is None:
        return " ".join(parts), 0, len(parts)
    own, end, about = parts[at], at + 1, _things(f"{title} {parts[at]}")
    header = lambda p: bool(notices_.DAY.match(p) and re.search(r"\d", p) and len(p) < 70 and not _things(p) and not _other(p))
    if at and not _dated(own) and header(parts[at - 1]):
        own = f"{parts[at - 1]} {own}"  # "Sunday 3rd January | 8pm" printed above it
    if header(own) and end < len(parts):
        own = f"{own} {parts[end]}"; end += 1  # the day, then what it is for
    above = any(map(header, parts[:at + 1]))  # the days stand above their things in this box
    if notices_.R_TIME.search(own) and not _dated(own) and end < len(parts) and notices_.DAY.match(parts[end]):
        return own, at, end  # "Gardening Club (11 am); Thursday 17th: ...": its day stood above it and is gone
    if at and not _dated(own) and not header(parts[at - 1]) and any(_dated(p) for p in parts[:at]):
        return own, at, end  # its day was printed before it
    while not _dated(own) and end < min(len(parts), at + 4):
        if notices_.R_TIME.search(own) and (notices_.DAY.match(parts[end]) or re.match(r"\W*(?:christmas|new year)", parts[end], re.I)):
            break
        there = _things(parts[end])
        if (label := _LABEL.match(parts[end])) and _act(label[0]) and not _things(label[0]) & about:
            break  # "Pre-Marriage Course: ... Reconciliation Service: First Saturday"
        if above and header(parts[end]) or later and _dated(parts[end]) and not _GOES_ON.match(parts[end]) and not (_TRIP.search(own) and notices_.R_DM.search(parts[end])) or there and about and not there & about or _other(parts[end]) and not there & about:
            break
        own = f"{own} {parts[end]}"; end += 1
    while end < len(parts) and not _dated(parts[end]) and notices_.R_TIME.search(parts[end]) and not notices_.R_TIME.search(own) and not _other(parts[end]) and not (_things(parts[end]) - about):
        own = f"{own} {parts[end]}"; end += 1  # its time, in the sentence after its day
    complete = bool(notices_.R_DM.search(parts[at]) or _EVERY_DAY.search(parts[at]))
    while end < len(parts) and _dated(own) and not (complete and (notices_.DAY.match(parts[at]) or not notices_.DAY.match(parts[end]) or not re.search(r"[^\W\d_]{4,}", notices_.R_TIME.sub(" ", notices_.R_DM.sub(" ", notices_.R_WD.sub(" ", parts[end])))))) and notices_.R_WD.search(parts[end]) and (notices_.DAY.match(parts[end].lstrip(" *•")) or notices_.R_TIME.search(parts[end]) and not (_things(parts[end]) and (notices_.R_DM.search(own) or notices_.R_DM.search(parts[end])))) and len(parts[end]) < 160 \
            and not (above and header(parts[end])) and not re.fullmatch(rf"\W*{notices_.DAY.pattern}\W*", parts[end], re.I) and not _other(parts[end]) and not _things(parts[end]) - about:
        own = f"{own} {parts[end]}"; end += 1  # "Tue 15th Carrick 10.30am / Thur 17th Meenaneary 10.30am"
    if m := re.search(r"\bwhich (?:will (?:be held|take place)|takes? place|is on)\b", own):
        own = own[:m.start()] if _dated(own[:m.start()]) else own  # "... in aid of the party, which will be held on the 22nd"
    return own, at, end


_PLACE_DAYS = re.compile(r"\b[A-ZÁÉÍÓÚ][a-záéíóú]+(?: [A-ZÁÉÍÓÚ][a-záéíóú]+)?:\s*\d{1,2}(?:st|nd|rd|th)\b")  # "Kildalkey: 13th, 20th January Ballivor: 14th, 21st January"
_EXTRAS = {"raff", "refr", "tea ", "teas", "musi", "sing", "show", "perf", "dram", "conc", "coff", "cupp"}  # what comes with an evening out
_PRAYERS = {"ador", "expo", "rosa", "divi", "nove", "chap", "bene", "holy", "devo"}
_WEEK = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_NONE_ON = re.compile(r"\bNO (?!OTHER|NEED|CHARGE|COST|FEE|BOOKING|ADMISSION|ENTRY)[A-Z]|\bthere (?:will be|is|are) (?:no|NO)\b(?! (?:need|charge|cost|fee|appointment|obligation|booking|entry|admission|age|experience|requirement))")
_SOME_WEEKS = re.compile(r"\b(?:first|second|third|fourth|last|1st|2nd|3rd|4th|alternate|except|this|next|today|tonight|tomorrow|until|till|other|fortnight\w*|month\w*)\b", re.I)
_SURE = ("date", "dates", "weekly", "monthly", "printed")


def _day(own: str, text: str, when: dict, day_of) -> dict | None:
    """The day in the heading's own words. None: it is over. {}: only the day an office or a café opens again."""
    own = re.sub(rf"\b(?:{notices_.WDX})\s*:\s*$", "", own, flags=re.I)  # the label of what comes next
    found = day_of(own)
    if found is None or "note" in found and notices_.R_DM.search(own) and re.search(r"\bfirst (?:friday|saturday)\b", own, re.I) and not re.search(r"\b(?:every|each|month\w*|resum\w+)\b", own, re.I) and day_of(re.sub(r"\bfirst (?:friday|saturday)\b", " ", own, flags=re.I)) is None:
        return None
    if (dm := notices_.R_DM.search(own)) and re.search(r"\b(?:until|till) (?:the )?(?:(?!except)[^.,;\d]){3,50}? on (?:\w+day )?(?:the )?$", own[:dm.start()], re.I):
        return {"note": "only a closing date is printed"}  # "pray together until the Feast of the Sacred Heart on 4th June"
    if re.search(r"\blast (?:day|date|opportunity|chance) (?:for|to)\b", own, re.I):
        return {"note": "only a closing date is printed"}
    if (first := notices_.DAY.search(own)) and notices_.R_TIME.search(own[:first.start()]) and re.match(r"\W*\d{1,2}(?:[.:]\d\d)?\s*[ap]\.?m\b\W*mass\b", own[first.end():], re.I) \
            or re.search(r"\bweekday mass", own, re.I) and found.keys() & {"weekly", "printed"}:
        return {"note": "see the notice for the days"}  # the day of the next Mass in the list
    if _NONE_ON.search(own):
        return {"note": "a change: read the notice", **({"at": found.get("date") or found.get("at") or found["dates"][0]} if found.keys() & {"date", "at", "dates"} else {})}
    if "note" in found and not notices_.R_DM.search(own) and len(named := {w.lower().rstrip("s")[:3] for w in notices_.R_WD.findall(own)}) == 1 and notices_.R_TIME.search(own) and not _SOME_WEEKS.search(own):
        day = next((d for d in _WEEK if d[:3] in named), "")  # "Our Thursday weekly walk: we meet at 10.15"
        if day: return {"weekly" if re.search(r"\b(?:every|each|weekly)\b|days\b", own, re.I) else "printed": [day]}
    if "note" not in found:
        days = found.get("weekly") or found.get("printed") or []
        times = {re.sub(r"\W", "", x.lower()) for x in notices_.R_TIME.findall(own)}
        if len(days) > 1 and len(times) > 2 or days and re.search(r"\bexcept\b", own, re.I):
            return {"note": "see the notice for the days"}
        return {} if _SHUT.search(own) and not _ON_AGAIN.search(own) else found
    if found["note"] == "no day worked out":
        if _EVERY_DAY.search(own) and notices_.R_TIME.search(own) and not re.search(r"\b(?:except|until|till|during|advent|octave|this week)\b", own, re.I) and not notices_.R_WD.search(own):
            return {"weekly": list(_WEEK)}
        if _dated(own) or _dated(text):
            return {"note": "see the notice for the days", **({"at": when["at"]} if "at" in when else {})}
    return found


_VAGUE = re.compile(r"\W*(?:the|this|these|there|we|our|why|join|after\w*|at|it|everyone|will|an?|suggestions|music|name|on|in|as|with|please|money|from|all)\b", re.I)
_AGAIN = re.compile(r"\b(?:resum\w+|re-?commenc\w+|re-?starts?|returns?|back|again)\b", re.I)
_WITH_MASS = re.compile(r"\b(?:after|before|during|following)\s+(?:\S+\s+){0,4}?mass(?:es)?\b", re.I)


def _untimed(unit: str, day: dict) -> bool:
    """"Port Road Campus Open Evening, 6pm": something to go to, at an hour, whose day stands elsewhere: shown without a day."""
    strong = next((m for m in notices_.STRONG.finditer(_CHURCH.sub(" ", unit)) if not _SOFT.match(m[0])), None)
    return bool(day.get("note") == "no day worked out" and strong and len(unit) < 260 and not re.search(r"(?:rosary|prayers?|adoration|novena|confessions?)\W+(?:before|after|following|\d+ min\w*)\W", unit, re.I) and (notices_.R_TIME.search(unit) or _WITH_MASS.search(unit)))


def split(title: str, lines: list[str], when: dict, day_of) -> list[tuple[str, str, dict, list[str]]]:
    """(heading, its own words, its day, its lines) for each thing in the box. A day must stand in the words about that thing."""
    whole = " ".join(lines); parts = units(lines); clean = [u for u in parts if not (names_row(u) and re.search(r"&|\band (?:her|his|their)\b|\bfamily\b", u))]
    if clean and len(clean) < len(parts):  # "Friday 18th 10am Ann Ward and her father John"
        parts = lines = clean
    text = " ".join(lines); squeeze = lambda t: re.sub(r"\W", "", t)[:18]
    begins = {squeeze(l) for l in lines}
    out, seen, pos, gone = [], set(), 0, []  # gone: the sentences of things that are over
    grid = len(re.findall(rf"\b(?:{notices_.WDX})\s*[:;-]", text, re.I)) > 2  # a hall's whole week, day by day: one card

    def next_one(pos: int) -> tuple[str, int]:
        """The next thing in the same box that has a day of its own."""
        for n in range(pos, len(parts) if not grid else 0):
            unit = parts[n]
            if not _things(unit) - seen and not (notices_.DAY.match(unit) and _things(unit)) or not _act(unit[:100]) or not re.match(r"\W*[A-ZÁÉÍÓÚ\d]", unit):
                continue
            name = unit if len(unit) <= 110 else unit[:110].rsplit(" ", 1)[0].rstrip(" ,.;:-–&") + "…"
            words, _, _ = window(name, parts[n:], later=n > 0)
            day = _day(words, words, {}, day_of)
            if day is None and notices_.R_DM.search(unit):
                gone.append(n)
            if not day or refuse(name, [words], day, False):
                continue
            fresh = squeeze(unit) in begins or bool(_NEW_ONE.match(unit))
            if (any(k in day for k in _SURE) or _TRIP.search(unit[:60]) or not out and _FUN.search(unit[:70]) and not _VAGUE.match(unit) or _untimed(unit, day) or fresh and day["note"] != "no day worked out" and _things(unit) - seen) and (fresh or "printed" not in day) and (fresh or not out or day != out[-1][2]) or day.get("note", "").startswith("this week") and _things(unit) - seen:
                return name, n
        return "", len(parts)

    if parts and len(parts[0]) > 20 and title.startswith(parts[0]) and parts[0][-1:] in ".!?" and (_act(parts[0]) or not _act(title)):
        title = parts[0]  # "Coffee mornings return on Wed 13th Jan. I would like to wish ..."
    if (m := re.match(r"([^:]{4,45}): (.{12,})", title)) and parts and f"{m[1]}:" not in whole:
        if _TALK.match(m[2]) or _act(m[1]) and _dated(parts[0]) and m[1] in parts[0] and m[2][:15] not in parts[0]:
            new = m[1] if _act(m[1]) else parts[0] if len(parts[0]) <= 110 else parts[0][:110].rsplit(" ", 1)[0].rstrip(" ,.;:-–&") + "…"
            title = title if refuse(new, lines, when, False) else new
    for n, u in enumerate(parts[:-1]):  # a heading that runs on into the next thing: "Open daily 10am to 5pm EUCHARISTIC ADORATION"
        if len(title) > len(u) + 5 and len(u) > 14 and notices_.R_TIME.search(u) and title.startswith(u) and not _act(u) and _act(title[len(u):]) and _LABEL.match(parts[n + 1]):
            title = title[len(u):].strip()
            break
    if clean and title.strip("…")[:20] not in text and title.strip("…")[:20] in whole or refuse(title, lines, when, False):
        title, pos = next_one(0)
        if not title:
            title, pos, gone = other_title(lines), 0, []
            if notices_.R_DM.search(title) and day_of(title) is None:
                title = ""  # it names its own day, and that is over
    while title and pos < len(parts):
        own, at, end = window(title, parts[pos:], later=pos > 0)
        found = _day(own, text, when, day_of)
        if found and not found.get("note", "").startswith("a change"): seen |= _things(f"{title} {own}")
        for unit in parts[pos + end:] if found and ("weekly" in found or "printed" in found) else ():  # "Thursdays Ardaghey 7pm" further down the same list
            if _things(unit) - seen - _things(f"{title} {own}") - (_PRAYERS if seen & _PRAYERS and (label := re.match(rf"([^:]{{3,30}}):\s*(?:{notices_.WDX})", unit, re.I)) and not _act(label[1]) else set()) or re.search(r"(?<!after )(?<!any )(?<!the )\bmass(?:es)?\b", unit, re.I):
                break
            if (m := re.match(rf"\W*(?:[^:]{{3,30}}:\s*)?({notices_.WDX})", unit, re.I)) and notices_.R_TIME.search(unit) and not any(d[:3] == m[1][:3].lower() for d in found.get("weekly") or found["printed"]):
                found = {"note": "see the notice for the days"}
                break
        if found and "note" not in found and (len(re.findall(rf"\bfrom\b[^.;]{{4,40}}?\b(?:to|until|till)\b[^.;]{{1,16}}\b(?:{notices_.MON})", own, re.I)) > 1 or re.search(r"(?:^|\s)1\.\s", own) and (more := re.search(r"\s2\.\s.*", text)) and notices_.R_DM.search(more[0]) and not re.search(r"\s2\.\s", own)):
            found = {"note": "see the notice for the days"}  # two runs of days, or a numbered list
        if found and found.keys() & {"weekly", "printed"} and any(re.search(r"\b(?:resum\w+|re-?commenc\w+|re-?starts?|returns?|back)\b", u, re.I) and _things(u) & _things(title) and (day_of(u) or {}).keys() & {"date", "dates"} for u in parts[pos + end:]):
            found = {"note": "a change: read the notice"}  # "Bingo every Wednesday. ... Bingo resumes on 6th January."
        if found and "note" not in found and (len(re.findall(r"\buntil\b", own, re.I)) > 1 or re.match(r"\W*daily\b", title, re.I) and len(found.get("weekly") or found.get("printed") or [0] * 9) < 5
                or _PLACE_DAYS.search(own) and pos + end < len(parts) and _PLACE_DAYS.match(parts[pos + end])):
            found = {"note": "see the notice for the days"}
        if grid and found and "note" not in found:
            found = {"note": "see the notice for the days"}
        if found and found.get("note") == "see the notice for the days" and not grid and "date" in when and len(on := [p for p in parts if notices_.R_DM.search(p)]) == 1 \
                and (_act(title) or re.match(r"\W*(?:start\w*|commenc\w+|begin\w*|dates?|when)\b", on[0], re.I)) \
                and not _other(on[0]) and not _SHUT.search(on[0]) and (not _things(on[0]) - {"show", "perf"} or _things(on[0]) & seen):
            if notices_.R_TIME.search(own) and notices_.DAY.match(on[0]):
                pass  # an hour under one day, and then the next day
            elif any(_things(p) - seen - _EXTRAS for p in parts[pos + end:parts.index(on[0])]) and not re.match(r"\W*(?:you are|it|this|the (?:next|\w+ (?:will|takes?|starts?)))\b", on[0], re.I):
                pass  # something else is named in between
            else:
                own, found = f"{own} {on[0]}", when  # the box has one date only, and it is about this
        if found:
            out.append((title, own, found, pos + at))
        elif found is None:
            again = next((n for n in range(pos + end, min(len(parts), pos + end + 3)) if (_AGAIN.search(parts[n]) or _things(parts[n]) & _things(title)) and not _other(parts[n]) and (day_of(parts[n]) or {}).keys() & set(_SURE)), None)
            if again is not None:
                out.append((title, parts[again], day_of(parts[again]), pos + at)); seen |= _things(title); pos, end = again, 1
            else:
                gone += range(pos + at, pos + end)
        title, pos = next_one(pos + end)
    if len(out) == 1 and not gone:
        return [(out[0][0], out[0][1], out[0][2], lines)]
    cards = []
    for k, (name, own, found, at) in enumerate(out):
        first = 0 if k == 0 and not any(g < at for g in gone) else at
        last = out[k + 1][3] if k + 1 < len(out) else len(parts)
        cards.append((name, own, found, [p for n, p in enumerate(parts[first:last], first) if n not in gone]))
    return cards


_NEW_ONE = re.compile(r"[A-ZÁÉÍÓÚ][^.:]{3,60}:\s|(?:\W*[A-ZÁÉÍÓÚ]{3,}\b){2}")


_LOOSE_END = re.compile(r"(?:\s+|[\s,:;~–-]+)(?:the|an?|and|or|on|at|in|of|for|with|to|from|by|is|are|will|be|it.?s|our|your|their|every|each|this|next|until|till|now|tomorrow|tonight|St\.?|beginning|starting|commencing|0n|again|(?:on )?the week|held|takes? place|will be held|after|before|between|celebrates?|inviting|during|first|second|third|fourth|last|the four|followed|we meet|gathering|commences?|\W+)$|\s*\([^)]*$", re.I)
_CUT_NAME = re.compile(r"\b(?:blessed|holy|perpetual|eucharistic|first|our lady|open|saint|st\.?|sacred|sacrament of|of the|in the|with holy|tea &|announce that|as well as|when|a one|to the immaculate)$", re.I)
_STOPS = re.compile(r"\b(?:clos\w+|conclud\w+|finish\w*|suspend\w*|break|ended)\b", re.I)


def tidy(title: str, text: str) -> str:
    """A heading that stops in the middle: finished from the newsletter's own words, or without its loose end."""
    title = title.lstrip(" +*•·=[~_–—-").strip()
    title = next((x for x in (re.split(r"\W+(?:contact|ring|call|phone|tel)\b[^.:]{0,25}?\+?\d{3}", title, flags=re.I)[0],) if len(x) >= 10), title)
    if (m := re.match(r"\W*(?:lucky dip|lotto|draw)\s*:\s*(?=[A-Z])", title, re.I)):
        title = title[m.end():]
    title = re.sub(rf"^\W*(?:{notices_.MON})\b\W*(?:{notices_.R_TIME.pattern})(?:\s*[–-]\s*(?:{notices_.R_TIME.pattern}))?\W*(?=[A-Z])", "", title, flags=re.I) if len(title) > 30 else title
    title = re.sub(r"^\W*(?:telephone|tel|phone)\b\W*\d[\d ]{7,}\W*(?=[A-Z])|^\W*follow (?:us|our)[^.“”\"]{0,50}[“”\"][^“”\"]{3,40}[“”\"]\s*(?=[A-Z])", "", title, flags=re.I)
    if len(rest := re.sub(r"^\W*(?:details:\W*(?:or at\b\W*)?|[A-Z]\d\d ?[A-Z0-9]{4}\s+|mass:\s*\d[\d.:]*\s*[ap]\.?m\.?:\s*|AND\s+(?=[A-Z]{4})|All are (?=The [A-Z]))", "", re.split(r"[.…]{4,}", title)[0], flags=re.I).replace(".:", ":")) >= 10:
        title = rest
    for junk in (r"^.*?[*_=~—-]{6,}\s*", r"^\S{1,8}\)\s+", r"^[^|]{0,25}\|(?:[^|]{0,20}\|)?\s*(?:[£€][\d.]+\s+)?"):
        if len(rest := re.sub(junk, "", title)) >= 10 and rest[0].isupper():
            title = rest
    at = text.find(title.rstrip("…"))
    rest = text[at + len(title.rstrip("…")):].strip() if at >= 0 else ""
    if rest and not title.endswith("…") and len(title) < 90 and (m := re.match(r"((?:[A-ZÁÉÍÓÚ][\w’']+\s+){1,3})[–-]\s", rest)) and not title.endswith(m[1].strip()) and not notices_.DAY.match(rest) and not notices_.R_DM.match(rest) and _act(m[1]):
        title, rest = f"{title} {m[1].strip()}", rest[m.end():]  # "Diocese of Clogher Lourdes Pilgrimage" / "Gala Ball –"
    prose = len(re.findall(r"(?<!\S)[a-z]{3,}", title)) > 1 and not re.search(r"[.!?…]$", title)
    new = not (notices_.DAY.match(rest) or notices_.R_DM.match(rest) or notices_.R_TIME.match(rest)) if rest else False
    if rest and (new and prose and at >= 0 and any(title in x and not x.endswith(title) for x in notices_.sentences(text)) or _STOPS.search(title) and re.match(rf"(?:on |from |until |for )?(?:the )?(?:{notices_.DAY.pattern})", rest, re.I) or _CUT_NAME.search(title) or _LOOSE_END.search(title) and not (notices_.DAY.match(rest) or notices_.R_DM.match(rest) or notices_.R_TIME.match(rest))):
        whole = notices_.sentences(text[at:])[0]
        if not _STOPS.search(title) and (m := re.compile(rf"{notices_.DAY.pattern}|{notices_.R_DM.pattern}|{notices_.R_TIME.pattern}", re.I).search(whole, len(title))):
            short = whole[:m.start()].rstrip(" ,;:~–-(")
            whole = short if len(short) > 24 and (_act(short) or not _act(whole)) else whole
        if len(whole) > len(title):
            title = whole if len(whole) <= 120 else whole[:120].rsplit(" ", 1)[0].rstrip(" ,.;:-–&") + "…"
    title = re.sub(r"(?<=[A-Za-z])\s+(?:th|nd|rd)$", "", title)  # what is left of a date set in small raised letters
    if not title.endswith("…"):
        for _ in range(6):
            cut = _LOOSE_END.sub("", title)
            if cut == title or len(cut) < 6:
                break
            title = cut.rstrip(" ,;:~–-")
    title = re.sub(r"\b(exposition|adoration) of the blessed\W*$", r"\1", title, flags=re.I)
    if len(title) < 26 and re.match(r"(?:we|it|this|our|these)\b", title, re.I) and not _act(title) and (whole := next((x for x in notices_.sentences(text) if x.startswith(title)), "")):
        title = whole if len(whole) <= 120 else whole[:120].rsplit(" ", 1)[0].rstrip(" ,.;:-–&") + "…"
    return title


def with_its_no(title: str, text: str) -> str:
    """"Adoration on Wednesday 30th December" when the words are "There will be no morning Mass or Adoration on ..."."""
    m = re.search(r"((?:there (?:will be|is|are)\s+)?\bno (?:[\w’'-]+\s+){0,7}?)" + re.escape(title.rstrip("…")[:40]), text, re.I)
    whole = f"{m[1].strip()} {title}" if m else title
    return whole if len(whole) <= 125 else whole[:120].rsplit(" ", 1)[0].rstrip(" ,.;:-–&") + "…"


def day_sentences(lines: list[str]) -> str:
    """The sentences that print a day or a time, with the one before each."""
    parts = notices_.sentences(" ".join(lines))
    has = [bool(notices_.R_WD.search(p) or notices_.R_DM.search(p) or notices_.R_TIME.search(p) or notices_.R_SOON.search(p)) for p in parts]
    return " ".join(p for n, p in enumerate(parts) if has[n] or n + 1 < len(parts) and has[n + 1])


# Verses printed for the dead, with their dates.
_MISSED = re.compile(r"\b(?:(?:sadly|deeply|sorely|dearly) (?:missed|loved)|forever in our hearts?|birthday in heaven|loved and (?:missed|remembered)|love and miss|always (?:love|loved|remembered)|still (?:loved|missed)|those we love|miss(?:ed)? you|hearts? (?:keep|still)|unseen,? unheard|fondly remembered|never forgotten|in loving memory|loving memory|(?:silent|quiet) (?:tear|thoughts))\b", re.I)
# Words a heading never starts with: talk, or the small print of a notice whose name was not found.
_TALK = re.compile(r"^\W*(?:weekdays:|(?:this|the) (?:role|winner|class|course|programme|talk|presentation|event|session|training)s? (?:will|is|are|involves|consists|has)\b|training fee|next course|classes are|lectures are|there is an?\b|anyone who|copies of|(?:if|hence|sometimes|they|he|she|it|dad|mam|mum|you|because|although)\b|this (?:may|is|was|has|can|book)|of course|as (?:long|you)|by \w+ing|there (?:are|were|was)|we (?:had|are delighted|have had)|topics|for today|other news|since\b|the \w+ will conclude|when\b|while\b|where\b|as we\b|going to\b|we all\b|presented by|hosted by|organised by|all (?:choir|members)|full training|the process|parking|tickets?|price|cost|doors|places|payment|for (?:details|more|further|any|enquiries|bookings)|contact|results?\b|followed by|(?:the |our )?next meeting|meeting (?:will|resumes)|these (?:\w+ )?will|this week in|may (?:the|it|he|she|they|we|god)\b|christmas season\b|the (?:evening|night|day) will|even the|(?:there will (?:also )?be )?(?:a |an |free |grand |great |light |in.?house )*(?:raffles?|teas?|coffees?|refreshments|variety of prizes|prizes)\b(?! (?:morning|dance|party|evening|afternoon|draw|and (?:chat|coffee morning)|in|on(?! the (?:night|day))|at|for)\b)|(?:dates? for (?:your|the) diary|save the date)\W*$|please (?:bring|note)\W*$|all (?:are )?welcome|open to|more (?:important )?information|may 20\d\d)", re.I)
# Whatever else the heading says, it is not something to go to.
_NEVER = re.compile(r"""\b(?:we\ wish|wishing\ (?:you|all|every)|wish(?:es)?\ (?:all|everyone|you|every)|(?:would\ like\ to|wish\ to)\ thank|thanks?\ (?:to|for|you)|mass\ intentions?|admission\ process|sponsorship|(?:parish|religious)\ shop|diocesan\ needs|(?:she|he)\ said|
    concluding\ rite|almighty\ god|hymns?\ (?:for|:)|you.?ll\ do|looking\ for\ (?:an?|new|people|volunteers)|are\ looking|hours\ per\ week|available\ for\ rent|has\ retired|available\ to\ view|were\ invited|took\ place|zingo|no\ parish\ surgery|bouquet|novena\ cards|live\ ?stream\w*|match\ 3s?|parking\ (?:will|restrictions)|thrilled|in\ stock|reception\ service|eircode.*eircode|can\ be\ contacted|days\ by\ arrangement|crib\ appeal|i\ will\ invite|delivers\ meals|closing\ date|house\ calls|feeding\ programme|(?:annual|gate|recessional)\ collection|food\ appeal|food\ vouchers?|gift\ vouchers?|cribs?\ will\ be\ (?:put|placed)|for\ the\ intentions?|triduum\ of\ masses(?!\ (?:will|in|on|at|for))|baptisms?:?\ (?:will|are|take)|school\ christmas\ dinner)\b|^\W*(?:(?:new\ year|christmas)\ (?:blessings|greetings|wishes)\W*$|bank\ holidays?\b.{0,3}\d|our\ mission\b|confessions?\s*:|o\ [A-Z]\w+\ of\b|st\.?\ [^:]{3,40}:\ (?:he|she)\b)|^\W*(?:masses|feast\ days?|say|pray|attend|read|remember|make)\b""", re.I | re.X)
_THANKS = re.compile(r"\b(?:thank(?:s|ful)?|congratulations|well done|appreciat\w+|grateful)\b", re.I)
_TO_COME = re.compile(r"\b(?:will|every|each|weekly|monthly|resum\w+|returns?|next|upcoming|(?:mon|tues|wednes|thurs|fri|satur|sun)days|join|register|registration|new members|tickets|all welcome|takes? place|is on|are on)\b", re.I)
_ROLL = re.compile(r"(?:\s[–-]\s?[A-ZÁÉÍÓÚ][\w’']+ [A-ZÁÉÍÓÚ][\w’']+(?: & [A-ZÁÉÍÓÚ][\w’']+ [A-ZÁÉÍÓÚ][\w’']+)?(?=\s[–-]|\s*$)){2}")  # "– Mary Boyle – John Ward & Ann Ward"
_JOB = re.compile(r"\b(?:looking for (?:a|an|new) (?:\w+ ){0,2}(?:assistant|worker|manager|cleaner|caretaker|coordinator|secretary)|hrs? per week|hours per week|interested in applying|(?:prayer|copies|cards|letter)\b.{0,90}\bwill be available|available to buy|open for nominations|accepting applications for enrol\w*|(?:be|are) locked|pastoral (?:letter|message)|provides a phone service)\b", re.I)
_STILL = re.compile(r"(?:morning|evening|(?<!world )day|afternoon) of (?:reflection|prayer)|baptised\b.{0,120}\b(?:invit\w+|blessing|blessed|welcom\w+)|(?:invit\w+|welcoming)\b.{0,60}\bbaptised|adoration resumes|families who (?:have )?lost|spend a time of prayer", re.I | re.S)  # a feast day with something on
_SOFT = re.compile(r"(?:will resume|gather(?:ing)?|depart\w*|weekend \w+|tea|play|run|walk|meeting|meets|graveyards?|cemetery|relic|witness|nativity|talk|club \w+|groups? \w+|class \w+)$", re.I)  # words that fit too much else
_INVITED = re.compile(r"new (?:members|singers|voices)|(?:all|everyone) (?:are |is )?welcome|join us", re.I)


_TRIP = re.compile(r"\b(?:pilgrimages?|camino|trip|tour|world youth day)\b", re.I)


def other_title(lines: list[str]) -> str:
    """Where the first words do not say what is on: the first short line of print that does, or a sentence with its day."""
    for l in [*(x for x in lines if len(x) <= 60 and not re.search(r"[.,;]$|\b(?:the|and|on|at|in|of|for|with|to|from|a|an|our|your|is|are|will)$", x)), *(x for x in notices_.sentences(" ".join(lines)) if notices_.DATED(x))]:
        l = l.strip(" *•-–~")
        if _act(l[:100]) and re.match(r"[A-ZÁÉÍÓÚ\d“‘\"']", l) and len(l) > 7 and not re.search(r"\d{5}|@|www", l[:60]):
            return l if len(l) <= 110 else l[:110].rsplit(" ", 1)[0].rstrip(" ,.;:-–&") + "…"
    return ""


def _near(title: str, n: int, said: list[str]) -> bool:
    """Does sentence n stand at the heading, or right after it?"""
    return any(title.strip("…")[:12] in p for p in said[max(0, n - 1):n + 1])


_ASIDE = re.compile(r"^\W*(?:(?:all )?(?:the )?(?:money|monies|funds|proceeds)\b|(?:guided|orientation) tour of (?:the )?sanctuary|the first training session|principal.s address|will have\b)", re.I)


def _not_on(text: str) -> bool:
    """"There will be no adoration on Tuesday 29th", and nothing about when it is on."""
    said = [x for x in notices_.sentences(text) if _act(x) or notices_.DAY.search(x)]
    return bool(said) and bool(_NONE_ON.search(said[0])) and all(_NONE_ON.search(x) for x in said) and not _AGAIN.search(text)


def refuse(title: str, lines: list[str], when: dict, listed: bool) -> str:
    """Why this must not be a card, or '' when it may be."""
    text = " ".join(lines); head = title[:110]
    if _MISSED.search(text) or _ROLL.search(text):
        return "names"
    own = _act(head) or title.endswith("…") and next((_act(x) for x in notices_.sentences(text) if x.startswith(title[:-1]) and notices_.DAY.search(x)), None)
    if listed and (re.search(r"\bweekend\b", text, re.I) or not notices_.PRAYER.search(_CHURCH.sub(" ", text))):
        return "Mass times"
    if listed and (re.match(r"[a-z]", head) or re.search(r"\bof the blessed\W*$", text, re.I) or head.count(")") > head.count("(") and len(head) < 20):
        return "a tail"
    if listed and (_TALK.match(head) or re.search(r"\bmass and service\W*(?:of\W*)?$", head, re.I)) or re.match(rf"\W*(?:{notices_.DAY.pattern})\W+followed by\b", head, re.I):
        return "a tail"
    if listed:  # a prayer picked out of the week's Mass list
        return "not an event" if _NEVER.search(head) else "names" if NAMES.search(text) or names_row(text) or re.search(r"[A-Z][\w’']+ famil(?:y|ies)\b", text) else "a tail" if re.match(r"(?:" + notices_.MON + r")\b(?!\s+\d{1,2}(?![\d.:]|\s*[ap]\.?m))", head, re.I) else ""
    if re.search(r"\(\s*novena\s*\)|(?<!\()\bno mass\W*$", head, re.I) or _MASS_TIMES.search(head[:70]) or _MASS_TIMES.search(text[:50]) and len(head) < 40 and re.search(r"\(\W*\w+\W*\)", head) or re.search(r"\bmass(?:es)?\b", head, re.I) and len(notices_.R_TIME.findall(head)) > 1 and len(notices_.R_WD.findall(head)) and not re.search(r"\b(?:followed|with|(?:before|after|until|following)\s(?:\S+\s){0,4}?mass)\b", head, re.I):
        return "Mass times"
    if (m := _act(text)) and "&" in (rest := text[m.end():]) and len(rest.split()) > 3 and notices_.only_names(rest) and not notices_._PLACE.search(rest) and not _act(rest) and not re.search(r"[A-ZÁÉÍÓÚ]{4,}|\d", rest):
        return "names"  # "Novena, Quill & Fern Plume, Rowan Tallow"
    if sum(_whose(m[1]) for m in _AT_NAME.finditer(text)) > 1 or re.search(r"\b(?:mass(?:es)?|vigil|reconciliation|christmas eve|choir)\b", text, re.I) and any(_whose(m[1]) for m in _AT_NAME.finditer(text)):
        return "names"
    if re.match(r"(?:hall|church|centre|street|school|cathedral|chapel|parish|university)\s*,|(?:church|parish) (?:devotion|on \w+day)\b", head, re.I):
        return "a tail"
    strong = next((m for m in notices_.STRONG.finditer(_CHURCH.sub(" ", head)) if not _SOFT.match(m[0])), None)
    if _HELP.search(head) or _HELP.search(text[:200]) and not strong or re.search(r"recovery ?ireland|mindspace", text, re.I):
        return "support group"
    if _JOB.search(text[:260]) or _THANKS.search(text) and "note" in when and re.search(r"\b(?:on \w+day last|last (?:sunday|week|weekend|month))\b", text, re.I):
        return "not an event"
    if _NEVER.search(head) or len(notices_.R_TIME.findall(head)) > 2 and re.search(r"\bmass(?:es)?\b", text, re.I):
        return "not an event"
    if when.keys() & {"weekly", "printed"} and _THANKS.search(text[:120]) and not any(_TO_COME.search(x) and not _THANKS.search(x) for x in notices_.sentences(text)):
        return "past, or thanks"
    if "note" in when and not when["note"].startswith("a change"):
        said = notices_.sentences(text)
        if not any(_TO_COME.search(x) and not _THANKS.search(x) for x in said) and _THANKS.search(text) or re.search(r"\b(?:were|was|has been|have been|had)\b", head, re.I):
            return "past, or thanks"
        if len(text.split()) > 30 and len(_PRAYERFUL.findall(text)) >= max(3, len(text.split()) // 30) and not notices_.R_TIME.search(text):
            return "reflection"
    if when.get("note", "").startswith("a change") and re.match(r"\W*NO\b", head) and not _act(head[:45]):
        return "not an event"
    if _TALK.match(head) or _ASIDE.match(head) or re.match(r"\s*[£€]", head):
        return "small print"
    if "note" in when and _not_on(text):
        return "not on"
    if not re.search(r"[^\W\d_]{3,}", notices_.R_TIME.sub(" ", notices_.R_DM.sub(" ", notices_.R_WD.sub(" ", re.sub(r"\d+(?:st|nd|rd|th)\b|\b(?:after|before|from|vigil|mass|evening)\b", " ", head, flags=re.I))))):
        return "only a day"
    if _ADMIN.search(head) and not _act(_ADMIN.sub(" ", head)):
        return "office"
    still = _STILL.search(text[:400])
    if not strong and not still:
        for why, rx, where in (("feast or prayer", _LORE, f"{head} {text[:140]}"), ("feast", _FEAST, head), ("parish group", None if own and _INVITED.search(text) else _GROUPS, head), ("draw", _DRAW, head)):
            if rx and rx.search(where):
                return why
    if not still and _LORE.search(head) or _DRAW.search(head) and not re.search(r"\b(?:bingo|quiz|dance|concert|party)\b", head, re.I):
        return "feast or draw"
    if reflection(text) and not (own and "note" not in when and dated_early(text)):
        return "reflection"
    if len(re.findall(r"\bpresented by\b", text, re.I)) > 1 or re.match(r"\W*(?:lunch|breakfast|dinner)\W+\d", head, re.I):
        return "not an event"  # a radio station's week, a tour's timetable
    if _MASS_ROW.match(head) and not strong:
        return "Mass row"
    near = day_sentences(lines); said = notices_.sentences(text)
    if not own and not strong and not still and not _act(near) \
            and not (_act(text) and _INVITED.search(text) and dated_early(text) and notices_.R_TIME.search(text[:260]) and len(title) <= 80):  # "Christmas Cheer on Thursday 17th, 11am to 1pm. Tea, coffee and cake. All welcome."
        return "no activity"
    if not own and not strong and len(title) > 60 and ("note" in when or not any(_act(p) and (notices_.R_TIME.search(p) or _INVITED.search(p)) and notices_.DAY.search(p) and _near(title, n, said) for n, p in enumerate(said))):
        return "a sentence about something else"
    if not own and not strong and notices_.only_names(title) and len(title.split()) > 5:
        return "names"
    if when.get("note") == "no day worked out" and not _untimed(text, when) and not (_FUN.search(head) and not _VAGUE.match(title) and _TO_COME.search(text) and len(text) < 500) and not any(_untimed(x, when) for x in said) and not (notices_.R_DM.search(text) or notices_.R_WD.search(text) or notices_.R_SOON.search(text)) and not _TRIP.search(head):
        return "no day printed"
    if when.get("note") and not (own or strong) and not (notices_.VENUE.search(lines[0]) and len({m.lower() for m in ACTIVITY.findall(near)}) > 2):  # a centre and its week
        return "neither day nor activity"  # neither the day nor the thing is plain
    if re.match(r"[a-z(&]|(?:" + notices_.MON + r")\b(?!\s+\d{1,2}(?![\d.:]|\s*[ap]\.?m))", title.strip(" *•")) and not (not re.match(notices_.MON + r"\b", title.strip(" *•"), re.I) and title.strip(" *•") == lines[0].strip(" *•") and (own or still or _act(near)) and len(lines) > 1 and lines[1][:1].isupper()):
        return "a tail"  # the end of a notice whose start was not found
    return ""


_SECOND = {"only names and times", "Mass list", "support group", "confession", "office hours", "reflection", "rota", "no day or time", "no event word"}
_NOT_AGAIN = re.compile(r"\b(?:mission sunday|shrines?|cycle [abc]\b|blessing\)|novena mass|collection|communion service|liturgy of the word)|^\W*(?:music|organist|readers?|ministers?|doors)\b", re.I)


_FUN = re.compile(r"\b(?:bingo|quiz|concert|(?:bake|cake|craft|jumble|table.?top) sales?|(?:charity|christmas|craft|country|farmers) (?:market|fair)|coffee mornings?|card (?:game|drive)s?|whist|(?:tea )?dance|(?:conversation|exercise|irish|dancing|yoga|pilates|art|computer|language) class(?:es)?|open (?:day|night|evening)|bazaar|c[ée]il[ií]|pantomime|book club|men.?s shed|coffee|carol service|pilgrimage)\b", re.I)


def second_look(title: str, text: str, when: dict, turned: str) -> bool:
    """A notice first turned down as a whole ("Mass list", "only names and times" ...): only what plainly names itself and its own day."""
    head = title[:70]
    strong = next((m for m in notices_.STRONG.finditer(_CHURCH.sub(" ", head)) if not _SOFT.match(m[0])), None)
    if when.get("note") == "no day worked out" and turned in _SECOND and len(text) < 500 and len(head.split()) > 2 and _FUN.search(head) and not _VAGUE.match(title) and (_TO_COME.search(text) or _WITH_MASS.search(text)) and title[:1].isupper() \
            and not _THANKS.search(text) and not notices_._OVER.search(text) and not re.search(r"[€£]\s?\d{3}", text) and not _HELP.search(text) and not NAMES.search(text) and not _DRAW.search(text) and not _NOT_AGAIN.search(title):
        return True  # "Weekly card game in the Community Centre": its day is printed nowhere near it
    return bool(turned in _SECOND and "note" not in when and _act(head) and (strong or not notices_.only_names(title)) and len(re.findall(r"[^\W\d_]{3,}", head)) > 1
                and not _NOT_AGAIN.search(title) and not _HELP.search(text) and not NAMES.search(text) and not _ADMIN.search(head))
