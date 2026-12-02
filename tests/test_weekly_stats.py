"""GAMEPLAN A4: weekly stats line from GoatCounter (offline)."""
from __future__ import annotations

from datetime import date

from scripts import weekly_stats as ws

END = date(2026, 12, 13)


def fake_get(url: str, headers: dict) -> object:
    assert headers["Authorization"] == "Bearer t"
    this_week = "start=2026-12-07" in url
    if "/stats/total" in url:
        return {"total": 300 if this_week else 200}
    return {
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
    assert week["visitors"] == 300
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
    assert "Search Console not read" in text


def test_missing_token_is_a_note_not_a_failure(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("GOATCOUNTER_API_TOKEN", raising=False)
    monkeypatch.delenv("GSC_SERVICE_ACCOUNT_JSON", raising=False)
    out = tmp_path / "stats.md"
    assert ws.main(["--end", END.isoformat(), "--out", str(out)], get=fake_get) == 0
    assert "GOATCOUNTER_API_TOKEN not set" in out.read_text()
