from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pypdf
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas as rl_canvas

from harvester.diocese_intro import (
    FACEBOOK_ONLY_HEADING,
    FACEBOOK_ONLY_NOTE,
    NO_ONLINE_HEADING,
    NOT_POSTED_HEADING,
    OFFICE_NOTE,
    office_note_html,
    REPO_ROOT,
    build_diocese_week_summary,
    render_diocese_intro_html,
    share_url,
    welcome_line,
)
from harvester.stitcher import stitch_mega_pdf
from ocr.generate_bulletin_pages import render_bulletin_viewer_shell


class DioceseIntroTests(unittest.TestCase):
    def test_welcome_uses_diocese_name_without_inventing_contacts(self) -> None:
        self.assertEqual(welcome_line("Raphoe Diocese"), "Welcome to the Diocese of Raphoe.")
        self.assertEqual(
            welcome_line("Down and Connor"),
            "Welcome to the Diocese of Down & Connor.",
        )
        html = render_diocese_intro_html(
            build_diocese_week_summary(
                "raphoe",
                diocese_display_name="Raphoe Diocese",
                recipes_root=Path(tempfile.gettempdir()) / "no-such-recipes",
                parish_status={},
            )
        )
        self.assertIn("Welcome to the Diocese of Raphoe.", html)
        self.assertNotIn("Bishop", html)
        self.assertNotIn("@", html)
        self.assertNotIn("074", html)

    def test_counts_and_names_come_from_status_after_alias_collapse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            recipes = Path(tmp) / "raphoe"
            recipes.mkdir()
            (recipes / "drumholm-parish.json").write_text(
                json.dumps(
                    {
                        "parish_key": "drumholm-parish",
                        "display_name": "Drumholm",
                        "start_url": "https://example.com/drumholm.pdf",
                    }
                ),
                encoding="utf-8",
            )
            (recipes / "ballintra.json").write_text(
                json.dumps(
                    {
                        "parish_key": "ballintra",
                        "display_name": "Ballintra Parish",
                        "skip": True,
                        "alias_of": "drumholm-parish",
                    }
                ),
                encoding="utf-8",
            )
            (recipes / "carrigart.json").write_text(
                json.dumps(
                    {
                        "parish_key": "carrigart",
                        "display_name": "Mevagh",
                        "skip": True,
                        "start_url": "https://www.facebook.com/example",
                    }
                ),
                encoding="utf-8",
            )
            (recipes / "stranorlarparish.json").write_text(
                json.dumps(
                    {
                        "parish_key": "stranorlarparish",
                        "display_name": "Stranolar",
                        "start_url": "https://www.stranorlarparish.ie/newsletter/",
                    }
                ),
                encoding="utf-8",
            )
            status = {
                "drumholm-parish": {"outcome": "ok", "display_name": "Drumholm"},
                "ballintra": {"outcome": "skipped", "display_name": "Ballintra Parish"},
                "carrigart": {
                    "outcome": "skipped",
                    "display_name": "Mevagh",
                    "url": "https://www.facebook.com/example",
                },
                "stranorlarparish": {
                    "outcome": "stale",
                    "display_name": "Stranolar",
                    "url": "https://www.stranorlarparish.ie/newsletter/",
                },
            }
            summary = build_diocese_week_summary(
                "raphoe",
                diocese_display_name="Raphoe Diocese",
                recipes_root=Path(tmp),
                parish_status=status,
            )
            self.assertEqual(summary.total, 3)
            self.assertEqual(summary.found, 1)
            self.assertEqual([item.name for item in summary.never_publish], ["Mevagh"])
            self.assertEqual([item.name for item in summary.stale], ["Stranolar"])
            html = render_diocese_intro_html(summary)
            self.assertIn("1 of 3 parishes have a newsletter here this week", html)
            self.assertNotIn("This page is unfinished", html)
            self.assertNotIn("intro-wip", html)
            self.assertIn("Mevagh", html)
            self.assertIn("Stranolar", html)
            self.assertIn(FACEBOOK_ONLY_HEADING, html)
            self.assertIn(FACEBOOK_ONLY_NOTE, html)
            self.assertIn("their Facebook page", html)
            self.assertIn(NOT_POSTED_HEADING, html)
            self.assertIn(office_note_html(), html)
            for banned in ("stitch", "collated", "mega", "share news on Facebook", "no downloadable PDF"):
                self.assertNotIn(banned, html.lower())
            self.assertNotIn("last known link", html)
            self.assertIn("https://www.facebook.com/example", html)
            self.assertIn("https://www.stranorlarparish.ie/newsletter/", html)
            self.assertNotIn("Ballintra Parish", html)
            self.assertNotIn("20 of 32", html)

    def test_viewer_shell_puts_intro_and_az_jump_above_the_boxes(self) -> None:
        html = render_bulletin_viewer_shell(
            page_title="Raphoe Diocese Collated Bulletin",
            diocese_label="RAPHOE",
            display_name="Raphoe Diocese",
            headline="Raphoe Collated Bulletin",
            meta_line="This week's bulletin — 23/08/2026.",
            back_href="../../index.html",
            back_label="← Back to home",
            pdf_href="/mega_pdf/raphoe_mega_bulletin.pdf",
            pdf_download_href="/mega_pdf/raphoe_mega_bulletin.pdf",
            pdf_standalone_href="/mega_pdf/raphoe_mega_bulletin.pdf",
            ocr_standalone_href="../../bulletins/raphoe-2026-08-23-ocr.html",
            ocr_fragment='<header class="ocr-parish-masthead" data-parish-name="Drumholm (Ballintra)"><h2 class="ocr-parish-name">Drumholm (Ballintra)</h2></header>',
            parish_section_heading="RAPHOE Parishes with Working Bulletin Links",
            parish_links_html='<ul class="parish-grid"><li class="parish-item">Drumholm (Ballintra)</li></ul>',
            intro_html='<section class="diocese-intro"><p class="intro-count">This week\'s collated bulletin: 1 of 2 parish bulletins were found.</p></section>',
            az_names=["Drumholm (Ballintra)", "Ardara"],
            parish_page_index={"Drumholm (Ballintra)": 8, "Ardara": 2},
        )
        self.assertIn("diocese-intro", html)
        self.assertIn("1 of 2 parish bulletins were found", html)
        self.assertLess(html.index("diocese-intro"), html.index("Original PDF"))
        self.assertIn('class="az-row"', html)
        self.assertIn("Jump to a parish", html)
        self.assertIn('data-az-target="pdf"', html)
        self.assertIn('data-az-target="ocr"', html)
        self.assertIn("Drumholm (Ballintra)", html)
        self.assertIn("Ardara", html)
        # One compact letter row, not the tall grouped A–Z list it replaced.
        self.assertNotIn("az-jump-group", html)
        self.assertNotIn("az-jump-link", html)
        self.assertEqual(html.count('class="az-row"'), 2)
        self.assertIn('id="parish-page-index"', html)
        self.assertIn("parishPressScrollPdfToPage", html)
        self.assertIn("data-az-target", html)
        self.assertNotIn("Missing &amp; Online-Only", html)
        self.assertNotIn("Missing & Online-Only", html)

    def test_share_url_prefers_proved_facebook_and_does_not_invent(self) -> None:
        self.assertEqual(share_url({}, {}), "")
        self.assertEqual(
            share_url(
                {"url": "https://example.com/bulletin"},
                {"start_url": "https://www.facebook.com/exampleparish"},
            ),
            "https://www.facebook.com/exampleparish",
        )
        self.assertEqual(
            share_url(
                {},
                {"start_url": "https://cloynediocese.ie/parishes/aghabullogue"},
                contact_facebook="https://www.facebook.com/DioceseOfCloyne",
                contact_website="https://cloynediocese.ie/parishes/aghabullogue",
            ),
            "https://cloynediocese.ie/parishes/aghabullogue",
        )
        self.assertEqual(
            share_url(
                {},
                {"start_url": "https://cloynediocese.ie/parishes/aghabullogue"},
                contact_facebook="https://www.facebook.com/p/Aghabullogue-Parish-100071862515023/",
            ),
            "https://www.facebook.com/p/Aghabullogue-Parish-100071862515023/",
        )
        summary = build_diocese_week_summary(
            "raphoe",
            diocese_display_name="Raphoe Diocese",
            recipes_root=REPO_ROOT / "parishes" / "recipes",
        )
        html = render_diocese_intro_html(summary)
        self.assertIn(NO_ONLINE_HEADING, html)
        # Frank 07/12/2026: Gaoth Dobhair publishes no newsletter online.
        self.assertEqual([i.name for i in summary.no_online if "Gaoth Dobhair" in i.name], ["Gaoth Dobhair (Gweedore)"])
        self.assertFalse([i for i in summary.facebook_only if "Gaoth Dobhair" in i.name])
        gweedore = [item for item in summary.never_publish if "Gaoth Dobhair" in item.name]
        self.assertEqual(len(gweedore), 1)
        self.assertEqual(
            gweedore[0].url,
            "https://www.facebook.com/paroisteghaothdobhair",
        )
        # Kilbarron unlocked 02/10/2026 (permanent link). Until harvest lands a
        # this-week PDF it may still sit in never_publish — but never Facebook.
        kilbarron_never = [item for item in summary.never_publish if item.name == "Kilbarron"]
        if kilbarron_never:
            self.assertIn("kilbarronparish.ie/bulletin/raphoe/kilbarron", kilbarron_never[0].url)
            self.assertNotIn("facebook.com", kilbarron_never[0].url)
        mevagh = [item for item in summary.never_publish if item.name == "Mevagh"]
        self.assertEqual(len(mevagh), 1)
        self.assertIn("facebook.com", mevagh[0].url)
        for item in summary.never_publish + summary.stale:
            if item.url:
                self.assertTrue(item.url.startswith(("http://", "https://")), item.name)


