"""What's on: every item is a whole sentence from the newsletter, or it is not shown (12/12/2026)."""
import re
from datetime import date
from urllib.parse import parse_qs, urlsplit

from scripts import enrich_site as es

TODAY = date(2026, 12, 12)
JOINING = {"to", "the", "for", "our", "and", "of", "with", "by", "in", "at", "on", "from", "more", "details"}


def _page(*paras):
    return "".join(f"<p>{p}</p>" for p in paras)


def _shown(*paras):
    page = _page(*paras)
    dropped: list = []
    got = es.complete_event_items(es.event_items(page, TODAY, 2026), page, dropped)
    return got, dropped


def _is_whole(text):
    last = re.findall(r"[A-Za-z']+", text)[-1].lower()
    return text[0].isupper() and (text[-1] in ".!?)\"'" or last not in JOINING)


def test_start_and_end_are_rejoined_across_ocr_lines():
    got, _ = _shown(
        "The group that supports bereaved parents will",
        "hold its monthly Parent Support Evening on",
        "Tuesday, 15th December at 7.30pm in the Royal",
        "Hotel, Castlebar. No registration needed.",
    )
    assert [t for _, t, _ in got] == [
        "The group that supports bereaved parents will hold its monthly Parent Support Evening on "
        "Tuesday, 15th December at 7.30pm in the Royal Hotel, Castlebar."]
    assert got[0][2] == "The group that supports bereaved parents will"  # link text: where the notice starts


def test_missing_venue_is_restored():
    got, _ = _shown("Notices.", "College Carol Service on Tuesday 15th December at 7.30pm in", "St Mary's Chapel, Maghera. All welcome.")
    assert got[0][1] == "College Carol Service on Tuesday 15th December at 7.30pm in St Mary's Chapel, Maghera."


def test_saint_abbreviation_does_not_end_a_line():
    got, _ = _shown("Carol Service on Tues. 15th December at 7.30pm in St", "Mary's Chapel, Maghera. We warmly welcome all.")
    assert got[0][1].endswith("in St Mary's Chapel, Maghera.")


def test_mid_sentence_start_is_not_shown_when_start_is_missing():
    got, dropped = _shown("hold its monthly Quiz Night on Tuesday, 15th December at 7.30pm in the hall.")
    assert got == [] and dropped and "starts or stops mid-sentence" in dropped[0][2]


def test_unfinished_last_line_is_not_shown():
    got, dropped = _shown("Christmas Party on Saturday 19th December in the")
    assert got == [] and dropped


def test_cancelled_postponed_booked_out_are_dropped():
    for notice in (
        "The Christmas Bingo on Sunday 13th December is cancelled.",
        "The Cake Sale on Saturday 12th December has been postponed until January.",
        "Senior Citizen's Christmas Party on Sunday 13th December is now fully booked.",
        "Carol Concert on Sunday 13th December is sold out.",
        "The Christmas Fair on Sunday 13th December is no longer going ahead.",
    ):
        got, _ = _shown(notice)
        assert got == [], notice
        # and even when the extractor hands such a notice over, it is left out with a reason
        page = _page(notice)
        dropped: list = []
        assert es.complete_event_items([(date(2026, 12, 13), notice)], page, dropped) == []
        assert dropped and "cancelled" in dropped[0][2]


def test_over_300_characters_is_dropped_never_cut():
    long = "Christmas Concert on Sunday 13th December at 7pm " + "with guest singers and the choir " * 12 + "in the church."
    got, dropped = _shown(long)
    assert got == [] and "longer than 300" in dropped[0][2]


def test_complete_short_notices_are_unchanged_and_deduplicated():
    got, _ = _shown("Christmas Bingo on Sunday 13th December at 8pm.", "Christmas Bingo on Sunday 13th December at 8pm.")
    assert [t for _, t, _ in got] == ["Christmas Bingo on Sunday 13th December at 8pm."]


def test_everything_shown_is_a_whole_sentence_under_300():
    got, _ = _shown(
        "Table Quiz in the Shamrock Bar on Sat 12 Dec at 9pm to raise",
        "funds for the school. Santa visits the parish centre on Sunday 13/12 from 2pm.",
        "Christmas Craft Fair: Saturday 12th December, 2pm-5pm in the school hall.",
    )
    assert got
    for _, text, _ in got:
        assert _is_whole(text) and len(text) <= 300


def test_source_link_starts_at_the_full_sentence(tmp_path):
    site = tmp_path / "docs"
    folder = site / "parishes" / "raphoe"
    folder.mkdir(parents=True)
    ocr = _page("Notices", "The group that supports bereaved parents will",
                "hold its monthly Parent Support Evening on", "Tuesday, 15th December at 7.30pm in the Royal",
                "Hotel, Castlebar. No registration needed.")
    (folder / "sample-ocr.html").write_text(ocr)
    (folder / "sample.html").write_text("<html><body></body></html>")
    status = {"parishes": {"sample": {"outcome": "ok", "display_name": "Sample", "diocese": "Raphoe Diocese",
                                      "bulletin_date_uk": "06/12/2026"}}}
    events = es.event_entries(site, status, TODAY)["by_slug"]["raphoe"]["events"]
    assert len(events) == 1
    assert events[0]["text"].startswith("The group that supports bereaved parents will hold")
    assert events[0]["text"].endswith("Castlebar.")
    url = events[0]["parishes"][0]["url"]
    parts = urlsplit(url)
    assert parts.fragment.startswith("pp-source-")
    assert parse_qs(parts.query)["find"][0].startswith("The group that supports")
