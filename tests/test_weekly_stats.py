"""GAMEPLAN A4: weekly stats line from GoatCounter (offline)."""
from __future__ import annotations

from datetime import date

from scripts import weekly_stats as ws

END = date(2026, 12, 13)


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
    assert week["visitors"] == 300 and week["pageviews"] == 450
    assert week["top_pages"][0] == ("Home", "/", 90)
    assert [p for _t, p, _n in week["top_pages"]][:3] == ["/", "/parishes/derry/buncrana.html", "/parishes/raphoe/ardara.html"]
    assert week["top_refs"] == [("Google", 70), ("facebook.com", 20)]
    assert week["pdf_opens"] == 9 and week["shares"] == 3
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
    assert "**Visitors: 300** (last week 200, +50%)" in text
    assert "1. Buncrana — 55" in text
    assert "Pageviews: 450" in text and "1. / — 90" in text
    assert "Top referrers (pageviews, not visitors): Google (70)" in text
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
    assert week["visitors"] == 7 and week["pageviews"] is None and week["top_refs"] == []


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
            {"path": "signup-submit/raphoe", "count": 3, "event": True},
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

    monkeypatch.setenv("GOATCOUNTER_API_TOKEN", "t")
    monkeypatch.delenv("GOATCOUNTER_CODE", raising=False)
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "2026-12-13.md"
    ws.main(["--end", END.isoformat(), "--out", str(out)], get=rich_get)
    text = out.read_text()
    assert text.index("## Advertising numbers") < text.index("**Visitors: 200**")
    assert "Phone share of visits: **75%**" in text
    assert "Visits staying 30 seconds or more: **40%**" in text
    assert "| Raphoe Diocese | 80 |" in text
    assert "Top 5 dioceses by visitors: Raphoe Diocese (80), Derry Diocese (15)" in text
    assert "25 visits: raphoe-2026-12-06 (25)" in text
    assert "Scrolled to 90% of page | 20 | 10%" in text
    assert "PDF opens 7" in text and "PDF downloads 2" in text and "text-version opens 4" in text and "sign-ups 3" in text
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
    assert any("start=2026-11-01T00%3A00%3A00Z&end=2026-12-01" in u for u in urls)
    assert any("start=2026-10-01T00%3A00%3A00Z&end=2026-11-01" in u for u in urls)
    assert "# Parish Press — month November 2026" in out.read_text()
    assert (tmp_path / "m.json").exists()


def test_hits_retries_with_plain_dates() -> None:
    from urllib.error import HTTPError

    def get(url: str, headers: dict) -> object:
        if "/stats/hits" in url and "T00" in url:
            raise HTTPError(url, 404, "not found", {}, None)
        return rich_get(url, headers)

    week = ws.goatcounter_week("parishpress", "t", date(2026, 12, 7), END, get)
    assert week["visitors"] == 200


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
    assert "Pageviews in the weeks before (oldest first): 20/10 0, 27/10 0" in text
    assert "no pageviews in any of the 6 weeks before this one" in text


def test_share_totals_include_exact_event_paths_outside_top_list() -> None:
    def get(url: str, headers: dict) -> object:
        if "/stats/hits" in url and "include_paths=share/phone" in url:
            return {"hits": [
                {"path": "share/phone", "count": 4, "event": True},
                {"path": "share/native", "count": 2, "event": True},
                {"path": "share/copy-link", "count": 1, "event": True},
                {"path": "share/whatsapp", "count": 3, "event": True},
            ]}
        return fake_get(url, headers)
    week = ws.goatcounter_week("parishpress", "t", date(2026, 12, 7), END, get)
    assert week["shares"] == 10  # WhatsApp in both responses is counted once.
