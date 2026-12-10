import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from scripts import enrich_site as es


class ContextualChristmasSourcesTest(unittest.TestCase):
    blocks = [
        ("pp-source-1", "St Joseph’s Church, Rathmullan:"),
        ("pp-source-2", "Christmas Eve: 4:00pm & 8:00pm."),
        ("pp-source-3", "Christmas Day: 9:00am."),
        ("pp-source-4", "St Peter’s Church, Milford:"),
        ("pp-source-5", "Christmas Eve: 4:00pm & 8:00pm."),
        ("pp-source-6", "Christmas Day: 11:00am."),
    ]
    context = "St Peter's Church, Milford: Christmas Eve: 4:00pm & 8:00pm. Christmas Day: 11:00am."
    focus = "Christmas Eve: 4:00pm & 8:00pm."

    def test_repeated_clock_is_identified_by_the_reviewed_church_block(self):
        self.assertEqual(es._contextual_source_focus(self.blocks, self.context, self.focus),
                         ("pp-source-5", "Christmas Eve: 4:00pm & 8:00pm"))

    def test_duplicate_or_changed_church_context_does_not_guess(self):
        self.assertIsNone(es._contextual_source_focus(self.blocks * 2, self.context, self.focus))
        self.assertIsNone(es._contextual_source_focus(self.blocks, self.context.replace("Milford", "Raphoe"),
                                                     self.focus))
        self.assertIsNone(es._contextual_source_focus(self.blocks, self.context, "Christmas Day: 9:00am"))

    def test_main_viewer_anchor_and_focus_not_standalone(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "raphoe"
            p.mkdir()
            ocr = p / "church-ocr.html"
            body = "".join(f"<p>{text}</p>" for _, text in self.blocks)
            ocr.write_text(body)
            ocr.with_name("church.html").write_text(
                f'<div id="panel-pdf"></div><div id="ocr-panel">{body}</div><div class="note-box">'
            )
            _, cite = es._citation_source(ocr, body, write=False)
            url = urlsplit(cite(self.context, focus=self.focus))
            self.assertEqual(url.path, "/parishes/raphoe/church.html")
            self.assertEqual(url.fragment, "pp-source-5")
            self.assertEqual(parse_qs(url.query), {
                "find": ["Christmas Eve: 4:00pm & 8:00pm"],
                "pdf_context": [self.context],
            })
            self.assertEqual(cite(self.context.replace("Milford", "Raphoe"), focus=self.focus), "")


class BroadcasterDraftTest(unittest.TestCase):
    def test_no_release_claim_in_html_or_clipboard(self):
        page = es._broadcast_page("News", "https://example.test", "News", "", "", "<p>Item</p>", "ITEM")
        self.assertEqual(page.count(es._BROADCAST_DRAFT), 2)
        self.assertIn("Copy all as plain text (draft)", page)

    def test_copy_keeps_absolute_original_pdf_links_intact(self):
        url = "https://example.test/bulletin.pdf#page=3"
        item = {
            "name": "Parish",
            "date_uk": "06/12/2026",
            "times": {"eve": ["Vigil Mass, 6pm"], "day": []},
            "time_urls": {"eve": [url], "day": []},
        }
        plain = es._christmas_plain("Christmas", [item])
        self.assertIn(f"Source: {url}\n", plain)
        self.assertNotIn(es.BASE + url, plain)


class GartanTermonChristmasCitationsTest(unittest.TestCase):
    def test_each_clock_keeps_its_church_context(self):
        import json

        fixture = Path(__file__).resolve().parents[1] / "parishes/christmas_2026/raphoe.json"
        reviewed = json.loads(fixture.read_text())["parishes"]["drive-1kna8f6t54"]
        sections = [
            "St Columba’s Church, Termon", "Christmas Eve: 9:00pm", "Christmas Day: 9:00am",
            "St Colmcille’s Church, Glendowan", "Christmas Eve: 9:00pm", "Christmas Day: 10:30am",
            "St Columba’s Church, Kilmacrenan", "Christmas Eve: 6:30pm & 10:00pm", "Christmas Day: 11:00am",
            "Church of The Immaculate Conception, Coole", "Christmas Eve: 4:00pm",
            "St Brigid’s Church, Golan", "Christmas Day: 9:30am",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "raphoe"
            folder.mkdir()
            body = "".join(f"<p>{x}</p>" for x in sections)
            page = folder / "drive-1kna8f6t54-ocr.html"
            page.write_text(body)
            page.with_name("drive-1kna8f6t54.html").write_text(
                f'<div id="panel-pdf"></div><div id="ocr-panel">{body}</div><div class="note-box">'
            )
            _, cite = es._citation_source(page, body, write=False)
            entry = es.curated_entry_parts(reviewed, cite, "raphoe", "drive-1kna8f6t54")
            links = entry["time_urls"]["eve"] + entry["time_urls"]["day"]
            self.assertEqual(len(set(links)), 9)
            self.assertTrue(all("pdf_context=" in url and "#pp-source-" in url for url in links))
            contexts = {parse_qs(urlsplit(u).query)["pdf_context"][0] for u in links}
            self.assertTrue(any("Termon" in line for line in contexts))
            self.assertTrue(any("Glendowan" in line for line in contexts))
