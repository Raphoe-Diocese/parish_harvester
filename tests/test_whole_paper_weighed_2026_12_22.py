"""The whole paper is weighed, so a two-column masthead no longer loses this week's issue (22/12/2026)."""
from datetime import date

import pytest

from harvester.bulletin_freshness import weighed_as_this_week
from harvester.utils import extract_date_from_string

SUNDAY = date(2026, 12, 20)
PAD = ("\nParish Newsletter\nParish office Tel: 074 9131135\nRecently deceased and anniversaries\nConfessions\n"
       + "Parish notices for all the parishioners of the parish. " * 8)


def ok(text, target=SUNDAY, url=None):
    return weighed_as_this_week([text + PAD], target, url)[0]


@pytest.mark.parametrize("text", [
    # St John's Cathedral Limerick, Clones, Enniskeane, Ballymacward, Taughmaconnell, Cherry Orchard.
    "Newsletter Sunday 20th Dec 2026 Priests of the Parish Mass Intentions\nSaturday 19th 6pm Vigil",
    "Christmas Vigil & Christmas Day: 20th December 2026 Fourth Sunday\nFourth Sunday of Advent\nSaturday 26th December",
    "20th December 2026 is part of the priest's income\nNo newsletter on weekend December 13th: \u20ac2,065\nSunday 27th December",
    "SATURDAY 19th. VIGIL MASS @ 7pm. FOURTH SUNDAY OF ADVENT.\nNEW YEAR (2027) STARTING ON SUNDAY 3rd. JANUARY",
    "Fourth Sunday of Advent Castlesampson NS: Thanks\nSun 20th 11am Joe & Stephen\nappeals during 2026",
    "20th December 2026, Fourth Sunday of Advent\nSunday 13th Dec 2026 for the SVP",
])
def test_this_weeks_real_papers(text):
    assert ok(text)


@pytest.mark.parametrize("text", [
    "13th December 2026\nThird Sunday of Advent\nCarol Service Sunday 20th December 2026\nMonday 21st December",
    "Fourth Sunday of Advent\nSunday 21st December\nThursday 25th December\nHappy New Year 2026",  # 2025 paper
    "Fourth Sunday of Advent\nSunday 24th December\nMonday 25th December 2023",
    "This Weekends Masses 14th to 20th of Dec 2026\nOn the 19th of December we will be cleaning",  # Kilmore West, 13/12
    "Join us on the Third Sunday of Advent and the Fourth Sunday of Advent 2026",
    "20th December 2025\nFourth Sunday of Advent 2026\nSunday 20th December",
    "Parish news 2026 with no date at all",
    # Four real papers of 13/12/2026, found by the reviewer: Magheracloone, Kilsherdany, Castletowngeoghegan, Kilcloon.
    "Sunday 13th Michael and Brigid Murray\nSunday 20th Sean McConnon\nPenance Service on Sunday 20th December 2026 at 5.00pm",
    "Third Sunday of Advent 13 Dec 2026\nConfessions Sunday 20 Dec\nFourth Sunday of Advent: 20 December 2026 (theme: Love)",
    "Sunday 13 December 2026\n13 December 2026 Third Sunday of Advent\n20 December 2026 Fourth Sunday of Advent\nSaturday 19 December",
    "13th December2026 \u2013 3rd Sunday of Advent Year B\n20th December 2026 \u2013 4th Sunday of Advent Year B\nSat, 19th Dec 4.30pm",
    "Nuachtlitir 13 M\u00ed na Nollag 2026\nSunday 20th December 2026",
    "12/13/2026\nCarols Sunday 20th December 2026",
    "Mon 14th 10am\nWed 16th 7pm\nSunday 20th December 2026 carols",
])
def test_other_weeks_and_years(text):
    assert not ok(text)


def test_todays_paper_is_not_next_weeks():
    text = "20th December 2026 Fourth Sunday of Advent\nSunday 27th December 2026 Feast of the Holy Family\nSaturday 26th December"
    assert ok(text) and not ok(text, date(2026, 12, 27))


def test_file_name():
    dated = "https://claraparish.com/wp/2026/12/19/parish-newsletter-20th-december-2026/"
    text = "Saturday 19th December @7.00pm\nSunday 20th December @10.00am\nTuesday 22nd December"
    assert ok(text, url=dated) and not ok(text)
    good = "Newsletter Sunday 20th Dec 2026\nSunday 20th 11am"
    assert not ok(good, url="https://x.ie/Newsletter-13-December-2026.pdf")
    assert ok(good, url="https://rathdrumparish.ie/Newsletter-Sunday-20-December-2027-page-1.jpg")


