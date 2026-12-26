"""A parish's page on a camera company's site is kept whole, never cut back to the company's front page."""
from scripts.find_parish_websites import pick_card_site


def test_camera_page_is_not_cut_to_the_company():
    deep = "https://www.mcnmedia.tv/camera/st-james-glenbeigh"
    assert pick_card_site([(deep, "Website")], "Glenbeigh", set()) == deep


def test_ordinary_site_is_still_kept_by_its_front_page():
    assert pick_card_site([("https://glenbeighparish.ie/mass/times", "Website")], "Glenbeigh", set()) == "https://glenbeighparish.ie/"
