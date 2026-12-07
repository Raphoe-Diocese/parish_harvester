"""Publish-time additions to the built site (run in deploy-pages.yml on _site).

1. Christmas pages: /christmas/ (all Ireland) and /christmas/<diocese>/ list
   Christmas Masses, services and events copied from this week's parish
   newsletter text, each linked to its newsletter. Season only (22/11 to the
   Baptism of the Lord).
2. Search-friendly titles, descriptions and share previews (og:) on parish
   and diocese pages: "Ballybay Parish Newsletter – 29/11/2026 | Clogher".
3. A small Share button (WhatsApp, Facebook, copy link) on parish pages.
4. docs/assets/season.js on every page: Advent / Christmas touches by date.

Only parishes whose bulletin is current this week (parish_status.json
outcome "ok") feed the Christmas pages, so old notices never appear.

Usage: python scripts/enrich_site.py _site [parishes/parish_status.json] [YYYY-MM-DD]
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date
from pathlib import Path

BASE = "https://www.parishpress.ie"

# Parish page folders whose diocese page has a longer slug.
FOLDER_TO_DIOCESE_SLUG = {
    "galway": "galway-kilmacduagh-and-kilfenora",
    "ardagh": "ardagh-and-clonmacnoise",
}

# ── Christmas extraction ────────────────────────────────────────────────
_XMAS = re.compile(
    r"christmas|nollaig|midnight mass|\bcarols?\b|\bcrib\b|st\.? stephen|new year'?s? (?:eve|day)"
    r"|epiphany|advent (?:penitential|reconciliation|service|confession)",
    re.I,
)
_TIME = re.compile(
    r"\b\d{1,2}(?:[.:]\d{2})?\s?(?:a\.?m\.?|p\.?m\.?)(?![a-z])|\bmidnight\b|\bnoon\b", re.I
)
_SERVICE = re.compile(
    r"\bmass(?:es)?\b|vigil|liturgy|service|confession|reconciliation|penitential|adoration"
    r"|novena|blessing of|\bcrib\b|eucharist",
    re.I,
)
_EVENT = re.compile(
    r"fair|market|party|concert|coffee morning|bake|raffle|draw|santa|panto|dinner|lunch|quiz"
    r"|bingo|craft|sale|choir|hamper|appeal|collection|walk|swim|dip",
    re.I,
)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")
MAX_ITEM_CHARS = 320
MAX_ITEMS_PER_PARISH = 6


def _baptism_of_the_lord(year: int) -> date:
    """Sunday after 6 January (Epiphany kept on 6 January in Ireland)."""
    epiphany = date(year, 1, 6)
    ahead = 6 - epiphany.weekday()  # Monday=0 … Sunday=6
    return date.fromordinal(epiphany.toordinal() + (ahead if ahead > 0 else 7))


def season_is_on(today: date) -> bool:
    """Christmas pages: from 22 November to the Baptism of the Lord."""
    return today >= date(today.year, 11, 22) or today <= _baptism_of_the_lord(today.year)


# OCR sometimes spaces out the digits of a time: "9 .3 0 am", "1 0 .0 0 a m" (Cookstown, 07/12/2026).
_SPACED_TIME = re.compile(r"(?<![\d.:])(\d)(?: ?(\d))? ?([.:]) ?([0-5]) ?(\d) ?([ap]) ?\.? ?m\b", re.I)


def _fix_spaced_times(text: str) -> str:
    return _SPACED_TIME.sub(
        lambda m: f"{m.group(1)}{m.group(2) or ''}{m.group(3)}{m.group(4)}{m.group(5)}{m.group(6).lower()}m", text
    )


def _paragraphs(page_html: str) -> list[str]:
    out = []
    for raw in re.findall(r"<p>(.*?)</p>", page_html, re.S):
        text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        text = _fix_spaced_times(re.sub(r"\s+", " ", text).strip())
        if text and not re.fullmatch(r"Page \d+", text):
            out.append(text)
    return out


def _window(text: str, start: int, end: int) -> str:
    """Cut ``text`` to whole words around [start, end), marking cuts with …."""
    left = max(0, start - 140)
    right = min(len(text), end + 220)
    if left > 0:
        space = text.find(" ", left)
        left = space + 1 if 0 <= space < start else left
    if right < len(text):
        space = text.rfind(" ", end, right)
        right = space if space > end else right
    piece = text[left:right].strip()
    return ("…" if left > 0 else "") + piece + ("…" if right < len(text) else "")


def christmas_items(page_html: str) -> list[tuple[str, str]]:
    """[(kind, text)] with kind 'service' or 'event', from OCR page HTML.

    One item per Christmas mention that has a time near it. OCR text often
    has no full stops, so the item is a window around the Christmas word
    (or its sentence when short), never a whole run-on paragraph.
    """
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for para in _paragraphs(page_html):
        sentences = _SENTENCE_SPLIT.split(para)
        used: set[int] = set()
        for i, sentence in enumerate(sentences):
            if i in used or not _XMAS.search(sentence):
                continue
            text = sentence
            if not _TIME.search(text) and i + 1 < len(sentences) and _TIME.search(sentences[i + 1]):
                text = text + " " + sentences[i + 1]
                used.add(i + 1)
            if len(text) > MAX_ITEM_CHARS:
                kw = _XMAS.search(text)
                times = [m for m in _TIME.finditer(text)]
                if not times:
                    continue
                near = min(times, key=lambda m: abs(m.start() - kw.start()))
                if abs(near.start() - kw.start()) > 200:
                    continue
                text = _window(text, min(kw.start(), near.start()), max(kw.end(), near.end()))
            if not _TIME.search(text):
                continue
            key = re.sub(r"\W+", " ", text.lower()).strip()
            if any(key in old or old in key for old in seen):
                continue
            seen.add(key)
            if _SERVICE.search(text):
                kind = "service"
            elif _EVENT.search(text):
                kind = "event"
            else:
                kind = "service" if re.search(r"\bmass\b|midnight", text, re.I) else "event"
            found.append((kind, text))
            if len(found) >= MAX_ITEMS_PER_PARISH:
                return found
    return found


# ── Christmas Eve / Christmas Day Mass times (the table) ──────────────
_DAY_MARK = re.compile(
    r"(?P<eve>christmas\s+eve\b|oíche\s+nollag|vigil\s+mass\s+of\s+christmas(?:\s+eve)?|midnight\s+mass"
    r"|(?:thu(?:rs?(?:day)?)?,?\s+)?24(?:th)?\s+dec(?:ember|\.)?\b|(?:thu(?:rs?(?:day)?)?,?\s+)?dec(?:ember|\.)?\s+24(?:th)?\b"
    r"|thu(?:rs?(?:day)?)?,?\s+24(?:th)?\b)"
    r"|(?P<day>christmas\s+(?:day|morning)\b|lá\s+(?:na\s+)?nollag|dawn\s+mass"
    r"|(?:fri(?:day)?,?\s+)?25(?:th)?\s+dec(?:ember|\.)?\b|(?:fri(?:day)?,?\s+)?dec(?:ember|\.)?\s+25(?:th)?\b"
    r"|fri(?:day)?,?\s+25(?:th)?\b)"
    r"|(?P<stop>st\.?\s+stephen|stephen'?s\s+day|new\s+year|weekend\s+(?:of|mass)|masses\s+as\s+usual"
    r"|holy\s+family|epiphany|\b(?:26|27|31)(?:st|th)?\s+dec|\bjanuary\b|\bconfessions?\b|\bpenitential\b"
    r"|\bchoir\s+practi[cs]e|\breaders?\b|\bministers?\b|\brota\b|\bcarols?\b|\bconcert\b|\breconciliation\b)",
    re.I,
)
# A clock time in a timetable; bare "7.30" counts here (not after £/€).
_CLOCK = re.compile(
    r"(?<![£€\d.,:])\b(?:\d{1,2}(?:[.:]\d{2})?\s?(?:a\.?m\.?|p\.?m\.?)(?![a-z])"
    r"|(?:1[0-2]|[1-9])[.:][0-5]\d(?![\d%])|(?:12\s+)?midnight\b(?!\s+mass)|12\s?noon\b|\bnoon\b)",
    re.I,
)
# Words that show a mention is not the Mass timetable itself.
_NOT_TIMETABLE = re.compile(
    r"practi[cs]e|rehears|collection|envelope|bouquet|office|closed|deadline|book(?:ing)?"
    r"|registration|from\s+christmas|after\s+christmas|until\s+christmas|before\s+christmas"
    r"|dinner|lunch|party|held|draw|event|repose|anniversary|month'?s\s+mind|\brip\b"
    r"|january|february|march|april|\bmay\b|june|july|august|september|october|november"
    r"|in\s+preparation|excluding|\bnew\s+(?:weekend\s+)?mass\s+schedule|£|€",
    re.I,
)
MAX_TIMES_CELL = 220


def _cut_after_last_time(segment: str) -> str:
    """Keep the segment up to its last time plus a church name after it."""
    times = list(_CLOCK.finditer(segment))
    if not times:
        return ""
    end = times[-1].end()
    if segment[end - 1] == ".":  # "11am." ends the sentence, unless a church follows
        church = re.match(r"\s+(?:St\.?|Saint|Church|Cathedral|Our\s+Lady)\s[^.;!?:]{0,40}", segment[end:])
        return (segment[:end] + (church.group(0) if church else "")).strip(" ,–—-:&")
    tail = re.match(r"(?:St\.|[^.;!?\n“”\"])*?(?=[.;!?“”\"]|\s[-–—]\s|$|\s(?:[A-Z][A-Z]+\b))", segment[end:end + 45])
    tail_text = tail.group(0) if tail else ""
    tail_text = re.split(
        r"\s(?:Please|All|Everyone|There|This|We|Our|Parish|Reconciliation|Confessions?|Due|Synodal|Note|Update"
        r"|The\s+(?!Cathedral|Church))\b",
        tail_text,
    )[0]
    if len(tail_text) >= 44:  # cut by the length limit: drop the broken word
        tail_text = tail_text.rsplit(" ", 1)[0]
    tail_text = re.sub(r"\s*\([^)]*$", "", tail_text)  # "(with" with no closing bracket
    return (segment[:end] + tail_text).strip(" ,–—-:&")


# A structured Mass schedule can be grouped by venue or by day. Parse its
# labels and times together rather than inferring a venue from the tail of
# a time span. Only take this path under an explicit Christmas Mass heading.
_MASS_SCHEDULE = re.compile(
    r"\bchristmas(?:\s+20\d{2})?\s+mass(?:es)?\s+(?:times|schedule)\b\s*[:–—-]?", re.I
)
_SCHEDULE_DAY = re.compile(r"christmas\s+(eve|day|morning)\s*:", re.I)
_VENUE_WORD = r"(?:[A-ZÀ-Þ][^\W\d_]*(?:[’'’-][^\W\d_]+)*|of|the|and)"
_VENUE = re.compile(rf"(?P<name>{_VENUE_WORD}\.?(?:(?:, ?| ){_VENUE_WORD}){{0,8}})\s*:")
_TIME_JOIN = re.compile(r"\s*(?:&|and|,)\s*", re.I)
_MASS_NOTE = re.compile(r"\s*[-–—]\s*(?:children[’']s|vigil|family)\s+mass\b", re.I)


def _labelled_schedule(paras: list[str]) -> dict[str, list[str]] | None:
    for i, para in enumerate(paras):
        heading = _MASS_SCHEDULE.search(para)
        if not heading:
            continue
        # OCR sometimes starts a new paragraph mid-schedule. Only consume
        # consecutive timetable tokens; a notice or sentence ends the block.
        rest = " ".join([para[heading.end():], *paras[i + 1:i + 9]]).lstrip()
        venue_first = _SCHEDULE_DAY.match(rest) is None
        out: dict[str, list[str]] = {"eve": [], "day": []}
        venues: set[str] = set()
        venue = day = None
        while rest:
            mark = _SCHEDULE_DAY.match(rest)
            if mark:
                day = "eve" if mark[1].lower() == "eve" else "day"
                rest = rest[mark.end():].lstrip()
                if not venue_first:
                    venue = None
            else:
                label = _VENUE.match(rest)
                if not label:
                    break
                name = label["name"]
                if _NOT_TIMETABLE.search(name) or _DAY_MARK.search(name):
                    break
                venue = name
                rest = rest[label.end():].lstrip()
                if venue_first:
                    day = None
                    continue
            if not (venue and day):
                if mark and not venue_first:
                    continue
                break
            first = _CLOCK.match(rest)
            if not first:
                break
            end = first.end()
            while (join := _TIME_JOIN.match(rest, end)) and (time := _CLOCK.match(rest, join.end())):
                end = time.end()
            clocks = rest[:end].rstrip(".")
            rest = rest[end:]
            if note := _MASS_NOTE.match(rest):
                rest = rest[note.end():]
            rest = rest.lstrip(" .;")
            entry = f"{venue}: {clocks}"
            if entry not in out[day]:
                out[day].append(entry)
            venues.add(venue)
            if not venue_first:
                venue = None
        if len(venues) >= 2 and out["eve"] and out["day"]:
            return out
    return None


def christmas_mass_times(page_html: str) -> dict[str, list[str]]:
    """{"eve": [...], "day": [...]}: the printed Christmas Eve and Christmas
    Day Mass time lines of one newsletter, as printed (churches kept).

    Only text right after a Christmas Eve / Christmas Day / 24th / 25th
    December heading, up to the next day heading, and only when a time comes
    within a few words of it. Choir practice, collections and the like are left out.
    """
    out: dict[str, list[str]] = {"eve": [], "day": []}
    seen: set[str] = set()
    paras = _paragraphs(page_html)
    if labelled := _labelled_schedule(paras):
        return labelled
    merged: list[str] = []
    i = 0
    while i < len(paras):
        para = paras[i]
        # A heading on its own ("CHRISTMAS EVE", "VIGIL MASSES [Thurs 24th Dec]")
        # takes the times printed in the paragraph under it.
        if (len(para) < 70 and not _CLOCK.search(para) and i + 1 < len(paras)
                and re.search(r"christmas\s+(?:eve|day|morning)|24(?:th)?\s+dec|25(?:th)?\s+dec", para, re.I)):
            para = para + " " + paras[i + 1]
            i += 1
        merged.append(para)
        i += 1
    for para in merged:
        marks = list(_DAY_MARK.finditer(para))
        covered = -1
        for i, m in enumerate(marks):
            kind = "eve" if m.group("eve") else "day" if m.group("day") else None
            if not kind or m.start() < covered:
                continue
            # "Thursday 24th December Christmas Eve" is one heading, not two.
            first_mark = i
            while i + 1 < len(marks) and marks[i + 1].lastgroup == kind and marks[i + 1].start() - marks[i].end() <= 3:
                i += 1
            start = marks[i].end()
            # Runs to the next heading for another day ("Christmas Morning
            # Mass in Holy Cross" inside the Christmas Day list stays in it).
            nxt = next((j for j in range(i + 1, len(marks)) if marks[j].lastgroup != kind), len(marks))
            end = marks[nxt].start() if nxt < len(marks) else len(para)
            covered = end
            m = marks[first_mark]
            segment = para[start:end]
            first = _CLOCK.search(segment)
            if not first or first.start() > 70:
                continue
            before = para[max(0, m.start() - 40): m.start()]
            if _NOT_TIMETABLE.search(segment[: first.start()]) or _NOT_TIMETABLE.search(before):
                continue
            if re.search(r"\b(?:from|until|till|finishing\s+on|starting\s+on|concludes\s+on|begins\s+on)\s*$", before, re.I):
                continue
            # "11am – 12noon & 2pm – 3pm" is opening hours (confessions), not Masses.
            if _CLOCK.match(re.sub(r"^\s*[-–—]\s*", "", segment[first.end():], count=1)) and re.match(
                    r"\s*[-–—]", segment[first.end():]):
                continue
            if re.search(r"midnight\s+mass", m.group(0), re.I):
                segment = m.group(0) + segment  # the heading is itself the time
            text = _cut_after_last_time(segment.strip(" :–—-,. "))
            text = re.sub(r"\s+", " ", text).strip()
            text = re.sub(r"^(?:(?:24|25)(?:th)?\b|dec(?:ember)?\b|20\d\d\b|masses\b|[\[\];:),.\-–—\s])+", "", text, flags=re.I)
            # OCR garbage ("70pm", "&30am") is worse than leaving the parish out.
            if re.search(r"(?<![.:\d])\b(?:1[3-9]|[2-9]\d)\s?[ap]\.?m\b|&\d|[a-z]{2}pm\b", text, re.I):
                continue
            # A rota of readers ("7pm – Eamon Murphy & Roisin Murphy") is not a timetable.
            if re.search(r"[ap]m\s*[-–—]?\s*[A-Z][a-z]+ [A-Z][a-z]+ (?:&|and) [A-Z][a-z]+ [A-Z][a-z]+", text):
                continue
            if not text or len(text) > MAX_TIMES_CELL:
                continue
            # Same notice printed twice (or OCR'd with different spacing): keep one.
            key = re.sub(r"\W+", "", text.lower())
            if key in seen:
                continue
            seen.add(key)
            if len(out[kind]) < 2:
                out[kind].append(text)
    return out


def _highlight_times(text: str) -> str:
    safe = html.escape(text)
    return _TIME.sub(lambda m: f"<strong>{m.group(0)}</strong>", safe)


def _date_uk(row: dict) -> str:
    """Printed bulletin date, else the harvest week it was found for."""
    if row.get("bulletin_date_uk"):
        return str(row["bulletin_date_uk"])
    week = str(row.get("last_pdf_week") or "")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", week):
        y, m, d = week.split("-")
        return f"{d}/{m}/{y}"
    return ""


def _diocese_short(name: str) -> str:
    return re.sub(r"\s+(?:Arch)?[Dd]iocese$", "", name or "").strip()


def _page_shell(title: str, description: str, canonical: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}" />
  <meta property="og:title" content="{html.escape(title)}" />
  <meta property="og:description" content="{html.escape(description)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{canonical}" />
  <link rel="canonical" href="{canonical}" />
  <link rel="icon" type="image/png" href="/favicon.png" />
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
           background: #f5f8f8; color: #16202a; line-height: 1.5; }}
    a {{ color: #1a6b6b; }}
    .topbar {{ background: #0f2f2f; color: #eafaf7; padding: 12px 18px; }}
    .topbar a {{ color: #eafaf7; text-decoration: none; font-weight: 800; }}
    .wrap {{ max-width: 900px; margin: 0 auto; padding: 18px; }}
    h1 {{ font-size: 1.7rem; margin: 8px 0 4px; }}
    .lede {{ color: #44525e; margin: 0 0 14px; }}
    .note {{ background: #fff8e6; border: 1px solid #f0d58a; border-radius: 8px; padding: 10px 12px;
            font-size: .92rem; margin: 0 0 18px; }}
    .dioceses {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 18px; padding: 0; list-style: none; }}
    .dioceses a {{ display: inline-block; background: #e3f0ee; border-radius: 999px; padding: 4px 10px;
                  text-decoration: none; font-size: .9rem; }}
    h2 {{ font-size: 1.25rem; margin: 26px 0 8px; border-bottom: 2px solid #d5e6e3; padding-bottom: 4px; }}
    .parish {{ background: #fff; border: 1px solid #dfe9e7; border-radius: 10px; padding: 12px 14px; margin: 0 0 10px; }}
    .parish h3 {{ font-size: 1.05rem; margin: 0 0 6px; }}
    .parish h3 small {{ font-weight: 400; color: #5b6a75; font-size: .85rem; }}
    .parish ul {{ margin: 0; padding-left: 1.1em; }}
    .parish li {{ margin: 3px 0; }}
    .tag {{ font-size: .72rem; text-transform: uppercase; letter-spacing: .04em; color: #7a5c00;
           background: #fff1c7; border-radius: 4px; padding: 0 5px; margin-right: 4px; }}
    .tag.service {{ color: #0d5a4f; background: #d8f1ea; }}
    .empty {{ color: #5b6a75; font-style: italic; }}
    table.times {{ width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #dfe9e7;
                  border-radius: 10px; overflow: hidden; margin: 0 0 8px; font-size: .95rem; }}
    table.times th, table.times td {{ text-align: left; vertical-align: top; padding: 8px 10px;
                                     border-bottom: 1px solid #e8efee; }}
    table.times th {{ background: #7a1f1f; color: #fff; font-weight: 700; }}
    table.times td:first-child {{ font-weight: 700; width: 24%; }}
    table.times .none {{ color: #8a979f; }}
    .times-note {{ color: #5b6a75; font-size: .88rem; margin: 0 0 16px; }}
    @media (max-width: 600px) {{
      table.times thead {{ display: none; }}
      table.times tr {{ display: block; border-bottom: 1px solid #dfe9e7; padding: 6px 0; }}
      table.times td {{ display: block; border: 0; padding: 2px 10px; width: auto !important; }}
      table.times td[data-label]::before {{ content: attr(data-label) ": "; font-weight: 700; color: #7a1f1f; }}
    }}
    footer {{ color: #5b6a75; font-size: .85rem; margin: 30px 0 10px; }}
  </style>
</head>
<body>
  <div class="topbar"><a href="/">Parish Press</a> · Irish Catholic Bulletins</div>
  <main class="wrap">
{body}
    <footer>Copied by machine from this week's parish newsletters. Times can change —
    please check your parish newsletter or contact the parish. <a href="/">All parish newsletters</a></footer>
  </main>
</body>
</html>
"""


