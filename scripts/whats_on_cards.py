"""The Raphoe "What's on" cards, made from this week's newsletters every time the site is built (28/12/2026).

Automatic, no list kept by hand. Every word shown is the newsletter's own. Raphoe: by rules alone. Every other diocese: a small AI
reader points at what is on and whats_on_reader.py checks it against the print; the rules make the cards of a newsletter it has not read.
Reads the parish PDF when it holds real text, else the parish's text page.

    python scripts/whats_on_cards.py SITE_FOLDER [YYYY-MM-DD]     prints the cards
"""
from __future__ import annotations

import html
import re
import sys
from datetime import date, timedelta
from pathlib import Path

try:
    from scripts import whats_on_dates as dates_, whats_on_gate as gate_, whats_on_notices as notices_, whats_on_reader as reader_
except ModuleNotFoundError:  # direct script invocation
    import whats_on_dates as dates_
    import whats_on_gate as gate_
    import whats_on_notices as notices_
    import whats_on_reader as reader_

IWD, WDX, R_TIME = notices_.IWD, notices_.WDX, notices_.R_TIME
_T = r"(?:[01]?\d|2[0-3])(?:[:.][0-5]\d)?"
_AP = r"\s*(?:a\.?\s?m\b\.?|p\.?\s?m\b\.?|noon|midnight|o.?clock|i\.\s?n\b\.?|r\.\s?n\b\.?)"
SPAN = re.compile(rf"(?<![\d€£.,/:-])(?:from\s+)?({_T}(?:{_AP})?\s*(?:-|–|—|to|till|until|go dtí)\s*(?:{_T}{_AP}|midnight\b|noon\b)|{_T}{_AP}|(?<!\d)(?:[01]?\d|2[0-3])[:.][0-5]\d(?!\d|%|\s*(?:euro|km|m\b)))", re.I)


_VERSE = re.compile(r"\b(?:matthew|mark|luke|john|acts|psalms?|ps|sirach|ecclesiasticus|colossians|galatians|ephesians|philippians|thessalonians|timothy|titus|samuel|kings|numbers|deuteronomy|wisdom|proverbs|jeremiah|ezekiel|daniel|micah|malachi|zephaniah|hosea|joel|rev|gal|col|eph|phil|cor|rom|heb|isa?|isaiah|genesis|exodus|mt|mk|lk|jn|ps|romans|corinthians|hebrews|peter|james|revelation)\.?\s*\d{1,3}\s*:\s*\d{1,3}(?:\s*[-–]\s*\d{1,3})?", re.I)  # "John 10:10" is not ten past ten


def one_time(text: str) -> str:
    """The time, only when a single one is printed."""
    if len(text) > 600 or len(set(notices_.R_WD.findall(text))) > 1 and re.search(rf"\({_T}{_AP}\)", text, re.I): return ''  # "every Tuesday-Friday & Sunday (11am)": 11am may be Sunday's alone
    text = _VERSE.sub(' ', text)
    found = []
    for m in SPAN.finditer(text):
        before = text[max(0, m.start() - 32):m.start()].lower()
        if re.search(r'(?<!\w)\d{1,2}(?!st|nd|rd|th)[a-z]{0,3}\s*(?:to|till|until|[-–—])\s*$|€\s*$|\b(?:until|till|up to)\s*$|doors|by\s*$|deadline|closing|contact|phone|ring|call', before) or re.search(r'\b(?:after|before|following)\s+(?:(?:the|our|every|each|\w+day)\s+)*$', before): return ''
        found.append(re.sub(r'\s+', ' ', m[1]).strip())
    keys = {re.sub(r'[^0-9apinr]', '', f.lower().replace('noon', 'pm')) for f in found}
    if len(keys) == 2 and len({clock(f) for f in found}) == 1 and len(spans := [f for f in found if re.search(r'-|–|—|to|till|until|dtí', f)]) == 1: return spans[0].rstrip('.')  # "9:00pm Vigil, 9pm till Midnight"
    if len(keys) == 1 and re.match(r'0?[1-5](?:[:.]\d\d)?\s*a', found[0], re.I): return ''  # "1.00am" is 11.00 badly read
    if len(keys) == 1 and ((h := int(re.match(r'\D*(\d+)', found[0])[1])) == 0 or h > 12 and re.search(r'[ap]\.?\s?m', found[0], re.I)): return ''  # what is left of "10 00am"
    return found[0].rstrip('.') if len(keys) == 1 else ''

