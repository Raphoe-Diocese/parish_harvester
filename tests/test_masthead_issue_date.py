from datetime import date

from harvester.bulletin_freshness import (
    issue_date_from_pages, masthead_issue_date, text_date_before_harvest_week)

T = date(2026, 12, 6)
CHERRY = (
    "Baptisms We welcome those baptized recently\\nChurch Collection Next weekend 12/13 December\\n"
    "Sunday 29th Nov 2026 Winning Numbers; 6, 16, 24. Jackpot Winner; Margaret Roche\\n"
    "6th November 2026, Second Sunday of Advent\\nwww.cherryorchardparish.com\\n"
).replace("\\n", "\n")


def test_masthead_beats_lottery_and_collection_dates():
    assert masthead_issue_date(CHERRY, T) == T
    assert text_date_before_harvest_week(CHERRY, T) is None
    assert issue_date_from_pages([CHERRY], T) == (T, "masthead")


def test_old_masthead_is_still_old():
    old = "Sunday 29th Nov 2026 Winning Numbers\n29th November 2026, First Sunday of Advent\n"
    assert masthead_issue_date(old, T) is None
    assert text_date_before_harvest_week(old, T) == date(2026, 11, 29)


def test_body_heading_verdict_is_fresh_for_masthead(tmp_path):
    from harvester.bulletin_freshness import pdf_body_heading_verdict
    from reportlab.pdfgen import canvas
    pdf = tmp_path / "c.pdf"
    c = canvas.Canvas(str(pdf))
    y = 800
    for line in CHERRY.splitlines():
        c.drawString(40, y, line)
        y -= 20
    c.save()
    v = pdf_body_heading_verdict(pdf, T)
    assert v is not None and v.status == "fresh" and v.extracted_date == T
