"""Narrow web-source replacement for the verified Stamullen directory miscapture."""
from __future__ import annotations

from html import escape

from scripts.add_holding_pages import MARK, holding_page

NAME = "Stamullen & Julianstown"
ISSUE = "2026-12-06"
SOURCE = "https://sjparish.ie/newsletter/second-sunday-of-advent-6th-december-2026/"
ARCHIVE = "https://sjparish.ie/newsletters/"
# Factual notes from the actual parish article's Christmas Liturgies section,
# not a transcription or a generated PDF. IDs are stable citation anchors.
NOTES = (
    "Christmas Eve, 5pm: Family Mass, St Mary’s, Julianstown.",
    "Christmas Eve, 6:30pm: Family Mass, St Patrick’s, Stamullen.",
    "Christmas Eve, 8pm: Vigil Mass, St Mary’s, Julianstown.",
    "Christmas Eve, 9pm: Vigil Mass, St Patrick’s, Stamullen.",
    "Christmas Day, 10am: Mass, St Patrick’s, Stamullen.",
    "Christmas Day, 11:30am: Mass, St Mary’s, Julianstown.",
    "19–20 December: Confessions after all Masses.",
)


def reader_page() -> str:
    start, rest = holding_page(NAME, "meath", SOURCE).split('<main class="holding">', 1)
    _, footer = rest.split("</main>", 1)
    # This is a useful primary source page, not an empty holding page which
    # the generic diocese link pass may overwrite with another stale source.
    start = start.replace(f'<meta {MARK} content="1">', "")
    start = start.replace(
        "</head>",
        '<link id="pp-source-assets" rel="stylesheet" href="/assets/parish-source-highlight.css?v=4">\n'
        '<script defer src="/assets/parish-source-highlight.js?v=5"></script>\n</head>',
        1,
    )
    notes = "\n".join(
        f'<p id="pp-source-{index}">{escape(note)}</p>'
        for index, note in enumerate(NOTES, 1)
    )
    return start + (
        '<main class="holding">\n'
        '<h2>Second Sunday of Advent newsletter</h2>\n'
        '<p>The parish publishes this issue as a webpage. No publisher PDF is available here.</p>\n'
        f'<section id="pp-native-bulletin-source" data-issue="{ISSUE}">\n'
        f'<p><a href="{SOURCE}">Read the original newsletter on the parish website</a>.</p>\n'
        '<h3>Source notes: Christmas liturgies 2026</h3>\n'
        f'{notes}\n'
        '</section>\n'
        f'<p><a href="{ARCHIVE}">Browse the parish’s newsletter archive</a>.</p>\n'
        '</main>'
    ) + footer


def reader_alias() -> str:
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<link rel="icon" href="/favicon.ico" sizes="any">'
        '<title>Stamullen &amp; Julianstown newsletter</title>'
        '<meta http-equiv="refresh" content="0; url=stamullen.html">'
        '<p><a href="stamullen.html">Open the parish newsletter source</a>.</p></html>\n'
    )
