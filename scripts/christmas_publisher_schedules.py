"""Reviewed parish-issued schedules that do not depend on a mega-PDF map."""
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

CONFIG = Path(__file__).resolve().parents[1] / "parishes/christmas_publisher_schedules.json"
_YOUGHAL_SCHEDULE = "https://www.youghalcatholicparish.com/"
_YOUGHAL_DECEMBER_PDF = _YOUGHAL_SCHEDULE + "_files/ugd/2e9a08_3e2a9686e8b84fac8365aee5df4e8736.pdf"
CLOCK = re.compile(r"(?<![\d:.])(?:(1[0-2]|0?[1-9])\s*(?:[.:]\s*([0-5]\d))?\s*([ap])\.?m\b|(?:12\s*)?(noon|midnight)\b)", re.I)


def archive_path(folder, key, bulletin_date, year):
    """Site path of the permanent copy of the bulletin a reviewed line was read from."""
    return f"/archive/christmas-{year}/{folder}/{key}-{bulletin_date}.pdf"


def _clocks(text):
    out = set()
    for hour, minute, suffix, named in CLOCK.findall(text):
        if named:
            out.add("12:00" if named.lower() == "noon" else "00:00")
        else:
            out.add(f"{int(hour) % 12 + 12 * (suffix.lower() == 'p'):02d}:{int(minute or 0):02d}")
    return out


_WEEKDAY_FORMS = {
    "Monday": r"Mon(?:day)?", "Tuesday": r"Tue(?:s|sday)?", "Wednesday": r"Wed(?:nesday)?",
    "Thursday": r"Thu(?:r|rs|rsday)?", "Friday": r"Fri(?:day)?", "Saturday": r"Sat(?:urday)?",
    "Sunday": r"Sun(?:day)?",
}
_DECEMBER = re.compile(r"\bDec(?:ember)?\b", re.I)


_WEEKDAY_ANY = re.compile(r"\b(?:" + "|".join(_WEEKDAY_FORMS.values()) + r")\b", re.I)
_ORDINAL_DAY = re.compile(r"(?<![\d:.])(\d{1,2})(?:st|nd|rd|th)\b", re.I)
_DAY_MONTH = re.compile(r"(?<![\d:.])(\d{1,2})(?:st|nd|rd|th)?\s*(?:of\s+)?Dec(?:ember)?\b|\bDec(?:ember)?\b\.?\s*(\d{1,2})(?!\d)", re.I)
_YEAR = re.compile(r"(?<![\d:.,])(?:19|20)\d\d(?!\d)(?!\s*[ap]\.?m\b)", re.I)


def _other_year_printed(excerpt, year):
    return any(m.group(0) != str(year) for m in _YEAR.finditer(excerpt))


def _christmas_eve_conflict(excerpt, occurs):
    """Does the excerpt print any weekday or day number that is not this date?"""
    day = occurs.strftime("%A")
    for m in _WEEKDAY_ANY.finditer(excerpt):
        if not re.fullmatch(_WEEKDAY_FORMS[day], m.group(0), re.I):
            return True
    if any(int(m.group(1)) != occurs.day for m in _ORDINAL_DAY.finditer(excerpt)):
        return True
    return any(int(m.group(1) or m.group(2)) != occurs.day for m in _DAY_MONTH.finditer(excerpt))


