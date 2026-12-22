"""20/12/2026: Passage West and Tracton Abbey printed the listing web page and failed."""

import json
from pathlib import Path

from harvester.shared_bulletins import is_declared_shared

DIR = Path(__file__).resolve().parent.parent / "parishes" / "recipes" / "cork_and_ross"


def _recipe(key):
    return json.loads((DIR / f"{key}.json").read_text(encoding="utf-8"))


def test_siblings_use_the_family_listing_and_are_declared_shared():
    family = _recipe("carrigaline")
    for key in ("passagewest", "tractonabbey"):
        recipe = _recipe(key)
        for field in ("start_url", "site_type", "href_patterns"):
            assert recipe[field] == family[field]
        for other in ("carrigaline", "monkstown-cork", "crosshaven"):
            assert is_declared_shared(key, other)
