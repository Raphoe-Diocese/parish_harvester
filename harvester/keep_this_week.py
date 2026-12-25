"""Keep a parish's newsletter for this week when a later re-run fails.

A mid-week re-harvest (late pickup, Thursday re-runs) fetches every parish
again. On 03/12/2026 a re-run of 13 dioceses found 13 new parishes but lost
18 that already had the 29/11 newsletter: sites timed out, or had already
moved on to next week's page. This module stops that: if the new attempt
fails, and parish_status shows a file was accepted for this same target week,
and its published PDF (docs/parishes/<diocese>/<key>.pdf) is still there, the
harvest reuses that PDF instead of dropping the parish.

Second look (22/12/2026): a re-run of the week of 20/12 "succeeded" with old
files (Avoca's July 2024 holiday schedule, Nenagh's April issue) because this
week's address had already been seen. So in a re-run an ok result is not taken
on trust:

A. the accepted file is proven current: keep it;
B. it is not proven: replace it only with a file that is proven current;
C. no accepted file: gain one only when it is proven current.

All three apply only to a parish that an all-dioceses run already tried for
this week (full_run_week), so the main Sunday run is always a first look. A
published copy printing another week's heading date is never used.

A re-run that brings the accepted paper again (same bytes, or the same address
with nothing in it dated elsewhere) uses the fresh download. The published copy
has been tidied and headed already.

A paper that a person read (parishes/read_by_a_person.json) counts as proven for its week,
whatever its front page prints: Greenhills headed its 20/12/2026 paper "20 November".

The first run of a new week is not affected.

It never applies across weeks: on Sunday the target week is new, so last
week's file is never reused.

One exception, by exact file (23/12/2026). Before Christmas most parishes bring out one paper for
two or three Sundays. On 27/12/2026 the paper of 20/12 is still the parish's newest when it gives the
Masses of the 27th. parishes/also_for_later_sundays.json lists those papers by fingerprint with the
words that prove it (scripts/also_for_later_sundays.py). When the parish has nothing newer,
keep_papers_for_this_sunday_too() keeps the paper, and its page says that it is the paper
of 20/12/2026 and gives this Sunday too. A newer paper always wins, and a harvest that found nothing is
no proof that there is nothing: the paper itself says that no other comes out ("no newsletter until
10th January"), or the parish's own page still hands over that very paper and has none for this Sunday.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import unquote, urlparse

from harvester.config import BASE_DIR, PARISH_STATUS_JSON

PUBLISHED_PARISH_PDFS = BASE_DIR / "docs" / "parishes"
MIN_PDF_BYTES = 2048


def _status_rows(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    rows = data.get("parishes", data) if isinstance(data, dict) else {}
    return rows if isinstance(rows, dict) else {}


def person_read_json(status_path: Path = PARISH_STATUS_JSON) -> Path:
    """The papers a person read, beside parish_status.json. Written by scripts/put_in_parish_paper.py."""
    return Path(status_path).with_name("read_by_a_person.json")


def read_papers(week: str, status_path: Path = PARISH_STATUS_JSON) -> dict[str, str]:
    """{parish: what the person saw} for the papers of *week* that are still the parish's accepted paper."""
    try:
        noted = json.loads(person_read_json(status_path).read_text(encoding="utf-8")).get(week) or {}
    except (OSError, ValueError, AttributeError):
        return {}
    rows = _status_rows(status_path)
    return {key: str(note.get("why") or "") for key, note in noted.items()
            if str(rows.get(key, {}).get("last_pdf_week") or "") == week
            and note.get("sha256") and rows[key].get("last_pdf_sha256") == note["sha256"]}


def later_sundays_json(status_path: Path = PARISH_STATUS_JSON) -> Path:
    """The papers that give a later Sunday's Masses too, beside parish_status.json. Written by scripts/also_for_later_sundays.py."""
    return Path(status_path).with_name("also_for_later_sundays.json")


def _noted(path: Path, week: str) -> dict:
    try:
        noted = json.loads(path.read_text(encoding="utf-8")).get(week)
    except (OSError, ValueError, AttributeError):
        return {}
    return noted if isinstance(noted, dict) else {}


def _notes_for_this_sunday_too(week: str, status_path: Path) -> dict[str, dict]:
    rows = _status_rows(status_path)
    return {key: note for key, note in _noted(later_sundays_json(status_path), week).items()
            if isinstance(note, dict) and note.get("printed") and note.get("sha256")
            and (rows.get(key) or {}).get("last_pdf_sha256") == note["sha256"]}


def papers_for_this_sunday_too(week: str, status_path: Path = PARISH_STATUS_JSON) -> dict[str, str]:
    """{parish: the date printed on its paper} for the accepted papers of an earlier Sunday that give the Masses of *week* too."""
    return {key: str(note["printed"]) for key, note in _notes_for_this_sunday_too(week, status_path).items()}


def of_an_earlier_sunday(row: dict, week: str) -> bool:
    """Is the paper that a parish has for *week* (a row of parish_status.json) one that we had by the Wednesday before: kept for a second Sunday?"""
    seen = str(row.get("last_pdf_first_seen") or "")[:10]
    return bool(seen) and seen <= (date.fromisoformat(week) - timedelta(days=4)).isoformat()


def is_read_paper(key: str, digest: str, week: str, status_path: Path = PARISH_STATUS_JSON) -> bool:
    """True when the file with this fingerprint is the one a person read for *week*, or one that gives that Sunday's Masses
    too: no later check drops it for its date."""
    notes = [_noted(path, week).get(key) or {} for path in (person_read_json(status_path), later_sundays_json(status_path))]
    return bool(digest) and any(note.get("sha256") == digest for note in notes)


