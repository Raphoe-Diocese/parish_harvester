"""What the site says of a newsletter that is not here (Frank, 25/12/2026).

The harvest runs at one and at four on a Sunday, and readers are told nothing of that. Until six that evening a newsletter that is not here
is "Not in yet. Please check again after six."; from then on "We couldn't find this week's newsletter", with the button to the parish's own
website. Never that there is none: "You say we can't find it because it could be online. But we haven't found it."

A parish whose newsletter has never been here gets no sign-up box ("you're only frustrating people") but a way to tell us where it is.

The clock decides (docs/assets/season.js), so no page has to be built again at six. Without the script the later sentence stands.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
SIX = 18
YET = "Not in yet. Please check again after six."
NOT_FOUND = "We couldn't find this week's newsletter."
NEVER = "We haven't found this parish's newsletter online."
CSS = ".pp-dl-yet:not([hidden])~.pp-dl-later{display:none}"

_DOCUMENT = re.compile(r"\.(?:pdf|docx?|jpe?g|png|webp)(?:$|[?#])", re.I)
_OF_AN_EARLIER_YEAR = re.compile(r"/(?:19\d\d|20[01]\d|202[0-5])/")


def until_six(week: str) -> tuple[str, str] | None:
    """The Sunday's midnight and six in the evening, Irish time, as data-from and data-until want them."""
    try:
        day = date.fromisoformat(str(week)[:10])
    except ValueError:
        return None
    dublin = ZoneInfo("Europe/Dublin")
    return tuple(datetime.combine(day, time(hour), dublin).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ") for hour in (0, SIX))


def next_week(week: str) -> str:
    """The Sunday after *week*: a page built this week still stands there on that Sunday's morning."""
    try:
        return (date.fromisoformat(str(week)[:10]) + timedelta(days=7)).isoformat()
    except ValueError:
        return ""


def by_the_clock(week: str, yet: str = YET, later: str = NOT_FOUND) -> str:
    """Both sentences, as HTML: *yet* until six on the Sunday *week* and on the next one, *later* at any other time."""
    if not (when := until_six(week)):
        return later
    boxes = "".join(f'<span class="pp-dl-yet" data-from="{start}" data-until="{end}" hidden>{yet}</span>'
                    for start, end in (when, until_six(next_week(week))))
    return f'{boxes}<span class="pp-dl-later">{later}</span>'


@lru_cache(maxsize=1)
def _real_places() -> frozenset[str]:
    """The parishes with a newsletter of their own on one of the last ten Sundays (parishes/where_found.json).

    In November the harvest still took the front page of a diocese's website, or a photo of 2013, for the newsletter of a hundred parishes."""
    from harvester.parish_links import place

    try:
        found = json.loads((ROOT / "parishes" / "where_found.json").read_text(encoding="utf-8"))["parishes"]
    except (OSError, ValueError, KeyError):
        return frozenset()

    def real(key: str, url: str) -> bool:
        if _OF_AN_EARLIER_YEAR.search(url):
            return False
        return bool(_DOCUMENT.search(url)) or bool(urlparse(url).path.strip("/")) and (place("", key, url) or ("diocese", ""))[0] not in ("diocese", "front")

    return frozenset(key for key, weeks in found.items() if any(real(key, url) for url in weeks.values()))


def was_ever_here(key: str, row: dict | None = None) -> bool:
    """Has a newsletter of this parish ever stood on the site? *row*: its line of parishes/parish_status.json."""
    row = row or {}
    return row.get("outcome") == "ok" or str(row.get("last_pdf_week") or "") >= "2026-12-13" or key in _real_places()
