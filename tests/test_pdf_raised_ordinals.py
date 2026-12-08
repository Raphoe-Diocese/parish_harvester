import pytest

from ocr.text_extract import _page_lines_with_headings


def _write_raised(page, label, y, suffix, tail="", bump=5.25, size=7.2):
    import pymupdf

    page.insert_text((40, y), label, fontsize=12)
    edge = 40 + pymupdf.get_text_length(label, fontname="helv", fontsize=12)
    # Write the trailing time before the superscript, as Word does.
    if tail:
        page.insert_text((edge + 10, y), tail, fontsize=12)
    page.insert_text((edge, y - bump), suffix, fontsize=size)


def test_raised_date_suffixes_rejoin_own_printed_line():
    pymupdf = pytest.importorskip("pymupdf")
    with pymupdf.open() as doc:
        page = doc.new_page()
        _write_raised(page, "Presbyterian: Thursday 17", 80, "th", "@ 7pm")
        _write_raised(page, "Holy Trinity: Sunday 20", 104, "th", "@ 6.30pm")
        _write_raised(page, "Tuesday 22", 128, "nd")
        lines = _page_lines_with_headings(page)
    assert "Presbyterian: Thursday 17th" in "\n".join(lines)
    assert "Holy Trinity: Sunday 20th" in "\n".join(lines)
    assert "Tuesday 22nd" in "\n".join(lines)
    assert not {"th", "nd"}.intersection(lines)


def test_only_a_real_matching_superscript_is_moved():
    from ocr.text_extract import _reattach_raised_ordinals

    def line(text, x, y, size):
        chars = [
            {"c": c, "origin": (x + 5 * i, y), "bbox": (0, 0, x + 5 * (i + 1), 0)}
            for i, c in enumerate(text)
        ]
        return {"dir": (1.0, 0.0), "spans": [{"chars": chars, "size": size}]}

    eleven = line("Date 11", 40, 80, 12)
    wrong = line("st", 75, 75, 7.2)
    twenty = line("Date 20", 40, 104, 12)
    unraised = line("th", 75, 104, 12)
    saint = line("7pm St Brigid's", 40, 135, 12)
    sample = [eleven, wrong, twenty, unraised, saint]
    _reattach_raised_ordinals({"blocks": [{"lines": sample}]})
    assert [item["spans"][0]["text"] for item in sample] == [
        "Date 11", "st", "Date 20", "th", "7pm St Brigid's"
    ]


def test_reader_keeps_preexisting_schedule_line_breaks():
    from ocr.convert_bulletin import build_html_content
    from ocr.generate_bulletin_pages import tighten_ocr_paragraphs

    rows = ["Ballycastle Presbyterian: Thursday 17th 7pm",
            "Holy Trinity Church of Ireland: Sunday 20th 6.30pm"]
    result = tighten_ocr_paragraphs(build_html_content([rows]))
    assert rows[0] + "<br>\n" + rows[1] in result