class StitcherMissingPageTests(unittest.TestCase):
    def _pdf(self, path: Path, text: str) -> None:
        buf_path = path
        c = rl_canvas.Canvas(str(buf_path), pagesize=A4)
        c.drawString(72, 750, text)
        c.showPage()
        c.save()

    def test_stitcher_skips_ballintra_alias_and_omits_missing_sheet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            current = root / "current"
            bulletins = root / "bulletins"
            current.mkdir()
            bulletins.mkdir()
            pdf = current / "drumholm-parish.pdf"
            self._pdf(pdf, "Drumholm parish bulletin for Sunday 23 August 2026.")
            results = [
                SimpleNamespace(
                    key="drumholm-parish",
                    display_name="Drumholm",
                    status="ok",
                    url="https://example.com/drumholm.pdf",
                    file_path=pdf,
                    file_type="pdf",
                    is_stale=False,
                    is_fallback=False,
                ),
                SimpleNamespace(
                    key="ballintra",
                    display_name="Ballintra Parish",
                    status="skipped",
                    url="https://www.facebook.com/donalquinn1959",
                    file_path=None,
                    is_stale=False,
                    is_fallback=False,
                ),
                SimpleNamespace(
                    key="carrigart",
                    display_name="Mevagh",
                    status="skipped",
                    url="https://www.facebook.com/profile.php?id=1",
                    file_path=None,
                    is_stale=False,
                    is_fallback=False,
                ),
            ]
            stitch_mega_pdf(results, current, bulletins, date(2026, 8, 23))
            mega = bulletins / "all_bulletins_2026-08-23.pdf"
            self.assertTrue(mega.exists())
            reader = pypdf.PdfReader(str(mega))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
            self.assertNotIn("Missing & Online-Only", text)
            self.assertNotIn("Ballintra Parish", text)
            self.assertIn("Drumholm (Ballintra)", text)
            index = json.loads(
                (bulletins / "all_bulletins_2026-08-23.pages.json").read_text(encoding="utf-8")
            )
            self.assertIn("drumholm-parish", index["parishes"])
            self.assertEqual(
                index["parishes"]["drumholm-parish"]["display_name"],
                "Drumholm (Ballintra)",
            )
            self.assertNotIn("ballintra", index["parishes"])


