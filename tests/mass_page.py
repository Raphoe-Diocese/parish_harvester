"""What a visitor sees on the Christmas Mass times pages, one line per service, for the tests."""
import html
import re

from scripts.listing_completeness import card_rows, plain
from scripts.mass_times_page import clean_line


def _tidy(line: str) -> str:
    return re.sub(r"\s+([.,;:)])", r"\1", plain(line))


def seen(page: str) -> list[str]:
    """Christmas Eve and Christmas Day: "St Mary's: Family Mass, 6pm"."""
    return [_tidy(line) for heading, line, *_ in card_rows(page) if heading.startswith(("Christmas Eve", "Christmas Day"))]


def seen_other_days(page: str) -> list[str]:
    """The folded parts of a card: "Confessions, Wednesday 23 December: St Mary's: Mass, 7pm"."""
    return [f"{heading}: {_tidy(line)}" for heading, line, *_ in card_rows(page)
            if not heading.startswith(("Christmas Eve", "Christmas Day"))]


def written(line: str) -> str:
    """A checked line the way the page writes it: "Mass, 7.00 p.m." -> "Mass, 7pm"."""
    return clean_line(html.unescape(line))


def on_other_day(page: str, text: str) -> bool:
    """True when "Mon 21 Dec: Confessions, Bree, 7.30pm." stands under Monday 21 December."""
    day, month, rest = re.match(r"(?:Confessions?, )?\w+ (\d+) (Dec|Jan)\w*: (.*)$", html.unescape(text), re.S).groups()
    line = written(rest)  # under "Confessions" a time with no church beside it says Confessions, not Mass
    under = f" {day} {'December' if month == 'Dec' else 'January'}: "
    return any(under + x in shown for x in (line, re.sub(r"^Mass, ", "Confessions, ", line)) for shown in seen_other_days(page))
