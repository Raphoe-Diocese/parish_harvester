"""Each West Cork parish shows its own weekly sheet. Until 23/12/2026 all five showed the family leaflet (FOP-), which has no
Mass times, so three of them had no Christmas Masses although their own sheet printed them."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

RECIPES = Path(__file__).resolve().parent.parent / "parishes" / "recipes" / "cork_and_ross"


@pytest.mark.parametrize("key, start", [("aughadown", "Augh-"), ("castlehavenmyross", "Cast-"), ("kilmacabea", "Kilm-"),
                                        ("raththeislands", "Rath-"), ("skibbereen", "Skib-")])
def test_each_parish_takes_its_own_sheet_from_the_list(key, start):
    recipe = json.loads((RECIPES / f"{key}.json").read_text(encoding="utf-8"))
    assert (recipe["parish_key"], recipe["diocese"], recipe["site_type"]) == (key, "cork_and_ross", "http_scrape_newest_pdf")
    assert recipe["start_url"] == "https://westcorkparishes.ie/newsletters"
    assert recipe["href_patterns"] == [start]
    assert not recipe["steps"][0].get("use_captured_url")