def result_is_read_paper(result, week: str, status_path: Path = PARISH_STATUS_JSON) -> bool:
    """The same for a harvest result: a fresh download of that very file, or the published copy kept in its place."""
    from harvester.bulletin_freshness import pdf_sha256

    own = getattr(result, "diagnosis", None)
    kept = own.get("kept_evidence") if isinstance(own, dict) else None
    digest = str(kept.get("last_pdf_sha256") or "") if isinstance(kept, dict) else ""
    file = getattr(result, "file_path", None)
    if not digest and file and Path(file).is_file():
        digest = pdf_sha256(Path(file))
    return is_read_paper(result.key, digest, week, status_path)


def taken_down(pdf: Path) -> bool:
    """True when this published copy is on the list of wrong papers taken down by exact file.

    The list works when the site is put online, so the copy itself stays in docs/ until a harvest replaces it. A second
    run in the same week must not bring it back in new bytes (review of 23/12/2026: Dromore, Greystones, Fairview).
    """
    from harvester.bulletin_freshness import pdf_sha256
    from scripts import withhold_misfiled_kerry as down

    lists = (down.INCIDENTS, down.OLD_INCIDENTS, down.EARLY_INCIDENTS, down.REVIEWED, down.PARISH_IDENTITY_HOLDS)
    return pdf_sha256(Path(pdf)) in {incident.digest for group in lists for incident in group}


def _published_pdf(key: str, root: Path) -> Path | None:
    for path in sorted(Path(root).glob(f"*/{key}.pdf")):
        try:
            if path.stat().st_size > MIN_PDF_BYTES and path.read_bytes()[:5] == b"%PDF-":
                return path
        except OSError:
            continue
    return None


_DATE_TITLE_RE = re.compile(
    r"\b\d{1,2}(?:st|nd|rd|th)?\s*(?:[A-Za-z]{3,9}\s*)?/\s*\d{1,2}(?:st|nd|rd|th)?\s+"
    r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+20\d\d\b",
    re.I,
)


def is_archive_landing_page(pdf: Path) -> bool:
    """True when a PDF is a printed web page listing many dated issues.

    08/12/2026 Glencolmcille: the website's landing page (church photo, the
    "5 / 6 December 2026, 28 / 29 November 2026 ..." dropdown, cookie notice)
    was accepted once, and every later re-run "kept" it as this week's
    newsletter. A real bulletin never lists three or more dated issue titles.
    """
    try:
        from harvester.bulletin_freshness import read_pdf_page_texts

        text = " ".join(read_pdf_page_texts(Path(pdf), max_pages=3))
    except Exception:
        return False
    return len(set(m.group(0).lower() for m in _DATE_TITLE_RE.finditer(text))) >= 3


_PAPER_WORDS_RE = re.compile(
    r"\b(?:mass(?:es)?|aifreann|aifrinn|newsletter|bulletin|nuachtlitir|anniversar\w*|intentions?|collections?|offertory|"
    r"lotto|confessions?|sunday|domhnach|vigil|deceased|baptism|rosary|adoration|christmas|nollaig|easter|envelopes?|"
    r"monday|tuesday|wednesday|thursday|friday|saturday)\b", re.I
)


def picture_without_a_newsletter(pdf: Path) -> bool:
    """True for a paper that is only a picture with hardly a word on it: a prayer, a poster, a blurred thumbnail.

    In December 2026 Killina (three weeks running), Dromore, Greystones and Kilquade stood as newsletters. The free local
    reader finds at most 40 words on each of those, and two of a newsletter's own words; the poorest of the 50 real
    pictures of 20/12/2026 has 85 and four. A page lying on its side is turned before it is judged. When nothing at
    all can be read (the reader failed, or the page is handwriting) the paper is left alone.
    """
    if shutil.which("tesseract") is None:
        return False
    try:
        import pymupdf

        from ocr import sparse_page_ocr as reader

        with pymupdf.open(pdf) as paper:
            if sum(len(page.get_text().split()) for page in paper) >= 60 or not any(page.get_images() for page in paper):
                return False
            count = min(paper.page_count, 2)
        images = [image for i in range(count) if (image := reader.render_pdf_page_image(pdf, i, dpi=150)) is not None]
        if not images:
            return False
        found = 0
        for turn in (0, 90, 270, 180):
            text = " ".join(reader._tesseract_image(image.rotate(turn, expand=True) if turn else image, psm=3) for image in images)
            words = len(re.findall(r"[^\W\d_]{3,}", text))
            if words >= 60 or len({m.lower() for m in _PAPER_WORDS_RE.findall(text)}) >= 4:
                return False
            found += words
    except Exception:  # noqa: BLE001 - a paper that cannot be looked at is not judged here
        return False
    return found > 0


ANOTHER_DOCUMENT = "not_this_sundays_newsletter"
_NOTHING_YET_RE = re.compile(r"not (?:yet )?been uploaded|not (?:yet )?available|page (?:was )?not found|coming soon", re.I)
_SURE_OF_THE_DATE = ("front_page", "masthead", "weighed", "liturgical", "church_name", "ocr")  # read on the paper, not in its address
_WEEKDAYS = ("mon|luain", "tue|máirt", "wed|céadaoin", "thu|déardaoin", "fri|h?aoine", "sat|sath?airn", "sun|domhnaigh")
_MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
# "Sunday 27th", "Sun. 27 Dec", "Saturday December 26th", "Dé Domhnaigh 27ú"; not "Sunday 10am", "Sunday 9.30".
_WEEKDAY_AND_DAY_RE = re.compile(
    rf"\b({'|'.join(_WEEKDAYS)})\w*\.?,?\s*(?:the\s+)?(?:(\d{{1,2}})(?!\d|\s*[.:]\s*\d|\s*(?:[ap]\.?m\b|[ri]\.\s?n\b|noon|o.clock))(?:st|nd|rd|th|ú)?"
    rf"(?:\s*(?:of\s+)?({_MONTHS})[a-z]*)?|({_MONTHS})[a-z]*\.?\s*(\d{{1,2}})(?!\d))", re.I)
