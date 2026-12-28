"""GAMEPLAN A4: weekly stats line from GoatCounter (offline)."""
from __future__ import annotations

from datetime import date
from urllib.parse import parse_qs, urlsplit

from scripts import weekly_stats as ws

END = date(2026, 12, 13)


class Goat:
    """GoatCounter as its source has it: 100 lines at most, "total" of the lines returned, events in the grand total."""

    def __init__(self, rows: dict[str, int], more_paths: int = 0):
        self.rows = [{"id": n, "path": p, "title": "", "event": not p.startswith("/")} for n, p in enumerate(rows, 1)]
        self.count = {r["path"]: c for r, c in zip(self.rows, rows.values())}
        self.urls: list[str] = []

    def __call__(self, url: str, headers: dict) -> object:
        self.urls.append(url)
        what, q = urlsplit(url).path.split("/api/v0/")[1], parse_qs(urlsplit(url).query)
        if what == "stats/total":
            events = sum(c for p, c in self.count.items() if not p.startswith("/"))
            return {"total": sum(self.count.values()), "total_events": events}
        if what == "stats/hits":
            rows = self.rows
            if "include_paths" in q:
                key = "path" if "path_by_name" in q else "id"
                rows = [r for r in rows if str(r[key]) in q["include_paths"][0].split(",")]  # a second include_paths= is not read
            if "exclude_paths" in q:
                rows = [r for r in rows if str(r["id"]) not in q["exclude_paths"][0].split(",")]
            rows = sorted((r for r in rows if self.count[r["path"]]), key=lambda r: -self.count[r["path"]])
            size = min(100, int(q.get("limit", ["20"])[0]))
            out = [{"path_id": r["id"], **{k: r[k] for k in ("path", "title", "event")}, "count": self.count[r["path"]]} for r in rows[:size]]
            return {"hits": out, "total": sum(h["count"] for h in out), "more": len(rows) > size}
        return {"stats": []}


BUSY = {f"/parishes/raphoe/p{n}.html": 500 + n for n in range(950)}
SMALL = {"signup/submit": 64, "signup-submit/raphoe": 50, "signup-submit/derry": 29, "pdf-open/ardara": 6, "pdf/docs/ardara.pdf": 8, "pdf-download/raphoe": 2, "text-version/ardara": 4,
         "share/whatsapp": 3, "share/copy-link": 1, "search/christmas mass": 5, "engaged-30s": 9000, "scroll-50": 9500, "engaged-30s/parishes/raphoe/p1.html": 90,
         "/parishes/cork_and_ross/a.html": 7, "/dioceses/cork-and-ross": 3, "/parishes/galway/a.html": 2, "/events/galway-kilmacduagh-and-kilfenora": 1}


def _week(goat, start=date(2026, 12, 7), end=END, **more):
    notes: list[str] = []
    return ws.goatcounter_week("c", "t", start, end, goat, notes, [n for n in (*BUSY, *SMALL) if not n.startswith(("search/", "engaged", "scroll"))], **more), notes


def test_small_numbers_are_counted_though_hundreds_of_pages_are_busier() -> None:
    """Until 28/12/2026 only the 100 busiest lines were read: "sign-ups 0" in a week with 64."""
    week, notes = _week(Goat({**BUSY, **SMALL}))
    assert week["signups"] == 64 and week["text_versions"] == 4 and week["shares"] == 4
    assert week["counted"] == 100.0 and notes == []


def test_a_pdf_opened_once_is_counted_once() -> None:
    week, _ = _week(Goat({**BUSY, **SMALL}))
    assert (week["pdf_opens"], week["pdf_downloads"]) == (6, 2)  # "pdf/..." is sent for the same clicks


def test_clicks_and_scrolls_are_not_page_visits() -> None:
    week, _ = _week(Goat({**BUSY, **SMALL}))
    assert week["pageviews"] == sum(BUSY.values()) + 7 + 3 + 2 + 1