def printed_date_ok(excerpt, occurs, year, date_context=None, page=None, page_text=None):
    """Is this date printed in the excerpt in a form that cannot be misread?

    Accepted, always with the weekday of the real calendar date: "Monday 21st December",
    "Mon 21 Dec", "Monday, Dec 21st", "Mon. Dec 21"; "Thurs 24th (Christmas Eve)"; bare
    "Christmas Eve" only for 24 December and only when the excerpt prints no other weekday
    or day number; weekday + ordinal day with no month ("Wed 23rd") only when "Dec" or
    "December" sits right beside that weekday and day, or `date_context` is a literal
    quote naming December that is a substring of `page_text`, with an integer `page` equal
    to the notice's page. Weekdays are matched as whole words. Never a bare day number,
    a weekday that does not match, another month, or a printed year other than `year`.
    """
    if _other_year_printed(excerpt, year):
        return False
    day = occurs.strftime("%A")
    wd, number = _WEEKDAY_FORMS[day], occurs.day
    n = rf"0?{number}(?:st|nd|rd|th)?(?!\d)"
    if re.search(rf"\b{wd}\b\.?,?\s+0?{number}(?:st|nd|rd|th)?\s*Dec(?:ember)?\b", excerpt, re.I):
        return True  # weekday, day, month
    if re.search(rf"\b{wd}\b\.?,?\s*Dec(?:ember)?\b\.?\s*{n}", excerpt, re.I):
        return True
    if occurs == date(year, 12, 24):
        if re.search(rf"\b{wd}\b\.?,?\s*{n}\s*\(\s*Christmas\s+Eve\s*\)", excerpt, re.I):
            return True
        if re.search(r"\bChristmas\s+Eve\b", excerpt, re.I) and not _christmas_eve_conflict(excerpt, occurs):
            return True
    if re.search(rf"\b{wd}\b\.?,?\s*0?{number}(?:st|nd|rd|th)(?!\d)", excerpt, re.I):
        if (re.search(rf"\bDec(?:ember)?\b[.,:]?\s*{wd}\b\.?,?\s*0?{number}(?:st|nd|rd|th)(?!\d)", excerpt, re.I)
                or re.search(rf"\b{wd}\b\.?,?\s*0?{number}(?:st|nd|rd|th)(?!\d),?\s*(?:of\s+)?Dec(?:ember)?\b", excerpt, re.I)):
            return True
        if isinstance(date_context, dict):
            quote = date_context.get("quote")
            ctx_page = date_context.get("page")
            return bool(isinstance(quote, str) and 0 < len(quote) <= 300 and _DECEMBER.search(quote)
                        and isinstance(page_text, str) and quote in page_text
                        and isinstance(page, int) and not isinstance(page, bool)
                        and isinstance(ctx_page, int) and not isinstance(ctx_page, bool) and ctx_page == page)
    return False


def review_text(text):
    """Match literal reviewed OCR fragments, ignoring only typographic spacing/quotes."""
    return " ".join(text.replace("’", "'").casefold().split())


def reviewed_venue(text):
    """Use complete venue words, including church/parish, in a printed prefix."""
    return " ".join(re.findall(r"[^\W_]+", text.replace("’", "'").casefold()))


def reviewed_listing_identity(text):
    venue, separator, body = text.partition(":")
    match = re.fullmatch(r"\s*Mass,\s*(.+?)\s*", body, re.I)
    if not separator or not match or not CLOCK.fullmatch(match[1]):
        return None
    clocks = _clocks(match[1])
    return (reviewed_venue(venue), next(iter(clocks))) if len(clocks) == 1 else None


