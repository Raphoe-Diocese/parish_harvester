import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

from harvester import fetcher


def test_scoped_recipe_never_searches_unrelated_churchtv_media(tmp_path):
    entry = fetcher.ParishEntry(key="dromahair", display_name="Dromahair", pattern="A",
                              content_type="pdf", example_url="https://www.churchtv.ie/dromahair/")
    with patch.object(fetcher._site_discovery, "found_website_for", side_effect=AssertionError):
        assert asyncio.run(fetcher._site_discovery_result(
            entry, {"parish_scoped_only": True}, date(2026, 12, 6), tmp_path / "none.pdf", None, {}
        )) is None


def test_stale_scoped_recipe_does_not_accept_an_unrelated_rescue(tmp_path):
    url = "https://www.churchtv.ie/dromahair/"
    entry = fetcher.ParishEntry(key="dromahair", display_name="Dromahair", pattern="A",
                              content_type="pdf", example_url=url)
    old = fetcher.FetchResult(key=entry.key, display_name=entry.display_name, status="ok", url=url)
    verdict = SimpleNamespace(status="stale", extracted_date=date(2026, 11, 29), reason="date_behind_of_target")
    with patch.object(fetcher, "freshness_after_unknown_url", return_value=verdict), \
         patch.object(fetcher, "_stale_rescue_from_discovery", side_effect=AssertionError):
        found = asyncio.run(fetcher._recover_stale_bulletin(
            old, entry, date(2026, 12, 6), tmp_path / "none.pdf", None, {"parish_scoped_only": True}, {}
        ))
    assert found.status != "ok" and found.url == url
