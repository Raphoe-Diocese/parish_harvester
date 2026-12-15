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


DIOCESE_PREFIXES = ("dioceses", "parishes", "christmas", "events")
ENGAGE = (("engaged-30s", "30 seconds"), ("engaged-2min", "2 minutes"), ("engaged-5min", "5 minutes"))
SCROLL = (("scroll-50", "50% of page"), ("scroll-90", "90% of page"))
EVENT_NAMES = [n for n, _ in ENGAGE + SCROLL] + ["find-parish", "outreach-click", "share/native"]


# ---- Button clicks (events). One naming scheme since 14/12/2026 (docs/assets/site-stats.js);
# older names stay readable. GoatCounter's hit list is cut off at 100 paths, and small events
# rank far below the pages, so events are asked for by exact name / prefix filter, never taken
# from the top of the list.
SHARE_BUTTONS = (
    ("WhatsApp", ("share/whatsapp",)),
    ("Facebook", ("share/facebook",)),
    ("Copy link", ("share/copy-link", "share/copy")),
    ("Email", ("share/email",)),
    ("Phone share sheet", ("share/phone", "share/native")),
)
REPORT_KINDS = (
    ("parish", "Wrong parish"), ("week", "Wrong week"), ("pages", "Missing pages"),
    ("broken", "Won't open"), ("text", "Text is wrong"), ("event", "Mass time or event is wrong"),
    ("source", "Reader knows where to find it"), ("other", "Something else"),
    ("correct", "Right parish and week (confirmation)"),
)
SIGNUP_EVENT = "signup/website"
PDF_OPEN, PDF_DOWNLOAD = "pdf/open", "pdf/download"
EXACT_EVENT_NAMES = (
    [n for _l, names in SHARE_BUTTONS for n in names] + [SIGNUP_EVENT, PDF_OPEN, PDF_DOWNLOAD, "report/sent"]
    + [f"report/{k}" for k, _l in REPORT_KINDS]
)
# Older, open-ended names: found with GoatCounter's path filter.
EVENT_FILTERS = ("share/", "signup", "report/", "pdf-open/", "pdf-download/")
# Pages that are always listed, whatever their rank (real paths: see docs/ and scripts/enrich_site.py,
# scripts/contact_directory.py). Home is "/", the others are folders with one page per diocese.
KEY_PAGE_GROUPS = (
    ("Contacts directory", "/directory"),
    ("What's on (events)", "/events"),
    ("Christmas", "/christmas"),
)


def norm_event(path: object) -> str:
    return re.split(r"[?#]", str(path or ""), maxsplit=1)[0].strip().lstrip("/").lower()


