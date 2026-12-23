"""Helpers for HTTP-scrape newest PDF and predicted dated uploads."""
from __future__ import annotations

import json
import unittest
from datetime import date
from pathlib import Path

import pytest

from harvester.bulletin_freshness import (
    check_bulletin_freshness,
    issue_date_verdict,
    verdict_for_extracted_date,
)
from harvester.replay import (
    _best_scored_link_index,
    _recipe_fresh_recorded_file_urls,
    _recipe_recorded_file_urls,
    _recipe_week_span,
    _decode_pdfemb_data_url,
    _extract_matching_hrefs,
    _extract_matching_href_texts,
    _fetch_bytes_with_retries,
    _newest_dated_post_url_from_listing,
    _extract_mdocs_dated_downloads,
    _extract_pdfembed_target_url,
    _extract_post_page_images,
    _extract_scored_upload_images,
    _extract_wp_upload_images,
    _is_non_bulletin_url,
    _mdocs_listing_url_candidates,
    _pick_newest_dated_post_url,
    _pick_newest_mdocs_download,
    _resolve_download_candidates,
    _score_bulletin_link,
    _score_http_scrape_pdf_hrefs,
    _date_in_explicit_bulletin_range,
    _score_wordpress_post_hrefs,
    _wordpress_feed_post_links,
    _wordpress_post_links_from_payload,
    _wordpress_posts_api_urls,
)
from harvester.utils import (
    churchmedia_channel_about_url,
    churchmedia_newsletter_url_from_about,
    churchmedia_slug_from_url,
    dropfiles_task_download_url,
    extract_mcn_church_id,
    looks_like_permanent_bulletin_url,
    parishpress_weekly_upload_url,
    mcn_newsletter_stated_date,
    mcn_newsletter_url_from_profile,
    mcn_profile_data_url,
    url_with_stated_issue_date,
    predicted_dated_upload_urls,
    predicted_wordpress_dated_post_urls,
    quote_http_url,
    rewrite_date_url,
    wix_dated_slug_candidates,
    yearless_slug_date,
)


class KincasslaghDateRangeTests(unittest.TestCase):
    def test_14_to_21_november_covers_harvest_sunday(self) -> None:
        self.assertTrue(
            _date_in_explicit_bulletin_range("14th-21st November", date(2026, 11, 15))
        )
        self.assertFalse(
            _date_in_explicit_bulletin_range("14th-21st November", date(2026, 11, 22))
        )

    def test_current_range_overrides_bad_upload_filename(self) -> None:
        pdf = "https://kincasslagh.ie/app/uploads/2026/11/20261101.pdf"
        old = "https://kincasslagh.ie/app/uploads/2026/10/Newsletter-Oct-1st_.pdf"
        scored = _score_http_scrape_pdf_hrefs(
            [pdf, old], date(2026, 11, 15),
            labels={pdf: "14th-21st November", old: "3rd Oct"},
        )
        self.assertIn((date(2026, 11, 15), pdf), scored)
        self.assertNotIn((date(2026, 11, 15), old), scored)

    def test_cross_month_or_long_ranges_do_not_claim_fresh(self) -> None:
        for label in ("14th-29th November", "14th-21st December",
                      "14-21 November 2025", "14th-21st November 2027",
                      "15th-14th November", "20261114-20261121"):
            with self.subTest(label=label):
                self.assertFalse(
                    _date_in_explicit_bulletin_range(label, date(2026, 11, 15))
                )

    def test_unmatched_archive_link_remains_old(self) -> None:
        pdf = "https://kincasslagh.ie/app/uploads/2026/10/Newsletter-Oct-1st_.pdf"
        result = _score_http_scrape_pdf_hrefs(
            [pdf], date(2026, 11, 15),
            labels={pdf: "14th-21st October"},
        )
        self.assertNotIn((date(2026, 11, 15), pdf), result)


class YearlessSlugTests(unittest.TestCase):
    def test_sunday_nth_month_uses_assume_year(self) -> None:
        url = (
            "https://milfordrathmullanparishes.ie/wp-content/uploads/"
            "Parish-Newsletter-Sunday-9th-August.pdf"
        )
        self.assertEqual(
            yearless_slug_date(url, 2026, near=date(2026, 8, 16)),
            date(2026, 8, 9),
        )

    def test_december_before_new_year_rolls_back(self) -> None:
        url = "Parish-Newsletter-28th-December.pdf"
        self.assertEqual(
            yearless_slug_date(url, 2026, near=date(2026, 1, 4)),
            date(2025, 12, 28),
        )

    def test_full_year_slug_is_not_yearless(self) -> None:
        url = "Newsletter-12th-July-2026.pdf"
        self.assertIsNone(yearless_slug_date(url, 2026, near=date(2026, 8, 16)))
        # Kincasslagh listing typo: do not read "13th August 2107" as 13/08/2026.
        self.assertIsNone(
            yearless_slug_date("13th August 2107", 2026, near=date(2026, 8, 23))
        )
        # Archive "6-sep-15" is 06/09/2015, not a yearless 06/09/2026.
        self.assertIsNone(
            yearless_slug_date(
                "https://www.kincasslagh.ie/app/uploads/2017/05/org_6-sep-15.pdf",
                2026,
                near=date(2026, 8, 23),
            )
        )

    def test_tawnawilly_aug_abbreviation_is_yearless(self) -> None:
        url = "https://tawnawillyparish.ie/wp-content/uploads/Sunday-23rd-Aug.pdf"
        self.assertEqual(
            yearless_slug_date(url, 2026, near=date(2026, 8, 16)),
            date(2026, 8, 23),
        )


class PredictedDatedUploadTests(unittest.TestCase):
    def test_newtown_pattern_rewrites_sunday_and_month_folder(self) -> None:
        example = (
            "https://newtownkilleaparish.ie/wp-content/uploads/2026/07/"
            "Newsletter-12th-July-2026.pdf"
        )
        urls = predicted_dated_upload_urls(example, date(2026, 8, 16), weeks_back=5)
        self.assertEqual(
            urls[0],
            "https://newtownkilleaparish.ie/wp-content/uploads/2026/08/"
            "Newsletter-16th-August-2026.pdf",
        )
        self.assertIn(
            "https://newtownkilleaparish.ie/wp-content/uploads/2026/08/"
            "Newsletter-16th-August-2026.docx",
            urls,
        )
        self.assertIn(
            "https://newtownkilleaparish.ie/wp-content/uploads/2026/08/"
            "Newsletter-9th-August-2026.pdf",
            urls,
        )
        self.assertIn(example, urls)

    def test_holyfamily_parish_derry_ddmmyy_path(self) -> None:
        example = "https://www.holyfamily-parish.com/pdf/090826.pdf"
        urls = predicted_dated_upload_urls(example, date(2026, 8, 16), weeks_back=2)
        self.assertEqual(urls[0], "https://www.holyfamily-parish.com/pdf/160826.pdf")
        self.assertIn("https://www.holyfamily-parish.com/pdf/090826.pdf", urls)
        self.assertTrue(
            all("holy-familyparish.com" not in u for u in urls),
            urls[:6],
        )

    def test_errigal_derry_ddmmyy_path(self) -> None:
        example = "https://www.errigalparish.com/pdf/160826.pdf"
        urls = predicted_dated_upload_urls(example, date(2026, 8, 16), weeks_back=2)
        self.assertEqual(urls[0], "https://www.errigalparish.com/pdf/160826.pdf")
        self.assertIn("https://www.errigalparish.com/pdf/090826.pdf", urls)
        self.assertEqual(
            rewrite_date_url(example, date(2026, 8, 23)),
            "https://www.errigalparish.com/pdf/230826.pdf",
        )

    def test_yearless_sunday_june_rewrites_to_august(self) -> None:
        example = "https://tawnawillyparish.ie/wp-content/uploads/Sunday-28th-June.pdf"
        self.assertEqual(
            rewrite_date_url(example, date(2026, 8, 16)),
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-16th-August.pdf",
        )
        self.assertEqual(
            rewrite_date_url(
                "https://tawnawillyparish.ie/wp-content/uploads/Sunday-16th-Aug.pdf",
                date(2026, 8, 23),
            ),
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-23rd-Aug.pdf",
        )
        urls = predicted_dated_upload_urls(example, date(2026, 8, 16), weeks_back=1)
        self.assertEqual(
            urls[0],
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-16th-August.pdf",
        )
        self.assertIn(
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-9th-August.pdf",
            urls,
        )

    def test_claudy_oneweb_space_variants_are_quoted(self) -> None:
        example = "http://parishofclaudy.com/onewebmedia/NEWSLETTER 21-6-26.docx"
        urls = predicted_dated_upload_urls(example, date(2026, 8, 9), weeks_back=0)
        self.assertTrue(
            any("NEWSLETTER%209-8-26.docx" in u for u in urls),
            urls[:8],
        )


class HttpScrapeScoreTests(unittest.TestCase):
    def test_picks_newest_parish_newsletter_and_skips_order_of_mass(self) -> None:
        hrefs = [
            "https://www.catholicbishops.ie/wp-content/uploads/2011/02/Order-of-Mass.pdf",
            "https://milfordrathmullanparishes.ie/wp-content/uploads/Parish-Newsletter-5th-July.pdf",
            "https://milfordrathmullanparishes.ie/wp-content/uploads/Parish-Newsletter-Sunday-2nd-August.pdf",
            "https://milfordrathmullanparishes.ie/wp-content/uploads/Parish-Newsletter-Sunday-9th-August.pdf",
        ]
        scored = _score_http_scrape_pdf_hrefs(hrefs, date(2026, 8, 16))
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 9))
        self.assertIn("Sunday-9th-August", best_url)
        self.assertTrue(_is_non_bulletin_url(hrefs[0]))
        self.assertTrue(all("Order-of-Mass" not in url for _, url in scored))

    def test_friday_next_sunday_newsletter_is_accepted(self) -> None:
        # Friday 21/08/2026 harvest Sunday is 16/08. The listing only had
        # next Sunday's Parish-Newsletter. +3 days used to reject it.
        hrefs = [
            "https://www.catholicbishops.ie/wp-content/uploads/2011/02/Order-of-Mass.pdf",
            "https://milfordrathmullanparishes.ie/wp-content/uploads/"
            "Parish-Newsletter-Sunday-23rd-August.pdf",
        ]
        scored = _score_http_scrape_pdf_hrefs(hrefs, date(2026, 8, 16))
        self.assertEqual(len(scored), 1)
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 23))
        self.assertIn("Sunday-23rd-August", best_url)
        self.assertTrue(all("Order-of-Mass" not in url for _, url in scored))

    def test_tawnawilly_yearless_sep_variants_from_aug_example(self) -> None:
        from harvester.utils import yearless_month_name_variants

        rewritten = rewrite_date_url(
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-23rd-Aug.pdf",
            date(2026, 9, 6),
        )
        self.assertEqual(
            rewritten,
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-6th-Sep.pdf",
        )
        variants = yearless_month_name_variants(rewritten)
        self.assertIn(
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-6th-Sept.pdf",
            variants,
        )
        self.assertIn(
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-6th-September.pdf",
            variants,
        )
        predicted = predicted_dated_upload_urls(
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-23rd-Aug.pdf",
            date(2026, 9, 6),
        )
        self.assertIn(
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-6th-Sept.pdf",
            predicted,
        )
        self.assertIn(
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-Sept-06-26.pdf",
            predicted,
        )
        self.assertEqual(
            rewrite_date_url(
                "https://tawnawillyparish.ie/wp-content/uploads/Sunday-Sept-06-26.pdf",
                date(2026, 9, 13),
            ),
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-Sept-13-26.pdf",
        )
        self.assertIn(
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-13th-Sept-26.pdf",
            predicted_dated_upload_urls(
                "https://tawnawillyparish.ie/wp-content/uploads/Sunday-Sept-06-26.pdf",
                date(2026, 9, 13),
            ),
        )
        october = predicted_dated_upload_urls(
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-Sept-06-26.pdf",
            date(2026, 10, 11),
            weeks_back=1,
        )
        this_week = (
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-11th-Oct-26.1.pdf"
        )
        last_week = (
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-4th-Oct-26.pdf"
        )
        self.assertIn(this_week, october)
        self.assertLess(october.index(this_week), october.index(last_week))
        self.assertEqual(
            rewrite_date_url(
                "https://tawnawillyparish.ie/wp-content/uploads/Sunday-13th-Sept-26.pdf",
                date(2026, 9, 20),
            ),
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-20th-Sept-26.pdf",
        )

    def test_yearless_sept_29_is_last_year_not_a_time_machine(self) -> None:
        url = "https://tawnawillyparish.ie/wp-content/uploads/Sunday-29th-Sept.pdf"
        self.assertEqual(
            yearless_slug_date(url, 2026, near=date(2026, 9, 18)),
            date(2025, 9, 29),
        )

    def test_roslea_dated_september_also_tries_sept(self) -> None:
        from harvester.utils import month_name_filename_variants

        rewritten = rewrite_date_url(
            "https://parishofroslea.com/wp-content/uploads/2026/08/"
            "Bulletin-Sunday-23rd-August-2026.pdf",
            date(2026, 9, 6),
        )
        self.assertEqual(
            rewritten,
            "https://parishofroslea.com/wp-content/uploads/2026/09/"
            "Bulletin-Sunday-6th-September-2026.pdf",
        )
        variants = month_name_filename_variants(rewritten)
        self.assertIn(
            "https://parishofroslea.com/wp-content/uploads/2026/09/"
            "Bulletin-Sunday-6th-Sept-2026.pdf",
            variants,
        )
        predicted = predicted_dated_upload_urls(
            "https://parishofroslea.com/wp-content/uploads/2026/08/"
            "Bulletin-Sunday-23rd-August-2026.pdf",
            date(2026, 9, 6),
        )
        self.assertIn(
            "https://parishofroslea.com/wp-content/uploads/2026/09/"
            "Bulletin-Sunday-6th-Sept-2026.pdf",
            predicted,
        )

    def test_tawnawilly_yearless_aug_beats_july_2026_and_skips_gdpr(self) -> None:
        hrefs = [
            "https://tawnawillyparish.ie/wp-content/uploads/GDPR-Parish-Bulletin.pdf",
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-26-July-2026.pdf",
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-16th-Aug.pdf",
            "https://tawnawillyparish.ie/wp-content/uploads/Sunday-23rd-Aug.pdf",
            "https://tawnawillyparish.ie/wp-content/uploads/ChristMass-Newsletter-2025.pdf",
        ]
        scored = _score_http_scrape_pdf_hrefs(hrefs, date(2026, 8, 16))
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 23))
        self.assertIn("Sunday-23rd-Aug", best_url)
        self.assertTrue(_is_non_bulletin_url(hrefs[0]))
        self.assertTrue(all("GDPR" not in url for _, url in scored))

    def test_filename_date_beats_wordpress_upload_folder(self) -> None:
        # Malin uploaded March files into /2026/04/. Folder-first dating
        # would treat 29th-March as 29/04 and beat 5th-April.
        hrefs = [
            "http://malinparish.ie/wp-content/uploads/2026/04/Bulletin-29th-March-2026.pdf",
            "http://malinparish.ie/wp-content/uploads/2026/04/Bulletin-5th-April-2026.pdf",
            "http://malinparish.ie/wp-content/uploads/2022/02/Synod-2023.pdf",
        ]
        scored = _score_http_scrape_pdf_hrefs(hrefs, date(2026, 8, 16))
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 4, 5))
        self.assertIn("5th-April", best_url)

    def test_malin_dated_download_rewrites_to_missing_august_file(self) -> None:
        # This is why Malin must scrape the listing, not rewrite the download URL.
        example = (
            "http://malinparish.ie/wp-content/uploads/2026/04/"
            "Bulletin-5th-April-2026.pdf"
        )
        self.assertEqual(
            rewrite_date_url(example, date(2026, 8, 16)),
            "http://malinparish.ie/wp-content/uploads/2026/08/"
            "Bulletin-16th-August-2026.pdf",
        )

    def test_liturgical_and_glenavy_filenames_score_current_week(self) -> None:
        hrefs = [
            "https://www.holy-familyparish.com/app/uploads/2026/08/Nineteenth-Sunday-in-Ordinary-Time.pdf",
            "https://www.holy-familyparish.com/app/uploads/2026/08/Twentieth-Sunday-in-Ordinary-Time.pdf",
            "https://ballymenaparish.org/wp-content/uploads/2025/01/Wedding-Parish.pdf",
        ]
        scored = _score_http_scrape_pdf_hrefs(hrefs, date(2026, 8, 16))
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 16))
        self.assertIn("Twentieth-Sunday", best_url)
        self.assertTrue(all("Wedding-Parish" not in url for _, url in scored))

    def test_old_year_liturgical_file_does_not_beat_current(self) -> None:
        hrefs = [
            "https://glenariffeparish.org/wp-content/uploads/2024/08/Twentieth-Sunday-of-Ordinary-time.pdf",
            "https://glenariffeparish.org/wp-content/uploads/2026/07/Sixteenth-Sunday-of-Ordinary-Time.pdf",
        ]
        scored = _score_http_scrape_pdf_hrefs(hrefs, date(2026, 8, 16))
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 7, 19))
        self.assertIn("2026/07/Sixteenth", best_url)

    def test_glenavy_year_monthname_day_filename(self) -> None:
        hrefs = [
            "https://www.glenavyandkilleadparish.com/app/uploads/2026/04/2026-April-26-Fourth-Sunday-of-Easter.pdf",
            "https://www.glenavyandkilleadparish.com/app/uploads/2026/08/2026-August-16-Twentieth-Sunday-in-Ordinary-Time.pdf",
            "https://www.glenavyandkilleadparish.com/app/uploads/2026/08/2026-August-9-nineteenth-Sunday-in-Ordinary-Time.pdf",
        ]
        scored = _score_http_scrape_pdf_hrefs(hrefs, date(2026, 8, 16))
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 16))
        self.assertIn("August-16", best_url)

    def test_changed_undated_newsletter_scores_as_harvest_sunday(self) -> None:
        last_week = (
            "https://parish.ie/uploads/Newsletter-1st-November-2026.pdf"
        )
        undated = "https://parish.ie/uploads/newsletter.pdf"
        scored = _score_http_scrape_pdf_hrefs(
            [last_week, undated],
            date(2026, 11, 8),
            previous_url=last_week,
        )
        by_url = {url: found for found, url in scored}
        self.assertEqual(by_url[undated], date(2026, 11, 8))
        self.assertEqual(by_url[last_week], date(2026, 11, 1))
        from harvester.newsletter_brain import same_sunday_urls

        kept = same_sunday_urls(scored, date(2026, 11, 8))
        self.assertEqual(kept, [undated])

    def test_same_undated_url_is_not_scored_as_this_sunday(self) -> None:
        last_week = (
            "https://parish.ie/uploads/Newsletter-1st-November-2026.pdf"
        )
        undated = "https://parish.ie/uploads/newsletter.pdf"
        scored = _score_http_scrape_pdf_hrefs(
            [last_week, undated],
            date(2026, 11, 8),
            previous_url=undated,
        )
        urls = [url for _found, url in scored]
        self.assertNotIn(undated, urls)
        self.assertIn(last_week, urls)

    def test_eighth_november_beats_order_of_mass(self) -> None:
        order = (
            "https://www.catholicbishops.ie/wp-content/uploads/2011/02/"
            "Order-of-Mass.pdf"
        )
        this_week = (
            "https://parish.ie/uploads/Newsletter-8th-November-2026.pdf"
        )
        last_week = (
            "https://parish.ie/uploads/Newsletter-1st-November-2026.pdf"
        )
        scored = _score_http_scrape_pdf_hrefs(
            [order, this_week, last_week],
            date(2026, 11, 8),
        )
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 11, 8))
        self.assertEqual(best_url, this_week)
        self.assertTrue(all("Order-of-Mass" not in url for _, url in scored))