_MASS_INTENTION_RE = re.compile(r"\b(?:died|r\.?i\.?p|late|memory|born)\b|\d[.:]\d\d|\d\s*[ap]\.?m\b", re.I)  # "Sunday 10am Mary Byrne, died 3rd May 2019"
_MONTH_AND_YEAR_RE = re.compile(rf"\b({_MONTHS})[a-z]*\.?,?\s+(20[12]\d)(?!\d)", re.I)


def _dates_with_a_year(text: str) -> set[date]:
    """"27th December 2026", "Dec 27, 2026", "27.12.26"."""
    found = set()
    for m in _LINE_DATE_RE.finditer(text):
        year, word = m["y"] or m["y2"] or m["y3"], m["m"] or m["m2"]
        try:
            if year:
                month = _MONTHS.split("|").index(word[:3].lower()) + 1 if word else int(m["m3"])
                found.add(date(2000 + int(year) % 100, month, int(m["d"] or m["d2"] or m["d3"])))
        except ValueError:
            pass
    return found


def _days_with_their_weekday(text: str, start: date) -> tuple[set[date], int]:
    """The days of the three weeks from *start* that a paper names with the right weekday, and how many it names with a wrong
    one: "Thursday 25th December" is of another year."""
    from datetime import timedelta

    near = [start + timedelta(days=n) for n in range(-7, 21)]
    right, wrong = set(), 0
    for m in _WEEKDAY_AND_DAY_RE.finditer(text):
        weekday = next(i for i, names in enumerate(_WEEKDAYS) if re.match(names, m[1], re.I))
        month = _MONTHS.split("|").index((m[3] or m[4])[:3].lower()) + 1 if m[3] or m[4] else 0
        for day in near:
            if day.day == int(m[2] or m[5]) and month in (0, day.month):
                right |= {day} if day.weekday() == weekday and day >= start else set()
                wrong += bool(month) and day.weekday() != weekday
    return right, wrong


def _in_these_weeks(days: list[tuple[int, int, int | None]], start: date) -> set[date]:
    """(day, month, year or None), as far as they fall in the three weeks from *start*."""
    from datetime import timedelta

    near = {start + timedelta(days=n) for n in range(21)}
    return {day for day in near for d, m, y in days if (day.day, day.month) == (d, m) and y in (None, day.year)}


def _old_address(url: str, target: date) -> date | None:
    """The last day that an address can be of, when all it says about its time is more than two months ago."""
    from datetime import timedelta

    path = unquote(urlparse(url).path)
    said = [date(int(y), int(m), 28) for y, m in re.findall(r"/(20[1-4]\d)/(0[1-9]|1[0-2])/", path)]
    said += [date(int(y), 12, 31) for y in re.findall(r"(?<!\d)(20[1-4]\d)(?!\d|/(?:0[1-9]|1[0-2])/)", path)]
    return max(said) if said and max(said) < target - timedelta(days=62) else None


def _of_that_time(day: date, then: date) -> bool:
    """True when *day* fell on the same weekday around *then*: 27 December was a Sunday in 2020 too."""
    around = [day.replace(year=then.year + n, day=min(day.day, 28) if day.month == 2 else day.day) for n in (-1, 0, 1)]
    return min(around, key=lambda d: abs((d - then).days)).weekday() == day.weekday()


_PLAIN_WORDS_RE = re.compile(r"(?i)\b(?:the|and|for|of|with|will|mass|parish|sunday|church|agus|aifreann|domhnach|pharóiste)\b")


def _read_picture(pdf: Path) -> str:
    """The words that the free local reader finds on the first two pages of a scan, turned until they can be read."""
    if shutil.which("tesseract") is None:
        return ""
    import pymupdf

    from ocr import sparse_page_ocr as reader

    with pymupdf.open(pdf) as paper:
        count = min(paper.page_count, 2) if any(page.get_images() for page in paper) else 0
    images = [image for i in range(count) if (image := reader.render_pdf_page_image(pdf, i, dpi=150)) is not None]
    best, most = "", -1
    for turn in (0, 90, 270, 180) if images else ():
        text = "\n".join(reader._tesseract_image(image.rotate(turn, expand=True) if turn else image, psm=3) for image in images)
        plain = len(_PLAIN_WORDS_RE.findall(text))  # upside down it finds hundreds of "words" too: "HOYNHS", "azalldOd" (Ratoath)
        if plain >= 12 and len(re.findall(r"[^\W\d_]{3,}", text)) >= 60:
            return text
        if (plain, len(text)) > (most, len(best)):
            best, most = text, plain
    return best