def button_clicks(ev: dict[str, int], unread: set[str] | None = None) -> dict:
    """The "Button clicks" numbers from {event name: count}; every row is present, zeros included.

    *unread* names what could not be read: exact event names whose call failed, and "filter:<text>" for a
    failed path-filter call. A row that depends on any of them is None (shown as "not read"), never 0.
    """
    unread = unread or set()

    def bad(*names: str, filters: tuple[str, ...] = ()) -> bool:
        return any(x in unread for x in names) or any(f"filter:{f}" in unread for f in filters)

    def tot(rows: list) -> int | None:
        return None if any(c is None for _l, c in rows) else sum(c for _l, c in rows)

    def n(name: str) -> int:
        return int(ev.get(name, 0))

    def prefix(pre: str, skip: tuple[str, ...] = ()) -> int:
        return sum(v for k, v in ev.items() if k.startswith(pre) and k not in skip)

    known_share = {name for _l, names in SHARE_BUTTONS for name in names}
    shares = [(label, None if bad(*names) else sum(n(x) for x in names)) for label, names in SHARE_BUTTONS]
    shares.append(("Other share buttons", None if bad(filters=("share/",)) else prefix("share/", tuple(known_share))))
    reports = [(label, None if bad(f"report/{k}") else n(f"report/{k}")) for k, label in REPORT_KINDS]
    known_report = {f"report/{k}" for k, _l in REPORT_KINDS}
    reports.append(("Other or not recorded", None if bad(filters=("report/",)) else prefix("report/", tuple(known_report))))
    # "correct" is a confirmation, not a problem report: it stays out of the problem total.
    problems = [(label, c) for (label, c), (k, _l) in zip(reports, REPORT_KINDS + (("", ""),)) if k != "correct"]
    correct = dict(reports).get(dict(REPORT_KINDS)["correct"])
    legacy_opens = max(prefix("pdf-open/"), prefix("pdf/", (PDF_OPEN, PDF_DOWNLOAD)))
    return {
        "shares": shares,
        "shares_total": tot(shares),
        "signups": None if bad(SIGNUP_EVENT, filters=("signup",)) else n(SIGNUP_EVENT) + prefix("signup-submit/"),
        "reports": reports,
        "reports_total": tot(problems),
        "reports_correct": correct,
        "pdf_opens": None if bad(PDF_OPEN, filters=("pdf-open/",)) else n(PDF_OPEN) + legacy_opens,
        "pdf_downloads": None if bad(PDF_DOWNLOAD, filters=("pdf-download/",)) else n(PDF_DOWNLOAD) + prefix("pdf-download/"),
    }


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
        return parts[1]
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
    # The API wants date-times; end is the exclusive midnight after the last day.
    return urlencode({
        "start": f"{start.isoformat()}T00:00:00Z",
        "end": f"{(end + timedelta(days=1)).isoformat()}T00:00:00Z",
    })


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
            note = f"GET {self.host}/api/v0/{path}?{query} failed: {_why(exc)}"
            if note not in self.notes:
                self.notes.append(note)
            if required:
                raise
            return None


def _named(payload: object) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for r in (payload.get("stats", []) if isinstance(payload, dict) else []):
        name = str(r.get("name") or "").strip() if isinstance(r, dict) else ""
        if name:
            out.append((name, _count(r)))
    return out


def first_data_day(rd: "Reader", end: date, days: int = 120) -> str | None:
    """Earliest day in the last *days* days with any pageviews (None if unknown)."""
    saved = len(rd.notes)
    payload = rd.call("stats/total", _span(end - timedelta(days=days), end) + "&daily=true")
    del rd.notes[saved:]  # optional probe: an unsupported option is not news
    rows = payload.get("stats", []) if isinstance(payload, dict) else []
    seen = sorted(str(r.get("day"))[:10] for r in rows if isinstance(r, dict) and r.get("day") and _count_daily(r) > 0)
    return seen[0] if seen else None


def earlier_weeks(code: str, token: str, start: date, get: GetJson, notes: list[str], n: int = 6) -> list[tuple[str, str, int | None]]:
    """Pageviews in each of the n 7-day windows before *start* (None = could not be read)."""
    rd = Reader(code, token, get, notes)
    out = []
    for i in range(1, n + 1):
        e = start - timedelta(days=7 * (i - 1) + 1)
        s = e - timedelta(days=6)
        total = rd.call("stats/total", _span(s, e))
        out.append((s.isoformat(), e.isoformat(), int(total.get("total") or 0) if isinstance(total, dict) and total.get("total") is not None else None))
    return out


def _count_daily(row: dict) -> int:
    try:
        return int(row.get("daily") or sum(row.get("hourly") or []))
    except (TypeError, ValueError):
        return 0


def _event_rows(payload: object) -> list[dict]:
    return [h for h in (payload.get("hits", []) if isinstance(payload, dict) else [])
            if isinstance(h, dict) and h.get("event")]


