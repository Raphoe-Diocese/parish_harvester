from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ocr import generate_bulletin_pages as pages

from ocr.generate_bulletin_pages import (
    PDF_INPAGE_VIEWER_VERSION,
    DioceseConfig,
    _fragment_to_plain_text,
    with_mega_pdf_week,
    build_az_parish_ocr_html,
    desktop_viewer_height_lock_css,
    PAGE_SHAPED_VIEWER_CSS,
    extract_ocr_fragment,
    format_uk_date,
    parse_parish_links,
    pdf_inpage_viewer_boot_js,
    pdf_inpage_viewer_css,
    pdf_inpage_viewer_html,
    pdf_mobile_fallback_boot_js,
    pdf_mobile_fallback_css,
    pdf_mobile_fallback_html,
    prefers_native_pdf_js,
    prepare_ocr_fragment,
    render_az_jump_html,
    render_bulletin_viewer_shell,
    render_ocr_standalone_page,
    render_pdf_standalone_page,
    render_viewer_page,
)


class OcrBulletinPageTests(unittest.TestCase):
    def test_missing_parish_section_never_generates_diocesan_events_or_changes(self):
        with (
            patch.object(pages, "_load_parish_entries", return_value=[("missing", "Missing Parish")]),
            patch.object(pages, "_find_previous_viewer_path", return_value=None),
            patch.object(pages, "split_ocr_by_parish", return_value={}),
            patch.object(pages, "summarise_bulletin") as summary,
            patch.object(pages, "extract_events_with_status") as extract,
            patch.object(pages, "_write_json") as write,
            patch.object(pages, "_update_bulletins_index"),
            patch.object(pages, "write_events_json") as events,
        ):
            pages._write_parish_reader_outputs("derry", "2026-11-22", "Another parish's notices", [])
        summary.assert_not_called()
        extract.assert_not_called()
        self.assertEqual(events.call_args.kwargs["error"], "parish_text_missing")
        self.assertEqual(write.call_args.args[1]["added_lines"], [])

    def test_format_uk_date(self) -> None:
        self.assertEqual(format_uk_date("2026-05-21"), "21/05/2026")
        self.assertEqual(format_uk_date("bad-date"), "bad-date")

    def test_ocr_archive_rejects_monday_dated_weekly_viewer(self) -> None:
        """Report 15 November must not be displaced by OCR labelled Monday 16th."""
        from unittest.mock import patch
        from ocr import generate_bulletin_pages as pages

        self.assertTrue(pages.is_valid_weekly_bulletin_date("2026-11-15"))
        self.assertFalse(pages.is_valid_weekly_bulletin_date("2026-11-16"))
        with self.assertRaisesRegex(ValueError, "Sunday"):
            pages.write_viewer_page(
                "raphoe", "2026-11-16", Path("missing.pdf"), Path("missing.html")
            )

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            sunday = folder / "raphoe-2026-11-15.html"
            monday = folder / "raphoe-2026-11-16.html"
            sunday.write_text("valid weekly edition", encoding="utf-8")
            monday.write_text("wrong day", encoding="utf-8")
            with patch.object(pages, "BULLETINS_DIR", folder):
                listed = pages.scan_viewer_entries()
                self.assertEqual([entry.date for entry in listed], ["2026-11-15"])
                removed = pages.prune_old_viewers()
                self.assertIn(monday, removed)
                self.assertFalse(monday.exists())
                self.assertTrue(sunday.exists())

    def test_ocr_archive_preserves_last_viewer_until_sunday_exists(self) -> None:
        """Wrong-date pages are hidden but not destroyed without a replacement."""
        from unittest.mock import patch
        from ocr import generate_bulletin_pages as pages

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            monday = folder / "raphoe-2026-11-16.html"
            monday.write_text("wrong date", encoding="utf-8")
            with patch.object(pages, "BULLETINS_DIR", folder):
                self.assertEqual(pages.scan_viewer_entries(), [])
                self.assertEqual(pages.prune_old_viewers(), [])
                self.assertTrue(monday.exists())

    def test_mega_pdf_week_stamp_busts_phone_cache(self) -> None:
        href = "/mega_pdf/clogher_mega_bulletin.pdf"
        self.assertEqual(
            with_mega_pdf_week(href, "2026-09-06"),
            "/mega_pdf/clogher_mega_bulletin.pdf?d=2026-09-06",
        )
        self.assertEqual(
            with_mega_pdf_week(href, "06/09/2026"),
            "/mega_pdf/clogher_mega_bulletin.pdf?d=2026-09-06",
        )
        self.assertEqual(
            with_mega_pdf_week(href + "?d=2026-09-06", "2026-09-06"),
            href + "?d=2026-09-06",
        )
        self.assertEqual(with_mega_pdf_week(href, ""), href)
        self.assertEqual(
            with_mega_pdf_week("/parishes/foo.pdf", "2026-09-06"),
            "/parishes/foo.pdf",
        )
        self.assertEqual(
            with_mega_pdf_week(
                href, "2026-09-06", harvested_at="2026-09-10T23:24:25Z"
            ),
            "/mega_pdf/clogher_mega_bulletin.pdf?d=2026-09-06&h=20260910T2324",
        )
        self.assertEqual(
            with_mega_pdf_week(
                href + "?d=2026-09-06",
                "2026-09-06",
                harvested_at="2026-09-10T21:27:16+00:00",
            ),
            href + "?d=2026-09-06&h=20260910T2127",
        )
        self.assertEqual(
            with_mega_pdf_week(
                href + "?d=2026-09-06&h=20260910T2127",
                "2026-09-06",
                harvested_at="2026-09-10T23:24:25Z",
            ),
            href + "?d=2026-09-06&h=20260910T2324",
        )

    def test_fragment_to_plain_text_unescapes_double_encoded_entities(self) -> None:
        plain = _fragment_to_plain_text("St. Mary&amp;#x27;s Church")
        self.assertIn("St. Mary's Church", plain)
        self.assertNotIn("&amp;", plain)
        self.assertNotIn("&#x27;", plain)

    def test_parse_parish_links_uses_first_url_after_header(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            evidence = Path(tmpdir) / "bulletin_urls.txt"
            evidence.write_text(
                "# --- Parish One ---\n"
                "# comment\n"
                "https://example.com/one\n"
                "https://example.com/one-older\n"
                "\n"
                "# --- Parish Two ---\n"
                "https://example.com/two\n",
                encoding="utf-8",
            )

            self.assertEqual(
                parse_parish_links(evidence),
                [
                    ("Parish One", "https://example.com/one"),
                    ("Parish Two", "https://example.com/two"),
                ],
            )

    def test_extract_ocr_fragment_and_render_viewer_page(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            ocr_html = tmp / "bulletin.html"
            ocr_html.write_text(
                "<html><body><div class=\"scrollable-viewer\">"
                "<h2>Page 1</h2><p>Call 028 1234 5678</p><hr><h2>Page 2</h2><p>Email test@example.com</p>"
                "</div></body></html>",
                encoding="utf-8",
            )
            fragment = extract_ocr_fragment(ocr_html)
            self.assertIn("<h3>PAGE 1</h3>", fragment)
            self.assertIn("<h3>PAGE 2</h3>", fragment)

            standalone = tmp / "standalone.html"
            standalone.write_text(
                "<html><body>"
                '<div class="ocr-body" id="ocr-text">'
                "<p>Standalone body from the parish OCR page.</p>"
                "</div>"
                '<p class="note-box">Auto-generated from the bulletin PDF.</p>'
                "</body></html>",
                encoding="utf-8",
            )
            standalone_fragment = extract_ocr_fragment(standalone)
            self.assertIn("Standalone body from the parish OCR page.", standalone_fragment)

            config = DioceseConfig(
                key="test",
                display_name="Test Diocese",
                headline="TEST DIOCESE BIG BULLETIN",
                evidence_path=tmp / "unused.txt",
                pdf_filename="test_mega_bulletin.pdf",
            )

            html_output = render_viewer_page(
                config=config,
                bulletin_date="2026-05-19",
                page_count=2,
                ocr_fragment=fragment,
                parish_links=[("Parish One", "https://example.com/one")],
            )

            self.assertIn("Test parish newsletters", html_output)
            self.assertIn("../mega_pdf/test_mega_bulletin.pdf?d=2026-05-19", html_output)
            self.assertIn("PARISHES: NEWSLETTER LINKS", html_output.upper())
            self.assertIn("https://example.com/one", html_output)
            self.assertIn("Generated for 19/05/2026.", html_output)
            self.assertIn("id=\"ocr-match-count\"", html_output)
            self.assertIn("id=\"ocr-prev\"", html_output)
            self.assertIn("id=\"ocr-next\"", html_output)
            self.assertNotIn("Jump to OCR Text", html_output)
            self.assertIn("Tap to read the text version", html_output)
            self.assertIn("mobile-jump", html_output)
            self.assertIn("pdf-wait-note", html_output)
            self.assertIn("can take a few moments to open", html_output)
            self.assertNotIn('class="mobile-jump-download"', html_output)
            self.assertNotIn("#panel-pdf .az-row { display: none !important; }", html_output)
            self.assertIn('href="#panel-ocr"', html_output)
            self.assertIn("test-2026-05-19-ocr.html", html_output)
            self.assertNotIn("Next page →", html_output)
            self.assertNotIn("pdf-controls", html_output)
            self.assertIn("pdf-frame-wrap", html_output)
            self.assertIn('target="_blank"', html_output)
            # One Open PDF / Download pair on the box; OCR keeps its text tab.
            self.assertNotIn("Distraction-free view", html_output)
            self.assertIn("test-2026-05-19-ocr.html", html_output)
            self.assertIn("Open PDF", html_output)
            self.assertIn("pdf-force-download", html_output)
            self.assertIn("justify-content: flex-start", html_output)
            self.assertIn("Open text in new tab", html_output)
            # OCR search must remain available.
            self.assertIn('id="ocr-search"', html_output)
            self.assertIn('id="ocr-prev"', html_output)
            self.assertIn('id="ocr-next"', html_output)
            self.assertIn("Jump to a parish", html_output)
            self.assertIn("maxInnerScroll", html_output)
            self.assertIn(".pdf-inpage-pages, #ocr-panel", html_output)
            self.assertIn("data-pp-scroll-top", html_output)
            self.assertIn("inner-2", html_output)
            self.assertIn("parishPressBindScrollTopBoxes", html_output)
            # PDF is shown immediately (no tab click) — the PDF and OCR
            # panels are both always visible, stacked, matching Frank's
            # reference page layout (Frank feedback, round 2).
            self.assertNotIn("switchTab", html_output)
            self.assertNotIn("tab-btn", html_output)
            self.assertNotIn('role="tablist"', html_output)
            self.assertIn("Original PDF", html_output)
            self.assertIn("Text version", html_output)
            self.assertNotIn("PRO TIP", html_output.upper())
            self.assertNotIn("callout-tip", html_output)
            self.assertNotIn("🔗 Site", html_output)
            self.assertIn("min-height: 850px", html_output)
            self.assertIn("height: 850px", html_output)
            self.assertIn("max-height: 850px", html_output)
            self.assertRegex(
                html_output,
                r"#ocr-panel\s*\{[^}]*min-height:\s*850px",
            )
            self.assertRegex(
                html_output,
                r"#ocr-panel\s*\{[^}]*height:\s*850px",
            )
            self.assertRegex(
                html_output,
                r"#ocr-panel\s*\{[^}]*max-height:\s*850px",
            )
            self.assertRegex(
                html_output,
                r"#ocr-panel\s*\{[^}]*overflow:\s*auto",
            )
            self.assertRegex(
                html_output,
                r"#ocr-panel\s*\{[^}]*overflow-y:\s*auto",
            )
            self.assertNotRegex(
                html_output,
                r"#ocr-panel\s*\{(?![^}]*aspect-ratio)[^}]*height:\s*auto",
            )
            self.assertRegex(
                html_output,
                r"\.pdf-frame-wrap\s*\{[^}]*min-height:\s*850px",
            )
            self.assertRegex(
                html_output,
                r"\.pdf-inpage-pages\s*\{[^}]*height:\s*850px",
            )
            self.assertRegex(
                html_output,
                r"\.pdf-inpage-pages\s*\{[^}]*min-height:\s*850px",
            )
            self.assertRegex(
                html_output,
                r"\.pdf-inpage-pages\s*\{[^}]*max-height:\s*850px",
            )
            self.assertRegex(
                html_output,
                r"\.pdf-inpage-pages\s*\{[^}]*overflow:\s*auto",
            )
            self.assertNotRegex(
                html_output,
                r"\.pdf-inpage-pages\s*\{(?![^}]*aspect-ratio)[^}]*height:\s*auto",
            )
            self.assertNotIn("85vh", html_output)
            # Tablet/phone: locked 450px visible boxes (not desktop 850px).
            self.assertIn("@media (max-width: 1024px)", html_output)
            self.assertIn("min-height: 450px", html_output)
            self.assertIn("height: 450px", html_output)
            self.assertIn("max-height: 450px", html_output)
            self.assertIn("Georgia", html_output)
            self.assertIn("Download all (PDF)", html_output)
            self.assertIn("pdf-fullscreen-btn", html_output)
            self.assertIn(".pdf-frame-wrap .fullscreen-btn { display: none !important; }", html_output)
            # Desktop + mobile: hide the raw-PDF iframe and show stacked PDF.js pages.
            self.assertIn("pdf-inpage-viewer", html_output)
            self.assertIn("/assets/pdf-inpage-viewer.js?v=20261130a", html_output)
            self.assertIn("data-pdf-src", html_output)
            self.assertIn("data-pdf-preview", html_output)
            self.assertIn("test_mega_bulletin_p1.jpg", html_output)
            self.assertIn('rel="preload"', html_output)
            self.assertIn("data-pdf-url", html_output)
            self.assertIn("<iframe", html_output)
            self.assertNotRegex(html_output, r"<iframe[^>]+src=")
            self.assertIn("is-native-pdf", html_output)
            self.assertIn("display: flex !important", html_output)
            self.assertIn(".pdf-frame-wrap iframe", html_output)
            self.assertIn("display: none !important", html_output)
            self.assertNotIn("pdf-inpage-prev", html_output)
            self.assertNotIn("pdf-inpage-next", html_output)
            self.assertNotIn("pdf-inpage-page-label", html_output)
            self.assertNotIn("pdf-inpage-nav", html_output)
            media_idx = html_output.find("@media (max-width: 1024px)")
            self.assertGreaterEqual(media_idx, 0)
            media_chunk = html_output[media_idx : media_idx + 900]
            self.assertIn("min-height: 450px", media_chunk)
            self.assertNotIn('id="pdf-inpage-viewer" hidden', html_output)
            # PDF section must appear before the OCR section in document order.
            self.assertLess(
                html_output.index("Original PDF"),
                html_output.index("Text version"),
            )

    def test_render_pdf_standalone_page(self) -> None:
        config = DioceseConfig(
            key="test",
            display_name="Test Diocese",
            headline="TEST DIOCESE BIG BULLETIN",
            evidence_path=Path("unused.txt"),
            pdf_filename="test_mega_bulletin.pdf",
        )
        html_output = render_pdf_standalone_page(
            config=config,
            bulletin_date="2026-05-19",
            pdf_href="../mega_pdf/test_mega_bulletin.pdf",
            viewer_href="test-2026-05-19.html",
        )
        self.assertIn("../mega_pdf/test_mega_bulletin.pdf", html_output)
        self.assertIn('href="test-2026-05-19.html"', html_output)
        self.assertIn("<iframe", html_output)
        self.assertIn("data-pdf-url", html_output)
        self.assertNotRegex(html_output, r"<iframe[^>]+src=")
        self.assertIn("embed-mode", html_output)
        self.assertIn("pdf-inpage-viewer", html_output)
        self.assertIn("/assets/pdf-inpage-viewer.js?v=20261130a", html_output)
        self.assertIn("data-pdf-src", html_output)
        self.assertIn("data-pdf-preview", html_output)
        self.assertIn("test_mega_bulletin_p1.jpg", html_output)
        self.assertIn('rel="preload"', html_output)
        self.assertNotIn("pdf-inpage-prev", html_output)
        self.assertNotIn("pdf-inpage-next", html_output)
        self.assertNotIn("pdf-inpage-page-label", html_output)

    def test_mobile_pdf_inpage_viewer_helpers(self) -> None:
        """PDF.js in-page viewer stacks pages for scroll; Open PDF / Download stay."""
        det = prefers_native_pdf_js()
        self.assertIn("prefersNativePdf", det)
        self.assertIn("Android", det)
        self.assertIn("iPhone", det)
        self.assertIn("maxTouchPoints", det)

        panel = pdf_inpage_viewer_html("../mega_pdf/raphoe_mega_bulletin.pdf")
        self.assertIn('id="pdf-inpage-viewer"', panel)
        self.assertIn('data-pdf-src="../mega_pdf/raphoe_mega_bulletin.pdf"', panel)
        self.assertIn('data-pdf-preview="../mega_pdf/raphoe_mega_bulletin_p1.jpg"', panel)
        self.assertIn('class="pdf-first-preview"', panel)
        self.assertIn('src="../mega_pdf/raphoe_mega_bulletin_p1.jpg"', panel)
        self.assertIn("pdf-inpage-pages", panel)
        self.assertIn("Open PDF", panel)
        self.assertIn("Download", panel)
        self.assertIn("pdf-open-newtab", panel)
        self.assertIn('target="_blank"', panel)
        self.assertIn("noopener noreferrer", panel)
        self.assertNotIn("pdf-inpage-prev", panel)
        self.assertNotIn("pdf-inpage-next", panel)
        self.assertNotIn("pdf-inpage-page-label", panel)
        self.assertNotIn("Previous page", panel)
        self.assertNotIn("Next page", panel)
        self.assertEqual(panel, pdf_mobile_fallback_html("../mega_pdf/raphoe_mega_bulletin.pdf"))

        boot = pdf_inpage_viewer_boot_js()
        self.assertIn("is-native-pdf", boot)
        self.assertIn("pdf-frame-wrap", boot)
        self.assertIn("removeAttribute('src')", boot)
        self.assertIn("/assets/pdf-inpage-viewer.js?v=20261130a", boot)
        self.assertNotIn("prefersNativePdf", boot)
        self.assertNotIn("narrowViewport", boot)
        self.assertEqual(boot, pdf_mobile_fallback_boot_js())

        css = pdf_inpage_viewer_css()
        self.assertIn("@media (max-width: 1024px)", css)
        self.assertIn("display: flex !important", css)
        self.assertIn(".pdf-frame-wrap iframe", css)
        self.assertIn("min-height: 850px", css)
        self.assertIn("height: 850px", css)
        self.assertIn("max-height: 850px", css)
        self.assertNotIn("85vh", css)
        self.assertIn("min-height: 450px", css)
        self.assertIn("height: 450px", css)
        self.assertIn("max-height: 450px", css)
        self.assertIn("overflow: auto", css)
        self.assertIn(".pdf-inpage-viewer", css)
        self.assertRegex(css, r"\.pdf-inpage-pages\s*\{[^}]*height:\s*850px")
        self.assertRegex(css, r"\.pdf-inpage-pages\s*\{[^}]*min-height:\s*850px")
        self.assertRegex(css, r"\.pdf-inpage-pages\s*\{[^}]*max-height:\s*850px")
        self.assertRegex(css, r"\.pdf-inpage-pages\s*\{[^}]*overflow:\s*auto")
        self.assertNotRegex(css, r"\.pdf-inpage-pages\s*\{(?![^}]*aspect-ratio)[^}]*height:\s*auto")
        self.assertRegex(css, r"#ocr-panel\s*\{[^}]*height:\s*850px")
        self.assertRegex(css, r"#ocr-panel\s*\{[^}]*overflow:\s*auto")
        self.assertNotRegex(css, r"#ocr-panel\s*\{(?![^}]*aspect-ratio)[^}]*height:\s*auto")
        self.assertNotRegex(css, r"#ocr-panel\s*\{[^}]*overflow:\s*visible")
        self.assertRegex(css, r"\.pdf-frame-wrap[^{]*\{[^}]*overflow:\s*hidden")
        self.assertRegex(css, r"\.pdf-frame-wrap[^{]*\{[^}]*height:\s*850px")
        self.assertIn(".pdf-inpage-viewer", css)
        self.assertIn(".pdf-inpage-pages", css)
        self.assertNotIn("pdf-inpage-nav", css)
        self.assertEqual(css, pdf_mobile_fallback_css())

    def test_desktop_850_lock_covers_windows_narrower_than_1025px(self) -> None:
        """A half-screen desktop window is not a phone.

        The 450px lock is ``max-width: 1024px``, and Windows display scaling,
        browser zoom and half-screen windows all report a CSS width under
        1024px — that is how Frank's desktop kept getting 450px boxes. The
        desktop lock must come after the 450px lock (last block wins) and must
        use ``!important`` so old generated HTML cannot undercut it.
        """
        lock = desktop_viewer_height_lock_css()
        self.assertIn("@media (min-width: 701px) and (min-height: 501px)", lock)
        for selector in (".pdf-inpage-pages", "#ocr-panel"):
            self.assertIn(selector, lock)
        self.assertIn("height: 850px !important", lock)
        self.assertIn("min-height: 850px !important", lock)
        self.assertIn("max-height: 850px !important", lock)
        self.assertIn("overflow: auto !important", lock)
        self.assertNotIn("85vh", lock)
        media = lock.split(PAGE_SHAPED_VIEWER_CSS)[0]
        self.assertNotIn("height: auto", media)
        self.assertNotIn("450px", media)
        # 11/12/2026 (Frank): A4-shaped boxes come last and win on every screen.
        self.assertTrue(lock.endswith(PAGE_SHAPED_VIEWER_CSS))
        self.assertIn("aspect-ratio:210/297", PAGE_SHAPED_VIEWER_CSS)
        self.assertIn("aspect-ratio:210/305", PAGE_SHAPED_VIEWER_CSS)

        css = pdf_inpage_viewer_css()
        self.assertIn(lock, css)
        self.assertLess(
            css.index("@media (max-width: 1024px)"),
            css.index("@media (min-width: 701px)"),
        )

        # Every page built from the generator carries the lock, and the runtime
        # stylesheet (which wins on already-published pages) matches it.
        viewer_js = Path("docs/assets/pdf-inpage-viewer.js").read_text(encoding="utf-8")
        self.assertIn("@media (min-width:701px) and (min-height:501px){", viewer_js)
        self.assertLess(
            viewer_js.index("@media (max-width:1024px){"),
            viewer_js.index("@media (min-width:701px) and (min-height:501px){"),
        )

    def test_render_bulletin_viewer_shell_is_shared_canonical_design(self) -> None:
        """harvester.page_renderer.render_diocese_raphoe_page also calls this —
        this is the single source of truth for the bulletin viewer design."""
        html_output = render_bulletin_viewer_shell(
            page_title="Example Diocese Collated Bulletin",
            diocese_label="EXAMPLE",
            display_name="Example Diocese",
            headline="Example Collated Bulletin",
            meta_line="This week's bulletin — 19/05/2026.",
            back_href="../../index.html",
            back_label="← Back to home",
            pdf_href="https://example.com/example_mega_bulletin.pdf",
            pdf_download_href="https://example.com/example_mega_bulletin.pdf",
            pdf_standalone_href="https://example.com/example-pdf.html",
            ocr_standalone_href="https://example.com/example-ocr.html",
            ocr_fragment="<p>Sunday mass at 10am</p>",
            parish_section_heading="EXAMPLE Parishes with Working Bulletin Links",
            parish_links_html='<ul class="parish-grid"><li>Example Parish</li></ul>',
        )
        self.assertIn("Sunday mass at 10am", html_output)
        self.assertIn('href="/favicon.png"', html_output)
        self.assertIn('id="panel-pdf"', html_output)
        self.assertIn('id="panel-ocr"', html_output)
        self.assertIn("https://example.com/example-ocr.html", html_output)
        self.assertIn("← Back to home", html_output)
        self.assertNotIn("callout-tip", html_output)
        self.assertNotIn("PRO TIP", html_output.upper())
        self.assertIn("min-height: 850px", html_output)
        self.assertIn("height: 850px", html_output)
        self.assertIn("max-height: 850px", html_output)
        self.assertRegex(
            html_output,
            r"#ocr-panel\s*\{[^}]*min-height:\s*850px",
        )
        self.assertRegex(
            html_output,
            r"#ocr-panel\s*\{[^}]*height:\s*850px",
        )
        self.assertRegex(
            html_output,
            r"#ocr-panel\s*\{[^}]*max-height:\s*850px",
        )
        self.assertRegex(
            html_output,
            r"#ocr-panel\s*\{[^}]*overflow:\s*auto",
        )
        self.assertRegex(
            html_output,
            r"#ocr-panel\s*\{[^}]*overflow-y:\s*auto",
        )
        self.assertNotRegex(
            html_output,
            r"#ocr-panel\s*\{(?![^}]*aspect-ratio)[^}]*height:\s*auto",
        )
        self.assertRegex(
            html_output,
            r"\.pdf-frame-wrap\s*\{[^}]*min-height:\s*850px",
        )
        self.assertRegex(
            html_output,
            r"\.pdf-inpage-pages\s*\{[^}]*height:\s*850px",
        )
        self.assertRegex(
            html_output,
            r"\.pdf-inpage-pages\s*\{[^}]*min-height:\s*850px",
        )
        self.assertRegex(
            html_output,
            r"\.pdf-inpage-pages\s*\{[^}]*max-height:\s*850px",
        )
        self.assertRegex(
            html_output,
            r"\.pdf-inpage-pages\s*\{[^}]*overflow:\s*auto",
        )
        self.assertNotRegex(
            html_output,
            r"\.pdf-inpage-pages\s*\{(?![^}]*aspect-ratio)[^}]*height:\s*auto",
        )
        self.assertRegex(
            html_output,
            r"\.pdf-inpage-viewer,\s*\n\s*\.pdf-mobile-fallback\s*\{[^}]*min-height:\s*850px",
        )
        self.assertNotIn("85vh", html_output)
        self.assertIn("@media (max-width: 1024px)", html_output)
        self.assertIn("min-height: 450px", html_output)
        self.assertIn("height: 450px", html_output)
        self.assertIn("max-height: 450px", html_output)
        self.assertNotIn("parish-site-link", html_output)
        self.assertIn("mobile-jump", html_output)
        self.assertIn("Tap to read the text version", html_output)
        self.assertIn('id="ocr-search"', html_output)
        self.assertIn("ocr-sticky-chrome", html_output)
        self.assertIn(".ocr-sticky-chrome.is-searching", html_output)
        self.assertIn("syncOcrSearchSticky", html_output)
        self.assertIn("position: sticky", html_output)
        self.assertIn('id="scroll-top-btn"', html_output)
        self.assertIn("Georgia", html_output)
        self.assertIn("pdf-inpage-viewer", html_output)
        self.assertIn("/assets/pdf-inpage-viewer.js?v=20261130a", html_output)
        self.assertIn("block: 'start'", html_output)
        self.assertNotIn("block: 'center'", html_output)
        self.assertIn("is-native-pdf", html_output)
        self.assertNotIn("pdf-inpage-prev", html_output)
        self.assertNotIn("pdf-inpage-next", html_output)
        self.assertNotIn("pdf-inpage-page-label", html_output)
        self.assertNotIn('id="pdf-inpage-viewer" hidden', html_output)

    def test_az_row_is_one_compact_letter_row_per_viewer(self) -> None:
        """One letter row, only letters that have a parish, jump inside the box."""
        row = render_az_jump_html(
            ["Tawnawilly", "Templecrone", "Mevagh", "Milford Kilkeel", "Annagry"],
            target="pdf",
        )
        # Gone: the tall grouped list with a heading and <ul> per letter.
        for dead in ("az-jump-group", "az-jump-link", "az-jump-letters", "<ul>", "<h3>"):
            self.assertNotIn(dead, row)
        self.assertIn('class="az-row"', row)
        self.assertEqual(row.count('class="az-letter"'), 3)  # A, M, T only
        for absent in ("B", "C", "D"):
            self.assertNotIn(f'aria-label="Jump to {absent}', row)
        # T jumps to the first T parish; M carries both so the jump still lands
        # when Mevagh has no page in this viewer.
        self.assertIn('data-az-names="Tawnawilly|Templecrone"', row)
        self.assertIn('data-az-names="Mevagh|Milford Kilkeel"', row)
        self.assertIn('data-az-target="pdf"', row)
        self.assertNotIn("Tap to enlarge", row)
        self.assertNotIn("az-expand", row)
        self.assertEqual(render_az_jump_html([], target="ocr"), "")

    def test_ocr_search_sits_above_the_letter_and_zoom_rows(self) -> None:
        """Frank 24/08/2026: "where is the search bar gone!!!".

        It was fourth in the OCR block — letters, then Open text in new tab,
        then a full-width text-size bar, then search. On a short window that
        pushed it off screen. Search now comes first, and the letters share one
        row with the text-size controls so neither hides the other.
        """
        html_output = render_bulletin_viewer_shell(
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
            ocr_fragment=(
                '<header class="ocr-parish-masthead" id="ocr-parish-tawnawilly"'
                ' data-parish-name="Tawnawilly">'
                '<h2 class="ocr-parish-name">Tawnawilly</h2></header>'
            ),
            parish_section_heading="RAPHOE Parishes with Working Bulletin Links",
            parish_links_html='<ul class="parish-grid"><li class="parish-item">Tawnawilly</li></ul>',
            az_names=["Tawnawilly", "Mevagh"],
            parish_page_index={"Tawnawilly": 26},
        )
        panel = html_output.split('<div id="panel-ocr"', 1)[1].split('<div id="ocr-panel"', 1)[0]
        search_at = panel.index('id="ocr-search"')
        letters_at = panel.index('class="az-row"')
        zoom_at = panel.index('class="ocr-zoom-bar"')
        quiet_at = panel.index("Open text in new tab")
        self.assertIn('class="ocr-open-text"', panel)
        self.assertLess(panel.index('class="ocr-controls-row"'), quiet_at)
        self.assertLess(search_at, letters_at, "search must come before the letter row")
        self.assertLess(search_at, zoom_at, "search must come before the text-size bar")
        self.assertLess(search_at, quiet_at)
        # Letters and text size live in one row, sticky search stays outside
        # #ocr-panel.
        self.assertIn('class="ocr-controls-row"', panel)
        self.assertLess(panel.index('class="ocr-controls-row"'), letters_at)
        self.assertLess(panel.index('class="ocr-controls-row"'), zoom_at)
        self.assertIn("ocr-sticky-chrome", panel)
        self.assertIn('<label class="ocr-search-label" for="ocr-search">', panel)
        self.assertIn('class="ocr-zoom-label"', panel)
        # A letter jump moves text inside a locked box, so flag where it landed.
        self.assertIn("flashLanding", html_output)
        self.assertIn(".az-landed {", html_output)
        self.assertIn("landInBox", html_output)
        self.assertIn("ocr-parish-' + slugOf(name)", html_output)
        # Retry is no longer PDF-only: the OCR panel is rebuilt when a search
        # is cleared, so an OCR letter click must retry too.
        self.assertNotIn("target === 'pdf' && (tries || 0) < 12", html_output)
        jump_pdf = html_output.split("function jumpPdf", 1)[1].split("function jumpOcr", 1)[0]
        self.assertIn("parishPressScrollPdfToPage(page)", jump_pdf)
        self.assertIn("slots after page 1 do not exist yet", jump_pdf)
        self.assertLess(
            jump_pdf.index("parishPressScrollPdfToPage(page)"),
            jump_pdf.index("[data-page="),
            "Jump-to must start before it looks for a painted slot",
        )
        # The first PDF page used to be sized before the scrollbar appeared,
        # leaving a horizontal scrollbar under a strip of the bulletin. Derry
        # also has one link annotation whose PDF rect lands ~2100px off the
        # page, which stretched the box's scrollWidth on its own.
        self.assertIn("scrollbar-gutter: stable", html_output)
        self.assertRegex(html_output, r"\.pdf-inpage-page-slot \{[^}]*max-width: 100%")
        self.assertRegex(html_output, r"\.pdf-link-layer \{[^}]*overflow: hidden")
        # Phone and desktop both hide sideways overflow so the page fits the box.
        self.assertGreaterEqual(
            html_output.count(".pdf-inpage-pages { overflow-x: hidden !important; }"), 2
        )
        self.assertNotIn(".pdf-inpage-pages { overflow-x: auto !important; }", html_output)
        self.assertNotIn(".pdf-inpage-page-slot { max-width: none; }", html_output)

    def test_mobile_enlarges_only_the_tapped_panel(self) -> None:
        """Enlarge control is gone. Letter rows stay; boxes stay locked."""
        html_output = render_bulletin_viewer_shell(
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
            ocr_fragment='<header class="ocr-parish-masthead"><h2 class="ocr-parish-name">Tawnawilly</h2></header>',
            parish_section_heading="RAPHOE Parishes with Working Bulletin Links",
            parish_links_html='<ul class="parish-grid"><li class="parish-item">Tawnawilly</li></ul>',
            az_names=["Tawnawilly", "Mevagh"],
            parish_page_index={"Tawnawilly": 26},
        )
        self.assertEqual(html_output.count('class="az-row"'), 2)
        self.assertNotIn("Tap to enlarge</button>", html_output)
        self.assertNotIn("Tap to shrink</button>", html_output)
        self.assertNotIn("Tap to enlarge", html_output)
        self.assertNotIn("Tap to shrink", html_output)
        self.assertNotIn('class="az-expand"', html_output)
        self.assertNotIn("toggleExpand", html_output)
        self.assertNotIn(".az-expand { display: inline-block; }", html_output)
        self.assertIn(".az-expand { display: none", html_output)
        self.assertIn('class="az-letter"', html_output)
        self.assertIn('data-az-target="pdf"', html_output)
        self.assertIn('data-az-target="ocr"', html_output)
        self.assertRegex(html_output, r"#ocr-panel \{[^}]*height: 850px")

    def test_pdf_inpage_viewer_asset_streams_first_page(self) -> None:
        assets = Path(__file__).resolve().parent.parent / "docs" / "assets"
        viewer = assets / "pdf-inpage-viewer.js"
        self.assertTrue(viewer.is_file(), "docs/assets/pdf-inpage-viewer.js must exist for live pages")
        self.assertEqual(PDF_INPAGE_VIEWER_VERSION, "20261130a")
        text = viewer.read_text(encoding="utf-8")
        self.assertIn("pdfjs", text.lower())
        self.assertIn("disableAutoFetch", text)
        self.assertIn("disableStream", text)
        self.assertIn("disableRange", text)
        self.assertIn("disableStream: true", text)
        self.assertIn("disableRange: false", text)
        self.assertNotIn("disableStream: false", text)
        self.assertNotIn("iframe.src = pdfUrl", text)
        self.assertIn("PDFDataRangeTransport", text)
        self.assertIn("requestDataRange", text)
        self.assertIn("pdfByteLength", text)
        self.assertIn('method: "HEAD"', text)
        self.assertIn("data-pdf-preview", text)
        self.assertIn("pdf-first-preview", text)
        self.assertIn("waitPreview", text)
        self.assertIn("startMegaNow", text)
        self.assertIn("Start the mega GET immediately", text)
        self.assertIn("WHOLE_FILE_MAX", text)
        self.assertIn("fetchWholePdf", text)
        self.assertIn("prefetchPdfBytes", text)
        self.assertIn("pdf-force-download", text)
        self.assertIn("pdf-open-newtab", text)
        self.assertIn("Do not preventDefault", text)
        self.assertIn("savePdfBlob", text)
        self.assertIn("justify-content:flex-start", text.replace(" ", ""))
        self.assertIn("fullscreen-btn{display:none!important}", text)
        self.assertIn("arrayBuffer", text)
        self.assertIn("openRangePdf", text)
        self.assertIn("function tryScroll", text)
        scroll_fn = text[text.find("window.parishPressScrollPdfToPage") : text.find("function loadScript")]
        self.assertIn("startMegaNow", scroll_fn)
        self.assertIn("tries++ < 80", scroll_fn)
        self.assertNotIn("openWholePdf", text)
        self.assertNotIn("disableStream: phone", text)
        self.assertNotIn("disableRange: phone", text)
        self.assertNotIn("var first = phone", text)
        self.assertIn("/assets/pdf.min.js", text)
        self.assertIn("/assets/pdf.worker.min.js", text)
        self.assertNotIn("cdnjs.cloudflare.com", text)
        self.assertNotIn("cdn.jsdelivr.net", text)
        self.assertNotIn("docs.google.com", text)
        self.assertIn("rangeChunkSize: 262144", text)
        self.assertTrue((assets / "pdf.min.js").is_file(), "self-hosted pdf.min.js must ship")
        self.assertTrue((assets / "pdf.worker.min.js").is_file(), "self-hosted pdf.worker.min.js must ship")
        self.assertIn("is-native-pdf", text)
        self.assertIn("stackAllPages", text)
        self.assertIn("IntersectionObserver", text)
        self.assertIn("fixMobilePdfLinks", text)
        self.assertIn("isPhone", text)
        self.assertIn("numPages", text)
        self.assertIn("getAnnotations", text)
        self.assertIn("pdf-annot-link", text)
        self.assertIn('target = "_blank"', text)
        self.assertIn("noopener noreferrer", text)
        compact = text.replace(" ", "")
        self.assertIn("min-height:850px", compact)
        self.assertIn("height:850px!important", compact)
        self.assertIn("max-height:850px!important", compact)
        self.assertIn("overflow:auto!important", compact)
        self.assertIn("overflow-y:auto!important", compact)
        self.assertIn("height:450px!important", compact)
        self.assertIn("max-height:450px!important", compact)
        self.assertRegex(
            text,
            r"\.pdf-inpage-pages\{[^}]*height:850px!important",
        )
        self.assertRegex(
            text,
            r"\.pdf-inpage-pages\{[^}]*max-height:850px!important",
        )
        self.assertRegex(
            text,
            r"\.pdf-inpage-pages\{[^}]*overflow:auto!important",
        )
        self.assertNotRegex(
            text,
            r"\.pdf-inpage-pages\{(?![^}]*aspect-ratio)[^}]*height:auto!important",
        )
        self.assertNotRegex(
            text,
            r"\.pdf-inpage-pages\{[^}]*overflow:visible!important",
        )
        self.assertNotRegex(
            text,
            r"\.pdf-inpage-pages\{[^}]*overflow:visible",
        )
        self.assertNotIn("Show PDF", text)
        self.assertNotIn("armPhoneTapToLoad", text)
        self.assertNotIn("data-pdf-tapped", text)
        self.assertNotIn("data-pdf-show", text)
        self.assertNotIn("fillPhoneNativeLink", text)
        self.assertNotIn("pdf-phone-native", text)
        self.assertNotIn("is-phone-native", text)
        self.assertNotIn("This week's PDF", text)
        self.assertNotIn("PDF.js is desktop-only", text)
        self.assertNotIn("armPhonePdfNewTab", text)
        self.assertNotIn("hidePhoneJumpRows", text)
        self.assertNotIn("pdf-phone-open", text)
        self.assertNotIn("data-pdf-phone-tab", text)
        self.assertIn("beginMega();", text)
        self.assertIn("function run()", text)
        run_idx = text.find("function run()")
        run_end = text.find("if (document.readyState", run_idx)
        run_fn = text[run_idx:run_end]
        self.assertGreater(run_idx, 0)
        self.assertNotIn("loadPdfJs()", run_fn)
        self.assertIn("startViewer(host, pdfUrl)", run_fn)
        self.assertNotIn("fillPhoneNativeLink", run_fn)
        self.assertNotIn("isMobileView()", run_fn)
        load_idx = text.find("function loadPdfJs()")
        load_fn = text[load_idx:text.find("function resolvePdfUrl")]
        self.assertNotIn("isMobileView()", load_fn)
        start_head = text[text.find("function startViewer"):text.find("function activateWrap")]
        self.assertNotIn("if (isMobileView()) return;", start_head)
        pw_start = text.find("function pageWidth")
        pw_end = text.find("function ensureSlot", pw_start)
        self.assertGreater(pw_start, 0)
        self.assertGreater(pw_end, pw_start)
        page_width_fn = text[pw_start:pw_end]
        self.assertIn("clientWidth", page_width_fn)
        self.assertNotIn("720", page_width_fn)
        self.assertNotIn("Math.max(boxWidth, 720)", text)
        self.assertNotIn("overflow-x:auto!important", text.replace(" ", ""))
        self.assertIn("overflow-x:hidden!important", text.replace(" ", ""))
        self.assertIn("orientationchange", text)
        self.assertIn("Math.min(window.devicePixelRatio || 1, 2)", text)
        self.assertNotIn("Math.min(dpr, 1)", text)
        landing = Path(__file__).resolve().parent.parent / "docs" / "index.html"
        landing_html = landing.read_text(encoding="utf-8")
        self.assertIn('class="live-btn primary"', landing_html)
        self.assertNotRegex(landing_html, r'class="live-btn primary"[^>]*target="_blank"')
        self.assertNotRegex(landing_html, r"_mega_bulletin\.pdf\" target=\"_blank\"")
        try:
            generated = __import__("harvester.site_builder", fromlist=["_landing_page"])._landing_page(
                [{"key": "raphoe", "name": "Raphoe", "dot": "⚪", "updated": "27/08/2026"}]
            )
        except ModuleNotFoundError as exc:
            if "playwright" not in str(exc):
                raise
            generated = ""
        if generated:
            self.assertIn("Open newsletters", generated)
            self.assertNotRegex(generated, r'class="live-btn primary"[^>]*target="_blank"')
            self.assertNotRegex(generated, r"_mega_bulletin\.pdf\" target=\"_blank\"")
        open_idx = text.find("function fetchWholePdf")
        start_idx = text.find("function startViewer")
        self.assertGreater(open_idx, 0)
        self.assertGreater(start_idx, 0)
        loaders = text[open_idx:start_idx] if open_idx < start_idx else text[open_idx:]
        self.assertIn("getDocument", loaders)
        self.assertIn("data: new Uint8Array(buf)", loaders)
        self.assertIn("function openPdfDocument", loaders)
        start_fn = text[start_idx:]
        self.assertIn("openPdfDocument", start_fn)
        self.assertNotIn("data-pdf-tapped", start_fn)
        self.assertNotIn("armPhoneTapToLoad", start_fn)
        self.assertRegex(
            compact,
            r"\.pdf-frame-wrap[^{]*\{[^}]*overflow:hidden",
        )
        self.assertRegex(
            compact,
            r"\.pdf-frame-wrap[^{]*\{[^}]*height:850px",
        )
        self.assertIn("root: pagesEl", text)
        self.assertIn('rootMargin: "200px 0px"', text)
        self.assertIn("pagesEl.scrollTop = slot.offsetTop", text)
        self.assertNotIn("scrollIntoView", text)
        self.assertIn("#panel-pdf.az-expanded .pdf-inpage-pages", text)
        self.assertIn("!important", text)
        self.assertIn("#ocr-panel", text)
        self.assertIn("ocr-sticky-chrome", text)
        self.assertIn(".ocr-sticky-chrome.is-searching", text)
        self.assertIn("syncOcrSearchSticky", text)
        self.assertIn("position:sticky!important", text.replace(" ", ""))
        self.assertIn("scroll-top-btn", text)
        self.assertIn("ensureOcrStickyChrome", text)
        self.assertIn("ensureStickySearch", text)
        self.assertIn("ensureScrollTop", text)
        self.assertIn(".pdf-inpage-pages, #ocr-panel", text)
        self.assertIn("maxInnerScroll", text)
        self.assertIn("capture: true", text)
        self.assertIn("data-pp-scroll-top", text)
        self.assertIn("inner-2", text)
        self.assertIn("parishPressBindScrollTopBoxes", text)
        self.assertIn("parishPressScrollPdfToPage", text)
        self.assertNotIn("85vh", text)
        self.assertIn(".pdf-inpage-pages", text)
        self.assertIn("Open PDF", text)
        self.assertIn("Download", text)
        self.assertNotIn("pdf-inpage-prev", text)
        self.assertNotIn("pdf-inpage-next", text)
        self.assertNotIn("pdf-inpage-page-label", text)
        self.assertNotIn('Page " + currentPage + " of', text)
        self.assertNotIn("narrowViewport", text)
        self.assertNotIn("prefersNativePdf", text)
        loader = assets / "pdf-mobile-fallback.js"
        self.assertTrue(loader.is_file())
        self.assertIn("pdf-inpage-viewer.js?v=20261130a", loader.read_text(encoding="utf-8"))
        self.assertIn(".az-expand{display:none", text)
        self.assertIn(
            'document.querySelectorAll(".az-expand").forEach(function (btn) { btn.remove(); });',
            text,
        )

    def test_live_gortahork_ocr_has_mega_body_and_visible_850(self) -> None:
        """Frank 2026-08-21: parish slice must reuse mega OCR sentences; 850px on visible boxes."""
        docs = Path(__file__).resolve().parent.parent / "docs"
        html_live = (docs / "parishes" / "raphoe" / "gort-a-choirce.html").read_text(encoding="utf-8")
        # Mega OCR sentences change every harvest. Do not pin last week's
        # "Aifrinn na Seachtaine". Keep a real OCR body and the 850px boxes.
        self.assertIn('id="ocr-panel"', html_live)
        self.assertGreater(html_live.count("<p>"), 8)
        self.assertIn("Gortahork", html_live)
        # Printed Irish date changes every harvest — do not pin last week's.
        self.assertRegex(html_live, r"\d{1,2}ú [A-Za-zÁÉÍÓÚáéíóú ]+ 20\d{2}|\d{1,2}/\d{2}/20\d{2}|20\d{2}")
        # Do not require a specific name (Donnchadh) — OCR slice content moves each week.
        self.assertRegex(html_live, r"\.pdf-inpage-pages\s*\{[^}]*height:\s*850px")
        self.assertRegex(html_live, r"\.pdf-inpage-pages\s*\{[^}]*min-height:\s*850px")
        self.assertRegex(html_live, r"\.pdf-inpage-pages\s*\{[^}]*max-height:\s*850px")
        # Stale parish HTML can still say page-scroll OCR. The lock that Pages
        # actually applies is ensureStyles() in the JS asset.
        js_lock = (docs / "assets" / "pdf-inpage-viewer.js").read_text(encoding="utf-8")
        self.assertIn("#ocr-panel{height:850px!important", js_lock.replace(" ", ""))
        self.assertIn("#ocr-panel{height:850px!important;min-height:850px!important;max-height:850px!important;overflow:auto!important", js_lock.replace(" ", ""))
        self.assertIn("ocr-sticky-chrome", html_live)
        self.assertIn('id="scroll-top-btn"', html_live)
        # Any pinned version, not today's: the 458 parish pages are rewritten
        # by ocr-bulletin.yml, not by a viewer-chrome PR, so pinning them to
        # PDF_INPAGE_VIEWER_VERSION makes every cache-bust fail CI. What
        # matters here is that the parish page ships the viewer at all.
        self.assertRegex(html_live, r"/assets/pdf-inpage-viewer\.js\?v=\d{8}[a-z]")
        self.assertNotIn("85vh", html_live)
        self.assertIn("min-height: 450px", html_live)
        self.assertIn("height: 450px", html_live)
        self.assertIn("max-height: 450px", html_live)
        diocese = (docs / "dioceses" / "raphoe" / "index.html").read_text(encoding="utf-8")
        # After 07/09 OCR, the Raphoe diocese index is a viewer shell
        # (jump/search + locked 850px boxes). Irish OCR is on the parish
        # page above — do not require AIFRINN inlined here.
        self.assertIn("Gortahork", diocese)
        self.assertIn("gort-a-choirce", diocese)
        self.assertRegex(diocese, r"\.pdf-inpage-pages\s*\{[^}]*height:\s*850px")
        self.assertRegex(diocese, r"\.pdf-inpage-pages\s*\{[^}]*max-height:\s*850px")
        self.assertRegex(diocese, r"#ocr-panel\s*\{[^}]*overflow:\s*auto")
        self.assertRegex(diocese, r"#ocr-panel\s*\{[^}]*overflow-y:\s*auto")
        self.assertNotRegex(diocese, r"#ocr-panel\s*\{(?![^}]*aspect-ratio)[^}]*height:\s*auto")
        self.assertIn("ocr-sticky-chrome", diocese)
        self.assertIn(".ocr-sticky-chrome.is-searching", diocese)
        self.assertIn("syncOcrSearchSticky", diocese)
        self.assertIn('id="scroll-top-btn"', diocese)
        self.assertNotIn("85vh", diocese)
        self.assertIn("inner-2", diocese)
        self.assertIn("data-pp-scroll-top", diocese)
        # The diocese HTML is rewritten by the OCR workflow, not this PR.
        # Any cache-bust version is enough; today's string is not in that file yet.
        self.assertRegex(diocese, r"/assets/pdf-inpage-viewer\.js\?v=\d{8}[a-z]")

    def test_live_diocese_html_ships_inpage_viewer(self) -> None:
        """Generator-only changes are invisible on parishpress.ie — live HTML must include PDF.js."""
        docs = Path(__file__).resolve().parent.parent / "docs"
        for rel in (
            "dioceses/raphoe/index.html",
            "dioceses/derry/index.html",
            "dioceses/down-and-connor/index.html",
            "dioceses/clogher/index.html",
        ):
            html_live = (docs / rel).read_text(encoding="utf-8")
            self.assertIn("pdf-inpage-viewer", html_live, rel)
            # The tall grouped A–Z list is gone; one compact letter row per
            # viewer replaces it. Generator-only edits do not reach the live
            # page, so assert on the HTML GitHub Pages actually deploys.
            self.assertNotIn("az-jump-group", html_live, rel)
            self.assertNotIn("az-jump-link", html_live, rel)
            self.assertEqual(html_live.count('class="az-row"'), 2, rel)
            self.assertIn('class="az-letter"', html_live, rel)
            self.assertIn("#panel-ocr.az-expanded #ocr-panel", html_live, rel)
            # Search first in the OCR block (Frank 24/08/2026), letters and
            # text size in one row, and a visible flag on the parish a letter
            # jump landed on.
            ocr_block = html_live.split('<div id="panel-ocr"', 1)[1].split(
                '<div id="ocr-panel"', 1
            )[0]
            self.assertLess(
                ocr_block.index('id="ocr-search"'),
                ocr_block.index('class="az-row"'),
                f"{rel}: OCR search must sit above the letter row",
            )
            self.assertLess(
                ocr_block.index('id="ocr-search"'),
                ocr_block.index('class="ocr-zoom-bar"'),
                f"{rel}: OCR search must sit above the text-size bar",
            )
            self.assertIn('class="ocr-controls-row"', ocr_block, rel)
            self.assertIn("flashLanding", html_live, rel)
            self.assertIn("scrollbar-gutter: stable", html_live, rel)
            self.assertIn(
                ".pdf-inpage-pages { overflow-x: hidden !important; }", html_live, rel
            )
            self.assertIn("/assets/pdf-inpage-viewer.js?v=", html_live, rel)
            self.assertIn(".ocr-sticky-chrome.is-searching", html_live, rel)
            self.assertIn("syncOcrSearchSticky", html_live, rel)
            self.assertIn("data-pdf-src", html_live, rel)
            self.assertIn("data-pdf-preview", html_live, rel)
            self.assertIn("slots after page 1 do not exist yet", html_live, rel)
            # Pages built before the wording change say "Download PDF"; the deploy step rewords them.
            self.assertRegex(html_live, r"Download (all )?\(?PDF\)?", rel)
            self.assertNotIn('class="mobile-jump-download"', html_live, rel)
            self.assertNotIn("#panel-pdf .az-row { display: none !important; }", html_live, rel)
            self.assertNotIn("Distraction-free view", html_live, rel)
            self.assertIn("pdf-wait-note", html_live, rel)
            self.assertIn("can take a few moments to open", html_live, rel)
            self.assertIn("pdf-first-preview", html_live, rel)
            self.assertIn('rel="preload"', html_live, rel)
            self.assertIn('as="image"', html_live, rel)
            self.assertIn("data-pdf-url", html_live, rel)
            self.assertIn("<iframe", html_live, rel)
            self.assertNotRegex(html_live, r"<iframe[^>]+src=", msg=rel)
            self.assertNotIn("View this bulletin PDF", html_live, rel)
            self.assertRegex(
                html_live,
                r"\.pdf-frame-wrap\s*\{[^}]*min-height:\s*850px",
                msg=f"{rel} lost desktop PDF min-height 850px",
            )
            self.assertRegex(
                html_live,
                r"\.pdf-inpage-pages\s*\{[^}]*height:\s*850px",
                msg=f"{rel} PDF box must be locked height: 850px",
            )
            self.assertRegex(
                html_live,
                r"\.pdf-inpage-pages\s*\{[^}]*max-height:\s*850px",
                msg=f"{rel} PDF box must be max-height: 850px",
            )
            self.assertRegex(
                html_live,
                r"#ocr-panel\s*\{[^}]*min-height:\s*850px",
                msg=f"{rel} lost desktop OCR min-height 850px",
            )
            self.assertRegex(
                html_live,
                r"#ocr-panel\s*\{[^}]*height:\s*850px",
                msg=f"{rel} OCR box must be locked height: 850px",
            )
            self.assertRegex(
                html_live,
                r"#ocr-panel\s*\{[^}]*max-height:\s*850px",
                msg=f"{rel} OCR box must be max-height: 850px",
            )
            self.assertRegex(
                html_live,
                r"#ocr-panel\s*\{[^}]*overflow-y:\s*auto",
                msg=f"{rel} OCR box must scroll inside (overflow-y: auto)",
            )
            self.assertNotIn("85vh", html_live, rel)
            self.assertIn("ocr-parish-masthead", html_live, rel)
            self.assertIn("pdf-annot-link", html_live, rel)
            self.assertNotIn("PRO TIP", html_live.upper(), rel)
            self.assertNotIn("callout-tip", html_live, rel)
            self.assertNotIn("pdf-inpage-prev", html_live, rel)
            self.assertNotIn("pdf-inpage-next", html_live, rel)
            self.assertNotIn('class="pdf-inpage-page-label"', html_live, rel)
            self.assertNotIn('aria-label="Previous page"', html_live, rel)
            self.assertNotIn('aria-label="Next page"', html_live, rel)
            mega = rel.split("/")[1].replace("-", "_")
            p1 = docs / "mega_pdf" / f"{mega}_mega_bulletin_p1.jpg"
            self.assertTrue(p1.is_file(), f"{rel} needs {p1.name}")
            self.assertGreater(p1.stat().st_size, 32, p1.name)
            self.assertLess(p1.stat().st_size, 200_000, f"{p1.name} must stay a tiny preview")

    def test_render_ocr_standalone_page(self) -> None:
        config = DioceseConfig(
            key="test",
            display_name="Test Diocese",
            headline="TEST DIOCESE BIG BULLETIN",
            evidence_path=Path("unused.txt"),
            pdf_filename="test_mega_bulletin.pdf",
        )
        html_output = render_ocr_standalone_page(
            config=config,
            bulletin_date="2026-05-19",
            ocr_fragment="<p>Ar dheis Dé go raibh a anam</p>",
            viewer_href="test-2026-05-19.html",
        )
        self.assertIn("text version", html_output)
        self.assertIn("Ar dheis Dé go raibh a anam", html_output)
        self.assertIn("Gaeilge", html_output)
        self.assertIn("19/05/2026", html_output)
        self.assertIn("ocr-sticky-chrome", html_output)
        self.assertIn(".ocr-sticky-chrome.is-searching", html_output)
        self.assertIn("syncOcrSearchSticky", html_output)
        self.assertIn("position: sticky", html_output)
        self.assertIn('id="scroll-top-btn"', html_output)
        self.assertIn("Back to top", html_output)

    def test_ocr_reading_styles_are_legible(self) -> None:
        """OCR pane must stay easy to read: soft paper, generous measure/line-height,
        no harsh white glare, and no horizontal overflow on phones."""
        from ocr.generate_bulletin_pages import (
            OCR_BASE_SIZE,
            OCR_INK,
            OCR_LINE_HEIGHT,
            OCR_MEASURE,
            OCR_PAPER,
            ocr_reading_css,
        )

        shared = ocr_reading_css("#ocr-panel")
        self.assertIn(OCR_PAPER, shared)
        self.assertIn(OCR_INK, shared)
        self.assertIn(f"line-height: {OCR_LINE_HEIGHT}", shared)
        self.assertIn(f"max-width: {OCR_MEASURE}", shared)
        self.assertIn("overflow-wrap: anywhere", shared)
        self.assertIn("68ch", OCR_MEASURE)
        self.assertEqual(OCR_LINE_HEIGHT, "1.7")
        self.assertEqual(OCR_BASE_SIZE, "1.125rem")
        # Soft cool stone — not pure white, not cream/terracotta cliché.
        self.assertNotEqual(OCR_PAPER.lower(), "#ffffff")
        self.assertNotEqual(OCR_PAPER.lower(), "#fff")
        self.assertIn("border-left: 4px solid", shared)
        self.assertIn("background: #e7ecea", shared)
        # Links must not rely on colour alone: blue, visible underline and focus.
        for target in ("#ocr-panel", ".ocr-body"):
            link_css = ocr_reading_css(target)
            self.assertIn(f"{target} a {{", link_css)
            self.assertIn("color: #1554b0", link_css)
            self.assertIn("text-decoration: underline", link_css)
            self.assertIn(f"{target} a:focus-visible", link_css)


        viewer = render_bulletin_viewer_shell(
            page_title="Example Diocese Collated Bulletin",
            diocese_label="EXAMPLE",
            display_name="Example Diocese",
            headline="Example Collated Bulletin",
            meta_line="This week's bulletin — 19/05/2026.",
            back_href="../../index.html",
            back_label="← Back to home",
            pdf_href="https://example.com/example_mega_bulletin.pdf",
            pdf_download_href="https://example.com/example_mega_bulletin.pdf",
            pdf_standalone_href="https://example.com/example-pdf.html",
            ocr_standalone_href="https://example.com/example-ocr.html",
            ocr_fragment="<h2>Ardara</h2><p>Mass on Sunday at 11am.</p>",
            parish_section_heading="EXAMPLE Parishes with Working Bulletin Links",
            parish_links_html='<ul class="parish-grid"><li>Example Parish</li></ul>',
        )
        self.assertIn(f"line-height: {OCR_LINE_HEIGHT}", viewer)
        self.assertIn(f"max-width: {OCR_MEASURE}", viewer)
        self.assertIn(OCR_PAPER, viewer)
        self.assertIn("overflow-wrap: anywhere", viewer)
        self.assertIn('id="ocr-panel"', viewer)
        self.assertIn("#ocr-panel a {", viewer)
        self.assertIn("text-underline-offset: 0.16em", viewer)

        # Cramped legacy OCR body values must not return.
        self.assertNotRegex(viewer, r"#ocr-panel\s*\{[^}]*line-height:\s*1\.38")
        self.assertRegex(viewer, r"#ocr-panel p\s*\{[^}]*margin:\s*0 0 0\.9em")
        self.assertNotRegex(viewer, r"#ocr-panel p\s*\{[^}]*margin:\s*0 0 0\.35em")

        config = DioceseConfig(
            key="test",
            display_name="Test Diocese",
            headline="TEST DIOCESE BIG BULLETIN",
            evidence_path=Path("unused.txt"),
            pdf_filename="test_mega_bulletin.pdf",
        )
        standalone = render_ocr_standalone_page(
            config=config,
            bulletin_date="2026-05-19",
            ocr_fragment="<p>Sunday notices</p>",
            viewer_href="test-2026-05-19.html",
        )
        self.assertIn(f"line-height: {OCR_LINE_HEIGHT}", standalone)
        self.assertIn(OCR_PAPER, standalone)
        self.assertIn("overflow-wrap: anywhere", standalone)
        self.assertIn('class="ocr-body"', standalone)
        self.assertIn(".ocr-body a {", standalone)
        self.assertIn("text-decoration: underline", standalone)

        # Body/OCR reading measure — not the old cramped 1.35 body default.
        self.assertIn(f"line-height: {OCR_LINE_HEIGHT}", standalone)
        self.assertRegex(standalone, r"\.ocr-body\s*\{[^}]*line-height:\s*1\.7")
        self.assertNotRegex(standalone, r"body\s*\{[^}]*line-height:\s*1\.35")

        from ocr import convert_bulletin

        self.assertIn("line-height: 1.7", convert_bulletin.CSS)
        self.assertIn("min(68ch, 100%)", convert_bulletin.CSS)
        self.assertIn("#f3f5f4", convert_bulletin.CSS)
        self.assertIn("overflow-wrap: anywhere", convert_bulletin.CSS)
        self.assertIn("border-left: 4px solid #1a6b6b", convert_bulletin.CSS)
        self.assertIn("a { color: #1554b0; font-weight: 700; text-decoration: underline;", convert_bulletin.CSS)



    def test_az_parish_html_shows_failed_banner_when_no_markers_found(self) -> None:
        parish_links = [
            ("Ardara Parish", "https://example.com/ardara"),
            ("Bangor Parish", "https://example.com/bangor"),
        ]
        # Garbage OCR text that names neither parish — simulates OCR failing
        # for the whole diocese (e.g. a broken/blank OCR run).
        html_output = build_az_parish_ocr_html("test", "asd asd asd 12345 !!!", parish_links)

        self.assertIn("ocr-failed-banner", html_output)
        self.assertIn("The text version is not available this week", html_output)
        # Existing per-parish empty-row behaviour must still be present.
        self.assertIn("No searchable text available this week.", html_output)
        self.assertIn("Ardara Parish", html_output)
        self.assertIn("Bangor Parish", html_output)

    def test_prepare_ocr_fragment_is_continuous_no_accordion(self) -> None:
        """Frank: 'i absolutely hate the ocr the way its layed out the
        dropdown for each parish' — prepare_ocr_fragment must no longer
        rebuild the OCR text into collapsible per-parish <details> sections;
        it should read straight through, page by page, like the PDF."""
        parish_links = [
            ("Ardara Parish", "https://example.com/ardara"),
            ("Bangor Parish", "https://example.com/bangor"),
        ]
        ocr_fragment = (
            '<p class="page-label">Page 1</p>'
            "<h2>Ardara Parish</h2>"
            "<p>Mass times this week: Saturday 6pm, Sunday 11am.</p>"
            "<h2>Bangor Parish</h2>"
            "<p>Confessions after Saturday evening Mass.</p>"
        )
        result = prepare_ocr_fragment("test", ocr_fragment, parish_links)

        self.assertNotIn("<details", result)
        self.assertNotIn("parish-block", result)
        self.assertNotIn("parish-head", result)
        self.assertIn("Page 1", result)
        self.assertIn("Ardara Parish", result)
        self.assertIn('class="b-head">Mass times</h3>', result)
        self.assertIn("this week: Saturday 6pm, Sunday 11am.", result)
        self.assertIn("Bangor Parish", result)
        # Original page order is preserved (Ardara's content appears before
        # Bangor's, exactly as extracted — not re-sorted A-Z into sections).
        self.assertLess(result.index("Mass times"), result.index("Confessions"))

    def test_prepare_ocr_fragment_flattens_legacy_accordion_markup(self) -> None:
        """Pages regenerated from already-published HTML (which may still
        carry the old collapsible <details class="parish-block"> markup from
        before Frank's round-2 fix) must come out flattened too — not just
        freshly-converted OCR."""
        parish_links = [
            ("Ardara Parish", "https://example.com/ardara"),
            ("Bangor Parish", "https://example.com/bangor"),
        ]
        legacy_fragment = (
            '<details class="parish-block parish-even" id="parish-ardaraparish">\n'
            '  <summary class="parish-head">\n'
            '    <span class="parish-name">Ardara Parish</span>\n'
            '    <a class="parish-source" href="https://example.com/ardara" target="_blank" '
            'rel="noopener noreferrer" onclick="event.stopPropagation()">Newsletter</a>\n'
            "  </summary>\n"
            '  <div class="parish-body"><p>Mass times this week: Saturday 6pm.</p></div>\n'
            "</details>"
        )
        result = prepare_ocr_fragment("test", legacy_fragment, parish_links)

        self.assertNotIn("<details", result)
        self.assertNotIn("parish-block", result)
        self.assertNotIn("parish-head", result)
        self.assertNotIn("summary", result)
        self.assertIn("Ardara Parish", result)
        self.assertIn('class="b-head">Mass times</h3>', result)
        self.assertIn("this week: Saturday 6pm.", result)

    def test_prepare_ocr_fragment_keeps_failed_banner_when_no_parish_markers(self) -> None:
        parish_links = [
            ("Ardara Parish", "https://example.com/ardara"),
            ("Bangor Parish", "https://example.com/bangor"),
        ]
        result = prepare_ocr_fragment("test", "<p>asd asd asd 12345 !!!</p>", parish_links)
        self.assertIn("ocr-failed-banner", result)
        self.assertIn("The text version is not available this week", result)
        # Still no accordion — even the failure case is a continuous document.
        self.assertNotIn("<details", result)

    def test_az_parish_html_no_banner_when_some_parishes_have_content(self) -> None:
        parish_links = [
            ("Ardara Parish", "https://example.com/ardara"),
            ("Bangor Parish", "https://example.com/bangor"),
        ]
        ocr_text = (
            "Ardara Parish\n"
            "https://example.com/ardara\n"
            "Mass times this week: Saturday 6pm, Sunday 11am.\n"
            "Confessions after Saturday evening Mass.\n"
            "Parish office open Monday to Friday, 10am-1pm.\n"
            "Contact Fr Smith on 087 123 4567 for anointing of the sick.\n"
        )
        html_output = build_az_parish_ocr_html("test", ocr_text, parish_links)

        self.assertNotIn("ocr-failed-banner", html_output)
        # Bangor genuinely has no content this week — its own empty row
        # must be preserved (item 4: don't touch short/empty real notices).
        self.assertIn("No searchable text available this week.", html_output)
        self.assertIn('class="b-head">Mass times</h3>', html_output)
        self.assertIn("this week: Saturday 6pm, Sunday 11am.", html_output)


if __name__ == "__main__":
    unittest.main()
