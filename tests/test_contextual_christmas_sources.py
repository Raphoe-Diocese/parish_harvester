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
