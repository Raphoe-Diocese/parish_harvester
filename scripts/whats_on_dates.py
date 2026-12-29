"""The day of a "What's on" notice, only where the newsletter leaves no doubt (28/12/2026).

Several dates, a day that does not fit its date, or a long notice about more than one
thing gets no day at all: the page then says to read the notice.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

try:
    from scripts.whats_on_notices import CHANGE, R_TIME, day_off
except ModuleNotFoundError:  # direct script invocation
    from whats_on_notices import CHANGE, R_TIME, day_off

_M = {}
for n, names in enumerate(("jan january eanáir eanair", "feb february feabhra", "mar march márta marta", "apr april aibreán aibrean", "may bealtaine", "jun june meitheamh", "jul july iúil iuil", "aug august lúnasa lunasa",
                           "sep sept september", "oct october", "nov november samhain samhna", "dec december nollaig nollag"), 1):
    for w in names.split(): _M[w] = n
MONTH = "(?:" + "|".join(sorted(_M, key=len, reverse=True)) + ")"
_WD = {}
for n, names in enumerate(("mon monday mondays luan luain", "tue tues tuesday tuesdays máirt mairt mháirt", "wed weds wednesday wednesdays céadaoin ceadaoin céadaoine chéadaoin gceadaoin", "thu thur thurs thursday thursdays déardaoin",
                           "fri friday fridays aoine haoine", "sat saturday saturdays satharn sathairn", "sun sunday sundays domhnach domhnaigh"), 0):
    for w in names.split(): _WD[w] = n
WDW = "(?:" + "|".join(sorted(_WD, key=len, reverse=True)) + ")"
NAMES = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
ORD = r"(?:\s?(?:st|nd|rd|th|ú|adh))?"
_LINK = r"\s*(?:,|&|and|agus|or|to|till|until|go|-|–|—|/)\s*"
D1 = rf"(?:(?P<w0>{WDW})\.?,?\s+(?:the\s+)?)?(?P<d0>\d{{1,2}}){ORD}"
FULL = re.compile(rf"(?<![\w:/€£-])(?<![\d€£]\.)(?P<days>(?:(?:{WDW})\.?,?\s+(?:the\s+)?)?\d{{1,2}}{ORD}(?:(?:{_LINK}|\s+(?={WDW}\b))(?:(?:{WDW})\.?,?\s+)?(?:the\s+)?\d{{1,2}}{ORD}){{0,8}})\s*(?:,\s*)?(?:of\s+)?(?:de\s+)?(?:mhí\s+(?:na\s+)?|mí\s+(?:na\s+)?)?(?P<m>{MONTH})(?!\w)\.?,?\s*(?P<y>20\d\d)?", re.I)
MFIRST = re.compile(rf"(?:(?P<w>{WDW})\.?,?\s+)?(?<!\w)(?P<m>{MONTH})\.?\s*(?P<d>\d{{1,2}}){ORD}(?!\w|[.:]\d)(?:,?\s*(?P<y>20\d\d))?", re.I)
NUM = re.compile(r"(?<![\w.:/€£])(?P<d>\d{1,2})[./](?P<m>\d{1,2})[./](?P<y>20\d\d|\d\d)(?![\w/])")
WDD = re.compile(rf"(?<!\w)(?P<w>{WDW})\.?,?\s+(?:the\s+)?(?P<d>\d{{1,2}})\s?(?:st|nd|rd|th)(?!\w)(?!\s*(?:of\s+)?{MONTH})", re.I)
DAYS = re.compile(rf"(?<!\w){WDW}\.?,? \d{{1,2}}(?:{_LINK}{WDW}\.?,? \d{{1,2}}){{1,6}}(?![\w:.]*\d|\s*(?:[ap]\.?m|{MONTH}))", re.I)  # "Wednesday 30, Thursday 31 and Friday 1"
ONE = re.compile(rf"(?:(?P<w>{WDW})\.?,?\s+(?:the\s+)?)?(?P<d>\d{{1,2}}){ORD}", re.I)
DEADLINE = re.compile(r"(?:closing date|deadline|before|\bby|no later than|not later than|received|paid in full|deposit|increas\w+(?: to €?\d+)? (?:after|from)|early bird|book (?:by|before)|closes?|applications?.{0,30}|bookings?.{0,20}by|names (?:in|into|to)\b.{0,25}|after\b|(?<!will )return\w*)\W*(?:the |on |this |next |coming |midnight |noon |\d[\d.:]*\s?[ap]m\W*(?:on )?)*$", re.I)
UNTIL = re.compile(r"\b(?:until|till|up to|ends?(?: on)?|continues? to|runs? to|remain\w*.{0,20})\W*(?:the |and including )*$", re.I)
SINCE = re.compile(r"(?:since|held on|took place on|last|recent\w*|drawn|results?.{0,20}|week ending|weekend)\W*(?:the )?$", re.I)

def weekday(text: str) -> str:
    """The first weekday named, in English, or ''."""
    m = re.search(rf"(?<!\w)({WDW})(?!\w)", text, re.I)
    return NAMES[_WD[m[1].lower()]] if m else ''


def _date(d, m, y, issue):
    if y:
        y = int(y) if len(str(y)) == 4 else 2000 + int(y)
        try: return date(y, m, d)
        except ValueError: return None
    for y in (issue.year - 1, issue.year, issue.year + 1):
        try: f = date(y, m, d)
        except ValueError: continue
        if -60 <= (f - issue).days <= 300: return f
    return None

def in_that_week(text, issue):
    """The date of one line of a newsletter's week of Masses: "Monday 28", or "Tuesday" alone."""
    found = [f for f, _, ok in mentions(text, issue) if ok]
    if found: return found[0]
    m = re.match(rf"\W*({WDW})\b(?:\s+(\d{{1,2}})(?![\d:.]|\s*[ap]\.?m))?", text, re.I)
    if not m: return None
    days = [issue + timedelta(n) for n in range(0, 15)]
    fit = [d for d in days if d.weekday() == _WD[m[1].lower()] and (not m[2] or d.day == int(m[2]))]
    return fit[0] if fit else None