def _parish_block(entry: dict) -> str:
    items = "".join(
        f'<li><span class="tag {kind}">{"Mass / service" if kind == "service" else "Event"}</span>'
        f"{_highlight_times(text)}</li>"
        for kind, text in entry["items"]
    )
    return (
        f'<div class="parish"><h3><a href="{entry["href"]}">{html.escape(entry["name"])}</a> '
        f'<small>— newsletter of {entry["date_uk"]}</small></h3><ul>{items}</ul></div>'
    )


def _times_cell(lines: list[str]) -> str:
    if not lines:
        return '<span class="none">not printed yet</span>'
    return "<br>".join(_highlight_clock(line) for line in lines)


def _highlight_clock(text: str) -> str:
    safe = html.escape(text)
    return _CLOCK.sub(lambda m: f"<strong>{m.group(0)}</strong>", safe)


def _times_table(entries: list[dict], waiting: int) -> str:
    rows = [e for e in entries if e["times"]["eve"] or e["times"]["day"]]
    if not rows:
        return ""
    body = "".join(
        f'<tr><td><a href="{e["href"]}">{html.escape(e["name"])}</a></td>'
        f'<td data-label="Christmas Eve">{_times_cell(e["times"]["eve"])}</td>'
        f'<td data-label="Christmas Day">{_times_cell(e["times"]["day"])}</td></tr>'
        for e in rows
    )
    later = (
        f" {waiting} more {'parish has' if waiting == 1 else 'parishes have'} not printed their times yet; "
        "the table fills up each week."
        if waiting else ""
    )
    return (
        '<table class="times"><thead><tr><th>Parish</th><th>Christmas Eve</th><th>Christmas Day</th></tr></thead>'
        f"<tbody>{body}</tbody></table>"
        '<p class="times-note">As printed in each parish\'s newsletter (click the parish to check it). '
        f"Times can change.{later}</p>"
    )


