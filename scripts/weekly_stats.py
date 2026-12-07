#!/usr/bin/env python3
"""Weekly visitor stats line for the Sunday report (GAMEPLAN A4).

Reads GoatCounter (visits, top parish pages, top search terms, PDF opens)
and, when a service account is set up for it, Google Search Console (clicks,
impressions, top queries). Writes one short Markdown report.

    GOATCOUNTER_CODE=parishpress GOATCOUNTER_API_TOKEN=... \\
      python scripts/weekly_stats.py --end 2026-12-13 --out stats.md

Environment (all optional; a missing one just leaves its part out):
  GOATCOUNTER_CODE           site code (repo variable, "parishpress")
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


def week_bounds(end: date) -> tuple[date, date]:
    """The 7 days ending on *end* (inclusive)."""
    return end - timedelta(days=6), end


def _pct(now: int, before: int) -> str:
    if not before:
        return "new" if now else "no change"
    change = (now - before) / before * 100
    return f"{change:+.0f}%"


def goatcounter_week(code: str, token: str, start: date, end: date, get: GetJson) -> dict:
    base = f"https://{code}.goatcounter.com/api/v0"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    # The API wants full date-times rounded to the hour; end is exclusive
    # midnight after the last day.
    span = urlencode({
        "start": f"{start.isoformat()}T00:00:00Z",
        "end": f"{(end + timedelta(days=1)).isoformat()}T00:00:00Z",
    })
    # Per-path visitors first: it also carries the week's visitor total.
    hits_payload = get(f"{base}/stats/hits?{span}&limit=100", headers)
    hits = hits_payload.get("hits", []) if isinstance(hits_payload, dict) else []
    pages = [h for h in hits if isinstance(h, dict) and not h.get("event")]
    events = [h for h in hits if isinstance(h, dict) and h.get("event")]

    # Pageviews and referrers are extras: a failure there must not lose the rest.
    pageviews = None
    try:
        total = get(f"{base}/stats/total?{span}", headers)
        if isinstance(total, dict) and total.get("total") is not None:
            pageviews = int(total.get("total") or 0)
    except Exception:
        pass
    top_refs: list[tuple[str, int]] = []
    try:
        refs = get(f"{base}/stats/toprefs?{span}&limit=10", headers)
        for r in (refs.get("stats", []) if isinstance(refs, dict) else []):
            name = str(r.get("name") or "").strip() if isinstance(r, dict) else ""
            if name:
                top_refs.append((name, int(r.get("count") or 0)))
    except Exception:
        pass

    def count(item: dict) -> int:
        try:
            return int(item.get("count") or 0)
        except (TypeError, ValueError):
            return 0

    parish_pages = sorted(
        (h for h in pages if str(h.get("path") or "").startswith("/parishes/")),
        key=count,
        reverse=True,
    )
    searches = sorted(
        (h for h in events if str(h.get("path") or "").startswith("search/")),
        key=count,
        reverse=True,
    )
    pdf_opens = sum(count(h) for h in events if str(h.get("path") or "").startswith("pdf/"))
    shares = sum(count(h) for h in events if str(h.get("path") or "").startswith("share/"))
    top_pages = sorted(pages, key=count, reverse=True)
    visitors = hits_payload.get("total") if isinstance(hits_payload, dict) else None
    if visitors is None:  # older payloads: fall back to the sum over paths
        visitors = sum(count(h) for h in pages)
    return {
        "visitors": int(visitors or 0),
        "pageviews": pageviews,
        "top_pages": [(str(h.get("title") or h.get("path")), str(h.get("path")), count(h)) for h in top_pages[:15]],
        "top_refs": top_refs[:10],
        "pdf_opens": pdf_opens,
        "shares": shares,
        "top_parishes": [(str(h.get("title") or h.get("path")), str(h.get("path")), count(h)) for h in parish_pages[:10]],
        "top_searches": [(str(h.get("path"))[len("search/"):], count(h)) for h in searches[:10]],
    }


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
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "dimensions": ["query"], "rowLimit": 10}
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


def render(end: date, gc_now: dict | None, gc_before: dict | None, gsc: dict | None, notes: list[str]) -> str:
    start, _ = week_bounds(end)
    lines = [f"# Parish Press — week {start.strftime('%d/%m/%Y')} to {end.strftime('%d/%m/%Y')}", ""]
    if gc_now is not None:
        before = (gc_before or {}).get("visitors", 0)
        lines.append(
            f"**Visitors: {gc_now['visitors']:,}** (last week {before:,}, {_pct(gc_now['visitors'], before)}) · "
            f"PDF opens {gc_now['pdf_opens']:,} · shares {gc_now['shares']:,}"
        )
        if gc_now.get("pageviews") is not None:
            lines.append(f"Pageviews: {gc_now['pageviews']:,}")
        if gc_now.get("top_pages"):
            lines += ["", "Top 15 pages (visitors):"]
            lines += [f"{i}. {path} — {n:,}" for i, (_t, path, n) in enumerate(gc_now["top_pages"], 1)]
        if gc_now.get("top_refs"):
            lines += ["", "Top referrers: " + ", ".join(f"{name} ({n})" for name, n in gc_now["top_refs"])]
        if gc_now["top_parishes"]:
            lines += ["", "Top parish pages:"]
            lines += [f"{i}. {title} — {n:,}" for i, (title, _path, n) in enumerate(gc_now["top_parishes"], 1)]
        if gc_now["top_searches"]:
            lines += ["", "Top searches: " + ", ".join(f"{term} ({n})" for term, n in gc_now["top_searches"])]
    if gsc is not None:
        lines += ["", f"**Google search: {gsc['clicks']:,} clicks, {gsc['impressions']:,} impressions**"]
        if gsc["top_queries"]:
            lines.append("Top queries: " + ", ".join(f"{q} ({c}/{i})" for q, c, i in gsc["top_queries"]))
    if notes:
        lines += ["", *[f"_{note}_" for note in notes]]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None, get: GetJson = http_get_json) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--end", default="", help="Last day of the week (default: yesterday)")
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    end = date.fromisoformat(args.end) if args.end else date.today() - timedelta(days=1)
    start, _ = week_bounds(end)
    prev_start, prev_end = week_bounds(start - timedelta(days=1))
    notes: list[str] = []

    gc_now = gc_before = None
    code = os.environ.get("GOATCOUNTER_CODE", "").strip()
    token = os.environ.get("GOATCOUNTER_API_TOKEN", "").strip()
    if code and token:
        try:
            gc_now = goatcounter_week(code, token, start, end, get)
            gc_before = goatcounter_week(code, token, prev_start, prev_end, get)
        except Exception as exc:  # one source failing must not hide the other
            reason = _why(exc)
            if "401" in reason or "403" in reason:
                reason += " (token refused: make an API token with 'Read statistics' ticked)"
            if "404" in reason:
                reason += (f" (check repo variable GOATCOUNTER_CODE is just the site code, e.g. parishpress, "
                           f"and the API token was made on {code}.goatcounter.com)")
            notes.append(f"GoatCounter not read: {reason}")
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

    report = render(end, gc_now, gc_before, gsc, notes)
    if args.out:
        Path(args.out).write_text(report, encoding="utf-8")
    sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
