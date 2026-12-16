from unittest import TestCase

from scripts import inject_signup_box, site_header, site_polish


class ReaderLayout(TestCase):
    def test_form_after_reader_without_losing_confirmation_or_source_ids(self):
        rel = 'parishes/raphoe/naomhfionan.html'
        page = ('<html><head></head><body><header><h1>Falcarragh</h1></header>'
                '<div id="panel-pdf"></div><div id="panel-ocr"><div id="ocr-panel">'
                '<p id="pp-source-1">Tá lúcháir ar m’anam i mo Dhia.</p>'
                '<p id="pp-source-2">THOUGHT FOR THE WEEK</p><p id="pp-source-3">THOUGHT FOR THE WEEK</p>'
                '</div><div class="note-box">Note: The text version is made automatically.</div></div>'
                '<footer></footer></body></html>')
        page = inject_signup_box.add_box(page, "raphoe", "Raphoe", ("raphoe/naomhfionan", "Falcarragh"))
        out = site_polish.apply(site_header.apply(page, rel), rel)
        self.assertEqual(out, site_polish.apply(out, rel))
        self.assertEqual(out.count('id="pp-signup-form"'), 1)
        self.assertLess(out.index('id="ocr-panel"'), out.index('id="pp-signup"'))
        self.assertLess(out.index('id="pp-signup"'), out.index('<footer>'))
        for label in ('data-inline-only', 'href="#pp-signup"', 'id="pp-signup-done"', 'id="pp-signup-typo"',
                      'id="pp-source-3"', 'Tá lúcháir', 'id="pp-signup-edit"', 'pp-duplicate'):
            self.assertIn(label, out)
        self.assertNotIn("Epiphany Mass times", out)

    def test_homepage_finder_and_disclosures(self):
        page = '<html><head></head><body>' + site_header.WELCOME + '</body></html>'
        out = site_polish.apply(site_header.apply(page, 'index.html'), 'index.html')
        self.assertIn('href="/email/">Weekly email', out)
        self.assertIn('data-pp-find', out)
        self.assertIn('<summary>Browse by diocese</summary>', out)
        self.assertIn('mailto:bulletins@parishpress.ie', out)
        self.assertNotIn("Pick your diocese to sign up", out)