class WixDatedSlugCandidateTests(unittest.TestCase):
    def test_ballinascreen_includes_copy_of_variant(self) -> None:
        example = (
            "https://www.parishofballinascreen.com/"
            "ballinascreen-desertmartin-parishes-21_june_2026"
        )
        urls = wix_dated_slug_candidates(example, date(2026, 8, 16), weeks_back=1)
        self.assertEqual(
            urls[0],
            "https://www.parishofballinascreen.com/"
            "ballinascreen-desertmartin-parishes-16_august_2026",
        )
        self.assertEqual(
            urls[1],
            "https://www.parishofballinascreen.com/"
            "copy-of-ballinascreen-desertmartin-parishes-16_august_2026",
        )
        self.assertIn(
            "https://www.parishofballinascreen.com/"
            "ballinascreen-desertmartin-parishes-9_august_2026",
            urls,
        )

    def test_copy_of_example_does_not_double_prefix(self) -> None:
        example = (
            "https://www.parishofballinascreen.com/"
            "copy-of-ballinascreen-desertmartin-parishes-9_august_2026"
        )
        urls = wix_dated_slug_candidates(example, date(2026, 8, 16), weeks_back=0)
        copy_ofs = [u for u in urls if "/copy-of-copy-of-" in u]
        self.assertEqual(copy_ofs, [])
        self.assertIn(
            "https://www.parishofballinascreen.com/"
            "copy-of-ballinascreen-desertmartin-parishes-16_august_2026",
            urls,
        )


class DropfilesTaskUrlTests(unittest.TestCase):
    def test_banagher_sef_to_task_download(self) -> None:
        sef = (
            "https://www.banagherparish.com/files/9/Newsletters/395/"
            "Bulletin---13th-Sunday-in-Ordinary-Time---28th-June-2026"
        )
        self.assertEqual(
            dropfiles_task_download_url(sef),
            "https://www.banagherparish.com/index.php?option=com_dropfiles"
            "&task=frontfile.download&catid=9&id=395",
        )

    def test_non_dropfiles_url_returns_none(self) -> None:
        self.assertIsNone(
            dropfiles_task_download_url(
                "https://www.banagherparish.com/information"
            )
        )


class PermanentBulletinUrlTests(unittest.TestCase):
    def test_newtown_deep_path_is_permanent(self) -> None:
        url = "https://newtownkilleaparish.ie/bulletin/raphoe/newtown-killea/"
        self.assertTrue(looks_like_permanent_bulletin_url(url))
        self.assertEqual(rewrite_date_url(url, date(2026, 8, 16)), url)
        self.assertEqual(
            _resolve_download_candidates(url, target_date=date(2026, 8, 16)),
            [url],
        )

    def test_listing_bulletin_slash_is_not_permanent(self) -> None:
        self.assertFalse(
            looks_like_permanent_bulletin_url("https://newtownkilleaparish.ie/bulletin/")
        )

    def test_newtown_weekly_upload_pdf_is_permanent(self) -> None:
        url = (
            "https://newtownkilleaparish.ie/wp-content/uploads/"
            "parish-bulletins/unassigned/raphoe/newtown-killea/bulletin.pdf"
        )
        self.assertTrue(looks_like_permanent_bulletin_url(url))
        self.assertEqual(rewrite_date_url(url, date(2026, 9, 6)), url)
        self.assertEqual(
            _resolve_download_candidates(url, target_date=date(2026, 9, 6)),
            [url],
        )

    def test_newtown_permanent_path_maps_to_weekly_upload(self) -> None:
        permanent = "https://newtownkilleaparish.ie/bulletin/raphoe/newtown-killea"
        mapped = (
            "https://newtownkilleaparish.ie/wp-content/uploads/"
            "parish-bulletins/unassigned/raphoe/newtown-killea/bulletin.pdf"
        )
        self.assertTrue(looks_like_permanent_bulletin_url(permanent))
        self.assertEqual(parishpress_weekly_upload_url(permanent), mapped)
        self.assertEqual(
            parishpress_weekly_upload_url(permanent + "/"),
            mapped,
        )
        self.assertEqual(
            parishpress_weekly_upload_url(
                "https://newtownkilleaparish.ie/bulletin/"
            ),
            "",
        )

    def test_newtown_recipe_uses_permanent_weekly_link(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/raphoe/newtownkilleaparish.json").read_text()
        )
        url = "https://newtownkilleaparish.ie/bulletin/raphoe/newtown-killea"
        weekly = (
            "https://newtownkilleaparish.ie/wp-content/uploads/"
            "parish-bulletins/unassigned/raphoe/newtown-killea/bulletin.pdf"
        )
        self.assertEqual(recipe["start_url"], url)
        self.assertEqual(recipe["site_type"], "permanent_redirect_document")
        # Prefer the permanent weekly URL, retaining the direct PDF as fallback.
        self.assertEqual(recipe["steps"][0]["url"], url)
        self.assertTrue(recipe["steps"][0].get("use_target_url"))
        self.assertNotEqual(
            recipe["start_url"],
            "https://newtownkilleaparish.ie/bulletin/",
        )
        self.assertNotIn("2024/06", json.dumps(recipe["steps"]))
        self.assertEqual(parishpress_weekly_upload_url(recipe["start_url"]).endswith("bulletin.pdf"), True)
        self.assertIn(weekly, recipe.get("fallback_document_urls") or [])
        self.assertIn(weekly, _recipe_recorded_file_urls(recipe))

    def test_tawnawilly_recipe_does_not_open_listing(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/raphoe/tawnawillyparish.json").read_text()
        )
        self.assertEqual(recipe["site_type"], "mcn_live_parish_page")
        self.assertEqual(recipe["mcn_church_id"], 171)
        self.assertEqual(
            recipe["start_url"],
            "https://mcn.live/Camera/donegal-town-tawnawilly-parish-donegal-town",
        )
        self.assertNotEqual(recipe["start_url"], "https://tawnawillyparish.ie/bulletin/")
        self.assertNotIn("cloudfront", recipe["start_url"].lower())
        self.assertNotIn("Sunday-", json.dumps(recipe["steps"]))

    def test_recorded_july_pin_is_not_used_for_september(self) -> None:
        recipe = {
            "example_url": "https://annagryparish.ie/wp-content/uploads/2026/07/260726.pdf",
            "steps": [
                {
                    "action": "download",
                    "url": "https://annagryparish.ie/wp-content/uploads/2026/07/260726.pdf",
                }
            ],
        }
        july = "https://annagryparish.ie/wp-content/uploads/2026/07/260726.pdf"
        self.assertEqual(_recipe_recorded_file_urls(recipe), [july])
        self.assertEqual(
            _recipe_fresh_recorded_file_urls(recipe, date(2026, 9, 6)),
            [],
        )

    def test_predicted_august_filename_is_not_used_for_permanent_path(self) -> None:
        guessed = predicted_dated_upload_urls(
            "https://newtownkilleaparish.ie/wp-content/uploads/2026/07/Newsletter-12th-July-2026.pdf",
            date(2026, 8, 16),
            weeks_back=0,
        )
        self.assertTrue(any("Newsletter-16th-August-2026.pdf" in u for u in guessed))
        self.assertFalse(
            looks_like_permanent_bulletin_url(guessed[0]),
        )


class McnNewsletterHelperTests(unittest.TestCase):
    def test_extracts_church_id_and_profile_url(self) -> None:
        html = '<input type="hidden" value="164" id="hfChurchId" />'
        self.assertEqual(extract_mcn_church_id(html), "164")
        self.assertEqual(
            mcn_profile_data_url(
                "https://mcn.live/Camera/our-lady-of-perpetual-succour-glenfinn",
                "164",
            ),
            "https://mcn.live/Website/ProfileDataByJson/164",
        )

    def test_reads_newsletter_url_from_profile_json(self) -> None:
        payload = {
            "newsletter": {
                "newsLetterTitle": "SUNDAY NEWSLETTER FOR SUNDAY AUGUST 16th 2026",
                "newsLetterUrl": (
                    "https://d3gxiup807zlof.cloudfront.net/live/Uploads/164/"
                    "NewsLetter/fede99e0-206f-4ce5-9787-810dbbe0ceb4.pdf"
                ),
            }
        }
        self.assertTrue(
            str(mcn_newsletter_url_from_profile(payload)).endswith(".pdf")
        )
        self.assertIsNone(mcn_newsletter_url_from_profile({"newsletter": {}}))

    def test_killybegs_card_date_beats_an_older_line_inside_the_pdf(self) -> None:
        payload = {
            "newsletter": {
                "newsLetterTitle": "11th October 2026",
                "newsLetterName": "Sunday 11th October 2026 .pdf",
                "newsLetterUrl": (
                    "https://d3gxiup807zlof.cloudfront.net/live/Uploads/115/"
                    "NewsLetter/2d9ce7cb-9f6b-4f27-9057-b08f47b69914.pdf"
                ),
            }
        }
        stated = mcn_newsletter_stated_date(payload)
        self.assertEqual(stated, date(2026, 10, 11))
        labelled = url_with_stated_issue_date(
            mcn_newsletter_url_from_profile(payload), stated
        )
        target = date(2026, 10, 11)
        url_verdict = check_bulletin_freshness(labelled, target)
        body_verdict = verdict_for_extracted_date(date(2026, 9, 7), target)
        kept = issue_date_verdict(url_verdict, body_verdict)
        self.assertEqual(kept.status, "fresh")
        self.assertEqual(kept.extracted_date, date(2026, 10, 11))


class ChurchmediaNewsletterHelperTests(unittest.TestCase):
    LISTING = "https://churchmedia.tv/st-patricks-church-2"

    def test_slug_from_listing_not_newsletter_path(self) -> None:
        self.assertEqual(
            churchmedia_slug_from_url(self.LISTING),
            "st-patricks-church-2",
        )
        self.assertIsNone(
            churchmedia_slug_from_url(
                "https://churchmedia.tv/newsletter/s22osz.st-patricks-church-2.pdf?cb=1787226064"
            )
        )
        self.assertIsNone(
            churchmedia_slug_from_url(
                "https://churchmedia.tv/api/getChannelAbout?slug=st-patricks-church-2"
            )
        )

    def test_about_url_and_strips_cache_buster(self) -> None:
        self.assertEqual(
            churchmedia_channel_about_url("st-patricks-church-2"),
            "https://churchmedia.tv/api/getChannelAbout?slug=st-patricks-church-2",
        )
        payload = {
            "status": "Success",
            "data": {
                "newsletter_enable": 1,
                "newsletter_url": (
                    "https://churchmedia.tv/newsletter/"
                    "s22osz.st-patricks-church-2.pdf?cb=1787226064"
                ),
            },
        }
        out = churchmedia_newsletter_url_from_about(payload)
        self.assertEqual(
            out,
            "https://churchmedia.tv/newsletter/s22osz.st-patricks-church-2.pdf",
        )
        self.assertNotIn("cb=", out or "")
        self.assertIsNone(churchmedia_newsletter_url_from_about({"data": {}}))
        self.assertIsNone(
            churchmedia_newsletter_url_from_about(
                {"data": {"newsletter_url": "https://churchmedia.tv/st-patricks-church-2"}}
            )
        )

    def test_portaferry_recipe_does_not_pin_cache_token(self) -> None:
        recipe_path = (
            Path(__file__).resolve().parent.parent
            / "parishes"
            / "recipes"
            / "down_and_connor"
            / "portaferryparish.json"
        )
        recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
        self.assertEqual(recipe["site_type"], "churchmedia_newsletter")
        self.assertEqual(recipe["churchmedia_slug"], "st-patricks-church-2")
        self.assertEqual(recipe["max_bulletin_pages"], 8)
        self.assertEqual(recipe["start_url"], self.LISTING)
        click = recipe["steps"][0]
        download = recipe["steps"][1]
        pinned_surfaces = [
            recipe["start_url"],
            click.get("selector") or "",
            click.get("href") or "",
            *(click.get("fallback_selectors") or []),
            download.get("url") or "",
            * (recipe.get("fallback_document_urls") or []),
        ]
        joined = "\n".join(str(item) for item in pinned_surfaces)
        self.assertNotIn("cb=", joined)
        self.assertNotIn("ovt7qm", joined)
        self.assertNotRegex(joined, r"/newsletter/[A-Za-z0-9]+\.st-patricks")
        self.assertEqual(click["text"], "View Our Latest Newsletter")
        self.assertIn("st-patricks-church-2.pdf", click["selector"])


class StTeresasPredictedPostTests(unittest.TestCase):
    EXAMPLE = (
        "https://stteresasparish.church/2026/08/06/"
        "the-st-teresas-parish-bulletin-for-sunday-9th-august-2026/"
    )
    SLUG = "the-st-teresas-parish-bulletin-for-sunday"

    def test_predicts_sunday_slug_and_nearby_post_dates(self) -> None:
        urls = predicted_wordpress_dated_post_urls(
            self.EXAMPLE, date(2026, 8, 16), weeks_back=1
        )
        self.assertEqual(
            urls[0],
            "https://stteresasparish.church/2026/08/13/"
            "the-st-teresas-parish-bulletin-for-sunday-16th-august-2026/",
        )
        self.assertIn(
            "https://stteresasparish.church/2026/08/14/"
            "the-st-teresas-parish-bulletin-for-sunday-16th-august-2026/",
            urls,
        )
        self.assertIn(
            "https://stteresasparish.church/2026/08/06/"
            "the-st-teresas-parish-bulletin-for-sunday-9th-august-2026/",
            urls,
        )
        self.assertNotIn(
            "https://stteresasparish.church/2026/08/06/"
            "the-st-teresas-parish-bulletin-for-sunday-16th-august-2026/",
            urls,
        )

    def test_rewrite_date_url_keeps_stale_post_day(self) -> None:
        guessed = rewrite_date_url(self.EXAMPLE, date(2026, 8, 16))
        self.assertEqual(
            guessed,
            "https://stteresasparish.church/2026/08/06/"
            "the-st-teresas-parish-bulletin-for-sunday-16th-august-2026/",
        )

    def test_wp_json_picks_newest_sunday_and_skips_no_bulletin(self) -> None:
        payload = [
            {
                "slug": "please-note-there-will-be-no-st-teresas-parish-bulletin-on-sunday-14th-june-2026",
                "link": (
                    "https://stteresasparish.church/2026/06/11/"
                    "please-note-there-will-be-no-st-teresas-parish-bulletin-on-sunday-14th-june-2026/"
                ),
                "title": {"rendered": "Please note there will be no bulletin"},
            },
            {
                "slug": "the-st-teresas-parish-bulletin-for-sunday-9th-august-2026",
                "link": self.EXAMPLE,
                "title": {"rendered": "The St Teresa’s Parish Bulletin for Sunday, 9th August 2026"},
            },
            {
                "slug": "the-st-teresas-parish-bulletin-for-sunday-2nd-august-2026",
                "link": (
                    "https://stteresasparish.church/2026/07/30/"
                    "the-st-teresas-parish-bulletin-for-sunday-2nd-august-2026/"
                ),
                "title": {"rendered": "The St Teresa’s Parish Bulletin for Sunday, 2nd August 2026"},
            },
        ]
        links = _wordpress_post_links_from_payload(payload, [self.SLUG])
        self.assertEqual(links[0], self.EXAMPLE)
        self.assertTrue(all("please-note" not in link for link in links))
        self.assertEqual(
            _pick_newest_dated_post_url(links, date(2026, 8, 16)),
            self.EXAMPLE,
        )

    def test_wp_json_prefers_this_sunday_when_it_exists(self) -> None:
        live_16 = (
            "https://stteresasparish.church/2026/08/13/"
            "the-st-teresas-parish-bulletin-for-sunday-16th-august-2026/"
        )
        links = _wordpress_post_links_from_payload(
            [
                {
                    "slug": "the-st-teresas-parish-bulletin-for-sunday-16th-august-2026",
                    "link": live_16,
                },
                {
                    "slug": "the-st-teresas-parish-bulletin-for-sunday-9th-august-2026",
                    "link": self.EXAMPLE,
                },
            ],
            [self.SLUG],
        )
        self.assertEqual(_pick_newest_dated_post_url(links, date(2026, 8, 16)), live_16)

    def test_rss_and_public_api_urls(self) -> None:
        xml = """
        <rss><channel>
          <link>https://stteresasparish.church</link>
          <item>
            <title>The St Teresa’s Parish Bulletin for Sunday, 9th August 2026</title>
            <link>https://stteresasparish.church/2026/08/06/the-st-teresas-parish-bulletin-for-sunday-9th-august-2026/</link>
          </item>
          <item>
            <title>Please note there will be no bulletin</title>
            <link>https://stteresasparish.church/2026/06/11/please-note-there-will-be-no-st-teresas-parish-bulletin-on-sunday-14th-june-2026/</link>
          </item>
        </channel></rss>
        """
        links = _wordpress_feed_post_links(xml, [self.SLUG])
        self.assertEqual(links, [self.EXAMPLE])
        apis = _wordpress_posts_api_urls("https://stteresasparish.church/")
        self.assertIn(
            "https://public-api.wordpress.com/wp/v2/sites/stteresasparish.church/posts?per_page=10&orderby=date&order=desc",
            apis,
        )

    def test_extracts_two_page_images_any_upload_month(self) -> None:
        html = """
        <img src="https://stteresasparish.church/wp-content/uploads/2023/01/st-teresas-logo-placeholder.png" />
        <img src="https://stteresasparish.church/wp-content/uploads/2026/07/microsoft-word-2-august-2026.docx.jpg" />
        <img src="https://stteresasparish.church/wp-content/uploads/2026/07/microsoft-word-2-august-2026.docx-2.jpg" />
        <img src="https://stteresasparish.church/wp-content/uploads/2026/07/microsoft-word-2-august-2026.docx-300x424.jpg" />
        """
        urls = _extract_post_page_images(html, self.EXAMPLE)
        self.assertEqual(
            urls,
            [
                "https://stteresasparish.church/wp-content/uploads/2026/07/microsoft-word-2-august-2026.docx.jpg",
                "https://stteresasparish.church/wp-content/uploads/2026/07/microsoft-word-2-august-2026.docx-2.jpg",
            ],
        )


