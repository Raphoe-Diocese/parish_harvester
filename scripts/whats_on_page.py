"""How the Raphoe "What's on" cards look (28/12/2026). The cards come from scripts/whats_on_cards.py.

Each card shows the notice's own heading, the day and time only when they are certain, and
the parish; tapping it shows the newsletter's own words.
"""
from __future__ import annotations

import html
import re
from datetime import date

GROUPS = (("community", "Community"), ("church", "Church"), ("trips", "Trips"))
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NOTES = {
    "several dates": "Several dates: tap to read them",
    "the day and the date printed do not match": "The day and the date printed do not match: please check with the parish",
    "a change: read the notice": "Change or break: tap to read",
    "only a closing date is printed": "Tap to read the dates",
    "this week, see the notice": "This week: tap to read when",
}
STYLE = """<style>
    .wo-filters { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 14px; }
    .wo-filters[hidden], .wo-card[hidden], .wo-section[hidden] { display: none; }
    .wo-filters button { font: inherit; font-weight: 700; min-height: 44px; padding: 8px 14px; border-radius: 999px;
                         border: 1px solid #1a6b6b; background: #fff; color: #1a6b6b; cursor: pointer; }
    .wo-filters button[aria-pressed="true"] { background: #1a6b6b; color: #fff; }
    .wo-filters button:focus-visible, .wo-card summary:focus-visible { outline: 3px solid #e0b400; outline-offset: 2px; }
    .wo-card { background: #fff; border: 1px solid #dfe9e7; border-radius: 10px; margin: 0 0 8px; }
    .wo-card > summary { display: block; position: relative; padding: 10px 38px 10px 14px; cursor: pointer; list-style: none; }
    .wo-card > summary::-webkit-details-marker { display: none; }
    .wo-card > summary::after { content: "+"; position: absolute; right: 14px; top: 8px; font-size: 1.4rem; color: #1a6b6b; }
    .wo-card[open] > summary::after { content: "–"; }
    .wo-head { display: block; font-weight: 700; font-size: 1.05rem; line-height: 1.3; }
    .wo-when { display: block; color: #0d5a4f; font-weight: 600; font-size: .92rem; }
    .wo-where { display: block; color: #5b6a75; font-size: .86rem; }
    .wo-body { border-top: 1px solid #e8efee; padding: 4px 14px 10px; overflow-wrap: anywhere; }
    .wo-body blockquote { margin: 6px 0; padding: 0 0 0 10px; border-left: 3px solid #d5e6e3; }
    .wo-body blockquote p { margin: 2px 0; }
    .wo-from { margin: 10px 0 0; font-size: .86rem; color: #44525e; }
    .wo-more > summary { padding: 8px 0 2px; font-size: .88rem; color: #1a6b6b; cursor: pointer; }
    .wo-list { background: #fff; border: 1px solid #dfe9e7; border-radius: 10px; padding: 2px 14px 8px; }
    .wo-list .wo-card { border: 0; border-bottom: 1px solid #e8efee; border-radius: 0; margin: 0; }
    .wo-list .wo-card:last-child { border-bottom: 0; }
    .wo-list h3 { margin: 10px 0 0; font-size: .95rem; color: #0f2f2f; }
    .wo-list .wo-card > summary { padding: 6px 30px 6px 0; min-height: 44px; }
    .wo-list .wo-card > summary::after { right: 2px; top: 6px; }
    .wo-list .wo-head { font-size: .95rem; font-weight: 600; }
    .wo-list .wo-when { font-size: .84rem; font-weight: 400; }
    .wo-list .wo-body { padding: 0 0 8px; border: 0; }
    .wo-list div[hidden] { display: none; }
    .wo-note { display: block; color: #7a4b00; font-size: .88rem; }
    #pp-share-here { margin: 18px 0 0; }
    .wo-lotto { background: #fff; border: 1px solid #dfe9e7; border-radius: 10px; padding: 8px 14px; margin: 26px 0 0;
                font-size: .9rem; }
    .wo-lotto h2 { margin: 0 0 4px; font-size: 1.05rem; }
    .wo-lotto ul { margin: 0; padding: 0; list-style: none; }
    .wo-lotto li { padding: 5px 0; border-bottom: 1px solid #e8efee; }
    .wo-lotto li:last-child { border: 0; }
    .wo-lotto p { margin: 2px 0; }
  </style>
"""
SCRIPT = """<script>(function(){
var bar=document.querySelector('.wo-filters');if(!bar)return;bar.hidden=false;
bar.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var g=b.dataset.group;
bar.querySelectorAll('button').forEach(function(x){x.setAttribute('aria-pressed',String(x===b))});
document.querySelectorAll('.wo-card').forEach(function(c){c.hidden=g!=='all'&&c.dataset.group!==g});
document.querySelectorAll('.wo-parish').forEach(function(s){s.hidden=!s.querySelector('.wo-card:not([hidden])')});
document.querySelectorAll('.wo-section').forEach(function(s){s.hidden=!s.querySelector('.wo-card:not([hidden])')});
var l=document.querySelector('.wo-lotto');if(l)l.hidden=g!=='all'&&g!=='community'});
})();</script>"""


