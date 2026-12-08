import tempfile
import unittest
from pathlib import Path

from scripts import normalize_derry_coleraine as repair


class ColeraineStageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name)
        self.status = {"target_date": repair.ISSUE, "parishes": {"dmaparish": {
            "url": repair.ORIGINAL, "outcome": "ok", "bulletin_date": repair.ISSUE,
        }}}

    def write(self, rel, contents):
        p = self.site / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(contents, encoding="utf-8")
        return p

    def fixture(self):
        old = repair.OLD
        intro = ('<section class="diocese-intro"><div><h3>No newsletter online</h3><p>Notice</p>'
                 '<ul class="intro-names"><li>Coleraine (St John)</li><li>Claudy</li>'
                 '</ul></div></section>')
        grid = ('<ul id="parish-grid" class="parish-grid"><li>'
                f'<a class="parish-link" href="../../parishes/derry/dmaparish.html">{old}</a>'
                '</li></ul>')
        return intro + grid

    def test_verified_published_row_and_label_repair_are_exact(self):
        parish = self.write(repair.CANONICAL,
                            f'<title>{repair.OLD} – 06/12/2026</title><p id="pp-source-42">Unchanged OCR quote.</p>')
        index = self.write(repair.DIOCESE, self.fixture())
        other = self.write("parishes/derry/claudy.html", repair.OLD)
        receipt = self.write("bulletins/derry-2026-12-06.receipt.json", repair.OLD)
        self.assertEqual(repair.normalize(self.site, self.status), 2)
        self.assertIn(repair.NEW, index.read_text())
        self.assertNotIn(repair.OLD, index.read_text())
        self.assertNotIn(repair._RETIRED_ROW, index.read_text())
        self.assertIn("<li>Claudy</li>", index.read_text())
        self.assertIn('id="pp-source-42">Unchanged OCR quote.', parish.read_text())
        self.assertEqual(other.read_text(), repair.OLD)
        self.assertEqual(receipt.read_text(), repair.OLD)
        self.assertEqual(repair.normalize(self.site, self.status), 0)

    def test_does_not_suppress_availability_without_current_proof(self):
        self.write(repair.CANONICAL, '<title>Old parish – 29/11/2026</title>')
        index = self.write(repair.DIOCESE, self.fixture())
        repair.normalize(self.site, self.status)
        self.assertIn(repair._RETIRED_ROW, index.read_text())

    def test_does_not_remove_status_without_canonical_directory_link(self):
        self.write(repair.CANONICAL, '<title>Coleraine – 06/12/2026</title>')
        index = self.write(repair.DIOCESE, self.fixture().replace("dmaparish.html", "not-canonical.html"))
        repair.normalize(self.site, self.status)
        self.assertIn(repair._RETIRED_ROW, index.read_text())