def _nearest(m, issue):
    """"Sunday 20th" with no month: the one such day within five weeks, or None."""
    fit = [f for n in range(-7, 36) if (f := issue + timedelta(n)).day == int(m['d']) and f.weekday() == _WD[m['w'].lower()]]
    return fit[0] if len(fit) == 1 else None


def mentions(text, issue):
    """Each printed day: (date, role, agrees with its weekday)."""
    out = []; taken = []
    def role(pos):
        before = text[max(0, pos - 45):pos]
        return 'deadline' if DEADLINE.search(before) else 'until' if UNTIL.search(before) else 'past' if SINCE.search(before) else ''
    for m in NUM.finditer(text):
        if 1 <= int(m['m']) <= 12 and (f := _date(int(m['d']), int(m['m']), m['y'], issue)): out.append((f, role(m.start()), True)); taken.append(m.span())
    for m in FULL.finditer(text):
        month = _M[m['m'].lower()]; days = list(ONE.finditer(m['days'])); got = []
        rng = re.search(r'\d\w*\s*(?:to|till|until|go|-|–|—)\s*(?:the\s+)?(?:\w+\s+(?:the\s+)?)?\d', m['days'], re.I)
        for d in days:
            f = _date(int(d['d']), month, m['y'], issue)
            if not f: continue
            if m['y'] and -400 < (f - issue).days < -200 and (g := _date(int(d['d']), month, None, issue)) and g >= issue:  # last year's number, printed out of habit
                got.append((g, 'range' if rng else role(m.start()), bool(d['w']) and g.weekday() == _WD[d['w'].lower()]))
                continue
            got.append((f, 'range' if rng else role(m.start()), d['w'] is None or f.weekday() == _WD[d['w'].lower()]))
        if rng and len(got) == 2 and got[0][0] > got[1][0]:  # "30th to 2nd January"
            f = got[0][0]; f = (f.replace(day=1) - timedelta(1)).replace(day=f.day); got[0] = (f, 'range', got[0][2])
        numbers = [int(d['d']) for d in days]
        if not rng and len(got) == len(days) > 1 and (drop := next((n for n in range(1, len(numbers)) if numbers[n] < numbers[n - 1] - 20), 0)):  # "30th, 31st and 1st January"
            for n in range(drop):
                last = got[n][0].replace(day=1) - timedelta(1)
                if numbers[n] <= last.day:
                    f = last.replace(day=numbers[n]); w = days[n]['w']
                    got[n] = (f, got[n][1], w is None or f.weekday() == _WD[w.lower()])
        out += got; taken.append(m.span())
    for m in MFIRST.finditer(text):
        if any(a < m.end() and m.start() < b for a, b in taken): continue
        more = re.match(rf'\s*(?:,|&|and|agus)\s*(?:(?P<w>{WDW})\.?,?\s+)?(?P<d>\d{{1,2}})(?:st|nd|rd|th)(?!\s*(?:of\s+)?{MONTH})', text[m.end():], re.I)  # "December 19th & Sunday 20th"
        if more and (f := _date(int(more['d']), _M[m['m'].lower()], m['y'], issue)): out.append((f, role(m.start()), more['w'] is None or f.weekday() == _WD[more['w'].lower()]))
        f = _date(int(m['d']), _M[m['m'].lower()], m['y'], issue)
        if f: out.append((f, role(m.start()), m['w'] is None or f.weekday() == _WD[m['w'].lower()])); taken.append(m.span())
    for m in WDD.finditer(text):
        if any(a < m.end() and m.start() < b for a, b in taken): continue
        if f := _nearest(m, issue): out.append((f, role(m.start()), True))
    for m in DAYS.finditer(text):
        if any(a < m.end() and m.start() < b for a, b in taken): continue
        got = [_nearest(d, issue) for d in ONE.finditer(m[0])]
        if all(got): out += [(f, role(m.start()), True) for f in got]
    return out

