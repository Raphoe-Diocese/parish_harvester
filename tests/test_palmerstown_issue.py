from datetime import date

from harvester.bulletin_freshness import issue_date_from_pages, old_issue_from_pages


FRONT = "Parish Bulletin\nThe Parish of St Philomena\nPalmerstown\n"
SCHEDULE = (
    "FAMILY GIVING\nSunday 29-Nov-26 €875\n"
    "COMMON FUND\nSunday 29-Nov-26 €550\n"
    "Saturday, 05 Dec 10am\nSunday, 06 Dec 9.30am\n"
    "Saturday, 12 Dec 10am\nSunday, 13 Dec 9.30am\n"
)
WRONG_FILENAME_DATE = date(2026, 11, 6)
WRONG_FILENAME = "https://palmerstownparish.com/01-Dec-No.-1-05-06-Nov-2026.pdf"
ISSUE = date(2026, 12, 6)
NEXT_WEEK = date(2026, 12, 13)


def test_palmerstown_printed_weekend_beats_wrong_filename_not_next_week():
    pages = [FRONT, SCHEDULE]
    assert issue_date_from_pages(pages, ISSUE, url=WRONG_FILENAME) == (ISSUE, "later_page")
    assert old_issue_from_pages(pages, ISSUE, WRONG_FILENAME_DATE) is None
    assert issue_date_from_pages(pages, NEXT_WEEK, url=WRONG_FILENAME) == (None, "front_outside")
    assert old_issue_from_pages(pages, NEXT_WEEK, WRONG_FILENAME_DATE) == ISSUE


def test_requires_exact_parish_and_concordant_prior_collection():
    for pages in (
        [FRONT.replace("Palmerstown", "Dunleer"), SCHEDULE],
        [FRONT, SCHEDULE.replace("29-Nov-26", "22-Nov-26")],
        [FRONT, SCHEDULE.replace("Sunday, 06 Dec", "Sunday, 07 Dec")],
    ):
        assert issue_date_from_pages(pages, ISSUE, url=WRONG_FILENAME)[0] is None
        assert old_issue_from_pages(pages, ISSUE, WRONG_FILENAME_DATE) == WRONG_FILENAME_DATE


def test_palmerstown_fetch_verdict_blocks_future_and_next_week(tmp_path, monkeypatch):
    from harvester import bulletin_freshness
    from harvester.fetcher import freshness_after_unknown_url

    pdf = tmp_path / "palmerstown.pdf"
    pdf.touch()
    monkeypatch.setattr(bulletin_freshness, "read_pdf_page_texts", lambda *a, **k: [FRONT, SCHEDULE])
    assert freshness_after_unknown_url(WRONG_FILENAME, pdf, ISSUE).status == "fresh"
    assert freshness_after_unknown_url(WRONG_FILENAME, pdf, date(2026, 11, 29)).reason == "date_ahead_of_target"
    assert freshness_after_unknown_url(WRONG_FILENAME, pdf, NEXT_WEEK).reason == "date_behind_of_target"