_WEAK_HEAD = re.compile(rf"^\W*(?:join us|please note|note|all welcome|everyone|advance notice|parish notices?|fógraí|notices?|on|the|a|an|this|we|there|reminder|coming up|events?|diary|dates?.{{0,20}}|(?:on )?(?:{WDX}|{IWD}).*|\d.*)\W*$", re.I)


def _short(text, room=110):
    text = text.strip(' *•-–~')
    return text if len(text) <= room else text[:room].rsplit(' ', 1)[0].rstrip(' ,.;:-–&') + '…'


def heading(lines: list[str]) -> str:
    """The notice's own heading, or its first words. Never anything the newsletter does not say."""
    lines = [re.sub(r'^\W*\d{1,2}[.)]\s+(?=[A-Z])', '', lines[0]), *lines[1:]]
    lines = [x for x in (re.sub(r'https?://\S+', '', l).strip() for l in lines) if x] or lines
    if len(lines) > 1 and re.fullmatch(r'\W*(?:(?:many|sincere) )?thank(?:s| you)\W*', lines[0], re.I): lines = lines[1:]
    first = lines[0].strip(' *•-–~'); parts = notices_.sentences(' '.join(lines)); text = ' '.join(lines).strip(' *•-–~'); own = ''
    if len(first) <= 70 and len(first.split()) >= 2 and len(lines) > 1 and not re.search(r'[.,;]$', first) and not re.search(r'\b(?:the|and|on|at|in|of|for|with|to|from|a|an|will|is|are|our|their|your|St\.|Fr\.|&)$', first, re.I) \
            and (not lines[1][:1].islower()) and not _WEAK_HEAD.match(first) and not re.search(r'\d{5}|@|www', first): own = first.rstrip(':–-~ ')
    if not own and (m := re.match(r"([^.:~!?]{4,60}?)\s*(?::| ~ | – | - )\s*\S", text)) and len(m[1].split()) >= 2 and not _WEAK_HEAD.match(m[1]) and not re.search(r'\d{5}|@|www|\d$', m[1]): own = m[1].strip()
    if not own and (m := re.match(r"((?:[A-ZÁÉÍÓÚ&][A-ZÁÉÍÓÚ’'&.,-]*\s+){2,10})(?=[a-záéíóú(]|[A-Z][a-z]|\d)", text)) and not _WEAK_HEAD.match(m[1]) and len(m[1]) <= 80: own = m[1].strip(' ,-')
    if re.match(r'\W*(?:a word of |sincere |many )?thank', own, re.I): own = ''
    if own and (notices_.STRONG.search(own) or not any(notices_.STRONG.search(p) for p in parts)): return own
    if re.match(r'(?:important )?dates? for\b.{8,50}$', first, re.I) and len(lines) > 2: return first.rstrip('.: ')
    parts = [p for p in parts if not (notices_._OVER.search(p) and not re.search(r'\bwill\b', p))] or parts
    parts = [p for p in parts if notices_.bad_topic(p) not in notices_.TRIM or notices_.STRONG.search(p) and not re.match(r'\W*(?:a word of |sincere |many |our )*thank', p, re.I)] or parts
    says = next((p for p in parts[:1] if notices_.EVENT.search(p)), '') or next((p for p in parts if notices_.STRONG.search(p)), parts[0] if parts else text)
    if says != parts[0] and len(parts[0]) < 70 and notices_.DATED(parts[0]): says = f'{parts[0]} {says}'  # "Each Tuesday in the Oratory. Concludes with Rosary"
    said = _short(says, 110 - (len(own) + 2 if own and len(own) < 40 else 0))
    return f'{own}: {said}' if own and len(own) < 40 and not said.startswith(own) else said