def another_document(pdf: Path, url: str, target: date, last: Path | None = None, last_url: str = "") -> str:
    """Why *pdf* cannot be the newsletter for *target*, or "". *last*: the paper of this parish that is up, from *last_url*.

    When a parish has nothing new yet, the harvest looks further on its website and brings home what it finds. Asked on
    23/12/2026 for 27/12, 19 of 87 papers it took were a newsletter of September, of 2021 or 2022, a holiday list of July 2024,
    a page of Christmas 2025, a rota, a standing order form. A paper that shows its date passes at once. Another one must not
    be of another year or come from an old address, it must name a day from this week on (a scan is read for it by the free
    local reader), and it must have some words in common with the parish's own newsletter. Of the 551 newsletters of
    20/12/2026 this refuses one, and it was wrong: a poster of June 2026.
    """
    from datetime import timedelta

    from harvester.bulletin_freshness import _dates_on_line, _issue_schedule_covers_target_sunday, read_pdf_page_texts, saved_bulletin_issue_date, week_window

    start = week_window(target)[0]
    found, way = saved_bulletin_issue_date(pdf, target=target, url=url)
    dated = found is not None and start <= found <= target
    if dated and way in _SURE_OF_THE_DATE:
        return ""
    pages, words = read_pdf_page_texts(pdf), _words(pdf)
    if 0 < len(words) < 60 and _NOTHING_YET_RE.search(re.sub(r"\s+", " ", " ".join(pages))):
        return "it says that nothing has been uploaded yet"
    read = _read_picture(pdf) if len(words) < 60 else ""
    pages = [*pages, read]
    text = re.sub(r"\s+", " ", " ".join(pages))
    printed = _dates_with_a_year(text)
    if any(start <= day <= target for day in printed):
        return ""
    right, wrong = _days_with_their_weekday(text, start)
    heads = ["\n".join(line for line in page.split("\n") if not _MASS_INTENTION_RE.search(line)) for page in pages]
    front = _first_heading_dates(heads, target)
    week = {((start + timedelta(days=n)).month, (start + timedelta(days=n)).day) for n in range(8)}
    past = {day for head in heads for day in _dates_with_a_year(re.sub(r"\s+", " ", head)) if (day.month, day.day) in week and day < start}
    if past and all(_of_that_time(day, max(past)) for day in right):  # the days of 2020 fell as these do
        if not front or max(front) in past:  # a date further down is somebody's anniversary
            return f"it is of another year ({max(past):%d/%m/%Y})"
    elif past:  # "Sunday 3rd January 2026" on the paper of 03/01/2027: the slip of every New Year
        front = [day for day in front if day not in past]
    if not right and wrong >= 2:
        return "its days are those of another year"
    if dated:  # its address names this Sunday: Newsletter-Dec-27th.pdf. Islandeady's paper of 6 December stood there under "20-12-2026"
        before = {day for day in _days_with_their_weekday(text, start - timedelta(days=21))[0] if day < start}
        return "its days are before this week" if len(before) >= 3 and not right else ""
    old = _old_address(url, target)  # many parishes put every new paper at one old address
    if old and old != _old_address(last_url, target) and not (right and not any(_of_that_time(day, old) for day in right)):
        return f"its address is of {old:%m/%Y}"
    # Without a weekday or a year, two weeks ahead and no more: the 24th January of a paper of last January is not to come.
    named = {day for page in pages for line in page.split("\n") for day in _line_dates(line, target) if start <= day < start + timedelta(days=21)}
    irish = {day for page in pages for line in page.split("\n") if re.search(r"nollaig|nollag|eanáir|eanair", line, re.I) for day in _in_these_weeks(_dates_on_line(line), start)}
    named |= right | irish | {day for day in printed if start <= day <= target + timedelta(days=45)}
    if not named and (read or not words):
        months = {date(int(year), _MONTHS.split("|").index(month[:3].lower()) + 1, 28) for month, year in _MONTH_AND_YEAR_RE.findall(text)}
        past = [day for day in printed | months if day < start - timedelta(days=7)]
        if past and len(past) == len(printed | months):
            return f"its picture is dated {max(past):%m/%Y}"
        return "nothing that can be read on this picture shows which Sunday it is for"
    if front and max(front) < start and (len(named) < 3 or max(front) < target - timedelta(days=200)):
        # A double issue put up late: headed 20/12, with the Masses of 27/12.
        if not (max(front) >= start - timedelta(days=7) and _issue_schedule_covers_target_sunday(pdf, target, max(front))):
            return f"its front is dated {max(front):%d/%m/%Y}"
    if not named:
        return "it names no day from this week on"
    if last is not None and not read:
        ours = _words(last)
        if len(ours) >= 60 and len(ours & words) < 0.12 * len(ours | words):
            return "it has hardly a word in common with this parish's newsletter"
    return ""


def not_this_parishs(pdf: Path, key: str, parish: str) -> str:
    """Why *pdf* is no newsletter of this parish, going by the marks that its newsletter carries every week (paper_marks.py), or ""."""
    from harvester import paper_marks
    from harvester.bulletin_freshness import read_pdf_page_texts
    from harvester.last_look import headed, names_parish

    if len(paper_marks.known().get(key, ())) < 4:
        return ""
    text = "\n".join(read_pdf_page_texts(pdf))
    if len(re.findall(r"[^\W\d_]{3,}", text)) < 60:
        text = f"{text}\n{_read_picture(pdf)}"
    if len(re.findall(r"[^\W\d_]{3,}", text)) < 40:
        return ""  # a scan that the free reader cannot read
    owner = paper_marks.whose(text, key)
    head = re.sub(r"\s+", " ", text).strip()[:300]
    if owner == paper_marks.ANOTHERS and not headed(head, parish, together=True):
        return "it is another parish's newsletter"
    if owner == paper_marks.STRANGE and not names_parish(head, parish, part=True):
        return "it has nothing of this parish's newsletter in it"
    return ""  # Downpatrick's Mass sheet for Christmas Day has none of the marks, but "Parish of Downpatrick" at its head


