"""Capture a verified newsletter section without printing the surrounding website."""

from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re

from .utils import extract_date_from_string


class _NewsletterSection(HTMLParser):
    blocks = {"h2", "h3", "h4", "p", "strong", "em", "ul", "ol", "li", "br"}
    ignored = {"script", "style", "template", "noscript", "footer"}

    def __init__(self, config: dict):
        super().__init__()
        self.section_id = config.get("section_id")
        self.section_class = config.get("section_class")
        self.date_class = config.get("date_class")
        self.date_after_heading = config.get("date_after_heading") is True
        self.paragraphs = []
        self.depth = self.found = self.closed = 0
        self.skip = []
        self.capture = None
        self.headings, self.labels, self.parts, self.words = [], [], [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in self.ignored:
            self.skip.append(tag)
            return
        if self.skip:
            return
        if tag == "section":
            if self.depth:
                self.depth += 1
            elif (
                self.section_id and attrs.get("id") == self.section_id
            ) or (
                self.section_class and self.section_class in (attrs.get("class") or "").split()
            ):
                self.found += 1
                self.depth = 1
        if self.depth and tag in self.blocks:
            self.parts.append(f"<{tag}>")
            if tag == "h2" or (tag == "p" and (
                self.date_after_heading or self.date_class in (attrs.get("class") or "").split()
            )):
                self.capture = (tag, [])

    def handle_data(self, data):
        if self.depth and not self.skip:
            self.parts.append(escape(data))
            self.words.append(data)
            if self.capture:
                self.capture[1].append(data)

    def handle_endtag(self, tag):
        if self.skip:
            if self.skip[-1] == tag:
                self.skip.pop()
            return
        if not self.depth:
            return
        if self.capture and self.capture[0] == tag:
            value = " ".join("".join(self.capture[1]).split())
            if tag == "h2":
                self.headings.append(value)
            elif self.date_after_heading:
                if value:
                    self.paragraphs.append(value)
            else:
                self.labels.append(value)
            self.capture = None
        if tag in self.blocks and tag != "br":
            self.parts.append(f"</{tag}>")
        if tag == "section":
            self.depth -= 1
            if not self.depth:
                self.closed += 1


def _matches_weekend_heading(label: str, target: date) -> bool:
    # Compare both printed days. “Saturday and Sunday” can straddle months;
    # omitting the Saturday month is safe only within the same month.
    prev = target - timedelta(days=1)
    d = r"(?:st|nd|rd|th)?\.?"
    left = rf"0?{prev.day}{d}"
    month = re.escape(prev.strftime("%B"))
    if prev.month == target.month:
        left += rf"(?:\s+{month})?"
    else:
        left += rf"\s+{month}"
    left += rf"(?:\s+{prev.year})?"
    right = rf"0?{target.day}{d}\s+{re.escape(target.strftime('%B'))}\s+{target.year}"
    return target.weekday() == 6 and bool(re.match(rf"^{left}\s+(?:and|&)\s+{right}\b", label, re.I))


def write_rolling_html_issue(html: str, target: date, dest: Path, config: dict) -> bool:
    """Accept only one complete section and its own explicitly printed issue date."""
    import fitz

    parser = _NewsletterSection(config)
    parser.feed(html)
    parser.close()
    if (parser.found, parser.closed) != (1, 1):
        return False
    if parser.date_after_heading:
        indices = [i for i, text in enumerate(parser.paragraphs) if text == config["heading"]]
        if len(indices) != 1 or indices[0] + 1 == len(parser.paragraphs):
            return False
        if not _matches_weekend_heading(parser.paragraphs[indices[0] + 1], target):
            return False
    else:
        if parser.headings != [config["heading"]] or len(parser.labels) != 1:
            return False
        printed_date = re.match(
            r"^\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+\s+20\d{2}\b", parser.labels[0], re.I
        )
        if not printed_date or extract_date_from_string(printed_date[0]) != target:
            return False
    body = " ".join(parser.words)
    markers = config.get("identity_terms", [])
    if not markers or not all(re.search(rf"\b{re.escape(term)}\b", body, re.I) for term in markers):
        return False
    story = fitz.Story(html="".join(parser.parts))
    sheet = fitz.paper_rect("a4")
    with fitz.DocumentWriter(str(dest)) as writer:
        story.write(writer, lambda *_: (sheet, sheet + (42, 42, -42, -42), None))
    return True
