from datetime import date

import pytest

from scripts.boxed_bingo_candidate import printed_bingo_candidates

fitz = pytest.importorskip("pymupdf")


def render_notice(clock_x, *, clock_text="@ 9pm. All welcome!"):
    doc = fitz.open()
    page = doc.new_page(width=600, height=800)
    page.draw_rect(fitz.Rect(120, 200, 320, 262))
    page.insert_text((130, 216), "Christmas Bingo", fontsize=10)
    page.insert_text((130, 234), "Saturday 19th in Cliffoney Hall", fontsize=10)
    page.insert_text((clock_x, 252), clock_text, fontsize=10)
    return doc


def test_separate_printed_start_must_be_inside_same_box():
    with render_notice(130) as doc:
        result, = printed_bingo_candidates(doc[0], date(2026, 12, 13))
        assert result["start"] == "9pm" and result["venue"] == "Cliffoney Hall"
        assert result["day"] == "2026-12-19" and "end" not in result
    with render_notice(352) as doc:
        assert printed_bingo_candidates(doc[0], date(2026, 12, 13)) == []


def test_conflicting_weekday_and_unrecognised_time_are_not_candidates():
    with render_notice(130) as doc:
        assert printed_bingo_candidates(doc[0], date(2025, 12, 13)) == []
    with render_notice(130, clock_text="@ 9. All welcome!") as doc:
        assert printed_bingo_candidates(doc[0], date(2026, 12, 13)) == []