def _short(d: date, today: date) -> str:
    year = f" {d.year}" if d.year != today.year and (d - today).days > 60 else ""
    return f"{_SHORT[d.weekday()]} {d.day} {_MONTHS[d.month - 1]}{year}"


def _weekdays(days: list[str], every: bool) -> str:
    if len(days) == 7:
        return "Every day"
    order = [WEEKDAYS.index(d) for d in days]
    run = len(days) > 2 and [(order[0] + n) % 7 for n in range(len(days))] == order
    if not run and len(days) > 2 and 6 in order and order[:-1] == list(range(len(days) - 1)):
        return "Sunday to " + days[-2].title()  # Monday to Friday and Sunday
    if run:
        return f"{days[0].title()} to {days[-1].title()}"
    names = [d.title() + ("s" if every else "") for d in days]
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


def day_words(card: dict, today: date) -> tuple[str, str]:
    """(section, words for the day). Sections: dated, weekly, other."""
    when = card["when"]
    if "note" in when:
        return "other", ""
    if "monthly" in when:
        return "weekly", re.sub(r"(?<=\d)(?:St|Nd|Rd|Th)\b", lambda m: m[0].lower(), when["monthly"].title()) + " of the month"
    if "printed" in when and card["kind"] != "prayer" and len(when["printed"]) == 1:
        return "other", when["printed"][0].title()  # one weekday, nothing to say it is on every week
    if "weekly" in when or "printed" in when:
        begins = f", from {_short(date.fromisoformat(when['from']), today)}" if when.get("from", "") > today.isoformat() else ", but not always: read the notice" if when.get("but") else ""
        return "weekly", _weekdays(when.get("weekly") or when["printed"], "weekly" in when) + begins
    if "dates" in when:
        days = [date.fromisoformat(d) for d in when["dates"] if d >= today.isoformat()] or [today]
        if len(days) > 3 and (days[-1] - days[0]).days == len(days) - 1:
            return "dated", f"{_short(days[0], today)} to {_short(days[-1], today)}"
        return "dated", " · ".join(_short(d, today) for d in days)
    first = date.fromisoformat(when["date"])
    if until := when.get("until"):
        end = _short(date.fromisoformat(until), today)
        return "dated", f"Until {end}" if first <= today else f"{_short(first, today)} to {end}"
    return "dated", _short(first, today)