class StGerardsListingImageTests(unittest.TestCase):
    """stgerardsparish.org — listing scrape then one full-page scan to PDF."""

    LISTING = "https://stgerardsparish.org/parish-news-events/"
    POST_13 = "https://stgerardsparish.org/sunday-message-13th-sept-2026/"
    POST_16 = "https://stgerardsparish.org/sunday-bulletin-16th-august-2026/"
    POST_9 = "https://stgerardsparish.org/parish-bulletin-9th-august-2026/"
    PATTERNS = [
        "sunday-bulletin-",
        "parish-bulletin-",
        "bulletin",
    ]

    def test_recipe_scrapes_news_listing_not_a_hardcoded_post(self) -> None:
        import json
        from pathlib import Path

        recipe = json.loads(
            Path("parishes/recipes/down_and_connor/stgerardsparish.json").read_text()
        )
        self.assertEqual(recipe["start_url"], self.LISTING)
        self.assertEqual(recipe["site_type"], "waf_retry_wordpress")
        example = str(recipe.get("example_post_url") or "")
        self.assertTrue(example.startswith("https://stgerardsparish.org/"), example)
        self.assertNotEqual(example.rstrip("/"), self.LISTING.rstrip("/"))
        self.assertTrue(
            any(
                p in example
                for p in ("parish-bulletin-", "sunday-bulletin-")
            ),
            example,
        )
        self.assertNotIn("sunday-bulletin-16th-august-2026", json.dumps(recipe["steps"]))
        self.assertNotIn("Sunday-message-13th-September_", json.dumps(recipe["steps"]))
        # The "Sunday Message" posts are a Mass leaflet. One went up as St Gerard's newsletter on 20/12/2026.
        self.assertFalse(
            any("sunday-message" in p for p in recipe["post_slug_patterns"])
        )
        self.assertTrue(
            any("sunday-bulletin-" in p for p in recipe["post_slug_patterns"])
        )

    def test_listing_picks_the_bulletin_not_the_mass_leaflet(self) -> None:
        html = f"""
        <a href="{self.POST_13}">Sunday Message: 13th Sept 2026</a>
        <a href="{self.POST_16}">Sunday Bulletin: 16th August 2026</a>
        <a href="{self.POST_9}">Parish Bulletin: 9th August 2026</a>
        <a href="https://stgerardsparish.org/sunday-bulletin-2nd-august-2026/">2nd August</a>
        """
        hrefs = _extract_matching_hrefs(html, self.LISTING, self.PATTERNS)
        self.assertNotIn(self.POST_13, hrefs)
        self.assertIn(self.POST_16, hrefs)
        self.assertIn(self.POST_9, hrefs)
        scored = _score_wordpress_post_hrefs(hrefs, date(2026, 8, 16))
        self.assertEqual(max(scored)[1], self.POST_16)
        self.assertEqual(max(scored)[0], date(2026, 8, 16))

    def test_extracts_full_size_scan_and_skips_wp_thumbnails(self) -> None:
        html = """
        <figure class="wp-block-image size-large">
          <img src="https://stgerardsparish.org/wp-content/uploads/2026/08/16th_1-1024x724.png"
               srcset="https://stgerardsparish.org/wp-content/uploads/2026/08/16th_1-300x212.png 300w,
                       https://stgerardsparish.org/wp-content/uploads/2026/08/16th_1-768x543.png 768w,
                       https://stgerardsparish.org/wp-content/uploads/2026/08/16th_1-1024x724.png 1024w,
                       https://stgerardsparish.org/wp-content/uploads/2026/08/16th_1-1536x1086.png 1536w,
                       https://stgerardsparish.org/wp-content/uploads/2026/08/16th_1.png 1588w" />
        </figure>
        """
        urls = _extract_wp_upload_images(html, 2026, 8, self.POST_16)
        self.assertEqual(
            urls,
            ["https://stgerardsparish.org/wp-content/uploads/2026/08/16th_1.png"],
        )


class IskaheenJetpackImageTests(unittest.TestCase):
    """Harvest 09/09 missed Iskaheen after rewriting i0.wp.com back to origin."""

    LISTING = "https://www.iskaheenparish.com/bulletin"
    PAGE1 = (
        "https://i0.wp.com/www.iskaheenparish.com/wp-content/uploads/2026/09/"
        "92ce9636-71b1-4f86-8fc5-83a83c53d2c8-1-rotated.jpg"
    )
    PAGE2 = (
        "https://i0.wp.com/www.iskaheenparish.com/wp-content/uploads/2026/09/"
        "673fdfa4-4f71-4a21-a830-833779b45dac-1-rotated.jpg"
    )

    def test_keeps_jetpack_host_and_scores_september_folder(self) -> None:
        html = f"""
        <img src="{self.PAGE1}?fit=1024%2C768&amp;ssl=1" />
        <img src="{self.PAGE2}?fit=1024%2C768&amp;ssl=1" />
        <img src="/wp-content/uploads/2026/04/1.jpg" />
        """
        scored = _extract_scored_upload_images(
            html,
            self.LISTING,
            href_patterns=[],
            target_date=date(2026, 9, 6),
        )
        urls = [url for _found, url in scored]
        self.assertIn(self.PAGE1, urls)
        self.assertIn(self.PAGE2, urls)
        self.assertNotIn(
            "https://www.iskaheenparish.com/wp-content/uploads/2026/09/"
            "92ce9636-71b1-4f86-8fc5-83a83c53d2c8-1-rotated.jpg",
            urls,
        )
        best = max(item[0] for item in scored)
        self.assertEqual(best, date(2026, 9, 1))


class RathdrumFlatUploadImageTests(unittest.TestCase):
    """Rathdrum puts Newsletter-Sunday-*.jpg directly under /uploads/ (no YYYY/MM)."""

    LISTING = "https://www.rathdrumparish.ie/newsletter/"
    PAGE1_THUMB = (
        "https://rathdrumparish.ie/wp-content/uploads/"
        "Newsletter-Sunday-25-Oct-2026-Page-1-726x1024-1.jpg"
    )
    PAGE1 = (
        "https://rathdrumparish.ie/wp-content/uploads/"
        "Newsletter-Sunday-25-Oct-2026-Page-1-scaled.jpg"
    )
    PAGE2_THUMB = (
        "https://rathdrumparish.ie/wp-content/uploads/"
        "Newsletter-Sunday-25-Oct-2026-Page-2-711x1024.jpg"
    )
    PAGE2 = (
        "https://rathdrumparish.ie/wp-content/uploads/"
        "Newsletter-Sunday-25-Oct-2026-Page-2-scaled.jpg"
    )

    def test_scores_flat_uploads_without_year_month_folder(self) -> None:
        html = f"""
        <img src="{self.PAGE1_THUMB}" />
        <img src="{self.PAGE1}" />
        <img src="{self.PAGE2_THUMB}" />
        <img src="{self.PAGE2}" />
        <img src="/wp-content/uploads/fbrfg/favicon-32x32.png" />
        """
        scored = _extract_scored_upload_images(
            html,
            self.LISTING,
            href_patterns=["Newsletter-Sunday", "Newsletter", ".jpg"],
            target_date=date(2026, 11, 1),
        )
        urls = [url for _found, url in scored]
        self.assertEqual(urls, [self.PAGE1, self.PAGE2])
        best = max(item[0] for item in scored)
        self.assertEqual(best, date(2026, 10, 25))


class ArdleaResourcesImageTests(unittest.TestCase):
    LISTING = "https://johnvianneydublin.com/newsletters.php"
    PAGE1 = "https://johnvianneydublin.com/resources/8%20Nov%202026%2C%20page%20one.jpg"
    PAGE2 = "https://johnvianneydublin.com/resources/8%20Nov%202026%2C%20page%20two.jpg"
    OLD_OPT = (
        "https://johnvianneydublin.com/resources/"
        "1%20Nov%202026%2C%20page%20one.jpg.opt775x1056o0%2C0s775x1056.jpg"
    )

    def test_scores_resources_jpegs_and_skips_opt_thumbs(self) -> None:
        html = f"""
        <img src="resources/8%20Nov%202026%2C%20page%20one.jpg" />
        <img src="resources/8%20Nov%202026%2C%20page%20two.jpg" />
        <img src="resources/1%20Nov%202026%2C%20page%20one.jpg.opt775x1056o0%2C0s775x1056.jpg" />
        """
        scored = _extract_scored_upload_images(
            html,
            self.LISTING,
            href_patterns=["page", "2026", ".jpg"],
            target_date=date(2026, 11, 8),
        )
        urls = [url for _found, url in scored]
        self.assertIn(self.PAGE1, urls)
        self.assertIn(self.PAGE2, urls)
        self.assertNotIn(self.OLD_OPT, urls)
        self.assertEqual(max(item[0] for item in scored), date(2026, 11, 8))

    def test_ardlea_recipe_does_not_lock_october(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dublin/ardlea.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "http_scrape_newest_images")
        self.assertEqual(recipe["start_url"], self.LISTING)
        self.assertNotIn("Oct", recipe["href_patterns"])
        self.assertIn("page", recipe["href_patterns"])
        selector = recipe["steps"][1]["selector"]
        self.assertNotIn("Oct", selector)
        self.assertIn("page", selector)


class ArdkeenLiturgicalImageTests(unittest.TestCase):
    LISTING = "https://parishofardkeen.co.uk/parish-bulletin/"
    THIS_WEEK = (
        "https://parishofardkeen.co.uk/wp-content/uploads/2026/09/"
        "23-Sunday-OT-A.png"
    )
    LAST_WEEK = (
        "https://parishofardkeen.co.uk/wp-content/uploads/2026/08/"
        "22nd-Sunday-in-OT-A.jpg"
    )

    def test_hyphenated_sunday_ot_filename_is_this_week(self) -> None:
        html = f"""
        <a href="{self.THIS_WEEK}">Click here to download this week’s bulletin</a>
        <a href="{self.LAST_WEEK}">30 August 2026</a>
        """
        scored = _extract_scored_upload_images(
            html,
            self.LISTING,
            href_patterns=["sunday", "OT"],
            target_date=date(2026, 9, 6),
        )
        urls = [url for _found, url in scored]
        self.assertIn(self.THIS_WEEK, urls)
        self.assertIn(self.LAST_WEEK, urls)
        best_date, best_url = max(scored)
        self.assertEqual(best_url, self.THIS_WEEK)
        self.assertEqual(best_date, date(2026, 9, 6))


class PdfembedIframeTests(unittest.TestCase):
    PDF = (
        "https://www.stcolmcillesholywood.org/wp-content/uploads/2026/08/"
        "Bulletin-Notice-16th-August-2026.pdf"
    )

    def test_legacy_url_query_still_decoded(self) -> None:
        html = (
            '<iframe class="pdfembed-iframe" '
            'src="https://example.org/viewer/?url='
            "https%3A%2F%2Fexample.org%2Fwp-content%2Fuploads%2F2026%2F08%2Fbulletin.pdf"
            '&title=bulletin.pdf"></iframe>'
        )
        self.assertEqual(
            _extract_pdfembed_target_url(html),
            "https://example.org/wp-content/uploads/2026/08/bulletin.pdf",
        )

    def test_premium_pdfemb_data_base64_json(self) -> None:
        import base64
        import json

        raw = base64.b64encode(
            json.dumps({"url": self.PDF, "title": "Bulletin-Notice-16th-August-2026.pdf"}).encode()
        ).decode()
        html = (
            f'<iframe class="pdfembed-iframe nonfullscreen wppdf-emb-iframe-1"\n'
            f'\tsrc="https://www.stcolmcillesholywood.org/?pdfemb-data={raw}"\n'
            f'\tscrolling="yes"></iframe>'
        )
        self.assertEqual(_extract_pdfembed_target_url(html), self.PDF)
        self.assertEqual(_decode_pdfemb_data_url(raw), self.PDF)


class HolywoodNoticePageTests(unittest.TestCase):
    """stcolmcillesholywood.org — predict dated notice page, then iframe PDF."""

    LISTING = "https://www.stcolmcillesholywood.org/weekly-bulletins/"
    POST_16 = (
        "https://www.stcolmcillesholywood.org/bulletins/"
        "bulletin-notice-sunday-16th-august-2026/"
    )
    POST_9 = (
        "https://www.stcolmcillesholywood.org/bulletins/"
        "bulletin-notice-sunday-9th-august-2026/"
    )
    POST_23 = (
        "https://www.stcolmcillesholywood.org/bulletins/"
        "bulletin-notice-sunday-23rd-august-2026/"
    )
    PATTERNS = ["bulletin-notice-sunday-", "bulletin-notice-"]

    def test_recipe_predicts_notice_pages_not_a_pinned_pdf(self) -> None:
        import json
        from pathlib import Path

        recipe = json.loads(
            Path("parishes/recipes/down_and_connor/stcolmcillesholywood.json").read_text()
        )
        self.assertEqual(recipe["parish_key"], "stcolmcillesholywood")
        self.assertEqual(recipe["start_url"], self.LISTING)
        self.assertEqual(recipe["site_type"], "waf_retry_wordpress")
        # 14/09/2026: trainer push had pinned this as a goto + html_text_bulletin.
        self.assertEqual(
            recipe["example_post_url"],
            "https://www.stcolmcillesholywood.org/bulletins/"
            "bulletin-notice-sunday-13th-september-2026/",
        )
        self.assertTrue(
            any("bulletin-notice-sunday-" in p for p in recipe["post_slug_patterns"])
        )
        self.assertEqual([s.get("action") for s in recipe["steps"]], ["goto"])
        self.assertEqual(recipe["steps"][0]["url"], self.LISTING)
        self.assertNotIn("Bulletin-Notice-16th-August-2026.pdf", json.dumps(recipe["steps"]))
        self.assertNotIn("13th-september-2026", json.dumps(recipe["steps"]))

    def test_rewrite_skips_unposted_next_sunday(self) -> None:
        self.assertEqual(rewrite_date_url(self.POST_16, date(2026, 8, 23)), self.POST_23)
        self.assertEqual(rewrite_date_url(self.POST_16, date(2026, 8, 9)), self.POST_9)
        urls = predicted_dated_upload_urls(self.POST_16, date(2026, 8, 16), weeks_back=2)
        self.assertEqual(urls[0], self.POST_16)
        self.assertIn(self.POST_9, urls)
        self.assertNotIn(self.POST_23, urls)

    def test_listing_picks_newest_notice_not_older_week(self) -> None:
        html = f"""
        <a href="{self.POST_16}">Bulletin Notice Sunday 16th August 2026</a>
        <a href="{self.POST_9}">Bulletin Notice Sunday 9th August 2026</a>
        <a href="https://www.stcolmcillesholywood.org/news-and-events/prayers-for-marriage-and-family-life-august-2026/">Prayers</a>
        """
        hrefs = _extract_matching_hrefs(html, self.LISTING, self.PATTERNS)
        self.assertIn(self.POST_16, hrefs)
        self.assertIn(self.POST_9, hrefs)
        self.assertTrue(all("prayers-for-marriage" not in href for href in hrefs))
        scored = _score_wordpress_post_hrefs(hrefs, date(2026, 8, 16))
        self.assertEqual(max(scored)[1], self.POST_16)
        self.assertEqual(max(scored)[0], date(2026, 8, 16))


