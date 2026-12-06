"""Dungannon 06/12/2026: link-text dates must compete with slug dates."""
from datetime import date

from harvester.replay import _newest_dated_post_url_from_listing


def test_newest_link_text_beats_old_dated_slug():
    base = "https://parishofdungannon.com/news.html?bc=News"
    html = (
        '<a href="/parish-bulletin----december-.html?a_id=905">Parish Bulletin ^ &amp; 13 December 2026</a>'
        '<a href="/parish-bulletin----november-.html?a_id=904">Parish Bulletin 22 &amp; 29 November 2026</a>'
        '<a href="/parish-bulletin--june---pentecost-sunday.html?a_id=860">Parish Bulletin June - Pentecost Sunday</a>'
    )
    got = _newest_dated_post_url_from_listing(html, base, ["parish-bulletin"], date(2026, 12, 6))
    assert got and "a_id=905" in got, got


def test_title_link_after_empty_picture_link_is_used():
    base = "https://parishofdungannon.com/news.html?bc=News"
    html = (
        '<a href="/parish-bulletin----december-.html?a_id=905"><img src="x.jpg"></a>'
        '<a href="/parish-bulletin----december-.html?a_id=905">Parish Bulletin ^ &amp; 13 December 2026</a>'
        '<a href="/parish-bulletin----december-.html?a_id=905">Read more</a>'
        '<a href="/parish-bulletin--june---pentecost-sunday.html?a_id=860"><img src="y.jpg"></a>'
        '<a href="/parish-bulletin--june---pentecost-sunday.html?a_id=860">Parish Bulletin June - Pentecost Sunday</a>'
    )
    got = _newest_dated_post_url_from_listing(html, base, ["parish-bulletin"], date(2026, 12, 6))
    assert got and "a_id=905" in got, got