if __name__ == "__main__":
    unittest.main()


def test_current_pdf_index_overrides_harvest_status(tmp_path):
    from harvester.diocese_intro import load_mega_page_index

    recipe_dir = tmp_path / "recipes" / "raphoe"
    recipe_dir.mkdir(parents=True)
    for key in ("included", "omitted"):
        (recipe_dir / f"{key}.json").write_text(json.dumps({"display_name": key.title()}))
    mega_dir = tmp_path / "mega_pdf"
    mega_dir.mkdir()
    (mega_dir / "raphoe_mega_bulletin.pages.json").write_text(json.dumps({
        "date": "2026-11-29",
        "parishes": {"included": {"display_name": "Included", "start_page": 1}},
    }))
    assert not load_mega_page_index(tmp_path, "raphoe", expected_week="2026-11-22")
    index = load_mega_page_index(tmp_path, "raphoe", expected_week="2026-11-29")
    summary = build_diocese_week_summary(
        "raphoe",
        recipes_root=recipe_dir.parent,
        parish_status={"included": {"outcome": "stale"}, "omitted": {"outcome": "ok"}},
        published_parishes=index,
    )
    assert (summary.found, summary.total) == (1, 2)
    assert not summary.stale
    assert [item.name for item in summary.missing] == ["Omitted"]
    assert [item.name for item in summary.not_posted] == ["Omitted"]
    html = render_diocese_intro_html(summary)
    assert "Not posted yet this week" in html
    assert "missing from" not in html