TRIP = re.compile(r"\b(?:pilgrimages?|world youth day|oilithreacht|(?:a|the) bus will|retreat|marriage encounter|spiritual director|coach will|bus trip|outing)\b", re.I)
CHURCH = re.compile(r"\b(?:service|carols?|remembrance|graveyards?|cemetery|blessing|alpha|cursillo|ultreya|bible|scripture|mass|advent reflection|crib|epiphany|youth 2000|prayer|rosary|adoration|church)\b", re.I)


def group(text: str, kind: str) -> str:
    if TRIP.search(text): return 'trips'
    if kind == 'prayer': return 'church'
    return 'church' if CHURCH.search(text[:160]) and not re.search(r'\b(?:bingo|quiz|dance|sale|market|fair|party|hall|class|course|training)\b', text[:200], re.I) else 'community'

_COMMON = set("""the and for with from will all are our your you this that have has was were been being they their every each week weekly night evening morning day days held hold holding take takes place taking everyone welcome
please come join more information contact details further also again new next year years parish church hall centre group support thank thanks monday tuesday wednesday thursday friday saturday sunday january february march april may june july
august september october november december phone email book call tel euro cost letterkenny donegal""".split())


def keywords(t): return {w for w in re.findall(r"[^\W\d_]{3,}", t.lower()) if w not in _COMMON}


def clock(t):
    m = re.search(r'(\d{1,2})(?:[:.](\d\d))?', t); return (int(m[1]) % 12, m[2] or '00') if m else None


def same(a: dict, b: dict) -> bool:
    """One event printed in two newsletters."""
    if a['when'] != b['when'] and not ({*(a['when'].get('dates') or [a['when'].get('date')])} & {*(b['when'].get('dates') or [b['when'].get('date')])} - {None}): 
        x, y = a['words'], b['words']
        if a['parish'] != b['parish'] and len(b['when'].get('days', [])) > 1 and {*b['when']['days']} <= {*a['when'].get('dates', []), a['when'].get('date'), a['when'].get('until')} and len(x & y) >= 9 and len(x & y) >= 0.6 * min(len(x), len(y)): return True  # the same thing at more length
        if not ('note' in a['when'] and 'note' in b['when']): return False
    if a['time'] and b['time'] and a['time'] != b['time'] and clock(a['time']) != clock(b['time']): return False
    x, y = a['words'], b['words']; n = len(x & y)
    if a['kind'] == b['kind'] == 'prayer' and a['parish'] != b['parish'] and 'note' in a['when']:
        return n >= 8 and n / max(1, len(x | y)) >= 0.8  # each parish has its own adoration
    if a['when'] == b['when'] and len(a['when'].get('dates') or []) > 1 and a['time'] and b['time']: return n >= 5  # the same run of days at the same hour
    return n >= 4 and n / max(1, min(len(x), len(y))) >= (0.6 if a['when'] == b['when'] and 'note' not in a['when'] or n >= 8 else 0.8)

_SAINTS = set("mary joseph patrick brigid john peter paul michael james anne teresa therese francis columba colmcille anthony martin matthew mark luke andrew thomas philip pio fatima lourdes".split())
_ANY_PLACE = set("""open day evening night morning afternoon weekly monthly annual prize year monday tuesday wednesday thursday friday saturday sunday january february march april june july august september october november december college school grammar academy primary secondary church chapel cathedral parish centre hall community club christmas easter advent epiphany baptism feast lord lady jesus christ god holy sacred heart immaculate
    mercy divine chaplet perpetual miraculous medal eucharistic adoration exposition benediction rosary novena devotion blessed sacrament mass principal pastoral diocesan""".split())