def build_christmas(site: Path, status: dict, today: date) -> int:
    if not season_is_on(today):
        return 0
    parishes = status.get("parishes") or {}
    pages = {p.stem[: -len("-ocr")]: p for p in site.glob("parishes/*/*-ocr.html")}
    by_diocese: dict[str, list[dict]] = {}
    slug_for: dict[str, str] = {}
    current_by_diocese: dict[str, int] = {}
    for key, row in parishes.items():
        if row.get("outcome") != "ok" or key not in pages:
            continue
        ocr_page = pages[key]
        page_html = ocr_page.read_text(encoding="utf-8", errors="replace")
        items = christmas_items(page_html)
        times = christmas_mass_times(page_html)
        folder = ocr_page.parent.name
        diocese = _diocese_short(row.get("diocese") or folder.replace("_", " ").title())
        current_by_diocese[diocese] = current_by_diocese.get(diocese, 0) + 1
        if not items and not (times["eve"] or times["day"]):
            continue
        slug_for[diocese] = FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-"))
        by_diocese.setdefault(diocese, []).append({
            "name": row.get("display_name") or key,
            "href": f"/parishes/{folder}/{key}.html",
            "date_uk": _date_uk(row),
            "items": items,
            "times": times,
        })
    if not by_diocese:
        return 0
    year = today.year if today.month >= 11 else today.year - 1
    total = sum(len(v) for v in by_diocese.values())
    order = sorted(by_diocese)
    chips = "".join(f'<li><a href="/christmas/{slug_for[d]}/">{html.escape(d)}</a></li>' for d in order)
    note = (
        '<p class="note">Most parishes print their Christmas timetable in mid-December. '
        "This page updates every week as new newsletters come in.</p>"
    )
    sections = []
    timed = 0
    for d in order:
        entries = sorted(by_diocese[d], key=lambda e: e["name"].lower())
        blocks = "".join(_parish_block(e) for e in entries if e["items"])
        with_times = sum(1 for e in entries if e["times"]["eve"] or e["times"]["day"])
        timed += with_times
        table = _times_table(entries, current_by_diocese.get(d, 0) - with_times)
        sections.append(
            f'<h2 id="{slug_for[d]}"><a href="/christmas/{slug_for[d]}/">{html.escape(d)}</a></h2>{table}{blocks}'
        )
        title = f"Christmas Mass times {year} – {d} parishes | Parish Press"
        desc = (
            f"Christmas Masses, carol services and parish events {year} in {d}, "
            f"from this week's newsletters of {len(entries)} parishes."
        )
        body = (
            f'<p class="pp-back" style="margin:0 0 12px"><a href="/dioceses/{slug_for[d]}/" style="color:#1a6b6b;font-weight:600;text-decoration:none">← Back to {html.escape(d)}</a></p>'
            f"<h1>Christmas {year} in {html.escape(d)} parishes</h1>"
            f'<p class="lede">Christmas Masses, services and parish events from this week\'s newsletters. '
            f'<a href="/christmas/">All dioceses</a></p>{note}'
            + (f"<h2>Christmas Eve and Christmas Day Masses</h2>{table}" if table else "")
            + (f"<h2>Christmas notices from each parish</h2>{blocks}" if blocks else "")
        )
        out = site / "christmas" / slug_for[d] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_page_shell(title, desc, f"{BASE}/christmas/{slug_for[d]}/", body), encoding="utf-8")
    title = f"Christmas Mass times {year} – Irish parishes | Parish Press"
    desc = (
        f"Christmas Masses, carol services and parish events {year} from this week's "
        f"newsletters of {total} parishes across Ireland, by diocese."
    )
    body = (
        '<p class="pp-back" style="margin:0 0 12px"><a href="/" style="color:#1a6b6b;font-weight:600;text-decoration:none">← Back to home</a></p>'
        f"<h1>Christmas {year} in Irish parishes</h1>"
        '<p class="lede">Christmas Masses, carol services, penitential services and parish events, '
        "from this week's parish newsletters.</p>"
        f'{note}<ul class="dioceses">{chips}</ul>{"".join(sections)}'
    )
    (site / "christmas").mkdir(parents=True, exist_ok=True)
    (site / "christmas" / "index.html").write_text(
        _page_shell(title, desc, f"{BASE}/christmas/", body), encoding="utf-8"
    )
    _add_home_banner(site, year, total)
    _add_diocese_banners(site, year, {slug_for[d]: (d, len(by_diocese[d])) for d in order})
    print(f"Christmas pages: {total} parishes in {len(order)} dioceses; Mass times table: {timed} parishes.")
    return total