def refuse_other_documents(results: list, target: date, published_root: Path = PUBLISHED_PARISH_PDFS, status_path: Path = PARISH_STATUS_JSON) -> dict[str, str]:
    """Turn away what the harvest took for this Sunday's newsletter and is not. Returns {parish: why}."""
    from harvester.bulletin_freshness import FreshnessVerdict, mark_result_stale
    from harvester.last_look import a_neighbours

    refused, rows = {}, _status_rows(status_path)
    for result in results:
        own = result.diagnosis if isinstance(getattr(result, "diagnosis", None), dict) else {}
        file = Path(result.file_path) if getattr(result, "file_path", None) else None
        if result.status != "ok" or result.is_stale or file is None or not file.is_file() or own.get("source") == "parish_upload":
            continue
        if result_is_read_paper(result, target.isoformat()):
            continue  # a person read this very file and found it to be this week's
        url, last_url = str(result.url or ""), str((rows.get(result.key) or {}).get("url") or "")
        try:
            why = another_document(file, url, target, _published_pdf(result.key, published_root), last_url) \
                or not_this_parishs(file, result.key, str(getattr(result, "display_name", "") or ""))
            if not why and (theirs := a_neighbours(result.key, url, last_url, rows)):
                why = f"it is called after {theirs}, a parish on the same website"
        except Exception as exc:  # noqa: BLE001 - a paper that cannot be looked at is not judged here
            print(f"  ⚠️  {result.key}: could not be judged: {type(exc).__name__}: {exc}")
            continue
        if why:
            mark_result_stale(result, FreshnessVerdict(status="stale", reason=f"{ANOTHER_DOCUMENT}: {why}"))
            refused[result.key] = why
    return refused


NO_PROOF_ERROR = "second look: no proof this is this week's newsletter"
_SAFEGUARDING_TITLE_RE = re.compile(r"safeguarding\s+(?:children\s+)?(?:newsletter|news\b)", re.I)


_MONTH_WORD = (
    r"(?:january|february|march|april|may|june|july|august|september|october|november|"
    r"december|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec)(?![a-z])\.?"
)
_LINE_DATE_RE = re.compile(
    rf"(?<![\d/.])(?:(?P<d>\d{{1,2}})\s*(?:st|nd|rd|th)?\s*(?:of\s+)?(?P<m>{_MONTH_WORD})"
    r"(?:\s*,?\s*(?P<y>20\d\d)(?:st|nd|rd|th)?)?"
    rf"|(?<![a-z])(?P<m2>{_MONTH_WORD})\s*(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?(?![\d.:])"
    r"(?:\s*,?\s*(?P<y2>20\d\d))?"
    r"|(?P<d3>\d{1,2})[./](?P<m3>\d{1,2})[./](?P<y3>(?:20)?\d\d)(?!\d))",
    re.I,
)
_HEADING_WORD_RE = re.compile(r"(?i)\b(?:newsletter|bulletin|sunday|advent)\b")
_NOTICE_WORD_RE = re.compile(
    r"(?i)\b(?:draw|bingo|meeting|concert|collection|clos(?:e|es|ed|ing)|anniversar\w*|next|last)\b"
)
# What may stand beside a date that is "alone on its line".
_DATE_FILLER_RE = re.compile(
    r"(?i)\b(?:(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|satur|sat|sun)(?:day)?|to|and|weekend|of)\b"
    r"|\d{1,2}\s*(?:st|nd|rd|th)\b|20\d\d|[^a-z]+"
)


# "20th & 21st December", "19th/SUNDAY20th December": the first day shares the month.
_SHARED_MONTH_DAY_RE = re.compile(
    r"(?<![\d.:])(\d{1,2})(?:st|nd|rd|th)\s*(?:&|/|-|–|and\b|to\b)\s*(?:(?:sat|sun)[a-z]*\s*)?$", re.I
)


def _line_dates(line: str, target: date) -> list[date]:
    found: list[date] = []
    for m in _LINE_DATE_RE.finditer(line):
        day = int(m.group("d") or m.group("d2") or m.group("d3"))
        word = m.group("m") or m.group("m2")
        month = _MONTHS.split("|").index(word[:3].lower()) + 1 if word else int(m.group("m3"))
        printed = m.group("y") or m.group("y2") or m.group("y3")
        years = (
            [int(printed) % 100 + 2000] if printed
            else [target.year - 1, target.year, target.year + 1]
        )
        days: list[date] = []
        for year in years:
            try:
                days.append(date(year, month, day))
            except ValueError:
                pass
        if not days:
            continue
        best = min(days, key=lambda d: abs((d - target).days))
        found.append(best)
        first = _SHARED_MONTH_DAY_RE.search(line[: m.start()])
        if word and first:
            try:
                found.append(best.replace(day=int(first.group(1))))
            except ValueError:
                pass
    return found


def _first_heading_dates(pages: list[str], target: date) -> list[date]:
    """Dates on the first masthead or heading line that has any; notices skipped.

    Further down, a line dated only after the week is a Mass timetable entry
    ("Saturday 26th December"), not the masthead. Older dates count anywhere.
    """
    from harvester.bulletin_freshness import whole_week_is_its_sunday
    from harvester.utils import join_split_years

    for number, page in enumerate(pages):
        previous, position = "", 0
        for raw in whole_week_is_its_sunday(page, target).splitlines():
            line = join_split_years(" ".join(raw.split()))
            if not line:
                continue
            before, previous = previous, line
            position += 1
            dates = _line_dates(line, target)
            if not dates or len(line) > 120 or _NOTICE_WORD_RE.search(line):
                continue
            if min(dates) > target and (number > 0 or position > 5):
                continue
            if _HEADING_WORD_RE.search(line):
                return dates
            alone = not _DATE_FILLER_RE.sub("", _LINE_DATE_RE.sub("", line))
            # A bare date under "Christmas draw" belongs to the draw.
            if alone and not _NOTICE_WORD_RE.search(before):
                return dates
    return []


