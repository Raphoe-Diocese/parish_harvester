"""The notices in a parish newsletter, and which of them are clearly not events (28/12/2026).

Free: no AI reads anything. A newsletter PDF keeps every notice in its own box, so the
boxes are used as they stand. A scanned newsletter is cut at its headings instead.
What is clearly not an event is taken out (Mass lists, deaths, collections, rotas, lotto
results, jobs, office hours, support groups); whatever is left is kept in the newsletter's
own words. When in doubt a notice is kept, marked "more".

Used by scripts/whats_on_cards.py. Marked against five hand-read weeks: notes/WHATS_ON.md.
"""
from __future__ import annotations

import re

try:
    import pymupdf
except ImportError:  # the text page is read instead
    pymupdf = None
BOLD = re.compile(r'bold|black|demi|heavy', re.I)

WDX = r'(?:(?:mon|tues|wednes|thurs|fri|satur|sun)days?|mon|tues?|weds?|thu(?:rs?)?|fri|sat|sun)'
IWD = r'(?:d[ée] (?:luain|m[áa]irt|c[ée]adaoin|h?aoine|sathairn|satharn|domhnaigh)|d[ée]ardaoin|diardaoin|(?:(?:oíche|gach|achan) )?(?:luan|luain|mh?[áa]irt|ch?[ée]adaoine?|h?aoine|sh?atha(?:i)?rn|dh?omhnaigh|domhnach))'
MON = r'(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|ean[áa]ir|feabhra|m[áa]rta|aibre[áa]n|bealtaine|meitheamh|i[úu]il|l[úu]nasa|me[áa]n f[óo]mhair|deireadh f[óo]mhair|samhain|mh?[íi] na samhna|nollaig|nollag)'
R_WD = re.compile(rf'\b{WDX}\b|\b{IWD}\b', re.I)
R_DM = re.compile(rf'\b\d{{1,2}}\s*(?:st|nd|rd|th|ú|adh)?\.?\s*(?:of\s+)?(?:[-–&,/]\s*\d{{1,2}}\s*(?:st|nd|rd|th|ú)?\s*)*{MON}\b|\b{MON}\.?\s*\d{{1,2}}(?:st|nd|rd|th)?\b|\b{MON}\s+20\d\d\b|\b{MON}\s+\d{{1,2}}ú?|(?<![\d€.])\d{{1,2}}[/.]\d{{1,2}}[/.](?:20)?\d\d\b', re.I)
R_TIME = re.compile(r'(?<![\d€£.,])(?:[01]?\d|2[0-3])(?:[:.][0-5]\d)?\s*(?:a\.?\s?m\b|p\.?\s?m\b|noon|midnight|o.?clock|i\.\s?n\b\.?|r\.\s?n\b\.?)|(?<![\d€£.,/])(?:[01]?\d|2[0-3])[:.][0-5]\d(?!\d|%|\s*(?:euro|km))|\b12 noon\b', re.I)
R_SOON = re.compile(r'\b(?:tonight|tomorrow|this (?:afternoon|evening|morning|weekend|week)|next (?:week|weekend|month)|weekly|every (?:week|month|night|day)|daily|anocht|amárach|st\.? stephen.?s day|new year.?s (?:eve|day)|christmas (?:eve|day)|good friday|easter (?:sunday|monday)|until further notice)\b', re.I)

# joined letters that some PDF fonts give a wrong code for
_JOINED = {'Ɵ': 'ti', 'Ʃ': 'tt', 'Į': 'fi', 'ī': 'ff', 'Ō': 'ft', 'ĸ': 'ffi', 'Þ': 'fi', 'Ý': 'fy', 'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬀ': 'ff', 'ﬃ': 'ffi', 'ﬄ': 'ffl',
           '\u00ad': '', '\uf0b7': '• ', '\uf0a8': '• ', '\uf0de': ' ', '\u2011': '-'}
def _spaced_time(m):
    before = m.string[:m.start()].rstrip()
    return m[0] if re.search(rf'(?:{WDX}|{MON}|the)\W*$', before, re.I) else f'{m[1]}.{m[2]}'


def clean(t):
    if re.search(r'[\u4e00-\u9fff]{2}', t):  # two plain letters stored as one far-eastern one
        t = ''.join(chr(ord(c) >> 8) + chr(ord(c) & 255) if ord(c) > 0x1fff and 31 < ord(c) >> 8 < 127 and 31 < ord(c) & 255 < 127 and c not in '–—‘’“”•…€' else c for c in t)
    t = ''.join(_JOINED.get(c, c) for c in t)
    t = re.sub(r'[\uf000-\uf0ff]', '• ', t)  # the bullets of a symbol font
    t = re.sub(r'\s+', ' ', re.sub(r'[\x00-\x1f\x7f-\x9f]', ' ', t)).strip()
    t = re.sub(r'(?<![\d.:€] )(?<![\d.:€])1 ([0-2])(?=\s?(?:[ap]\.?m\b|noon))', r'1\1', t)  # "(1 1am)"
    t = re.sub(rf'(?<![\w.:€£/] )(?<![\w.:€£/-])(1?\d) ([0-5][05])(?=\s?[ap]\.?m\b)', _spaced_time, t)  # "7 30pm"
    return re.sub(r'(?<!\d)(\d{1,2}([:.])) ([0-5]\d)(?=\s*(?:[ap]\.?m|i\.?n|r\.?n|–|-))', r'\1\3', t)  # "9: 00 am"

def _drop_guessed_spaces(line):
    """Where a newsletter has its own spaces, the ones guessed from narrow gaps inside words are dropped."""
    chars = [(c, span) for span in line['spans'] for c in span['chars']]
    for n, (c, span) in enumerate(chars[1:-1], 1):
        if c['c'] == ' ' and c.get('synthetic') and chars[n + 1][0]['bbox'][0] - chars[n - 1][0]['bbox'][2] < 0.6 * span['size']:
            c['c'] = ''


def _lines(page):
    out = []
    raw = page.get_text('rawdict', flags=pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_PRESERVE_LIGATURES)['blocks']
    every = [c for b in raw if not b['type'] for l in b['lines'] for s in l['spans'] for c in s['chars']]
    own = sum(c['c'] == ' ' and not c.get('synthetic') for c in every)
    loose = own > 0.05 * len(every)
    for b in raw:
        if b['type']:
            continue
        rows = []
        for l in b['lines']:
            if loose:
                _drop_guessed_spaces(l)
            for s in l['spans']:
                s['text'] = ''.join(c['c'] for c in s['chars'])
            spans = [s for s in l['spans'] if s['text'].strip()]
            t = clean(''.join(s['text'] for s in l['spans']))
            if not t:
                continue
            isb = [bool(s['flags'] & 16 or BOLD.search(s['font'])) for s in spans]
            x0, y0, x1, y1 = l['bbox']
            rows.append(dict(t=t, x0=x0, y0=y0, x1=x1, y1=y1, size=max(s['size'] for s in spans), bold=isb[0], allb=all(isb)))
        if rows:
            out.append(rows)
    return out

_CAPS = re.compile(r"^[\W\d]*((?:[A-ZÁÉÍÓÚ][A-ZÁÉÍÓÚ’'&.\-]+[\s:,~–-]*){2,}|[A-ZÁÉÍÓÚ]{7,})")
def caps_start(t):
    m = _CAPS.match(t)
    return bool(m and len(re.sub(r'[^A-ZÁÉÍÓÚ]', '', m[0])) >= 7 and not R_WD.match(t))

def _same_row(a, b):
    return min(a['y1'], b['y1']) - max(a['y0'], b['y0']) > 0.6 * min(a['y1'] - a['y0'], b['y1'] - b['y0'])