def _add_home_banner(site: Path, year: int, total: int) -> None:
    home = site / "index.html"
    if not home.exists():
        return
    text = home.read_text(encoding="utf-8")
    if 'id="christmas-banner"' in text:
        return
    banner = (
        '<div id="christmas-banner" style="background:#7a1f1f;color:#fff;padding:10px 18px;text-align:center;">'
        f'<a href="/christmas/" style="color:#fff;font-weight:700;">Christmas {year}: Mass times &amp; '
        f"events from {total} parishes →</a></div>"
    )
    text = re.sub(r'(<div class="topbar">.*?</div>\s*</div>)', lambda m: m.group(1) + "\n  " + banner, text, count=1, flags=re.S)
    home.write_text(text, encoding="utf-8")


def _insert_below_hero(text: str, block: str) -> str:
    """Put a line just below the hero photo, above the email sign-up box (Frank 07/12/2026:
    two lines above the photo was too much at the top)."""
    i = text.find('<section id="pp-signup"')
    if i >= 0:
        return text[:i] + block + "\n" + text[i:]
    h = text.find('<header class="header has-hero"')
    end = text.find("</header>", h) if h >= 0 else -1
    if end >= 0:
        end += len("</header>")
        return text[:end] + "\n" + block + text[end:]
    return re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + "\n  " + block, text, count=1)


_BELOW_HERO_STYLE = "color:#fff;padding:11px 18px;text-align:center;border-radius:8px;margin:18px 0 10px;"

# Diocese pages: the Christmas line sits on the photo at the top (near "Back to home") and the
# What's on line on the photo under the buttons (Frank, 07/12/2026). One style block, added once.
HERO_LINES_CSS = """<style id="pp-hero-lines-css">
.header.has-hero{padding-top:clamp(150px,17vw,190px);padding-bottom:14px}
.header.has-hero h1{margin-bottom:12px}
.header.has-hero>.hero-text{margin:0 auto 12px}
.header.has-hero>.meta{margin:0 0 22px}
.header.has-hero>.hero-line{position:relative;z-index:1;box-sizing:border-box;color:#fff;border-radius:10px;font-size:.85rem;line-height:1.35;box-shadow:0 2px 8px rgba(0,0,0,.35)}
.header.has-hero>.hero-line a{color:#fff;font-weight:700;text-decoration:none}
.header.has-hero>#christmas-banner{position:absolute;top:12px;right:18px;left:auto;margin:0;width:fit-content;max-width:calc(100% - 36px);padding:7px 14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:center;background:#7a1f1f}
.header.has-hero>#events-banner{display:block;width:fit-content;max-width:100%;margin:18px auto 0;padding:9px 16px;text-align:center;background:#1a6b6b}
.header.has-hero .pp-short{display:none}
@media (max-width:700px){
.header.has-hero{padding-top:150px;padding-bottom:14px}
.header.has-hero>#christmas-banner{top:50px;left:12px;right:12px;max-width:calc(100% - 24px);margin:0 auto;font-size:.7rem;padding:6px 9px}
.header.has-hero .pp-long{display:none}
.header.has-hero .pp-short{display:inline}
}
</style>"""


