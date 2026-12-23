"""Whose newsletter is it?

A parish's newsletter carries the same marks week after week: the office's phone, its e-mail, its priests, its churches. Hardly any other
newsletter has them. Tried on 23/12/2026: of 71 papers that parish websites gave for 27/12/2026 the 65 real ones carried 17% of their own
parish's marks or more. The other six were a factsheet on Daniel O'Connell, a prayer, an order form, a list, a newsletter of 2021, and
Downpatrick's Mass sheet (it has the parish's name at its head). Of all pairs of neighbours no newsletter passed for the neighbour's, but for those
that bring out one together.

parishes/paper_marks.json holds the marks as scrambled codes: no name, number or address can be read there. It is written after every harvest
(python -m harvester.last_look). Marks that come back stay, those of one week (the dead, the lotto winners) go: it knows a parish better every Sunday.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "parishes" / "paper_marks.json"
ABOUT = ("Whose newsletter is it? The marks of each parish's newsletter that hardly any other has, as scrambled codes, the surest first. "
         "Written after each harvest, read by harvester/paper_marks.py.")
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
def _load(path: str, written: float) -> dict[str, frozenset[str]]:
    return {key: frozenset(codes.split()) for key, codes in json.loads(Path(path).read_text(encoding="utf-8"))["parishes"].items()}


def known(path: Path | None = None) -> dict[str, frozenset[str]]:
    path = Path(path or FILE)
    try:
        return _load(str(path), path.stat().st_mtime)
    except (OSError, ValueError, KeyError, AttributeError):
        return {}


def _share(marks: frozenset[str], found) -> float:
    return len(marks & found) / len(marks) if marks else 0.0


def whose(text: str, key: str, path: Path | None = None) -> str:
    """OURS; ANOTHERS: it carries the marks of another parish, far more than ours; STRANGE: we know this parish's newsletter and this is not
    like it; UNKNOWN: we have no newsletter of this parish to go by."""
    marks, found = known(path), read_marks(text).keys()
    ours = marks.get(key, frozenset())
    share = _share(ours, found) if len(ours & found) >= 3 else 0.0
    least = 1.5 * share if share >= ENOUGH else 0.3
    for other, theirs in marks.items():
        if other != key and len(theirs & found) >= 8 and _share(theirs, found) >= least and _share(ours, theirs) < 0.6 and _share(theirs, ours) < 0.6:
            return ANOTHERS
    return OURS if share >= ENOUGH else STRANGE if len(ours) >= 4 else UNKNOWN


def learn(papers: dict[str, str], path: Path | None = None, *, old: frozenset[str] = frozenset(), fewest: int = 200) -> int:
    """Note what the newsletters of this Sunday ({parish: text}) have that hardly any other has. Returns how many parishes were noted.

    *old*: parishes whose paper is of an earlier Sunday: it shows what is common, no more. Below *fewest* papers nothing is noted: there
    even "envelopes" looks like the mark of one parish.
    """
    path = Path(path or FILE)
    before, found = known(path), {key: marks for key, text in papers.items() if len(marks := read_marks(text)) >= 60}
    if len(found) < fewest:
        return 0
    count = Counter(code for marks in found.values() for code in marks)
    codes = {key: marks.keys() for key, marks in found.items()}
    noted, new = dict(before), {key: marks for key, marks in found.items() if key not in old}
    for key, marks in new.items():
        together = sum(1 for other in codes.values() if len(other & codes[key]) > 0.8 * len(other | codes[key]))  # one newsletter for several parishes
        rare = sorted((code for code in marks if count[code] - together < 3), key=lambda code: (marks[code], count[code], code))
        had = before.get(key, frozenset())
        back = [code for code in rare if code in had]
        if had and len(back) < ENOUGH * len(had):  # quite another paper than those before: it may be the wrong one, so what was known stays
            back = sorted(had)[:MOST // 2]
        noted[key] = [*back, *(code for code in rare if code not in set(back))][:MOST]
    if new:
        lines = ",\n".join(f'  {json.dumps(key)}: "{" ".join(noted[key])}"' for key in sorted(noted) if noted[key])
        path.write_text(f'{{\n "about": {json.dumps(ABOUT)},\n "parishes": {{\n{lines}\n }}\n}}\n', encoding="utf-8")
    return len(new)


def learn_from_the_site(status: dict, path: Path | None = None, published_root: Path | None = None) -> int:
    """After a harvest: the newsletters of its Sunday that are on the site. A paper kept from an earlier Sunday teaches nothing new."""
    from harvester import keep_this_week as kw
    from harvester.bulletin_freshness import read_pdf_page_texts

    week, before, papers, old = str(status.get("target_date") or ""), known(path), {}, set()
    for key, row in (status.get("parishes") or {}).items():
        own = row.get("diagnosis") if isinstance(row.get("diagnosis"), dict) else {}
        pdf = kw._published_pdf(key, published_root or kw.PUBLISHED_PARISH_PDFS)
        if row.get("outcome") != "ok" or row.get("last_pdf_week") != week or pdf is None:
            continue
        if own.get("source") == "also_for_this_sunday":
            old.add(key)
        try:
            text = "\n".join(read_pdf_page_texts(pdf))
            if len(re.findall(r"[^\W\d_]{3,}", text)) < 60 and len(before.get(key, ())) < 4:  # a scan is read by the free reader, once
                text = kw._read_picture(pdf)
            papers[key] = text
        except Exception as exc:  # noqa: BLE001 - a paper that cannot be read teaches nothing
            print(f"  paper marks: {key}: {type(exc).__name__}: {exc}")
    return learn(papers, path, old=frozenset(old))
