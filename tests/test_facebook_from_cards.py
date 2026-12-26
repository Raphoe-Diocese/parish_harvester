"""Frank, 26/12/2026: a parish said to have Facebook gets its button. The link is taken from the diocese card the search already reads."""
import json

from harvester import parish_links
from scripts.find_parish_websites import facebook_links, pick_card_facebook

CARD = "https://cashel-emly.ie/parish/ballingarry/"
PAGE = ('<a href="https://www.facebook.com/cashelemlydiocese">ours</a><a href="https://www.facebook.com/sharer/sharer.php?u=x">share</a>'
        '<a href="https://www.facebook.com/BallingarryParish/">Parish Facebook</a>')


def test_only_the_parish_page_is_taken():
    links = facebook_links(PAGE, CARD)
    assert links == ["https://www.facebook.com/BallingarryParish/"]
    assert pick_card_facebook(links, "Ballingarry", set()) == links[0]


def test_a_page_that_does_not_name_the_parish_is_never_taken():
    assert pick_card_facebook(["https://www.facebook.com/CashelAndEmly"], "Ballingarry", set()) == ""
    page = "https://www.facebook.com/BallingarryParish"
    assert pick_card_facebook([page], "Ballingarry", {page.lower()}) == ""


def test_a_neighbour_is_never_taken():
    one, south = "https://www.facebook.com/ClonmelParish", "https://www.facebook.com/ClonmelSouthParish"
    assert pick_card_facebook([one, south], "Clonmel South", set(), shared=True) == south
    assert pick_card_facebook([one], "Clonmel South", set(), shared=True) == ""
    assert pick_card_facebook([one, south], "Clonmel", set(), shared=True) == ""


def test_the_button_appears(tmp_path):
    (tmp_path / "parishes").mkdir()
    (tmp_path / "parishes/found_facebook.json").write_text(json.dumps({"parishes": {"ballingarry": {"facebook": "https://www.facebook.com/BallingarryParish/"}}}))
    parish_links._facebooks.cache_clear() if hasattr(parish_links._facebooks, "cache_clear") else None
    assert ("facebook", "https://www.facebook.com/BallingarryParish/") in parish_links.links("cashel_and_emly", "ballingarry", root=tmp_path)