def read_event_counts(rd: "Reader", span: str, listed_events: list[dict], notes: list[str],
                      unread: set[str] | None = None) -> dict[str, int]:
    """{event name: visitors} that does not depend on the event ranking in the top 100 paths.

    Sources, combined with max() per name (they cover the same period): the events that were in the
    main list; exact names asked for with include_paths; and path filters for the older open-ended names.
    A failed call is recorded in *unread* (if given) so a missing count is not shown as 0: exact names whose
    batch failed (unless a working filter also covers the name), and "filter:<text>" for a failed filter.
    """
    failed_names: set[str] = set()
    failed_filters: set[str] = set()
    good_filters: list[str] = []
    out: dict[str, int] = {}

    def take(rows: list[dict]) -> None:
        for h in rows:
            name = norm_event(h.get("path"))
            if name:
                out[name] = max(out.get(name, 0), _count(h))

    take(listed_events)
    names = list(dict.fromkeys(EXACT_EVENT_NAMES))
    for i in range(0, len(names), 25):
        q = f"{span}&limit=100&path_by_name=true&" + "&".join(f"include_paths={quote(n, safe='')}" for n in names[i:i + 25])
        payload = rd.call("stats/hits", q)
        if isinstance(payload, dict):
            take(_event_rows(payload))
        else:
            failed_names.update(names[i:i + 25])
    for f in EVENT_FILTERS:
        payload = rd.call("stats/hits", f"{span}&limit=100&filter={quote(f, safe='')}")
        if isinstance(payload, dict):
            good_filters.append(f)
        else:
            failed_filters.add(f)
        rows = _event_rows(payload)
        take(rows)
        if isinstance(payload, dict) and payload.get("more") and len(rows) >= 100:
            note = f"More than 100 event paths matched '{f}': the smallest are not counted"
            if note not in notes:
                notes.append(note)
    if unread is not None:
        unread.update(x for x in failed_names if not any(f in x for f in good_filters))
        unread.update(f"filter:{f}" for f in failed_filters)
    return out


def read_key_pages(rd: "Reader", span: str, listed_pages: list[dict]) -> dict:
    """Visitors for the home page and the contacts, What's on and Christmas pages, whatever their rank.

    {"home": int, "groups": [{"label", "root", "rows": [(path, n)], "total", "read": bool}]}
    """
    counts: dict[str, int] = {}

    def take(rows: list[dict]) -> None:
        for h in merge_pages([r for r in rows if isinstance(r, dict) and not r.get("event")]):
            counts[h["path"]] = max(counts.get(h["path"], 0), _count(h))

    take(listed_pages)
    home_payload = rd.call("stats/hits", f"{span}&limit=100&path_by_name=true&include_paths=%2F&include_paths=%2Findex.html")
    home_ok = isinstance(home_payload, dict)
    if home_ok:
        take(home_payload.get("hits", []))
    groups = []
    for label, root in KEY_PAGE_GROUPS:
        payload = rd.call("stats/hits", f"{span}&limit=100&filter={quote(root, safe='')}")
        ok = isinstance(payload, dict)
        if ok:
            take(payload.get("hits", []))
        rows = sorted(((p, n) for p, n in counts.items() if p == root or p.startswith(root + "/")),
                      key=lambda kv: (kv[0] != root, -kv[1], kv[0]))
        if not any(p == root for p, _n in rows):
            rows.insert(0, (root, 0))
        groups.append({"label": label, "root": root, "rows": rows, "total": sum(n for _p, n in rows), "read": ok})
    return {"home": counts.get("/", 0), "home_read": home_ok, "groups": groups}


