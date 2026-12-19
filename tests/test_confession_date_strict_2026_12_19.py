"""Strict printed-date checks for reviewed confession notices (19/12/2026)."""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from christmas_publisher_schedules import CONFIG, printed_date_ok  # noqa: E402

EVE = date(2026, 12, 24)  # Thursday
WED = date(2026, 12, 23)
MON = date(2026, 12, 21)


def ok(excerpt, occurs, **kw):
    return printed_date_ok(excerpt, occurs, 2026, **kw)


# 1. Christmas Eve must not sit beside a conflicting weekday / day number
def test_eve_pass():
    assert ok("Confessions on Christmas Eve from 10am to 11am.", EVE)

def test_eve_fail_conflicting_weekday():
    assert not ok("Confessions on Christmas Eve, or Friday at 10am.", EVE)

def test_eve_fail_conflicting_day_number():
    assert not ok("Christmas Eve confessions; also 22nd December at 7pm.", EVE)
    assert not ok("Christmas Eve confessions; also Dec 22 at 7pm.", EVE)


# 2. weekday + ordinal without a month needs Dec right beside it
def test_no_month_pass():
    assert ok("Confessions Wed 23rd, December, at 7pm.", WED)
    assert ok("December: Wed 23rd at 7pm.", WED)

def test_no_month_fail_dec_elsewhere():
    assert not ok("Wed 23rd at 7pm. Parish draw in December.", WED)


# 3. date_context quote must be on the page and page must be an integer equal to the notice page
CTX_TEXT = "Christmas Confessions in December 2026 are listed below."
def test_context_pass():
    assert ok("Wed 23rd at 7pm.", WED, date_context={"quote": "Confessions in December", "page": 2},
              page=2, page_text=CTX_TEXT.replace("2026", ""))

def test_context_fail_not_substring_or_page():
    ctx = {"quote": "Confessions in December", "page": 2}
    assert not ok("Wed 23rd at 7pm.", WED, date_context=ctx, page=2, page_text="Nothing here.")
    assert not ok("Wed 23rd at 7pm.", WED, date_context=ctx, page=2)
    assert not ok("Wed 23rd at 7pm.", WED, date_context=ctx, page=3, page_text="Confessions in December")
    assert not ok("Wed 23rd at 7pm.", WED, date_context={"quote": "Confessions in December", "page": "2"},
                  page=2, page_text="Confessions in December")


# 4. weekday forms anchored; wrong year rejected
def test_anchor_pass():
    assert ok("Tues 22 Dec at 7pm", date(2026, 12, 22))
    assert ok("Thurs 24 December 2026 at 7pm", EVE)

def test_anchor_fail_prefix_words_and_year():
    assert not ok("Mondayish 21 Dec at 7pm", MON)
    assert not ok("Montage 21 Dec at 7pm", MON)
    assert not ok("Mon 21 Dec 2025 at 7pm", MON)


# 5. "Thurs 24th (Christmas Eve)"
def test_weekday_day_eve_pass():
    assert ok("Thurs 24th (Christmas Eve) 10am to 11am", EVE)

def test_weekday_day_eve_fail_disagree():
    assert not ok("Fri 24th (Christmas Eve) 10am to 11am", EVE)
    assert not ok("Thurs 23rd (Christmas Eve) 10am to 11am", EVE)
    assert not ok("Thurs 24th (Christmas Eve) 10am", date(2026, 12, 23))


# existing reviewed entries are untouched
def test_existing_entries_still_accepted():
    for item in json.loads(CONFIG.read_text(encoding="utf-8")):
        for n in item.get("confessions", []):
            frag = n["url"].rsplit("#page=", 1)[1]
            assert printed_date_ok(n["excerpt"], date.fromisoformat(n["date"]), 2026,
                                   n.get("date_context"), int(frag), n.get("page_text")), n["text"]
