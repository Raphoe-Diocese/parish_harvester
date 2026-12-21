"""Ferbane and Howth hit 'Total timeout exceeded' in the 20/12/2026 harvest.

Their predicted-URL lists were long and led with wrong guesses (Ferbane: stale
20261108 prefix; Howth: next Sunday first), so the 12s-per-miss probes ate the
whole parish budget. These tests load the real recipes.
"""
from __future__ import annotations

import json
import unittest
from datetime import date
from pathlib import Path

from harvester.config import MAX_TOTAL_TIMEOUT_S
from harvester.fetcher import _apply_recipe_timeouts, _get_host_profile
from harvester.replay import _recipe_example_document_url, _recipe_week_span
from harvester.utils import (
    predicted_dated_upload_urls,
    quote_http_url,
    rewrite_yyyymmdd_filename_prefix,
)

REPO = Path(__file__).resolve().parent.parent


def _recipe(rel: str) -> dict:
    return json.loads((REPO / "parishes" / "recipes" / rel).read_text(encoding="utf-8"))


def _urls(recipe: dict, target: date) -> list[str]:
    back, ahead = _recipe_week_span(recipe)
    return predicted_dated_upload_urls(
        _recipe_example_document_url(recipe), target,
        weeks_back=back, weeks_ahead=ahead,
        rewrite_yyyymmdd_prefix=bool(recipe.get("date_prefix_yyyymmdd")),
    )


class FerbaneHowthTimeoutTests(unittest.TestCase):
    def test_ferbane_first_guess_is_the_20_december_file(self) -> None:
        urls = _urls(_recipe("ardagh/ferbane.json"), date(2026, 12, 20))
        # The file name has spaces; the fetcher percent-encodes every guess.
        self.assertEqual(
            quote_http_url(urls[0]),
            "https://www.ferbaneparish.ie/images/bulletins/20261220%2020%20December%202026.pdf",
        )
        self.assertNotIn(" ", quote_http_url(urls[0]))
        self.assertLessEqual(len(urls), 12)

    def test_ferbane_prefix_follows_later_sundays(self) -> None:
        urls = _urls(_recipe("ardagh/ferbane.json"), date(2026, 12, 27))
        self.assertEqual(
            quote_http_url(urls[0]),
            "https://www.ferbaneparish.ie/images/bulletins/20261227%2027%20December%202026.pdf",
        )

    def test_howth_first_guess_is_the_20_dec_file(self) -> None:
        urls = _urls(_recipe("dublin/howth.json"), date(2026, 12, 20))
        self.assertEqual(
            urls[0], "https://howthparish.ie/wp-content/uploads/2026/12/Sunday-20-Dec-2026.pdf"
        )
        self.assertLessEqual(len(urls), 12)

    def test_howth_does_not_try_next_sunday_first(self) -> None:
        urls = _urls(_recipe("dublin/howth.json"), date(2026, 12, 20))
        self.assertFalse(any("27" in u.rsplit("/", 1)[-1] for u in urls))

    def test_budget_stays_bounded_and_default_untouched(self) -> None:
        for rel in ("ardagh/ferbane.json", "dublin/howth.json"):
            recipe = _recipe(rel)
            profile = _apply_recipe_timeouts(_get_host_profile(recipe["start_url"]), recipe)
            self.assertLessEqual(profile["total_timeout_s"], MAX_TOTAL_TIMEOUT_S)
            self.assertLessEqual(int(recipe["total_timeout_s"]), 180)
            self.assertEqual(recipe["weeks_ahead"], 0)
            self.assertEqual(recipe["weeks_back"], 0)

    def test_prefix_rewrite_is_opt_in_and_safe(self) -> None:
        ex = "https://x.ie/images/bulletins/20261220%2020%20December%202026.pdf"
        # Without the flag the generic guesses are unchanged (old behaviour).
        plain = predicted_dated_upload_urls(ex, date(2026, 12, 27), weeks_back=0)
        self.assertIn("20261220", plain[0])
        flagged = predicted_dated_upload_urls(
            ex, date(2026, 12, 27), weeks_back=0, rewrite_yyyymmdd_prefix=True
        )
        self.assertIn("20261227", flagged[0])
        no_prefix = "https://x.ie/a/Sunday-20-Dec-2026.pdf"
        self.assertEqual(rewrite_yyyymmdd_prefix_noop(no_prefix), no_prefix)


def rewrite_yyyymmdd_prefix_noop(url: str) -> str:
    return rewrite_yyyymmdd_filename_prefix(url, date(2026, 12, 27))


if __name__ == "__main__":
    unittest.main()
