"""08/12/2026 identity review (north): documents that are not the parish's newsletter are held back."""
import pytest

from scripts.withhold_misfiled_kerry import apply

CASES = [
    ("clogher", "dromore", "Dromore Parish invite you to celebrate with us the Diamond Jubilee of the "
     "Ordination to the Priesthood of Fr Denis Dolan"),
    ("kilmore", "laraghkilmore", "Laragh Parish Lenten Programme Ash Wednesday Stations of the Cross"),
    ("ardagh", "kilenummerykillery", "Killenummery & Killery Parish Novena in Remembrance & Hope 31st October"),
    ("down_and_connor", "st-colmcilles", "Holy Week at St Colmcille's Ballyhackamore 2026 Palm Sunday"),
    ("raphoe", "drive-1jmslbrliw", "Raphoe https://parishofraphoe.ie/bulletin/raphoe/test-parishGive/Donate2026"),
    ("derry", "staroftheseacatholic", "404. That's an error. The requested URL was not found on this server."),
]


def _write(root, diocese, key, text):
    p = root / "parishes" / diocese / f"{key}-ocr.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("<p>" + text + "</p>")
    return p


@pytest.mark.parametrize("diocese,key,text", CASES)
def test_not_a_newsletter_is_held(tmp_path, diocese, key, text):
    page = _write(tmp_path, diocese, key, text)
    status = {"parishes": {key: {"outcome": "ok"}}}
    assert key in apply(tmp_path, status)
    assert not page.exists()
    assert status["parishes"][key]["outcome"] == "failed"


@pytest.mark.parametrize("diocese,key,text", CASES)
def test_a_real_newsletter_is_not_held(tmp_path, diocese, key, text):
    page = _write(tmp_path, diocese, key, "Parish Bulletin Second Sunday of Advent 6th December 2026 Mass intentions")
    status = {"parishes": {key: {"outcome": "ok"}}}
    assert key not in apply(tmp_path, status)
    assert page.is_file()


def test_magheralin_section_with_lurgan_tail_is_stripped(tmp_path):
    p = tmp_path / "bulletins" / "dromore-2026-12-06-ocr.html"
    p.parent.mkdir(parents=True)
    wrong = ("TUESDAY 8TH DECEMBER FEAST OF THE IMMACULATE CONCEPTION St Paul's: Tuesday 8th December at 10.00am "
             "St Peter's: Tuesday 8th December at 8.00am and 7.00pm")
    p.write_text('<div><header class="ocr-parish-masthead" data-parish-name="Magheralin"></header><p>' + wrong
                 + '</p><header class="ocr-parish-masthead" data-parish-name="Other"></header><p>keep</p></div>')
    apply(tmp_path, {"parishes": {}})
    out = p.read_text()
    assert "Lurgan" not in out and "St Paul" not in out and "keep" in out


def test_ashbourne_liturgical_file_names_are_dated():
    from datetime import date
    from harvester.bulletin_freshness import extract_bulletin_date
    base = "https://ashbourneparish.ie/wp-content/uploads/2025/08/"
    assert extract_bulletin_date(base + "2nd-sunday-advent-b-2026.pdf") == date(2026, 12, 6)
    assert extract_bulletin_date(base + "1st-sunday-advent-b-2026.pdf") == date(2026, 11, 29)


def test_ashbourne_scrape_date_uses_year_in_file_name():
    from datetime import date
    from harvester.replay import _http_scrape_item_date
    url = "https://ashbourneparish.ie/wp-content/uploads/2025/08/2nd-sunday-advent-b-2026.pdf"
    assert _http_scrape_item_date(url, date(2026, 12, 6)) == date(2026, 12, 6)


def test_raphoes_real_newsletter_is_not_held_for_the_address_stamped_on_it(tmp_path):
    """Our own page header prints the newsletter's address, which has "test-parish" in it (27/12/2026)."""
    page = _write(tmp_path, "raphoe", "drive-1jmslbrliw", "Raphoe https://parishofraphoe.ie/bulletin/raphoe/test-parish "
                  "WEBSITE parishofraphoe.ie Sunday 27 December 2026 RAPHOE PARISH NEWSLETTER Monday 28 Raphoe: 11am: Mass")
    status = {"parishes": {"drive-1jmslbrliw": {"outcome": "ok"}}}
    assert "drive-1jmslbrliw" not in apply(tmp_path, status)
    assert page.is_file() and status["parishes"]["drive-1jmslbrliw"]["outcome"] == "ok"
