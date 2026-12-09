"""Offline tests for harvester.site_discovery (no network)."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from harvester.site_discovery import (
    accepted_dates,
    bulletin_page_links,
    date_from_label,
    discover_this_week_file,
    document_candidates,
    eligible_start_url,
    recipe_allows_discovery,
    recipe_is_placeholder,
    wordpress_candidates,
)

SUNDAY = date(2026, 11, 29)
PDF = b"%PDF-1.4\n% fake bulletin body\n%%EOF\n"


class FakeWeb:
    def __init__(self, pages: dict[str, tuple[int, str, bytes]]):
        self.pages = pages
        self.calls: list[str] = []

    def __call__(self, url: str, max_bytes: int):
        self.calls.append(url)
        for key, value in self.pages.items():
            if url == key or (key.endswith("*") and url.startswith(key[:-1])):
                status, ctype, body = value
                return status, ctype, body, url
        return 404, "text/html", b"not found", url


class DateTests(unittest.TestCase):
    def test_window_is_friday_to_saturday_after(self):
        window = accepted_dates(SUNDAY)
        self.assertIn(date(2026, 11, 27), window)
        self.assertIn(date(2026, 12, 5), window)
        self.assertNotIn(date(2026, 11, 22), window)  # last Sunday is stale

    def test_day_month_without_year_uses_harvest_year(self):
        self.assertEqual(date_from_label("Bulletin 29th November", SUNDAY), SUNDAY)
        self.assertEqual(
            date_from_label("Newsletter 3rd January", date(2026, 12, 27)),
            date(2027, 1, 3),
        )

    def test_full_dates(self):
        self.assertEqual(date_from_label("Newsletter-29-11-2026.pdf", SUNDAY), SUNDAY)


class EligibilityTests(unittest.TestCase):
    def test_social_and_directory_hosts_are_not_searched(self):
        self.assertFalse(eligible_start_url("https://www.facebook.com/someparish"))
        self.assertFalse(eligible_start_url("https://cloynediocese.ie/parishes/aghada"))
        self.assertFalse(eligible_start_url("https://ferns.ie/adamstown/"))
        self.assertTrue(eligible_start_url("https://www.rahenyparish.ie"))

    def test_placeholder_detection(self):
        self.assertTrue(recipe_is_placeholder({"steps": [{"action": "goto", "url": "x"}]}))
        self.assertTrue(recipe_is_placeholder({"site_type": "link_only", "steps": [{"action": "download"}]}))
        self.assertFalse(
            recipe_is_placeholder({"steps": [{"action": "goto"}, {"action": "download"}]})
        )

    def test_shared_and_facebook_recipes_are_not_searched(self):
        self.assertFalse(recipe_allows_discovery({
            "start_url": "https://x.ie", "reason": "Same Bantry Family of Parishes weekly PDF."}))
        self.assertFalse(recipe_allows_discovery({
            "start_url": "https://x.ie", "reason": "Facebook-only (checked)"}))
        self.assertFalse(recipe_allows_discovery({"start_url": "https://x.ie", "alias_of": "y"}))
        self.assertTrue(recipe_allows_discovery({
            "start_url": "https://www.rahenyparish.ie",
            "reason": "official/kitchen-sink site opened. no this-week pdf"}))


class LinkTests(unittest.TestCase):
    def test_document_candidates_skip_policies_and_logos(self):
        body = """
        <a href="/wp-content/uploads/2026/11/Newsletter-29th-November-2026.pdf">This week</a>
        <a href="/docs/Safeguarding-Policy.pdf">Safeguarding</a>
        <a href="/img/logo.png">Home</a>
        <a href="https://drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrStUvWxYz012345/view">Bulletin 29 Nov</a>
        """
        found = document_candidates(body, "https://p.ie/", SUNDAY)
        urls = [c.url for c in found]
        self.assertIn("https://p.ie/wp-content/uploads/2026/11/Newsletter-29th-November-2026.pdf", urls)
        self.assertIn(
            "https://drive.google.com/uc?export=download&id=1AbCdEfGhIjKlMnOpQrStUvWxYz012345", urls
        )
        self.assertFalse(any("Safeguarding" in u for u in urls))
        self.assertFalse(any("logo" in u for u in urls))

    def test_bulletin_pages_are_same_site_only(self):
        body = """
        <a href="/parish-newsletter/">Parish Newsletter</a>
        <a href="https://other.ie/newsletter">Other newsletter</a>
        <a href="/contact">Contact</a>
        """
        self.assertEqual(
            bulletin_page_links(body, "https://p.ie/"), ["https://p.ie/parish-newsletter/"]
        )

    def test_wordpress_upload_date_only_counts_for_named_newsletters(self):
        payload = json.dumps([
            {"source_url": "https://p.ie/wp-content/uploads/2026/11/scan001.pdf",
             "title": {"rendered": "scan001"}, "date": "2026-11-28T10:00:00"},
            {"source_url": "https://p.ie/wp-content/uploads/2026/11/weekly-newsletter.pdf",
             "title": {"rendered": "Weekly newsletter"}, "date": "2026-11-28T10:00:00"},
        ]).encode()
        found = wordpress_candidates(payload, SUNDAY)
        dated = {c.url: c.date for c in found}
        self.assertIsNone(dated["https://p.ie/wp-content/uploads/2026/11/scan001.pdf"])
        self.assertEqual(
            dated["https://p.ie/wp-content/uploads/2026/11/weekly-newsletter.pdf"],
            date(2026, 11, 28),
        )


class DiscoverTests(unittest.TestCase):
    def test_follows_newsletter_page_and_saves_this_weeks_pdf(self):
        web = FakeWeb({
            "https://p.ie/wp-json/*": (404, "text/html", b""),
            "https://p.ie/": (200, "text/html", b'<a href="/newsletters/">Newsletters</a>'),
            "https://p.ie/newsletters/": (200, "text/html", b"""
                <a href="/files/Newsletter-22nd-November-2026.pdf">22 Nov</a>
                <a href="/files/Newsletter-29th-November-2026.pdf">29 Nov</a>"""),
            "https://p.ie/files/Newsletter-29th-November-2026.pdf": (200, "application/pdf", PDF),
        })
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "p.pdf"
            proved = discover_this_week_file("https://p.ie/", SUNDAY, dest, fetch=web)
            self.assertIsNotNone(proved)
            self.assertEqual(proved["date"], "2026-11-29")
            self.assertTrue(dest.read_bytes().startswith(b"%PDF"))
        self.assertNotIn("https://p.ie/files/Newsletter-22nd-November-2026.pdf", web.calls)

    def test_last_weeks_file_only_means_no_file(self):
        web = FakeWeb({
            "https://p.ie/wp-json/*": (404, "text/html", b""),
            "https://p.ie/": (200, "text/html",
                              b'<a href="/files/Newsletter-22nd-November-2026.pdf">News</a>'),
            "https://p.ie/files/*": (200, "application/pdf", PDF),
        })
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "p.pdf"
            self.assertIsNone(discover_this_week_file("https://p.ie/", SUNDAY, dest, fetch=web))
            self.assertFalse(dest.exists())

    def test_never_searches_a_diocese_card(self):
        web = FakeWeb({})
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(discover_this_week_file(
                "https://cloynediocese.ie/parishes/aghada", SUNDAY, Path(tmp) / "x.pdf", fetch=web))
        self.assertEqual(web.calls, [])



class DatedArticleHopTests(unittest.TestCase):
    def test_lucan_south_shape_follows_only_current_same_host_post(self):
        from unittest.mock import Mock

        site = "https://www.lucansouthparish.net"
        archive = site + "/index.php/newsletters/"
        post = site + "/index.php/2026/12/04/parish-notices-sunday-6th-december-2026/"
        pdf = site + "/wp-content/uploads/2026/12/49-Lucan-South-Notices-December-6th-2026.pdf"
        old = site + "/index.php/2026/11/27/parish-notices-sunday-29th-november-2026/"
        wrong = "https://lucansouthparish.net.example.com/current"
        foreign_pdf = "https://wrong-parish.example.com/current-06-12-2026.pdf"
        sunday = date(2026, 12, 6)
        body = (
            f'<a href="{old}">Parish Notices – Sunday 29th November 2026</a>'
            f'<a href="{wrong}">Parish Notices – Sunday 6th December 2026</a>'
            f'<a href="{post}">Parish Notices – Sunday 6th December 2026</a>'
        )
        web = FakeWeb({
            site: (200, "text/html", f'<a href="{archive}">Newsletters</a>'.encode()),
            archive: (200, "text/html", body.encode()),
            post: (200, "text/html", (
                f'<a href="{foreign_pdf}">Newsletter 6th December 2026</a>'
                f'<a href="{pdf}">Lucan South Parish Notices December 6th 2026</a>'
            ).encode()),
            pdf: (200, "application/pdf", PDF),
        })
        dest = Mock()
        found = discover_this_week_file(site, sunday, dest, fetch=web)
        self.assertEqual(found["source"], "dated_bulletin_article")
        self.assertEqual(found["page"], post)
        self.assertEqual(found["url"], pdf)
        dest.write_bytes.assert_called_once_with(PDF)
        self.assertNotIn(old, web.calls)
        self.assertNotIn(wrong, web.calls)
        self.assertNotIn(foreign_pdf, web.calls)

    def test_current_document_does_not_request_article_fallback(self):
        from unittest.mock import Mock

        site = "https://www.example-parish.ie"
        archive = site + "/newsletters/"
        post = archive + "current/"
        pdf = site + "/parish-newsletter-06-12-2026.pdf"
        web = FakeWeb({
            site: (200, "text/html", f'<a href="{archive}">Newsletters</a>'.encode()),
            archive: (200, "text/html", (
                f'<a href="{post}">Parish Newsletter – 6th December 2026</a>'
                f'<a href="{pdf}">Parish Newsletter – 6th December 2026</a>'
            ).encode()),
            pdf: (200, "application/pdf", PDF),
        })
        found = discover_this_week_file(site, date(2026, 12, 6), Mock(), fetch=web)
        self.assertEqual(found["source"], "bulletin_page")
        self.assertNotIn(post, web.calls)



if __name__ == "__main__":
    unittest.main()


class FetchEntrySkipTests(unittest.IsolatedAsyncioTestCase):
    """Skip recipes: search the site; placeholders are never replayed."""

    def _entry(self):
        from harvester.fetcher import ParishEntry

        return ParishEntry(
            key="discoverytest",
            display_name="Discovery Test",
            pattern="A",
            content_type="pdf",
            example_url="https://www.rahenyparish.ie",
        )

    async def _run(self, recipe: dict, discovery_return, missed_week_return=None):
        from unittest.mock import AsyncMock, patch

        from harvester import fetcher

        with tempfile.TemporaryDirectory() as tmp:
            parishes = Path(tmp) / "parishes"
            (parishes / "recipes" / "dublin").mkdir(parents=True)
            (parishes / "recipes" / "dublin" / "discoverytest.json").write_text(
                json.dumps(recipe), encoding="utf-8"
            )

            def fake_discover(start, target, dest, log=None, remembered_page=""):
                if discovery_return is None:
                    return None
                dest.write_bytes(PDF)
                return discovery_return

            replay = AsyncMock(side_effect=AssertionError("placeholder must not be replayed"))

            def fake_missed_week(start, dest, dates):
                if missed_week_return is None:
                    return None
                dest.write_bytes(PDF)
                return missed_week_return

            with (
                patch("harvester.recipe_brain.download_missed_week", fake_missed_week),
                patch.object(fetcher, "PARISHES_DIR", parishes),
                patch.object(fetcher._site_discovery, "discover_this_week_file", fake_discover),
                patch.object(fetcher, "replay_recipe", replay),
                patch.object(fetcher, "_is_real_pdf", return_value=True),
                patch.object(
                    fetcher,
                    "_guard_and_recover_ok_result",
                    AsyncMock(side_effect=lambda result, *a, **k: result),
                ),
            ):
                return await fetcher._fetch_entry(
                    self._entry(), Path(tmp) / "out", SUNDAY, browser=object()
                ), replay

    async def test_skipped_real_site_found_by_discovery(self):
        result, replay = await self._run(
            {
                "parish_key": "discoverytest",
                "start_url": "https://www.rahenyparish.ie",
                "site_type": "link_only",
                "skip": True,
                "reason": "official/kitchen-sink site opened. no this-week pdf",
                "steps": [{"action": "goto", "url": "https://www.rahenyparish.ie"}],
            },
            {"url": "https://www.rahenyparish.ie/n29.pdf", "date": "2026-11-29", "kind": "pdf", "source": "start_page"},
        )
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.url, "https://www.rahenyparish.ie/n29.pdf")
        replay.assert_not_awaited()

    async def test_placeholder_without_file_is_skipped_not_failed(self):
        result, replay = await self._run(
            {
                "parish_key": "discoverytest",
                "start_url": "https://cloynediocese.ie/parishes/aghada",
                "site_type": "link_only",
                "skip": True,
                "reason": "No this-week bulletin file proved yet on 02/10/2026",
                "steps": [{"action": "goto", "url": "https://cloynediocese.ie/parishes/aghada"}],
            },
            None,
        )
        self.assertEqual(result.status, "skipped")
        replay.assert_not_awaited()


class LatePickupTests(unittest.TestCase):
    def test_harvest_choice_names_match_harvest_yml(self):
        import re

        from scripts.late_pickup_dioceses import harvest_choice

        repo = Path(__file__).resolve().parent.parent
        yml = (repo / ".github" / "workflows" / "harvest.yml").read_text(encoding="utf-8")
        options = set(re.findall(r"^\s+- ([a-z_]+)$", yml, re.M))
        for folder in (p.name for p in (repo / "parishes" / "recipes").iterdir() if p.is_dir()):
            if folder in {"unknown"}:
                continue
            self.assertIn(harvest_choice(folder), options, folder)


class UploadFolderYearTests(unittest.TestCase):
    def test_yearless_name_takes_the_upload_folder_year(self):
        url = "https://halstonstreetparish.ie/wp-content/uploads/2022/12/Newsletter-03-December.docx-1.pdf"
        self.assertEqual(date_from_label("Newsletter-03-December", SUNDAY, url), date(2022, 12, 3))

    def test_explicit_year_beats_an_old_upload_folder(self):
        url = "https://www.churchtv.ie/wp-content/uploads/2021/02/Gurteen-Parish-Newsletter-29-Nov.-2026-1.pdf"
        self.assertEqual(date_from_label("Gurteen-Parish-Newsletter-29-Nov.-2026-1.pdf", SUNDAY, url), SUNDAY)

    def test_december_folder_january_issue(self):
        url = "https://p.ie/wp-content/uploads/2026/12/Newsletter-3rd-January.pdf"
        self.assertEqual(date_from_label("Newsletter-3rd-January", date(2027, 1, 3), url), date(2027, 1, 3))


class BrainMemoryTests(unittest.TestCase):
    def test_win_is_remembered_and_the_page_is_read_first_next_time(self):
        from harvester.site_discovery import (
            file_name_shape,
            remember_discovery_win,
            remembered_page_for,
        )

        with tempfile.TemporaryDirectory() as tmp:
            memory = Path(tmp) / "discovery_memory.json"
            proved = {"source": "bulletin_page", "page": "https://p.ie/newsletters/",
                      "url": "https://p.ie/files/Newsletter-29th-November-2026.pdf",
                      "date": "2026-11-29", "kind": "pdf"}
            self.assertTrue(remember_discovery_win("p", "https://p.ie/", proved, memory))
            self.assertFalse(remember_discovery_win("p", "https://p.ie/", proved, memory))
            row = json.loads(memory.read_text())["parishes"]["p"]["site_discovery"]
            self.assertEqual(row["file_shape"], "Newsletter-#th-<month>-#.pdf")
            self.assertEqual(row["times_proved"], 1)
            self.assertEqual(remembered_page_for("p", memory), "https://p.ie/newsletters/")
            self.assertEqual(file_name_shape("https://x/NL48-29-11-2026.pdf"), "NL#-#-#-#.pdf")

        web = FakeWeb({
            "https://p.ie/newsletters/": (200, "text/html",
                b'<a href="/files/Newsletter-29th-November-2026.pdf">29 Nov</a>'),
            "https://p.ie/files/Newsletter-29th-November-2026.pdf": (200, "application/pdf", PDF),
        })
        with tempfile.TemporaryDirectory() as tmp:
            found = discover_this_week_file("https://p.ie/", SUNDAY, Path(tmp) / "x.pdf",
                                            fetch=web, remembered_page="https://p.ie/newsletters/")
        self.assertEqual(found["source"], "remembered_page")
        self.assertEqual(web.calls[0], "https://p.ie/newsletters/")

    def test_memory_file_cannot_block_the_harvest_push(self):
        from harvester.mega_pdf_git import GENERATED_HARVEST_FILES

        self.assertIn("parishes/discovery_memory.json", GENERATED_HARVEST_FILES)



class MeathHubRegressionTests(FetchEntrySkipTests):
    async def test_placeholder_on_a_diocesan_hub_still_gets_the_missed_week_probe(self):
        """30/11/2026: skipping the probe for placeholders lost 37 Meath parishes."""
        result, replay = await self._run(
            {
                "parish_key": "discoverytest",
                "start_url": "https://www.dioceseofmeath.ie/parishes/athboy/",
                "site_type": "link_only",
                "skip": True,
                "reason": "No this-week PDF or JPEG proved on 03/10/2026. Do not invent a Facebook PDF.",
                "steps": [{"action": "goto", "url": "https://www.dioceseofmeath.ie/parishes/athboy/"}],
            },
            None,
            {"url": "https://www.dioceseofmeath.ie/wp-content/uploads/2026/11/Athboy-29-11-2026.pdf", "date": "2026-11-29"},
        )
        self.assertEqual(result.status, "ok")
        replay.assert_not_awaited()