def test_groups_each_parish_once_with_usual_day_and_last_date(tmp_path):
    recipe_dir = tmp_path / "recipes" / "raphoe"
    recipe_dir.mkdir(parents=True)
    recipes = {
        "fbonly": {"display_name": "Fb Only", "skip": True, "site_type": "facebook_page",
                   "start_url": "https://www.facebook.com/fbonly"},
        "nothing": {"display_name": "Nothing Online", "skip": True, "site_type": "link_only",
                    "start_url": "https://example.org/parish"},
        "late": {"display_name": "Late Parish", "start_url": "https://late.example/news"},
        "old": {"display_name": "Old Parish", "start_url": "https://old.example/news"},
        "fine": {"display_name": "Fine Parish", "start_url": "https://fine.example/news"},
    }
    for key, rec in recipes.items():
        (recipe_dir / f"{key}.json").write_text(json.dumps(rec))
    status = {
        "late": {"outcome": "stale", "bulletin_date": "2026-11-29"},
        "old": {"outcome": "stale", "bulletin_date": "2026-10-04"},
        "fine": {"outcome": "ok", "bulletin_date": "2026-12-06"},
    }
    # Late twice in recent weeks -> "usually online by Tuesday".
    log = {"late": {"2026-11-22": "2026-11-24T10:00:00+00:00", "2026-11-29": "2026-12-01T10:00:00+00:00"}}
    summary = build_diocese_week_summary(
        "raphoe", recipes_root=recipe_dir.parent, parish_status=status,
        target_date="2026-12-06", arrival_log=log,
    )
    assert [i.name for i in summary.facebook_only] == ["Fb Only"]
    assert [i.name for i in summary.no_online] == ["Nothing Online"]
    assert [(i.name, i.note) for i in summary.not_posted] == [("Late Parish", "usually online by Tuesday")]
    assert [(i.name, i.note) for i in summary.last_known] == [("Old Parish", "04/10/2026")]
    html = render_diocese_intro_html(summary)
    assert NO_ONLINE_HEADING in html and NOT_POSTED_HEADING in html
    assert "usually online by Tuesday" in html
    assert "no newsletter online since 04/10/2026" in html
    assert office_note_html() in html
    assert html.count("Late Parish") == 1 and html.count("Old Parish") == 1


def test_stale_parish_never_says_not_posted_yet(tmp_path):
    """Gortahork-style: newest newsletter is older than last week -> 'no newsletter online since', not 'not posted yet'."""
    recipe_dir = tmp_path / "raphoe"
    recipe_dir.mkdir()
    import json as _json
    for key, name in (("gort-a-choirce", "Gortahork"), ("long-fail", "Longfail"), ("late-one", "Lateone")):
        (recipe_dir / f"{key}.json").write_text(_json.dumps({"display_name": name, "start_url": "https://x.ie/"}))
    status = {
        "gort-a-choirce": {"outcome": "stale", "bulletin_date": None, "last_pdf_week": "2026-11-15", "consecutive_failures": 38},
        "long-fail": {"outcome": "failed", "consecutive_failures": 6},
        "late-one": {"outcome": "stale", "last_pdf_week": "2026-11-29", "consecutive_failures": 1},
    }
    summary = build_diocese_week_summary(
        "raphoe", recipes_root=tmp_path, parish_status=status, target_date="2026-12-06", arrival_log={},
    )
    assert [(i.name, i.note) for i in summary.last_known] == [("Gortahork", "15/11/2026"), ("Longfail", "")]
    assert [i.name for i in summary.not_posted] == ["Lateone"]
    html = render_diocese_intro_html(summary)
    assert "no newsletter online since 15/11/2026" in html
    assert "No newsletter online for some weeks" in html