def test_year_first_file_name_settled_by_folder():
    base = "https://stjohns.ie/wp-content/uploads/2026/12/newsletter-"
    assert extract_date_from_string(base + "261220.pdf") == SUNDAY
    assert extract_date_from_string(base + "131226.pdf") == date(2026, 12, 13)
    assert extract_date_from_string("https://x.ie/wp-content/uploads/2020/12/news-261220.pdf") == date(2020, 12, 26)


def test_a_leaflet_or_poster_is_not_a_newsletter():
    leaflet = "Fourth Sunday of Advent\nSunday 20 December 2026\n" + "A reading from the prophet. The word of the Lord. " * 12
    assert not weighed_as_this_week([leaflet], SUNDAY)[0]


@pytest.mark.parametrize("target, good, old", [
    (date(2027, 2, 14), "14th February 2027 First Sunday of Lent\nSunday 14th 11am\nWednesday 17th February",
     "7th February 2027 6th Sunday in Ordinary Time\n1st Sunday of Lent 14th February 2027: Mary"),
    (date(2027, 7, 11), "15th Sunday in Ordinary Time 11th July 2027\nTuesday 13th July 10am",
     "4th July 2027 14th Sunday in Ordinary Time\nNext: Sunday 11th July 2027"),
])
def test_ordinary_weeks(target, good, old):
    assert ok(good, target) and not ok(old, target)


@pytest.mark.parametrize("top", [
    "13th December 2026          Readers: Mary Kelly\nGaudete Sunday",
    "13th December 2026   The crib was blessed",
    "Weekly offertory envelopes available\n13th December 2026\nGaudete Sunday\nMasses Tuesday 10am",
    "Third Sunday of Advent     Next Sunday: Fr Smith\nMasses: Tuesday 10am",
    "Third Sunday\nof Advent",
])
def test_last_weeks_masthead_is_never_excused(top):
    assert not ok(top + "\nConfessions Sunday 20th December 2026\nVigil Thursday 24th December")


def test_two_sunday_papers():
    dunboyne = "Sunday 9 am Kathleen Reilly\nSaturday 19th December 2026 \u2013 Sunday 27th December 2026\nFriday 8th January 2027"
    assert ok(dunboyne)
    from harvester.bulletin_freshness import check_bulletin_freshness

    name = "https://x.ie/2026/12/Parish-Newsletter-Sunday-20th-and-27th-December-2026.pdf"
    assert check_bulletin_freshness(name, SUNDAY).status == "fresh"


def test_a_christmas_timetable_alone_is_not_enough():
    text = "Sunday 20th 4pm\nMonday 21st December 7.30pm\nTuesday 22nd December\nThursday 24th December\nFriday 25th December\nSunday 3rd January 2027"
    assert not ok(text)
    assert weighed_as_this_week([text + PAD], SUNDAY, schedule_is_enough=True)[0]


def test_a_full_title_outweighs_last_weeks_lotto_and_rota():
    week = "\nMonday 21st December 7pm\nWednesday 23rd December\nThursday 24th December\nFriday 25th December\n"
    news = "\n".join(f"Parish notice number {n} about the hall" for n in range(12))
    # Downpatrick, Cherry Orchard and Clontuskert, 20/12/2026.
    assert ok(news + week + "20 December 2026\nFourth Sunday of Advent\nCollection\n13 December 2026\nthank you")
    assert not ok(news + week + "13 December 2026\nThird Sunday of Advent\n20 December 2026")
    # Without a title, or without the coming week, last weekend's date still refuses it.
    assert not ok(news + week + "Notes\n13 December 2026\nthank you")
    assert not ok(news + "20 December 2026\nFourth Sunday of Advent\nNotes\n13 December 2026\nthank you")
    # Told about, not titled.
    assert not ok(news + week + "Carols next Sunday 20 December 2026 Fourth Sunday of Advent\n13 December 2026\nthank you")


def test_a_paper_dated_by_the_thursday_it_came_out():
    body = "\nANNIVERSARIES: 19th December Saturday 6.30pm\nANNIVERSARIES: 20th December Sunday 10.30am\n"
    assert ok("Caherconlish Parish\n17th December 2026" + body)
    assert not ok("Caherconlish Parish\n10th December 2026" + body.replace("19th", "12th").replace("20th", "13th"))