def kept_evidence(row: dict, week: str) -> dict:
    fields = ("last_pdf_sha256", "last_pdf_text_sha256", "last_pdf_first_seen")
    return {**{f: row[f] for f in fields if row.get(f)}, "last_pdf_week": week}


def proven_current(pdf: Path | None, url: str, target: date) -> tuple[bool, str]:
    """(proven, why) using only what is printed in the file or in its own name.

    The ?bulletin_date= stamp, the upload folder and the harvest week are
    never proof. A printed issue date outside the week beats the file name.
    """
    from harvester.bulletin_freshness import (
        _ocr_first_page_text,
        church_calendar_refusal,
        file_name_dated_elsewhere,
        read_pdf_page_texts,
        saved_bulletin_issue_date,
        wrong_year_slip,
    )
    from harvester.report import _pdf_error_page_reason
    from harvester.utils import extract_date_from_string

    if pdf is None or not Path(pdf).is_file():
        return False, "no file"
    pdf = Path(pdf)
    if _pdf_error_page_reason(pdf):
        return False, "web error page"
    # The path's last part only: no query stamp and no upload folder.
    name = unquote(urlparse(str(url or "")).path).rsplit("/", 1)[-1]
    front = next(iter(read_pdf_page_texts(pdf, max_pages=1)), "")
    if "safeguard" in name.lower() or _SAFEGUARDING_TITLE_RE.search(front[:300]):
        return False, "safeguarding paper"
    if is_archive_landing_page(pdf):
        return False, "printed web page listing many issues"
    if picture_without_a_newsletter(pdf):
        return False, "a picture, not a newsletter"
    refusal = church_calendar_refusal(pdf, target)
    if refusal:
        return False, f"printed date: {refusal}"
    # The issue's own weekend (Friday to Sunday), not the whole harvest week:
    # St John's 13/12 paper prints "14 December" (22/12/2026).
    start, end = target - timedelta(days=2), target
    found, way = saved_bulletin_issue_date(pdf, target=target, url=url)
    if way == "weighed":
        return True, f"printed date {target.isoformat()} (weighed)"
    found, way = saved_bulletin_issue_date(pdf, target=target, url=None)
    if way == "weighed":  # only the file's own name speaks against it: go by the printed heading alone
        found, way = target, "front_page"
    if found is not None and not start <= found <= end:
        return False, f"printed date {found.isoformat()} is not this weekend"
    if way == "front_outside":
        return False, "front page is dated outside the week"
    # A date inside a notice ("Christmas draw 20th December") proves nothing,
    # and an older masthead or heading date beats it.
    pages = read_pdf_page_texts(pdf)
    if not any(page.strip() for page in pages):
        pages = [_ocr_first_page_text(pdf)]
    heading = _first_heading_dates(pages, target)
    if heading and not any(start <= d <= end for d in heading):
        return False, f"heading date {heading[0].isoformat()} is not this weekend"
    if way == "church_name" and file_name_dated_elsewhere(url, target):
        return False, "file name is dated in another week"
    if found is not None and (heading or way in {"liturgical", "church_name"}):
        return True, f"printed date {found.isoformat()} ({way})"
    named = target if wrong_year_slip(name, target) else extract_date_from_string(name)
    if named is not None and start <= named <= end:
        return True, f"file name dated {named.isoformat()}"
    return False, "no printed date or dated file name for this weekend"


# Reasons from proven_current that show a file is some other paper.
_OTHER_PAPER = (
    "printed date", "heading date", "front page", "web error", "safeguarding", "printed web page", "a picture",
)


def _same_bytes(row: dict, result) -> bool:
    from harvester.bulletin_freshness import pdf_sha256

    sha = str(row.get("last_pdf_sha256") or "")
    return bool(sha and result.file_path and Path(result.file_path).is_file() and pdf_sha256(Path(result.file_path)) == sha)


def _same_paper(row: dict, result, proven: bool, why: str) -> bool:
    from harvester.bulletin_freshness import _without_issue_stamp

    if _same_bytes(row, result):
        return True
    # A failed row's address may belong to the failed attempt. A permanent
    # address can be overwritten, so a file dated elsewhere is not the same.
    old = str(row.get("url") or "") if row.get("outcome") == "ok" else ""
    if not old or _without_issue_stamp(old) != _without_issue_stamp(str(result.url or "")):
        return False
    return proven or not why.startswith(_OTHER_PAPER)


def _dated_outside_week(pdf: Path, target: date) -> bool:
    """True when the published copy prints a heading date from another week.

    A one-parish run can move last_pdf_week on while docs/parishes still holds
    last Sunday's paper.
    """
    from harvester.bulletin_freshness import (
        read_pdf_page_texts,
        saved_bulletin_issue_date,
        week_window,
        weighed_as_this_week,
    )

    start, end = week_window(target)
    heading = _first_heading_dates(read_pdf_page_texts(pdf), target)
    # Athlone's first dated line is its column for "Monday 21st December - Sunday 27th December",
    # so its real 20/12/2026 paper was dropped when the website was slow. Weigh such a paper;
    # a heading from before this week is never excused.
    if not any(d < start for d in heading) and weighed_as_this_week(read_pdf_page_texts(pdf, 2), target)[0]:
        return False
    if heading:
        return not any(start <= d <= end for d in heading)
    found, _way = saved_bulletin_issue_date(pdf, target=target, url=None)
    return found is not None and not start <= found <= end


def _words(pdf: Path) -> set[str]:
    from harvester.bulletin_freshness import read_pdf_page_texts

    return set(re.findall(r"[^\W_]{2,}", " ".join(read_pdf_page_texts(Path(pdf))).lower()))


