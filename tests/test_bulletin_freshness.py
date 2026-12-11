"""Tests for bulletin freshness safety net."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from harvester.bulletin_freshness import (
    apply_freshness_safety_net,
    bulletin_size_changed,
    bulletin_url_changed,
    canonical_bulletin_url,
    check_bulletin_freshness,
    extract_bulletin_date,
    extract_bulletin_date_from_text,
    freshness_verdict_for_ok_result,
    heading_dates_in_text,
    issue_date_from_pages,
    issue_date_verdict,
    mark_result_stale,
    pdf_date_before_harvest_week,
    previous_harvest_file_bytes,
    previous_harvest_url,
    suggest_retry_strategy,
    text_date_before_harvest_week,
    verdict_for_extracted_date,
    week_window,
)
from reportlab.pdfgen import canvas

from harvester.fetcher import FetchResult, ParishEntry


class BulletinFreshnessTests(unittest.TestCase):
    def test_king_of_the_universe_masthead_after_first_column(self):
        front = "Parish office information\n" * 45
        front += "21st & 22nd November  2026  Our Lord Jesus Christ King of the Universe"
        self.assertEqual(issue_date_from_pages([front], date(2026, 11, 22)),
                         (date(2026, 11, 22), "front_page"))
        self.assertEqual(issue_date_from_pages([front], date(2026, 11, 29)),
                         (None, "front_outside"))

    def test_extract_bulletin_date_supports_common_formats(self) -> None:
        self.assertEqual(
            extract_bulletin_date("https://x.com/bulletin_150626.pdf"),
            date(2026, 6, 15),
        )
        self.assertEqual(
            extract_bulletin_date("https://x.com/bulletin-2026-06-15.pdf"),
            date(2026, 6, 15),
        )
        self.assertEqual(
            extract_bulletin_date(
                "https://saintanthonys.uk/wp-content/uploads/2026/06/bulletin210611sunot.pdf"
            ),
            date(2026, 6, 21),
        )
        self.assertEqual(
            extract_bulletin_date(
                "https://www.bangorparish.com/wp-content/uploads/14-June-2026-NEWSLETTER.pdf"
            ),
            date(2026, 6, 14),
        )

    def test_check_freshness_in_week_is_fresh(self) -> None:
        target = date(2026, 6, 14)  # Sunday
        url = "https://example.com/bulletin_140626.pdf"
        verdict = check_bulletin_freshness(url, target)
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "in_bulletin_week")

    def test_check_freshness_old_date_is_stale(self) -> None:
        target = date(2026, 6, 14)
        old = (target - timedelta(days=20)).strftime("%d%m%y")
        verdict = check_bulletin_freshness(f"https://example.com/bulletin_{old}.pdf", target)
        self.assertEqual(verdict.status, "stale")

    def test_pdf_heading_date_ignores_memorial_dates(self) -> None:
        text = (
            "Recent Anniversaries : Marie Lavery\n"
            "Bulletin 11th & 12th July 2026\n"
            "Caoimhin was just eight years old when he died on 9th July 2023.\n"
        )
        self.assertEqual(extract_bulletin_date_from_text(text), date(2026, 7, 12))
        self.assertIsNone(
            extract_bulletin_date_from_text(
                "Caoimhin was just eight years old when he died on 9th July 2023."
            )
        )
        self.assertIsNone(
            extract_bulletin_date_from_text(
                "PARISH NEWSLETTER\n"
                "Caoimhin was just eight years old when he died on 9th July 2023."
            )
        )

    def test_pdf_heading_date_reads_adjacent_raphoe_lines(self) -> None:
        text = (
            "WEBSITE parishofraphoe.ie EMAIL: raphoeparish@gmail.com\n"
            "Sunday 19 July 2026\n"
            "RAPHOE PARISH NEWSLETTER\n"
            "St. Eunan's Church, Raphoe\n"
            "Monday 20 July\n"
            "NATIONAL GRANDPARENTS PILGRIMAGE will take place at Knock Shrine "
            "on Sunday 26 July\n"
        )
        self.assertEqual(extract_bulletin_date_from_text(text), date(2026, 7, 19))
        self.assertEqual(
            extract_bulletin_date_from_text(
                "RAPHOE PARISH NEWSLETTER\nSunday 19 July 2026\n"
            ),
            date(2026, 7, 19),
        )

    def test_body_july_date_is_stale_against_august_sunday(self) -> None:
        verdict = verdict_for_extracted_date(date(2026, 7, 12), date(2026, 8, 16))
        self.assertEqual(verdict.status, "stale")
        self.assertEqual(verdict.extracted_date, date(2026, 7, 12))

    def test_unknown_date_is_not_auto_rejected(self) -> None:
        target = date(2026, 6, 14)
        verdict = check_bulletin_freshness("https://example.com/weekly-bulletin.pdf", target)
        self.assertEqual(verdict.status, "unknown")

    def test_opaque_cdn_hash_is_not_misread_as_a_date(self) -> None:
        # Wix/Squarespace-style hashed filenames can contain a coincidental
        # 6-digit run that looks like DDMMYY (e.g. carrickparish.org 2026-08-09
        # false "2076-07-29" rejection). No genuine date exists in this URL.
        url = (
            "https://www.carrickparish.org/_files/ugd/"
            "15976c_67e290776b824ccfb8ce43943f2620aa.pdf"
        )
        self.assertIsNone(extract_bulletin_date(url))
        target = date(2026, 8, 9)
        verdict = check_bulletin_freshness(url, target)
        self.assertEqual(verdict.status, "unknown")

    def test_dd_mm_yy_dot_filename_not_misread_as_yy_mm_dd(self) -> None:
        # stbrigidsparishbelfast.org uses UK-convention DD.MM.YY filenames
        # ("Parish-Bulletin-09.08.26-FOR-PRINTING.pdf"). The same N.N.NN dot
        # shape is also used by Google Drive folder rows as YY.MM.DD, so a
        # naive single-interpretation parse misread "09.08.26" as 2009-08-26
        # and rejected a genuinely current bulletin as 17-years stale.
        current_url = (
            "https://stbrigidsparishbelfast.org/assets/documents/"
            "Parish-Bulletin-09.08.26-FOR-PRINTING.pdf"
        )
        older_url = (
            "https://stbrigidsparishbelfast.org/assets/documents/"
            "Parish-Bulletin-26.07.26-FOR-PRINTING.pdf"
        )
        self.assertEqual(extract_bulletin_date(current_url), date(2026, 8, 9))
        self.assertEqual(extract_bulletin_date(older_url), date(2026, 7, 26))
        target = date(2026, 8, 9)
        verdict = check_bulletin_freshness(current_url, target)
        self.assertEqual(verdict.status, "fresh")

    def test_wix_query_string_dated_filename_is_decoded(self) -> None:
        # parishofhannahstown.com (Wix) serves the real bulletin at an opaque
        # hashed path with the human-readable, dated filename only in a
        # URL-encoded query parameter: "?dn=Bulletin%207th%20June%202026.docx".
        # Without decoding "%20" first, the ordinal/month/year run together
        # and no date pattern can match, so a 9-week-stale bulletin was
        # reported as fresh (found 2026-08-09, parishofhannahstown, once
        # replay.py started returning the real download URL instead of the
        # listing page it was clicked from).
        stale_url = (
            "https://www.parishofhannahstown.com/_files/ugd/"
            "809bbb_86ee53ed5ed240e0a1c39055e55311b7.docx"
            "?dn=Bulletin%207th%20June%202026.docx"
        )
        self.assertEqual(extract_bulletin_date(stale_url), date(2026, 6, 7))
        verdict = check_bulletin_freshness(stale_url, date(2026, 8, 9))
        self.assertEqual(verdict.status, "stale")

    def test_liturgical_masthead_with_full_date_counts_as_heading(self) -> None:
        # Aughavas & Cloone NL1773.pdf, harvested 29/09/2026 as "ok" with no date:
        # the masthead has no bulletin/newsletter word, only the liturgical Sunday.
        text = (
            "Fr. Peter Tiernan: 071 -9636016 Mobile: 086 3500114\n"
            "Web Page aughavascloone.ie E-mail: aughavascloone1 @gmail.com\n"
            "19th July 2026 16TH SUNDAY OF ORDINARY TIME\n"
            "Your prayers are requested for the happy repose of the soul of Mamie Duignan\n"
        )
        self.assertEqual(extract_bulletin_date_from_text(text), date(2026, 7, 19))
        verdict = verdict_for_extracted_date(date(2026, 7, 19), date(2026, 9, 27))
        self.assertEqual(verdict.status, "stale")
        # Yearless masthead (Drumlish "Sun 20th Sept 11.00") is not promoted.
        self.assertIsNone(
            extract_bulletin_date_from_text(
                "Mass Intentions Drumlish Sat 19th Sept 8.00: Teresa McGee\n"
                "Sun 20th Sept 11.00: Missa Pro Popolo 25th Sunday in Ordinary Time\n"
            )
        )
        # Memorial line with a year but no liturgical marker stays None.
        self.assertIsNone(
            extract_bulletin_date_from_text("Anniversaries: John Smith died on 9th July 2023 RIP\n")
        )

    def test_ordinal_sunday_count_in_wp_filename_is_not_a_day(self) -> None:
        # derriaghycatholicparish.com names its weekly image
        # "19th-Suday-in-ordinary-time-724x1024.png" — the leading "19" is
        # the LITURGICAL Sunday-count ("19th Sunday in Ordinary Time" is the
        # correct bulletin for 09/08/2026), not a day-of-month. The generic
        # slug_day fallback previously misread it as day=19, producing
        # 2026-08-19 (10 days ahead of target) and wrongly rejecting a
        # genuinely correct, fresh bulletin as stale (found 2026-08-10).
        url = (
            "https://derriaghycatholicparish.com/wp-content/uploads/2026/08/"
            "19th-Suday-in-ordinary-time-724x1024.png"
        )
        extracted = extract_bulletin_date(url)
        self.assertNotEqual(extracted, date(2026, 8, 19))
        self.assertEqual(extracted, date(2026, 8, 9))
        verdict = check_bulletin_freshness(url, date(2026, 8, 9))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "in_bulletin_week")
        # Previous Sunday is last week's paper. 08/11/2026 it is stale.
        # Two weeks behind stays stale.
        later = check_bulletin_freshness(url, date(2026, 8, 16))
        self.assertEqual(later.status, "stale")
        self.assertEqual(later.reason, "date_behind_of_target")
        sunday = verdict_for_extracted_date(
            date(2026, 10, 25),
            date(2026, 11, 1),
            today=date(2026, 11, 1),
        )
        self.assertEqual(sunday.status, "stale")
        self.assertEqual(sunday.reason, "date_behind_of_target")
        monday = verdict_for_extracted_date(
            date(2026, 10, 25),
            date(2026, 11, 1),
            today=date(2026, 11, 2),
        )
        self.assertEqual(monday.status, "stale")
        self.assertEqual(monday.reason, "date_behind_of_target")
        two_weeks = verdict_for_extracted_date(
            date(2026, 10, 18),
            date(2026, 11, 1),
            today=date(2026, 11, 1),
        )
        self.assertEqual(two_weeks.status, "stale")

    def test_page_scan_basename_is_not_day_of_month(self) -> None:
        # Ballymote Page-01-3.jpg / page-04-3.jpg under /uploads/2026/09/ —
        # "04" is page 4, not 4 September (found 27/09/2026).
        url = (
            "https://ballymoteparish.org/wp-content/uploads/2026/09/"
            "page-04-3.jpg"
        )
        extracted = extract_bulletin_date(url)
        self.assertNotEqual(extracted, date(2026, 9, 4))
        self.assertEqual(extracted, date(2026, 9, 1))
        verdict = check_bulletin_freshness(url, date(2026, 9, 27))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "upload_folder_matches_target_month")

    def test_21st_suday_filename_is_23_august_2026(self) -> None:
        url = (
            "https://derriaghycatholicparish.com/wp-content/uploads/2026/08/"
            "21st-Suday-in-ordinary-time.png"
        )
        self.assertEqual(extract_bulletin_date(url), date(2026, 8, 23))
        verdict = check_bulletin_freshness(url, date(2026, 8, 23))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "in_bulletin_week")

    def test_liturgical_only_filename_is_not_folder_day_one(self) -> None:
        # Holy Family / Loughshore: Twentieth-Sunday-in-Ordinary-Time.pdf
        # inside /uploads/2026/08/ used to date as 01/08/2026 and fail the
        # 16/08/2026 harvest as 15 days stale.
        url = (
            "https://www.holy-familyparish.com/app/uploads/2026/08/"
            "Twentieth-Sunday-in-Ordinary-Time.pdf"
        )
        self.assertEqual(extract_bulletin_date(url), date(2026, 8, 16))
        verdict = check_bulletin_freshness(url, date(2026, 8, 16))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "in_bulletin_week")

    def test_ballymena_unpadded_dot_date_and_glenavy_year_month_day(self) -> None:
        self.assertEqual(
            extract_bulletin_date(
                "https://ballymenaparish.org/wp-content/uploads/2026/08/"
                "16.8.26-20th-Sunday.pdf"
            ),
            date(2026, 8, 16),
        )
        self.assertEqual(
            extract_bulletin_date(
                "https://ballymenaparish.org/wp-content/uploads/2026/08/"
                "23.8.26-A4-21st-Sunday.pdf"
            ),
            date(2026, 8, 23),
        )
        self.assertEqual(
            extract_bulletin_date(
                "https://www.glenavyandkilleadparish.com/app/uploads/2026/08/"
                "2026-August-16-Twentieth-Sunday-in-Ordinary-Time.pdf"
            ),
            date(2026, 8, 16),
        )

    def test_hashed_upload_same_month_is_fresh(self) -> None:
        url = (
            "https://www.iskaheenparish.com/wp-content/uploads/2026/08/"
            "240be8f2-b7ae-49f3-8748-f9290e30bcb2-rotated.jpg"
        )
        verdict = check_bulletin_freshness(url, date(2026, 8, 16))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "upload_folder_matches_target_month")

    def test_ordinal_day_of_month_still_extracted_when_not_a_sunday_count(
        self,
    ) -> None:
        # Regression guard for the fix above: "9th-August-2026.pdf"
        # (antrimparish) has a leading ordinal too, but it's a genuine
        # day-of-month (followed by a month name), not a liturgical
        # Sunday-count. The ordinal-Sunday-count fix must not blind the
        # generic slug_day fallback to real ordinal day-of-month filenames
        # — that regression silently misdated this as 2026-08-01 and only
        # "passed" by accident via the 8-day grace window instead of the
        # correct in_bulletin_week match (found 2026-08-10 while auditing
        # every grace-window "ok" result for hidden freshness bugs).
        url = (
            "https://www-static.antrimparish.com/wp-content/uploads/2026/08/"
            "9th-August-2026.pdf"
        )
        self.assertEqual(extract_bulletin_date(url), date(2026, 8, 9))
        verdict = check_bulletin_freshness(url, date(2026, 8, 9))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "in_bulletin_week")

    def test_wp_uploads_ddmmyyyy_four_digit_year_filename(self) -> None:
        # "Parish-Bulletin-09082026.pdf" (st-colmcilles) is a genuine
        # DDMMYYYY filename, but the wp_uploads branch's day_match only
        # checked for a 2-digit year (folder_year % 100), so it silently
        # fell through to the day=1 default and never got a chance to hit
        # the general _DDMMYYYY_RE pattern later in the function (that
        # branch hard-returns). Only "passed" by accident via the 8-day
        # grace window (found 2026-08-10).
        url = (
            "https://st-colmcilles.net/wp-content/uploads/2026/08/"
            "Parish-Bulletin-09082026.pdf"
        )
        self.assertEqual(extract_bulletin_date(url), date(2026, 8, 9))
        verdict = check_bulletin_freshness(url, date(2026, 8, 9))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "in_bulletin_week")

    def test_wp_uploads_bare_yyyymmdd_filename_no_separators(self) -> None:
        # "20260705.pdf" (kincasslagh.ie) repeats the upload folder's own
        # year/month verbatim as the filename's leading digits with no
        # separator anywhere — the whole basename is one contiguous 8-digit
        # run, so day_match/day_match_4y/slug_day all fail to find an
        # isolated day-like substring and it silently fell through to the
        # day=1 default (found 2026-08-10: misdated 2026-07-05 as
        # 2026-07-01, which also let a stale bulletin narrowly look fresh
        # via the 8-day grace window in some weeks).
        url = "https://kincasslagh.ie/app/uploads/2026/07/20260705.pdf"
        self.assertEqual(extract_bulletin_date(url), date(2026, 7, 5))
        verdict = check_bulletin_freshness(url, date(2026, 7, 5))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "in_bulletin_week")

    def test_wp_uploads_iso_dashed_filename_repeats_folder_year_month(self) -> None:
        # "2026-07-26.pdf" (clonmanyparish.ie) repeats the upload folder's own
        # year/month as the filename's own leading digits, ISO-dashed. The
        # generic slug_day fallback used to find "07" (the MONTH segment,
        # isolated by hyphens on both sides) as the leftmost 1-2 digit number
        # and return it as the day-of-month, misdating this as the 7th
        # instead of the 26th (found 2026-08-10).
        url = "https://clonmanyparish.ie/wp-content/uploads/2026/07/2026-07-26.pdf"
        self.assertEqual(extract_bulletin_date(url), date(2026, 7, 26))
        verdict = check_bulletin_freshness(url, date(2026, 7, 26))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.reason, "in_bulletin_week")

    def test_mark_result_stale_sets_retry_metadata(self) -> None:
        target = date(2026, 6, 14)
        entry = ParishEntry(
            key="testparish",
            display_name="Test Parish",
            pattern="A",
            content_type="pdf",
            example_url="https://example.com/old.pdf",
            bulletin_page="https://example.com/bulletins/",
        )
        result = FetchResult(
            key="testparish",
            display_name="Test Parish",
            status="ok",
            url="https://example.com/bulletin_010526.pdf",
        )
        verdict = check_bulletin_freshness(result.url, target)
        self.assertEqual(verdict.status, "stale")
        marked = mark_result_stale(result, verdict, entry=entry)
        self.assertTrue(marked.is_stale)
        self.assertEqual(marked.status, "error")
        self.assertEqual(marked.retry_strategy, "rescrape_bulletin_page")

    def test_mark_result_stale_keeps_the_downloaded_file(self) -> None:
        target = date(2026, 6, 14)
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as handle:
            handle.write(b"%PDF-1.4 stale volunteer bulletin")
            path = Path(handle.name)
        result = FetchResult(
            key="testparish",
            display_name="Test Parish",
            status="ok",
            url="https://example.com/bulletin_010526.pdf",
            file_path=path,
        )
        try:
            marked = mark_result_stale(
                result,
                check_bulletin_freshness(result.url, target),
            )
            self.assertTrue(marked.is_stale)
            self.assertTrue(path.exists())
            self.assertEqual(marked.file_path, path)
        finally:
            path.unlink(missing_ok=True)

    def test_drive_download_is_not_opened_in_the_browser_again(self) -> None:
        entry = ParishEntry(
            key="drive-1kna8f6t54",
            display_name="Gartan/Termon (Kilmacrenan)",
            pattern="A",
            content_type="pdf",
            example_url="https://drive.google.com/file/d/1KnA8F6t54NmbyeitUGgtfWxN2IqFMDOa/view",
            bulletin_page="https://drive.google.com/file/d/1KnA8F6t54NmbyeitUGgtfWxN2IqFMDOa/view",
        )
        result = FetchResult(
            key="drive-1kna8f6t54",
            display_name="Gartan/Termon (Kilmacrenan)",
            status="ok",
            url=(
                "https://drive.usercontent.google.com/download"
                "?id=1KnA8F6t54NmbyeitUGgtfWxN2IqFMDOa&export=download"
            ),
        )
        self.assertEqual(suggest_retry_strategy(result, entry), "manual_review")

    def test_suggest_retry_strategy_for_pattern_parish(self) -> None:
        entry = ParishEntry(
            key="p",
            display_name="P",
            pattern="B",
            content_type="pdf",
            example_url="https://x.com/a.pdf",
        )
        result = FetchResult(key="p", display_name="P", status="ok", url="https://x.com/a.pdf")
        self.assertEqual(suggest_retry_strategy(result, entry), "try_date_patterns")

    def test_apply_freshness_safety_net_writes_retry_queue(self) -> None:
        target = date(2026, 6, 14)
        old = (target - timedelta(days=30)).strftime("%Y-%m-%d")
        results = [
            FetchResult(
                key="staleone",
                display_name="Stale One",
                status="ok",
                url=f"https://example.com/bulletin-{old}.pdf",
            ),
            FetchResult(
                key="freshone",
                display_name="Fresh One",
                status="ok",
                url=f"https://example.com/bulletin-{target.isoformat()}.pdf",
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            queue_path = Path(tmp) / "retry_queue.json"
            payload = apply_freshness_safety_net(
                results,
                target,
                retry_queue_path=queue_path,
            )
            self.assertEqual(len(payload["rejected_from_mega"]), 1)
            self.assertTrue(results[0].is_stale)
            self.assertFalse(results[1].is_stale)
            on_disk = json.loads(queue_path.read_text(encoding="utf-8"))
            self.assertEqual(len(on_disk["retry"]), 1)
            self.assertEqual(on_disk["retry"][0]["strategy"], "manual_review")

    def test_week_window_matches_fetcher(self) -> None:
        target = date(2026, 6, 14)
        start, end = week_window(target)
        self.assertEqual(start, target - timedelta(days=6))
        self.assertEqual(end, target)

    def test_yearless_month_day_slug_uses_harvest_year(self) -> None:
        # milfordrathmullanparishes.ie / rathmullan — filenames have no year.
        # 09/08/2026 is last Sunday vs 16/08/2026 — outside week_window, stale.
        # 05/07/2026 is 42 days behind and must stay stale
        # (previously these URLs were "unknown" and silently accepted).
        target = date(2026, 8, 16)
        august = (
            "https://milfordrathmullanparishes.ie/wp-content/uploads/"
            "Parish-Newsletter-Sunday-9th-August.pdf"
        )
        july = (
            "https://milfordrathmullanparishes.ie/wp-content/uploads/"
            "Parish-Newsletter-5th-July.pdf"
        )
        self.assertIsNone(extract_bulletin_date(august))
        self.assertIsNone(extract_bulletin_date(july))
        august_verdict = check_bulletin_freshness(august, target)
        self.assertEqual(august_verdict.status, "stale")
        self.assertEqual(august_verdict.reason, "date_behind_of_target")
        self.assertEqual(august_verdict.extracted_date, date(2026, 8, 9))
        july_verdict = check_bulletin_freshness(july, target)
        self.assertEqual(july_verdict.status, "stale")
        self.assertEqual(july_verdict.extracted_date, date(2026, 7, 5))

    def test_wp_uploads_yearless_month_name_beats_folder_day(self) -> None:
        # dromodparish.ie uploaded Dromod-1st-November-Newsletter.pdf under
        # /uploads/2026/10/. slug_day used to take "1" from "1st" → 01/10/2026.
        url = (
            "https://dromodparish.ie/wp-content/uploads/2026/10/"
            "Dromod-1st-November-Newsletter.pdf"
        )
        self.assertEqual(extract_bulletin_date(url), date(2026, 11, 1))
        verdict = check_bulletin_freshness(url, date(2026, 11, 1))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.extracted_date, date(2026, 11, 1))

    def test_balally_weekend_span_in_ancient_upload_folder(self) -> None:
        # Balally recycles /uploads/2020/06/Newsletter-31st-October-1st-November.pdf.
        # Later day (1 Nov) wins; folder year 2020 must not stick.
        url = (
            "https://www.balallyparish.ie/wp-content/uploads/2020/06/"
            "Newsletter-31st-October-1st-November.pdf"
        )
        target = date(2026, 11, 1)
        self.assertIsNone(extract_bulletin_date(url))
        verdict = check_bulletin_freshness(url, target)
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.extracted_date, date(2026, 11, 1))

    def test_d_m_yy_oneweb_filenames_are_dated(self) -> None:
        target = date(2026, 8, 16)
        limavady = "https://www.limavadyparish.org/onewebmedia/16-8-26.pdf"
        claudy = "http://parishofclaudy.com/onewebmedia/NEWSLETTER 9-8-26.docx"
        self.assertEqual(extract_bulletin_date(limavady), date(2026, 8, 16))
        self.assertEqual(
            check_bulletin_freshness(limavady, target).status, "fresh"
        )
        self.assertEqual(extract_bulletin_date(claudy), date(2026, 8, 9))
        self.assertEqual(
            check_bulletin_freshness(claudy, target).status, "stale"
        )
        self.assertEqual(
            check_bulletin_freshness(claudy, target).reason,
            "date_behind_of_target",
        )

    def test_ballymoney_yy_mm_dd_filename_is_this_week(self) -> None:
        url = (
            "https://www.ballymoneyparish.com/media/other/31871/26-08-23pdf.pdf"
        )
        target = date(2026, 8, 23)
        self.assertEqual(extract_bulletin_date(url), date(2026, 8, 23))
        self.assertEqual(check_bulletin_freshness(url, target).status, "fresh")
        old = (
            "https://www.ballymoneyparish.com/media/other/31871/26-08-16pdf.pdf"
        )
        self.assertEqual(extract_bulletin_date(old), date(2026, 8, 16))
        self.assertEqual(check_bulletin_freshness(old, target).status, "stale")
        self.assertEqual(
            check_bulletin_freshness(old, target).reason,
            "date_behind_of_target",
        )
        kilbrittain = "https://kilbrittainparish.ie/images/bulletin/26-11-1.pdf"
        self.assertEqual(extract_bulletin_date(kilbrittain), date(2026, 11, 1))
        october = "https://kilbrittainparish.ie/images/bulletin/26-10-18.pdf"
        self.assertEqual(extract_bulletin_date(october), date(2026, 10, 18))
        self.assertNotEqual(
            check_bulletin_freshness(old, target).reason, "within_grace_days"
        )

    def test_yearless_slug_does_not_override_full_year_filename(self) -> None:
        url = (
            "https://newtownkilleaparish.ie/wp-content/uploads/2026/07/"
            "Newsletter-12th-July-2026.pdf"
        )
        self.assertEqual(extract_bulletin_date(url), date(2026, 7, 12))
        verdict = check_bulletin_freshness(url, date(2026, 8, 16))
        self.assertEqual(verdict.status, "stale")

    def test_stteresas_post_url_is_9_aug_not_unknown(self) -> None:
        post = (
            "https://stteresasparish.church/2026/08/06/"
            "the-st-teresas-parish-bulletin-for-sunday-9th-august-2026/"
        )
        image = (
            "https://stteresasparish.church/wp-content/uploads/2026/08/"
            "microsoft-word-9-august-2026.docx.jpg"
        )
        target = date(2026, 8, 16)
        self.assertEqual(extract_bulletin_date(post), date(2026, 8, 9))
        self.assertEqual(extract_bulletin_date(image), date(2026, 8, 9))
        self.assertEqual(check_bulletin_freshness(post, target).status, "stale")
        self.assertEqual(
            check_bulletin_freshness(post, target).reason,
            "date_behind_of_target",
        )
        self.assertEqual(
            check_bulletin_freshness(
                "https://stteresasparish.church/2026/07/30/"
                "the-st-teresas-parish-bulletin-for-sunday-2nd-august-2026/",
                target,
            ).status,
            "stale",
        )

    def test_maghera_wix_ddmmyy_b_filename_is_16_aug(self) -> None:
        current = (
            "https://static.wixstatic.com/media/"
            "596648_b0abf059f78b4dddbb521f0aeec0b508~mv2.jpg/v1/fill/"
            "w_423,h_600,al_c,q_80/160826B-0.jpg"
        )
        archived = (
            "https://static.wixstatic.com/media/"
            "596648_oldjuly~mv2.jpg/v1/fill/w_423,h_600/120726-0.jpg"
        )
        target = date(2026, 8, 16)
        self.assertEqual(extract_bulletin_date(current), date(2026, 8, 16))
        self.assertEqual(extract_bulletin_date(current.replace("-0.jpg", "-1.jpg")), date(2026, 8, 16))
        self.assertEqual(check_bulletin_freshness(current, target).status, "fresh")
        self.assertEqual(check_bulletin_freshness(current, target).reason, "in_bulletin_week")
        self.assertEqual(extract_bulletin_date(archived), date(2026, 7, 12))
        self.assertEqual(check_bulletin_freshness(archived, target).status, "stale")

    def test_ahead_grace_keeps_thursday_post_for_next_sunday(self) -> None:
        # Parishes post Thursday/Friday for next Sunday. +4 days stays fresh;
        # +9 days is past MAX_STALE_DAYS_FROM_TARGET and is stale.
        target = date(2026, 8, 16)
        ahead = "https://example.com/bulletin_200826.pdf"
        too_far = "https://example.com/bulletin_250826.pdf"
        self.assertEqual(extract_bulletin_date(ahead), date(2026, 8, 20))
        ahead_verdict = check_bulletin_freshness(ahead, target)
        self.assertEqual(ahead_verdict.status, "fresh")
        self.assertEqual(ahead_verdict.reason, "within_grace_days")
        too_far_verdict = check_bulletin_freshness(too_far, target)
        self.assertEqual(too_far_verdict.status, "stale")
        self.assertEqual(too_far_verdict.reason, "date_ahead_of_target")


class SafetyNetUnknownUrlHeadingTests(unittest.TestCase):
    """Safety net must run H1 heading check when the URL has no date."""

    DRIVE_URL = "https://drive.google.com/file/d/1jmslbrliw/view"
    TARGET = date(2026, 8, 23)

    def _heading_pdf(self, path: Path, *lines: str) -> None:
        c = canvas.Canvas(str(path))
        y = 700
        for line in lines:
            c.drawString(72, y, line)
            y -= 18
        c.save()

    def _ok_result(self, key: str, pdf: Path) -> FetchResult:
        return FetchResult(
            key=key,
            display_name=key,
            status="ok",
            url=self.DRIVE_URL,
            file_path=pdf,
            file_type="pdf",
        )

    def test_undated_drive_july_heading_is_rejected_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "raphoe.pdf"
            self._heading_pdf(
                pdf, "Sunday 19 July 2026 RAPHOE PARISH NEWSLETTER"
            )
            result = self._ok_result("drive-1jmslbrliw", pdf)
            queue_path = Path(tmp) / "retry_queue.json"
            payload = apply_freshness_safety_net(
                [result],
                self.TARGET,
                retry_queue_path=queue_path,
            )
            self.assertTrue(result.is_stale)
            self.assertEqual(result.status, "error")
            self.assertEqual(len(payload["rejected_from_mega"]), 1)
            self.assertEqual(
                payload["rejected_from_mega"][0]["extracted_date"],
                "2026-07-19",
            )

    def test_undated_drive_july_heading_on_adjacent_line_is_rejected_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "raphoe.pdf"
            self._heading_pdf(
                pdf,
                "WEBSITE parishofraphoe.ie EMAIL: raphoeparish@gmail.com",
                "Sunday 19 July 2026",
                "RAPHOE PARISH NEWSLETTER",
                "St. Eunan's Church, Raphoe",
                "Monday 20 July",
                "NATIONAL GRANDPARENTS PILGRIMAGE will take place at Knock Shrine "
                "on Sunday 26 July",
            )
            result = self._ok_result("drive-1jmslbrliw", pdf)
            queue_path = Path(tmp) / "retry_queue.json"
            payload = apply_freshness_safety_net(
                [result],
                self.TARGET,
                retry_queue_path=queue_path,
            )
            self.assertTrue(result.is_stale)
            self.assertEqual(result.status, "error")
            self.assertEqual(len(payload["rejected_from_mega"]), 1)
            self.assertEqual(
                payload["rejected_from_mega"][0]["extracted_date"],
                "2026-07-19",
            )

    def test_undated_drive_this_week_heading_stays_not_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "this-week.pdf"
            self._heading_pdf(
                pdf, "Sunday 23 August 2026 RAPHOE PARISH NEWSLETTER"
            )
            result = self._ok_result("drive-thisweek", pdf)
            payload = apply_freshness_safety_net(
                [result],
                self.TARGET,
                retry_queue_path=Path(tmp) / "retry_queue.json",
            )
            self.assertFalse(result.is_stale)
            self.assertEqual(result.status, "ok")
            self.assertEqual(payload["rejected_from_mega"], [])

    def test_memorial_only_heading_stays_unknown_not_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "memorial.pdf"
            self._heading_pdf(
                pdf,
                "In memory of Mary 12 July 2026",
                "© 2012-2026 Parish",
            )
            result = self._ok_result("drive-memorial", pdf)
            payload = apply_freshness_safety_net(
                [result],
                self.TARGET,
                retry_queue_path=Path(tmp) / "retry_queue.json",
            )
            self.assertFalse(result.is_stale)
            self.assertEqual(result.status, "ok")
            self.assertEqual(payload["rejected_from_mega"], [])

    def test_html_article_slug_last_sunday_is_stale(self) -> None:
        # Ardara printed last week's HTML into the 06/09 mega because
        # sun-30th-august-26 was unknown (2-digit year refused by yearless).
        # The date is now known. 30/08/2026 is the previous Sunday before
        # 06/09/2026, so it is stale for that target Sunday.
        url = (
            "https://ardara.ie/news/"
            "church-of-the-holy-family-newsletter-sun-30th-august-26/"
        )
        self.assertEqual(extract_bulletin_date(url), date(2026, 8, 30))
        verdict = check_bulletin_freshness(url, date(2026, 9, 6))
        self.assertEqual(verdict.status, "stale")
        self.assertEqual(verdict.reason, "date_behind_of_target")
        self.assertEqual(verdict.extracted_date, date(2026, 8, 30))

    def test_weekend_range_double_underscore_slug_is_stale(self) -> None:
        # Inver sat_29th__-_sun_30th__august_2026 — single-separator slug
        # matcher missed the date and the last-week PDF stayed in the mega.
        url = (
            "https://www.inverparish.com/uploads/2/5/2/9/25295787/"
            "inver_parish_newsletter_-_sat_29th__-_sun_30th__august_2026.pdf"
        )
        self.assertEqual(extract_bulletin_date(url), date(2026, 8, 30))
        verdict = check_bulletin_freshness(url, date(2026, 9, 6))
        self.assertEqual(verdict.status, "stale")
        self.assertEqual(verdict.reason, "date_behind_of_target")

    def test_plus_separated_yearless_september_is_fresh(self) -> None:
        url = (
            "https://static1.squarespace.com/static/abc/t/def/"
            "6th+September.pdf"
        )
        verdict = check_bulletin_freshness(url, date(2026, 9, 6))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.extracted_date, date(2026, 9, 6))

    def test_month_first_sunday_sept_yy_is_fresh(self) -> None:
        # Tawnawilly listing 06/09: Sunday-Sept-06-26.pdf (not Sunday-6th-Sept.pdf).
        url = "https://tawnawillyparish.ie/wp-content/uploads/Sunday-Sept-06-26.pdf"
        self.assertEqual(extract_bulletin_date(url), date(2026, 9, 6))
        verdict = check_bulletin_freshness(url, date(2026, 9, 6))
        self.assertEqual(verdict.status, "fresh")
        self.assertEqual(verdict.extracted_date, date(2026, 9, 6))

    def test_uk_dotted_bulletin_prefers_dd_mm_yy_not_future_year(self) -> None:
        url = (
            "https://stbrigidsparishbelfast.org/assets/documents/"
            "Parish-Bulletin-30.08.26-FOR-PRINTING-SOC.pdf"
        )
        self.assertEqual(extract_bulletin_date(url), date(2026, 8, 30))
        verdict = check_bulletin_freshness(url, date(2026, 9, 6))
        self.assertEqual(verdict.status, "stale")
        self.assertEqual(verdict.reason, "date_behind_of_target")
        self.assertEqual(verdict.extracted_date, date(2026, 8, 30))

    def test_ddmmyy_rewrite_moves_wordpress_month_folder(self) -> None:
        from harvester.utils import rewrite_date_url

        example = (
            "https://watersideparish.net/wp-content/uploads/2026/06/"
            "newsletter_280626oo.pdf"
        )
        self.assertEqual(
            rewrite_date_url(example, date(2026, 9, 6)),
            "https://watersideparish.net/wp-content/uploads/2026/09/"
            "newsletter_060926oo.pdf",
        )

    def test_ordinary_time_filename_rewrites_to_this_sunday(self) -> None:
        from harvester.utils import (
            predicted_dated_upload_urls,
            rewrite_ordinary_time_upload_url,
        )

        example = (
            "https://www.loughshoreparishes.org/app/uploads/2026/08/"
            "21st-Sunday-in-Ordinary-Time.pdf"
        )
        self.assertEqual(
            rewrite_ordinary_time_upload_url(example, date(2026, 9, 6)),
            "https://www.loughshoreparishes.org/app/uploads/2026/09/"
            "23rd-Sunday-in-Ordinary-Time.pdf",
        )
        urls = predicted_dated_upload_urls(example, date(2026, 9, 6), weeks_back=0)
        self.assertEqual(
            urls[0],
            "https://www.loughshoreparishes.org/app/uploads/2026/09/"
            "23rd-Sunday-in-Ordinary-Time.pdf",
        )


class BodyBeatsUrlFreshnessTests(unittest.TestCase):
    """An older date inside the PDF must not replace a newer date on the link."""

    TARGET = date(2026, 10, 4)

    def test_pdf_library_is_the_one_ci_installs(self) -> None:
        # An import of a library CI did not install returned "" and skipped
        # the gate (08/10/2026). GAMEPLAN 19 moved everything to pypdf.
        import inspect

        from harvester import bulletin_freshness as bf

        requirements = (Path(__file__).resolve().parents[1] / "requirements.txt").read_text()
        self.assertIn("pypdf", requirements)
        self.assertNotIn("PyPDF2==", requirements)
        source = inspect.getsource(bf.read_pdf_page_texts)
        self.assertIn("from pypdf import", source)

    def _heading_pdf(self, path: Path, *lines: str) -> None:
        c = canvas.Canvas(str(path))
        y = 700
        for line in lines:
            c.drawString(72, y, line)
            y -= 18
        c.save()

    def test_week_beginning_line_alone_is_a_heading_date(self) -> None:
        self.assertEqual(
            extract_bulletin_date_from_text(
                "Week beginning: 13th September 2026\nWeekend Mass Times"
            ),
            date(2026, 9, 13),
        )

    def test_report_date_fresh_body_september_is_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "ardara.pdf"
            self._heading_pdf(
                pdf,
                "Twenty-sixth Sunday in Ordinary Time "
                "Week beginning: 27th September 2026",
            )
            result = FetchResult(
                key="ardara",
                display_name="Ardara",
                status="ok",
                url=(
                    "https://ardara.ie/notices/"
                    "church-of-the-holy-family-newsletter-sun-4th-october-26/"
                ),
                file_path=pdf,
                file_type="print_to_pdf",
            )
            verdict = freshness_verdict_for_ok_result(
                result,
                self.TARGET,
                report_bulletin_date=date(2026, 10, 4),
            )
            # Last Sunday's own paper, even with a 4 October link, stays out.
            self.assertEqual(verdict.status, "stale")
            self.assertEqual(verdict.extracted_date, date(2026, 9, 27))
            self.assertEqual(verdict.reason, "date_behind_of_target")

    def test_safety_net_rejects_dated_url_with_ancient_body_years(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "attymass.pdf"
            self._heading_pdf(
                pdf,
                "Pilgrim Players August 2022",
                "2021 Mission Sunday collection to 15th March",
            )
            result = FetchResult(
                key="attymass",
                display_name="Attymass",
                status="ok",
                url=(
                    "http://www.attymassparish.org/newsletter_archive/"
                    "latest/newsletter.pdf"
                ),
                file_path=pdf,
                file_type="pdf",
            )
            payload = apply_freshness_safety_net(
                [result],
                self.TARGET,
                retry_queue_path=Path(tmp) / "retry_queue.json",
            )
            self.assertTrue(result.is_stale)
            self.assertEqual(len(payload["rejected_from_mega"]), 1)
            self.assertEqual(
                payload["rejected_from_mega"][0]["reason"],
                "body_years_only_ancient",
            )


class IssueDateTests(unittest.TestCase):
    def test_newest_heading_wins_and_old_inside_date_loses_to_the_link(self) -> None:
        text = (
            "Week beginning 27th September 2026\n"
            "Parish newsletter\n"
            "Sunday 11th October 2026\n"
        )
        dates = heading_dates_in_text(text)
        self.assertIn(date(2026, 10, 11), dates)
        self.assertEqual(max(dates), date(2026, 10, 11))

        link = check_bulletin_freshness(
            "https://www.steunanscathedral.ie/wp-content/uploads/2026/10/"
            "Newsletter-4th-October-2026.pdf",
            date(2026, 10, 11),
        )
        inside = verdict_for_extracted_date(date(2011, 5, 2), date(2026, 10, 11))
        picked = issue_date_verdict(link, inside)
        self.assertEqual(picked.extracted_date, date(2026, 10, 4))

        this_week = verdict_for_extracted_date(date(2026, 10, 11), date(2026, 10, 11))
        fresh = issue_date_verdict(link, this_week)
        self.assertEqual(fresh.status, "fresh")
        self.assertEqual(fresh.extracted_date, date(2026, 10, 11))

    def test_milford_18_october_name_beats_a_december_notice(self) -> None:
        link = check_bulletin_freshness(
            "https://milfordrathmullanparishes.ie/wp-content/uploads/"
            "Parish-Newsletter-Sunday-18th-October.pdf",
            date(2026, 10, 18),
        )
        notice = verdict_for_extracted_date(date(2026, 12, 14), date(2026, 10, 18))
        picked = issue_date_verdict(link, notice)
        self.assertEqual(picked.status, "fresh")
        self.assertEqual(picked.extracted_date, date(2026, 10, 18))


class HarvestWeekOwnDateTests(unittest.TestCase):
    """08/11/2026 book: a paper dated before 02/11/2026 stays out."""

    TARGET = date(2026, 11, 8)

    def test_first_november_is_before_the_week_and_blank_is_not_this_sunday(self) -> None:
        start, end = week_window(self.TARGET)
        self.assertEqual(start, date(2026, 11, 2))
        self.assertEqual(end, self.TARGET)
        stale = text_date_before_harvest_week(
            "FEAST OF ALL SAINTS 1st November 2026 Vol. 41. No.45\n"
            "Sunday 8th November Caheragh Old Cemetery after 11.15am Mass.\n"
            "Aifrinn na Seachtaine",
            self.TARGET,
        )
        self.assertEqual(stale, date(2026, 11, 1))
        self.assertIsNone(
            text_date_before_harvest_week(
                "Sunday 8th November 2026\nAifrinn na Seachtaine",
                self.TARGET,
            )
        )
        self.assertIsNone(
            text_date_before_harvest_week("8 Samhain 2026\nAifrinn na Seachtaine", self.TARGET)
        )
        self.assertEqual(
            text_date_before_harvest_week("1 Samhain 2026\nAifrinn na Seachtaine", self.TARGET),
            date(2026, 11, 1),
        )
        # Monday 02/11/2026 is the start of this week, so it stays.
        self.assertIsNone(
            text_date_before_harvest_week("Parish Bulletin 2nd November 2026", self.TARGET)
        )
        # No printed date is not rewritten as 08/11/2026.
        blank = text_date_before_harvest_week("Aifrinn na Seachtaine", self.TARGET)
        self.assertIsNone(blank)
        self.assertNotEqual(blank, self.TARGET)
        # An old date buried in the file is not the paper's own date.
        self.assertIsNone(
            text_date_before_harvest_week("The church was built 2 May 2011.", self.TARGET)
        )

    def test_filename_sunday_does_not_keep_a_first_november_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "bantry.pdf"
            pen = canvas.Canvas(str(pdf))
            pen.drawString(72, 720, "FEAST OF ALL SAINTS 1st November 2026 Vol. 41. No.45")
            pen.drawString(72, 700, "Sunday 8th November Caheragh Old Cemetery after 11.15am Mass.")
            pen.save()
            self.assertEqual(pdf_date_before_harvest_week(pdf, self.TARGET), date(2026, 11, 1))
            result = FetchResult(
                key="bantry-own-date",
                display_name="Bantry",
                status="ok",
                url="https://parish.ie/Newsletter-2026-11-08.pdf",
                file_path=pdf,
                file_type="pdf",
            )
            verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertEqual(verdict.status, "stale")
            self.assertEqual(verdict.extracted_date, date(2026, 11, 1))
            self.assertNotEqual(verdict.extracted_date, self.TARGET)

    def test_undated_pdf_is_not_stamped_as_this_sunday(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "gortahork.pdf"
            pen = canvas.Canvas(str(pdf))
            pen.drawString(72, 720, "Aifrinn na Seachtaine")
            pen.save()
            self.assertIsNone(pdf_date_before_harvest_week(pdf, self.TARGET))
            result = FetchResult(
                key="gortahork-no-date",
                display_name="Gortahork",
                status="ok",
                url="https://parish.ie/current-newsletter/",
                file_path=pdf,
                file_type="pdf",
            )
            verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertNotEqual(verdict.extracted_date, self.TARGET)
            self.assertNotEqual(verdict.status, "fresh")

    def test_eighth_november_filename_beats_two_week_old_week_beginning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "cathedral.pdf"
            pen = canvas.Canvas(str(pdf))
            pen.drawString(72, 720, "Week beginning: 25th October 2026")
            pen.drawString(72, 700, "St Eunan's Cathedral Newsletter")
            pen.save()
            result = FetchResult(
                key="steunanscathedral",
                display_name="Cathedral",
                status="ok",
                url=(
                    "https://www.steunanscathedral.ie/wp-content/uploads/"
                    "2026/11/Newsletter-8th-November-2026.pdf"
                ),
                file_path=pdf,
                file_type="pdf",
            )
            verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertEqual(verdict.status, "fresh")
            self.assertEqual(verdict.extracted_date, self.TARGET)

    def test_mcn_bulletin_date_query_is_this_sunday(self) -> None:
        self.assertEqual(
            extract_bulletin_date(
                "https://d3gxiup807zlof.cloudfront.net/live/Uploads/527/"
                "NewsLetter/65009bec.pdf?bulletin_date=2026-11-08"
            ),
            self.TARGET,
        )


class ChangedUrlAndSizeFreshnessTests(unittest.TestCase):
    """Changed link or 1 KB+ size = this week. Do not invent 08/11/2026."""

    TARGET = date(2026, 11, 8)
    LAST_WEEK = "https://parish.ie/uploads/Newsletter-1st-November-2026.pdf"
    UNDATED = "https://parish.ie/uploads/newsletter.pdf"
    PERMANENT = "https://parish.ie/uploads/bulletin.pdf"

    def _write_pdf(self, path: Path, *lines: str, size: int | None = None) -> None:
        pen = canvas.Canvas(str(path))
        y = 720
        for line in lines:
            pen.drawString(72, y, line)
            y -= 18
        pen.save()
        if size is None:
            return
        current = path.stat().st_size
        if current < size:
            with path.open("ab") as handle:
                handle.write(b"\0" * (size - current))

    def test_canonical_url_drops_cache_busters_and_empty_is_unchanged(self) -> None:
        dated = "https://Parish.ie/uploads/Newsletter.PDF?t=99"
        self.assertEqual(
            canonical_bulletin_url(dated),
            canonical_bulletin_url("https://parish.ie/uploads/newsletter.pdf"),
        )
        self.assertFalse(bulletin_url_changed("", self.UNDATED))
        self.assertFalse(bulletin_url_changed(self.UNDATED, ""))
        self.assertTrue(bulletin_url_changed(self.LAST_WEEK, self.UNDATED))
        self.assertFalse(bulletin_size_changed(None, 500 * 1024))
        self.assertFalse(bulletin_size_changed(400 * 1024, 400 * 1024 + 500))
        self.assertTrue(bulletin_size_changed(400 * 1024, 500 * 1024))

    def test_previous_harvest_url_swallows_missing_file(self) -> None:
        missing = Path("/tmp/parish-status-does-not-exist-7cea.json")
        self.assertEqual(previous_harvest_url("any", status_path=missing), "")
        self.assertIsNone(previous_harvest_file_bytes("any", status_path=missing))
        with tempfile.TemporaryDirectory() as tmp:
            status_path = Path(tmp) / "parish_status.json"
            status_path.write_text(
                json.dumps(
                    {
                        "parishes": {
                            "demo": {
                                "url": self.LAST_WEEK,
                                "file_bytes": 400 * 1024,
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            self.assertEqual(
                previous_harvest_url("demo", status_path=status_path),
                self.LAST_WEEK,
            )
            self.assertEqual(
                previous_harvest_file_bytes("demo", status_path=status_path),
                400 * 1024,
            )

    def test_url_changed_blank_heading_is_not_stale_and_not_eighth_november(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "changed-url-blank.pdf"
            self._write_pdf(pdf, "Aifrinn na Seachtaine")
            result = FetchResult(
                key="changed-url-blank",
                display_name="Demo",
                status="ok",
                url=self.UNDATED,
                file_path=pdf,
                file_type="pdf",
            )
            with patch(
                "harvester.bulletin_freshness.previous_harvest_url",
                return_value=self.LAST_WEEK,
            ), patch(
                "harvester.bulletin_freshness.previous_harvest_file_bytes",
                return_value=None,
            ):
                verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertNotEqual(verdict.status, "stale")
            self.assertNotEqual(verdict.extracted_date, self.TARGET)
            self.assertIsNone(verdict.extracted_date)

    def test_renamed_undated_pdf_identical_to_prior_week_is_stale(self) -> None:
        from hashlib import sha256

        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "renamed.pdf"
            self._write_pdf(pdf, "Aifrinn na Seachtaine")
            result = FetchResult(
                key="demo",
                display_name="Demo",
                status="ok",
                url=self.UNDATED,
                file_path=pdf,
                file_type="pdf",
            )
            previous = {
                "url": self.LAST_WEEK,
                "last_pdf_week": "2026-11-01",
                "last_pdf_sha256": sha256(pdf.read_bytes()).hexdigest(),
            }
            with patch("harvester.bulletin_freshness._parish_status_row", return_value=previous):
                verdict = freshness_verdict_for_ok_result(result, self.TARGET)
                self.assertEqual(verdict.reason, "unchanged_pdf_from_prior_week")
                self.assertEqual(verdict.status, "stale")

                previous["last_pdf_week"] = self.TARGET.isoformat()
                verdict = freshness_verdict_for_ok_result(result, self.TARGET)
                self.assertNotEqual(verdict.status, "stale")

    def test_reexported_undated_pdf_with_identical_text_is_stale(self) -> None:
        from harvester.bulletin_freshness import pdf_sha256, pdf_text_sha256

        with tempfile.TemporaryDirectory() as tmp:
            original = Path(tmp) / "original.pdf"
            reexported = Path(tmp) / "new.pdf"
            lines = ["Please pray with us for the intentions of our parish community."] * 5
            self._write_pdf(original, *lines)
            self._write_pdf(reexported, *lines, size=8192)
            self.assertNotEqual(pdf_sha256(original), pdf_sha256(reexported))
            digest = pdf_text_sha256(original)
            self.assertIsNotNone(digest)
            result = FetchResult(
                key="demo", display_name="Demo", status="ok", url=self.UNDATED,
                file_path=reexported, file_type="pdf",
            )
            previous = {
                "url": self.LAST_WEEK,
                "last_pdf_week": "2026-11-01",
                "last_pdf_sha256": pdf_sha256(original),
                "last_pdf_text_sha256": digest,
            }
            with patch("harvester.bulletin_freshness._parish_status_row", return_value=previous):
                verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertEqual(verdict.status, "stale")
            self.assertEqual(verdict.reason, "unchanged_pdf_text_from_prior_week")

    def test_url_changed_all_saints_heading_stays_first_november(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "changed-url-allsaints.pdf"
            self._write_pdf(
                pdf,
                "FEAST OF ALL SAINTS 1st November 2026 Vol. 41. No.45",
                "Sunday 8th November Caheragh Old Cemetery after 11.15am Mass.",
            )
            result = FetchResult(
                key="changed-url-allsaints",
                display_name="Demo",
                status="ok",
                url=self.UNDATED,
                file_path=pdf,
                file_type="pdf",
            )
            with patch(
                "harvester.bulletin_freshness.previous_harvest_url",
                return_value=self.LAST_WEEK,
            ), patch(
                "harvester.bulletin_freshness.previous_harvest_file_bytes",
                return_value=None,
            ):
                verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertEqual(verdict.status, "stale")
            self.assertEqual(verdict.extracted_date, date(2026, 11, 1))
            self.assertNotEqual(verdict.extracted_date, self.TARGET)

    def test_same_dated_url_size_increase_preserves_previous_week_verdict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "reuploaded.pdf"
            self._write_pdf(pdf, "Aifrinn na Seachtaine", size=500 * 1024)
            result = FetchResult(
                key="dated-reupload",
                display_name="Demo",
                status="ok",
                url=self.LAST_WEEK,
                file_path=pdf,
                file_type="pdf",
            )
            with patch(
                "harvester.bulletin_freshness.previous_harvest_url",
                return_value=self.LAST_WEEK,
            ), patch(
                "harvester.bulletin_freshness.previous_harvest_file_bytes",
                return_value=400 * 1024,
            ):
                verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertEqual(verdict.status, "stale")
            self.assertEqual(verdict.extracted_date, date(2026, 11, 1))

    def test_same_url_size_up_blank_heading_is_not_stale_and_not_eighth_november(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "size-up-blank.pdf"
            self._write_pdf(pdf, "Aifrinn na Seachtaine", size=500 * 1024)
            result = FetchResult(
                key="size-up-blank",
                display_name="Demo",
                status="ok",
                url=self.PERMANENT,
                file_path=pdf,
                file_type="pdf",
            )
            with patch(
                "harvester.bulletin_freshness.previous_harvest_url",
                return_value=self.PERMANENT,
            ), patch(
                "harvester.bulletin_freshness.previous_harvest_file_bytes",
                return_value=400 * 1024,
            ):
                verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertNotEqual(verdict.status, "stale")
            self.assertNotEqual(verdict.extracted_date, self.TARGET)
            self.assertIsNone(verdict.extracted_date)

    def test_same_url_same_kb_all_saints_stays_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "same-kb-allsaints.pdf"
            self._write_pdf(
                pdf,
                "FEAST OF ALL SAINTS 1st November 2026 Vol. 41. No.45",
                size=400 * 1024,
            )
            result = FetchResult(
                key="same-kb-allsaints",
                display_name="Demo",
                status="ok",
                url=self.PERMANENT,
                file_path=pdf,
                file_type="pdf",
            )
            with patch(
                "harvester.bulletin_freshness.previous_harvest_url",
                return_value=self.PERMANENT,
            ), patch(
                "harvester.bulletin_freshness.previous_harvest_file_bytes",
                return_value=400 * 1024,
            ):
                verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertEqual(verdict.status, "stale")
            self.assertEqual(verdict.extracted_date, date(2026, 11, 1))
            self.assertNotEqual(verdict.extracted_date, self.TARGET)

    def test_same_url_size_up_all_saints_still_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "size-up-allsaints.pdf"
            self._write_pdf(
                pdf,
                "FEAST OF ALL SAINTS 1st November 2026 Vol. 41. No.45",
                size=500 * 1024,
            )
            result = FetchResult(
                key="size-up-allsaints",
                display_name="Demo",
                status="ok",
                url=self.PERMANENT,
                file_path=pdf,
                file_type="pdf",
            )
            with patch(
                "harvester.bulletin_freshness.previous_harvest_url",
                return_value=self.PERMANENT,
            ), patch(
                "harvester.bulletin_freshness.previous_harvest_file_bytes",
                return_value=400 * 1024,
            ):
                verdict = freshness_verdict_for_ok_result(result, self.TARGET)
            self.assertEqual(verdict.status, "stale")
            self.assertEqual(verdict.extracted_date, date(2026, 11, 1))
            self.assertNotEqual(verdict.extracted_date, self.TARGET)


if __name__ == "__main__":
    unittest.main()


class RangeCoveringTargetTests(unittest.TestCase):
    """07/12/2026: range bulletins dated by their last day are this week's."""

    def test_ranges(self):
        from harvester.bulletin_freshness import range_covering_target
        target = date(2026, 12, 6)
        yes = [
            "https://kincasslagh.ie/app/uploads/2026/12/Nesletter-4th-12th-Dec.pdf",
            "Kincasslagh Parish Newsletter, 4th – 12th Dec",
            "Parish Bulletin 6 &amp; 13 December 2026",
            "newsletter-5th-6th-december-2026",
            "30th November to 7th December",
        ]
        no = [
            "Newsletter-6-December-2026-1.pdf",
            "29 Nov - 5 Dec 2026",
            "7th-13th December",
            "1st - 28th December 2026",
            "https://x.ie/wp-content/uploads/2026/12/Bulletin-2026-12-12.pdf",
        ]
        for text in yes:
            self.assertTrue(range_covering_target(text, target), text)
        for text in no:
            self.assertFalse(range_covering_target(text, target), text)

    def test_year_turn(self):
        from harvester.bulletin_freshness import range_covering_target
        self.assertTrue(range_covering_target("27th Dec - 3rd Jan", date(2026, 12, 27)))
        self.assertTrue(range_covering_target("27th Dec - 3rd Jan", date(2027, 1, 3)))


class MidweekAheadRuleTests(unittest.TestCase):
    """Mon-Wed pickups reject a paper dated for the coming Sunday."""

    def test_coming_sunday_waits_for_its_harvest_in_every_mode(self):
        import os
        from datetime import date
        from unittest import mock
        from harvester.bulletin_freshness import verdict_for_extracted_date

        target = date(2026, 12, 6)
        coming = date(2026, 12, 13)
        with mock.patch.dict(os.environ, {"PP_MIDWEEK_PICKUP": ""}):
            self.assertEqual(verdict_for_extracted_date(coming, target).status, "stale")
            self.assertEqual(verdict_for_extracted_date(coming, coming).status, "fresh")
        with mock.patch.dict(os.environ, {"PP_MIDWEEK_PICKUP": "1"}):
            self.assertEqual(verdict_for_extracted_date(coming, target).status, "stale")
            self.assertEqual(verdict_for_extracted_date(date(2026, 12, 9), target).status, "fresh")