NAMED = [(re.compile(p, re.I), md) for p, md in ((r"christmas eve", (12, 24)), (r"christmas day|christmas morning", (12, 25)), (r"st\.? ?stephen.?s? day|boxing day", (12, 26)), (r"new year.?s? eve", (12, 31)), (r"new year.?s? day", (1, 1)))]
WEEKLY = re.compile(rf"\b(?:every|each|weekly|gach|achan)\b|\b(?:mon|tues|wednes|thurs|fri|satur|sun)days\b|\bon (?:a )?(?:mon|tues|wednes|thurs|fri|satur|sun)day (?:nights?|evenings?|mornings?)\b", re.I)
LINKED = re.compile(  # a weekday that is plainly the day of something regular: "every Tuesday", "Tuesdays", "Tuesday 8pm"
    rf"\b(?:every|each|gach|achan)\s+(?:\w+\s+)?({WDW})(?!\w)|(?<!\w)((?:mon|tues|wednes|thurs|fri|satur|sun)days)(?!\w)"
    rf"|(?<!\w)({WDW})(?!\w)\W{{0,4}}(?:(?:nights?|evenings?|mornings?|afternoons?|at|from|@|-|:|~)\W*){{0,3}}\d{{1,2}}(?:[:.]\d\d)?\s*(?:[ap]\.?m|i\.?n|r\.?n|noon|o.?clock|-|–|to\b)", re.I)
MONTHLY = re.compile(r"\b(first|1st|second|2nd|third|3rd|fourth|4th|last)\s+(\w+day)\s+(?:night\s+|evening\s+)?(?:(?:of|in)\s+(?:each|every|the)\s+month|monthly\b)|\b(first) (saturday|friday|sunday)\b.{0,60}\bevery month", re.I)
SOON = re.compile(r"\b(?:today|tonight|tomorrow|this (?:afternoon|evening|morning|weekend|week|coming)|this (?:\w+day)|next (?:week|weekend|\w+day)|anocht|inniu)\b", re.I)

