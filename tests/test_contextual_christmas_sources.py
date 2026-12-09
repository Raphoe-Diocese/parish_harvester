import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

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
            self.assertEqual(unquote(cite(self.context, focus=self.focus)),
                             "/parishes/raphoe/church.html?find=Christmas Eve: 4:00pm & 8:00pm#pp-source-5")
            self.assertEqual(cite(self.context.replace("Milford", "Raphoe"), focus=self.focus), "")