def _each_its_own(a: dict, b: dict, ordinary: set[str]) -> bool:
    """Adoration in two parishes, or the open days of two schools, on one day: alike in words, but the same only when both name the same place."""
    if a['parish'] == b['parish']:
        return False
    x, y = a['words'], b['words']
    own = lambda words: {one for w in words if len(one := w.rstrip("s")) > 3 and w not in ordinary and not {one, w} & _ANY_PLACE}
    named = lambda c: own(keywords(c['heading']) - {w for act in gate_.acts(c['heading']) for w in keywords(act)})
    p, q = named(a), named(b)
    if p and q and not p & q and not (p & own(y) and q & own(x)):
        return True  # "Quill College Open Day", "Plume College Open Day"
    if a['lines'] == b['lines'] or len(x & y) >= 8 and len(x & y) >= 0.8 * len(x | y):
        return False
    return 'prayer' in (a['kind'], b['kind']) and not own((x & y) - _SAINTS)


def _same_line(cards: list[dict]) -> list[dict]:
    """A prayer printed under several days of one timetable is one card with its days."""
    out, seen = [], {}
    for card in cards:
        if 'in_list' in card and 'date' in card['when']:
            first = seen.setdefault((card['parish'], card['heading'].rstrip(' .'), card['time']), card)
            first.setdefault('by_day', {})[card['when']['date']] = card['lines']
            if first is not card:
                days = sorted({*(first['when'].get('dates') or [first['when']['date']]), card['when']['date']})
                first['when'] = {'dates': days, 'shown': days[0]} if len(days) > 1 else first['when']
                first['lines'] = first['lines'] + card['lines']
                continue
        out.append(card)
    return out


def dates_bare(title: str) -> str:
    """A heading without its days, dates and times."""
    return re.sub(r'\b\d{1,2}(?:st|nd|rd|th)\b|\bat\b|\bthis\b', ' ', R_TIME.sub(' ', notices_.R_DM.sub(' ', notices_.R_WD.sub(' ', title))), flags=re.I)


def own_part(text: str) -> str:
    """The text without its sentences on confessions, Masses and the like, whose days are not the event's."""
    parts = notices_.sentences(text)
    kept = [p for p in parts if not (notices_.bad_topic(p) in ('confession', 'Mass times', 'booking a baptism', 'office hours', 'visits to the sick', 'deaths', 'collection') and not notices_.STRONG.search(p))]
    left = ' '.join(kept)
    return left if kept and (notices_.R_WD.search(left) or notices_.R_DM.search(left)) else text