_WHAT = re.compile(r"\b(bingo|quiz|badminton|bowls|crochet|knitting|danc\w+|yoga|pilates|zumba|darts|whist|choir|adoration|exposition|confessions?|rosary|football|art|crafts?|toddlers?|lunch|aerobics?|carols?|bazaar|fair|fayre|market|concert|party|ultreya|cursillo|retreat|pilgrimage|draw|a\.?g\.?m|mass|baptisms?|workshop|exhibition|panto\w*|musical|santa\w*|tournament|communions?|confirmations?|graveyards?|novena|cenacle|legion|reflection|raffle)\b", re.I)
_ASIDE = re.compile(r"\b(?:after|before|following)\b[^.;]{0,22}\bmass|confessions? (?:is |are )?(?:available|on request|upon)", re.I)  # "Rosary after the 7 pm Mass"
_ALIKE = {'fayr': 'fair', 'expo': 'ador', 'comm': 'mass'}


def different_things(text, days):
    """Do the days belong to different things? "Crochet is on a Wednesday. Badminton is on a Monday." The last thing named before each day tells."""
    if len(days) < 2:
        return False
    named = set()
    for m in re.finditer(rf"(?<!\w)(?:{WDW}|\d{{1,2}}{ORD}\s+(?:of\s+)?{MONTH}|{MONTH}\s+\d{{1,2}}{ORD})(?!\w)", text, re.I):
        if before := [w[1].lower().replace('.', '')[:4] for w in _WHAT.finditer(text[:m.start()]) if not _ASIDE.search(text[max(0, w.start() - 30):w.end() + 12])]:
            named.add(_ALIKE.get(before[-1], before[-1]))
    return len(named) > 1


def first_day(text: str) -> int:
    """Where the first printed date starts, or -1."""
    return min((m.start() for rx in (NUM, FULL, MFIRST) for m in rx.finditer(text)), default=-1)


def _season_over(text: str, today: date) -> bool:
    """"Every Sunday in Advent", "each evening of October": finished with its season."""
    if re.search(r"\b(?:(?:in|of|during|throughout|for) (?:the season of )?advent|(?:before|until|up to|coming to) christmas)\b", text, re.I) and (today.month, today.day) >= (12, 25) or today.month == 1 and re.search(r"\bof advent\b", text, re.I):
        return True
    months = {_M[m[1].lower()] for m in re.finditer(rf"\b(?:in|of|during|throughout|for)\s+(?:the month of\s+)?({MONTH})\b(?!\s*(?:\d|and|&|to|-|–))", text, re.I)}
    return bool(months) and all((today.month - n) % 12 in (1, 2, 3) for n in months)


