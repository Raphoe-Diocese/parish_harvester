"""Whose newsletter is it?

A parish's newsletter carries the same marks week after week: the office's phone, its e-mail, its priests, its churches. Hardly any other
newsletter has them. Tried on 23/12/2026: of 71 papers that parish websites gave for 27/12/2026 the 65 real ones carried 17% of their own
parish's marks or more. The other six were a factsheet on Daniel O'Connell, a prayer, an order form, a list, a newsletter of 2021, and
Downpatrick's Mass sheet (it has the parish's name at its head). Of all pairs of neighbours no newsletter passed for the neighbour's, but for those
that bring out one together.

parishes/paper_marks.json holds the marks scrambled, so that nobody comes upon a name or a number there; whoever guesses one can test it, but every
newsletter that they come from is on the site for all to read. It is written after every harvest (python -m harvester.last_look). Marks that come back
stay, those of one week (the dead, the lotto winners) go: it knows a parish better every Sunday. A newsletter that is not like the ones before
teaches nothing; after three Sundays of them the parish is learnt anew. A parish that we never had a newsletter of is known by its office's own
phone number and e-mail address (parishes/parish_office_contacts.json).
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "parishes" / "paper_marks.json"
OFFICES = FILE.with_name("parish_office_contacts.json")
ABOUT = ("Whose newsletter is it? The marks of each parish's newsletter that hardly any other has, as scrambled codes, the surest first. "
         "Written after each harvest, read by harvester/paper_marks.py. first: parishes of which only one newsletter is known, and of which Sunday. "
         "unlike: the Sundays on which a parish's newsletter was not like the ones before.")
MOST, ENOUGH = 60, 0.12  # marks kept for a parish; the share of them that shows its newsletter

OURS, ANOTHERS, STRANGE, UNKNOWN = "ours", "another's", "strange", ""


def _code(mark: str) -> str:
    return hashlib.blake2b(mark.encode(), digest_size=3).hexdigest()


def read_marks(text: str) -> dict[str, int]:
    """{code: how sure a mark it is}: 0 an e-mail address, 1 a phone number, 2 a website, 3 a word."""
    low = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    marks = {word: 3 for word in re.findall(r"[a-z]{4,}", low)}
    marks |= {site.removeprefix("www."): 2 for site in re.findall(r"(?:www\.|https?://)([a-z0-9.-]+\.[a-z]{2,})", low)}
    marks |= {digits[-7:]: 1 for number in re.findall(r"(?<!\d)\+?\d[\d ()./-]{6,17}\d(?!\d)", low) if 7 <= len(digits := re.sub(r"\D", "", number)) <= 14}
    marks |= {mail: 0 for mail in re.findall(r"[a-z][\w.-]*@[a-z0-9.-]+\.[a-z]{2,}", low)}
    return {_code(mark): kind for mark, kind in marks.items()}


@lru_cache(maxsize=2)
def _load(path: str, written: float) -> dict:
    found = json.loads(Path(path).read_text(encoding="utf-8"))
    return {"marks": {key: frozenset(codes.split()) for key, codes in found["parishes"].items()}, "first": found.get("first") or {}, "unlike": found.get("unlike") or {}}


def _on_file(path: Path | None = None) -> dict:
    path = Path(path or FILE)
    try:
        return _load(str(path), path.stat().st_mtime)
    except (OSError, ValueError, KeyError, AttributeError):
        return {"marks": {}, "first": {}, "unlike": {}}


def known(path: Path | None = None) -> dict[str, frozenset[str]]:
    return _on_file(path)["marks"]


@lru_cache(maxsize=2)
def _offices(path: str, written: float) -> dict[str, frozenset[str]]:
    """{parish: its office's phone numbers and e-mail addresses that no other parish gives}."""
    each: dict[str, set[str]] = {}
    for parishes in (json.loads(Path(path).read_text(encoding="utf-8")).get("dioceses") or {}).values():
        for key, row in parishes.items():
            for contact in row.get("contacts") or []:
                each.setdefault(key, set()).update(code for code, kind in read_marks(str(contact.get("key") or contact.get("value") or "")).items() if kind < 2)
    count = Counter(code for codes in each.values() for code in codes)
    return {key: frozenset(code for code in codes if count[code] == 1) for key, codes in each.items()}


def office(key: str) -> frozenset[str]:
    try:
        return _offices(str(OFFICES), OFFICES.stat().st_mtime).get(key, frozenset())
    except (OSError, ValueError, AttributeError):
        return frozenset()


def _share(marks: frozenset[str], found) -> float:
    return len(marks & found) / len(marks) if marks else 0.0


def whose(text: str, key: str, path: Path | None = None) -> str:
    """OURS; ANOTHERS: it carries the marks of another parish, far more than ours; STRANGE: we know this parish's newsletter and this is not
    like it; UNKNOWN: we have no newsletter of this parish to go by, or only one."""
    file, found = _on_file(path), read_marks(text).keys()
    marks, ours = file["marks"], file["marks"].get(key, frozenset())
    share = _share(ours, found) if len(ours & found) >= 3 else 0.0
    least = 1.5 * share if share >= ENOUGH else 0.3
    for other, theirs in marks.items():
        if other == key or len(theirs & found) < 8:
            continue
        if _share(ours, theirs) < 0.6 and _share(theirs, ours) < 0.6:
            if _share(theirs, found) >= least:
                return ANOTHERS
            continue
        # Parishes that share their priests (Ashford and Wicklow): what only one of them has decides. Nothing, when they bring out one newsletter.
        mine, his = ours - theirs, theirs - ours
        if len(his) >= 4 and _share(his, found) >= 0.3 and _share(mine, found) < _share(his, found) / 2:
            return ANOTHERS
    if share >= ENOUGH:
        return OURS
    if len(ours) >= 4 and key not in file["first"]:
        return STRANGE
    return OURS if office(key) & found else UNKNOWN


LONGEST = 16  # pages (Frank, December 2026: "bulletins up to 16 pages allowed")
_A_BOOK = re.compile(
    r"annual report|(?:financial|annual) (?:report|statements?|accounts|review)|(?:report|accounts) (?:for|and accounts)|handbook|guidelines|constitution|"
    r"safeguarding (?:policy|statement)|pastoral plan|missalette|order of (?:mass|service)", re.I)


def is_its_newsletter(pdf: Path, key: str, target: date | None = None) -> bool:
    """Is this file, which is longer or smaller than most, the parish's newsletter of these days all the same (Balbriggan's Christmas number has
    five pages)? It carries the marks of every week, it has a Mass and the words of a newsletter, and it names a day from this week on with its
    weekday or its year. A parish's annual report has the marks as well, but not the rest. Of 491 newsletters of 20/12/2026 with their marks 483 pass."""
    if len(known().get(key, ())) < 4:
        return False
    from harvester.bulletin_freshness import read_pdf_page_texts, week_window
    from harvester.config import target_sunday
    from harvester.keep_this_week import _dates_with_a_year, _days_with_their_weekday, _PAPER_WORDS_RE

    try:
        pages = read_pdf_page_texts(Path(pdf), max_pages=LONGEST + 1)
    except Exception:  # noqa: BLE001 - a file that cannot be read shows nothing
        return False
    text = re.sub(r"\s+", " ", " ".join(pages))
    if not 0 < len(pages) <= LONGEST or _A_BOOK.search(text[:300]) or whose(text, key) != OURS:
        return False
    if len({word.lower() for word in _PAPER_WORDS_RE.findall(text)}) < 4 or not re.search(r"\bmass(?:es)?\b|\baif(?:reann|rinn|reannta)\b", text, re.I):
        return False
    start = week_window(target or target_sunday())[0]
    return bool(_days_with_their_weekday(text, start)[0] or any(start <= day < start + timedelta(days=28) for day in _dates_with_a_year(text)))


def learn(papers: dict[str, str], week: str, path: Path | None = None, *, old: frozenset[str] = frozenset(), fewest: int = 200, checked: bool = False) -> int:
    """Note what the newsletters of this Sunday ({parish: text}) have that hardly any other has. Returns how many parishes were noted.

    *old*: parishes whose paper is of an earlier Sunday: it shows what is common, no more. Below *fewest* papers nothing is noted: there
    even "envelopes" looks like the mark of one parish. *checked*: these papers were looked at, a first one counts at once.
    """
    path = Path(path or FILE)
    file, found = _on_file(path), {key: marks for key, text in papers.items() if len(marks := read_marks(text)) >= 60}
    if len(found) < fewest:
        return 0
    count = Counter(code for marks in found.values() for code in marks)
    codes = {key: marks.keys() for key, marks in found.items()}
    noted, first, unlike = {key: " ".join(sorted(marks)) for key, marks in file["marks"].items()}, dict(file["first"]), dict(file["unlike"])
    learnt = 0
    for key, marks in found.items():
        if key in old:
            continue
        together = sum(1 for other in codes.values() if len(other & codes[key]) > 0.8 * len(other | codes[key]))  # one newsletter for several parishes
        rare = sorted((code for code in marks if count[code] - together < 3), key=lambda code: (marks[code], count[code], code))
        had = file["marks"].get(key, frozenset())
        alike = len(had & codes[key]) >= 3 and _share(had, codes[key]) >= ENOUGH
        if had and not alike and key not in first:
            unlike[key] = sorted({*unlike.get(key, []), week})
            if len(unlike[key]) < 3:
                continue  # it may be the wrong one: what is known stays
        if alike:
            rare = [*(code for code in rare if code in had), *(code for code in rare if code not in had)]
            if first.get(key, week) != week:
                del first[key]
        elif not checked:
            first[key] = week  # one newsletter may be the wrong one: it is known when the next is like it
        unlike.pop(key, None)
        noted[key], learnt = " ".join(rare[:MOST]), learnt + 1
    lines = ",\n".join(f"  {json.dumps(key)}: {json.dumps(noted[key])}" for key in sorted(noted) if noted[key])
    path.write_text(f'{{\n "about": {json.dumps(ABOUT)},\n "first": {json.dumps(first, sort_keys=True)},\n "unlike": {json.dumps(unlike, sort_keys=True)},\n "parishes": {{\n{lines}\n }}\n}}\n', encoding="utf-8")
    return learnt


def learn_from_the_site(status: dict, path: Path | None = None, published_root: Path | None = None, **how) -> int:
    """After a harvest: the newsletters of its Sunday that are on the site. A paper kept from an earlier Sunday teaches nothing new."""
    from harvester import keep_this_week as kw
    from harvester.bulletin_freshness import read_pdf_page_texts

    week, before, papers, old = str(status.get("target_date") or ""), known(path), {}, set()
    for key, row in (status.get("parishes") or {}).items():
        pdf = kw._published_pdf(key, published_root or kw.PUBLISHED_PARISH_PDFS)
        if row.get("outcome") != "ok" or row.get("last_pdf_week") != week or pdf is None:
            continue
        if kw.of_an_earlier_sunday(row, week):
            old.add(key)
        try:
            text = "\n".join(read_pdf_page_texts(pdf))
            if len(re.findall(r"[^\W\d_]{3,}", text)) < 60 and len(before.get(key, ())) < 4:  # a scan is read by the free reader, once
                text = kw._read_picture(pdf)
            papers[key] = text
        except Exception as exc:  # noqa: BLE001 - a paper that cannot be read teaches nothing
            print(f"  paper marks: {key}: {type(exc).__name__}: {exc}")
    return learn(papers, week, path, old=frozenset(old), **how)