def test_every_page_of_a_diocese_is_added_up_under_one_name() -> None:
    week, _ = _week(Goat({**BUSY, **SMALL}))
    assert week["dioceses"] == [("raphoe", sum(BUSY.values())), ("cork-and-ross", 10), ("galway-kilmacduagh-and-kilfenora", 3)]
    assert ws.diocese_name("cork_and_ross") == ws.diocese_name("cork-and-ross")


def test_visitors_are_people_and_only_when_they_were_counted() -> None:
    before, _ = _week(Goat({**BUSY, **SMALL}))
    assert before["visitors"] is None and before["engaged_share"]["engaged-30s"] is None
    week, _ = _week(Goat({**BUSY, **SMALL, "visitor": 18000}), date(2027, 1, 4), date(2027, 1, 10))
    assert week["visitors"] == 18000 and week["visitors_whole"] and week["engaged_share"]["engaged-30s"] == 50.0
    part, _ = _week(Goat({**BUSY, "visitor": 9000}), date(2026, 12, 28), date(2027, 1, 3))
    assert part["visitors"] == 9000 and not part["visitors_whole"]


def test_the_next_days_first_hour_is_not_in_the_week() -> None:
    goat = Goat(BUSY)
    _week(goat)
    assert any("end=2026-12-13T23%3A00%3A00Z" in u for u in goat.urls) and not any("2026-12-14T00" in u for u in goat.urls)


def test_a_list_not_read_is_said_out_loud() -> None:
    goat = Goat({**BUSY, **SMALL})

    def get(url: str, headers: dict) -> object:
        if "path_by_name" in url and "signup-submit" in url:
            raise RuntimeError("no")
        return goat(url, headers)
    week, notes = _week(get)
    assert week["pageviews"] and any("too low" in n for n in notes)


def test_our_own_names_are_the_real_pages_and_events() -> None:
    names = ws.our_names()
    assert {"/", "/dioceses/raphoe", "/events/cork-and-ross", "/christmas/dublin", "signup-submit/raphoe", "signup-submit/other", "pdf-download/derry", "share"} - set(names) == {"share"}
    assert any(n.startswith("/parishes/raphoe/") for n in names) and any(n.startswith("pdf-open/") for n in names)