def _is_that_paper(row: dict, ours: Path | None, file: Path | None) -> bool:
    """True when *file* is the paper we have: the same file, the same words, or nearly the same (a web page printed again,
    a paper saved again with one line put right)."""
    from harvester.bulletin_freshness import pdf_sha256, pdf_text_sha256

    if file is None or not Path(file).is_file():
        return False
    if row.get("last_pdf_sha256") and pdf_sha256(Path(file)) == row["last_pdf_sha256"]:
        return True
    if row.get("last_pdf_text_sha256") and pdf_text_sha256(Path(file)) == row["last_pdf_text_sha256"]:
        return True
    if ours is None:
        return False
    here, there = _words(ours), _words(Path(file))
    return len(here) >= 40 and len(here & there) >= 0.9 * len(here | there)


def _what_is_there(result, row: dict, ours: Path | None, printed: date, target: date) -> str:
    """What the harvest met at the parish: "same" (the paper we have is still the one there), "other" (another one, whether
    it was taken or refused) or "" (nothing that settles it)."""
    from harvester.bulletin_freshness import read_pdf_page_texts

    own = result.diagnosis if isinstance(getattr(result, "diagnosis", None), dict) else {}
    why = str(getattr(result, "stale_reason", "") or own.get("stale_reason") or "")
    first, aside = (Path(file) if file and Path(file).is_file() else None for file in (getattr(result, "file_path", None), getattr(result, "refused_path", None)))
    if (getattr(result, "status", "") != "ok" or getattr(result, "is_stale", False)) and _is_that_paper(row, ours, aside):
        return "same"  # refused at its usual place for its date; whatever was found further on was refused too
    if why.startswith(ANOTHER_DOCUMENT):
        return ""  # a rota, a paper of another year: it says nothing about the newsletter
    if met := first or aside:
        if _is_that_paper(row, ours, met):
            return "same"
        heading = _first_heading_dates(read_pdf_page_texts(met), target)
        return "" if heading and max(heading) < printed else "other"  # one older than ours says nothing about the newest
    if why.startswith("unchanged_pdf"):
        return "same"
    return "other" if getattr(result, "is_stale", False) or getattr(result, "error", "") == NO_PROOF_ERROR else ""


# The website answered and its list was read, but no paper for this Sunday stood there. A website that did not answer, a
# file that was too long or another parish's, a recipe that no longer fits: those say nothing.
_NONE_FOR_THIS_SUNDAY = re.compile(
    r"no dated (?:bulletin|newsletter)|no sunday bulletin|did not resolve to a real file|no bulletin page images matching|"
    r"no file dated this week|no current (?:bulletin|newsletter)|proved stale|only stale dated|no scanner photo|"
    rf"did not find a matching document|{ANOTHER_DOCUMENT}", re.I)


def keep_papers_for_this_sunday_too(
    results: list,
    target: date,
    raw_dir: Path,
    status_path: Path = PARISH_STATUS_JSON,
    published_root: Path = PUBLISHED_PARISH_PDFS,
    look_again=None,
) -> dict[str, str]:
    """Keep the paper of an earlier Sunday that gives this Sunday's Masses too, when the parish has nothing newer.

    Only the papers listed by exact file in parishes/also_for_later_sundays.json. Returns {parish: how we know}.

    A harvest that found nothing proves nothing: on Sunday 20/12/2026 it came back empty-handed from 113 parishes that had
    a newsletter the week before, and 72 of them had a new one (all 8 whose website did not answer). So a paper stays when
    - the paper itself says that no other comes out for this Sunday ("no_other" in the list), or
    - the parish still has that very paper up as its newest, or
    - its list has none for this Sunday, and asked for the Sunday of our paper (*look_again*) it hands over that very paper:
      the page works, the recipe fits, and there is nothing newer, or
    - an earlier run of this week proved it already.
    """
    from harvester.fetcher import FetchResult

    notes = _notes_for_this_sunday_too(target.isoformat(), status_path)
    rows = _status_rows(status_path) if notes else {}
    ours: dict[str, Path] = {}
    how: dict[int, str] = {}
    ask: dict[str, list[int]] = {}
    for i, result in enumerate(results):
        note, row = notes.get(result.key), rows.get(result.key) or {}
        if note is None or row.get("outcome") == "disabled":
            continue
        own = result.diagnosis if isinstance(getattr(result, "diagnosis", None), dict) else {}
        took = getattr(result, "status", "") == "ok" and not getattr(result, "is_stale", False)
        source = _published_pdf(result.key, published_root)
        if source is None or taken_down(source):
            continue
        ours[result.key] = source
        met = _what_is_there(result, row, source, date.fromisoformat(note["printed"]), target)
        if took and (own.get("source") == "parish_upload" or met == "other"):
            continue  # something newer: that is the paper for this Sunday
        if note.get("no_other"):
            how[i] = f"it says itself: {note['no_other']}"
        elif met == "same":
            how[i] = "it is still the newest one there"
        elif not met and row.get("last_pdf_week") == target.isoformat():
            how[i] = "an earlier run of this week found nothing newer, and neither did this one"
        elif not met and _NONE_FOR_THIS_SUNDAY.search(str(getattr(result, "error", "") or "")):
            ask.setdefault(str(note["printed"]), []).append(i)
    for printed, places in ask.items() if look_again else ():
        found = {r.key: r for r in look_again([results[i].key for i in places], date.fromisoformat(printed))}
        for i in places:
            again = found.get(results[i].key)
            if again is not None and again.status == "ok" and _is_that_paper(rows[again.key], ours[again.key], again.file_path):
                how[i] = "its page still gives that paper and has none for this Sunday"
    kept: dict[str, str] = {}
    for i, why in sorted(how.items()):
        result = results[i]
        source, row, printed = ours[result.key], rows[result.key], str(notes[result.key]["printed"])
        Path(raw_dir).mkdir(parents=True, exist_ok=True)
        dest = Path(raw_dir) / f"{result.key}.pdf"
        shutil.copyfile(source, dest)
        results[i] = FetchResult(
            key=result.key,
            display_name=result.display_name,
            status="ok",
            url=str(row.get("url") or result.url or ""),
            file_path=dest,
            file_type="pdf",
            diagnosis={
                "source": "also_for_this_sunday",
                "kept_from": str(source.relative_to(BASE_DIR)) if source.is_relative_to(BASE_DIR) else str(source),
                "new_attempt_error": str(getattr(result, "error", "") or getattr(result, "stale_reason", "") or "")[:300],
                "kept_evidence": kept_evidence(row, target.isoformat()),
                "printed": printed,
                "second_look": f"the paper of {printed} gives this Sunday's Masses too, and {why}",
            },
        )
        kept[result.key] = why
    return kept