def _cards_of(key: str, issue: date, notices: list[dict], v: str, why: str, lines: list[str], today: date, gated: bool) -> list[dict]:
    """The cards of one notice: one, or one for each thing in its box, or none."""
    made: list[dict] = []
    second, turned = v == 'drop', why  # turned down as a whole: only a thing in it that names itself
    if second: v, why = 'keep', ''
    rows = [[l] for l in lines] if why == 'in the Mass list' else [lines]
    if gated and why != 'in the Mass list': rows = [x for ls in gate_.apart(lines) if (x := gate_.without_names(ls))]
    last = None
    for ls in rows:
        t = ' '.join(ls); w = dates_.when(own_part(t), issue, today, scan=not notices[0].get('rows'))
        if w is None: continue
        if gated and TRIP.search(t[:200]) and ('weekly' in w or 'printed' in w): w = {'note': 'see the notice for the days'}  # the days of the booking desk
        if why != 'in the Mass list' and dates_.different_things(own_part(t), w.get('dates') or w.get('weekly') or w.get('printed') or []):
            w = {'note': 'several dates', 'at': w['dates'][0]} if 'dates' in w else {'note': 'see the notice for the days'}
        if why == 'in the Mass list' and notices_.DAY.match(t.lstrip(' *•')):  # that week's Masses: one day, not every week
            day = dates_.in_that_week(t, issue)
            if day and last and day < last <= issue + timedelta(7) and not dates_.mentions(t, issue): day += timedelta(7)  # the Sunday after the Saturday above it
            last = day or last
            if not day or day < today: continue
            w = {'date': day.isoformat()} if not dates_.CHANGE.search(t) else {'note': 'a change: read the notice', 'at': day.isoformat()}
            if gated and re.search(rf"\((?:{notices_.WDX})s\b", t, re.I): w = {'note': 'see the notice for the days'}  # "Sun 20th Adoration (Wednesdays, 11am)"
        if gated and why == 'in the Mass list' and gate_._EVERY_DAY.search(t) and not notices_.R_WD.search(t): w = {'weekly': list(dates_.NAMES)}
        known = set(w)
        if not notices[0].get('rows') and not re.search(r'[^\W\d_]{3,}', dates_bare(t[:60])): continue  # a scan's bits and pieces
        title = table_heading(ls[0]) if why == 'in the Mass list' else heading(ls)
        title = re.sub(r"\s*\b(?:(?:tel(?:ephone)?|phone|web(?:site)?|email)\b\W*)?(?:www\.\S+|\S+@\S+|\d{3} \d{6,7}|[A-Z]\d\d ?[A-Z0-9]{4})(?=\s|$)", "", title)
        title = re.sub(r"\s*\b(?:tel(?:ephone)?|phone|web(?:site)?|email):(?=\s|$)", "", title, flags=re.I)
        if 'dates' in w and (re.match(r'(?:important )?dates? for\b', title, re.I) or (at := t.find(title[:25])) > 0 and dates_.mentions(t[:at], issue) and dates_.mentions(t[at:], issue)): w, known = {'note': 'several dates', 'at': w['dates'][0]}, {'note'}  # the first dates are for something else
        things = [(title, t, w, ls)]
        if gated and why != 'in the Mass list':
            things = gate_.split('' if second else title, ls, w, lambda x: dates_.when(x, issue, today, strict=True))
        for title, about, w, ls in things:
            t = ' '.join(ls)
            if len(things) > 1 or about != t: known = set(w)
            if gated and 'note' not in w and dates_.CHANGE.search(re.sub(r'[^.]*\b(?:if there (?:is|are)|funeral)\b[^.]*', ' ', t)): w, known = {'note': 'a change: read the notice', **({'at': w['date']} if 'date' in w else {})}, {'note'}  # "Bingo every Friday. No bingo on 1st January."
            if gated and TRIP.search(title) and ('weekly' in w or 'printed' in w): w, known = {'note': 'see the notice for the days'}, {'note'}  # "Deposits taken on Thursdays"
            if 'note' not in w: title = without_day(title)
            if (m := re.search(r'\bfirst (friday|saturday|sunday)\b', title, re.I)) and 'date' in w and dates_.NAMES[date.fromisoformat(w['date']).weekday()] != m[1].lower(): w, known = {'note': 'the day and the date printed do not match', 'at': w['date']}, {'note'}
            if gated:
                title = gate_.tidy(gate_.without_time(title), t)
                if w.get('note', '').startswith('a change'): title = gate_.with_its_no(title, t)
                if re.search(r'^\W*N[oO]\b|\b(?:NO|No) (?=[A-Z][A-Za-z]{3})(?!Other|OTHER|Mass|MASS|Need|NEED|Charge|CHARGE|Cost|COST|Booking|BOOKING|Entry|ENTRY)', title) and 'note' not in w: w, known = {'note': 'a change: read the notice', 'at': w.get('date') or w.get('dates', [''])[0]}, {'note'}
                if not title or gate_.refuse(title, ls, w, why == 'in the Mass list') or second and not gate_.second_look(title, t, w, turned): continue
            if 'date' in w: w['shown'] = max(date.fromisoformat(w['date']), today).isoformat()
            elif 'dates' in w: w['shown'] = w['dates'][0]
            made.append(dict(parish=key, issue=issue.isoformat(), kind=v, group=group(t, v), when=w, heading=title, time=one_time(about) if known in ({'date'}, {'dates'}, {'weekly'}, {'date', 'until'}, {'printed'}, {'monthly'}) and len(about) <= (600 if notices[0].get('rows') else 350) else '', sure=(v != 'more' or gated and 'note' not in w and bool(gate_._act(title)) and not gate_._LORE.search(title)) and not re.match(r'(?:will|which|is|are|and|or|that)\b|\W*\d[\d.:]*\s*[ap]\.?m\W*$', title, re.I) and re.search(r'[^\W\d_]{3,}', dates_bare(title)), **({'in_list': 1} if why == 'in the Mass list' else {}), lines=ls, words=keywords(t)))
            if gated and (not made[-1]['sure'] or 'until' in w and TRIP.search(about) or re.search(r'\b(?:this (?:afternoon|evening|morning)|tonight|\d+\s*(?:[ap]\.?m\.?)?\s*today)\b', about, re.I)): made[-1]['time'] = ''  # an hour without its day, or not the event's own
    return made