def _has_hero(text: str) -> bool:
    return '<header class="header has-hero"' in text


def _add_hero_css(text: str) -> str:
    # Replace an older copy so CSS changes reach pages that already have it.
    text, n = re.subn(r'<style id="pp-hero-lines-css">.*?</style>', lambda m: HERO_LINES_CSS, text, count=1, flags=re.S)
    if n:
        return text
    return text.replace("</head>", HERO_LINES_CSS + "\n</head>", 1)


def _put_in_hero(text: str, block: str, *, top: bool) -> str | None:
    """Place a line inside the hero header: right after the back link (top) or at the end (bottom).
    None when the page has no hero photo."""
    h = text.find('<header class="header has-hero"')
    if h < 0:
        return None
    end = text.find("</header>", h)
    if end < 0:
        return None
    if top:
        m = re.compile(r'<a class="back-link"[^>]*>.*?</a>', re.S).search(text, h, end)
        at = m.end() if m else text.find(">", h) + 1
        text = text[:at] + "\n      " + block + text[at:]
    else:
        text = text[:end].rstrip() + "\n      " + block + "\n    " + text[end:]
    return _add_hero_css(text)


def _add_diocese_banners(site: Path, year: int, dioceses: dict[str, tuple[str, int]]) -> int:
    """The home page's Christmas line on each diocese page, linking to that diocese's
    Christmas page (Frank, 07/12/2026). Only dioceses with Christmas notices this week."""
    added = 0
    for slug, (name, count) in dioceses.items():
        page = site / "dioceses" / slug / "index.html"
        if not page.exists():
            continue
        text = page.read_text(encoding="utf-8")
        if 'id="christmas-banner"' in text:
            continue
        parishes = "parish" if count == 1 else "parishes"
        link = (
            f'<a href="/christmas/{slug}/" style="color:#fff;font-weight:700;">'
            f'<span class="pp-long">Christmas {year} in the diocese: Mass times &amp; events from {count} {parishes} →</span>'
            f'<span class="pp-short">Christmas {year}: Mass times &amp; events from {count} {parishes} →</span></a></div>'

        )
        new = _put_in_hero(text, f'<div id="christmas-banner" class="hero-line">{link}', top=True)
        if new is None:
            new = _insert_below_hero(text, f'<div id="christmas-banner" style="background:#7a1f1f;{_BELOW_HERO_STYLE}">{link}')
        if new != text:
            page.write_text(new, encoding="utf-8")
            added += 1
    return added


# ── What's on: community events (Frank, 07/12/2026) ─────────────────────
# Dioceses (page slugs) that get a /events/<slug>/ page. Turning more on later
# is one edit here.
EVENT_DIOCESES: set[str] | None = None  # None = every diocese with parish text pages; a set limits it (Frank 07/12/2026: all)
EVENT_WINDOW_DAYS = 42
EVENT_MAX_CHARS = 200
EVENTS_BANNER_COLOUR = "#1a6b6b"

_WD = (r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday"
       r"|mon|tues?|wed|thu(?:rs?)?|fri|sat|sun)")
_MONTH = (r"(?:january|february|march|april|may|june|july|august|september|october|november|december"
          r"|jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec)")
_ORD = r"(?:st|nd|rd|th)?"
_DATE_DM = re.compile(
    rf"(?<![\w/])(?:(?P<wd>{_WD})\b\.?,?\s+)?(?:the\s+)?(?P<d>\d{{1,2}}){_ORD}"
    rf"(?:\s*(?:,|and|&|-|–|to)\s*(?:{_WD}\.?\s+)?\d{{1,2}}{_ORD})?\s*(?:of\s+)?(?P<m>{_MONTH})\b\.?"
    rf"(?:,?\s*(?P<y>20\d\d)\b)?",
    re.I,
)
_DATE_MD = re.compile(
    rf"(?<![\w/])(?:(?P<wd>{_WD})\b\.?,?\s+)?(?P<m>{_MONTH})\b\.?\s+(?P<d>\d{{1,2}}){_ORD}(?![\d:.]\d)\b"
    rf"(?:,?\s*(?P<y>20\d\d)\b)?",
    re.I,
)
_DATE_NUM = re.compile(
    rf"(?<![\w/€£.])(?:(?P<wd>{_WD})\b\.?,?\s+)?(?P<d>\d{{1,2}})/(?P<m>\d{{1,2}})(?:/(?P<y>\d{{2}}|20\d\d))?(?![\w/])",
    re.I,
)
_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_WDS = {w: i for i, w in enumerate(["mon", "tue", "wed", "thu", "fri", "sat", "sun"])}
_WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

_EV_KEEP = re.compile(
    r"\bbingo\b|\bdances?\b|\bdancing\b|\bc[eé]il[ií]s?\b|\bfairs?\b|\bf[eê]te\b|\bmarkets?\b|\bsanta\b|\bclaus\b"
    r"|\bconcerts?\b|coffee morning|\bquiz\b|\bcourses?\b|\bclasses\b|\bclass\b|\bclub\b|\bwalk\b"
    r"|fundrais|\braffles?\b|\bdraw\b|\bsocial\b|\bparty\b|\bcarols?\b|sale of work|\bsale\b|\btalk\b"
    r"|\bchristmas (?:lunch|dinner|party|tree|lights|craft|fair|market|concert|event)\b|\bdinner\b|\blunch\b"
    r"|\bbake\b|\bpanto|\bpantomime\b|\bworkshop\b|\bexhibition\b|\bfilm\b|\bcraft\b|\bretreat\b"
    r"|afternoon tea|guest tea|festive tea|tea dance|\bcards? night\b|\bsponsored\b|\bopen day\b|\bremembrance tree"
    r"|\bnativity play\b|\bchristmas play\b|\bhooley\b|\bappreciation evening\b|\bevents?\b|\bpop[- ]up\b"
    r"|\bcursillo\b|\bultreya\b|\bstall\b|\bhamper",
    re.I,
)
_EV_STRONG = re.compile(
    r"\bbingo\b|\bdances?\b|\bfairs?\b|\bf[eê]te\b|\bmarkets?\b|\bsanta\b|\bconcerts?\b|coffee morning|\bquiz\b"
    r"|\bparty\b|\bsocial\b|fundrais|sale of work|\bcarol",
    re.I,
)
_EV_MEETING = re.compile(r"\bmeeting\b|\bmeets\b", re.I)
_EV_PUBLIC = re.compile(r"all (?:are )?welcome|everyone|open to|public|new members|fáilte", re.I)
# Never an event: deaths, Mass intentions, devotions, collections / finance, safeguarding, adverts.
_EV_HARD = re.compile(
    r"\bfunerals?\b|\bdied\b|\bdeath|\bdeceased\b|\banniversar|month'?s mind|\bR\.?I\.?P\b"
    r"|\bburial|\bcemetery|\bgrave|\bremembered\b|\bcollection|\benvelope|\boffertory|standing order|\bsafeguarding"
    r"|\bconfessions?\b|\badoration\b|\brosary\b|\bnovena\b|\bbaptism|\bfor sale\b|\bto let\b|\bsolicitor"
    r"|\bpilgrimage\b|\bplumb|\belectric|\bgift to god|\boffer(?:ings?|tory)\b|\bpriest'?s intention"
    r"|\bintentions?\b|\bsympathy|\blast week|\bgenerosity\b|\bdonations?\b|\bexposition\b"
    r"|birthday remembrance|faithful departed|\bremembering\b|\bjackpot\b|\brota\b|cleaning team|\bteam [a-d]\b"
    r"|eucharistic ministers?|\breaders?\b|\b\d{1,2}(?:[.:]\d\d)?\s*[ap]m\s+(?:children.s\s+)?mass\b|\bmorning mass\b"
    r"|christmas day|closing date|\bmasses\b",
    re.I,
)
_EV_MASS = re.compile(r"\bmass(?:es)?\b", re.I)
_EV_MASS_TIMES = re.compile(r"\bmass(?:es)?\s+(?:at|on|is|will|times?|for)\b", re.I)
_EV_PHONE = re.compile(r"(?<![\w€£])\+?\(?\d[\d ()\-./]{6,}\d(?![\w])")
_EV_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.I)
_EV_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_EV_CONTACT = re.compile(
    r"(?:(?:for (?:more )?(?:info\w*|details|tickets|bookings?|enquiries)[ ,]*)?(?:please )?"
    r"(?:contact|call|ring|phone|text|e-?mail|tel\.?|telephone|enquiries to|bookings? (?:to|with)|tickets? (?:from|available from))"
    r"\b[^.]{0,60}?)$",
    re.I,
)


