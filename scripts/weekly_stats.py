#!/usr/bin/env python3
"""Weekly and monthly visitor stats report (GAMEPLAN A4).

Reads GoatCounter (visits, top parish pages, top search terms, PDF opens)
and, when a service account is set up for it, Google Search Console (clicks,
impressions, top queries). Writes one short Markdown report.

    GOATCOUNTER_CODE=parishpress GOATCOUNTER_API_TOKEN=... \\
      python scripts/weekly_stats.py --end 2026-12-13 --out stats.md

Environment (all optional; a missing one just leaves its part out):
  GOATCOUNTER_CODE           site code (repo variable); defaults to "parishpress"
  GOATCOUNTER_API_TOKEN      GoatCounter API token with "read statistics"
  GSC_SERVICE_ACCOUNT_JSON   service account key added as a user in Search Console
  GSC_SITE                   Search Console property, default https://www.parishpress.ie/

Free: GoatCounter's API and the Search Console API cost nothing.

What GoatCounter's numbers are (its own source, handlers/api.go; put right here on 28/12/2026):
  * every count is people, once for each page they open: a reload does not count again;
  * "total" of stats/total takes in our own events (30 seconds on the page, scrolled, PDF opened ...), so
    page visits = total - total_events;
  * "total" of stats/hits is only for the lines returned, 100 at most, events too: it is not the visitors;
  * include_paths is one list with commas: when it is repeated, only one of them is read;
  * people are counted by the "visitor" event of docs/assets/site-stats.js: once for each person in each visit.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import re
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen

DEFAULT_GSC_SITE = "https://www.parishpress.ie/"

# (url, headers) -> parsed JSON. Swapped out in tests.
GetJson = Callable[[str, dict], object]


def http_get_json(url: str, headers: dict) -> object:
    time.sleep(0.3)  # GoatCounter allows 4 requests a second
    request = Request(url, headers={"User-Agent": "ParishPress-WeeklyStats/1.0", **headers})
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # Say which call failed and what the server said (never the token).
        body = exc.read(300).decode("utf-8", "replace").replace("\n", " ").strip()
        exc.msg = f"{urlsplit(url).path}: {body}"
        raise


def _why(exc: Exception) -> str:
    """Short reason for a failed read: the exception name plus any HTTP status."""
    status = getattr(exc, "code", None) or getattr(getattr(exc, "response", None), "status_code", None)
    detail = f" ({exc.msg})" if isinstance(exc, HTTPError) and exc.msg else ""
    response = getattr(exc, "response", None)
    if not detail and response is not None:
        try:
            message = response.json().get("error", {}).get("message", "")
        except Exception:
            message = ""
        detail = f" ({message[:300]})" if message else ""
    return f"{type(exc).__name__} {status}{detail}" if status else type(exc).__name__


def month_bounds(end: date) -> tuple[date, date]:
    """The whole calendar month containing *end*."""
    first = end.replace(day=1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    return first, nxt - timedelta(days=1)


def previous_month_end(any_day_in_month: date) -> date:
    return any_day_in_month.replace(day=1) - timedelta(days=1)


def week_bounds(end: date) -> tuple[date, date]:
    """The 7 days ending on *end* (inclusive)."""
    return end - timedelta(days=6), end


def _pct(now: int, before: int) -> str:
    if not before:
        return "new" if now else "no change"
    change = (now - before) / before * 100
    return f"{change:+.0f}%"


VISITOR_EVENT = "visitor"
VISITOR_SINCE = date(2026, 12, 29)  # the first whole day with the event
DIOCESE_PREFIXES = ("dioceses", "parishes", "christmas", "events")
ENGAGE = (("engaged-30s", "30 seconds"), ("engaged-2min", "2 minutes"), ("engaged-5min", "5 minutes"))
SCROLL = (("scroll-50", "50% of page"), ("scroll-90", "90% of page"))
EVENT_NAMES = [VISITOR_EVENT, "signup/submit", "signup/box-seen"] + [n for n, _ in ENGAGE + SCROLL] + [
    "find-parish", "outreach-click", "share/native", "share/phone",
    "share/whatsapp", "share/facebook", "share/email", "share/copy", "share/copy-link", "share/x",
]


def _count(item: object) -> int:
    try:
        return int(item.get("count") or 0)  # type: ignore[union-attr]
    except (TypeError, ValueError, AttributeError):
        return 0


def normalize_path(path: str) -> str:
    """'/dioceses/raphoe/index.html?googsrc=ai-uk' and '/dioceses/raphoe/' -> '/dioceses/raphoe'."""
    p = re.split(r"[?#]", str(path or ""), maxsplit=1)[0].strip()
    p = re.sub(r"/index\.html?$", "", p, flags=re.I)
    p = p.rstrip("/")
    if not p:
        return "/"
    return p if p.startswith("/") or "/" not in p else p


def diocese_of(path: str) -> str:
    parts = [p for p in normalize_path(path).split("/") if p]
    if len(parts) >= 2 and parts[0] in DIOCESE_PREFIXES:
        name = parts[1].replace("_", "-")  # /parishes/cork_and_ross/ and /dioceses/cork-and-ross/ are one diocese
        return {"galway": "galway-kilmacduagh-and-kilfenora", "ardagh": "ardagh-and-clonmacnoise"}.get(name, name)
    return ""


def diocese_name(key: str) -> str:
    """Display name for a diocese folder name ('down_and_connor' -> 'Down & Connor Diocese')."""
    norm = key.replace("_", "-").lower()
    try:
        from harvester.hero_slides import HERO_SLIDES
        for s in HERO_SLIDES:
            if s.diocese_key.replace("_", "-").lower() == norm and s.eyebrow:
                return s.eyebrow
    except Exception:  # pragma: no cover - the report must not fail on a name
        pass
    return key.replace("_", " ").replace("-", " ").title()


def merge_pages(pages: list[dict]) -> list[dict]:
    """One row per normalised path (query strings and /index.html variants added together)."""
    merged: dict[str, dict] = {}
    for h in pages:
        key = normalize_path(str(h.get("path") or ""))
        n = _count(h)
        if key in merged:
            merged[key]["count"] += n
            if n > merged[key]["_best"] and h.get("title"):
                merged[key]["title"], merged[key]["_best"] = h.get("title"), n
        else:
            merged[key] = {**h, "path": key, "count": n, "_best": n}
    return list(merged.values())


def _span(start: date, end: date, fmt: str = "full") -> str:
    if fmt == "date":
        return urlencode({"start": start.isoformat(), "end": (end + timedelta(days=1)).isoformat()})
    # The API wants date-times and takes in the whole hour of "end": 23:00 on the last day.
    return urlencode({"start": f"{start.isoformat()}T00:00:00Z", "end": f"{end.isoformat()}T23:00:00Z"})


class Reader:
    """Calls the GoatCounter API; every failure is recorded (host, path, query, reason; never the token)."""

    def __init__(self, code: str, token: str, get: GetJson, notes: list[str]):
        self.host = f"{code}.goatcounter.com"
        self.base = f"https://{self.host}/api/v0"
        self.headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        self.get = get
        self.notes = notes

    def call(self, path: str, query: str, required: bool = False) -> object | None:
        url = f"{self.base}/{path}?{query}"
        try:
            return self.get(url, self.headers)
        except Exception as exc:
            asked = query if len(query) <= 200 else query[:200] + "..."
            note = f"GET {self.host}/api/v0/{path}?{asked} failed: {_why(exc)}"
            if note not in self.notes:
                self.notes.append(note)
            if required:
                raise
            return None


ROOT = Path(__file__).resolve().parent.parent


def our_names(root: Path = ROOT) -> list[str]:
    """Every page of the site and every small event it can send, by name: GoatCounter's own list of pages cannot be read
    past its first 200 (it is put in order by name but paged by number)."""
    docs = root / "docs"
    pages = {f"/{p.relative_to(docs).as_posix()}" for folder in ("parishes", "bulletins") for p in (docs / folder).rglob("*.html")}
    slugs = {diocese_of(f"/parishes/{p.name}/x") for p in (docs / "parishes").glob("*") if p.is_dir()} - {""}
    slugs |= {p.name for p in (docs / "dioceses").glob("*") if p.is_dir()}
    pages |= {f"/{part}{tail}" for part in ("dioceses", "christmas", "events", "new-year") for tail in ("", *(f"/{s}{x}" for s in slugs for x in ("", "/broadcast")))}
    pages |= {"/", "/email", "/directory", "/upload", "/about", "/contacts"}
    folders = {p.name for p in (docs / "parishes").glob("*") if p.is_dir()}
    places = slugs | folders | {"other"}
    parishes = {re.sub(r"(?:-ocr)?\.html$", "", p.rsplit("/", 1)[1]) for p in pages if p.startswith("/parishes/")} | {"other"}
    events = {f"{kind}/{d}" for kind in ("signup-submit", "pdf-download") for d in places} | {f"{kind}/{k}" for kind in ("pdf-open", "text-version") for k in (*parishes, *places)}
    return sorted(n for n in pages | events if "," not in n)


def every_line(rd: "Reader", span: str, names: list[str]) -> tuple[list[dict], bool]:
    """(the counts of the 800 busiest pages and events, and of all of ours by name, was everything asked for read)."""
    got: dict[str, dict] = {}
    whole = True

    def add(payload: object) -> bool:
        for h in (payload.get("hits") or []) if isinstance(payload, dict) else []:
            if isinstance(h, dict) and h.get("path"):
                got[str(h["path"])] = h
        return isinstance(payload, dict)
    for _ in range(8):
        seen = ",".join(str(h["path_id"]) for h in got.values() if h.get("path_id"))
        payload = rd.call("stats/hits", f"{span}&limit=100" + (f"&exclude_paths={seen}" if seen else ""))
        before = len(got)
        if not add(payload) or not payload.get("more") or len(got) == before:
            break
    batch: list[str] = []
    for name in [*names, ""]:
        if batch and (not name or len(batch) == 100 or sum(map(len, batch)) + len(name) > 5000):
            whole &= add(rd.call("stats/hits", f"{span}&limit=100&path_by_name=true&include_paths=" + quote(",".join(batch), safe=",/")))
            batch = []
        batch.append(name)
    return list(got.values()), whole


def page_visits(total: object) -> int | None:
    """Page visits without our own events, from stats/total."""
    if not isinstance(total, dict) or total.get("total") is None:
        return None
    return max(0, int(total.get("total") or 0) - int(total.get("total_events") or 0))


_SIZE_NAMES = {"phone": "Phones", "largephone": "Large phones, small tablets", "tablet": "Tablets and small laptops",
               "desktop": "Computer monitors", "desktophd": "Computer monitors larger than HD", "unknown": "Unknown size"}


def _named(payload: object) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for r in (payload.get("stats", []) if isinstance(payload, dict) else []):
        name = str(r.get("name") or _SIZE_NAMES.get(str(r.get("id") or ""), "")).strip() if isinstance(r, dict) else ""
        if name:
            out.append((name, _count(r)))
    return out


def first_data_day(rd: "Reader", end: date, days: int = 120) -> str | None:
    """Earliest day in the last *days* days with any pageviews (None if unknown)."""
    saved = len(rd.notes)
    payload = rd.call("stats/total", _span(end - timedelta(days=days), end))
    del rd.notes[saved:]  # optional probe: an unsupported option is not news
    rows = payload.get("stats", []) if isinstance(payload, dict) else []
    seen = sorted(str(r.get("day"))[:10] for r in rows if isinstance(r, dict) and r.get("day") and _count_daily(r) > 0)
    return seen[0] if seen else None


def earlier_weeks(code: str, token: str, start: date, get: GetJson, notes: list[str], n: int = 6) -> list[tuple[str, str, int | None]]:
    """Page visits in each of the n 7-day windows before *start* (None = could not be read)."""
    rd = Reader(code, token, get, notes)
    out = []
    for i in range(1, n + 1):
        e = start - timedelta(days=7 * (i - 1) + 1)
        s = e - timedelta(days=6)
        total = rd.call("stats/total", _span(s, e))
        out.append((s.isoformat(), e.isoformat(), page_visits(total)))
    return out


def _count_daily(row: dict) -> int:
    try:
        return int(row.get("daily") or sum(row.get("hourly") or []))
    except (TypeError, ValueError):
        return 0


def goatcounter_week(code: str, token: str, start: date, end: date, get: GetJson, notes: list[str] | None = None,
                     names: list[str] | None = None) -> dict:
    """All GoatCounter numbers for start..end (any length of period).

    ``names``: from our_names(); without them only the 100 busiest lines are read, enough for the totals."""
    notes = notes if notes is not None else []
    rd = Reader(code, token, get, notes)
    span = _span(start, end)

    # The 100 busiest lines first: enough to go on with if the full list cannot be read. A 404 here
    # is retried with plain dates and no limit, then surfaced with the exact URL.
    hits_payload = None
    tries = [f"{span}&limit=100", f"{_span(start, end, 'date')}&limit=100", span]
    first_error = len(notes)
    for q in tries:
        hits_payload = rd.call("stats/hits", q)
        if isinstance(hits_payload, dict):
            del notes[first_error:]  # a later form worked; the earlier failures are not news
            break
    if not isinstance(hits_payload, dict):
        raise RuntimeError("the visitor list (stats/hits) could not be read")
    hits = hits_payload.get("hits", [])
    if names:
        hits, whole = every_line(rd, span, names)
        if not whole:
            notes.append("Not every page and event could be read: the smaller numbers are too low")
    pages = merge_pages([h for h in hits if isinstance(h, dict) and not h.get("event")])
    events = [h for h in hits if isinstance(h, dict) and h.get("event")]

    # Exact totals for the fixed-name events (the top-100 list can cut off small ones).
    fixed = {}
    for h in events:
        fixed[str(h.get("path"))] = _count(h)
    extra = rd.call("stats/hits", f"{span}&limit=100&path_by_name=true&include_paths=" + ",".join(EVENT_NAMES))
    for h in (extra.get("hits", []) if isinstance(extra, dict) else []):
        if isinstance(h, dict) and str(h.get("path")) in EVENT_NAMES:
            fixed[str(h.get("path"))] = max(fixed.get(str(h.get("path")), 0), _count(h))

    pageviews = page_visits(rd.call("stats/total", span))
    visitors = fixed.get(VISITOR_EVENT) or None  # None: not counted in this period
    visitors_whole = bool(visitors) and start >= VISITOR_SINCE

    top_refs = _named(rd.call("stats/toprefs", f"{span}&limit=20"))
    browsers = _named(rd.call("stats/browsers", f"{span}&limit=10"))
    systems = _named(rd.call("stats/systems", f"{span}&limit=10"))
    sizes = _named(rd.call("stats/sizes", f"{span}&limit=10"))
    countries = _named(rd.call("stats/locations", f"{span}&limit=10"))
    campaigns = _named(rd.call("stats/campaigns", f"{span}&limit=20"))

    def ranked(prefix: str) -> list[dict]:
        return sorted((h for h in pages if str(h.get("path") or "").startswith(prefix)), key=_count, reverse=True)

    def ev_sum(prefix: str) -> int:
        return sum(_count(h) for h in events if str(h.get("path") or "").startswith(prefix))

    top_pages = sorted(pages, key=_count, reverse=True)

    dioceses: dict[str, int] = {}
    for h in pages:
        d = diocese_of(str(h.get("path") or ""))
        if d:
            dioceses[d] = dioceses.get(d, 0) + _count(h)

    phone = sum(n for name, n in sizes if "phone" in name.lower())
    sized = sum(n for name, n in sizes if "unknown" not in name.lower())
    phone_source = "screen sizes"
    if not sized:  # stats/sizes came back empty: use the operating systems instead
        phone = sum(n for name, n in systems if name.lower() in ("android", "ios", "kaios", "windows phone"))
        sized = sum(n for name, n in systems if "unknown" not in name.lower())
        phone_source = "operating systems (Android, iOS)"
        if sized:
            note = "GoatCounter's screen-size list was empty, so phone share counts Android and iOS hits"
            if note not in notes:
                notes.append(note)
    email_visits = sum(n for _name, n in campaigns)
    engaged = {name: fixed.get(name, 0) for name, _ in ENGAGE}
    scroll = {name: fixed.get(name, 0) for name, _ in SCROLL}

    def share_of(n: int) -> float | None:
        return round(min(n, visitors) / visitors * 100, 1) if visitors and visitors_whole else None

    def title_pairs(items: list[dict], n: int) -> list[tuple[str, str, int]]:
        return [(str(h.get("title") or h.get("path")), str(h.get("path")), _count(h)) for h in items[:n]]

    return {
        "first_data_day": first_data_day(rd, end),
        "visitors": visitors,
        "visitors_whole": visitors_whole,
        "visitors_due": start >= VISITOR_SINCE,
        "pageviews": pageviews,
        "counted": round(min(1.0, sum(map(_count, pages)) / pageviews) * 100, 1) if pageviews and names else None,
        "top_pages": title_pairs(top_pages, 20),
        "top_refs": top_refs[:15],
        "pdf_opens": ev_sum("pdf-open/"),  # not "pdf/" as well: that is the same click again
        "pdf_downloads": ev_sum("pdf-download/"),
        "text_versions": ev_sum("text-version/"),
        "shares": sum({**{str(h.get("path")): _count(h) for h in events if str(h.get("path") or "").startswith("share/")},
                       **{name: count for name, count in fixed.items() if name.startswith("share/")}}.values()),
        "signups": fixed.get("signup/submit", 0),  # really sent; "signup-submit/" is every press of the button, mistakes too
        "find_parish": fixed.get("find-parish", 0),
        "outreach_clicks": fixed.get("outreach-click", 0),
        "top_parishes": title_pairs(ranked("/parishes/"), 10),
        "top_searches": [(str(h.get("path"))[len("search/"):], _count(h)) for h in ranked_events(events, "search/")[:10]],
        "dioceses": sorted(dioceses.items(), key=lambda kv: kv[1], reverse=True),
        "browsers": browsers,
        "systems": systems,
        "sizes": sizes,
        "countries": countries,
        "phone_share": round(phone / sized * 100, 1) if sized else None,
        "phone_share_source": phone_source,
        "email_campaigns": campaigns,
        "email_visits": email_visits,
        "engaged": engaged,
        "engaged_share": {k: share_of(v) for k, v in engaged.items()},
        "scroll": scroll,
        "scroll_share": {k: share_of(v) for k, v in scroll.items()},
    }


def ranked_events(events: list[dict], prefix: str) -> list[dict]:
    return sorted((h for h in events if str(h.get("path") or "").startswith(prefix)), key=_count, reverse=True)


def search_console_week(credentials_json: str, site: str, start: date, end: date) -> dict:
    """Clicks, impressions and top queries from the Search Console API."""
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    info = json.loads(credentials_json)
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/webmasters.readonly"]
    )
    session = AuthorizedSession(creds)
    url = (
        "https://www.googleapis.com/webmasters/v3/sites/"
        f"{quote(site, safe='')}/searchAnalytics/query"
    )
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "dimensions": ["query"], "rowLimit": 15}
    response = session.post(url, json=body, timeout=30)
    response.raise_for_status()
    rows = response.json().get("rows", [])
    totals = session.post(url, json={"startDate": start.isoformat(), "endDate": end.isoformat()}, timeout=30)
    totals.raise_for_status()
    total_rows = totals.json().get("rows", [{}])
    first = total_rows[0] if total_rows else {}
    return {
        "clicks": int(first.get("clicks") or 0),
        "impressions": int(first.get("impressions") or 0),
        "top_queries": [(r.get("keys", [""])[0], int(r.get("clicks") or 0), int(r.get("impressions") or 0)) for r in rows],
    }


def _table(headers: list[str], rows: list[list[object]]) -> list[str]:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(f"{c:,}" if isinstance(c, int) else str(c) for c in row) + " |" for row in rows]
    return out


def _share(v: float | None) -> str:
    return "n/a" if v is None else f"{v:g}%"


def _dm(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _since(first: str | None, start: date, end: date) -> str:
    """Words to add when GoatCounter began counting inside (or after) the period."""
    if not first:
        return ""
    try:
        f = date.fromisoformat(first)
    except ValueError:
        return ""
    if f > end:
        return f" No data: GoatCounter only started counting on {_dm(f)}."
    if f > start:
        return f" GoatCounter only started counting on {_dm(f)}, so this covers {(end - f).days + 1} of {(end - start).days + 1} days."
    return ""


def _people(gc: dict) -> str:
    """The number of visitors, or why there is none."""
    since = f"{VISITOR_SINCE.strftime('%d/%m/%Y')}"
    if not gc.get("visitors"):
        if gc.get("visitors_due"):
            return "could not be read"
        least = max([0, *gc.get("engaged", {}).values(), *gc.get("scroll", {}).values()])
        return f"at least {least:,}, the people who read half a page or stayed 30 seconds (everybody is counted from {since})" if least else f"not counted before {since}"
    return f"{gc['visitors']:,}" + ("" if gc.get("visitors_whole", True) else f" since {since}, when the count of people began")


def _parts(rows: list[tuple[str, int]], n: int) -> str:
    """"Ireland 85%, United Kingdom 14%": these lists mix pages and events, so only the shares mean anything."""
    whole = sum(c for _name, c in rows) or 1
    return ", ".join(f"{name} {c / whole * 100:.0f}%" if c / whole >= 0.01 else f"{name} under 1%" for name, c in rows[:n])


def advertising_section(ads: dict | None, label: str, note: str = "") -> list[str]:
    if not ads:
        return []
    eng = ads.get("engaged_share", {}).get("engaged-30s")
    lines = ["## Advertising numbers", f"_{label}{note}_", "",
             f"- Visitors: **{_people(ads)}**",
             f"- Page visits: **{ads['pageviews']:,}**" if ads.get("pageviews") is not None else "- Page visits: not available",
             f"- Visitors staying 30 seconds or more: **{_share(eng)}**",
             f"- Phone share of visits: **{_share(ads.get('phone_share'))}** (from {ads.get('phone_share_source', 'screen sizes')})"]
    if ads.get("dioceses"):
        lines.append("- Top 5 dioceses by page visits, at least: " + ", ".join(f"{diocese_name(d)} ({n:,})" for d, n in ads["dioceses"][:5]))
    if ads.get("email_visits"):
        lines.append(f"- Visits from the Sunday email: {ads['email_visits']:,}")
    return lines + [""]


def render(end: date, gc_now: dict | None, gc_before: dict | None, gsc: dict | None, notes: list[str],
           period: str = "week", ads: dict | None = None) -> str:
    if period == "month":
        start, _ = month_bounds(end)
        title, prev = f"month {start.strftime('%B %Y')}", "last month"
        ads_label = f"{start.strftime('%B %Y')} (calendar month, {_dm(start)} to {_dm(end)})"
        ads_start, ads_end = start, end
        prev_end = start - timedelta(days=1)
        prev_start = prev_end.replace(day=1)
        span_label = f"This month ({_dm(start)} to {_dm(end)})"
    else:
        start, _ = week_bounds(end)
        title, prev = f"week {_dm(start)} to {_dm(end)}", "last week"
        ads_start, ads_end = end - timedelta(days=29), end
        ads_label = f"Last 30 days ({_dm(ads_start)} to {_dm(ads_end)})"
        prev_start, prev_end = week_bounds(start - timedelta(days=1))
        span_label = f"This week, 7 days ({_dm(start)} to {_dm(end)})"
    lines = [f"# Parish Press — {title}", ""]
    if gc_now is not None:
        first = gc_now.get("first_data_day")
        lines += advertising_section(ads if ads is not None else gc_now, ads_label, _since(first, ads_start, ads_end))
        now, before = gc_now.get("pageviews"), (gc_before or {}).get("pageviews")
        prev_text = f"{prev} {before or 0:,}, {_pct(now or 0, before or 0)}"
        if gc_before is None or before is None:
            prev_text = f"{prev} could not be read"
        elif not before and first and date.fromisoformat(first) > prev_end:
            prev_text = f"{prev} {_dm(prev_start)} to {_dm(prev_end)}: no data, counting began {_dm(date.fromisoformat(first))}"
        weeks = gc_now.get("earlier_weeks") or []
        if weeks and not first:
            known = [w for w in weeks if w[2] is not None]
            if known and not any(w[2] for w in known):
                prev_text = f"{prev}: GoatCounter recorded no page visits in any of the {len(known)} weeks before this one"
        lines.append(f"## {span_label}")
        lines.append("")
        people = (gc_before or {}).get("visitors") if (gc_before or {}).get("visitors_whole") else None
        lines.append(f"**Visitors: {_people(gc_now)}**" + (f" ({prev} {people:,}, {_pct(gc_now['visitors'], people)})" if people and gc_now.get("visitors_whole") else ""))
        lines.append(f"**Page visits: {now:,}** ({prev_text})" if now is not None else "Page visits: could not be read")
        if weeks:
            lines.append("Page visits in the weeks before (oldest first): " + ", ".join(
                f"{_dm(date.fromisoformat(s))[:5]} {'?' if n is None else f'{n:,}'}" for s, _e, n in reversed(weeks)))
        lines.append(
            f"Actions: sign-ups sent in, before confirming {gc_now.get('signups', 0):,} · PDFs opened {gc_now['pdf_opens']:,} · PDFs downloaded {gc_now.get('pdf_downloads', 0):,} · "
            f"text versions opened {gc_now.get('text_versions', 0):,} · shares {gc_now['shares']:,} · Find-your-parish uses {gc_now.get('find_parish', 0):,} · "
            f"parish outreach clicks {gc_now.get('outreach_clicks', 0):,}")
        if gc_now.get("top_pages"):
            lines += ["", "Top 20 pages (page visits):"]
            lines += [f"{i}. {path} — {n:,}" for i, (_t, path, n) in enumerate(gc_now["top_pages"], 1)]
        if gc_now.get("dioceses"):
            lines += ["", "## By diocese (page visits)", ""]
            if (gc_now.get("counted") or 100) < 99:
                lines += [f"_At least this many: {100 - gc_now['counted']:.0f}% of this period's page visits could not be matched to a page, nearly all of them pages opened by very few people._", ""]
            lines += _table(["Diocese", "Page visits"], [[diocese_name(d), n] for d, n in gc_now["dioceses"][:15]])
        if gc_now["top_parishes"]:
            lines += ["", "Top parish pages:"]
            lines += [f"{i}. {title_} — {n:,}" for i, (title_, _path, n) in enumerate(gc_now["top_parishes"], 1)]
        if gc_now.get("top_refs"):
            lines += ["", "Where people come from, when their browser says (many do not): " + _parts(gc_now["top_refs"], 12)]
        if gc_now.get("countries"):
            lines += ["", "Countries: " + _parts(gc_now["countries"], 10)]
        if gc_now.get("sizes"):
            lines += ["", f"Screens (phone share {_share(gc_now.get('phone_share'))}): " + _parts(gc_now["sizes"], 6)]
        if gc_now.get("browsers"):
            lines.append("Browsers: " + _parts(gc_now["browsers"], 8))
        if gc_now.get("systems"):
            lines.append("Systems: " + _parts(gc_now["systems"], 8))
        lines += ["", "## Visits from the Sunday email", ""]
        if gc_now.get("email_campaigns"):
            lines.append(f"{gc_now['email_visits']:,} visits: " + ", ".join(f"{n} ({c})" for n, c in gc_now["email_campaigns"][:10]))
        else:
            lines.append("None recorded in this period.")
        lines += ["", "## How long people stay (each person once per visit; steps, not exact times)", ""]
        rows = [[lbl, gc_now["engaged"][k], _share(gc_now["engaged_share"][k])] for k, lbl in ENGAGE]
        rows += [[f"Scrolled to {lbl}", gc_now["scroll"][k], _share(gc_now["scroll_share"][k])] for k, lbl in SCROLL]
        lines += _table(["Stayed / scrolled", "People", "Share of visitors"], rows)
        if gc_now["top_searches"]:
            lines += ["", "Top searches: " + ", ".join(f"{term} ({n})" for term, n in gc_now["top_searches"])]
    if gc_now is not None:
        lines += ["", "_How to read this: a visitor is one person in one visit, however many pages they read. A page visit is one person opening one page; reloading it does not count again. "
                  "GoatCounter counts only people whose browser runs the page's counter script, so it misses visitors with ad or tracker blockers, "
                  "people who leave before the page loads, and PDFs opened directly from Google or from the files site (those never run a page script). "
                  "People whose browser asks not to be tracked are in the page visits but not in the visitors. Reports made before 28/12/2026 called the 100 busiest lines 'visitors', "
                  "with our own clicks and scrolls added in: those numbers were wrong and must not be used._"]
    if gsc is not None:
        lines += ["", f"**Google search, same period ({_dm(start)} to {_dm(end)}): {gsc['clicks']:,} clicks, {gsc['impressions']:,} impressions**"]
        if gsc["top_queries"]:
            lines.append("Top queries: " + ", ".join(f"{q} ({c}/{i})" for q, c, i in gsc["top_queries"]))
    if notes:
        lines += ["", *[f"_{note}_" for note in notes]]
    return "\n".join(lines) + "\n"


def _read_goatcounter(code, token, start, end, get, notes, names=None):
    """None (with a note) if even the main call failed; else the numbers."""
    local: list[str] = []
    try:
        data = goatcounter_week(code, token, start, end, get, local, names)
    except Exception as exc:  # pragma: no cover - defensive
        local.insert(0, "GoatCounter not read: " + str(exc))
        data = None
    for n in local:
        if n not in notes:
            notes.append(n)
    return data


def main(argv: list[str] | None = None, get: GetJson = http_get_json) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--end", default="", help="Last day of the period (default: yesterday)")
    parser.add_argument("--out", default="", help="Markdown file; the JSON goes next to it")
    parser.add_argument("--period", choices=["week", "month"], default="week")
    args = parser.parse_args(argv)
    end = date.fromisoformat(args.end) if args.end else date.today() - timedelta(days=1)
    if args.period == "month":
        start, end = month_bounds(end)
        prev_end = previous_month_end(start)
        prev_start, _ = month_bounds(prev_end)
    else:
        start, _ = week_bounds(end)
        prev_start, prev_end = week_bounds(start - timedelta(days=1))
    notes: list[str] = []

    gc_now = gc_before = ads = None
    code = os.environ.get("GOATCOUNTER_CODE", "").strip() or "parishpress"
    token = os.environ.get("GOATCOUNTER_API_TOKEN", "").strip()
    if token:
        names = our_names()
        gc_now = _read_goatcounter(code, token, start, end, get, notes, names)
        if gc_now is not None:
            gc_before = _read_goatcounter(code, token, prev_start, prev_end, get, notes)
            try:
                gc_now["earlier_weeks"] = earlier_weeks(code, token, start, get, notes)
            except Exception:  # pragma: no cover - optional context
                pass
            if args.period == "week":  # advertisers ask for monthly figures
                ads = _read_goatcounter(code, token, end - timedelta(days=29), end, get, notes, [n for n in names if n.startswith("/")])
        if gc_now is None and any(" 404" in n for n in notes):
            notes.append(f"A 404 means GoatCounter found no such site or path: check the site code '{code}' "
                         f"and that the API token was made on {code}.goatcounter.com")
        if any(" 401" in n or " 403" in n for n in notes):
            notes.append("Token refused: make an API token with 'Read statistics' ticked")
    else:
        notes.append("GoatCounter not read: GOATCOUNTER_API_TOKEN not set")

    gsc = None
    creds = os.environ.get("GSC_SERVICE_ACCOUNT_JSON", "").strip()
    if creds:
        try:
            gsc = search_console_week(creds, os.environ.get("GSC_SITE", DEFAULT_GSC_SITE), start, end)
        except Exception as exc:
            reason = _why(exc)
            if "403" in reason and "has not been used" not in reason:
                try:
                    who = json.loads(creds).get("client_email") or "the service account"
                except ValueError:
                    who = "the service account"
                reason += f" (add {who} as a user of the parishpress.ie property in Search Console)"
            notes.append(f"Search Console not read: {reason}")
    else:
        notes.append("Search Console not read: no service account set")

    report = render(end, gc_now, gc_before, gsc, notes, args.period, ads)
    if args.out:
        out = Path(args.out)
        out.write_text(report, encoding="utf-8")
        out.with_suffix(".json").write_text(json.dumps({
            "period": args.period, "start": start.isoformat(), "end": end.isoformat(),
            "goatcounter": gc_now, "previous": gc_before, "last_30_days": ads,
            "search_console": gsc, "notes": notes,
        }, indent=2, ensure_ascii=False, default=list), encoding="utf-8")
    sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
