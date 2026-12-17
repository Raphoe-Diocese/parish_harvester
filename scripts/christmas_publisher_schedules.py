"""Reviewed parish-issued schedules that do not depend on a mega-PDF map."""
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

CONFIG = Path(__file__).resolve().parents[1] / "parishes/christmas_publisher_schedules.json"
CLOCK = re.compile(r"(?<![\d:.])(?:(1[0-2]|0?[1-9])\s*(?:[.:]\s*([0-5]\d))?\s*([ap])m\b|(?:12\s*)?(noon|midnight)\b)", re.I)


def _clocks(text):
    out = set()
    for hour, minute, suffix, named in CLOCK.findall(text):
        if named:
            out.add("12:00" if named.lower() == "noon" else "00:00")
        else:
            out.add(f"{int(hour) % 12 + 12 * (suffix.lower() == 'p'):02d}:{int(minute or 0):02d}")
    return out


def publisher_schedules(today, year, config=None):
    """Only explicit reviewed schedules for this season; never fetch URLs in a build.

    Each clock excerpt is from the official timetable. PDF rows additionally
    record the printed corroboration separately (it may contain a typo).
    """
    path = CONFIG if config is None else config
    for item in json.loads(path.read_text(encoding="utf-8")):
        if item["year"] != year:
            continue
        checked = date.fromisoformat(item["checked_on"])
        issue = date.fromisoformat(item["bulletin_date"])
        page = urlsplit(item["schedule_url"])
        safe_page = page.scheme == "https" and page.hostname and page.netloc == page.hostname and not page.fragment
        if not (safe_page and date(year, 11, 22) <= issue <= checked <= min(today, date(year, 12, 25))):
            continue
        if not all(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", item[key]) for key in ("key", "folder")):
            continue
        valid = True
        seen = set()
        for row in item["services"]:
            u = urlsplit(row["url"])
            identity = (row["day"], row["clock"])
            if (identity in seen or row["day"] not in {"eve", "day"} or
                    not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", row["clock"]) or
                    u.scheme != "https" or u.netloc != page.netloc or
                    _clocks(row["time"]) != {row["clock"]} or _clocks(row["excerpt"]) != {row["clock"]}):
                valid = False
                break
            if row["day"] == "eve":
                valid = u.path == page.path and u.query == page.query and u.fragment.startswith(":~:text=")
            else:
                valid = (u.path.endswith(".pdf") and bool(re.fullmatch(r"page=[1-9]\d*", u.fragment))
                         and bool(row.get("pdf_excerpt")))
            if not valid:
                break
            seen.add(identity)
        if valid and set(day for day, _ in seen) == {"eve", "day"}:
            yield item