def goatcounter_week(code: str, token: str, start: date, end: date, get: GetJson, notes: list[str] | None = None) -> dict:
    """All GoatCounter numbers for start..end (any length of period)."""
    notes = notes if notes is not None else []
    rd = Reader(code, token, get, notes)
    span = _span(start, end)

    # Per-path visitors first: it also carries the period's visitor total. A 404 here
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
    pages = merge_pages([h for h in hits if isinstance(h, dict) and not h.get("event")])
    events = [h for h in hits if isinstance(h, dict) and h.get("event")]

    # Exact totals for the fixed-name events (the top-100 list can cut off small ones).
    fixed = {}
    for h in events:
        fixed[str(h.get("path"))] = _count(h)
    extra = rd.call("stats/hits", f"{span}&limit=100&path_by_name=true&" + "&".join(f"include_paths={n}" for n in EVENT_NAMES))
    for h in (extra.get("hits", []) if isinstance(extra, dict) else []):
        if isinstance(h, dict) and str(h.get("path")) in EVENT_NAMES:
            fixed[str(h.get("path"))] = max(fixed.get(str(h.get("path")), 0), _count(h))

    unread_events: set[str] = set()
    event_counts = read_event_counts(rd, span, events, notes, unread_events)
    key_pages = read_key_pages(rd, span, pages)

    pageviews = None
    total = rd.call("stats/total", span)
    if isinstance(total, dict) and total.get("total") is not None:
        pageviews = int(total.get("total") or 0)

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

    buttons = button_clicks(event_counts, unread_events)
    top_pages = sorted(pages, key=_count, reverse=True)
    visitors = hits_payload.get("total") if isinstance(hits_payload, dict) else None
    if visitors is None:  # older payloads: fall back to the sum over paths
        visitors = sum(_count(h) for h in pages)
    visitors = int(visitors or 0)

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
        return round(min(n, visitors) / visitors * 100, 1) if visitors else None

    def title_pairs(items: list[dict], n: int) -> list[tuple[str, str, int]]:
        return [(str(h.get("title") or h.get("path")), str(h.get("path")), _count(h)) for h in items[:n]]

    return {
        "first_data_day": first_data_day(rd, end),
        "visitors": visitors,
        "pageviews": pageviews,
        "top_pages": title_pairs(top_pages, 20),
        "top_refs": top_refs[:15],
        "pdf_opens": buttons["pdf_opens"],
        "pdf_downloads": buttons["pdf_downloads"],
        "text_versions": ev_sum("text-version/"),
        "shares": buttons["shares_total"],
        "signups": buttons["signups"],
        "buttons": buttons,
        "key_pages": key_pages,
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


def _nr(n: int | None) -> str:
    """A count for the text, or "not read" when its GoatCounter call failed (never 0)."""
    return "not read" if n is None else f"{n:,}"


def button_section(b: dict | None) -> list[str]:
    if not b:
        return []
    correct_label = dict(REPORT_KINDS)["correct"]
    rows: list[list[object]] = [[f"Share: {label}", _nr(n)] for label, n in b["shares"]]
    rows.append(["**Shares, all buttons**", _nr(b["shares_total"])])
    rows.append(["**Sign-ups on the website**", _nr(b["signups"])])
    rows += [[f"Reader report: {label}", _nr(n)] for label, n in b["reports"] if label != correct_label]
    rows.append(["**Problem reports sent from the site, all types (excludes confirmations)**", _nr(b["reports_total"])])
    rows.append([f"Reader report: {correct_label}, sent from the site (not a problem)", _nr(b["reports_correct"])])
    rows.append(["PDF: Open PDF", _nr(b["pdf_opens"])])
    rows.append(["PDF: Download", _nr(b["pdf_downloads"])])
    return ["", "## Button clicks", "",
            "_Visitors who used each button this period (GoatCounter counts a visitor once per button per day, "
            "so this is a little under the raw clicks). 0 means none recorded; \"not read\" means the GoatCounter "
            "call failed (see Notes). Sign-ups are sign-up forms sent from the site, including any not yet confirmed. "
            "Reader reports are reports sent from the site, counted when the reader submits, before the server answers._", "",
            *_table(["Button", "Visitors"], rows)]


def key_pages_section(k: dict | None) -> list[str]:
    if not k:
        return []
    rows: list[list[object]] = [["Home page (/)", k["home"] if k.get("home_read", True) else "not read"]]
    for g in k["groups"]:
        if not g["read"]:
            rows.append([f"{g['label']} ({g['root']})", "not read"])
            continue
        rows += [[path, n] for path, n in g["rows"]]
        if len(g["rows"]) > 1:
            rows.append([f"**All {g['label']} pages, added up**", g["total"]])
    return ["", "## Key pages (always listed, even outside the top 20)", "", *_table(["Page", "Visitors"], rows)]


def advertising_section(ads: dict | None, label: str, note: str = "") -> list[str]:
    if not ads:
        return []
    eng = ads.get("engaged_share", {}).get("engaged-30s")
    lines = ["## Advertising numbers", f"_{label}{note}_", "",
             f"- Unique visitors: **{ads['visitors']:,}**",
             f"- Pageviews: **{ads['pageviews']:,}**" if ads.get("pageviews") is not None else "- Pageviews: not available",
             f"- Visits staying 30 seconds or more: **{_share(eng)}**",
             f"- Phone share of visits: **{_share(ads.get('phone_share'))}** (from {ads.get('phone_share_source', 'screen sizes')})"]
    if ads.get("dioceses"):
        lines.append("- Top 5 dioceses by visitors: " + ", ".join(f"{diocese_name(d)} ({n:,})" for d, n in ads["dioceses"][:5]))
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
        before = (gc_before or {}).get("visitors", 0)
        prev_text = f"{prev} {before:,}, {_pct(gc_now['visitors'], before)}"
        if gc_before is None:
            prev_text = f"{prev} could not be read"
        elif not before and first and date.fromisoformat(first) > prev_end:
            prev_text = f"{prev} {_dm(prev_start)} to {_dm(prev_end)}: no data, counting began {_dm(date.fromisoformat(first))}"
        weeks = gc_now.get("earlier_weeks") or []
        if weeks and not first:
            known = [w for w in weeks if w[2] is not None]
            if known and not any(w[2] for w in known):
                prev_text = f"{prev}: GoatCounter recorded no pageviews in any of the {len(known)} weeks before this one"
        lines.append(f"## {span_label}")
        lines.append("")
        lines.append(
            f"**Visitors: {gc_now['visitors']:,}** ({prev_text}) · "
            f"PDF opens {_nr(gc_now['pdf_opens'])} · shares {_nr(gc_now['shares'])}"
        )
        if weeks:
            lines.append("Pageviews in the weeks before (oldest first): " + ", ".join(
                f"{_dm(date.fromisoformat(s))[:5]} {'?' if n is None else f'{n:,}'}" for s, _e, n in reversed(weeks)))
        if gc_now.get("pageviews") is not None:
            pb = (gc_before or {}).get("pageviews")
            lines.append(f"Pageviews: {gc_now['pageviews']:,}" + (f" ({prev} {pb:,}, {_pct(gc_now['pageviews'], pb)})" if pb is not None else ""))
        lines.append(
            f"Actions: PDF downloads {_nr(gc_now.get('pdf_downloads', 0))} · text-version opens {gc_now.get('text_versions', 0):,} · "
            f"sign-ups {_nr(gc_now.get('signups', 0))} · Find-your-parish uses {gc_now.get('find_parish', 0):,} · "
            f"parish outreach clicks {gc_now.get('outreach_clicks', 0):,}")
        lines += button_section(gc_now.get("buttons"))
        if gc_now.get("top_pages"):
            lines += ["", "Top 20 pages (visitors):"]
            lines += [f"{i}. {path} — {n:,}" for i, (_t, path, n) in enumerate(gc_now["top_pages"], 1)]
        lines += key_pages_section(gc_now.get("key_pages"))
        if gc_now.get("dioceses"):
            lines += ["", "## By diocese (visitors per page, added up; a visitor who reads two pages counts twice)", ""]
            lines += _table(["Diocese", "Visitors"], [[diocese_name(d), n] for d, n in gc_now["dioceses"][:15]])
        if gc_now["top_parishes"]:
            lines += ["", "Top parish pages:"]
            lines += [f"{i}. {title_} — {n:,}" for i, (title_, _path, n) in enumerate(gc_now["top_parishes"], 1)]
        if gc_now.get("top_refs"):
            lines += ["", "Top referrers (pageviews, not visitors): " + ", ".join(f"{name} ({n})" for name, n in gc_now["top_refs"])]
        if gc_now.get("countries"):
            lines += ["", "Countries (hits): " + ", ".join(f"{name} ({n})" for name, n in gc_now["countries"])]
        if gc_now.get("sizes"):
            lines += ["", f"Devices, hits (phone share {_share(gc_now.get('phone_share'))}): " + ", ".join(f"{name} ({n})" for name, n in gc_now["sizes"])]
        if gc_now.get("browsers"):
            lines.append("Browsers (hits): " + ", ".join(f"{name} ({n})" for name, n in gc_now["browsers"][:8]))
        if gc_now.get("systems"):
            lines.append("Systems (hits): " + ", ".join(f"{name} ({n})" for name, n in gc_now["systems"][:8]))
        lines += ["", "## Visits from the Sunday email", ""]
        if gc_now.get("email_campaigns"):
            lines.append(f"{gc_now['email_visits']:,} visits: " + ", ".join(f"{n} ({c})" for n, c in gc_now["email_campaigns"][:10]))
        else:
            lines.append("None recorded in this period.")
        lines += ["", "## Engagement (share of visitors; GoatCounter gives buckets, not exact time on page)", ""]
        rows = [[lbl, gc_now["engaged"][k], _share(gc_now["engaged_share"][k])] for k, lbl in ENGAGE]
        rows += [[f"Scrolled to {lbl}", gc_now["scroll"][k], _share(gc_now["scroll_share"][k])] for k, lbl in SCROLL]
        lines += _table(["Stayed / scrolled", "Visitors", "Share"], rows)
        if gc_now["top_searches"]:
            lines += ["", "Top searches: " + ", ".join(f"{term} ({n})" for term, n in gc_now["top_searches"])]
    if gc_now is not None:
        lines += ["", "_How to read GoatCounter: it counts only people whose browser runs the page's counter script, so it misses visitors with ad or tracker blockers, "
                  "people who leave before the page loads, and PDFs opened directly from Google or from the files site (those never run a page script). "
                  "Google Search Console counts every click, so its number is always higher. Referrer, country, browser and system lists count pageviews, not visitors._"]
    if gsc is not None:
        lines += ["", f"**Google search, same period ({_dm(start)} to {_dm(end)}): {gsc['clicks']:,} clicks, {gsc['impressions']:,} impressions**"]
        if gsc["top_queries"]:
            lines.append("Top queries: " + ", ".join(f"{q} ({c}/{i})" for q, c, i in gsc["top_queries"]))
    if notes:
        lines += ["", *[f"_{note}_" for note in notes]]
    return "\n".join(lines) + "\n"


def _read_goatcounter(code, token, start, end, get, notes):
    """None (with a note) if even the main call failed; else the numbers."""
    local: list[str] = []
    try:
        data = goatcounter_week(code, token, start, end, get, local)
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
    parser.add_argument("--dry-run", action="store_true",
                        help="Print the report to the screen only: write no files (--out is ignored)")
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
        gc_now = _read_goatcounter(code, token, start, end, get, notes)
        if gc_now is not None:
            gc_before = _read_goatcounter(code, token, prev_start, prev_end, get, notes)
            try:
                gc_now["earlier_weeks"] = earlier_weeks(code, token, start, get, notes)
            except Exception:  # pragma: no cover - optional context
                pass
            if args.period == "week":  # advertisers ask for monthly figures
                ads = _read_goatcounter(code, token, end - timedelta(days=29), end, get, notes)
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
    if args.out and args.dry_run:
        sys.stderr.write("--dry-run: nothing written (--out ignored)\n")
    elif args.out:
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