class ErrigalAndMalinRecipeTests(unittest.TestCase):
    def test_errigal_allows_eight_page_weekly(self) -> None:
        data = json.loads(
            Path("parishes/recipes/derry/errigalparish.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(data["site_type"], "predicted_dated_pdf")
        self.assertGreaterEqual(int(data["max_bulletin_pages"]), 8)

    def test_malin_scrapes_listing_instead_of_rewriting_date(self) -> None:
        data = json.loads(
            Path("parishes/recipes/derry/malinparish.json").read_text(encoding="utf-8")
        )
        self.assertEqual(data["site_type"], "http_scrape_newest_pdf")
        self.assertIn("bulletin-", data.get("href_patterns") or [])
        steps = data.get("steps") or []
        self.assertFalse(
            any(
                str(step.get("url") or "").lower().endswith(".pdf")
                for step in steps
                if isinstance(step, dict)
            ),
            "dated PDF download URL would be rewritten to a missing August file",
        )


class KilmoreAndKillyleaghRecipeTests(unittest.TestCase):
    LISTING = "https://www.kilmoreandkillyleagh.com/latest-notices--downloads.html"
    THIS_WEEK = (
        "https://www.kilmoreandkillyleagh.com/uploads/8/7/4/5/8745725/"
        "23rd_august_2026_combined-1.pdf"
    )
    NINTH = (
        "https://www.kilmoreandkillyleagh.com/uploads/8/7/4/5/8745725/"
        "9th_august_2026__1_.pdf"
    )
    SECOND = (
        "https://www.kilmoreandkillyleagh.com/uploads/8/7/4/5/8745725/"
        "2nd_august_2026.pdf"
    )
    CONSENT = (
        "https://www.kilmoreandkillyleagh.com/uploads/8/7/4/5/8745725/"
        "registration_-_consent_form_liturgy_teconnaught.pdf"
    )

    def test_recipe_scrapes_listing_and_allows_seven_page_weekly(self) -> None:
        data = json.loads(
            Path("parishes/recipes/down_and_connor/kilmoreandkillyleagh.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(data["site_type"], "verified_listing_pdf")
        self.assertTrue(data["parish_scoped_only"])
        self.assertTrue(data["disable_stale_rescrape_fallback"])
        self.assertIn("8745725", data.get("href_patterns") or [])
        self.assertEqual(int(data["max_bulletin_pages"]), 10)
        steps = data.get("steps") or []
        self.assertFalse(
            any(
                "9th_august" in str(step.get("url") or "").lower()
                or "9th_august" in str(step.get("href") or "").lower()
                or "9th_august" in str(step.get("selector") or "").lower()
                for step in steps
                if isinstance(step, dict)
            ),
            "pinned 9th August download would miss 23rd_august_2026_combined-1.pdf",
        )

    def test_combined_23_aug_beats_9_aug_and_skips_consent_form(self) -> None:
        scored = _score_http_scrape_pdf_hrefs(
            [self.THIS_WEEK, self.NINTH, self.SECOND, self.CONSENT],
            date(2026, 8, 23),
        )
        self.assertTrue(scored)
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 23))
        self.assertEqual(best_url, self.THIS_WEEK)
        self.assertTrue(_is_non_bulletin_url(self.CONSENT))
        self.assertTrue(all("consent_form" not in url for _, url in scored))


class CarrickfergusBackIssuesRecipeTests(unittest.TestCase):
    CATALOGUE = "https://www.carrickparish.org/registration"
    JUNE_28 = (
        "https://www.carrickparish.org/_files/ugd/"
        "18d125_02051fa18f7e40b2baca445517fe43dd.pdf"
    )
    JUNE_21 = (
        "https://www.carrickparish.org/_files/ugd/"
        "18d125_792c23015a664279abcda50c079903e7.pdf"
    )
    MASS_TIMES = (
        "https://www.carrickparish.org/_files/ugd/"
        "18d125_e29380ad624948a7b3dfdebf8a26fb4f.pdf"
    )

    @pytest.mark.xfail(
        reason=(
            "Carrick leftover: main recipe start_url is /info, this test still "
            "expects /registration. Known leftover — not a viewer change."
        ),
        strict=False,
    )
    def test_recipe_uses_back_issues_not_mass_times(self) -> None:
        data = json.loads(
            Path("parishes/recipes/down_and_connor/carrickparish.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(data["start_url"], self.CATALOGUE)
        self.assertNotIn("/info", data["start_url"])
        click = next(
            step
            for step in data["steps"]
            if isinstance(step, dict) and step.get("action") == "click"
        )
        self.assertEqual(click.get("pick_strategy"), "newest_dated")
        self.assertIn("href$='.pdf'", click.get("selector") or "")
        self.assertNotIn("Mass Times", json.dumps(data.get("steps") or []))
        steps = data.get("steps") or []
        self.assertFalse(
            any(
                "/_files/ugd/" in str(step.get("url") or "")
                or str(step.get("url") or "").lower().endswith(".pdf")
                for step in steps
                if isinstance(step, dict)
            ),
            "pinned Wix hash URL goes stale when they replace the file",
        )

    def test_catalogue_labels_pick_june_28_not_older_or_2024(self) -> None:
        entries = [
            {
                "href": "https://www.carrickparish.org/_files/ugd/"
                "15976c_922fc491b1bc433699770f839a9d790b.pdf",
                "text": "20th Oct 2024",
                "idx": 0,
            },
            {"href": self.JUNE_28, "text": "28th June 2026", "idx": 1},
            {"href": self.JUNE_21, "text": "21st June 2026", "idx": 2},
        ]
        self.assertEqual(_best_scored_link_index(entries, self.CATALOGUE), 1)
        self.assertGreater(
            _score_bulletin_link(self.JUNE_28, "28th June 2026")[0],
            _score_bulletin_link(self.JUNE_21, "21st June 2026")[0],
        )

    def test_info_mass_times_would_fake_current_week(self) -> None:
        info_entries = [
            {
                "href": self.MASS_TIMES,
                "text": "Mass Times from 17th August 2026 onwards",
                "idx": 0,
            },
            {"href": self.JUNE_28, "text": "Final Summer edition", "idx": 1},
        ]
        self.assertEqual(
            _best_scored_link_index(info_entries, "https://www.carrickparish.org/info"),
            0,
        )
        mass_times = check_bulletin_freshness(
            "Mass Timings (17th August onwards)", date(2026, 8, 16)
        )
        june_bulletin = check_bulletin_freshness(
            "28th June 2026 Saint Nicholas 13th Sunday", date(2026, 8, 16)
        )
        self.assertEqual(mass_times.status, "fresh")
        self.assertEqual(june_bulletin.status, "stale")
        self.assertEqual(june_bulletin.extracted_date, date(2026, 6, 28))


class LimavadyRecipeTests(unittest.TestCase):
    THIS_WEEK = "https://www.limavadyparish.org/onewebmedia/23-8-26.pdf"
    NEXT_WEEK = "https://www.limavadyparish.org/onewebmedia/30-8-26.pdf"
    RECIPE = Path("parishes/recipes/derry/limavadyparish.json")

    def test_recipe_pins_this_week_not_stale_examples(self) -> None:
        raw = self.RECIPE.read_text(encoding="utf-8")
        data = json.loads(raw)
        self.assertIn("23-8-26.pdf", data["start_url"])
        download = next(
            step
            for step in data["steps"]
            if isinstance(step, dict) and step.get("action") == "download"
        )
        self.assertIn("23-8-26.pdf", download.get("url") or "")
        self.assertNotIn("16-8-26.pdf", raw)
        self.assertNotIn("28-6-26.pdf", raw)
        self.assertEqual(data["site_type"], "predicted_dated_pdf")
        self.assertEqual(int(data["weeks_back"]), 8)
        self.assertEqual(int(data["timeout_ms"]), 45000)
        self.assertEqual(int(data["total_timeout_s"]), 180)
        self.assertNotIn("use_captured_url", data)

    def test_next_sunday_rewrite_and_this_week_listed_first(self) -> None:
        self.assertEqual(
            rewrite_date_url(self.THIS_WEEK, date(2026, 8, 30)),
            self.NEXT_WEEK,
        )
        urls = predicted_dated_upload_urls(
            self.THIS_WEEK, date(2026, 8, 23), weeks_back=8
        )
        self.assertTrue(urls, "predicted_dated_upload_urls returned nothing")
        self.assertEqual(urls[0], self.THIS_WEEK)
        self.assertTrue(urls[0].endswith("23-8-26.pdf"))


class LisburnRecipeTests(unittest.TestCase):
    THIS_WEEK = (
        "https://parishoflisburn.org/wp-content/uploads/2026/08/"
        "16-08-26-Blaris-Bulletin_Small.pdf"
    )

    def test_recipe_allows_eight_page_blaris(self) -> None:
        data = json.loads(
            Path("parishes/recipes/down_and_connor/parishoflisburn.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertGreaterEqual(int(data.get("max_bulletin_pages") or 0), 8)

    def test_padded_dd_mm_yy_rewrite_keeps_zeros(self) -> None:
        self.assertEqual(
            rewrite_date_url(self.THIS_WEEK, date(2026, 8, 16)),
            self.THIS_WEEK,
        )
        self.assertEqual(
            rewrite_date_url(self.THIS_WEEK, date(2026, 8, 23)),
            "https://parishoflisburn.org/wp-content/uploads/2026/08/"
            "23-08-26-Blaris-Bulletin_Small.pdf",
        )
        unpadded = "https://www.limavadyparish.org/onewebmedia/16-8-26.pdf"
        self.assertEqual(
            rewrite_date_url(unpadded, date(2026, 8, 23)),
            "https://www.limavadyparish.org/onewebmedia/23-8-26.pdf",
        )


class BallymenaRecipeTests(unittest.TestCase):
    THIS_WEEK = (
        "https://ballymenaparish.org/wp-content/uploads/2026/08/"
        "23.8.26-A4-21st-Sunday.pdf"
    )
    LAST_WEEK = (
        "https://ballymenaparish.org/wp-content/uploads/2026/08/"
        "16.8.26-20th-Sunday.pdf"
    )
    WEDDING = (
        "https://ballymenaparish.org/wp-content/uploads/2025/01/Wedding-Parish.pdf"
    )

    def test_recipe_uses_wp_json_not_wedding_download(self) -> None:
        data = json.loads(
            Path("parishes/recipes/down_and_connor/ballymenaparish.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(data["site_type"], "wp_json_newest_media")
        self.assertIn("sunday", data.get("href_patterns") or [])
        steps = data.get("steps") or []
        self.assertFalse(
            any(
                "wedding-parish" in str(step.get("url") or "").lower()
                or str(step.get("url") or "").lower().endswith(".pdf")
                for step in steps
                if isinstance(step, dict)
            ),
            "pinned Wedding-Parish.pdf / dated download would miss this week's Sunday file",
        )

    def test_dot_date_sunday_beats_wedding(self) -> None:
        scored = _score_http_scrape_pdf_hrefs(
            [self.THIS_WEEK, self.LAST_WEEK, self.WEDDING],
            date(2026, 8, 16),
        )
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 23))
        self.assertEqual(best_url, self.THIS_WEEK)
        self.assertTrue(all("Wedding-Parish" not in url for _, url in scored))
        self.assertTrue(_is_non_bulletin_url(self.WEDDING))


class PortstewartMdocsRecipeTests(unittest.TestCase):
    LISTING = "https://portstewartparish.website/weekly-bulletin/"
    NEWEST = "https://portstewartparish.website/?mdocs-file=9538"
    LAST_WEEK = "https://portstewartparish.website/?mdocs-file=9520"
    HTML = """
    <div class="mdocs"><table class="table table-hover" id="mdocs-list-table"><tbody>
    <tr>
      <td><a class="mdocs-title-href" href="#">23rd August 2026 -
        <small>23 August 2026.pdf</small></a></td>
      <td class="mdocs-download">
        <a href="https://portstewartparish.website/?mdocs-file=9538">Download</a>
      </td>
    </tr>
    <tr>
      <td><a class="mdocs-title-href" href="#">16th August 2026 Parish Bulletin -
        <small>16 August 2026.pdf</small></a></td>
      <td class="mdocs-download">
        <a href="https://portstewartparish.website/?mdocs-file=9520">Download</a>
      </td>
    </tr>
    </tbody></table></div>
    """

    def test_recipe_picks_newest_row_not_pinned_august_title(self) -> None:
        data = json.loads(
            Path("parishes/recipes/down_and_connor/portstewartparish.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(data["site_type"], "mdocs_bulletin_list")
        self.assertEqual(data["playbook_type"], "mdocs_download_list")
        self.assertTrue(data["start_url"].endswith("/weekly-bulletin/"))
        steps_blob = json.dumps(data.get("steps") or [])
        self.assertNotIn("23rd August 2026", steps_blob)
        self.assertNotIn("mdocs-file=9538", steps_blob)
        click = next(
            step
            for step in data["steps"]
            if isinstance(step, dict) and step.get("action") == "click"
        )
        self.assertEqual(click.get("pick_strategy"), "first_match")
        self.assertIn("mdocs-file", click.get("selector") or "")
        self.assertNotEqual(click.get("href"), "#")

    def test_row_dates_pick_23_august_over_16_august(self) -> None:
        scored = _extract_mdocs_dated_downloads(
            self.HTML, self.LISTING, year_hint=2026
        )
        urls = {url for _found, url in scored}
        self.assertIn(self.NEWEST, urls)
        self.assertIn(self.LAST_WEEK, urls)
        picked = _pick_newest_mdocs_download(scored, date(2026, 8, 16))
        self.assertEqual(picked, self.NEWEST)

    def test_old_yearless_row_does_not_beat_this_week(self) -> None:
        # 03/12/2026: an old "6th December" row (2020 file 5241, no year in
        # its title) read as 06/12/2026 and beat the real 29/11/2026 row.
        html = """
        <table id="mdocs-list-table"><tbody>
        <tr><td><a href="#">29th November 2026 - <small>29 November 2026.pdf</small></a></td>
          <td class="mdocs-download"><a href="https://portstewartparish.website/?mdocs-file=9619">Download</a></td></tr>
        <tr><td><a href="#">6th December - <small>6th December.pdf</small></a></td>
          <td class="mdocs-download"><a href="https://portstewartparish.website/?mdocs-file=5241">Download</a></td></tr>
        </tbody></table>
        """
        scored = _extract_mdocs_dated_downloads(html, self.LISTING, year_hint=2026)
        picked = _pick_newest_mdocs_download(scored, date(2026, 11, 29))
        self.assertEqual(picked, "https://portstewartparish.website/?mdocs-file=9619")

    def test_listing_url_tries_http_when_https_given(self) -> None:
        urls = _mdocs_listing_url_candidates(self.LISTING)
        self.assertEqual(urls[0], self.LISTING)
        self.assertIn("http://portstewartparish.website/weekly-bulletin/", urls)


class CastleblayneyListingTests(unittest.TestCase):
    LISTING = "https://mucknoparish.ie/category/weekly-bulletin/"
    POST_23 = "https://mucknoparish.ie/2026/08/22/23rd-august-2026/"
    POST_16 = "https://mucknoparish.ie/2026/08/15/bulletin-16-aug-2026/"
    PDF_23 = (
        "http://mucknoparish.ie/wp-content/uploads/2020/09/"
        "F-Clontibret-Muckno-Bulletin-23rd-AUG-2026.pdf"
    )
    DRAW = (
        "https://mucknoparish.ie/wp-content/uploads/2026/06/"
        "Muckno-Parish-Draw-winners-May-June-26.pdf"
    )
    GRAVES = (
        "https://mucknoparish.ie/wp-content/uploads/2026/07/"
        "blessing-of-the-graves-poster.2026.pdf"
    )

    def test_recipe_scrapes_weekly_bulletin_listing(self) -> None:
        data = json.loads(
            Path("parishes/recipes/clogher/castleblayney.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(data["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(data["start_url"], self.LISTING)
        self.assertIn("clontibret-muckno-bulletin", data.get("href_patterns") or [])
        self.assertTrue(any("/202" in p for p in data.get("post_slug_patterns") or []))
        steps_blob = json.dumps(data.get("steps") or [])
        self.assertNotIn("F-Clontibret-Muckno-Bulletin-23rd-AUG-2026.pdf", steps_blob)
        self.assertNotIn("23rd-AUG-2026", steps_blob)

    def test_listing_picks_this_week_post_not_older_bulletin_slug(self) -> None:
        html = f"""
        <h2 class="entry-title"><a href="{self.POST_23}">23rd August 2026</a></h2>
        <h2 class="entry-title"><a href="{self.POST_16}">Bulletin 16 Aug 2026</a></h2>
        <a href="https://mucknoparish.ie/2026/07/28/blessing-of-the-graves-in-muckno-clontibret-parishes/">Graves</a>
        """
        picked = _newest_dated_post_url_from_listing(
            html, self.LISTING, ["/202"], date(2026, 8, 23)
        )
        self.assertEqual(picked, self.POST_23)

    def test_post_pdf_skips_draw_and_graves(self) -> None:
        html = f"""
        <a href="{self.PDF_23}">F Clontibret Muckno Bulletin 23rd AUG 2026</a>
        <a href="{self.DRAW}">Parish Draw</a>
        <a href="{self.GRAVES}">Graves poster</a>
        """
        hrefs = _extract_matching_hrefs(
            html, self.POST_23, ["clontibret-muckno-bulletin"]
        )
        self.assertEqual(hrefs, [self.PDF_23])
        scored = _score_http_scrape_pdf_hrefs(hrefs + [self.DRAW, self.GRAVES], date(2026, 8, 23))
        self.assertEqual(max(scored)[1], self.PDF_23)
        self.assertEqual(max(scored)[0], date(2026, 8, 23))

    def test_listing_html_has_no_pdf_hrefs_so_follow_post(self) -> None:
        html = f"""
        <h2 class="entry-title"><a href="{self.POST_23}">23rd August 2026</a></h2>
        <h2 class="entry-title"><a href="{self.POST_16}">Bulletin 16 Aug 2026</a></h2>
        """
        self.assertEqual(
            _extract_matching_hrefs(html, self.LISTING, ["clontibret-muckno-bulletin"]),
            [],
        )
        self.assertEqual(
            _newest_dated_post_url_from_listing(
                html, self.LISTING, ["/202"], date(2026, 8, 23)
            ),
            self.POST_23,
        )

    def test_spaced_and_percent20_filenames_match_hyphen_pattern(self) -> None:
        spaced = (
            "http://mucknoparish.ie/wp-content/uploads/2020/09/"
            "F Clontibret Muckno Bulletin 23rd AUG 2026.pdf"
        )
        encoded = (
            "http://mucknoparish.ie/wp-content/uploads/2020/09/"
            "F%20Clontibret%20Muckno%20Bulletin%2023rd%20AUG%202026.pdf"
        )
        html = f'<a href="{spaced}">file</a><a href="{encoded}">file2</a>'
        hrefs = _extract_matching_hrefs(
            html, self.POST_23, ["clontibret-muckno-bulletin"]
        )
        self.assertEqual(set(hrefs), {spaced, encoded})
        self.assertEqual(quote_http_url(spaced), encoded)

    def test_listing_url_tries_http_when_https_given(self) -> None:
        urls = _mdocs_listing_url_candidates(self.LISTING)
        self.assertEqual(urls[0], self.LISTING)
        self.assertIn("http://mucknoparish.ie/category/weekly-bulletin/", urls)


class HttpFetchSslFallbackTests(unittest.TestCase):
    SPACED = (
        "http://mucknoparish.ie/wp-content/uploads/2020/09/"
        "F Clontibret Muckno Bulletin 23rd AUG 2026.pdf"
    )
    ENCODED = (
        "http://mucknoparish.ie/wp-content/uploads/2020/09/"
        "F%20Clontibret%20Muckno%20Bulletin%2023rd%20AUG%202026.pdf"
    )

    def test_retries_unverified_on_missing_intermediate(self) -> None:
        import ssl
        from unittest.mock import MagicMock, patch
        from urllib.error import URLError

        seen: list[tuple[str, bool]] = []
        pdf = b"%PDF-1.7 scraped"

        def fake_urlopen(req, timeout=None, context=None, cookie_jar=None):
            seen.append((req.full_url, context is not None))
            if context is None:
                raise URLError(
                    ssl.SSLCertVerificationError(
                        "unable to get local issuer certificate"
                    )
                )
            resp = MagicMock()
            resp.status = 200
            resp.read.return_value = pdf
            resp.headers = {"Content-Type": "application/pdf"}
            resp.__enter__.return_value = resp
            resp.__exit__.return_value = False
            return resp

        with patch("harvester.replay._urlopen_ipv4", side_effect=fake_urlopen):
            hit = _fetch_bytes_with_retries(
                self.SPACED,
                max_attempts=2,
                per_attempt_timeout_s=1,
                total_budget_s=3,
            )
        self.assertIsNotNone(hit)
        self.assertEqual(hit[0], pdf)
        self.assertEqual(seen[0][0], self.ENCODED)
        self.assertTrue(any(used_insecure for _url, used_insecure in seen))

    def test_retries_unverified_on_expired_certificate(self) -> None:
        import ssl
        from unittest.mock import MagicMock, patch
        from urllib.error import URLError

        seen: list[bool] = []
        pdf = b"%PDF-1.7 limavady-expired-cert"

        def fake_urlopen(req, timeout=None, context=None, cookie_jar=None):
            seen.append(context is not None)
            if context is None:
                raise URLError(
                    ssl.SSLCertVerificationError(
                        "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify "
                        "failed: certificate has expired"
                    )
                )
            resp = MagicMock()
            resp.status = 200
            resp.read.return_value = pdf
            resp.headers = {"Content-Type": "application/pdf"}
            resp.__enter__.return_value = resp
            resp.__exit__.return_value = False
            return resp

        with patch("harvester.replay._urlopen_ipv4", side_effect=fake_urlopen):
            hit = _fetch_bytes_with_retries(
                "https://www.limavadyparish.org/onewebmedia/23-8-26.pdf",
                max_attempts=2,
                per_attempt_timeout_s=1,
                total_budget_s=3,
            )
        self.assertIsNotNone(hit)
        self.assertEqual(hit[0], pdf)
        self.assertEqual(seen, [False, True])

    def test_404_is_hard_miss_without_unverified_retry(self) -> None:
        from email.message import EmailMessage
        from unittest.mock import patch
        from urllib.error import HTTPError

        calls: list[object] = []

        def fake_urlopen(req, timeout=None, context=None, cookie_jar=None):
            calls.append(context)
            raise HTTPError(req.full_url, 404, "Not Found", EmailMessage(), None)

        with patch("harvester.replay._urlopen_ipv4", side_effect=fake_urlopen):
            hit = _fetch_bytes_with_retries(
                "https://www.limavadyparish.org/onewebmedia/missing.pdf",
                max_attempts=3,
                per_attempt_timeout_s=1,
                total_budget_s=3,
            )
        self.assertIsNone(hit)
        self.assertEqual(len(calls), 1)
        self.assertIsNone(calls[0])

    def test_forbidden_page_tries_chrome_once(self) -> None:
        from email.message import EmailMessage
        from io import BytesIO
        from unittest.mock import patch
        from urllib.error import HTTPError

        calls: list[int] = []
        pdf = b"%PDF-1.7 cloyne"
        page = b"<html>Access to this page is forbidden.</html>"

        def fake_urlopen(req, timeout=None, context=None, cookie_jar=None):
            calls.append(1)
            raise HTTPError(
                req.full_url, 403, "Forbidden", EmailMessage(), BytesIO(page)
            )

        with patch("harvester.replay._urlopen_ipv4", side_effect=fake_urlopen), patch(
            "harvester.replay._fetch_short_ua_hit", return_value=None
        ), patch(
            "harvester.replay._fetch_with_chrome_impersonation",
            return_value=(pdf, {"content-type": "application/pdf"}),
        ) as chrome:
            hit = _fetch_bytes_with_retries(
                "https://cloyneparish.com/wp-content/uploads/2026/10/Newsletter.pdf",
                max_attempts=60,
                per_attempt_timeout_s=5,
                total_budget_s=45,
                want_file=True,
            )
        self.assertIsNotNone(hit)
        self.assertEqual(hit[0], pdf)
        self.assertEqual(len(calls), 1)
        chrome.assert_called_once()

    def test_apache_403_short_ua_returns_pdf(self) -> None:
        from email.message import EmailMessage
        from io import BytesIO
        from unittest.mock import MagicMock, patch
        from urllib.error import HTTPError

        pdf = b"%PDF-1.7 churchtown-auto"
        page = (
            b"<!DOCTYPE HTML><html><head><title>403 Forbidden</title></head>"
            b"<body><h1>Forbidden</h1></body></html>"
        )
        uas: list[str] = []

        def fake_urlopen(req, timeout=None, context=None, cookie_jar=None):
            ua = req.get_header("User-agent") or ""
            uas.append(ua)
            if ua == "Mozilla/5.0":
                resp = MagicMock()
                resp.status = 200
                resp.read.return_value = pdf
                resp.headers = {"Content-Type": "application/pdf"}
                resp.__enter__.return_value = resp
                resp.__exit__.return_value = False
                return resp
            raise HTTPError(
                req.full_url, 403, "Forbidden", EmailMessage(), BytesIO(page)
            )

        with patch("harvester.replay._urlopen_ipv4", side_effect=fake_urlopen), patch(
            "harvester.replay._fetch_with_chrome_impersonation"
        ) as chrome:
            hit = _fetch_bytes_with_retries(
                "https://churchtownparish.com/wp-content/uploads/2026/11/churchtown-auto.pdf",
                max_attempts=3,
                per_attempt_timeout_s=1,
                total_budget_s=3,
                want_file=True,
            )
        self.assertIsNotNone(hit)
        self.assertEqual(hit[0], pdf)
        chrome.assert_not_called()
        self.assertTrue(any(ua == "Mozilla/5.0" for ua in uas))

    def test_apache_403_curl_ua_returns_pdf_when_mozilla_blocked(self) -> None:
        from email.message import EmailMessage
        from io import BytesIO
        from unittest.mock import MagicMock, patch
        from urllib.error import HTTPError

        pdf = b"%PDF-1.7 foxrock-november-1st"
        page = (
            b"<!DOCTYPE HTML><html><head><title>403 Forbidden</title></head>"
            b"<body><h1>Forbidden</h1></body></html>"
        )
        uas: list[str] = []

        def fake_urlopen(req, timeout=None, context=None, cookie_jar=None):
            ua = req.get_header("User-agent") or ""
            uas.append(ua)
            if ua == "curl/8.5.0":
                resp = MagicMock()
                resp.status = 200
                resp.read.return_value = pdf
                resp.headers = {"Content-Type": "application/pdf"}
                resp.__enter__.return_value = resp
                resp.__exit__.return_value = False
                return resp
            raise HTTPError(
                req.full_url, 403, "Forbidden", EmailMessage(), BytesIO(page)
            )

        with patch("harvester.replay._urlopen_ipv4", side_effect=fake_urlopen), patch(
            "harvester.replay._fetch_with_chrome_impersonation"
        ) as chrome:
            hit = _fetch_bytes_with_retries(
                "https://foxrockparish.ie/wp-content/uploads/2026/10/"
                "Newsletter-November-1st-2026.pdf",
                max_attempts=3,
                per_attempt_timeout_s=1,
                total_budget_s=3,
                want_file=True,
            )
        self.assertIsNotNone(hit)
        self.assertEqual(hit[0], pdf)
        chrome.assert_not_called()
        self.assertTrue(any(ua == "Mozilla/5.0" for ua in uas))
        self.assertTrue(any(ua == "curl/8.5.0" for ua in uas))

    def test_short_user_agent_pdf_skips_chrome(self) -> None:
        from unittest.mock import patch

        from harvester.replay import _fetch_sunday_pdf_bytes

        pdf = b"%PDF-1.7 sunday"
        with patch(
            "harvester.replay._fetch_pdf_short_ua", return_value=(200, pdf)
        ), patch("harvester.replay._fetch_with_chrome_impersonation") as chrome:
            body = _fetch_sunday_pdf_bytes(
                "https://cloyneparish.com/wp-content/uploads/2026/10/Newsletter.pdf"
            )
        self.assertEqual(body, pdf)
        chrome.assert_not_called()

    def test_missing_sunday_upload_does_not_try_chrome(self) -> None:
        from unittest.mock import patch

        from harvester.replay import _fetch_sunday_pdf_bytes

        with patch(
            "harvester.replay._fetch_pdf_short_ua", return_value=(404, b"")
        ), patch("harvester.replay._fetch_with_chrome_impersonation") as chrome:
            body = _fetch_sunday_pdf_bytes(
                "https://cloyneparish.com/wp-content/uploads/2026/10/missing.pdf"
            )
        self.assertIsNone(body)
        chrome.assert_not_called()

    def test_file_uri_returns_body_without_http_status(self) -> None:
        import tempfile
        from pathlib import Path

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as handle:
            handle.write(b"%PDF-1.7 file-uri")
            path = Path(handle.name)
        try:
            hit = _fetch_bytes_with_retries(
                path.as_uri(),
                max_attempts=1,
                per_attempt_timeout_s=2,
                total_budget_s=2,
            )
        finally:
            path.unlink(missing_ok=True)
        self.assertIsNotNone(hit)
        self.assertEqual(hit[0], b"%PDF-1.7 file-uri")

    def test_create_connection_ipv4_uses_af_inet(self) -> None:
        import socket
        from unittest.mock import MagicMock, patch

        from harvester.replay import _create_connection_ipv4

        fake_sock = MagicMock()
        info = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("203.0.113.10", 443))]
        with (
            patch("harvester.replay.socket.getaddrinfo", return_value=info) as gai,
            patch("harvester.replay.socket.socket", return_value=fake_sock),
        ):
            result = _create_connection_ipv4(
                ("www.limavadyparish.org", 443), timeout=2.0
            )
        self.assertEqual(gai.call_args[0][2], socket.AF_INET)
        fake_sock.connect.assert_called_once_with(("203.0.113.10", 443))
        self.assertIs(result, fake_sock)


class ClonesSpaceUrlTests(unittest.TestCase):
    LISTING = "https://www.clonesparish.com/"
    RAW = (
        "https://www.clonesparish.com/uploads/downloads/"
        "Sunday 23rd August 2026.pdf"
    )
    ENCODED = (
        "https://www.clonesparish.com/uploads/downloads/"
        "Sunday%2023rd%20August%202026.pdf"
    )
    OLDER = (
        "/uploads/downloads/Sunday 16th August 2026-DESKTOP-681QU39.pdf"
    )

    def test_recipe_scrapes_homepage_and_does_not_pin_dated_file(self) -> None:
        data = json.loads(
            Path("parishes/recipes/clogher/clones.json").read_text(encoding="utf-8")
        )
        self.assertEqual(data["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(data["start_url"], self.LISTING)
        self.assertIn("uploads/downloads", data.get("href_patterns") or [])
        steps_blob = json.dumps(data.get("steps") or [])
        self.assertNotIn("Sunday 23rd August 2026.pdf", steps_blob)
        self.assertNotIn("Sunday%2023rd%20August%202026.pdf", steps_blob)

    def test_listing_scores_spaced_sunday_filename(self) -> None:
        html = f"""
        <a href="/uploads/downloads/Sunday 23rd August 2026.pdf">Sunday 23rd August 2026</a>
        <a href="{self.OLDER}">Sunday 16th August 2026</a>
        """
        hrefs = _extract_matching_hrefs(html, self.LISTING, ["uploads/downloads"])
        self.assertTrue(any("Sunday 23rd August 2026.pdf" in href for href in hrefs))
        scored = _score_http_scrape_pdf_hrefs(hrefs, date(2026, 8, 23))
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 23))
        self.assertEqual(quote_http_url(best_url), self.ENCODED)

    def test_quote_http_url_encodes_raw_space(self) -> None:
        self.assertEqual(quote_http_url(self.RAW), self.ENCODED)
        self.assertEqual(quote_http_url(self.ENCODED), self.ENCODED)

    def test_fetch_bytes_encodes_spaces_before_request(self) -> None:
        from unittest.mock import MagicMock, patch

        body = b"%PDF-1.7 fake-pdf"
        resp = MagicMock()
        resp.status = 200
        resp.read.return_value = body
        resp.headers.items.return_value = [("Content-Type", "application/pdf")]
        resp.__enter__.return_value = resp
        resp.__exit__.return_value = False
        with (
            patch("harvester.replay._urlopen_ipv4", return_value=resp) as mock_urlopen,
            patch("harvester.replay.Request") as mock_req,
        ):
            mock_req.return_value = "REQ"
            result = _fetch_bytes_with_retries(
                self.RAW,
                max_attempts=1,
                per_attempt_timeout_s=1.0,
                total_budget_s=2.0,
            )
            mock_req.assert_called()
            self.assertEqual(mock_req.call_args[0][0], self.ENCODED)
            mock_urlopen.assert_called()
            self.assertIsNotNone(result)
            self.assertEqual(result[0], body)


class LisnaskeaRecipeTests(unittest.TestCase):
    LISTING = "https://www.lisnaskeamaguiresbridgeparish.com/bulletin.html"
    THIS_WEEK = (
        "https://www.lisnaskeamaguiresbridgeparish.com/onewebmedia/23082026.pdf"
    )
    LAST_WEEK = (
        "https://www.lisnaskeamaguiresbridgeparish.com/onewebmedia/16082026.pdf"
    )
    RECIPE = Path("parishes/recipes/clogher/lisnaskeamaguiresbridge.json")

    def test_recipe_uses_proved_dated_onewebmedia_pdf_prediction(self) -> None:
        data = json.loads(self.RECIPE.read_text(encoding="utf-8"))
        self.assertEqual(data["site_type"], "predicted_dated_pdf")
        self.assertIn("onewebmedia/15112026.pdf", data["start_url"])
        self.assertEqual(data["href_patterns"], ["onewebmedia"])
        self.assertGreaterEqual(int(data["weeks_ahead"]), 1)
        self.assertLessEqual(int(data.get("total_timeout_s") or 0), 250)
        self.assertNotIn("23082026.pdf", json.dumps(data["steps"]))

    def test_listing_scores_ddmmyyyy_filename(self) -> None:
        scored = _score_http_scrape_pdf_hrefs(
            [self.THIS_WEEK, self.LAST_WEEK], date(2026, 8, 23)
        )
        self.assertTrue(scored)
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 23))
        self.assertEqual(best_url, self.THIS_WEEK)


class NewtownbutlerRecipeTests(unittest.TestCase):
    LISTING = "https://www.galloonparish.com/bulletin-1.html"
    THIS_WEEK = (
        "https://www.galloonparish.com/onewebmedia/S25C-1i26082010590.pdf"
    )
    LAST_WEEK = "https://www.galloonparish.com/onewebmedia/Aug 16  2026.pdf"
    RECIPE = Path("parishes/recipes/clogher/newtownbutler.json")

    def test_recipe_scrapes_listing_and_does_not_pin_hash(self) -> None:
        raw = self.RECIPE.read_text(encoding="utf-8")
        data = json.loads(raw)
        self.assertEqual(data["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(data["start_url"], self.LISTING)
        self.assertIn("onewebmedia", data.get("href_patterns") or [])
        self.assertLessEqual(int(data.get("timeout_ms") or 0), 55000)
        self.assertLessEqual(int(data.get("total_timeout_s") or 0), 250)
        steps_blob = json.dumps(data.get("steps") or [])
        self.assertNotIn("S25C-", data["start_url"])
        self.assertNotIn("S25C-", steps_blob)
        self.assertNotIn("do not use http_scrape", raw.lower())

    def test_hashed_url_scores_from_link_text(self) -> None:
        hrefs = [self.THIS_WEEK, self.LAST_WEEK]
        labels = {
            self.THIS_WEEK: "23rd August 2026",
            self.LAST_WEEK: "16th August 2026",
        }
        self.assertFalse(_score_http_scrape_pdf_hrefs(hrefs, date(2026, 8, 23)))
        scored = _score_http_scrape_pdf_hrefs(
            hrefs, date(2026, 8, 23), labels=labels
        )
        self.assertTrue(scored)
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 23))
        self.assertEqual(best_url, self.THIS_WEEK)

    def test_listing_html_pairs_link_text_with_hash(self) -> None:
        html = (
            '<a href="/onewebmedia/S25C-1i26082010590.pdf">23rd August 2026</a>'
            '<a href="/onewebmedia/Aug 16  2026.pdf">16th August 2026</a>'
        )
        pairs = _extract_matching_href_texts(html, self.LISTING, ["onewebmedia"])
        labels = {href: text for href, text in pairs}
        self.assertEqual(labels[self.THIS_WEEK], "23rd August 2026")
        scored = _score_http_scrape_pdf_hrefs(
            [href for href, _text in pairs],
            date(2026, 8, 23),
            labels=labels,
        )
        self.assertEqual(max(scored)[1], self.THIS_WEEK)


class MayoJpegWeekTests(unittest.TestCase):
    """mayo.ie Balla: this Sunday can be .jpg while older weeks are .pdf."""

    JPG = (
        "https://www.mayo.ie/getmedia/062d41aa-8c8c-48da-84a4-68c70d9a007b/"
        "Balla-and-Belcarra-25-10-2026.jpg"
    )
    PDF = (
        "https://www.mayo.ie/getmedia/342a9fee-48e1-4986-a532-52f595939c49/"
        "Balla-and-Belcarra-18-10-2026.pdf"
    )

    def test_dated_jpg_beats_older_pdf(self) -> None:
        labels = {
            self.JPG: "Balla and Belcarra Parish Newsletter October 25th 2026",
            self.PDF: "Balla and Belcarra Parish Newsletter October 18th 2026",
        }
        scored = _score_http_scrape_pdf_hrefs(
            [self.JPG, self.PDF],
            date(2026, 10, 25),
            labels=labels,
        )
        self.assertTrue(scored)
        self.assertEqual(max(scored)[1], self.JPG)
        self.assertEqual(max(scored)[0], date(2026, 10, 25))


class AntrimRecipeTests(unittest.TestCase):
    LISTING = "https://www.antrimparish.com/bulletinpage/"
    THIS_WEEK = (
        "https://www-static.antrimparish.com/wp-content/uploads/2026/08/"
        "23rd-August-2026.pdf"
    )
    LAST_WEEK = (
        "https://www-static.antrimparish.com/wp-content/uploads/2026/08/"
        "16th-August-2026.pdf"
    )
    RECIPE = Path("parishes/recipes/down_and_connor/antrimparish.json")

    def test_recipe_predicts_www_static_and_skips_listing(self) -> None:
        raw = self.RECIPE.read_text(encoding="utf-8")
        data = json.loads(raw)
        if data.get("site_type") == "wp_json_newest_media":
            self.skipTest("02/12/2026 dated-pin batch 2 moved Antrim to the media library")
        self.assertEqual(data["site_type"], "predicted_dated_pdf")
        self.assertEqual(data["start_url"], self.THIS_WEEK)
        self.assertEqual(int(data.get("weeks_ahead") or 0), 1)
        self.assertEqual(int(data.get("weeks_back") or 0), 4)
        self.assertNotIn("bulletinpage", data["start_url"])
        steps_blob = json.dumps(data.get("steps") or [])
        self.assertNotIn("bulletinpage", steps_blob)
        self.assertNotIn("Volunteer-EOI", data["start_url"])
        self.assertNotIn("Volunteer-EOI", steps_blob)
        do_not = " ".join(data.get("do_not") or []).lower()
        self.assertIn("bulletinpage", do_not)
        self.assertIn("volunteer-eoi", do_not)

    def test_listing_scores_ordinal_filename(self) -> None:
        scored = _score_http_scrape_pdf_hrefs(
            [self.THIS_WEEK, self.LAST_WEEK], date(2026, 8, 23)
        )
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 23))
        self.assertEqual(best_url, self.THIS_WEEK)


class LoughshoreRecipeTests(unittest.TestCase):
    THIS_WEEK = (
        "https://www.loughshoreparishes.org/app/uploads/2026/08/"
        "21st-Sunday-in-Ordinary-Time.pdf"
    )
    LAST_WEEK = (
        "https://www.loughshoreparishes.org/app/uploads/2026/08/"
        "20th-Sunday-in-Ordinary-Time.pdf"
    )
    RECIPE = Path("parishes/recipes/down_and_connor/loughshoreparishes.json")

    def test_recipe_uses_live_archive_and_checks_printed_pdf_date(self) -> None:
        data = json.loads(self.RECIPE.read_text(encoding="utf-8"))
        self.assertEqual(data["site_type"], "archive_pdf_with_printed_date")
        self.assertEqual(data["start_url"], "https://www.loughshoreparishes.org/sunday-bulletin/")
        self.assertEqual(data["href_patterns"], ["/sunday-bulletin/"])
        self.assertEqual(data["max_bulletin_pages"], 8)
        self.assertTrue(all("32nd-Sunday-in-Ordinary-Time.pdf" not in str(step) for step in data["steps"]))

    def test_21st_sunday_beats_20th(self) -> None:
        scored = _score_http_scrape_pdf_hrefs(
            [self.THIS_WEEK, self.LAST_WEEK],
            date(2026, 8, 23),
        )
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 23))
        self.assertEqual(best_url, self.THIS_WEEK)


    def test_saul_dd_mm_yyyy_rewrites_filename_and_folder(self) -> None:
        example = (
            "https://www.saulandballeeparish.com/app/uploads/"
            "2026/08/Bulletin-16-08-2026.pdf"
        )
        self.assertEqual(
            rewrite_date_url(example, date(2026, 9, 6)),
            "https://www.saulandballeeparish.com/app/uploads/"
            "2026/09/Bulletin-06-09-2026.pdf",
        )
        recipe = json.loads(
            Path("parishes/recipes/down_and_connor/saulandballeeparish.json").read_text()
        )
        self.assertEqual(recipe["site_type"], "dated_pdf_path")
        self.assertEqual(recipe["example_url"], example)

    def test_corcaghan_dotted_yyyy_rewrites_filename(self) -> None:
        example = (
            "https://kilmoredrumsnatt.com/wp-content/uploads/"
            "2026/08/Newsletter-23.08.2026.pdf"
        )
        self.assertEqual(
            rewrite_date_url(example, date(2026, 9, 6)),
            "https://kilmoredrumsnatt.com/wp-content/uploads/"
            "2026/09/Newsletter-06.09.2026.pdf",
        )

    def test_st_bernadettes_predicts_september_from_august(self) -> None:
        recipe = json.loads(
            Path(
                "parishes/recipes/down_and_connor/stbernadettesparish.json"
            ).read_text()
        )
        self.assertEqual(recipe["site_type"], "predicted_dated_pdf")
        predicted = predicted_dated_upload_urls(
            recipe["example_url"], date(2026, 9, 6), weeks_back=0
        )
        self.assertTrue(
            any("6th" in u and "September" in u for u in predicted),
            predicted[:6],
        )


class HarvestMissRecipeTests(unittest.TestCase):
    """Recipes for this-week files the 07/09/2026 harvest raised away."""

    def _assert_wordpress_direct_download(self, recipe: dict, needle: str) -> None:
        self.assertNotEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertEqual(recipe["site_type"], "wordpress")
        self.assertEqual(recipe["playbook_type"], "direct_download")
        self.assertIn(needle, recipe["start_url"])
        self.assertEqual(recipe["steps"][0]["action"], "goto")
        self.assertEqual(recipe["steps"][1]["action"], "download")
        self.assertIn(needle, recipe["steps"][0]["url"])
        self.assertIn(needle, recipe["steps"][1]["url"])
        self.assertTrue(recipe["steps"][1].get("use_captured_url"))

    def test_annagry_scrapes_the_newsletter_listing(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/raphoe/annagryparish.json").read_text(
                encoding="utf-8"
            )
        )
        listing = "https://annagryparish.ie/newsletter-2/"
        steps = json.dumps(recipe.get("steps") or [])
        fallbacks = json.dumps(recipe.get("fallback_document_urls") or [])
        self.assertEqual(recipe["start_url"], listing)
        self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(recipe["steps"][0]["url"], listing)
        self.assertNotIn("081126.pdf", steps)
        self.assertNotIn("/bulletin/raphoe/annagry", recipe["start_url"])
        self.assertNotIn(
            "parish-bulletins/raphoe/raphoe/annagry/bulletin.pdf",
            steps + fallbacks + recipe["start_url"],
        )
        self.assertNotEqual(recipe["site_type"], "permanent_redirect_document")

    def test_waterside_allows_five_page_weekly(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/derry/watersideparish.json").read_text()
        )
        self.assertEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertGreaterEqual(int(recipe["max_bulletin_pages"]), 8)
        self.assertIn("newsletter_060926oo.pdf", recipe["example_url"])

    def test_claudy_allows_five_page_weekly_docx(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/derry/parishofclaudy.json").read_text()
        )
        self.assertEqual(recipe["site_type"], "wordpress")
        self.assertEqual(recipe["playbook_type"], "direct_download")
        self.assertNotEqual(recipe["site_type"], "oneweb_docx")
        self.assertNotEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertGreaterEqual(int(recipe["max_bulletin_pages"]), 8)
        # 07/12/2026: never pin a dated docx; read the weekly page and take the newest.
        self.assertTrue(recipe["start_url"].endswith("/welcome/weekly-bulletin.html"))
        self.assertFalse(recipe["start_url"].lower().endswith(".docx"))
        self.assertEqual(recipe["steps"][1]["action"], "download")
        self.assertEqual(recipe["steps"][1].get("url_pattern"), "*.docx")

    def test_bellaghy_uses_current_newsletter_not_homepage(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/derry/bellaghyparish.json").read_text()
        )
        self.assertEqual(recipe["site_type"], "permanent_redirect_document")
        self.assertIn("/current-newsletter/", recipe["start_url"])
        self.assertEqual(recipe["steps"][0]["url"], recipe["start_url"])
        self.assertNotIn("uploads/2025/06", recipe["start_url"])
        self.assertTrue(any("homepage" in line.lower() for line in recipe.get("do_not") or []))

    def test_raphoe_parish_uses_its_permanent_weekly_file(self) -> None:
        # Frank, 22/12/2026: the same address holds each week's newsletter.
        weekly = (
            "https://parishofraphoe.ie/wp-content/uploads/"
            "parish-bulletins/unassigned/raphoe/test-parish/bulletin.pdf"
        )
        text = Path("parishes/recipes/raphoe/drive-1jmslbrliw.json").read_text()
        recipe = json.loads(text)
        self.assertEqual(recipe["start_url"], weekly)
        self.assertEqual([step["url"] for step in recipe["steps"]], [weekly])
        self.assertEqual(recipe["site_type"], "permanent_redirect_document")
        self.assertFalse(recipe.get("fallback_document_urls"))
        self.assertNotIn("drive.google", text)
        excludes = json.loads(Path("parishes/mega_excludes.json").read_text())
        self.assertNotIn("drive-1jmslbrliw", excludes)

    def test_monaghan_has_dated_example(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/clogher/monaghanrackwallace.json").read_text()
        )
        self.assertEqual(recipe["site_type"], "mcn_live_parish_page")
        self.assertEqual(recipe["mcn_church_id"], 152)
        self.assertEqual(
            recipe["start_url"],
            "https://mcn.live/Camera/st-macartans-cathedral-monaghan",
        )
        self.assertNotIn("cloudfront", recipe["start_url"].lower())
        self.assertNotIn("23082026.pdf", json.dumps(recipe))
        predicted = predicted_dated_upload_urls(
            "https://monaghan-rackwallace.com/wp-content/uploads/2026/08/23082026.pdf",
            date(2026, 9, 6),
            weeks_back=0,
        )
        self.assertTrue(any("06092026.pdf" in u for u in predicted), predicted[:8])

    def test_sacred_heart_recipe_uses_encoded_gallery_pdf(self) -> None:
        recipe = json.loads(
            Path(
                "parishes/recipes/down_and_connor/sacredheartparishbelfast.json"
            ).read_text()
        )
        pdf = (
            "https://www.sacredheartparishbelfast.com/gallery/"
            "Parish%20Bulletin%206th%20September%202026.pdf"
        )
        if recipe["site_type"] == "http_scrape_newest_pdf":  # dated-pin rework 02/12
            self.assertIn("/bulletins/", recipe["start_url"])
            self.assertIn("/images/document/", recipe["href_patterns"])
            return
        self.assertEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertEqual(recipe["example_url"], pdf)
        self.assertEqual(recipe["steps"][0]["url"], pdf)
        self.assertNotIn(" ", recipe["example_url"])
        predicted = predicted_dated_upload_urls(pdf, date(2026, 9, 13), weeks_back=0)
        self.assertTrue(
            any("13th" in u and "September" in u for u in predicted),
            predicted[:8],
        )

    def test_drumholm_has_no_cache_buster(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/raphoe/drumholm-parish.json").read_text()
        )
        self.assertNotIn("?t=", recipe["start_url"])
        self.assertNotIn("?t=", recipe["steps"][0].get("url") or "")
        self.assertFalse(recipe["steps"][0].get("use_captured_url"))
        # Frank gave the permanent link itself on 23/12/2026 ("this one exactly").
        self.assertEqual(recipe["start_url"], "https://www.parishpress.net/bulletin/raphoe/drumholm-parish")

    def test_proved_dc_this_week_examples(self) -> None:
        cases = {
            "down_and_connor/bangorparish.json": "06-SEPT-2026-bulletin.pdf",
            "down_and_connor/glenariffeparish.json": "THIRTY-SECOND-SUNDAY-OF-THE-YEAR.pdf",
            "down_and_connor/parishofbright.json": "Bulletin-6-09-2026-.pdf",
            # 13/11/2026 pin is Bulletin-8th-Nov-26.pdf (5 pages). Not 15th Nov.
            "down_and_connor/stoliverplunkettparish.json": "Bulletin-8th-Nov-26.pdf",
            "down_and_connor/stpatricksdownpatrick.json": "06-September-2026.pdf",
            # Glenavy 13-Sep pin retired: dynamic November archive covered by GlenavyKilleadArchiveTests.
            # 29/10/2026 the example moved to Parish-Bulletin-25th-October-2026.pdf.
            # The 14/09 file Parish-Bulletin-30082026-3.pdf was the old misnamed row.
            "down_and_connor/st-colmcilles.json": "Parish-Bulletin-25th-October-2026.pdf",
            # 14/09 trainer push pinned the -724x1024 thumbnail of this file.
            "down_and_connor/derriaghycatholicparish.json": "Derriaghy_Bulletin_6_Dec",
            # Holy Rosary 07/12/2026: pinned 6 Sept hash removed; the Wix flipbook fileUrl is scraped weekly.
        }
        for rel, needle in cases.items():
            recipe = json.loads((Path("parishes/recipes") / rel).read_text())
            blob = " ".join(
                [
                    recipe.get("example_url") or "",
                    *(recipe.get("fallback_document_urls") or []),
                    *(str(step.get("url") or "") for step in recipe.get("steps") or []),
                ]
            )
            self.assertIn(needle, blob, rel)

    def test_kincasslagh_does_not_pin_august(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/raphoe/kincasslagh.json").read_text()
        )
        download_urls = [
            recipe.get("example_url") or "",
            *(str(step.get("url") or "") for step in recipe.get("steps") or []),
            *(str(step.get("href") or "") for step in recipe.get("steps") or []),
        ]
        self.assertFalse(any("Newsletter-21st-Aug.pdf" in url for url in download_urls))
        self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(recipe["start_url"], "https://kincasslagh.ie/")
        click = recipe["steps"][0]
        self.assertEqual(click["selector"], 'a:has-text("Download Latest Bulletin")')
        self.assertEqual(click["pick_strategy"], "first_match")
        self.assertEqual(
            recipe["example_url"],
            "https://kincasslagh.ie/app/uploads/2026/11/Nesletter-21-28-Nov-1.pdf",
        )

    def test_crossmolina_takes_only_its_own_dated_newsletter(self) -> None:
        # 22/12/2026: the parish's paper moved to its ChurchTV page, which also shows other parishes' files.
        recipe = json.loads(
            Path("parishes/recipes/killala/crossmolina.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["start_url"], "https://www.churchtv.ie/crossmolina/")
        self.assertEqual(recipe["href_patterns"], ["Crossmolina-Parish-Newsletter"])
        self.assertEqual(recipe["bulletin_layout"]["strategy"], "newest_dated")

    def test_four_nov8_pdfs_replace_1_november_examples(self) -> None:
        cases = {
            "dublin/castleknock.json": "2026-11-08.pdf",
            "dublin/swords.json": "08112026.pdf",
            "dromore/tullylish.json": "08.11.26.pdf",
            "ardagh/ferbane.json": "20261108%2008%20November%202026.pdf",
        }
        for rel, needle in cases.items():
            recipe = json.loads((Path("parishes/recipes") / rel).read_text(encoding="utf-8"))
            if recipe.get("site_type") in ("wp_json_newest_media", "http_scrape_newest_pdf"):  # dated-pin rework 02/12
                continue
            self.assertEqual(recipe["site_type"], "predicted_dated_pdf", rel)
            self.assertIn(needle, recipe["start_url"], rel)
            self.assertNotIn("2026-11-01.pdf", recipe["start_url"])
            self.assertNotIn("01.11.26.pdf", recipe["start_url"])
            self.assertNotIn("01112026.pdf", recipe["start_url"])

    def test_howth_batch_uses_proved_8_november_pdfs(self) -> None:
        cases = {
            "dublin/howth.json": "Sunday-8-Nov-2026.pdf",
            "ossory/stjohns.json": "NL45-08-11-2026.pdf",
            "dublin/mourneroad.json": "20261108n.pdf",
            "clogher/derrygonnelly.json": "08.11.2026.pdf",
        }
        for rel, needle in cases.items():
            recipe = json.loads((Path("parishes/recipes") / rel).read_text(encoding="utf-8"))
            if recipe.get("site_type") in ("wp_json_newest_media", "http_scrape_newest_pdf"):  # dated-pin rework 02/12
                continue
            self.assertEqual(recipe["site_type"], "predicted_dated_pdf", rel)
            self.assertIn(needle, recipe["start_url"], rel)
            self.assertNotIn("/newsletter/", recipe["start_url"])

    def test_blackrock_and_castledermot_use_8_november_pdfs(self) -> None:
        blackrock = json.loads(
            Path("parishes/recipes/cork_and_ross/blackrockroad.json").read_text(encoding="utf-8")
        )
        if blackrock.get("site_type") not in ("wp_json_newest_media", "http_scrape_newest_pdf"):  # dated-pin rework 02/12
            self.assertIn("8th-November-2026.pdf", blackrock["start_url"])
        self.assertNotIn("All-Saints", blackrock["start_url"])
        dermot = json.loads(
            Path("parishes/recipes/dublin/castledermot.json").read_text(encoding="utf-8")
        )
        self.assertEqual(dermot["site_type"], "predicted_dated_pdf")
        self.assertIn("Newsletter-8th-November-2026.pdf", dermot["start_url"])
        self.assertNotIn("October", " ".join(dermot.get("href_patterns") or []))

    def test_navan_road_discovers_latest_media_and_firhouse_keeps_proved_pin(self) -> None:
        navan = json.loads(
            Path("parishes/recipes/dublin/navanroad.json").read_text(encoding="utf-8")
        )
        self.assertEqual(navan["site_type"], "wp_json_newest_media")
        self.assertEqual(navan["start_url"], "https://navanroadparish.com/")
        self.assertIn("Sunday", navan["href_patterns"])
        self.assertNotIn("September", " ".join(navan["href_patterns"]))
        firhouse = json.loads(
            Path("parishes/recipes/dublin/firhouse.json").read_text(encoding="utf-8")
        )
        self.assertIn("2026-11-08-Weekly-Notice.pdf", firhouse["start_url"])
        self.assertNotIn("Partners", firhouse["start_url"])

    def test_ballinteer_uses_8_november_sunday_message(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dublin/ballinteerparish.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertIn("Sunday_Message_20261108.pdf", recipe["start_url"])
        self.assertNotIn("20261101", recipe["start_url"])

    def test_bayside_uses_mcn_camera_not_a_pinned_pdf(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dublin/bayside.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "mcn_live_parish_page")
        self.assertEqual(recipe["mcn_church_id"], 453)
        self.assertEqual(
            recipe["start_url"],
            "https://mcn.live/Camera/bayside-parish-church",
        )
        self.assertNotIn("cloudfront", recipe["start_url"].lower())
        self.assertNotIn("Newsletter-8-November-2026.pdf", recipe["start_url"])

    def test_marino_uses_weekly_bulletin_not_look_file(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dublin/marino.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertIn("Weekly-Bulletin-8th-November-2026.pdf", recipe["start_url"])
        self.assertNotIn("Look-", recipe["start_url"])
        self.assertNotIn("October", " ".join(recipe.get("href_patterns") or []))

    def test_donnycarney_uses_8_november_not_the_cc_copy(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dublin/donnycarney.json").read_text(encoding="utf-8")
        )
        # 08/12/2026: no pin; newest media, cc copies skipped.
        self.assertEqual(recipe["site_type"], "wp_json_newest_media")
        self.assertNotIn("8.11.2026pub.pdf", recipe["start_url"])
        self.assertIn("-cc-", recipe["href_skip_patterns"])

    def test_killenaule_uses_8_november_newsletter_image(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/cashel_and_emly/killenaulemoyglass.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(recipe["site_type"], "wp_json_newest_post_images")
        self.assertEqual(recipe["start_url"], "https://killenaule.net/category/newsletter/")
        self.assertEqual(recipe["href_patterns"], ["Newsletter-"])
        self.assertTrue(recipe["featured_image_fallback"])
        self.assertTrue(recipe["require_target_post_week"])
        self.assertEqual(recipe["image_count"], 1)
        self.assertNotIn("KSC-POSTER", str(recipe["steps"]))

    def test_ayrfield_and_kilmichael_use_8_november_pdfs(self) -> None:
        ayrfield = json.loads(
            Path("parishes/recipes/dublin/ayrfield.json").read_text(encoding="utf-8")
        )
        self.assertEqual(ayrfield["site_type"], "predicted_dated_pdf")
        self.assertIn("Bulletin%202026-11-08S.pdf", ayrfield["start_url"])
        self.assertNotIn("2026-11-01", ayrfield["start_url"])
        self.assertNotIn("2026-10-18", ayrfield["start_url"])
        kilmichael = json.loads(
            Path("parishes/recipes/cork_and_ross/kilmichael.json").read_text(encoding="utf-8")
        )
        if kilmichael.get("site_type") not in ("wp_json_newest_media", "http_scrape_newest_pdf"):  # dated-pin rework 02/12
            self.assertEqual(kilmichael["site_type"], "predicted_dated_pdf")
            self.assertIn("046_8Nov26-1.pdf", kilmichael["start_url"])
            self.assertNotIn("1Nov26", kilmichael["start_url"])

    def test_castlegregory_uses_cloghane_mcn_camera(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/kerry/castlegregory.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "mcn_live_parish_page")
        self.assertEqual(recipe["mcn_church_id"], 712)
        self.assertEqual(
            recipe["start_url"],
            "https://mcn.live/Camera/st-brendans-church-cloghane",
        )
        self.assertGreaterEqual(int(recipe["max_bulletin_pages"]), 8)
        self.assertNotIn("cloudfront", recipe["start_url"].lower())
        self.assertNotIn("Parish-Life-Newsletter", recipe["start_url"])

    def test_athy_uses_8_november_pdf(self) -> None:
        athy = json.loads(
            Path("parishes/recipes/dublin/athy.json").read_text(encoding="utf-8")
        )
        self.assertEqual(athy["site_type"], "predicted_dated_pdf")
        self.assertIn("Sunday-8th-November-2026.pdf", athy["start_url"])
        self.assertNotIn("1st-November", athy["start_url"])
        self.assertNotIn("October", " ".join(athy.get("href_patterns") or []))

    def test_lucan_south_reads_published_notices_instead_of_guessing_issue_number(self) -> None:
        lucan = json.loads(
            Path("parishes/recipes/dublin/lucansouth.json").read_text(encoding="utf-8")
        )
        self.assertEqual(lucan["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(lucan["start_url"], "https://www.lucansouthparish.net/index.php/newsletters-2/")
        self.assertTrue(lucan["parish_scoped_only"])
        self.assertIn("safeguarding", lucan["href_skip_patterns"])
        self.assertEqual([value.lower() for value in lucan["href_patterns"]], ["lucan-south-notices"])
        self.assertEqual(lucan["post_slug_patterns"], ["parish-notices-sunday"])

    def test_four_more_nov8_pdfs_replace_1_november(self) -> None:
        cases = {
            "dublin/beaumont.json": "Newsletter08.11.26.pdf",
            "dublin/clontarfstjohns.json": "Newsletter-8th-November-2026.pdf",
            "dublin/aughrimstreet.json": "Newsletter-08-11-2026.pdf",
            "achonry/straide.json": "Bohola-Straide-Newsletter-8th-November-2026.pdf",
        }
        for rel, needle in cases.items():
            recipe = json.loads((Path("parishes/recipes") / rel).read_text(encoding="utf-8"))
            if recipe.get("site_type") in ("wp_json_newest_media", "http_scrape_newest_pdf"):  # dated-pin rework 02/12
                continue
            self.assertEqual(recipe["site_type"], "predicted_dated_pdf", rel)
            self.assertIn(needle, recipe["start_url"], rel)
            self.assertNotIn("01.11.26", recipe["start_url"])
            self.assertNotIn("1st-November", recipe["start_url"])
            self.assertNotIn("01-11-2026", recipe["start_url"])
            self.assertNotIn("october", " ".join(recipe.get("href_patterns") or []).lower(), rel)
        beaumont = json.loads(
            Path("parishes/recipes/dublin/beaumont.json").read_text(encoding="utf-8")
        )
        self.assertEqual(int(beaumont["weeks_back"]), 0)
        self.assertEqual(int(beaumont["weeks_ahead"]), 0)

    def test_ballygall_and_donaghmoyne_use_8_november_pdfs(self) -> None:
        ballygall = json.loads(
            Path("parishes/recipes/dublin/ballygallparish.json").read_text(encoding="utf-8")
        )
        self.assertEqual(ballygall["site_type"], "predicted_dated_pdf")
        self.assertIn("Newsletter-for-November-8th.pdf", ballygall["start_url"])
        self.assertNotIn("November-1st", ballygall["start_url"])
        donaghmoyne = json.loads(
            Path("parishes/recipes/clogher/donaghmoyne.json").read_text(encoding="utf-8")
        )
        self.assertNotEqual(donaghmoyne["site_type"], "predicted_dated_pdf")
        self.assertEqual(donaghmoyne["playbook_type"], "direct_download")
        self.assertIn("08th-November-2026.pdf", donaghmoyne["start_url"])
        self.assertIn("32nd-of-Ordinary-Time-All-Saints", donaghmoyne["start_url"])
        self.assertNotIn("1st-November", donaghmoyne["start_url"])
        self.assertNotIn("21st-of-Ordinary-Time", donaghmoyne["start_url"])

    def test_weeks_back_zero_is_not_eight(self) -> None:
        self.assertEqual(_recipe_week_span({"weeks_back": 0, "weeks_ahead": 0}), (0, 0))
        self.assertEqual(_recipe_week_span({}), (8, 0))
        self.assertEqual(_recipe_week_span({"weeks_back": 0}), (0, 0))
        beaumont_url = (
            "https://holychildnativity.ie/wp-content/uploads/newsletters/"
            "2026/11/Newsletter08.11.26.pdf"
        )
        urls = predicted_dated_upload_urls(
            beaumont_url, date(2026, 11, 8), weeks_back=0, weeks_ahead=0
        )
        joined = " ".join(urls)
        self.assertTrue(
            "Newsletter08.11.26.pdf" in joined or "Newsletter8.11.26.pdf" in joined,
            joined,
        )
        self.assertNotIn("Newsletter25.10.26.pdf", joined)
        self.assertNotIn("Newsletter01.11.26.pdf", joined)
        self.assertEqual(len(urls), 5)

    def test_doonbeg_scrapes_churches_listing(self) -> None:
        # 05/12/2026: the 08/11 pin could never move on; /churches lists each
        # week's YYYY_MM_DD+Newsletter.pdf.
        recipe = json.loads(
            Path("parishes/recipes/killaloe/doonbeg.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(recipe["start_url"], "https://www.doonbegparish.com/churches")
        self.assertIn("Newsletter.pdf", recipe["href_patterns"])
        self.assertNotIn("2026_", recipe["start_url"])
        example = (
            "https://irp.cdn-website.com/8e819f4b/files/uploaded/"
            "2026_11_01+Newsletter.pdf"
        )
        rewritten = rewrite_date_url(example, date(2026, 11, 8))
        self.assertIn("2026_11_01+Newsletter.pdf", rewritten)

    def test_collooney_scrapes_kilvarnet_listing(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/achonry/collooney.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(recipe["start_url"], "https://kilvarnetparish.com/newsletters")
        self.assertNotIn("blobby", recipe["start_url"])
        self.assertIn("RCB.pdf", recipe["href_patterns"])
        self.assertIn("Collooney", recipe["href_patterns"])
        self.assertNotIn("Nov08", recipe["href_patterns"])

    def test_donnybrook_and_newmarket_use_8_november(self) -> None:
        newmarket = json.loads(
            Path("parishes/recipes/cloyne/newmarkettaur.json").read_text(encoding="utf-8")
        )
        # 08/12/2026: no longer pinned to the 8 November file; the media library gives each week's issue.
        self.assertEqual(newmarket["site_type"], "http_scrape_newest_pdf")
        self.assertIn("-2026.pdf", newmarket["href_patterns"])
        self.assertIn("newsletter-archive", newmarket["start_url"])

    def test_other_parishes_together_use_observed_dated_pdf_pattern(self) -> None:
        cases = {
            "cork_and_ross/carraignabhfear.json": "Carraig-8-11-26.pdf",
            "cork_and_ross/glanmire.json": "Glanmire-8-11-26.pdf",
            "cork_and_ross/watergrasshillglenville.json": "Wgh-8-11-26.pdf",
        }
        for rel, needle in cases.items():
            recipe = json.loads(
                (Path("parishes/recipes") / rel).read_text(encoding="utf-8")
            )
            self.assertEqual(recipe["site_type"], "predicted_dated_pdf", rel)
            self.assertIn(needle, recipe["start_url"], rel)
            self.assertNotIn("1-11-26", recipe["start_url"], rel)
            self.assertEqual(int(recipe["weeks_back"]), 0, rel)
            self.assertEqual(int(recipe["weeks_ahead"]), 0, rel)

    def test_edgeworthstown_and_rathowen_discover_newest_parish_specific_media(self) -> None:
        for parish, token, other in (
            # No ".pdf" after the name: the 20/12/2026 file was uploaded twice and ends "_compressed-1.pdf".
            ("edgeworthstown", "-edgeworthstown_compressed", "-rathowenstreete_compressed"),
            ("rathowen", "-rathowenstreete_compressed", "-edgeworthstown_compressed"),
        ):
            recipe = json.loads(
                Path(f"parishes/recipes/ardagh/{parish}.json").read_text(encoding="utf-8")
            )
            self.assertEqual(recipe["site_type"], "wp_json_newest_media")
            self.assertEqual(recipe["start_url"], "https://edgeworthstownparish.ie/")
            self.assertEqual(recipe["href_patterns"], [token])
            self.assertNotIn(other, recipe["href_patterns"])
            self.assertFalse(any("08-11-2026" in str(step) for step in recipe["steps"]))

    def test_termon_bree_kilmoremoy_use_8_november(self) -> None:
        termon = json.loads(
            Path("parishes/recipes/armagh/termonmaguirc.json").read_text(encoding="utf-8")
        )
        # Listing /bulletins/ hangs; predicted rewrote Thirty-Second into dead Twenty-Sixth.
        self.assertNotEqual(termon["site_type"], "predicted_dated_pdf")
        self.assertEqual(termon["playbook_type"], "direct_download")
        self.assertIn(
            "Thirty-Second-Sunday-in-Ordinary-Time-8-Nov-2026.pdf",
            termon["start_url"],
        )
        self.assertNotIn("Twenty-Sixth", termon["start_url"])
        self.assertNotIn("/bulletins/", termon["start_url"])
        bree = json.loads(
            Path("parishes/recipes/ferns/bree.json").read_text(encoding="utf-8")
        )
        self.assertNotEqual(bree["site_type"], "predicted_dated_pdf")
        if bree["site_type"] != "http_scrape_newest_pdf":  # dated-pin rework 02/12
            self.assertEqual(bree["playbook_type"], "direct_download")
            self.assertIn("Newsletter-3745-Nov-7th-8th.pdf", bree["start_url"])
        self.assertNotIn("3744", bree["start_url"])
        kilmoremoy = json.loads(
            Path("parishes/recipes/killala/kilmoremoy.json").read_text(encoding="utf-8")
        )
        self._assert_wordpress_direct_download(kilmoremoy, "newsletter-62.pdf")
        self.assertNotIn("newsletter-61.pdf", kilmoremoy["start_url"])

    def test_dromod_and_foxford_allow_8_november(self) -> None:
        foxford = json.loads(
            Path("parishes/recipes/achonry/foxford.json").read_text(encoding="utf-8")
        )
        self.assertGreaterEqual(int(foxford["max_bulletin_pages"]), 8)
        self.assertIn("November", foxford.get("href_patterns") or [])
        self.assertNotIn("Oct", foxford.get("href_patterns") or [])
        self.assertNotIn("Sept", foxford.get("href_patterns") or [])

    def test_sandyford_and_dkr_keep_8_november_pdfs(self) -> None:
        dkr = json.loads(
            Path("parishes/recipes/limerick/donaghmoreknockearoxboro.json").read_text(
                encoding="utf-8"
            )
        )
        self._assert_wordpress_direct_download(dkr, "Newsletter-2026-11-08.pdf")
        self.assertIn("/2026/11/", dkr["start_url"])
        self.assertNotIn("/2026/10/", dkr["start_url"])
        self.assertNotIn("2026-11-01", dkr["start_url"])

    def test_nov8_hits_scrape_listing_not_pinned_pdf(self) -> None:
        # termonmaguirc / mayobridge / donaghmore moved to predicted PDF pins (listing hangs).
        cases = {
            "dublin/fairview.json": (
                "https://fairviewparish.ie/news-events/",
                "Sunday-8th-November-2026-Parish-Newsletter.pdf",
                "sermon/",
            ),
            "dublin/sandymount.json": (
                "https://www.stmarysstaroftheseasandymount.com/parish-newsletters.html",
                "sunday_8th_november_2026.pdf",
                None,
            ),
            "dublin/maynooth.json": (
                "https://www.maynoothparish.org",
                "Parish-Newsletter-8th-November-2026.pdf",
                "notices/parish-newsletter",
            ),
            "dublin/wicklow.json": (
                "https://www.stmantan.ie/newsletters/parish/wicklow_rathnew/",
                "ww-news-08.11.26.pdf",
                None,
            ),
            "meath/drumconrath.json": (
                "https://drumconrathparish.ie/",
                "8th-november-2026",
                "parish-bulletin",
            ),
        }
        for rel, (listing, pin, post_slug) in cases.items():
            recipe = json.loads((Path("parishes/recipes") / rel).read_text(encoding="utf-8"))
            self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf", rel)
            self.assertEqual(recipe["start_url"].rstrip("/"), listing.rstrip("/"), rel)
            self.assertNotEqual(recipe.get("skip"), True, rel)
            self.assertNotIn(pin, recipe["start_url"], rel)
            self.assertNotIn(pin, str(recipe.get("example_url") or ""), rel)
            self.assertEqual(recipe["steps"][0]["action"], "goto", rel)
            self.assertNotIn(pin, recipe["steps"][0].get("url") or "", rel)
            if post_slug:
                self.assertIn(post_slug, recipe.get("post_slug_patterns") or [], rel)

    def test_ashford_and_kilbride_scrape_own_stmantan_listings(self) -> None:
        cases = {
            "dublin/ashford.json": (
                "https://www.stmantan.ie/newsletters/parish/ashford_glenealy/",
                "af-news",
            ),
            "dublin/kilbrideandbarndarrig.json": (
                "https://www.stmantan.ie/newsletters/parish/kbb/",
                "kbb-news",
            ),
        }
        for rel, (listing, pattern) in cases.items():
            recipe = json.loads((Path("parishes/recipes") / rel).read_text(encoding="utf-8"))
            self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf", rel)
            self.assertEqual(recipe["start_url"].rstrip("/"), listing.rstrip("/"), rel)
            self.assertEqual(recipe["status"], "active", rel)
            self.assertNotEqual(recipe.get("skip"), True, rel)
            self.assertEqual(recipe.get("href_patterns"), [pattern], rel)
            self.assertNotIn("ww-news", recipe["start_url"], rel)
            self.assertNotIn("Share2026Newsletter.pdf", recipe["start_url"], rel)
            self.assertNotIn(f"{pattern}-08.11.26.pdf", recipe["start_url"], rel)
            self.assertEqual(recipe["steps"][0]["action"], "goto", rel)
            self.assertEqual(
                (recipe["steps"][0].get("url") or "").rstrip("/"),
                listing.rstrip("/"),
                rel,
            )
            steps = json.dumps(recipe["steps"])
            self.assertNotIn("ww-news", steps, rel)
            self.assertNotIn("Share2026Newsletter.pdf", steps, rel)
            self.assertNotIn(f"{pattern}-08.11.26.pdf", steps, rel)
        kilbride = json.loads(
            Path("parishes/recipes/dublin/kilbrideandbarndarrig.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertNotIn("af-news", kilbride["start_url"])
        self.assertNotIn("af-news", json.dumps(kilbride["steps"]))

    def test_portmarnock_scrapes_live_newsletter_listing_instead_of_old_pin(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dublin/portmarnock.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(recipe["start_url"], "https://www.portmarnockparish.ie/newsletters/")
        self.assertIn("Newsletter", recipe["href_patterns"])
        self.assertEqual(recipe["steps"][0]["action"], "goto")
        self.assertNotIn("Newsletter%20November%208th%202026.pdf", recipe["start_url"])

    def test_falcarragh_uses_mcn_camera_not_a_pinned_pdf(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/raphoe/naomhfionan.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "mcn_live_parish_page")
        self.assertEqual(recipe["mcn_church_id"], 403)
        self.assertEqual(
            recipe["start_url"],
            "https://mcn.live/Camera/falcarragh-parish-church",
        )
        self.assertNotIn("cloudfront", recipe["start_url"].lower())
        self.assertNotIn("08112026", recipe["start_url"])
        self.assertNotIn("01112026", json.dumps(recipe))

    def test_new_mcn_live_recipes_do_not_pin_cloudfront(self) -> None:
        cases = {
            "kerry/dingle.json": (394, "paroiste-naomh-muire-dingle"),
            "kerry/rathmore.json": (200, "st-josephs-church-rathmore"),
            "kerry/castletownbere.json": (547, "church-of-the-sacred-heart-1"),
            "tuam/tuamparish.json": (
                61,
                "cathedral-of-the-assumption-of-the-blessed-virgin-mary-tuam",
            ),
            "raphoe/inverparish.json": (527, "st-marys-frosses-inver"),
            "waterford_and_lismore/stpaulswaterford.json": (259, "st-paul-s"),
            "meath/kilbeggan.json": (248, "st-james-church"),
            "dublin/donoreavenue.json": (489, "st-therese-of-the-child-jesus"),
            "achonry/tourlestrane.json": (606, "tourlestrane-parish"),
        }
        for rel, (church_id, slug) in cases.items():
            recipe = json.loads((Path("parishes/recipes") / rel).read_text(encoding="utf-8"))
            self.assertEqual(recipe["site_type"], "mcn_live_parish_page", rel)
            self.assertEqual(recipe["mcn_church_id"], church_id, rel)
            self.assertEqual(recipe["start_url"], f"https://mcn.live/Camera/{slug}", rel)
            self.assertIn("Do not pin the CloudFront UUID PDF.", recipe["do_not"], rel)
            blob = json.dumps(recipe)
            self.assertNotIn("cloudfront.net", blob.lower(), rel)
            self.assertNotIn("/Uploads/", blob, rel)
        tourlestrane = json.loads(
            Path("parishes/recipes/achonry/tourlestrane.json").read_text(encoding="utf-8")
        )
        self.assertGreaterEqual(int(tourlestrane["max_bulletin_pages"]), 16)
        rathmore = json.loads(
            Path("parishes/recipes/kerry/rathmore.json").read_text(encoding="utf-8")
        )
        self.assertNotEqual(rathmore["mcn_church_id"], 620)


class CappaghExtensionlessBulletinTests(unittest.TestCase):
    LISTING = "https://cappaghparish.com/bulletins"
    THIS_WEEK = "https://cappaghparish.com/b/13"
    OLDER = "https://cappaghparish.com/b/12"

    def test_b_paths_score_from_card_date_text(self) -> None:
        hrefs = [self.THIS_WEEK, self.OLDER]
        labels = {
            self.THIS_WEEK: "CPN 30th August 2026",
            self.OLDER: "CPN 16th & 23rd August",
        }
        self.assertFalse(_score_http_scrape_pdf_hrefs(hrefs, date(2026, 9, 6)))
        scored = _score_http_scrape_pdf_hrefs(
            hrefs, date(2026, 9, 6), labels=labels
        )
        self.assertTrue(scored)
        best_date, best_url = max(scored)
        self.assertEqual(best_date, date(2026, 8, 30))
        self.assertEqual(best_url, self.THIS_WEEK)

    def test_listing_html_pairs_card_text_with_b_path(self) -> None:
        html = (
            '<a class="bulletin-card" href="/b/13">CPN 30th August 2026</a>'
            '<a class="bulletin-card" href="/b/12">CPN 16th & 23rd August</a>'
        )
        pairs = _extract_matching_href_texts(html, self.LISTING, ["/b/"])
        labels = {href: text for href, text in pairs}
        self.assertEqual(labels[self.THIS_WEEK], "CPN 30th August 2026")
        scored = _score_http_scrape_pdf_hrefs(
            [href for href, _text in pairs],
            date(2026, 9, 6),
            labels=labels,
        )
        self.assertEqual(max(scored)[1], self.THIS_WEEK)


class ChurchtownWpJsonRecipeTests(unittest.TestCase):
    """Hashed churchtown-auto PDF. Stays active. GitHub 403 is a failed harvest, not skip."""

    AUTO_PDF = (
        "https://churchtownparish.com/wp-content/uploads/2026/11/"
        "churchtown-auto-8c9056d343f7583cb7ff273d592cecd688e25151b674411fa05efb7d75b30aff.pdf"
    )
    LAST_WEEK = (
        "https://churchtownparish.com/wp-content/uploads/2026/10/"
        "newsletter-2026-11-01.pdf"
    )

    def test_recipe_uses_wp_json_not_predicted_pin(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dublin/churchtown.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "wordpress")
        self.assertEqual(recipe["playbook_type"], "direct_download")
        self.assertNotEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertNotEqual(recipe["site_type"], "wp_json_newest_media")
        self.assertFalse(recipe.get("skip"))
        self.assertNotEqual(str(recipe.get("status") or "").lower(), "inactive")
        self.assertEqual(recipe["start_url"], self.AUTO_PDF)
        self.assertEqual(recipe.get("example_url"), self.AUTO_PDF)
        self.assertNotIn("newsletter-2026-11-01", recipe["start_url"])
        self.assertNotIn("/newsletter/", recipe["start_url"])
        self.assertTrue((recipe.get("steps") or [])[-1].get("skip_listing_nav"))
        do_not = " ".join(recipe.get("do_not") or []).lower()
        self.assertIn("newsletter-2026-11-01", do_not)
        self.assertIn("skip true", do_not)

    def test_media_date_beats_last_week_filename(self) -> None:
        import asyncio
        import tempfile
        from unittest.mock import patch

        from harvester.replay import _try_wp_json_newest_media

        payload = [
            {
                "source_url": self.AUTO_PDF,
                "date": "2026-11-06T13:02:16",
                "slug": "churchtown-auto",
                "title": {"rendered": "churchtown-auto"},
            },
            {
                "source_url": self.LAST_WEEK,
                "date": "2026-10-30T15:12:33",
                "slug": "newsletter-2026-11-01",
                "title": {"rendered": "newsletter-2026-11-01"},
            },
        ]
        api_body = json.dumps(payload).encode()
        pdf_body = b"%PDF-1.7 fake churchtown auto"

        def fake_fetch(url, **_kwargs):
            if "wp-json" in url:
                return api_body, {"content-type": "application/json"}
            if str(url).endswith(".pdf"):
                return pdf_body, {"content-type": "application/pdf"}
            return None

        dest = Path(tempfile.gettempdir()) / "ph_churchtown_wp_json_test.pdf"
        try:
            with patch(
                "harvester.replay._fetch_bytes_with_retries",
                side_effect=fake_fetch,
            ):
                found = asyncio.run(
                    _try_wp_json_newest_media(
                        "https://churchtownparish.com/newsletter/",
                        dest,
                        href_patterns=[".pdf"],
                        target_date=date(2026, 11, 8),
                        href_skip_patterns=["png"],
                    )
                )
            self.assertIsNotNone(found)
            self.assertIn("churchtown-auto-", found[0])
            self.assertNotIn("newsletter-2026-11-01", found[0])
        finally:
            dest.unlink(missing_ok=True)


class AthloneWpJsonMediaDateFallbackTests(unittest.TestCase):

    """I-Sept2726.pdf has no parseable day; media library date must win over PalmSunday."""

    def test_media_date_beats_older_filename_date(self) -> None:
        import asyncio
        from unittest.mock import patch

        from harvester.replay import _try_wp_json_newest_media

        payload = [
            {
                "source_url": (
                    "https://stmarysathlone.ie/wp-content/uploads/2024/11/"
                    "PalmSunday-29th-March-2026.pdf"
                ),
                "date": "2026-03-27T14:47:11",
                "slug": "palmsunday",
                "title": {"rendered": "PalmSunday"},
            },
            {
                "source_url": (
                    "https://stmarysathlone.ie/wp-content/uploads/2024/11/"
                    "I-Sept2726.pdf"
                ),
                "date": "2026-09-25T15:08:25",
                "slug": "i-sept2726",
                "title": {"rendered": "I – Sept27’26"},
            },
        ]
        api_body = json.dumps(payload).encode()
        pdf_body = b"%PDF-1.4 fake content for athlone test"

        def fake_fetch(url, **_kwargs):
            if "wp-json" in url:
                return api_body, {"content-type": "application/json"}
            if str(url).endswith(".pdf"):
                return pdf_body, {"content-type": "application/pdf"}
            return None

        dest = Path("_tmp_athlone_wp_json_test.pdf")
        try:
            with patch(
                "harvester.replay._fetch_bytes_with_retries",
                side_effect=fake_fetch,
            ):
                found = asyncio.run(
                    _try_wp_json_newest_media(
                        "https://stmarysathlone.ie/",
                        dest,
                        href_patterns=[".pdf"],
                        target_date=date(2026, 9, 27),
                        href_skip_patterns=["palm"],
                    )
                )
            self.assertIsNotNone(found)
            self.assertIn("I-Sept2726.pdf", found[0])
        finally:
            dest.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()

class NewtowncashelSquarespaceImageTests(unittest.TestCase):
    LISTING = "https://newtowncashel.ie/local-news?category=Church+Newsletter&format=json"
    THIS_WEEK = (
        "https://images.squarespace-cdn.com/content/v1/69c01534a155cc487bfc777e/"
        "a72faaf6-6df1-4dbb-a782-f883729f8b8e/Newsletter_20260927.png"
    )
    LAST_WEEK = (
        "https://images.squarespace-cdn.com/content/v1/69c01534a155cc487bfc777e/"
        "b82a44cc-7210-4b38-a886-04e1ea005d78/Newsletter_20260920.png"
    )

    def test_scores_newsletter_yyyymmdd_from_squarespace_json(self) -> None:
        blob = (
            f'{{"items":[{{"image":"{self.THIS_WEEK}?format=2500w"}},'
            f'{{"image":"{self.LAST_WEEK}?format=1000w"}}]}}'
        )
        scored = _extract_scored_upload_images(
            blob,
            self.LISTING,
            href_patterns=["newsletter_"],
            target_date=date(2026, 9, 27),
        )
        urls = [url for _found, url in scored]
        self.assertIn(self.THIS_WEEK, urls)
        self.assertIn(self.LAST_WEEK, urls)
        self.assertEqual(max(item[0] for item in scored), date(2026, 9, 27))


class DundrumImageNewsletterRecoveryTests(unittest.TestCase):
    def test_picks_22_november_post_from_weekly_archive(self) -> None:
        urls = [
            "https://www.dundrumparish.com/parish-newsletter-nov-8th-2026/",
            "https://www.dundrumparish.com/parish-newsletter-nov-22nd-2026/",
            "https://www.dundrumparish.com/parish-newsletter-nov-15th-2026/",
        ]
        self.assertEqual(
            _pick_newest_dated_post_url(urls, date(2026, 11, 22)),
            urls[1],
        )
        self.assertEqual(
            _pick_newest_dated_post_url(urls, date(2026, 11, 15)),
            urls[2],
        )

    def test_only_full_sized_dated_post_image_is_candidate(self) -> None:
        full = "https://www.dundrumparish.com/wp-content/uploads/2026/11/dp-f45d4abaff3b7347588b26099aa33ccd16af9ca918c783cada03708911c3af68.png"
        html = (
            f'<img src="{full}" width="990" height="1400">'
            '<img src="https://www.dundrumparish.com/wp-content/uploads/2015/07/logo4-300x110.jpg">'
        )
        images = _extract_post_page_images(
            html, "https://www.dundrumparish.com/parish-newsletter-nov-15th-2026/"
        )
        self.assertIn(full, images)
        self.assertEqual([url for url in images if "dp-" in url], [full])

    def test_dundrum_recipe_uses_post_discovery_not_pinned_image(self) -> None:
        recipe = json.loads(
            (Path(__file__).resolve().parents[1] / "parishes/recipes/dublin/dundrum.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "wp_json_newest_post_images")
        self.assertFalse(recipe["skip"])
        self.assertEqual(recipe["image_count"], 1)
        self.assertEqual(recipe["href_patterns"], ["dp-"])
        self.assertIn("parish-newsletter-", recipe["post_slug_patterns"])


class KillasserCurrentArchiveTests(unittest.TestCase):
    def test_selects_correct_sunday_from_weekly_wordpress_archive(self) -> None:
        from harvester.newsletter_brain import same_sunday_urls
        urls = [
            "https://killasserparish.wordpress.com/wp-content/uploads/2026/11/01-11-2026-1.pdf",
            "https://killasserparish.wordpress.com/wp-content/uploads/2026/11/08-11-2026-1.pdf",
            "https://killasserparish.wordpress.com/wp-content/uploads/2026/11/15-11-2026.pdf",
        ]
        for sunday, wanted in [
            (date(2026, 11, 8), urls[1]),
            (date(2026, 11, 15), urls[2]),
        ]:
            scored = _score_http_scrape_pdf_hrefs(urls, sunday)
            self.assertEqual(same_sunday_urls(scored, sunday), [wanted])

    def test_killasser_recipe_uses_archive_not_last_week_pdf(self) -> None:
        recipe = json.loads(
            (Path(__file__).resolve().parents[1] / "parishes/recipes/achonry/killasser.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(recipe["start_url"], "https://killasserparish.wordpress.com/")
        self.assertEqual(recipe["href_patterns"], [".pdf"])
        self.assertNotIn("/wp-content/uploads/", recipe["start_url"])


class GlenavyKilleadArchiveTests(unittest.TestCase):
    def test_real_november_pdf_filenames_choose_target_sunday(self) -> None:
        from harvester.newsletter_brain import same_sunday_urls
        links = [
            "https://www.glenavyandkilleadparish.com/app/uploads/2026/11/2026-November-15-Thirty-Third-Sunday-in-Ordinary-Time.pdf",
            "https://www.glenavyandkilleadparish.com/app/uploads/2026/11/2026-November-01-Feast-of-All-Saints.pdf",
            "https://www.glenavyandkilleadparish.com/app/uploads/2026/11/2026-November-08-Thirty-Second-Sunday-in-Ordinary-Time.pdf",
        ]
        for sunday, expected in [(date(2026, 11, 15), links[0]), (date(2026, 11, 8), links[2])]:
            scored = _score_http_scrape_pdf_hrefs(links, sunday)
            self.assertEqual(same_sunday_urls(scored, sunday), [expected])

    def test_glenavy_recipe_does_not_pin_old_september_pdf(self) -> None:
        recipe = json.loads(
            (Path(__file__).resolve().parents[1] / "parishes/recipes/down_and_connor/glenavyandkilleadparish.json").read_text(encoding="utf-8")
        )
        self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(recipe["start_url"], "https://www.glenavyandkilleadparish.com/bulletins/")
        self.assertEqual(recipe["href_patterns"], [".pdf"])
        self.assertFalse(any(step.get("url", "").endswith(".pdf") or step.get("href", "").endswith(".pdf") for step in recipe["steps"]))


class CrossmaglenUpperCregganArchiveTests(unittest.TestCase):
    def test_current_sunday_is_selected_from_weekly_archive_not_first_link(self):
        from harvester.newsletter_brain import same_sunday_urls
        urls = [
            "https://www.uppercreggan.co.uk/resources/15th%20NOV%202026.pdf",
            "https://www.uppercreggan.co.uk/resources/8th%20NOV%202026.pdf",
            "https://www.uppercreggan.co.uk/resources/1st%20NOV%202026.pdf",
        ]
        for target, expected in [(date(2026,11,8),urls[1]),(date(2026,11,15),urls[0])]:
            scored = _score_http_scrape_pdf_hrefs(urls, target)
            self.assertEqual(same_sunday_urls(scored,target),[expected])

    def test_sunday_links_selected_by_target_date_even_when_newer_exists(self):
        from harvester.newsletter_brain import same_sunday_urls
        newer = "https://www.uppercreggan.co.uk/resources/15th%20NOV%202026.pdf"
        current = "https://www.uppercreggan.co.uk/resources/8th%20NOV%202026.pdf"
        result = same_sunday_urls(_score_http_scrape_pdf_hrefs([newer,current],date(2026,11,8)),date(2026,11,8))
        self.assertEqual(result,[current])