def _is_phone(m: re.Match) -> bool:
    digits = re.sub(r"\D", "", m.group(0))
    if len(digits) < 7:
        return False
    # dates like 11/12/2026 or times / ranges are not phone numbers
    return not re.fullmatch(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}", m.group(0).strip())


def _strip_contact(text: str) -> str:
    """Remove phone numbers, emails and web addresses, and the 'contact …' words in front of them."""
    text = _EV_EMAIL.sub("\0", text)
    text = _EV_URL.sub("\0", text)
    text = _EV_PHONE.sub(lambda m: "\0" if _is_phone(m) else m.group(0), text)
    # cut "contact Mary on \0" (the lead-in words and the contact itself)
    text = re.sub(
        r"[,;(\- ]*(?:for (?:more )?(?:info\w*|details|tickets|bookings?|enquiries)[ ,]*)?(?:please )?"
        r"(?:contact|call|ring|phone|text|e-?mail|tel\.?|telephone|enquiries to|bookings? (?:to|with)|"
        r"tickets? (?:from|available from)|(?:more )?(?:info\w*|details) (?:from|at|on))\b[^.\0]{0,60}\0[\0 ,/&or and)]*",
        " ", text, flags=re.I)
    text = re.sub(r"[\0 ,/&]*\0[\0 ,/&]*", " ", text)
    text = re.sub(r"\s*\(\s*\)", "", text)
    text = re.sub(r"\s+([,.;:])", r"\1", text)
    text = re.sub(r"\b(?:on|at|to|from|by|or|and|call|tel|ph|phone|text|contact)\s*(?=[.,;:]|$)", "", text.strip(), flags=re.I)
    text = re.sub(r"[,;]?\s*(?:parish )?office$", "", text.strip(), flags=re.I)
    return re.sub(r"\s+", " ", text).strip(" ,;:-–")


def _parse_date(m: re.Match, today: date, base_year: int) -> date | None:
    """A date from a regex match, inside [today, today + window]; None otherwise."""
    g = m.groupdict()
    try:
        day = int(g["d"])
        month = int(g["m"]) if g["m"].isdigit() else _MONTHS[g["m"][:3].lower()]
        if not 1 <= month <= 12 or not 1 <= day <= 31:
            return None
        wd = _WDS[g["wd"][:3].lower()] if g.get("wd") else None
        if g.get("y"):
            y = int(g["y"])
            years = [y + 2000 if y < 100 else y]
        else:
            years = [base_year, base_year + 1]
        for y in years:
            try:
                d = date(y, month, day)
            except ValueError:
                continue
            if wd is not None and d.weekday() != wd:
                continue
            if today <= d <= date.fromordinal(today.toordinal() + EVENT_WINDOW_DAYS):
                return d
    except (KeyError, ValueError):
        return None
    return None


def _event_dates(text: str, today: date, base_year: int) -> list[tuple[date, int, int]]:
    """[(date, start, end)] for every readable, in-window date in ``text``."""
    found = []
    for rx in (_DATE_DM, _DATE_MD, _DATE_NUM):
        for m in rx.finditer(text):
            if rx is _DATE_NUM and m.group("d") == "24" and m.group("m") == "7" and not m.group("wd"):
                continue
            d = _parse_date(m, today, base_year)
            if d:
                found.append((d, m.start(), m.end()))
    return sorted(found, key=lambda x: x[1])


def _trim(text: str, start: int, end: int, limit: int = EVENT_MAX_CHARS) -> str:
    if len(text) <= limit:
        return text
    left = max(0, start - 60)
    right = min(len(text), left + limit)
    if right < end + 20:
        right = min(len(text), end + 60)
        left = max(0, right - limit)
    if left > 0:
        sp = text.find(" ", left)
        left = sp + 1 if 0 <= sp < start else left
    if right < len(text):
        sp = text.rfind(" ", max(end, left), right)
        right = sp if sp > max(end, left) else right
    piece = text[left:right].strip(" ,;:-–")
    return ("…" if left > 0 else "") + piece + ("…" if right < len(text) else "")


def _event_ok(text: str) -> bool:
    """True when ``text`` reads as a community event (not Mass times, deaths, money, adverts)."""
    if not _EV_KEEP.search(text) or _EV_HARD.search(text):
        return False
    if _EV_MASS.search(text) and (not _EV_STRONG.search(text) or _EV_MASS_TIMES.search(text)):
        return False
    if _EV_MEETING.search(text) and not _EV_KEEP.search(_EV_MEETING.sub("", text)) and not _EV_PUBLIC.search(text):
        return False
    return True


def event_items(page_html: str, today: date, base_year: int | None = None) -> list[tuple[date, str]]:
    """[(date, short text)] community events with a readable in-window date, from OCR page HTML.

    The date sentence is the anchor. When it is only a date line ("Sat 12th Dec, 12 - 5pm."),
    the one or two sentences before it supply the event name.
    """
    base_year = base_year or today.year
    out: list[tuple[date, str]] = []
    seen: set[str] = set()
    for para in _paragraphs(page_html):
        sentences = _SENTENCE_SPLIT.split(para)
        for i, sentence in enumerate(sentences):
            dates = _event_dates(sentence, today, base_year)
            if not dates:
                continue
            text = sentence
            if not _EV_KEEP.search(text) or len(text) < 90:
                for back in (1, 2):
                    if i - back < 0:
                        break
                    prev = sentences[i - back]
                    if len(prev) > 200 or _event_dates(prev, today, base_year):
                        break
                    if _EV_KEEP.search(prev):
                        text = " ".join(sentences[i - back:i + 1])
                        break
            if not _event_ok(text):
                continue
            dates = _event_dates(text, today, base_year)
            d, s, e = next((x for x in dates if x[0] == dates[-1][0]), dates[0]) if text != sentence else dates[0]
            text = _strip_contact(_trim(text, s, e))
            text = re.sub(r"(?<=[a-z])- (?=[a-z])", "", text)
            text = re.sub(r"^(?:[\W_]+|(?:and|also|then|or|&)\s+)+", "", text)
            if len(text) < 15:
                continue
            key = re.sub(r"\W+", " ", text.lower()).strip()
            if any(key in old or old in key for old in seen):
                continue
            seen.add(key)
            out.append((d, text))
    return out


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in {"the", "and", "will", "for", "this", "that", "with", "from", "all", "are"}}


