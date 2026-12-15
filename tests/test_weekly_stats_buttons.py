"""Weekly stats: button clicks and always-listed pages must not depend on top-N ranking."""
from __future__ import annotations

from datetime import date
from urllib.parse import parse_qs, urlsplit

from scripts import weekly_stats as ws

START, END = date(2026, 12, 7), date(2026, 12, 13)

# 150 busy pages outrank every event, so the unfiltered top-100 list holds no events at all.
PAGES = [{"path": f"/parishes/x/p{i}.html", "title": f"P{i}", "count": 1000 - i, "event": False} for i in range(150)]
PAGES += [
    {"path": "/", "title": "Home", "count": 91, "event": False},
    {"path": "/directory/", "title": "Contacts", "count": 4, "event": False},
    {"path": "/directory/dublin/", "title": "Contacts Dublin", "count": 3, "event": False},
    {"path": "/events/", "title": "What's on", "count": 5, "event": False},
    {"path": "/christmas/", "title": "Christmas", "count": 338, "event": False},
    {"path": "/christmas/dublin/index.html", "title": "Christmas Dublin", "count": 147, "event": False},
    {"path": "/christmas/dublin/?utm=x", "title": "Christmas Dublin", "count": 3, "event": False},
]
EVENTS = [
    {"path": "share/whatsapp", "count": 6, "event": True},
    {"path": "share/facebook", "count": 2, "event": True},
    {"path": "share/copy", "count": 1, "event": True},        # old name
    {"path": "share/copy-link", "count": 4, "event": True},
    {"path": "share/x", "count": 1, "event": True},           # not a listed button
    {"path": "signup/website", "count": 7, "event": True},
    {"path": "signup-submit/raphoe", "count": 2, "event": True},  # old name
    {"path": "report/week", "count": 3, "event": True},
    {"path": "report/sent", "count": 1, "event": True},
    {"path": "pdf/open", "count": 40, "event": True},
    {"path": "pdf/download", "count": 21, "event": True},
]
ALL = PAGES + EVENTS


def server(url: str, headers: dict) -> object:
    """Mimics the GoatCounter calls: limit, filter, include_paths by name; most-visited first."""
    parts = urlsplit(url)
    q = parse_qs(parts.query)
    if parts.path.endswith("/stats/total"):
        return {"total": 5000}
    if not parts.path.endswith("/stats/hits"):
        return {"stats": []}
    rows = sorted(ALL, key=lambda h: -h["count"])
    if "include_paths" in q:
        wanted = set(q["include_paths"])
        rows = [h for h in rows if h["path"] in wanted]
    if "filter" in q:
        rows = [h for h in rows if q["filter"][0].lower() in h["path"].lower()]
    limit = int(q.get("limit", ["20"])[0])
    return {"total": 900, "hits": rows[:limit], "more": len(rows) > limit}


def week() -> dict:
    return ws.goatcounter_week("c", "t", START, END, server)


def test_events_outside_the_top_100_are_still_counted() -> None:
    w = week()
    listed = [h["path"] for h in server("https://c/api/v0/stats/hits?limit=100", {})["hits"]]
    assert not any(p.startswith(("share/", "signup", "pdf/")) for p in listed)  # the old reader saw none of them
    b = w["buttons"]
    assert dict(b["shares"]) == {
        "WhatsApp": 6, "Facebook": 2, "Copy link": 5, "Email": 0, "Phone share sheet": 0, "Other share buttons": 1}
    assert b["shares_total"] == 14 and w["shares"] == 14
    assert b["signups"] == 9 and w["signups"] == 9          # new name 7 + old name 2
    assert dict(b["reports"])["Wrong week"] == 3 and dict(b["reports"])["Wrong parish"] == 0
    assert dict(b["reports"])["Other or not recorded"] == 1 and b["reports_total"] == 4
    assert b["pdf_opens"] == 40 and b["pdf_downloads"] == 21


def test_button_clicks_section_shows_every_row_with_zeros() -> None:
    text = ws.render(END, week(), None, None, [])
    assert "## Button clicks" in text
    for row in ("| Share: WhatsApp | 6 |", "| Share: Email | 0 |", "| Share: Phone share sheet | 0 |",
                "| **Sign-ups on the website** | 9 |", "| Reader report: Wrong parish | 0 |",
                "| Reader report: Wrong week | 3 |", "| Reader report: Missing pages | 0 |",
                "| PDF: Open PDF | 40 |", "| PDF: Download | 21 |"):
        assert row in text, row
    assert "PDF opens 40 · shares 14" in text