VENUE = re.compile(r"\b(?:cent(?:re|er)|hall|halla|ionad|club|áislann|house|cdp|shed|facebook|phone|tel|call us|timetable|classes)\b", re.I)
def starts_new(cur, prev, row, left, right, after=None):
    """Inside one block of print, is this line the start of another notice?"""
    sofar = ' '.join(r['t'] for r in cur)
    if len(sofar) < (45 if re.search(r'welcome\.$', sofar, re.I) and re.match(r'[A-Z][^.:]{8,50}: ', row['t']) else 60) or caps_start(prev['t']) and len(prev['t']) < 60:
        return False
    if all(re.match(rf'\W*[^:]{{3,45}}:\s*(?:{WDX})\b', r['t'], re.I) for r in (prev, row)):
        return False  # "Old Leck Graveyard: Sunday 11th July", one of a list
    ended = bool(re.search(r'[.!?)…]\W*$', prev['t'])) or prev['x1'] < right - 0.18 * (right - left)
    ended = ended or bool(row['bold'] and not prev['bold'] and after and not after['bold'] and row['x1'] - row['x0'] < 0.5 * (right - left) and re.fullmatch(r'[A-Z][^\d.:]{5,40}', row['t']))
    if not ended or re.match(r'[a-z(&€]', row['t']) or re.search(r'(?:\b(?:the|and|on|at|in|of|for|with|to|from|a|&)|,)$', prev['t'], re.I):
        return False
    bare = R_WD.search(row['t'][:60]) and not R_DM.search(row['t'][:60])
    if bare and (VENUE.search(cur[0]['t']) or R_WD.match(row['t'])):
        return False  # one more line of a centre's weekly list
    if re.match(r'\W*(?:EARLY|PLEASE|ALL|EVERYONE|TICKETS?|ADMISSION|DOORS|STARTING|START|NOTE|CLOSING|CONTACT|FREE|BOOKING|LIMITED|MUSIC|FURTHER|FOR|TO|COST)\b', row['t']):
        return False
    if caps_start(row['t']) and re.search(r'[.!?)…\d]\W*$|[a-z]$', prev['t']):
        return True
    gap = row['y0'] - prev['y1']
    steps = sorted(q['y0'] - p['y1'] for p, q in zip(cur, cur[1:]) if q['y0'] > p['y0'])
    if steps and gap > steps[len(steps) // 2] + 0.45 * row['size']:
        return True
    label = re.match(r"[^.:!?]{3,60}(?::| ~ | – | - )", row['t'])
    return bool(row['bold'] and not (cur[0]['allb'] and row['allb'] and prev['allb']) and (label or not prev['bold'] or row['allb'] and not prev['allb']) and not re.match(r'\W*(?:\d(?!\w* anniv)|tel|phone|contact|email|please)', row['t'], re.I))

_DATE_ROW = re.compile(rf'\W*{WDX}\.?,? (?:the )?\d{{1,2}}(?:st|nd|rd|th)? (?:of )?{MON}\W', re.I)
_CLOSED = re.compile(r'\b(?:All|Everyone)(?: (?:are|is))?(?: (?:very|most))? welcome(?: [a-z ]{3,24})?[.!]\s+(?=[A-ZÁÉÍÓÚ])')


def two_in_one(text):
    """"... All are welcome. There are over seventy cribs ...": two notices printed as one paragraph."""
    for m in _CLOSED.finditer(text):
        a, b = text[:m.end()].strip(), text[m.end():]
        if all(len(x) > 120 and STRONG.search(x) and R_DM.search(x) for x in (a, b)):
            return [a, b]
    return []


def labelled(rows):
    """"Easter Sunday: / 28th March / Graveyard Sunday: / 4th July": each label with its own date."""
    at = [n for n, (r, q) in enumerate(zip(rows, rows[1:])) if r['bold'] and not q['bold'] and len(r['t']) < 45 and len(q['t']) < 45 and not re.search(r'\d', r['t']) and R_DM.search(q['t'])]
    if len(at) < 2:
        return [rows]
    cuts = [0, *at[1:], len(rows)]
    return [rows[a:b] for a, b in zip(cuts, cuts[1:])]


def pdf_notices(path) -> list[dict]:
    """Every box of print in the PDF, in reading order."""
    notices = []
    pymupdf.TOOLS.mupdf_display_errors(False)
    doc = pymupdf.open(path)
    for pno, page in enumerate(doc):
        blocks = []
        for rows in _lines(page):
            # a block holding several notices: cut where a new one plainly starts
            right = max(r['x1'] for r in rows); left = min(r['x0'] for r in rows)
            cur = [rows[0]]
            for prev, row, after in zip(rows, rows[1:], [*rows[2:], None]):
                if not _same_row(prev, row) and starts_new(cur, prev, row, left, right, after):
                    blocks.append(cur); cur = [row]
                else:
                    cur.append(row)
            blocks.append(cur)
        blocks = [part for b in blocks for part in labelled(b)]
        every_row = [r for b in blocks for r in b]
        rules = ruled_lines(page)
        def box(b):
            return min(r['x0'] for r in b), min(r['y0'] for r in b), max(r['x1'] for r in b), max(r['y1'] for r in b)
        items = [dict(rows=b, box=box(b)) for b in blocks]
        W = page.rect.width
        ones = sorted((i['box'] for i in items if len(i['rows']) == 1), key=lambda x: x[1])
        steps = sorted(q[1] - p[3] for p, q in zip(ones, ones[1:]) if abs(p[0] - q[0]) < 3 and 0 <= q[1] - p[3] < 40)
        lead = steps[len(steps) // 3] if len(steps) > 8 and len(steps) > 0.4 * len(items) else 0  # a page set line by line
        # join a block to the one straight above it when it plainly carries on
        items.sort(key=lambda i: i['box'][1])
        joined = True
        while joined:
            joined = False
            for a in items:
                below = [b for b in items if b is not a and b['box'][1] >= a['box'][3] - 4
                         and min(a['box'][2], b['box'][2]) - max(a['box'][0], b['box'][0]) > 0.5 * min(a['box'][2] - a['box'][0], b['box'][2] - b['box'][0])]
                if not below:
                    continue
                near = min(i['box'][1] for i in below)
                cut_short = re.search(r'\b(?:the|in|on|at|of|for|with|to|from|a|and)$', a['rows'][-1]['t'], re.I)
                b = min((i for i in below if i['box'][1] < near + 1.2 * a['rows'][-1]['size']), key=lambda i: (abs(i['box'][0] - a['box'][0]) > 25 and not cut_short, i['box'][1]))
                gap = b['box'][1] - a['box'][3]
                size = a['rows'][-1]['size']
                at, bt = ' '.join(r['t'] for r in a['rows']), ' '.join(r['t'] for r in b['rows'])
                rows_on = gap < 0.8 * size and re.match(rf'(?:{WDX})\b', bt, re.I) and any(re.match(rf'(?:{WDX})\b', r['t'], re.I) for r in a['rows']) and PRAYER.search(at) and len(bt) < 90
                rows_on = rows_on or gap < 1.6 * size and bt.startswith('•') and '•' in at
                rows_on = rows_on or gap < 0.8 * size and _DATE_ROW.match(a['rows'][-1]['t']) and _DATE_ROW.match(bt) and STRONG.search(at) and abs(b['box'][0] - a['rows'][-1]['x0']) < 5
                rows_on = rows_on or gap < 0.8 * size and len(bt) < 90 and re.match(r'\W*(?:first (?:holy )?)?(?:communion|confirmation)', at, re.I) and re.match(r'(?:gael)?scoil\b|st\b.{3,30}\b(?:n\.?s\b|school)', bt, re.I) and R_DM.search(bt)
                runs_on = rows_on or not re.search(r'[.!?:]\W*$', at) and (re.match(r'[a-z(&€]', bt) or re.match(r'\d', bt) and not caps_start(bt) and not b['rows'][0]['bold'] or re.search(r'(?:\b(?:the|and|on|at|in|of|for|with|to|from|a|&)|,)$', at, re.I))
                runs_on = runs_on or bool(re.search(r'[ap]\.m\.$', at) and re.match(r'(?:and|or|to|from|at|in|on|until)\b', bt, re.I))
                runs_on = runs_on or bool(re.search(r'\d(?:st|nd|rd|th)$', at) and re.match(rf'{MON}\b', bt, re.I))
                heading = len(at) <= 70 and not re.search(r'[.!?]$', at) and (a['rows'][0]['bold'] or caps_start(at)) and not (R_TIME.search(at) and R_WD.search(at))
                if re.match(r'\W*(?:STARTING TIME|EARLY BOOKING|DOORS|ADMISSION|TICKETS)\b', bt) and gap < 1.6 * size: runs_on = True
                tight = gap < 0.25 * size and not b['rows'][0]['bold'] and not caps_start(bt) and a['rows'][0]['bold'] and not re.search(r'[.!?]\W*$', at)
                if (gap < max(1.0 * size, 1.15 * lead) and runs_on) or (lead and gap <= 1.15 * lead and not b['rows'][0]['bold'] and not caps_start(bt)) or (gap < 1.3 * size and heading and len(bt) > 15 and not caps_start(bt)) or tight:
                    if len(at) + len(bt) > 2500:
                        continue
                    a['rows'] += b['rows']; a['box'] = box(a['rows']); items.remove(b); joined = True
                    break
        # columns, left to right, then down
        edges = sorted(i['box'][0] for i in items if i['box'][2] - i['box'][0] > 0.12 * W)
        cols = []
        for e in edges:
            if not cols or e - cols[-1][-1] > 0.1 * W:
                cols.append([e])
            else:
                cols[-1].append(e)
        starts = [c[0] for c in cols] or [0]
        def col(i):
            return max([n for n, s in enumerate(starts) if s <= i['box'][0] + 12] or [0])
        for i in sorted(items, key=lambda i: (col(i), i['box'][1])):
            lines = []
            for r in i['rows']:
                if lines and _same_row(prev, r):
                    lines[-1] += ' ' + r['t']
                else:
                    lines.append(r['t'])
                prev = r
            for part in ([[x] for x in two_in_one(' '.join(lines))] or [lines]):
                notices.append(dict(page=pno + 1, lines=part, bold=i['rows'][0]['bold'], rows=i['rows'], every=every_row, rules=rules))
    return notices

def text_lines(paras, heads=()):
    """A scanned newsletter's text page, cut so that every sentence has its own line."""
    split = r'(?<=[a-záéíóú\d)][.!?])(?<!\bSt\.)(?<!\bFr\.)(?<!\bSr\.)(?<!\bDr\.)(?<!\bCo\.)(?<!\bMr\.)(?<!\bMrs\.)(?<!\bRev\.)(?<!\bBr\.)(?<!\bNo\.) (?=(?:[A-ZÁÉÍÓÚ]{2,}[\w’\'.,&-]*\s+){2,}|[A-ZÁÉÍÓÚ“"][a-záéíóú’\']+\s)'
    out = []
    for p in paras:
        for n, q in enumerate(re.split(split, clean(p)) if len(p) > 60 else [clean(p)]):
            if q: out.append((q, n == 0 and (p in heads)))
    return out

# ---------------------------------------------------------------- what is not an event
EVENT = re.compile(r"""\b(bingo|quiz\w*|concerts?|recitals?|musical|panto\w*|drama|theatre|carols?|car[uú][ií]?l|fairs?|fayre|markets?|bazaar|car\s?boot|jumble|(?:bake|cake|plant|book|table\s?top|jumble|box|agricultural|show)\s+sales?|bakes?|santa|grotto
 |switch(?:ing)?[\s-]?on|lights|dance|dancing|c[eé]il[ií]\w*|ceilidh|music|singing|singers|social|disco|zumba|yoga|pilates|bowls|bowling|darts|badminton|cards?\s+(?:night|drive|game|evening)|whist|fifteens
 |coffee|tea|breakfast|lunch(?:eon)?|dinner|supper|barbecue|bbq|walk|run|\d{1,2}k|cycle|swim|marathon|hike|climb|tractor|vintage|truck|rally|tournament|match|blitz|race\s?night|races|show|toyshow|exhibition|display|cribs?|nativity|play|open\s+(?:day|night|evening)|festival|f[eé]ile|parade|gala
 |class(?:es)?|(?<!golf\s)courses?|workshops?|training|programme|talks?|lecture|seminar|webinar|conference|information\s+(?:day|evening|night|session)|clinic|screening|blood\s+donor|first\s+aid|defibrillator|cpr|meet(?:s|ing|ings|up)?|a\.?g\.?m\.?|shed|active\s+age\w*|active\s+retire\w*|toddlers?|playgroup|youth|young\s+at\s+heart|senior\s+citizens?|seniors|day\s+centre|ladies|i\.?c\.?a|club|group|book\s+(?:signing|launch)|launch\w*|art|crafts?|knitting|crochet|choir|registration
 |pilgrimages?|bus|coach|retreat|novena|mission|vigil|adoration|exposition|holy\s+hour|rosary|devotions?|divine\s+mercy|prayers?|taiz[eé]|alpha|cursillo|ultreya|legion|cenacle|charismatic|healing|blessing|relics?|remembrance|graveyards?|cemeter(?:y|ies)|services?|procession|stations|lough\s+derg|knock|lourdes|medjugorje|fatima|witness|reflection|celebrat\w+|events?|fundrais\w*|raffle|draw|gathering|reunion|ceremony|party|hooley|swap
 |aer[oó]b\w+|rang(?:anna)?|c[uú]rsa|ceolchoirm|ceol|comhr[aá]|cruinni[uú]|oilithreacht|adhradh|paidr[ií]n|margadh|aonach|si[uú]l[oó]id|seisi[uú]n|oscailt|dr[aá]ma[ií]?|seirbh[ií]s|c[oó]isir|tae|all\s+welcome|everyone\s+(?:is\s+)?welcome|f[aá]ilte\s+roimh\w*|join\s+us|come\s+along|admission|tickets?|will\s+(?:be\s+held|take\s+place)|takes\s+place|resum\w+|start(?:s|ing)?\s+back)\b""", re.I | re.X)
R_IN = re.compile(rf'\b(?:in|during|for the month of|early|late|mid)[ -](?:{MON})\b', re.I)
DATED = lambda t: bool(R_WD.search(t) or R_DM.search(t) or R_TIME.search(t) or R_SOON.search(t) or R_IN.search(t))

MASSWORD = r"(?:mass(?:es)?|aifreann|r\.?\s?i\.?\s?p\b\.?|anniversar(?:y|ies)|months?.?s? mind|birthday remembrance|intentions?|pro populo|people of the parish|deceased|dec\.|vigil|baptisms?|baisteadh|confessions?|faoistin|(?:first|second|third|fourth) sunday|feast|solemnity|saints?|st\.|ss\.|private|holy souls)"
R_MASS = re.compile(rf'\b{MASSWORD}(?!\w)', re.I)
_JOIN_WORDS = {'and', 'agus', 'nee', 'née', 'jnr', 'snr', 'family', 'families', 'the', 'of', 'members', 'formerly', '&', '-', '–', ',', '•', '*', 'na', 'an', 'a', 'mc'}
def only_names(line):
    """Nothing but people and townlands: every word starts with a capital or joins two that do."""
    words = R_TIME.sub(' ', re.sub(r'\([^)]*\)', ' ', line)).split()
    return all(w.lower().strip('.,;') in _JOIN_WORDS or w[:1].isupper() or not re.search(r'[a-záéíóú]', w) for w in words)
_PLACE = re.compile(r"\b(?:church|chapel|hall|hotel|halla|teach|cent(?:re|er)|ionad|club|school|scoil|n\.?s\.?|oratory|cathedral|friary|abbey|museum|library|theatre|bar|house|caf[eé]|grotto|cemetery|graveyard|park|grounds?|rooms?)\b", re.I)
def people(x):
    """"Mary Boyle, Main Street.": somebody's name and townland, not a place where something is on."""
    return bool(',' in x and 3 <= len(x.split()) <= 14 and only_names(x) and not DATED(x) and not EVENT.search(x) and not _PLACE.search(x) and not re.search(r'[A-ZÁÉÍÓÚ]{4,}|\d|:', x))
PRAYER = re.compile(r"\b(adoration|exposition|holy hour|devotions?|rosary|prayer (?:group|meeting|service|evening)s?|legion of mary|cenacle|carols?|healing|peregrine|blessing of|benediction|taiz[eé]|remembrance (?:service|mass)|service of|carol service|stations of|divine mercy|chaplet|novena|adhradh|paidr[ií]n|taispe[aá]int)\b", re.I)
SUPPORT = re.compile(r"(?i:\b(?:alcoholics|narcotics|gamblers|overeaters) ?anonymous\b|\bal-?anon\b|\b(?:bereavement |cancer |carers.? )?support groups?\b)|\bA\.?\s?A\b\.?(?=.{0,40}[Mm]eeting|.{0,20}LOCAL|.{0,20}MEETING)")
PARISH_GROUP = re.compile(r"\b(?:liturgy (?:group|team|committee)|pastoral (?:council|team)|finance (?:council|committee)|sacristans?|altar (?:servers?|society)|(?:eucharistic )?ministers? (?:of|for)|parish council|readers? (?:for|rota)|rota)\b", re.I)
LOTTO = re.compile(r"\b(?:lotto|s?lotto|jackpot|numbers drawn|winning numbers|match(?:ed)? \d|no winner|crannch[uü]r|torthaí|uimhreacha|next draw|draw (?:results?|winners?)|no winners?|winners?(?=.{0,25}(?:€|:|\bwere\b|\bwas\b|of (?:the|this)|(?:this|last) week)))\b", re.I)
NOT = [(n, re.compile(p, re.I | re.S)) for n, p in [
    ('newsletter deadline', r"nuachtlitir|notices? for (?:the |parish )?(?:newsletter|bulletin|inclusion)|newsletter (?:deadline|notices|items)|deadline for|deadline:? (?:is )?(?:\d|noon|thursday|friday|wednesday)|(?:items|notices) for (?:the )?(?:parish )?newsletter|(?:inclusion|include\w*) in (?:the |next |this )*(?:parish )?(?:newsletter|bulletin)"),
    ('newsletter deadline', r"\bnewsletter (?:will|to be|next)|next (?:parish )?newsletter|no (?:new )?newsletter|items?\b.{0,30}\bsubmitted"),
    ('office hours', r"booking of the (?:pastoral|parish) cent|\bnew rate\b|\b(?:parish )?office (?:hours|is open|open(?:ing|ed)?\b|will (?:be )?clos)|office (?:in|:)|opening hours"),
    ('collection', r":\s*€\s?\d[\d,.]*\W*$|church.?gate coll|^\W*(?:\w+[ .]){0,4}collections?\b|collection (?:last|next|for the|will be taken|of|in aid|took|this)|\b(?:weekly|sunday|weekend|special|annual|retiring|homeless|monthly) collections?|offertory|bailiúchán|contributions?|donat(?:e|ions?)\b|envelopes?|iban|standing order|tax (?:back|relief)|dues|stipends"),
    ('deaths', r"(?!.*if there is a funeral)(?:cuimhneach[áa]in b[áa]is|b[áa]s le gairid|pray for (?:the|our) dead|repose of|\d(?:st|nd|rd|th) anniversary\b|prayers for our dead|recent(?:ly)? (?:deaths?|deceased|died)|(?:pray|prayers) for (?:the )?(?:repose|souls?|dead|recently|deceased|:|those)|whose (?:funeral|anniversar)|\brest in peace\b|sympathy|condolence|funeral|eternal rest|buried|suaimhneas síoraí|bereaved families of)"),
    ('visits to the sick', r"daoine tinne|(?:calls?|visit\w*) (?:to|the|with|on)[^.]{0,40}(?:sick|housebound|communion|houses|homes)|first friday calls|visitation|communion (?:calls|visits)"),
    ('job', r"\bvacanc(?:y|ies)|\bjob\b|\bcv\b|recruit\w*|applications? (?:are )?(?:invited|to|for the (?:post|position))|closing date|part.?time|full.?time|employment opportunit|position of|mentors?\b|expressions? of interest"),
    ('school enrolment', r"\benrol(?:l?ment|ling|led|l)?\b"),
    ('goods for sale', r"mass (?:cards?|bouquets?)|christmas cards?|calendars? (?:for|are|is|now|on|20)|on sale (?:in|at|from|now)|now available|available (?:from|in|at) (?:the )?(?:sacrist|parish office|parochial|back of)|magazine|irish catholic"),
    ('appeal', r"food ?bank|donat(?:e|ed|ions?) (?:of |to|will)|drop(?:ped)? off|please support|appeal|volunteers? (?:needed|required|wanted)|adorers"),
    ('thanks', r"\b(?:thank(?:s| ?you)|míle buíochas|go raibh maith|buíochas|congratulations|comhghairdeas|well done)\b"),
    ('safeguarding', r"cosaint pháistí|saint pháistí|safeguard\w*|child protection|tusla|helpline|samaritans|confidential (?:number|contact)|garda (?:í )?national|(?:st\.? )?vincent de paul|\bsvp\b"),
    ('webcam', r"webcam|live ?stream|churchservices\.tv|mcn\.live|data protection|gdpr|parish website"),
    ('booking a baptism', r"to book a baptism|baptisms? (?:normally|take|are|will|should|on)|booking (?:a )?baptism|marriages?\b.{0,40}(?:notice|months)"),
    ('confession', r"\bconfessions?\b|reconciliation|penitential|penance|faoistin|sacrament of"),
    ('Mass times', r"mass(?:es)? (?:times?|schedule|on|in|at|will|for|this|:)|(?:times? (?:of|for) mass)|holyday|christmas (?:eve|day)\b[^.]{0,30}\d|weekend masses?|amannaí aifrinn|aifreann"),
    ('rota', r"\b(?:rota|ministers? (?:of|for)|(?:eucharistic|sunday|mass) ministers?|readers?|lectors?|collectors?|flowers|cleaning rota|cleaners|counters|servers|sacristans?)\b"),
    ('Mass list', r"for all (?:the )?(?:sick|parishioners)|pro populo|people of the parish$|(?:special|priest.?s) intention"),
    ('tax', r"tax (?:back|relief)|charitable donation|\bchy ?3"),
    ('readings', r"from father.?s desk|\b(?:genesis|exodus|isaiah|jeremiah|matthew|mark|luke|john|psalms?|salm|romans|corinthians|hebrews)\s+\d+:\s?\d+|thoughts on the gospel|weekday readings|sunday in ordinary time|psalter week"),
    ('reflection', r"\b(?:gospel|thought for|hymn|chorus|psalm|amen|let us pray|o lord|jesus (?:said|christ)|holy father|intentions? of|pope (?:leo|francis)|encyclical)\b"),
]]
# words that make it an event whatever else is said beside them
STRONG = re.compile(r"""\b(?:confirmations?|first\s+(?:holy\s+)?communions?|bingo|depart(?:s|ing|ure)?|spiritual\s+director|extravaganza|oilithreacht|(?:groups?|classes|club)\s+(?:will\s+)?(?:start|resume|return)|will\s+resume|will\s+re-?commence|damhsa|ranganna?|aer[oó]b\w+|cuppa|conference(?!\s+will\s+hold)|grand\s+opening|opening\s+celebration|wellbeing|gather(?:ing)?|triduum|novena|(?:adult|folk|new|parish|community|children.s)\s+choir\s+(?:will|are|is)|seminar|weekend\s+(?:is|will|starts)|tea(?=,|\s+coffee|\s+with)|mince\s+pies|tea\s+(?:morning|evening|and|in)|christmas\s+(?:tea|event|day\s+dinner)|prayer\s+service|appreciation\s+evening|movie|film|quiz|concert|musical|carols?|carol\s+(?:service|singing)|fair|fayre|market|bazaar|car\s?boot|(?:bake|cake|jumble|plant|book|box)\s+sale|santa|grotto|switch(?:ing)?[\s-]?on|dance|dancing|c[eé]il[ií]|ceilidh|social|flower\s+club|demonstration|pilates|bowls|darts|badminton|yoga|zumba|coffee\s+(?:morning|evening)|tea\s+dance|breakfast|dinner|party|hooley
 |tractor|vintage|tournament|exhibition|nativity|cribs?|play|panto\w*|open\s+(?:day|night|evening)|festival|class|classes|(?<!golf\s)course|workshop|training|talk|information\s+(?:day|evening|night|session)|clinic|blood\s+donor|shed|active\s+(?:age\w*|seniors)|toddlers?|young\s+at\s+heart|book\s+(?:signing|launch)|crochet|knitting|walk|run|5k|10k|a\.?g\.?m\.?|meets|meeting
 |pilgrimages?|bus\s+will|retreat|adoration|exposition|holy\s+hour|rosary|devotions|prayer\s+(?:group|meeting|service)|taiz[eé]|alpha|cursillo|ultreya|legion\s+of\s+mary|cenacle|service\s+of\s+(?:remembrance|light)|(?:remembrance|ecumenical)\s+service|graveyards?|cemetery|healing|relic|blessing\s+of|marriage\s+encounter|witness|adhradh|paidr[ií]n|seirbh[ií]s|draw\s+(?:will|takes)|raffle\s+(?:will|on))\b""", re.I | re.X)
WEAK_AFTER_ALL = {'thanks', 'collection', 'appeal', 'goods for sale', 'Mass times', 'confession', 'reflection', 'rota', 'webcam', 'school enrolment', 'booking a baptism', 'job', 'deaths', 'safeguarding'}

ENDS = re.compile(r'(?<=[.!?])(?<!\bSt\.)(?<!\bST\.)(?<!\bSts\.)(?<!\bFr\.)(?<!\bFR\.)(?<!\bSr\.)(?<!\bDr\.)(?<!\bCo\.)(?<!\bMr\.)(?<!\bMrs\.)(?<!\bRev\.)(?<!\bNo\.)(?<!\bTel\.)(?<!\bMgr\.)(?<![ .][A-Z]\.)\s+(?=[A-ZÁÉÍÓÚ“"‘*•\d])|\s+[•·]\s+')
def sentences(t):
    t = re.sub(r'(?<=[a-záéíóú])- (?=[a-záéíóú])', '', t)  # a word split over two lines
    return [x for x in ENDS.split(t) if x.strip()]

def is_mass_list(lines):
    """Day by day Masses and the names said at them."""
    rows = [l for l in lines if l.strip()]
    if len(re.findall(r'\d\d\.\d\d D[ée]|(?:dé \w+|déardaoin) \d{1,2}(?:[.:]\d\d)? [ir]\.n', ' '.join(rows), re.I)) >= 3:
        return True  # an Irish-language Mass list
    if len(rows) > 1 and DAY.match(rows[0]) and re.search(r'\bmass ?[~–-] ', ' '.join(rows), re.I):
        return True  # "Wednesday 30th December / 10 am Mass ~ Special Intention"
    hit = sum(bool(R_MASS.search(l) or (len(l) < 90 and only_names(l)) or re.fullmatch(r'[\W\d]*(?:[ap]\.?m\.?|noon)?\W*', l, re.I)) for l in rows)
    t = ' '.join(rows)
    masses = len(re.findall(r'\bmass\b|r\.?i\.?p\b|anniversar|month.?s? mind|intention|pro populo', t, re.I))
    timed = len(R_TIME.findall(t))
    named = len(re.findall(r'r\.?i\.?p\b|anniversar|month.?s? mind|intention|pro populo|birthday|for all the (?:sick|parishioners)|people of the parish', t, re.I))
    if named < 2 and re.search(r'\b(?:is|are|will|has|have|can|may|takes)\b', t) and len(t.split()) / len(rows or [1]) >= 5:
        return False  # written in sentences, not a list
    if sum(bool(R_TIME.search(l) and ',' in l and only_names(l)) for l in rows) >= 2:
        return True  # "11 am: Mary Boyle, Main Street"
    return bool(rows) and (hit / len(rows) >= (0.5 if named and len(rows) < 4 else 0.6) and (named or masses and not STRONG.search(t) or timed and not STRONG.search(t) and not PRAYER.search(t)) and not re.search(r'will (?:be held|take place)|join us|all welcome|everyone', t, re.I)
                           or masses >= 3 and timed >= 2 and masses * 60 > len(t) / 3)

def names_and_times(t):
    """One long line of a scanned Mass list: "6.30pm Mary Boyle, Main Street John Boyle, Quay Road"."""
    words = re.findall(r"[^\W\d_]{2,}", R_TIME.sub(' ', R_DM.sub(' ', R_WD.sub(' ', re.sub(r'\([^)]*\)', ' ', t)))))
    return bool(',' in t and len(words) >= 6 and sum(w[0].isupper() for w in words) >= 0.75 * len(words) and not t.isupper() and R_TIME.search(t) and not STRONG.search(t) and not EVENT.search(t) and not INVITE.search(t))

def bad_topic(x):
    bad = next((name for name, rx in NOT if rx.search(x)), '')
    if not bad and LOTTO.search(x) and not re.search(r'\bbingo\b.{0,60}\b(?:will|returns?|resumes?|every|at \d)', x, re.I): bad = 'lotto'
    if not bad and PARISH_GROUP.search(x): bad = 'rota'
    if not bad and SUPPORT.search(x): bad = 'support group'
    return bad

_OVER = re.compile(r"\b(?:held (?:its|their|our)|took place|(?:was|were) (?:held|collected|raised|elected)|raised)\b", re.I)


def is_event_sentence(x, near):
    bad = bad_topic(x)
    if bad == 'support group' or _OVER.search(x) and not re.search(r'\bwill\b', x): return False
    return bool((STRONG.search(x) or (INVITE.search(near) and EVENT.search(x) and bad in ('thanks', 'webcam', 'appeal', 'goods for sale')) if bad else EVENT.search(x) or STRONG.search(x)) and DATED(near))

CHANGE = re.compile(r"^\W*(?-i:NO [A-Z]{4,})|\b(?:is|are) (?:now )?finished until\b|\bno (?:\w+ ){0,4}or (?:\w+ )?adoration\b|\b(?:does|will|is|are) not (?:take|taking) place\b|\bthere (?:will be|is|are) no (?:\w+ ){0,2}(?:meetings?|coffee|café|choir|yoga|pilates|club|dancing|cards?|card game|bridge|bowls|walks?|training|lunch)\b|\bno (?:\w+ ){0,2}(?:adoration|exposition|legion|rosary|bingo|class(?:es)?|healing service|devotions?|prayer (?:group|meeting))\b|\b(?:cancelled|postponed|postponing|deferred|taking a break|will not (?:be|take|meet|run)|not (?:be )?(?:on|taking place) this week|n[íi] bheidh)\b", re.I)
def kind_of(t):
    return 'prayer' if PRAYER.search(t) and not re.search(r'carol|concert|pilgrim|\bbus\b|bingo|quiz', t, re.I) else 'keep'

INVITE = re.compile(r"\b(?:will (?:be held|take place|be hosting|hold)|takes? place|join us|like to join|interested in|come along|(?:all|everyone|everybody|new members)(?: (?:is|are))?(?: most| very)? welcome|fáilte roimh|to (?:book|register)|tickets?|doors open|organising|hosting)\b", re.I)
UNSURE = lambda t: bool((R_WD.search(t) or R_DM.search(t)) and (R_TIME.search(t) and len(t.split()) >= 4 or INVITE.search(t)))

def ruled_lines(page):
    """Every line drawn across the page: (height, from, to)."""
    out = set()
    for d in page.get_drawings():
        for it in d['items']:
            if it[0] == 'l' and abs(it[1].y - it[2].y) < 1.5 and abs(it[1].x - it[2].x) > 20:
                out.add((it[1].y, min(it[1].x, it[2].x), max(it[1].x, it[2].x)))
            elif it[0] == 're' and it[1].width > 20:
                out.update({(it[1].y0, it[1].x0, it[1].x1), (it[1].y1, it[1].x0, it[1].x1)})
    return sorted(out)

def cell(r, rules):
    """The top and bottom of the ruled box a line stands in, or None."""
    x, y = r['x0'] + 4, (r['y0'] + r['y1']) / 2
    ys = [q[0] for q in rules if q[1] <= x <= q[2]]
    top, low = max((q for q in ys if q <= y), default=None), min((q for q in ys if q > y), default=None)
    return (top, low) if top is not None and low is not None and low - top < 400 else None

DAY = re.compile(rf'(?:{WDX}|{IWD})[:,]\s+\d{{1,2}}\s*(?:st|nd|rd|th|ú)?\s+(?:of\s+)?{MON}|(?:{WDX}|{IWD})\s+\d{{1,2}}\s*(?:st|nd|rd|th|ú)?(?:\s+(?:of\s+)?{MON})?|\d{{1,2}}\s*(?:st|nd|rd|th)\s+{MON}(?:\s+{WDX})?|(?:{WDX}|{IWD})\b', re.I)

def day_and_time(r, every, rules):
    """The day and the time printed for one line of a timetable; '' where the page does not make it certain."""
    y, h = (r['y0'] + r['y1']) / 2, r['y1'] - r['y0']
    mid = lambda q: (q['y0'] + q['y1']) / 2
    box = cell(r, rules)
    grid = box and any(c['x0'] < r['x0'] and DAY.search(c['t']) and cell(c, rules) for c in every)
    time = ''
    if not R_TIME.search(r['t']):
        beside = [q for q in every if q is not r and R_TIME.search(q['t']) and len(q['t']) < 26 and abs(mid(q) - y) < 0.6 * h and abs(q['x0'] - r['x0']) < 260 and not PRAYER.search(q['t'])
                  and (not grid or box[0] - 1 <= mid(q) <= box[1] + 1)]
        if beside: time = min(beside, key=lambda q: abs(q['x0'] - r['x0']))['t']
    if DAY.search(r['t']) and not re.search(r'\b(?:first|last|every)\b', r['t'], re.I):
        return '', time
    days = [q for q in every if q is not r and DAY.match(re.sub(r'^\W+', '', q['t'])) and len(q['t']) < 90 and abs(q['x0'] - r['x0']) < 330 and q['x0'] <= r['x0'] + 140]
    if grid:
        found = [q for q in days if (c := cell(q, rules)) and c[0] - 1 <= y <= c[1] + 1]
        if len(found) > 2 or not found: grid = False  # one big box round the whole list, or a day standing over its box
        elif len(found) == 2:
            a, b = (DAY.search(q['t'])[0] for q in found)
            if bool(re.match(r'\d', a)) != bool(re.match(r'\d', b)) and not re.search(r'\d', a if not re.match(r'\d', a) else b):
                return ' '.join(sorted((a, b), key=lambda x: x[0].isdigit())), time  # "Thursday" and "17th Dec" in boxes side by side
            found = [q for q in found if abs(mid(q) - y) < 0.6 * h]
    if not grid:  # no box: a day standing over its lines, with nothing of the next day between
        above = [q for q in days if mid(q) <= y + 0.5 * h and y - mid(q) < 200] if len(days) >= 3 and len(r['t']) < 80 else []
        over = [q for q in above if q['x0'] < r['x1'] and q['x1'] > r['x0'] - 5]  # in the same column, not the one beside it
        above = over or [q for q in above if q['x1'] <= r['x0'] and r['x0'] - q['x1'] < 150]
        found = [max(above, key=mid)] if above else []
        if found and found[0]['x0'] < r['x0'] - 25 and abs(mid(found[0]) - y) > 0.6 * h:
            # a day beside its lines: sure only when days sit on the first line of their row
            firsts = [any(q is not d and q['x0'] > d['x0'] + 25 and abs(mid(q) - mid(d)) < 0.5 * h for q in every) for d in days]
            found = found if sum(firsts) >= 0.8 * len(firsts) else []
    return (DAY.search(found[0]['t'])[0] if len(found) == 1 else ''), time

_PROSE = re.compile(r"\b(?:we|our|you|your|they|who|which|that|continue|provide|thank|very|has|have|would|please)\b", re.I)


def from_mass_list(notice, day):
    """The prayer lines of a Mass timetable, each with the day and time printed for it."""
    out = []; rows = notice.get('rows')
    def skip(t):
        return not PRAYER.search(t) or re.search(r'\b(?:deceased|living) members\b|people to be converted|ar shl[íi] na', t, re.I) or len(_PROSE.findall(t)) > 1 or re.search(
            r'€|\bno (?:adoration|exposition)|novena|remembrance mass|blessing of (?:the )?crib|devoted|n[íi]l |peregrine.{0,20}anniv|^\W*vigil', t, re.I)
    if rows:
        for n, r in enumerate(rows):
            if skip(r['t']): continue
            d, t = day_and_time(r, notice['every'], notice['rules'])
            if not d and not DAY.search(r['t']): continue
            above = rows[n - 1] if n else None  # "8am: Office of Readings, Morning Prayer," runs on to "Rosary and Benediction"
            words = r['t']
            if above and above['t'].endswith(',') and abs(above['x0'] - r['x0']) < 40 and 0 <= r['y0'] - above['y1'] + 6 < 2 * r['size'] and not R_MASS.search(above['t']):
                words = f"{above['t']} {words}"; t = ''
            out.append(' '.join(x for x in (d, t, words) if x))
        return out, day
    lines = notice['lines']
    for n, l in enumerate(lines):
        if DAY.search(l) and not re.search(r'after|before', l, re.I): day = DAY.search(l)[0]
        if (p := PRAYER.search(l)) and re.search(r'anniversary|r\.?i\.?p\b|intentions?\b|deceased', l[:p.start()], re.I): l = l[p.start():]  # after the names, in one long line
        if skip(l) or _DEAD.search(l): continue
        l = re.split(r'\b(?:final hymn|sunday collection)\b', l, flags=re.I)[0].strip()
        time = ''
        if not R_TIME.search(l) and n and re.fullmatch(rf'[^a-zA-Z]*(?:{R_TIME.pattern})\W*', lines[n - 1], re.I): time = lines[n - 1]
        if DAY.search(l) or day: out.append(' '.join(x for x in ('' if DAY.search(l) else day, time, l) if x))
    return out, day


_NOT_A_DAY = re.compile(r"\b(?:last|mission|graveyard|cemetery|palm|easter|gaudete|holy|this past) (?:sun|mon|tues|wednes|thurs|fri|satur)days?\b|\blast (?:week(?:end)?|month|year|night)\b|\b(?:\w+ ){1,2}sunday (?:of|in) (?:advent|lent|easter|christmas|ordinary)\b", re.I)
def day_off(t):
    return _NOT_A_DAY.sub(' ', t)
def plain_words(t):
    """How many ordinary words are left beside the days, times and names."""
    t = R_TIME.sub(' ', R_DM.sub(' ', R_WD.sub(' ', t)))
    return len([w for w in re.findall(r"[^\W\d_]+", t) if w[0].islower() and len(w) > 2 and w.lower() not in _JOIN_WORDS])
MASTHEAD = re.compile(r"\b(?:parish priest|parochial house|p\.?p\.?|c\.?c\.?|administrator|director of music|parish (?:office|secretary|website|email)|e-?mail:|sacristy|webcam)\b", re.I)
HARD = [('support group', SUPPORT), ('the week of Masses', re.compile(r"mass times and intentions|intentions for the week", re.I)), ('Masses online', re.compile(r"view masses|weekly collection total", re.I)), ('front page', re.compile(r"\bNEWSLETTER\s+(?:Sunday|\d)|\bPARISH NEWSLETTER\W*$")),
        ('Mass cards', re.compile(r"christmas cards\b.{0,60}(?:available|on sale)|^\W*cards are €", re.I)), ('collection', re.compile(r"\b(?:annual|christmas) appeal\b|qr code.{0,60}collection", re.I)), ('tax', re.compile(r"tax back scheme|charitable donation scheme|\bchy ?3", re.I)), ('room hire', re.compile(r"meeting rooms? will be charged|room hire", re.I)),
        ('a note', re.compile(r"^\W*(?:please note if there is a funeral|from father.?s desk|fógraí don nuachtlitir)", re.I)), ('collection', re.compile(r"\bretiring collection\b\W{0,4}€", re.I)), ('office hours', re.compile(r"\boffice\b.{0,40}\b(?:open(?:ed|ing)?|hours|times|clos\w+)\b", re.I)),
        ('a day kept everywhere', re.compile(r"celebrated throughout the (?:church|world)", re.I)), ('grant', re.compile(r"\bapplications? (?:to|for) the\b.{0,40}\bfund\b|\bgrants? \(|\bfund 20\d\d\b", re.I)),
        ('rota', re.compile(r"^\W*(?:léitheoirí|cléirigh|ministrí|readers\b|ministers of|eucharistic ministers|collectors|altar servers)", re.I))]

WHOLE = {'Masses online', 'support group', 'tax', 'the week of Masses', 'Mass cards', 'front page', 'a note', 'a day kept everywhere', 'grant'}  # the whole notice goes


def judge(notice, issue, day=''):
    """('keep'|'prayer'|'drop', why, words to show)"""
    lines = notice['lines']
    if len(lines) > 1 and DAY.match(lines[-1]) and not R_TIME.search(lines[-1]) and (len(lines[-1].split()) <= 4 or '~' in lines[-1]) and re.search(r'[.!?)]\W*$|[a-z]$', lines[-2]) \
            and not re.search(r'\b(?:on|this|next|the|to|and|from|until)$', lines[-2], re.I):
        lines = lines[:-1]  # the next day's heading, not part of this notice
    t = ' '.join(lines)
    notice['day'] = day
    if (not notice.get('rows') or len(R_TIME.findall(t)) >= 3) and names_and_times(re.sub(r'\bnativity of (?:our|the) lord\b', ' ', t, flags=re.I)):
        return 'drop', 'names', lines
    own = PRAYER.search(t[:70]) and len(t) < 700 and not re.search(r'r\.?i\.?p\b|intention|anniversary\)|month.?s? mind', t, re.I)
    if VENUE.search(lines[0]) and not DATED(lines[0]) and R_WD.search(t) and R_TIME.search(t) and not _MASS_WORD.search(t) and not re.search(r'\boffice\b|\boifig\b|teach pobail|church', lines[0], re.I) and not any(rx.search(t) for _, rx in HARD):
        return 'keep', 'a centre and its week', lines
    if len(lines) <= 4 and max(map(len, lines)) <= 120 and DAY.match(lines[0]) and re.search(rf"(?:{R_TIME.pattern})\s+(?:holy mass|mass|people of the parish)\b|r\.i\.p|\brip\b|anniversary", t, re.I) and PRAYER.search(t) and not INVITE.search(t) and all(R_TIME.search(l) for l in lines):
        shown, on = [], ''
        for l in lines:
            on = d[0] if (d := DAY.match(l)) else on  # the last day printed above the line
            if PRAYER.search(l) and not re.search(r'r\.?i\.?p\b|anniversary', PRAYER.split(l)[-1], re.I): shown.append(l if d else f'{on} {l}')
        shown = [re.sub(rf"({R_TIME.pattern})\s+.*?\s[–-]\s+(?={PRAYER.pattern})", r'\1 ', l, flags=re.I) for l in shown]  # without the Mass intention
        return ('prayer', 'in the Mass list', shown) if shown else ('drop', 'Mass list', lines)
    if (is_mass_list(lines) and not own) or (not DATED(t) and PRAYER.search(t) and len(R_MASS.findall(t)) >= 1 and plain_words(t) <= 12) \
            or (notice.get('rows') and PRAYER.search(t) and len(t) < 140 and not R_WD.search(t) and not R_DM.search(t) and not re.search(r'\b(?:will|every|from|this|takes)\b', t, re.I)):
        out, notice['day'] = from_mass_list(notice, day)
        return ('prayer', 'in the Mass list', out) if out else ('drop', 'Mass list', lines)
    if not DATED(day_off(t)):
        return 'drop', 'no day or time', lines
    hard = next((n for n, rx in HARD if rx.search(t)), '')
    if hard and (len(t) < 900 or hard in ('tax', 'the week of Masses')) and (hard in WHOLE or not re.search(r'\b(?:quiz|bingo|concert|carols|party|fair|sale)\b', t, re.I)):
        return 'drop', hard, lines
    firm = R_WD.search(day_off(t)) or R_DM.search(t) or R_TIME.search(t)
    if not firm and not (STRONG.search(t) and (INVITE.search(t) or re.search(r'\b(?:resum\w+|start\w* back|break|return|until further notice)\b', t, re.I))):
        return 'drop', 'no day or time', lines
    off = re.sub(r'\bno (?:thursday |more )?(?:adoration|mass(?:es)?|exposition|legion of mary)\b', ' ', t, flags=re.I)
    if off != t and len(t) < 200 and re.search(r'\btoday\b', t, re.I) or off != t and is_mass_list(lines) or re.search(r'\bno mass\b', t, re.I) and not STRONG.search(re.sub(r'\badoration\b', ' ', off, flags=re.I)):
        return 'drop', 'Mass list', lines
    if not STRONG.search(t) and not INVITE.search(t) and not (R_TIME.search(t) and (R_WD.search(t) or R_DM.search(t)) and plain_words(t) >= 3 and not MASTHEAD.search(t[:300])):
        return 'drop', 'only names and times', lines
    parts = sentences(t)
    topics = [b for b in map(bad_topic, parts) if b]
    if not EVENT.search(t) and not STRONG.search(t):
        return ('keep', 'unsure', lines) if UNSURE(t) and not topics and not R_MASS.search(t) and not only_names(t) else ('drop', 'no event word', lines)
    if topics and not (set(topics) <= {'thanks', 'webcam'} and INVITE.search(t)) and not STRONG.search(' '.join(x for x in parts if bad_topic(x) not in ('support group', 'rota', 'lotto', 'reflection'))):
        return 'drop', topics[0], lines
    whole = len(t) < 900
    good = [n for n, x in enumerate(parts) if is_event_sentence(x, t if whole else ' '.join(parts[max(0, n - 1):n + 2]))]
    if not good:
        return 'drop', (topics or ['nothing left'])[0], lines
    return kind_of(t), '', lines

_MORE_OF_IT = re.compile(r"\W*(?:for (?:more|further|info)|please|contact|tel\b|phone|to (?:book|register)|tickets?|admission|(?:the )?cost|entry|doors|everyone|all (?:are )?welcome|all proceeds|proceeds|there will|refreshments|booking|limited|further|if you|come\b|bring|join|this\b|it\b|we\b|our\b|they\b|fáilte|eolas|bígí|concludes|\d|price|places|spiritual|group leader|starts?\b|time:|date:|venue:|where:|when:)", re.I)


_MISREAD = re.compile(r"[«»|\\<>{}\[\]^=_™°§¢¥®©“”‘]+|[^\W\d_aiAIéúóÓáB-Z]|\S*(?:[«»“|\\<>{}\[\]~^=_™°§¢¥®©](?=\w)|\w[«»|\\<>{}\[\]^=_™§¢¥®©]|[a-z][A-Z]{2}|[a-z]\d[a-z])\S*")


def badly_read(lines):
    """A scan the machine could not read: stray marks and single letters all through it. Its dates cannot be trusted."""
    words = [w for w in ' '.join(lines).split() if not re.search(r'https?:|www\.|@', w)]
    return len(words) > 40 and sum(bool(_MISREAD.fullmatch(w)) for w in words) >= 0.03 * len(words)


def gibberish(lines):
    """One notice of a fair scan that was itself not read."""
    words = ' '.join(lines).split()
    bad = sum(bool(_MISREAD.fullmatch(w)) for w in words if not re.search(r'https?:|www\.|@|#', w))
    return bad >= 2 and bad >= 0.03 * len(words)


def text_notices(paras, heads=()):
    """A scanned newsletter cut into notices at its headings and where a new subject starts."""
    rows = text_lines(paras, heads); out = []; cur = []
    def dayonly(l): return bool(re.fullmatch(rf'\W*(?:{WDX}|{IWD})(?:\s+\d{{1,2}}\w*)?(?:\s+{MON})?(?:\s+20\d\d)?\W*', l, re.I))
    for n, (l, h) in enumerate(rows):
        prev = cur[-1] if cur else ''
        words = l.split()
        title = (h or (len(l) <= 60 and not re.search(r'[.!?,;]$', l) and not re.search(r'\d{3}|@|www', l) and not DATED(l) and l[:1].isupper()
                       and (caps_start(l) or sum(w[:1].isupper() for w in words) >= 0.6 * len(words)) and not only_names_like(l)))
        done = bool(re.search(r'[.!?)]\W*$', prev)) or len(prev) < 60
        carried = re.search(r'(?:\b(?:the|and|on|at|in|of|for|with|to|from|a|this|next|an|na|–|-)|,|&|-)$', prev, re.I) or re.match(r'[a-z(&]', l)
        subject = re.search(r'\b(?:will (?:be held|take place|run|host|hold|meet)|takes? place|is on\b|are (?:holding|hosting|running))', l) and DATED(' '.join(cur)) and re.search(r'[.!?]\W*$', prev)
        with_it = re.match(r'\W*please note if there is a funeral', l, re.I) and PRAYER.search(' '.join(cur))  # belongs to the adoration above it
        capital = caps_start(l) and done and not re.match(r'\W*(?:EARLY|PLEASE|ALL|EVERYONE|TICKETS?|ADMISSION|DOORS|STARTING|NOTE|CLOSING|CONTACT|FREE|BOOKING|LIMITED)\b', l)
        fresh = done and len(prev) > 25 and not titled(cur) and not DAY.match(l) and not _MORE_OF_IT.match(l) and (re.match(r'[^.:!?]{4,70}:\s', l) or STRONG.search(l) and DATED(l))
        fresh = fresh or (len(prev) > 30 or people(prev)) and only_names(prev) and not only_names(l) and not l[:1].islower()
        week = DAY.match(l) and VENUE.search(cur[0] if cur else '') and not _MASS_WORD.search(l)  # the centre's next day
        if cur and not carried and not week and not with_it and not dayonly(prev) and (fresh or title and not titled(cur) or capital or subject or list_row(l) != list_row(prev) and not titled(cur)):
            out.append(cur); cur = []
        cur.append(l)
    if cur: out.append(cur)
    return [dict(page=0, lines=c, bold=False) for c in out if not gibberish(c)]

def list_row(l):
    return bool(re.search(r"r\.?\s?i\.?\s?p\b|anniversar|month.?s? mind|intention|pro populo", l, re.I) or re.fullmatch(rf'\W*(?:(?:{WDX}|{IWD})\W*)?(?:{R_TIME.pattern})\W*(?:mass\W*)?', l, re.I))

def titled(cur):
    """Only a heading so far."""
    return len(cur) == 1 and len(cur[0]) <= 60 and not people(cur[0]) and not DATED(cur[0]) and not re.search(r'[.!?]$', cur[0])

def only_names_like(l):
    return bool(re.search(r'\b(?:rip|anniversary|month|deceased|nee|née)\b|,', l, re.I)) and not EVENT.search(l)

TRIM = {'thanks', 'deaths', 'collection', 'reflection', 'rota', 'lotto', 'webcam', 'safeguarding', 'Mass times', 'confession', 'goods for sale', 'newsletter deadline', 'office hours', 'appeal', 'visits to the sick'}
NOT_SHOWN = {'Mass list', 'tax', 'deaths', 'collection', 'safeguarding', 'support group', 'rota', 'office hours', 'webcam', 'newsletter deadline', 'job', 'lotto', 'readings', 'visits to the sick'}


def in_lines(lines, cut):
    """The kept words on the lines they were printed on, so that a heading is still a line of its own."""
    whole, kept = ' '.join(lines), ' '.join(cut)
    at = whole.find(kept) if kept else -1
    if at < 0:
        return cut
    out, here = [], 0
    for line in lines:
        part = line[max(0, at - here):max(0, at + len(kept) - here)].strip()
        here += len(line) + 1
        if part: out.append(part)
    return out


def trim(lines):
    """The notice without the sentences that are plainly about something else (names of the dead, collections, phone lists)."""
    n = 0
    while n < len(lines) - 1 and (bad_topic(lines[n]) in ({'deaths', 'collection'} | ({'thanks'} if n else set())) and len(lines[n]) < 90 or n and only_names(lines[n]) and not DATED(lines[n])) and not STRONG.search(lines[n]) \
            and not re.match(r'[a-z(&]', lines[n + 1]) and not re.search(r'(?:\b(?:the|and|on|at|in|of|for|with|to|from|a|who|Fr\.)|,)$', lines[n]):
        n += 1
    parts = sentences(' '.join(lines[n:]))
    def off(x):
        b = bad_topic(x)
        if (b == 'thanks' or re.match(r'\W*(?:a word of |sincere |many )?thank', x, re.I)) and _OVER.search(x) and not re.search(r'\bwill\b', x): return 1
        if b in NOT_SHOWN and not STRONG.search(x) and not INVITE.search(x): return 2
        return b in TRIM and not STRONG.search(x) and not INVITE.search(x) and (b == 'thanks' or b != 'appeal' and not (R_WD.search(x) and R_TIME.search(x)))
    a, b = 0, len(parts)
    while a < b and (off(parts[a]) or people(parts[a])): a += 1
    while b > a and off(parts[b - 1]) and not re.search(r'\b(?:contact|phone|ring|book)\b', parts[b - 1], re.I): b -= 1
    names = lambda n, x: n > a and (x.count(',') > 1 or n and people(x) and people(parts[n - 1])) and only_names(x) and not (R_WD.search(x) or R_TIME.search(x) or R_DM.search(x))
    cut = [x for n, x in enumerate(parts[a:b], a) if off(x) != 2 and not names(n, x)]
    firm = lambda x: R_WD.search(day_off(x)) or R_DM.search(x) or R_TIME.search(x)
    return cut if firm(' '.join(cut)) or not firm(' '.join(parts)) else [x for x in parts if not (off(x) == 2 and bad_topic(x) in ('deaths', 'Mass list', 'support group'))]


NEVER = {'Mass list', 'tax', 'readings', 'deaths', 'collection', 'lotto', 'rota', 'office hours', 'safeguarding', 'support group', 'grant', 'newsletter deadline', 'visits to the sick', 'job', 'confession', 'booking a baptism', 'webcam', 'school enrolment'}
_MASS_WORD = re.compile(r"\b(?:mass|masses|aifreann|aifrinn|\d{1,2}(?:st|nd|rd|th) ann\b|cuimh\w* m[íi]osa|(?:living|deceased) members|ar shl[íi] na f[íi]rinne|r\.?\s?i\.?\s?p\b|anniversar(?:y|ies)|month.?s? minds?|intentions?|baptisms?|deceased)", re.I)


_DEAD = re.compile(r"\br\.?\s?i\.?\s?p\b\.?|\b(?:\d{1,2}(?:st|nd|rd|th)\s+)?ann(?:iversary)?\b\.?|month.?s? mind|cuimh\w* m[íi]osa", re.I)


_PRIVATE = re.compile(r"\((?:\d{1,2}(?:st|nd|rd|th) )?anniversary\)|deceased (?:family|members)|special intentions?\b|ar shl[íi] na f[íi]rinne|repose of the soul|collections?\b[^.]{0,40}€\s?\d|\b(?-i:[Pp]ray for [A-Z][a-z]+ [A-Z])|deceased of the|anniversary mass|\bsympath(?:y|ies)\b|recent deaths?|recently deceased|whose funeral|funeral (?:takes|took|mass|will)|may (?:their|his|her) souls?", re.I)


def without_names(lines):
    """A notice without the names a Mass is offered for, where some were printed in the same box."""
    lines = [l for l in lines if not (R_TIME.search(l) and people(R_TIME.sub(' ', R_DM.sub(' ', R_WD.sub(' ', l))).strip(' -–:~.')))]  # "9.30 am: Mary Boyle, Main Street"
    if not (_DEAD.search(' '.join(lines)) or re.search(r'people of the parish|intentions?\b', ' '.join(lines), re.I)):
        last = len(lines) > 2 and PRAYER.search(lines[-2]) and people(lines[-1]) and R_TIME.search(' '.join(lines[:-1])) and not re.search(r'\b(?:Fr|Sr|Rev|Bishop|by|with)\b', ' '.join(lines[-2:]))
        return lines[:-1] if last else lines  # "10:00am / Blessing of Crib / Mary Boyle, Main Street"
    return [l for l in lines if not (people(l) or _DEAD.search(l) and len(l.split()) <= 12 and only_names(_DEAD.sub(' ', l)) or re.fullmatch(r'\W*(?:people of the parish|(?:special|private) intentions?)\W*', l, re.I))]


def ordinary_words(notices: list[dict]) -> set[str]:
    """Words these newsletters print in small letters somewhere, so not names."""
    return {w for n in notices for line in n['lines'] for w in re.findall(r"[^\W\d_]{3,}", line) if w.islower()}


def maybe(lines, ordinary):
    """What is left of a turned-down notice when the sentences we know to leave out are gone:
    ('keep' with a printed date and time, 'more' when less certain, or '' for nothing), its words."""
    parts = sentences(' '.join(lines))
    live = [n for n, x in enumerate(parts) if (b := bad_topic(x)) not in NEVER and (b != 'thanks' or INVITE.search(x)) and not any(rx.search(x) for _, rx in HARD)]
    if not live or re.match(r'\W*(?:(?:christmas|weekend|sunday|weekday) )*mass (?:times?|intentions)\b', ' '.join(lines), re.I) or is_mass_list(lines) and _MASS_WORD.search(' '.join(lines)):
        return '', []
    rest = day_off(' '.join(parts[n] for n in live))
    if MASTHEAD.search(rest[:120]) or rest.count('€') > 1 and not STRONG.search(rest) or not (R_DM.search(rest) or R_WD.search(rest) and R_TIME.search(rest)):
        return '', []
    bare = R_TIME.sub(' ', R_DM.sub(' ', R_WD.sub(' ', rest)))
    plain = {w for w in (x.lower() for x in re.findall(r"[^\W\d_]{3,}", bare)) if w in ordinary and w not in _JOIN_WORDS}
    mass = _MASS_WORD.search(rest)
    exact = R_DM.search(rest) and R_TIME.search(rest)  # a full date and a time
    if len(plain) < (9 if mass else 2 if exact else 4) or re.search(r'https?://', rest[:90]):
        return '', []
    gone = {bad_topic(x) for x in parts} & {'deaths', 'Mass list'}
    if gone and not EVENT.search(rest) and not STRONG.search(rest) or re.search(r'month.?s? mind', rest, re.I) and not re.search(r'refreshments|\btea\b|all welcome', rest, re.I):
        return '', []
    words = [x for n, x in enumerate(parts) if live[0] <= n <= live[-1] and (n in live or bad_topic(x) not in ('deaths', 'Mass list'))]
    clear = R_DM.search(rest) and (R_TIME.search(rest) or INVITE.search(rest)) and not mass and not any(bad_topic(parts[n]) for n in live)
    return ('keep' if clear else 'more'), words


def pick(notices, issue, ordinary=None):
    """(verdict, why, words to show, notice) for every notice of one newsletter."""
    ordinary = (ordinary or set()) | ordinary_words(notices)
    day = ''
    for n in notices:
        v, why, l = judge(n, issue, day)
        day = n['day'] if v != 'keep' else day
        if v != 'drop' and why != 'in the Mass list':
            cut = trim(l)
            if len(' '.join(cut)) < 0.97 * len(' '.join(l)) - 3:
                again, reason, _ = judge(dict(lines=cut, page=n['page'], bold=False), issue) if cut else ('drop', 'nothing left', l)
                if again == 'drop': v, why = again, reason
                else: l = in_lines(l, cut)
        if v == 'drop' and (why not in {'no day or time', 'Mass list', 'names', *WHOLE}
                            or why == 'Mass list' and not _MASS_WORD.search(' '.join(l))):
            again, words = maybe(l, ordinary)
            if again: v, l = again, in_lines(l, words)
        bare = re.sub(r'\bnativity of (?:our|the) lord\b', 'Mass', ' '.join(l), flags=re.I)
        if v != 'drop' and why != 'in the Mass list' and not STRONG.search(bare) and (not R_TIME.search(bare) or re.search(r'\b(?:church|chapel|cathedral|mass|holy family)\b', bare, re.I)) \
                and only_names(R_TIME.sub(' ', R_DM.sub(' ', R_WD.sub(' ', re.sub(r'\b\d{1,2}(?:st|nd|rd|th)\b|\bat\b', ' ', bare))))):
            v, why = 'drop', 'names'  # "Thursday 10th Afternoon / Old Golf Course Rd., Main Street", or a church and its Mass time
        if v != 'drop' and why != 'in the Mass list':
            l = without_names(l)
            if _PRIVATE.search(' '.join(l)):
                kept = [x for y in sentences(' '.join(l)) for x in re.split(r'\s+(?=(?:Please )?Pray for\b|Recent(?:ly)? (?:Deaths?|Deceased)\b|We offer\b)', y) if not _PRIVATE.search(x)]
                l = in_lines(l, kept) if STRONG.search(' '.join(kept)) else []
            if not l or sum(map(people, l)) >= 2 and not STRONG.search(' '.join(l)): v, why = 'drop', 'names'
        yield v, why, l, n