def _same_event(a: str, b: str) -> bool:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return False
    inter = len(ta & tb)
    return inter / len(ta | tb) >= 0.5 or inter / min(len(ta), len(tb)) >= 0.75


def _date_heading(d: date) -> str:
    return f"{_WEEKDAY_NAMES[d.weekday()]} {d.day:02d}/{d.month:02d}/{d.year}"


def _events_body(name: str, slug: str, groups: dict[date, list[dict]]) -> str:
    parts = []
    for d in sorted(groups):
        lis = "".join(
            f"<li>{html.escape(ev['text'])} — "
            + ", ".join(f'<a href="{html.escape(p["href"])}">{html.escape(p["name"])}</a>' for p in ev["parishes"])
            + "</li>"
            for ev in groups[d]
        )
        parts.append(f"<h2>{_date_heading(d)}</h2><div class=\"parish\"><ul>{lis}</ul></div>")
    return (
        f'<p class="pp-back" style="margin:0 0 12px"><a href="/dioceses/{slug}/" style="color:#1a6b6b;font-weight:600;text-decoration:none">← Back to {html.escape(name)}</a></p>'
        f"<h1>What's on in {html.escape(name)} parishes</h1>"
        "<p class=\"lede\">Community events gathered from this week's parish newsletters: fairs, Santa visits, "
        "bingo, dances, coffee mornings, courses, concerts and more. Please check the parish newsletter "
        'for the details. <a href="/events/">All dioceses</a></p>'
        + "".join(parts)
    )


def build_events(site: Path, status: dict, today: date) -> int:
    """/events/<diocese>/ pages of dated community events (EVENT_DIOCESES), plus /events/."""
    parishes = status.get("parishes") or {}
    pages = {p.stem[: -len("-ocr")]: p for p in site.glob("parishes/*/*-ocr.html")}
    by_slug: dict[str, dict] = {}
    for key, row in parishes.items():
        if row.get("outcome") != "ok" or key not in pages:
            continue
        folder = pages[key].parent.name
        slug = FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-"))
        if EVENT_DIOCESES is not None and slug not in EVENT_DIOCESES:
            continue
        week = str(row.get("last_pdf_week") or row.get("bulletin_date") or "")
        base_year = int(week[:4]) if re.match(r"\d{4}-", week) else today.year
        items = event_items(pages[key].read_text(encoding="utf-8", errors="replace"), today, base_year)
        entry = by_slug.setdefault(slug, {"name": _diocese_short(row.get("diocese") or slug.title()), "events": []})
        parish = {"name": row.get("display_name") or key, "href": f"/parishes/{folder}/{key}.html"}
        for d, text in items:
            for ev in entry["events"]:
                if ev["date"] == d and _same_event(ev["text"], text):
                    if parish not in ev["parishes"]:
                        ev["parishes"].append(parish)
                    break
            else:
                entry["events"].append({"date": d, "text": text, "parishes": [parish]})
    made = {}
    for slug, entry in by_slug.items():
        if not entry["events"]:
            continue
        groups: dict[date, list[dict]] = {}
        for ev in sorted(entry["events"], key=lambda e: (e["date"], e["parishes"][0]["name"].lower())):
            groups.setdefault(ev["date"], []).append(ev)
        name = entry["name"]
        title = f"What's on in {name} parishes | Parish Press"
        desc = (f"Community events in {name} parishes from this week's newsletters: fairs, Santa visits, bingo, "
                "dances, coffee mornings, courses and concerts.")
        out = site / "events" / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_add_share(_page_shell(title, desc, f"{BASE}/events/{slug}/", _events_body(name, slug, groups))),
                       encoding="utf-8")
        made[slug] = (name, len(entry["events"]))
    if not made:
        return 0
    chips = "".join(f'<li><a href="/events/{s}/">{html.escape(n)}</a></li>' for s, (n, _) in sorted(made.items(), key=lambda kv: kv[1][0]))
    body = ('<p class="pp-back" style="margin:0 0 12px"><a href="/" style="color:#1a6b6b;font-weight:600;text-decoration:none">← Back to home</a></p>'
            "<h1>What's on in Irish parishes</h1>"
            "<p class=\"lede\">Community events gathered from this week's parish newsletters. Choose a diocese.</p>"
            f'<ul class="dioceses">{chips}</ul>')
    title = "What's on in Irish parishes | Parish Press"
    desc = "Parish and community events from this week's newsletters, by diocese."
    (site / "events").mkdir(parents=True, exist_ok=True)
    (site / "events" / "index.html").write_text(_add_share(_page_shell(title, desc, f"{BASE}/events/", body)), encoding="utf-8")
    _add_events_banners(site, made)
    total = sum(c for _, c in made.values())
    print(f"Events pages: {total} events in {len(made)} dioceses.")
    return total


def _add_events_banners(site: Path, made: dict[str, tuple[str, int]]) -> int:
    """A teal line on the diocese page, inside the hero photo under the buttons."""
    added = 0
    for slug, (name, count) in made.items():
        page = site / "dioceses" / slug / "index.html"
        if not page.exists():
            continue
        text = page.read_text(encoding="utf-8")
        if 'id="events-banner"' in text:
            continue
        link = (
            f'<a href="/events/{slug}/" style="color:#fff;font-weight:700;">'
            f'<span class="pp-long">What\'s on in {html.escape(name)} parishes: {count} community {'event' if count == 1 else 'events'} from this week\'s newsletters →</span>'
            f'<span class="pp-short">What\'s on in {html.escape(name)}: {count} {'event' if count == 1 else 'events'} →</span></a></div>'
        )
        new = _put_in_hero(text, f'<div id="events-banner" class="hero-line">{link}', top=False)
        if new is None:
            new = _insert_below_hero(text, f'<div id="events-banner" style="background:{EVENTS_BANNER_COLOUR};{_BELOW_HERO_STYLE}">{link}')
        if new != text:
            page.write_text(new, encoding="utf-8")
            added += 1
    return added


# ── Titles, descriptions, share previews, share button ─────────────────
def _set_head(page_html: str, title: str, description: str, url: str) -> str:
    page_html = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", page_html, count=1, flags=re.S)
    tags = []
    if 'name="description"' not in page_html:
        tags.append(f'<meta name="description" content="{html.escape(description)}" />')
    if 'property="og:title"' not in page_html:
        tags += [
            f'<meta property="og:title" content="{html.escape(title)}" />',
            f'<meta property="og:description" content="{html.escape(description)}" />',
            '<meta property="og:type" content="website" />',
            f'<meta property="og:url" content="{url}" />',
        ]
    if tags:
        page_html = re.sub(r"</head\s*>", lambda m: "\n".join(tags) + "\n" + m.group(0), page_html, count=1, flags=re.I)
    return page_html


def _share_version() -> str:
    import hashlib
    try:
        return hashlib.sha1((Path(__file__).resolve().parent.parent / "docs" / "assets" / "share.js").read_bytes()).hexdigest()[:8]
    except OSError:
        return "1"


_SHARE_VERSION = _share_version()


def _add_share(page_html: str) -> str:
    if "/assets/share.js" in page_html:
        return page_html
    return re.sub(
        r"</body\s*>",
        # ?v= changes with share.js so phones fetch the new button, not a cached old one.
        lambda m: f'<script src="/assets/share.js?v={_SHARE_VERSION}" defer></script>\n' + m.group(0),
        page_html,
        count=1,
        flags=re.I,
    )


