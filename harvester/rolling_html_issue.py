"""Capture a verified newsletter section without printing the surrounding website."""

from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re

from .utils import extract_date_from_string


class _NewsletterSection(HTMLParser):
    blocks = {"h2", "h3", "h4", "p", "strong", "em", "ul", "ol", "li", "br"}
    ignored = {"script", "style", "template", "noscript"}

    def __init__(self, section_id: str, date_class: str):
        super().__init__()
        self.section_id, self.date_class = section_id, date_class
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
            elif attrs.get("id") == self.section_id:
                self.found += 1
                self.depth = 1
        if self.depth and tag in self.blocks:
            self.parts.append(f"<{tag}>")
            if tag == "h2" or (tag == "p" and self.date_class in (attrs.get("class") or "").split()):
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
            (self.headings if tag == "h2" else self.labels).append(
                " ".join("".join(self.capture[1]).split())
            )
            self.capture = None
        if tag in self.blocks and tag != "br":
            self.parts.append(f"</{tag}>")
        if tag == "section":
            self.depth -= 1
            if not self.depth:
                self.closed += 1


def write_rolling_html_issue(html: str, target: date, dest: Path, config: dict) -> bool:
    """Accept only one complete section and its own explicitly printed issue date."""
    import fitz

    parser = _NewsletterSection(config["section_id"], config["date_class"])
    parser.feed(html)
    parser.close()
    if (parser.found, parser.closed) != (1, 1) or parser.headings != [config["heading"]]:
        return False
    if len(parser.labels) != 1:
        return False
    printed_date = re.match(r"^\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+\s+20\d{2}\b", parser.labels[0], re.I)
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