def publisher_schedules(today, year, config=None):
    """Only explicit reviewed schedules for this season; never fetch URLs in a build.

    Reviewed quotes name their source: a bulletin page or a parish timetable.
    When a timetable quote is corroborated by a PDF, keep both distinct.
    """
    path = CONFIG if config is None else config
    if today > date(year, 12, 25):
        return  # Christmas Eve and Day lines are never kept once Christmas Day is over.
    for item in json.loads(path.read_text(encoding="utf-8")):
        if item["year"] != year:
            continue
        checked = date.fromisoformat(item["checked_on"])
        page = urlsplit(item["schedule_url"])
        safe_page = page.scheme == "https" and page.hostname and page.netloc == page.hostname and not page.fragment
        monthly = "publication_month" in item
        if monthly:
            # This exact official seasonal timetable is independently corroborated
            # by the parish's month-labelled PDF, not by a weekly harvest issue.
            if not (year == 2026 and item["publication_month"] == "2026-12"
                    and (item["folder"], item["key"]) == ("cloyne", "youghal")
                    and item["schedule_url"] == _YOUGHAL_SCHEDULE
                    and item.get("bulletin_url") == _YOUGHAL_DECEMBER_PDF
                    and date(year, 12, 1) <= checked <= min(today, date(year, 12, 25))
                    and not any(k in item for k in ("bulletin_date", "register_mirror", "mirror_pdf_sha256",
                                                   "register_pdf_sha256", "replace_older", "replace_same_issue_bulletin",
                                                   "shared_bulletin", "partial", "confessions"))):
                continue
        else:
            issue = date.fromisoformat(item["bulletin_date"])
            if not (safe_page and date(year, 11, 22) <= issue <= checked <= min(today, date(year, 12, 25))):
                continue
        if not all(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", item[key]) for key in ("key", "folder")):
            continue
        mirrored = item.get("register_mirror") is True
        # A mirrored line is read from, and links to, a permanent archive copy of the exact
        # bulletin (not the parish's live PDF, which the next harvest replaces).
        if mirrored and not (
            page.netloc == "www.parishpress.ie"
            and page.path == archive_path(item["folder"], item["key"], item["bulletin_date"], year)
            and not page.query and not item.get("bulletin_url")
            and re.fullmatch(r"[a-f0-9]{64}", item.get("register_pdf_sha256", ""))
            and re.fullmatch(r"[a-f0-9]{64}", item.get("mirror_pdf_sha256", ""))
        ):
            continue
        reviewed_same_issue = item.get("replace_same_issue_bulletin") is True
        if reviewed_same_issue and not (
            not mirrored and page.path.endswith(".pdf") and not page.query
            and not item.get("bulletin_url") and not item.get("partial")
            and re.fullmatch(r"[a-f0-9]{64}", item.get("register_pdf_sha256", ""))
        ):
            continue
        mirror_hash = item.get("mirror_pdf_sha256")
        if mirror_hash is not None and not (mirrored and re.fullmatch(r"[a-f0-9]{64}", mirror_hash)):
            continue
        if shared := item.get("shared_bulletin"):
            second = urlsplit(shared.get("url", ""))
            if not (reviewed_same_issue and isinstance(shared.get("label"), str) and shared["label"].strip()
                    and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", shared.get("key", ""))
                    and shared["key"] != item["key"]
                    and re.fullmatch(r"[a-f0-9]{64}", shared.get("register_pdf_sha256", ""))
                    and second.scheme == "https" and second.hostname and second.netloc == second.hostname
                    and second.path.endswith(".pdf") and not second.query
                    and re.fullmatch(r"page=[1-9]\d*", second.fragment)):
                continue
        bulletin = urlsplit(item.get("bulletin_url") or item["schedule_url"])
        def exact_bulletin(url):
            return (url.scheme == "https" and url.netloc == page.netloc and
                    (url.path, url.query) == (bulletin.path, bulletin.query) and
                    url.path.endswith(".pdf") and re.fullmatch(r"page=[1-9]\d*", url.fragment))

        valid = True
        seen = set()
        for row in item["services"]:
            u = urlsplit(row["url"])
            identity = (row["day"], row.get("venue", "").casefold(), row["clock"])
            mode = row.get("source_type", "timetable" if row["day"] == "eve" else "pdf_corroboration")
            if (identity in seen or row["day"] not in {"eve", "day"} or
                    not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", row["clock"]) or
                    u.scheme != "https" or u.netloc != page.netloc or
                    _clocks(row["time"]) != {row["clock"]} or row["clock"] not in _clocks(row["excerpt"])):
                valid = False
                break
            if (mirrored or reviewed_same_issue or monthly) and mode != "bulletin":
                valid = False
            elif mode == "timetable":
                valid = (u.path == page.path and u.query == page.query and
                         u.fragment.startswith(":~:text=") and _clocks(row["excerpt"]) == {row["clock"]})
            elif mode in {"bulletin", "pdf_corroboration"}:
                valid = bool(exact_bulletin(u) and (mode == "bulletin" or row.get("pdf_excerpt")))
            else:
                valid = False
            note = row.get("note")
            if note is not None and not (isinstance(note, str) and review_text(note)
                                         and review_text(note) in review_text(row["excerpt"])):
                valid = False  # A role label must be printed in the quoted evidence.
            fragment = row.get("superseded_ocr_fragment")
            if fragment is not None:
                valid = (valid and mirrored and bool(review_text(fragment))
                         and review_text(row["excerpt"]).startswith(review_text(fragment) + " ")
                         and review_text(fragment).endswith(" at"))
            if not valid:
                break
            seen.add(identity)
        for notice in item.get("confessions", []):
            u = urlsplit(notice["url"])
            occurs = date.fromisoformat(notice["date"])
            clocks = set(notice.get("clocks", []))
            day = occurs.strftime("%A")
            printed_label = rf"^{day[:3]}\s+0?{occurs.day}\s+Dec:"
            page_no = int(u.fragment[5:]) if re.fullmatch(r"page=[1-9]\d*", u.fragment) else None
            if (not clocks or _clocks(notice["text"]) != clocks or _clocks(notice["excerpt"]) != clocks or
                    not date(year, 12, 1) <= occurs <= date(year, 12, 25) or not exact_bulletin(u) or
                    not printed_date_ok(notice["excerpt"], occurs, year, notice.get("date_context"), page_no,
                                      notice.get("page_text")) or
                    not re.match(printed_label, notice["text"], re.I)):
                valid = False
                break
        days = {day for day, _, _ in seen}
        if valid and (days == {"eve", "day"} or (days == {"eve"} and item.get("partial") is True and not mirrored)):
            yield item
