"""Print one dated issue from a text-only HTML archive with Sunday headings."""
from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re

import fitz

from .utils import extract_date_from_string


class WeeklyIssueParser(HTMLParser):
    blocks = {"p", "ul", "ol", "li", "br", "h1", "h2", "h3", "h4", "strong", "em", "table", "tr", "td", "th"}

    def __init__(self, target: date):
        super().__init__()
        self.target = target
        self.heading = None
        self.collect = False
        self.complete = False
        self.skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"style", "script"}:
            self.skip += 1
        elif not self.skip and tag == "h1":
            self.heading = []
        elif self.collect and self.heading is None and tag in self.blocks:
            self.parts.append(f"<{tag}>")

    def handle_data(self, data):
        if self.skip:
            return
        if self.heading is not None:
            self.heading.append(data)
        elif self.collect:
            self.parts.append(escape(data))

    def handle_endtag(self, tag):
        if tag in {"style", "script"}:
            self.skip = max(0, self.skip - 1)
        elif tag == "h1" and self.heading is not None:
            title = " ".join("".join(self.heading).split())
            self.heading = None
            if re.fullmatch(r"Sunday,?\s+\d{1,2}(?:st|nd|rd|th)?\s+\w+\s+20\d{2}", title, re.I):
                if self.collect:
                    self.complete = True
                self.collect = not self.complete and extract_date_from_string(title) == self.target
            if self.collect:
                self.parts.append(f"<h1>{escape(title)}</h1>")
        elif self.collect and self.heading is None and tag in self.blocks and tag != "br":
            self.parts.append(f"</{tag}>")


class _Plain(HTMLParser):
    """The page in its own order with nothing but simple tags, so that one part can be cut out of it."""

    def __init__(self):
        super().__init__()
        self.skip, self.parts = 0, []

    def handle_starttag(self, tag, attrs):
        if tag in {"style", "script", "noscript", "head", "nav", "footer"}:
            self.skip += 1
        elif not self.skip and tag in WeeklyIssueParser.blocks:
            self.parts.append(f"<{tag}>")

    def handle_endtag(self, tag):
        if tag in {"style", "script", "noscript", "head", "nav", "footer"}:
            self.skip = max(0, self.skip - 1)
        elif not self.skip and tag in WeeklyIssueParser.blocks and tag != "br":
            self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(escape(data.replace("\xa0", " "), quote=False))


def _cut_out(html: str, target: date, issue_start: str) -> str:
    """The issue of *target* on a page of many. *issue_start*: how every issue opens, with the groups day, month and year of its Sunday."""
    page = _Plain()
    page.feed(html)
    page.close()
    text = "".join(page.parts)
    starts = []
    for match in re.finditer(issue_start, text, re.I):
        found = match.groupdict()
        day = extract_date_from_string(f"{found['day']} {found.get('month2') or found['month']} {found['year']}")
        if day is not None:
            starts.append((match.start(), day))
    for n, (start, day) in enumerate(starts):
        if day == target:
            # the next issue must be there: else nobody knows where this one ends
            end = next((place for place, other in starts[n + 1:] if other != target), None)
            return text[start:end] if end is not None else ""
    return ""


def write_weekly_html_issue(html: str, target: date, dest: Path, issue_start: str = "") -> bool:
    if issue_start:
        issue = _cut_out(html, target, issue_start)
        if not issue:
            return False
    else:
        parser = WeeklyIssueParser(target)
        parser.feed(html)
        parser.close()
        if not parser.complete:
            return False
        issue = "".join(parser.parts)
    story = fitz.Story(html=issue)
    sheet = fitz.paper_rect("a4")
    with fitz.DocumentWriter(str(dest)) as writer:
        story.write(writer, lambda *_: (sheet, sheet + (42, 42, -42, -42), None))
    return True