def test_two_dates_in_one_title():
    assert ok("CLONDALKIN PARISH\nParish Newsletter 20th & 27th December 2026\nMonday 21st December 7.30pm")


def test_rathdrums_wrong_year_is_still_this_weeks_picture():
    from harvester.replay import _extract_scored_upload_images

    base = "https://rathdrumparish.ie/wp-content/uploads/"
    html = f'<img src="{base}Newsletter-Sunday-20-December-2027-page-1.jpg"><img src="{base}Newsletter-Sunday-13-December-2026-Page-1.jpg">'
    found = _extract_scored_upload_images(html, base, href_patterns=["newsletter"], target_date=SUNDAY)
    assert max(found)[0] == SUNDAY and "2027" in max(found)[1]


# The independent review of 22/12/2026 got last week's papers past the check these ways.
LAST_WEEK = "\n".join(f"Parish notice number {n} about the hall" for n in range(14))
CHRISTMAS = "\nThursday 24th December Mass 7pm\nFriday 25th December Mass 11am\nSaturday 26th December Mass 10am"


@pytest.mark.parametrize("notice", [
    "Fourth Sunday of Advent 20th December 2026",
    "Carol Service: Sunday 20th December 2026",
    "Readers next weekend:\nFourth Sunday of Advent\n20th December 2026",
])
def test_a_masthead_for_last_week_is_never_excused(notice):
    assert not ok("St Mary's Parish Newsletter\n13th December 2026 Third Sunday of Advent\n" + LAST_WEEK + CHRISTMAS + "\n" + notice)
    assert not ok("St Mary's Parish Newsletter\n13th December 2026\n" + LAST_WEEK + CHRISTMAS + "\n" + notice)


@pytest.mark.parametrize("notice", [
    "No newsletter on 20th & 27th December 2026",
    "Parish Office closed: Saturday 19th December 2026 - Sunday 3rd January 2027",
    "Carol Service: Sunday 20th December 2026",
    "Christmas Fair: Sunday 20th December 2026",
    "Santa visits the hall on Sunday 20th December 2026",
])
def test_a_notice_is_not_a_title_when_the_masthead_is_a_picture(notice):
    assert not ok(LAST_WEEK + CHRISTMAS + "\n" + notice)


@pytest.mark.parametrize("path,fresh", [
    ("2026/12/Sunday-20th-and-27th-December-2026.pdf", True),
    ("2025/12/Sunday-20th-and-27th-December.pdf", False),
    ("2020/12/13th-20th-December.pdf", False),
])
def test_a_range_in_the_file_name_needs_this_year(path, fresh):
    from harvester.bulletin_freshness import check_bulletin_freshness

    assert (check_bulletin_freshness("https://x.ie/wp-content/uploads/" + path, SUNDAY).status == "fresh") is fresh


def test_sunday_20_december_2027_can_only_be_a_slip():
    from harvester.bulletin_freshness import check_bulletin_freshness, file_name_dated_elsewhere

    slip = "https://x.ie/wp-content/uploads/Newsletter-Sunday-20-December-2027-page-1.jpg"
    assert check_bulletin_freshness(slip, SUNDAY).status == "fresh" and not file_name_dated_elsewhere(slip, SUNDAY)
    assert check_bulletin_freshness(slip.replace("Sunday-", ""), SUNDAY).status != "fresh"


def test_youghal_takes_this_weeks_paper_when_the_monthly_is_up_too():
    from harvester.publisher_scoped_bulletin import candidate_url

    base = "https://www.youghalcatholicparish.com/_files/ugd/2e9a08_"
    links = [(base + "4" * 32 + ".pdf", "December 2026 Parish Newsletter"), (base + "5" * 32 + ".pdf", "This week's Parish Newsletter")]
    assert candidate_url("youghal", links, SUNDAY) == links[1][0]


def test_volume_numbers_and_code_apostrophes():
    from harvester.publisher_scoped_bulletin import candidate_url
    from harvester.utils import extract_date_from_string

    assert extract_date_from_string("Vol-14-7-20-December-2026.pdf") == SUNDAY
    assert extract_date_from_string("Vol-14-6-13-December-2026.pdf") == date(2026, 12, 13)
    link = "https://www.youghalcatholicparish.com/_files/ugd/2e9a08_" + "5" * 32 + ".pdf"
    assert candidate_url("youghal", [(link, "Download This week&#x27;s Parish Newsletter")], SUNDAY) == link