def _uk(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def flowing(lines: list[str]) -> list[str]:
    """The printed lines as paragraphs: a line that only broke at the edge of its box runs on."""
    longest = max(map(len, lines), default=0)
    out: list[str] = []
    for n, line in enumerate(lines):
        before = lines[n - 1] if n else ""
        if out and (re.match(r"[a-z(&]", line) or len(before) >= 0.75 * longest and longest > 30 and not re.search(r"[.!?:]$", before)):
            joined = out[-1][:-1] + line if re.search(r"[a-z]-$", out[-1]) and line[:1].islower() else f"{out[-1]} {line}"
            out[-1] = joined
        else:
            out.append(line)
    return out


def _quote(source: dict, parishes: dict) -> str:
    parish = parishes[source["parish"]]
    lines = "".join(f"<p>{html.escape(line.strip(" *"))}</p>" for line in flowing(source["lines"]))
    return (f'<p class="wo-from"><a href="{html.escape(parish["href"])}">{html.escape(parish["name"])}</a> · '
            f'newsletter dated {_uk(source["issue"])}</p><blockquote>{lines}</blockquote>')


def _card(card: dict, day: str, parishes: dict, alone: bool = True) -> str:
    names = list(dict.fromkeys(parishes[s["parish"]]["name"] for s in [card, *card["also"]]))
    who = " and ".join(names) if len(names) <= 2 else f"{names[0]} and {len(names) - 1} more parishes"
    facts = " · ".join(x for x in (day, card["time"]) if x)
    note = NOTES.get(card["when"].get("note", ""), "Tap to read when it is on" if "note" in card["when"] else "" if facts else "Tap to read")
    more = "".join(_quote(s, parishes) for s in card["also"])
    if more:
        others = len({s["parish"] for s in card["also"]})
        label = "1 more newsletter" if others == 1 else f"{others} more newsletters"
        more = f'<details class="wo-more"><summary>Also in {label}</summary>{more}</details>'
    return (f'<details class="wo-card" data-group="{card["group"]}"><summary>'
            f'<span class="wo-head">{html.escape(card["heading"])}</span> '
            + (f'<span class="wo-when">{html.escape(facts)}</span> ' if facts else "")
            + (f'<span class="wo-note">{html.escape(note)}</span> ' if note else "")
            + (f'<span class="wo-where">{html.escape(who)}</span>' if alone else "")
            + f'</summary><div class="wo-body">{_quote(card, parishes)}{more}</div></details>')


def _by_parish(items: list[tuple[dict, str]], parishes: dict) -> str:
    groups: dict[str, list[str]] = {}
    for card, day in items:
        groups.setdefault(parishes[card["parish"]]["name"], []).append(_card(card, day, parishes, alone=bool(card["also"])))
    return '<div class="wo-list">' + "".join(
        f'<div class="wo-parish"><h3>{html.escape(name)}</h3>{"".join(rows)}</div>'
        for name, rows in sorted(groups.items(), key=lambda kv: kv[0].casefold())) + "</div>"


def body(cards: list[dict], draws: dict, parishes: dict, today: date, top: str, unread: list = (), checked: str = "") -> str:
    """The page under ``top``. ``parishes``: {key: {"name", "href"}}; ``draws``: {key: (newsletter date, lotto words)}."""
    dated, weekly, prayer, other = [], [], [], []
    for card in cards:
        section, day = day_words(card, today)
        if not card["sure"]:
            other.append((card, ""))  # not sure what it is: the newsletter's words only
        elif section == "dated" and not card.get("in_list"):
            dated.append((card, day))
        elif card["kind"] == "prayer" or card.get("in_list"):
            prayer.append((card, day))
        else:
            (weekly if section == "weekly" else other).append((card, day))
    dated.sort(key=lambda item: item[0]["when"]["shown"])
    weekly.sort(key=lambda item: min((WEEKDAYS.index(d) for d in item[0]["when"].get("weekly") or item[0]["when"].get("printed") or []), default=7))
    have = {card["group"] for card in cards}
    buttons = "".join(
        f'<button type="button" data-group="{g}" aria-pressed="{str(g == "all").lower()}">{label}</button>'
        for g, label in (("all", "All"), *GROUPS) if g == "all" or g in have)
    out = [top, f'<div class="wo-filters" role="group" aria-label="Show" hidden>{buttons}</div>']
    for title, items in (("Coming up", dated), ("Every week", weekly)):
        if items:
            out.append(f'<section class="wo-section"><h2>{title}</h2>' + "".join(_card(c, d, parishes) for c, d in items) + "</section>")
        if title == "Coming up" and checked:
            out.append(checked)
    if prayer:
        out.append(f'<section class="wo-section"><h2>Adoration and prayer</h2>{_by_parish(prayer, parishes)}</section>')
    if other:
        out.append('<section class="wo-section"><h2>More from the newsletters</h2><p class="lede">We could not be sure of the day for these, '
                   f'so please read the notice.</p>{_by_parish(other, parishes)}</section>')
    if draws:
        rows = "".join(f'<li><strong>{html.escape(parishes[key]["name"])}</strong> · newsletter dated {_uk(issue)}'
                       + "".join(f"<p>{html.escape(line)}</p>" for line in lines) + "</li>"
                       for key, (issue, lines) in sorted(draws.items(), key=lambda kv: parishes[kv[0]]["name"].casefold()))
        out.append(f'<aside class="wo-lotto"><h2>Lotto and club draws</h2><ul>{rows}</ul></aside>')
    if unread:
        links = ", ".join(f'<a href="{html.escape(parishes[k]["href"])}">{html.escape(parishes[k]["name"])}</a>' for k in sorted(unread, key=lambda k: parishes[k]["name"].casefold()))
        out.append(f'<p class="lede wo-unread">This week’s newsletter could not be read clearly enough to list here. Please open it: {links}.</p>')
    out.append('<div id="pp-share-here"></div>')  # share.js puts its button here, not floating over entries
    return "".join(out) + SCRIPT


_LINK = re.compile(r'<a\b[^>]*?\bhref="(?:https?:)?//([^/"?#:]+)[^"]*"[^>]*>', re.I)


def outside_links_in_new_tab(page_html: str) -> str:
    """Every link that leaves parishpress.ie opens in a new tab. Links within the site are left alone."""
    def fix(m: re.Match) -> str:
        host = m[1].lower()
        if host == "parishpress.ie" or host.endswith(".parishpress.ie"):
            return m[0]
        tag = re.sub(r'\s(?:target|rel)="[^"]*"', "", m[0])
        return tag[:-1] + ' target="_blank" rel="noopener">'
    return _LINK.sub(fix, page_html)