def test_report_says_when_people_began_to_be_counted(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    monkeypatch.setattr(ws, "our_names", lambda: [*BUSY, *SMALL])
    out = tmp_path / "s.md"
    ws.main(["--end", END.isoformat(), "--out", str(out)], get=Goat({**BUSY, **SMALL}))
    assert "**Visitors: at least 9,500, the people who read half a page or stayed 30 seconds (everybody is counted from 29/12/2026)**" in out.read_text()
    ws.main(["--end", "2027-01-17", "--out", str(out)], get=Goat({**BUSY, **SMALL, "visitor": 18000}))
    text = out.read_text()
    assert "**Visitors: 18,000** (last week 18,000, +0%)" in text and "sign-ups sent in, before confirming 64" in text


def test_the_site_counts_people_on_the_first_page_of_a_visit_only() -> None:
    from pathlib import Path
    script = (Path(ws.__file__).resolve().parents[1] / "docs/assets/site-stats.js").read_text(encoding="utf-8")
    assert f'if (from !== location.host) send("{ws.VISITOR_EVENT}"' in script


def fake_get(url: str, headers: dict) -> object:
    assert headers["Authorization"] == "Bearer t"
    this_week = "start=2026-12-07" in url
    if "/stats/total" in url:
        return {"total": 450 if this_week else 250, "total_events": 5}
    if "/stats/toprefs" in url:
        return {"stats": [{"name": "Google", "count": 70}, {"name": "", "count": 5}, {"name": "facebook.com", "count": 20}]}
    return {
        "total": 300 if this_week else 200,
        "hits": [
            {"path": "/parishes/raphoe/ardara.html", "title": "Ardara", "count": 40, "event": False},
            {"path": "/parishes/derry/buncrana.html", "title": "Buncrana", "count": 55, "event": False},
            {"path": "/", "title": "Home", "count": 90, "event": False},
            {"path": "search/christmas mass", "count": 12, "event": True},
            {"path": "pdf/mega_pdf/raphoe_mega_bulletin.pdf", "count": 9, "event": True},
            {"path": "share/whatsapp", "count": 3, "event": True},
        ]
    }


def test_week_bounds_are_seven_days_ending_sunday() -> None:
    assert ws.week_bounds(END) == (date(2026, 12, 7), END)


def test_goatcounter_week_counts_and_ranks() -> None:
    week = ws.goatcounter_week("parishpress", "t", date(2026, 12, 7), END, fake_get)
    assert week["visitors"] is None and week["pageviews"] == 445  # 450 less our own 5 events
    assert week["top_pages"][0] == ("Home", "/", 90)
    assert [p for _t, p, _n in week["top_pages"]][:3] == ["/", "/parishes/derry/buncrana.html", "/parishes/raphoe/ardara.html"]
    assert week["top_refs"] == [("Google", 70), ("facebook.com", 20)]
    assert week["pdf_opens"] == 0 and week["shares"] == 3
    assert [t for t, _p, _n in week["top_parishes"]] == ["Buncrana", "Ardara"]
    assert week["top_searches"] == [("christmas mass", 12)]


def test_report_line_compares_with_last_week(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("GOATCOUNTER_CODE", "parishpress")
    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "stats.md"
    assert ws.main(["--end", END.isoformat(), "--out", str(out)], get=fake_get) == 0
    text = out.read_text()
    assert "07/12/2026 to 13/12/2026" in text
    assert "**Page visits: 445** (last week 245, +82%)" in text
    assert "1. Buncrana — 55" in text
    assert "1. / — 90" in text
    assert "(many do not): Google 78%, facebook.com 22%" in text
    assert "Search Console not read" in text


def test_missing_token_is_a_note_not_a_failure(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("GOATCOUNTER_API_TOKEN", raising=False)
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "stats.md"
    assert ws.main(["--end", END.isoformat(), "--out", str(out)], get=fake_get) == 0
    assert "GOATCOUNTER_API_TOKEN not set" in out.read_text()


def test_extras_failing_does_not_lose_visitors() -> None:
    def get(url: str, headers: dict) -> object:
        if "/stats/hits" in url:
            return {"total": 7, "hits": [{"path": "/a", "count": 7}]}
        raise RuntimeError("boom")

    week = ws.goatcounter_week("c", "t", date(2026, 12, 7), END, get)
    assert week["top_pages"][0][1:] == ("/a", 7) and week["pageviews"] is None and week["top_refs"] == []


def test_404_note_explains_code_and_token(tmp_path, monkeypatch) -> None:
    from urllib.error import HTTPError

    def get(url: str, headers: dict) -> object:
        raise HTTPError(url, 404, "not found", {}, None)

    monkeypatch.setenv("GOATCOUNTER_CODE", "parishpress")
    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "s.md"
    ws.main(["--end", END.isoformat(), "--out", str(out)], get=get)
    text = out.read_text()
    assert "GoatCounter not read" in text
    assert "GET parishpress.goatcounter.com/api/v0/stats/hits?" in text  # exact host and path, no token
    assert "Bearer" not in text and "token refused" not in text.lower()


def test_empty_code_defaults_to_parishpress(tmp_path, monkeypatch) -> None:
    seen: list[str] = []

    def get(url: str, headers: dict) -> object:
        seen.append(url)
        return fake_get(url, headers)

    monkeypatch.setenv("GOATCOUNTER_CODE", "")
    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    ws.main(["--end", END.isoformat(), "--out", str(tmp_path / "s.md")], get=get)
    assert seen and all(u.startswith("https://parishpress.goatcounter.com/api/v0/") for u in seen)


def rich_get(url: str, headers: dict) -> object:
    if "/stats/hits" in url:
        return {"total": 200, "hits": [
            {"path": "/", "count": 100, "event": False},
            {"path": "/dioceses/raphoe/", "count": 60, "event": False},
            {"path": "/parishes/raphoe/ardara.html", "count": 20, "event": False},
            {"path": "/christmas/derry/", "count": 10, "event": False},
            {"path": "/events/derry/", "count": 5, "event": False},
            {"path": "pdf-open/ardara", "count": 7, "event": True},
            {"path": "pdf-download/raphoe", "count": 2, "event": True},
            {"path": "text-version/ardara", "count": 4, "event": True},
            {"path": "signup/submit", "count": 3, "event": True},
            {"path": "visitor", "count": 200, "event": True},
            {"path": "engaged-30s", "count": 80, "event": True},
            {"path": "engaged-2min", "count": 40, "event": True},
            {"path": "engaged-5min", "count": 10, "event": True},
            {"path": "scroll-50", "count": 100, "event": True},
            {"path": "scroll-90", "count": 20, "event": True},
        ]}
    if "/stats/total" in url:
        return {"total": 350}
    if "/stats/sizes" in url:
        return {"stats": [{"name": "Phones", "count": 120}, {"name": "Large phones", "count": 30}, {"name": "Desktop", "count": 50}]}
    if "/stats/campaigns" in url:
        return {"stats": [{"name": "raphoe-2026-12-06", "count": 25}]}
    if "/stats/locations" in url:
        return {"stats": [{"name": "Ireland", "count": 150}, {"name": "United Kingdom", "count": 30}]}
    if "/stats/" in url:
        return {"stats": [{"name": "Chrome", "count": 90}]}
    return {}


def test_rich_report_and_json(tmp_path, monkeypatch) -> None:
    import json

    monkeypatch.setattr(ws, "VISITOR_SINCE", date(2026, 11, 1))

    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GOATCOUNTER_CODE", raising=False)
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "2026-12-13.md"
    ws.main(["--end", END.isoformat(), "--out", str(out)], get=rich_get)
    text = out.read_text()
    assert text.index("## Advertising numbers") < text.index("**Visitors: 200**")
    assert "Phone share of visits: **75%**" in text
    assert "Visitors staying 30 seconds or more: **40%**" in text
    assert "| Raphoe Diocese | 80 |" in text
    assert "Top 5 dioceses by page visits, at least: Raphoe Diocese (80), Derry Diocese (15)" in text
    assert "25 visits: raphoe-2026-12-06 (25)" in text
    assert "Scrolled to 90% of page | 20 | 10%" in text
    assert "PDFs opened 7" in text and "PDFs downloaded 2" in text and "text versions opened 4" in text and "sign-ups sent in, before confirming 3" in text
    data = json.loads((tmp_path / "2026-12-13.json").read_text())
    g = data["goatcounter"]
    assert g["visitors"] == 200 and g["email_visits"] == 25 and g["phone_share"] == 75.0
    assert g["engaged_share"]["engaged-5min"] == 5.0 and dict(map(tuple, g["dioceses"]))["derry"] == 15


def test_monthly_report_uses_calendar_month(tmp_path, monkeypatch) -> None:
    urls: list[str] = []

    def get(url: str, headers: dict) -> object:
        urls.append(url)
        return rich_get(url, headers)

    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "m.md"
    ws.main(["--end", "2026-11-30", "--period", "month", "--out", str(out)], get=get)
    assert any("start=2026-11-01T00%3A00%3A00Z&end=2026-11-30T23" in u for u in urls)
    assert any("start=2026-10-01T00%3A00%3A00Z&end=2026-10-31T23" in u for u in urls)
    assert "# Parish Press — month November 2026" in out.read_text()
    assert (tmp_path / "m.json").exists()


def test_hits_retries_with_plain_dates() -> None:
    from urllib.error import HTTPError

    def get(url: str, headers: dict) -> object:
        if "/stats/hits" in url and "T00" in url:
            raise HTTPError(url, 404, "not found", {}, None)
        return rich_get(url, headers)

    week = ws.goatcounter_week("parishpress", "t", date(2026, 12, 7), END, get)
    assert week["top_pages"][0][1:] == ("/", 100)


def test_paths_merge_and_dioceses_get_names() -> None:
    assert ws.normalize_path("/dioceses/raphoe/index.html") == "/dioceses/raphoe"
    assert ws.normalize_path("/dioceses/raphoe/") == "/dioceses/raphoe"
    assert ws.normalize_path("/parishes/dromore/seapatrick.html?googsrc=ai-uk") == "/parishes/dromore/seapatrick.html"
    assert ws.normalize_path("/?x=1") == "/"
    assert ws.diocese_of("/dioceses/raphoe/index.html?a=b") == "raphoe"
    assert ws.diocese_name("down_and_connor").startswith("Down")
    assert ws.diocese_name("unknown_place") == "Unknown Place"

    def get(url: str, headers: dict) -> object:
        return {"total": 90, "hits": [
            {"path": "/dioceses/raphoe", "title": "R", "count": 41},
            {"path": "/dioceses/raphoe/index.html", "title": "R", "count": 36},
            {"path": "/parishes/raphoe/a.html?googsrc=x", "count": 5},
            {"path": "/parishes/raphoe/a.html", "count": 4},
        ]}

    week = ws.goatcounter_week("c", "t", date(2026, 12, 7), END, get)
    assert week["dioceses"] == [("raphoe", 86)]
    assert week["top_pages"][0][1:] == ("/dioceses/raphoe", 77)


def test_phone_share_falls_back_to_systems_and_periods_are_labelled(tmp_path, monkeypatch) -> None:
    def get(url: str, headers: dict) -> object:
        if "/stats/hits" in url and "start=2026-11-24" in url:
            return {"total": 0, "hits": []}
        if "/stats/total" in url and "start=2026-11-24" in url:
            return {"total": 0}
        if "/stats/sizes" in url:
            return {"stats": []}
        if "/stats/systems" in url:
            return {"stats": [{"name": "Android", "count": 60}, {"name": "iOS", "count": 20}, {"name": "Windows", "count": 20}]}
        if "/stats/total" in url:
            return {"total": 500, "stats": [{"day": "2026-12-01", "daily": 5}, {"day": "2026-12-02", "daily": 9}]}
        return rich_get(url, headers)

    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "s.md"
    ws.main(["--end", "2026-12-07", "--out", str(out)], get=get)
    text = out.read_text()
    assert "Phone share of visits: **80%**" in text
    assert "Last 30 days (08/11/2026 to 07/12/2026)" in text
    assert "GoatCounter only started counting on 01/12/2026, so this covers 7 of 30 days" in text
    assert "## This week, 7 days (01/12/2026 to 07/12/2026)" in text
    assert "last week 24/11/2026 to 30/11/2026: no data, counting began 01/12/2026" in text
    assert "ad or tracker blockers" in text


def test_earlier_weeks_are_listed_and_zero_history_is_explained(tmp_path, monkeypatch) -> None:
    def get(url: str, headers: dict) -> object:
        if "/stats/hits" in url and "start=2026-11-24" in url:
            return {"total": 0, "hits": []}
        if "/stats/total" in url and "start=2026-12-01" not in url:
            return {"total": 0}
        return rich_get(url, headers)

    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "s.md"
    ws.main(["--end", "2026-12-07", "--out", str(out)], get=get)
    text = out.read_text()
    assert "Page visits in the weeks before (oldest first): 20/10 0, 27/10 0" in text
    assert "no page visits in any of the 6 weeks before this one" in text


def test_share_totals_include_exact_event_paths_outside_top_list() -> None:
    def get(url: str, headers: dict) -> object:
        if "/stats/hits" in url and ",share/phone," in url:
            return {"hits": [
                {"path": "share/phone", "count": 4, "event": True},
                {"path": "share/native", "count": 2, "event": True},
                {"path": "share/copy-link", "count": 1, "event": True},
                {"path": "share/whatsapp", "count": 3, "event": True},
            ]}
        return fake_get(url, headers)
    week = ws.goatcounter_week("parishpress", "t", date(2026, 12, 7), END, get)
    assert week["shares"] == 10  # WhatsApp in both responses is counted once.