def test_button_clicks_all_zero_when_no_events() -> None:
    b = ws.button_clicks({})
    assert b["shares_total"] == 0 and b["signups"] == 0 and b["reports_total"] == 0
    assert b["pdf_opens"] == 0 and b["pdf_downloads"] == 0
    text = "\n".join(ws.button_section(b))
    assert "| Share: Facebook | 0 |" in text and "| Reader report: Wrong week | 0 |" in text


def test_old_pdf_names_still_read() -> None:
    b = ws.button_clicks({"pdf-open/ardara": 5, "pdf/parishes/x.pdf": 5, "pdf-download/raphoe": 2, "share/native": 3, "share/copy": 1})
    assert b["pdf_opens"] == 5          # the old reader sent two events per click: not added together
    assert b["pdf_downloads"] == 2
    assert dict(b["shares"])["Phone share sheet"] == 3 and dict(b["shares"])["Copy link"] == 1


def test_key_pages_listed_even_outside_the_top_20() -> None:
    w = week()
    assert all(not p.startswith(("/christmas", "/directory", "/events")) for _t, p, _n in w["top_pages"])
    k = w["key_pages"]
    assert k["home"] == 91
    groups = {g["root"]: g for g in k["groups"]}
    assert dict(groups["/christmas"]["rows"])["/christmas"] == 338
    assert dict(groups["/christmas"]["rows"])["/christmas/dublin"] == 150   # index.html and ?utm variants added
    assert groups["/directory"]["total"] == 7
    text = ws.render(END, w, None, None, [])
    assert "## Key pages (always listed, even outside the top 20)" in text
    assert "| Home page (/) | 91 |" in text and "| /christmas | 338 |" in text
    assert "| /events | 5 |" in text and "| /directory/dublin | 3 |" in text


def test_key_pages_show_zero_when_nobody_visited() -> None:
    def empty(url: str, headers: dict) -> object:
        return {"total": 0, "hits": []} if "/stats/hits" in url else {"total": 0, "stats": []}

    w = ws.goatcounter_week("c", "t", START, END, empty)
    text = ws.render(END, w, None, None, [])
    assert "| Home page (/) | 0 |" in text and "| /christmas | 0 |" in text and "| /events | 0 |" in text
    assert "| Share: WhatsApp | 0 |" in text


def test_dry_run_prints_and_writes_nothing(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "stats.md"
    assert ws.main(["--end", END.isoformat(), "--out", str(out), "--dry-run"], get=server) == 0
    assert not out.exists() and not out.with_suffix(".json").exists()
    printed = capsys.readouterr().out
    assert "## Button clicks" in printed and "| Share: WhatsApp | 6 |" in printed


def test_failed_events_call_shows_not_read_never_zero() -> None:
    # The exact-name call (include_paths) and the report/ filter both fail: report rows have no source left.
    def get(url: str, headers: dict) -> object:
        if "/stats/hits" in url and ("include_paths=report" in url or "filter=report%2F" in url):
            raise OSError("boom")
        return server(url, headers)
    notes: list[str] = []
    w = ws.goatcounter_week("c", "t", START, END, get, notes)
    assert any("failed" in n for n in notes)
    b = w["buttons"]
    assert b["reports_total"] is None and dict(b["reports"])["Wrong week"] is None
    text = "\n".join(ws.button_section(b))
    assert "| Reader report: Wrong week | not read |" in text
    assert "| Reader report: Wrong parish | not read |" in text
    assert "| Reader report: Wrong week | 0 |" not in text
    assert "| Share: WhatsApp | 6 |" in text  # rows that were read are still numbers


def test_failed_filter_only_marks_its_own_rows_unread() -> None:
    b = ws.button_clicks({"signup/website": 7}, {"filter:share/"})
    assert dict(b["shares"])["Other share buttons"] is None and b["shares_total"] is None
    assert dict(b["shares"])["WhatsApp"] == 0   # exact names were read fine
    assert b["signups"] == 7


def test_real_zero_still_shows_zero() -> None:
    b = ws.button_clicks({}, set())
    text = "\n".join(ws.button_section(b))
    assert "| Reader report: Wrong week | 0 |" in text
    assert "| not read |" not in text and b["reports_total"] == 0


def test_confirmations_are_not_problem_reports() -> None:
    b = ws.button_clicks({"report/week": 3, "report/correct": 5})
    assert b["reports_total"] == 3 and b["reports_correct"] == 5
    text = "\n".join(ws.button_section(b))
    assert "not a problem" in text and "| Reader report: Wrong week | 3 |" in text
    assert "sent from the site" in text and "not yet confirmed" in text