def build(read: dict, today: date, gated: bool = False, answers: dict | None = None) -> list[dict]:
    """read: {parish key: (newsletter date, its notices)}. gated: only what plainly names an activity (whats_on_gate.py).
    answers: {parish key: what the AI reader pointed at} (whats_on_reader.py); a newsletter without one goes by the rules alone."""
    out, by_ai = [], set()
    ordinary = {w for _, notices in read.values() for w in notices_.ordinary_words(notices)}
    for key, (issue, notices) in read.items():
        if answers and answers.get(key) is not None:
            try:
                if (made := reader_.cards(key, issue, notices, answers[key], today, ordinary)) is not None:  # None: the answer cannot be used, so the rules are asked
                    out += made
                    by_ai.add(key)
                    continue
            except Exception as error:  # noqa: BLE001 - then the rules make its cards
                print(f"::warning::What's on: the reader's answer for {key} not used: {type(error).__name__}")
        if gated:
            notices = gate_.joined(notices)
        try:
            picked = list(notices_.pick(notices, issue, ordinary))
        except Exception as error:  # noqa: BLE001 - one newsletter must not cost the others their cards
            print(f"::warning::What's on: {key} left out: {type(error).__name__}")
            continue
        for v, why, lines, _ in picked:
            if not lines or v == 'drop' and not gated: continue
            try:
                made = _cards_of(key, issue, notices, v, why, lines, today, gated)
                out += [x for c in made if (x := reader_.tidied(c, ordinary))] if gated else made
            except Exception as error:  # noqa: BLE001 - nor one notice the others in its newsletter
                print(f"::warning::What's on: a notice in {key} left out: {type(error).__name__}")
    out = _same_line(out)
    merged = []
    for c in sorted(out, key=lambda c: ('note' in c['when'], -len(' '.join(c['lines'])))):
        for k in merged:
            if k['parish'] == c['parish'] and c['parish'] in by_ai:
                continue  # "Pilates" and "Bowls" of one hall and one evening: the reader's cards have been compared already
            if same(k, c) and not (gated and _each_its_own(k, c, ordinary)) or gated and k['parish'] == c['parish'] and k['when'] == c['when'] and k['lines'] == c['lines']:  # the same line printed twice
                if c['parish'] == k['parish'] and len(k['words'] & c['words']) < 0.9 * len(c['words']):
                    continue  # the same newsletter says more about it elsewhere: its own card
                if c['parish'] != k['parish']:
                    k['also'].append(dict(parish=c['parish'], issue=c['issue'], lines=c['lines']))
                break
        else: merged.append({**c, 'also': []})
    return merged


_FROM_DAY = re.compile(rf"[\s,:~–-]+(?:(?:this|next|on|from|for|coming|every|each)\s+)*(?:the\s+)?(?:{notices_.DAY.pattern}|{notices_.R_DM.pattern}|\d{{1,2}}(?:st|nd|rd|th)\b)", re.I)


def without_day(title: str) -> str:
    """The heading up to its date, which is shown on the line below; a heading that opens with its day loses it."""
    title = re.sub(r"\s+", " ", title)[:160]
    if (m := notices_.DAY.match(title.lstrip(' •*'))) and re.search(r'\d', m[0]):
        rest = table_heading(title)
        title = rest if len(rest) >= 12 and rest[0].isupper() else title
    if (m := _FROM_DAY.search(title)) and m.start() >= 22:
        cut = re.sub(r"\s+(?:will|which|that|and|in|at|on|is|are|be|held|takes? place|will (?:be held|take place))$", "", title[:m.start()].rstrip(" ,:~–-")).strip()
        cut = re.sub(r"\s+(?:which )?(?:will (?:be held|take place|be)|takes? place|is|will)$", "", cut)
        if len(cut) >= 20:
            return cut
    return title