def improve_pages(site: Path, status: dict) -> int:
    parishes = status.get("parishes") or {}
    changed = 0
    for page in site.glob("parishes/*/*.html"):
        stem = page.stem
        is_text = stem.endswith("-ocr")
        is_pdf = stem.endswith("-pdf")
        key = stem[:-4] if (is_text or is_pdf) else stem
        row = parishes.get(key) or {}
        name = row.get("display_name") or key.replace("-", " ").title()
        diocese = _diocese_short(row.get("diocese") or "")
        current = row.get("outcome") == "ok"
        when = f" – {_date_uk(row)}" if current and _date_uk(row) else ""
        where = f" | {diocese}" if diocese else ""
        kind = " (text)" if is_text else ""
        title = f"{name} Parish Newsletter{kind}{when}{where} | Parish Press"
        description = (
            f"{'This week' if current else 'The latest'}'s {name} parish newsletter"
            f"{' (' + _date_uk(row) + ')' if when else ''}"
            f"{', ' + diocese if diocese else ''}: Mass times, notices and parish news. "
            "Read the PDF or the searchable text."
        )
        url = f"{BASE}/{page.relative_to(site).as_posix()}"
        text = page.read_text(encoding="utf-8", errors="replace")
        new = _set_head(text, title, description, url)
        if not is_pdf:
            new = _add_share(new)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
    for page in site.glob("dioceses/*/index.html"):
        text = page.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"<title>\s*(.*?)\s+(?:Collated Bulletin|parish newsletters)\s*(?:[—–-]\s*([\d/]+))?[^<]*</title>", text, re.S)
        if not m:
            continue
        diocese, when = html.unescape(m.group(1)), m.group(2)
        title = f"{diocese} parish newsletters{' – ' + when if when else ''} | Mass times & notices | Parish Press"
        description = (
            f"This week's parish newsletters from the Diocese of {diocese} in one place: "
            "Mass times, notices and parish news, as PDF and searchable text."
        )
        new = _set_head(text, title, description, f"{BASE}/{page.parent.relative_to(site).as_posix()}/")
        new = _add_share(new)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Titles, descriptions and share button: {changed} pages.")
    return changed


def add_season_script(site: Path) -> int:
    """Quiet Advent/Christmas touches on every page (docs/assets/season.js
    decides by the visitor's date, so nothing shows out of season)."""
    tag = '<script src="/assets/season.js" defer></script>\n'
    changed = 0
    for page in site.rglob("*.html"):
        try:
            text = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "/assets/season.js" in text or not re.search(r"</head\s*>", text, re.I):
            continue
        page.write_text(re.sub(r"</head\s*>", lambda m: tag + m.group(0), text, count=1, flags=re.I), encoding="utf-8")
        changed += 1
    print(f"Season script on {changed} pages.")
    return changed


# ── Archive links (05/12/2026, Frank) ───────────────────────────────────
# Every week is kept in the "Parish Press archive" on Google Drive, one
# folder per diocese and parish. parishes/drive_archive_folders.json is
# written by archive-to-drive.yml; only folders that open without signing in
# ("public") are linked, so no visitor lands on a Google sign-in page.
ARCHIVE_MARK = "<!-- pp-archive -->"


def _archive_section(heading: str, text: str, url: str, label: str) -> str:
    return (
        f'{ARCHIVE_MARK}<section class="parish-section archive-section" '
        'style="margin:24px 0;padding:16px 18px;border:1px solid #d7e3df;border-radius:10px;background:#f7faf9;">'
        f'<h2 class="section-heading" style="margin-top:0;">{html.escape(heading)}</h2>'
        f'<p style="margin:6px 0 12px;">{html.escape(text)}</p>'
        f'<a class="open-btn" href="{html.escape(url)}" target="_blank" rel="noopener noreferrer" '
        'style="display:inline-block;padding:8px 14px;border-radius:8px;background:#0f3d3d;color:#fff;'
        f'text-decoration:none;font-weight:600;">{html.escape(label)} →</a></section>\n'
    )


def _insert_before_parish_list(page_html: str, block: str) -> str:
    if ARCHIVE_MARK in page_html:
        return page_html
    anchor = page_html.find('<section class="parish-section">')
    if anchor < 0:
        anchor = page_html.find("<footer")
    if anchor < 0:
        return page_html
    return page_html[:anchor] + block + page_html[anchor:]


_TOP_DOWNLOAD_RE = re.compile(r'<a class="download-link-top[^"]*"[^>]*>.*?</a>', re.S)


def _add_top_button(page_html: str, url: str, label: str) -> str:
    """Put the archive button beside the top 'Download PDF' button."""
    if "archive-link-top" in page_html:
        return page_html
    m = _TOP_DOWNLOAD_RE.search(page_html)
    if not m:
        return page_html
    button = (
        f' <a class="download-link-top archive-link-top" href="{html.escape(url)}" '
        'target="_blank" rel="noopener noreferrer" style="margin-left:8px;" '
        f'title="Earlier weeks, to view or download">{html.escape(label)}</a>'
    )
    return page_html[: m.end()] + button + page_html[m.end():]


def add_archive_links(site: Path, folders: dict) -> int:
    """Link each diocese page and parish page to its archive folder."""
    url = "https://drive.google.com/drive/folders/{}"
    changed = 0
    for key, row in sorted(folders.items()):
        if not row.get("public") or not row.get("folder_id"):
            continue
        dname = str(row.get("name") or key)
        slug = FOLDER_TO_DIOCESE_SLUG.get(key, key.replace("_", "-"))
        dpage = site / "dioceses" / slug / "index.html"
        if dpage.exists():
            text = dpage.read_text(encoding="utf-8", errors="replace")
            new = _insert_before_parish_list(text, _archive_section(
                "Past weeks — the archive",
                f"Every week's newsletters for {dname} are kept in the Parish Press archive: "
                "a folder for each parish with its newsletter PDF and text, and the whole diocese "
                "in one PDF each Sunday. View online or download any week.",
                url.format(row["folder_id"]),
                f"Open the {dname} archive",
            ))
            new = _add_top_button(new, url.format(row["folder_id"]), "Past weeks (archive)")
            if new != text:
                dpage.write_text(new, encoding="utf-8")
                changed += 1
        for pkey, prow in (row.get("parishes") or {}).items():
            ppage = site / "parishes" / key / f"{pkey}.html"
            if not ppage.exists() or not prow.get("folder_id"):
                continue
            pname = str(prow.get("name") or pkey)
            text = ppage.read_text(encoding="utf-8", errors="replace")
            new = _insert_before_parish_list(text, _archive_section(
                "Past newsletters",
                f"Earlier weeks of the {pname} newsletter are kept in the Parish Press archive, "
                "newest at the bottom, with the text of each one. View them online or download any week.",
                url.format(prow["folder_id"]),
                f"Open {pname}'s past newsletters",
            ))
            new = _add_top_button(new, url.format(prow["folder_id"]), "Past newsletters (archive)")
            if new != text:
                ppage.write_text(new, encoding="utf-8")
                changed += 1
    print(f"Archive links: {changed} pages.")
    return changed


def main(argv: list[str]) -> int:
    site = Path(argv[1])
    status_path = Path(argv[2]) if len(argv) > 2 else Path("parishes/parish_status.json")
    today = date.fromisoformat(argv[3]) if len(argv) > 3 else date.today()
    try:
        status = json.loads(status_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        print(f"No parish status at {status_path}; skipping enrichment.")
        return 0
    build_christmas(site, status, today)
    build_events(site, status, today)
    improve_pages(site, status)
    add_season_script(site)
    try:
        folders = json.loads(Path("parishes/drive_archive_folders.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        folders = {}
    add_archive_links(site, folders)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
