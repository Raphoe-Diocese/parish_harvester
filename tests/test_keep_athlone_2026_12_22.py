"""22/12/2026: Athlone's real 20/12 paper was dropped when its website was slow."""
import asyncio
from datetime import date
from pathlib import Path

from harvester import fetcher, keep_this_week as keep
from harvester.fetcher import ParishEntry

SUNDAY = date(2026, 12, 20)
BODY = ("\nMonday 21st December - Sunday 27th December\nMasses 9.30am Tuesday 22nd December Confessions 8pm\n"
        "Thursday 24th December Mass 9pm\nOffertory collection last week €4,275\nParish Office 090 6472088 email office@parish.ie\n"
        "Recent deaths: rest in peace. Baptisms by arrangement.\n" + "Notice about the parish hall and its many users. " * 12)


def _pages(monkeypatch, text):
    from harvester import bulletin_freshness

    monkeypatch.setattr(bulletin_freshness, "read_pdf_page_texts", lambda *a, **k: [text])


def test_a_column_for_the_week_ahead_is_not_the_papers_date(monkeypatch):
    _pages(monkeypatch, "Anniversaries for the week ahead\nMonday 21st December - Sunday 27th December\nSt Mary's Parish\nSunday 20th December 2026" + BODY)
    assert not keep._dated_outside_week(Path("x.pdf"), SUNDAY)


def test_last_weeks_paper_is_still_outside(monkeypatch):
    _pages(monkeypatch, "St Mary's Parish\nSunday 13th December 2026" + BODY)
    assert keep._dated_outside_week(Path("x.pdf"), SUNDAY)


def test_an_older_heading_is_never_excused(monkeypatch):
    _pages(monkeypatch, "St Mary's Parish\nSunday 6th December 2026\nSunday 20th December 2026" + BODY)
    assert keep._dated_outside_week(Path("x.pdf"), SUNDAY)


def test_a_dead_website_gets_two_tries_not_three(monkeypatch, tmp_path):
    tries = []

    async def slow(*a, **k):
        tries.append(1)
        raise TimeoutError

    monkeypatch.setattr(fetcher, "_fetch_entry", slow)
    monkeypatch.setattr(fetcher, "_RETRY_DELAY_S", 0)
    monkeypatch.setattr(fetcher.time, "sleep", lambda *_: None)
    entry = ParishEntry(key="slow", display_name="Slow", pattern="F", content_type="pdf", example_url="https://slow.ie/a.pdf",
                        bulletin_page="https://slow.ie/", all_urls=["https://slow.ie/"])
    result = asyncio.run(fetcher.fetch_parish(entry, tmp_path, SUNDAY, None))
    assert len(tries) == 2 and result.error.startswith("Total timeout exceeded")