def keep_this_weeks_good(
    results: list,
    target: date,
    raw_dir: Path,
    status_path: Path = PARISH_STATUS_JSON,
    published_root: Path = PUBLISHED_PARISH_PDFS,
) -> list[str]:
    """Swap failed or unproven results for this week's published PDF.

    Returns the keys whose published PDF was kept. In a re-run, an ok result
    for a parish with no accepted file and no proof becomes an error.
    """
    from harvester.fetcher import FetchResult

    rows = _status_rows(status_path)
    week = target.isoformat()
    read = read_papers(week, status_path)
    kept: list[str] = []
    for i, result in enumerate(results):
        ok = getattr(result, "status", "") == "ok"
        stale = bool(getattr(result, "is_stale", False))
        own = getattr(result, "diagnosis", None)
        own = own if isinstance(own, dict) else {}
        row = rows.get(result.key)
        row = row if isinstance(row, dict) else {}
        rerun = str(row.get("full_run_week") or "") == week
        # A newsletter the parish uploaded itself is its own proof.
        if ok and (not rerun or own.get("source") == "parish_upload"):
            continue
        if row.get("outcome") == "disabled":
            continue
        # last_pdf_week only moves when a harvest accepts a file, and the
        # published slice is deleted once a parish stops being ok at OCR time,
        # so together they prove an accepted file for this week. The row's
        # outcome itself may already say failed from an earlier re-run.
        source = None
        outdated = wrong = False
        if str(row.get("last_pdf_week") or "") == week:
            source = _published_pdf(result.key, published_root)
            wrong = source is not None and taken_down(source)
            if wrong:
                source, outdated = None, True
            seen = source is not None and result.key in read
            if source is not None and not seen and is_archive_landing_page(source):
                # Never copied back, but the very same download may still pass below
                # (Rathdowney's real paper lists three weekends).
                source, outdated = None, True
            if source is not None and not seen and _dated_outside_week(source, target):
                source, outdated = None, True

        rule, why = "", ""
        new_proven = False
        if ok and not stale:
            new_proven, why = proven_current(result.file_path, result.url, target)
        if source is None:
            if ok and not stale:
                again = wrong and _same_bytes(row, result)
                if outdated and not wrong and _same_paper(row, result, new_proven, why):
                    # The very file the full run accepted: a stray old date in its text must not drop it.
                    result.diagnosis = {**own, "second_look": "same paper: fresh download used"}
                    continue
                if new_proven and not again:
                    note = "replaced" if outdated else "gained"
                    result.diagnosis = {**own, "second_look": f"{note}: {why}"}
                else:
                    results[i] = FetchResult(
                        key=result.key,
                        display_name=result.display_name,
                        status="error",
                        url=result.url,
                        error=NO_PROOF_ERROR,
                        diagnosis={**own, "second_look": f"refused: {'the paper that was taken down' if again else why}"},
                    )
            continue
        if ok:
            if not stale and _same_paper(row, result, new_proven, why):
                result.diagnosis = {**own, "second_look": "same paper: fresh download used"}
                continue
            # A failed row's address may belong to the failed attempt.
            old_url = str(row.get("url") or "") if row.get("outcome") == "ok" else ""
            old_proven, old_why = (
                (True, f"read by a person: {read[result.key]}") if result.key in read
                else proven_current(source, old_url, target)
            )
            if old_proven:
                rule, why = "A", f"kept file is proven current: {old_why}"
            elif new_proven:
                result.diagnosis = {**own, "second_look": f"replaced: {why}"}
                continue
            else:
                rule, why = "B", f"no proof the new file is current; kept file: {old_why}"
        raw_dir = Path(raw_dir)
        raw_dir.mkdir(parents=True, exist_ok=True)
        dest = raw_dir / f"{result.key}.pdf"
        shutil.copyfile(source, dest)
        diagnosis = {
            "source": "kept_this_week",
            "kept_from": str(source.relative_to(BASE_DIR)) if source.is_relative_to(BASE_DIR) else str(source),
            "new_attempt_error": str(getattr(result, "error", "") or "")[:300],
        }
        # The published copy differs from the download it came from. Keep the
        # accepted file's fingerprint so nothing looks new.
        if row.get("last_pdf_sha256"):
            diagnosis["kept_evidence"] = kept_evidence(row, week)
        if rule:
            diagnosis.update(rule=rule, why=why, refused_url=str(result.url or "")[:300])
        results[i] = FetchResult(
            key=result.key,
            display_name=result.display_name,
            status="ok",
            url=str(row.get("url") or result.url or ""),
            file_path=dest,
            file_type="pdf",
            diagnosis=diagnosis,
        )
        kept.append(result.key)
    return kept