def table_heading(l: str) -> str:
    """What is on, without the day and time printed in front of it."""
    t = l.strip(" *•")
    for _ in range(4):
        t = re.sub(rf"^(?:{notices_.DAY.pattern}|{R_TIME.pattern})[\s.,:~–-]*", "", t, flags=re.I)
    return t[:110]


# ── Reading the week's newsletters ───────────────────────────────────────
_LETTERS = ("ti", "tt", "ft", "fi", "ff", "fl", "ffi", "tti")


def _mend(text: str, known: set[str]) -> str:
    """Joined letters a PDF font has no code for ("Glen\ufffdes"): the ones that make a word used elsewhere."""
    def word(m):
        tries = [m[0].replace("\ufffd", x) for x in _LETTERS]
        return next((t for t in tries if t.lower() in known), tries[0])
    return re.sub(r"\w*(?:\ufffd\w*)+", word, text)


def _word_set(text: str) -> set[str]:
    return set(re.findall(r"[^\W\d_]{3,}", text.lower()))


_PRINTED = re.compile(r'<(p|h3|h4)(?: id="pp-source-\d+"| class="b-(?:head|sub)")?>(.*?)</\1>', re.S)


def with_headings(page_html: str) -> list[str]:
    """A text page's paragraphs and the newsletter's own headings, in order."""
    found = (re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m[2]))).strip() for m in _PRINTED.finditer(page_html))
    return [t for t in found if t and not re.fullmatch(r"Page \d+", t)]


def parish_notices(pdf: Path, page_html: str, paragraphs: list[str], known: set[str]) -> list[dict]:
    """The PDF's own boxes when it is the newsletter on the text page; else the text page."""
    if notices_.pymupdf and pdf.is_file():
        try:
            found = notices_.pdf_notices(pdf)
        except Exception as error:  # noqa: BLE001 - a damaged PDF: the text page still has the words
            print(f"::warning::What's on: {pdf.name} not read: {type(error).__name__}")
            found = []
        printed = "".join("".join(n["lines"]) for n in found)
        unreadable = printed.count("\ufffd") > 0.03 * len(printed)  # a font whose letters have no codes at all
        for notice in found:
            notice["lines"] = [_mend(line, known) for line in notice["lines"]]
            for row in notice["rows"]:
                row["t"] = _mend(row["t"], known)
        inside, page = _word_set(" ".join(" ".join(n["lines"]) for n in found)), _word_set(" ".join(paragraphs))
        if unreadable:
            print(f"::warning::What's on: the letters in {pdf.name} cannot be read")
            if len(inside & page) > 0.5 * len(inside):
                return []  # its text page was made from the same letters
        elif len(inside) > 100 and (not page or len(inside & page) > 0.6 * len(inside)):
            return found
    heads = {html.unescape(re.sub("<[^>]+>", "", h)).strip()
             for h in re.findall(r'<h[34][^>]*class="b-(?:head|sub)"[^>]*>(.*?)</h[34]>', page_html, re.S)}
    printed = with_headings(page_html) or paragraphs
    if notices_.badly_read(printed):
        print(f"::warning::What's on: the scan of {pdf.stem} was not read well enough to use")
        return []
    return notices_.text_notices(printed, heads)


