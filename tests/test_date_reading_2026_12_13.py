"""Date misreads found in the 13/12/2026 harvest (Tullylish, Drogheda, 131226 names).

Irish dates are day-month-year. Real names and URLs below come from
parishes/parish_status.json and Bulletins/report.json of that harvest.
"""
from __future__ import annotations

import unittest
from datetime import date
from types import SimpleNamespace

from harvester.bulletin_freshness import (
    check_bulletin_freshness,
    extract_bulletin_date,
    freshness_verdict_for_ok_result,
)
from harvester.fetcher import FetchResult
from harvester.utils import extract_date_from_string

HARVEST = date(2026, 12, 13)
TULLYLISH = (
    "https://www.tullylish.com/images/stories/BULLETINS/2026/December/"
    "weekly%20bulletin%2013.12.26.pdf"
)
DROGHEDA = "https://stmarysdrogheda.ie/wp-content/uploads/2026/12/a3-bulletin-13.12.2026.pdf"
CULMORE = "https://culmoreparish.com/pdf/131226.pdf"
STEELSTOWN = "http://steelstownparish.com/pdf/131226.pdf"


class UrlEncodedSpaceTests(unittest.TestCase):
    def test_tullylish_encoded_space_is_not_read_as_year_2013(self) -> None:
        # "%20" + "13.12.26" used to read as the year 2013.
        self.assertEqual(extract_date_from_string(TULLYLISH), date(2026, 12, 13))
        self.assertEqual(extract_bulletin_date(TULLYLISH), date(2026, 12, 13))

    def test_encoded_space_before_dashed_date(self) -> None:
        self.assertEqual(
            extract_date_from_string("Bulletin%2013-12-2026.pdf"), date(2026, 12, 13)
        )

    def test_old_file_with_encoded_space_stays_old(self) -> None:
        verdict = check_bulletin_freshness(
            "https://example.org/weekly%20bulletin%2013.12.13.pdf", HARVEST
        )
        self.assertEqual(verdict.status, "stale")
        self.assertEqual(verdict.extracted_date, date(2013, 12, 13))


class DownloadNameStampTests(unittest.TestCase):
    def _stamped(self, suggested: str) -> str:
        from harvester.replay import _download_source_url

        download = SimpleNamespace(url=TULLYLISH, suggested_filename=suggested)
        page = SimpleNamespace(url="https://www.tullylish.com/bulletins")
        return _download_source_url(download, page)

    def test_dd_mm_yy_download_name_is_stamped_as_this_sunday(self) -> None:
        url = self._stamped("weekly bulletin 13.12.26.pdf")
        self.assertIn("bulletin_date=2026-12-13", url)
        self.assertNotIn("bulletin_date=2013", url)

    def test_drive_style_yy_mm_dd_name_still_stamped(self) -> None:
        url = self._stamped("26.12.13.pdf")
        self.assertIn("bulletin_date=2026-12-13", url)


class StampedImplausibleDateTests(unittest.TestCase):
    STAMPED = TULLYLISH + "?bulletin_date=2013-12-26"

    def test_stamp_far_in_past_does_not_beat_dated_file_name(self) -> None:
        self.assertEqual(extract_bulletin_date(self.STAMPED), date(2026, 12, 13))

    def test_tullylish_record_is_fresh(self) -> None:
        stub = FetchResult(
            key="tullylish", display_name="Tullylish", status="ok",
            url=self.STAMPED, file_path=None, file_type="pdf",
        )
        verdict = freshness_verdict_for_ok_result(
            stub, HARVEST, report_bulletin_date=date(2013, 12, 26)
        )
        self.assertNotEqual(verdict.status, "stale")

    def test_old_stamp_with_undated_file_name_stays_stale(self) -> None:
        url = "https://example.org/files/abc.pdf?bulletin_date=2013-12-26"
        self.assertEqual(extract_bulletin_date(url), date(2013, 12, 26))
        stub = FetchResult(
            key="x", display_name="X", status="ok", url=url,
            file_path=None, file_type="pdf",
        )
        verdict = freshness_verdict_for_ok_result(
            stub, HARVEST, report_bulletin_date=date(2013, 12, 26)
        )
        self.assertEqual(verdict.status, "stale")

    def test_old_report_date_and_old_file_name_stay_stale(self) -> None:
        url = "https://example.org/weekly%20bulletin%2013.12.13.pdf"
        stub = FetchResult(
            key="x", display_name="X", status="ok", url=url,
            file_path=None, file_type="pdf",
        )
        verdict = freshness_verdict_for_ok_result(
            stub, HARVEST, report_bulletin_date=date(2013, 12, 13)
        )
        self.assertEqual(verdict.status, "stale")


class SplitYearTests(unittest.TestCase):
    def test_year_split_after_day_and_month(self) -> None:
        # PDF text "13th December 20 26" used to be read as 13/12/2020.
        self.assertEqual(
            extract_date_from_string("13th December 20 26"), date(2026, 12, 13)
        )

    def test_split_year_needs_a_day_before_the_month(self) -> None:
        from harvester.utils import join_split_years

        text = "collection in December 20 26 envelopes"
        self.assertEqual(join_split_years(text), text)
        self.assertEqual(join_split_years("13th December 20 26"), "13th December 2026")


class SixDigitNameTests(unittest.TestCase):
    def test_131226_is_13_december_2026(self) -> None:
        for url in (CULMORE, STEELSTOWN):
            self.assertEqual(extract_bulletin_date(url), date(2026, 12, 13))
            self.assertEqual(check_bulletin_freshness(url, HARVEST).status, "fresh")

    def test_061226_is_6_december_and_stays_stale(self) -> None:
        url = "https://culmoreparish.com/pdf/061226.pdf"
        self.assertEqual(extract_bulletin_date(url), date(2026, 12, 6))
        self.assertEqual(check_bulletin_freshness(url, HARVEST).status, "stale")

    def test_dotted_dd_mm_yyyy_and_yy_names(self) -> None:
        self.assertEqual(extract_bulletin_date(DROGHEDA), date(2026, 12, 13))
        self.assertEqual(
            extract_bulletin_date("https://www.cloghanbanagherparish.ie/13.12.2026.pdf"),
            date(2026, 12, 13),
        )

    def test_future_sunday_not_accepted(self) -> None:
        url = "https://culmoreparish.com/pdf/201226.pdf"
        self.assertNotEqual(check_bulletin_freshness(url, HARVEST).status, "fresh")


if __name__ == "__main__":
    unittest.main()
