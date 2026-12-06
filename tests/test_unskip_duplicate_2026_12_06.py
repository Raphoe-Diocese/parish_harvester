"""A duplicate_of recipe must never be switched back on by a proved scan (06/12/2026 Cloghan-Banagher)."""
import json

from harvester import recipe_brain


def test_unskip_leaves_duplicate_copies_off(tmp_path):
    path = tmp_path / "copy.json"
    data = {"parish_key": "copy", "skip": True, "duplicate_of": "real", "steps": []}
    path.write_text(json.dumps(data), encoding="utf-8")
    recipe = dict(data, _path=str(path))
    recipe_brain._unskip_recipe(recipe, site_type="http_scrape_newest_pdf", start_url="https://x.ie/", note="t")
    assert json.loads(path.read_text(encoding="utf-8"))["skip"] is True


def test_achonry_cloghan_copy_is_off():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    d = json.loads((root / "parishes/recipes/achonry/cloghanbanagherparish.json").read_text(encoding="utf-8"))
    assert d["skip"] is True and d["duplicate_of"] == "cloghanbanagher"