def lotto(notices: list[dict]) -> list[str]:
    """The newsletter's sentences with its lotto numbers and jackpot, or nothing. Winners' names are left out."""
    for notice in notices:
        parts = notices_.sentences(re.sub(r"(?<=[\d.!])(?=Join us)", " ", " ".join(notice["lines"])))
        drawn = [n for n, p in enumerate(parts) if re.search(r"(?<!\d)\d{1,2}(?:\s*[-,]\s*\d{1,2}){2,}", p) and not re.search(r"[ap]\.?m\b", p)]
        if drawn and any(notices_.LOTTO.search(p) for p in parts):
            money = [n for n, p in enumerate(parts) if re.search(r"\bjackpot|\bpota\b", p, re.I) and "€" in p and not re.search(r"congrat|comhgh?airdeas|winner|won by", p, re.I)]
            words = [re.sub(r"\s*(?:comhgh?a?irdeas|congratulations)\b.*", "", parts[n], flags=re.I | re.S) for n in sorted({drawn[0], *money[:1]})]
            return [w[:m.end()] if (m := re.search(r"jackpot\D{0,40}€[\d,.]*\d", w, re.I)) else w[:300] for w in words if w]
    return []


def read_site(site: Path, covered: dict, paragraphs) -> tuple[dict, dict, list]:
    """({key: (newsletter date, notices)}, {key: lotto words}, [keys whose newsletter could not be read]). covered: {key: (parish, newsletter date)}."""
    folder = {key: (site / parish["href"].lstrip("/")).parent for key, (parish, _) in covered.items()}
    pages = {key: (folder[key] / f"{key}-ocr.html").read_text(encoding="utf-8", errors="replace")
             for key in covered if (folder[key] / f"{key}-ocr.html").is_file()}
    lines = {key: [str(p) for p in paragraphs(page, fix=False)] for key, page in pages.items()}
    known = {w for rows in lines.values() for w in re.findall(r"\w{3,}", " ".join(rows).lower())}
    read, draws, unread = {}, {}, []
    for key, (_, issue) in covered.items():
        try:
            found = parish_notices(folder[key] / f"{key}.pdf", pages.get(key, ""), lines.get(key, []), known)
        except Exception as error:  # noqa: BLE001
            print(f"::warning::What's on: {key} not read: {type(error).__name__}")
            found = []
        if not found:
            unread.append(key)
            continue
        read[key] = (issue, found)
        if words := lotto(found):
            draws[key] = words
    return read, draws, unread


def as_events(cards: list[dict], covered: dict) -> tuple[list[dict], list[dict]]:
    """(dated, weekly) in the shape the broadcast page uses. Only cards whose day is certain."""
    dated, weekly = [], []
    for card in cards:
        when = card["when"]
        if not card["sure"] or "note" in when:
            continue
        sources = [dict(covered[s["parish"]][0], url=covered[s["parish"]][0]["href"], citation_label="Newsletter",
                        source=" ".join(s["lines"])) for s in [card, *card["also"]]]
        sources = list({s["url"]: s for s in reversed(sources)}.values())[::-1]  # a newsletter that says it twice is named once
        event = {"text": " ".join(card["lines"]), "parishes": sources}
        if "date" in when or "dates" in when:
            dated += [{**event, "date": date.fromisoformat(d), "text": " ".join(card.get("by_day", {}).get(d, card["lines"]))} for d in when.get("dates") or [when["shown"]]]
        elif "weekly" in when or "printed" in when and card["kind"] == "prayer":
            weekly.append(event)
    return dated, weekly


def main(site: str, today: str = "") -> int:
    import json
    sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
    import enrich_site
    day = date.fromisoformat(today) if today else date.today()
    rows = json.loads(Path("parishes/parish_status.json").read_text(encoding="utf-8"))["parishes"]
    folder = Path(site) / "parishes" / "raphoe"
    covered = {p.name[:-9]: ({"href": f"/parishes/raphoe/{p.name}"}, enrich_site.newsletter_date(rows.get(p.name[:-9]) or {}))
               for p in sorted(folder.glob("*-ocr.html"))}
    covered = {k: v for k, v in covered.items() if v[1] and not enrich_site.newsletter_problem(rows[k], day)}
    read, _, _ = read_site(Path(site), covered, enrich_site._paragraphs)
    for card in build(read, day):
        print(card["when"], "|", card["time"], "|", card["heading"], "|", card["parish"], [a["parish"] for a in card["also"]])
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