def when(text, issue, today, scan=False, strict=False):
    """{'date'|'dates'|'until'|'weekly'|'monthly'|'note', 'at': day to sort by, 'days': all it names} or None when it is over."""
    text = day_off(re.sub(r'(?<=[a-záéíóú])- (?=[a-záéíóú])', '', text))
    text = re.sub(rf"\b({WDW}) \((\d{{1,2}}{ORD} {MONTH})\)", r"\1 \2", text, flags=re.I)  # "Wednesday (30 December)"
    text = re.sub(rf"\b({WDW}) (?:morning|afternoon|evening|night),? (?=(?:the )?\d{{1,2}}(?:st|nd|rd|th)|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{{1,2}}(?:st|nd|rd|th))", r"\1 ", text, flags=re.I)  # "Sunday afternoon 3rd January"
    found = mentions(text, issue)
    bare = text  # what is left when the printed dates are taken out
    for rx in (NUM, FULL, MFIRST, WDD, DAYS): bare = rx.sub(' ', bare)
    loose = sorted({_WD[w.lower()] for w in re.findall(rf"(?<!\w)({WDW})(?!\w)", bare, re.I)})
    named = [NAMES[n] for n in loose]
    regular = bool(WEEKLY.search(bare))
    runs = re.search(rf'\b({WDW})\b(?:\s*\d[\d.:]*\s*(?:[ap]\.?m\.?)?)?\s*(?:to|-|–)\s*({WDW})\b', bare, re.I)
    if runs and (a := _WD[runs[1].lower()]) != (b := _WD[runs[2].lower()]):
        named = [NAMES[n] for n in sorted(set(loose) | {(a + k) % 7 for k in range((b - a) % 7 + 1)})]
    if re.search(r'open to ideas|options could be considered', text, re.I): return {'note': 'see the notice for the days'}  # only being talked about
    if CHANGE.search(re.sub(r'[^.]*\b(?:if there (?:is|are)|funeral)\b[^.]*', ' ', text)): return {'note': 'a change: read the notice'} if not found or max(f for f, *_ in found) >= today else ({'note': 'a change: read the notice'} if regular else None)
    ahead = sorted({f for f, r, _ in found if r != 'deadline' and f >= today})
    m = MONTHLY.search(text)
    if not m and not ahead and re.search(rf'\b(?:1st|2nd|3rd|4th|first|second|third|fourth|last)\b(?:\s*(?:&|and)\s*\w+)?\s+(?:weekends?|{WDW})\b', bare, re.I): return {'note': 'see the notice for the days'}
    if m and (len(loose) > 1 or re.search(r'\b(?:first|1st|second|2nd|third|3rd|fourth|4th)\s*(?:&|and|,|/)\s*(?:the\s+)?(?:second|2nd|third|3rd|fourth|4th|last)\b', text, re.I)): return {'note': 'see the notice for the days'}
    if m: return {'monthly': (m[1] or m[3]).lower() + ' ' + (m[2] or m[4]).lower()}
    if strict and found and not ahead and not regular and not any(r == 'deadline' for _, r, _ in found): return None
    if strict and len(ahead) == 1 and (ahead[0] - issue).days > 240 and not re.search(r'20\d\d', text) and not loose and not re.search(rf'{WDW}\W+(?:the\s+)?\d', text, re.I): return None  # "the 4th October" was last October
    if found and not ahead and not (loose and R_TIME.search(bare)):
        if any(r == 'deadline' and f >= today for f, r, _ in found): return {'note': 'only a closing date is printed'}
        return None
    if any(not ok for f, _, ok in found if f >= today - timedelta(60)):
        return {'note': 'the day and the date printed do not match', **({'at': ahead[0].isoformat()} if ahead else {})}
    linked = {_WD[w.lower()] for m in LINKED.finditer(bare) for w in m.groups() if w}
    if not runs: named = [NAMES[n] for n in loose] if linked >= set(loose) else []
    times = len({re.sub(r'\W', '', x[0].lower()) for x in R_TIME.finditer(text)})
    many = len(text) > (350 if scan else 900) or len(ahead) > (5 if len(text) < 300 else 3) or (times > 4 and len(text) > 500) or (len(ahead) > 1 and len(text) > 450) or bool(ahead and loose and (linked or set(loose) - {f.weekday() for f in ahead}))
    ranges = sorted({f for f, r, _ in found if r == 'range'})
    until = max((f for f, r, _ in found if r == 'until'), default=None)
    if until and until < today and not ahead and not re.search(r"\b(?:no|not|n[’']t|closed|break|cancel\w*|holidays?|suspended)\b[^.;]{0,70}\b(?:until|till|up to)\b", text, re.I): return None  # "every Tuesday until 15th December"; "no bowls until 4th January" is on again
    left = text
    for rx in (NUM, FULL, MFIRST): left = rx.sub(' ', left)
    if ahead and any(not _nearest(m, issue) for m in WDD.finditer(left)): many = True  # one more day we cannot place
    if len(ahead) > 1 and (ahead[-1] - ahead[0]).days > 100 and not re.search(r'communion|confirmation|graveyard|cemeter|graves|until|till', text, re.I): many = True  # two different things
    if len(ahead) > 1 and re.search(r'\bmass times?\b', text, re.I): many = True  # the heading of a Mass list, not the days of the event
    if until and len(ahead) == 2 and ahead[1] == until and set(loose) <= {ahead[0].weekday()} and len(text) <= 900 and len({f for f, *_ in found}) == 2: return {'date': ahead[0].isoformat(), 'until': until.isoformat()}  # "Tuesday evenings, beginning on 26th January until 16th March"
    if len(ahead) == 1 and len(found) == 1 and set(loose) == {ahead[0].weekday()} and len(text) <= 350 and re.search(r'\b(?:resum\w+|re-?commenc\w+|start(?:s|ing)?|begin\w*|commenc\w+|returns?|back)\b[^.]{0,40}$', text[:first_day(text)] if first_day(text) > 0 else '', re.I): return {'date': ahead[0].isoformat()}  # "Bingo every Wednesday, resumes on 6th January"
    if ahead and (many or scan and len(ahead) > 1): return {'note': 'several dates', 'at': ahead[0].isoformat(), 'days': [f.isoformat() for f in ahead]}
    if until and until >= today and ahead == [until]:
        before = [f for f, r, _ in found if f < until and r in ('', 'range')]
        return {'date': (min(before) if before else today).isoformat(), 'until': until.isoformat()}
    if len(ahead) == 2 and re.search(rf'{MONTH}\.?,?\s*(?:20\d\d)?\s*(?:to|until|till|-|–)\s*(?:{WDW}\s+)?(?:the\s+)?\d{{1,2}}{ORD}\s*(?:of\s+)?{MONTH}', text, re.I): return {'date': ahead[0].isoformat(), 'until': ahead[1].isoformat()}
    if ahead and ranges and len(ranges) == 2 and set(ahead) <= set(ranges): return {'date': ranges[0].isoformat(), 'until': ranges[1].isoformat()}
    run = re.search(rf'\d{{1,2}}{ORD}\s*(?:of\s+)?{MONTH}\.?,?\s*(?:20\d\d)?\s*(?:to|until|till|-|–)\s*(?:{WDW}\s+)?(?:the\s+)?\d{{1,2}}{ORD}\s*(?:of\s+)?{MONTH}', text, re.I)
    if len(ahead) == 1 and run and (began := [f for f, *_ in found if f < today]) and len({f for f, *_ in found}) == 2: return {'date': max(began).isoformat(), 'until': ahead[0].isoformat()}  # "16th November to 30th November", under way
    if len(ahead) == 1: return {'date': ahead[0].isoformat()}
    if ahead: return {'dates': [f.isoformat() for f in ahead]} if not ranges else {'note': 'several dates', 'at': ahead[0].isoformat(), 'days': [f.isoformat() for f in ahead]}
    named_days = [f for rx, (mo, da) in NAMED if rx.search(text) for f in [_date(da, mo, None, issue)] if f]
    if not found and named_days and max(named_days) < today and not regular: return None
    if not found and not loose and not regular and len(set(named_days)) == 1 and named_days[0] >= today and R_TIME.search(text) and times == 1: return {'date': named_days[0].isoformat()}  # "New Year's Day Dip at 1pm"
    if strict and issue < today and re.search(r'\b(?:today|tonight|this (?:afternoon|evening|morning)|anocht|inniu)\b', text, re.I) and not regular: return None
    if SOON.search(text) and not regular: return {'note': 'this week, see the notice'} if (today - issue).days < 6 else None
    # a bare weekday means that newsletter's own week, unless it is a thing that is on every week
    lasting = regular or re.search(r'\b(?:adoration|exposition|devotions|legion of mary|adhradh|paidr[ií]n)\b', text, re.I)
    if (today - issue).days >= 7 and not lasting: return None
    if loose and not named: return {'note': 'see the notice for the days'}
    if scan and len(text) > 350: return {'note': 'see the notice for the days'}
    if named and _season_over(text, today): return None
    if named and regular: return {'weekly': named}
    if named and R_TIME.search(bare): return {'printed': named}
    return {'note': 'no day worked out'}
