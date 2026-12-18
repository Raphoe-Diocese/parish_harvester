"""The spatial finder is independent evidence, never automatic publication."""

from scripts.spatial_listing_candidates import Line, notices


def test_close_adjacent_column_does_not_donate_clock():
    rows = [
        Line(20, 10, 140, 21, "Christmas Day - Masses"),
        Line(170, 22, 250, 33, "9.45am"),
        Line(23, 24, 145, 35, "8.30 a.m. & 12 noon"),
    ]
    (result,) = notices(rows)
    assert result["clock_candidates"] == ["08:30", "12:00"]
    assert result["boxes"] == [rows[0].box, rows[2].box]


def test_wrapped_christmas_concert_gets_later_time_and_venue():
    rows = [
        Line(20, 10, 145, 21, "Youth choir Christmas"),
        Line(20, 23, 150, 34, "Concert on December 18th at"),
        Line(20, 36, 152, 47, "8pm, Town Hall - with guest soloists"),
    ]
    (result,) = notices(rows)
    assert result["kind"] == "event"
    assert result["clock_candidates"] == ["20:00"]
    assert "Town Hall" in result["printed_lines"][2]


def test_a_separate_notice_cannot_donate_a_time():
    rows = [
        Line(20, 10, 150, 21, "Christmas Eve Vigil Mass"),
        Line(20, 24, 143, 35, "Christmas Day Mass: 10am"),
    ]
    (result,) = notices(rows)
    assert result["clock_candidates"] == ["10:00"]
    assert result["printed_lines"] == [rows[1].text]


def test_explicit_clock_overrides_midnight_title_not_heading():
    rows = [
        Line(20, 10, 150, 21, "Christmas Eve"),
        Line(20, 24, 145, 35, "Christmas Midnight Mass at"),
        Line(20, 38, 73, 49, "11pm"),
    ]
    (result,) = notices(rows)
    assert result["clock_candidates"] == ["23:00"]
