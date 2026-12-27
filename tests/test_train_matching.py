from __future__ import annotations

import ast
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from textwrap import dedent
from zoneinfo import ZoneInfo
from types import SimpleNamespace
from unittest.mock import MagicMock

from harvester.fetcher import parse_evidence_file
from harvester.stitcher import _MAX_BULLETIN_PAGES, _build_parish_header_pdf, stitch_mega_pdf
from train import _CLICK_TRACKER_JS, _build_mark_step, _match_parish

REPO_ROOT = Path(__file__).resolve().parent.parent


class ParishMatchingTests(unittest.TestCase):
    def _write_evidence(self, root: Path, diocese: str, content: str) -> None:
        (root / f"{diocese}_bulletin_urls.txt").write_text(content, encoding="utf-8")

    def test_parse_evidence_file_handles_header_and_url_format_variants(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._write_evidence(
                base,
                "down_and_connor",
                """
# -- Antrim --
# page: https://www.antrimparish.com/bulletinpage/
# html_link
- https://www.antrimparish.com

# ——— Aghagallon and Ballinderry ———
# Pattern D
# html_link
• https://www.aghagallonandballinderryparish.ie
                """.strip(),
            )

            entries = parse_evidence_file("down_and_connor", base)
            names = [entry.display_name for entry in entries]
            self.assertEqual(names, ["Antrim", "Aghagallon and Ballinderry"])
            self.assertEqual(entries[0].example_url, "https://www.antrimparish.com")
            self.assertEqual(entries[1].example_url, "https://www.aghagallonandballinderryparish.ie")

    def test_match_parish_handles_common_name_variants(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._write_evidence(
                base,
                "down_and_connor",
                """
# --- Aghagallon and Ballinderry ---
# html_link
https://www.aghagallonandballinderryparish.ie

# --- Saint Malachy's ---
# html_link
https://www.saintmalachysparish.com/
                """.strip(),
            )

            match_1 = _match_parish("Aghagallon & Ballinderry", "down_and_connor", base)
            self.assertEqual(match_1.entry.display_name, "Aghagallon and Ballinderry")

            match_2 = _match_parish("St Malachys", "down_and_connor", base)
            self.assertEqual(match_2.entry.display_name, "Saint Malachy's")

    def test_match_parish_ignores_nested_parenthetical_parts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._write_evidence(
                base,
                "derry_diocese",
                """
# --- Example Parish (Outer (Inner)) ---
# html_link
https://example.org/bulletin
                """.strip(),
            )

            match = _match_parish("Example Parish", "derry_diocese", base)
            self.assertEqual(match.entry.display_name, "Example Parish (Outer (Inner))")

    def test_match_parish_mismatch_error_lists_detected_parishes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._write_evidence(
                base,
                "down_and_connor",
                """
# --- Antrim ---
# html_link
https://www.antrimparish.com
                """.strip(),
            )

            with self.assertRaises(ValueError) as ctx:
                _match_parish("NotAParish", "down_and_connor", base)

            msg = str(ctx.exception)
            self.assertIn('No parish matched "NotAParish"', msg)
            self.assertIn("Detected parishes:", msg)
            self.assertIn("Antrim", msg)

    def test_problematic_real_world_parishes_match_from_repository_file(self) -> None:
        repo_root = REPO_ROOT
        parishes_dir = repo_root / "parishes"

        for name in ("Aghagallon and Ballinderry", "Antrim"):
            with self.subTest(name=name):
                match = _match_parish(name, None, parishes_dir)
                self.assertEqual(match.entry.display_name, name)

    def test_seven_orphan_evidence_keys_and_alias_skips(self) -> None:
        parishes_dir = REPO_ROOT / "parishes"
        derry = {e.key: e for e in parse_evidence_file("derry_diocese", parishes_dir)}
        down = {e.key: e for e in parse_evidence_file("down_and_connor", parishes_dir)}
        clogher = {e.key: e for e in parse_evidence_file("clogher_diocese", parishes_dir)}
        self.assertIn("cappaghparish", derry)
        self.assertIn("bulletins", derry["cappaghparish"].example_url)
        self.assertIn("carryduffsaintfield", down)
        self.assertIn("parishofardkeen", down)
        self.assertIn("dundrum-and-tyrella-parish-dundrum", down)
        self.assertIn("st-patricks-loughguile", down)
        self.assertIn("newtownbutler", clogher)
        self.assertIn("lisnaskeamaguiresbridge", clogher)
        self.assertNotIn("galloonparish", clogher)
        self.assertNotIn("lisnaskeamaguiresbridgeparish", clogher)
        galloon = json.loads(
            (parishes_dir / "recipes" / "clogher" / "galloonparish.json").read_text(
                encoding="utf-8"
            )
        )
        lisnaskea = json.loads(
            (
                parishes_dir
                / "recipes"
                / "clogher"
                / "lisnaskeamaguiresbridgeparish.json"
            ).read_text(encoding="utf-8")
        )
        # Galloon shares Newtownbutler bulletin — harvest once under newtownbutler.
        self.assertTrue(galloon.get("skip"))
        self.assertEqual(galloon.get("alias_of"), "newtownbutler")
        self.assertIn("galloonparish.com", galloon.get("start_url", ""))
        self.assertTrue(lisnaskea.get("skip"))
        self.assertEqual(lisnaskea.get("alias_of"), "lisnaskeamaguiresbridge")

    def test_build_mark_step_validates_http_and_supported_actions(self) -> None:
        self.assertEqual(
            _build_mark_step("image", "https://example.org/bulletin.png"),
            {"action": "image", "url": "https://example.org/bulletin.png"},
        )
        self.assertEqual(
            _build_mark_step("html", "http://example.org/news"),
            {"action": "html", "url": "http://example.org/news"},
        )
        self.assertIsNone(_build_mark_step("image", "javascript:alert(1)"))
        self.assertIsNone(_build_mark_step("download", "https://example.org/file.pdf"))

    def test_click_tracker_script_is_invisible_and_records_clicks(self) -> None:
        self.assertIn("document.addEventListener('click'", _CLICK_TRACKER_JS)
        self.assertIn("window.ph_record_click({", _CLICK_TRACKER_JS)
        self.assertNotIn("createElement('div')", _CLICK_TRACKER_JS)
        self.assertNotIn("attachShadow", _CLICK_TRACKER_JS)

    def test_extension_manifest_and_toolbar_are_present(self) -> None:
        repo_root = REPO_ROOT
        extension_dir = repo_root / "extension"
        manifest_path = extension_dir / "manifest.json"
        content_js = (extension_dir / "content.js").read_text(encoding="utf-8")
        background_js = (extension_dir / "background.js").read_text(encoding="utf-8")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        self.assertEqual(manifest["manifest_version"], 3)
        self.assertEqual(
            manifest["permissions"],
            ["activeTab", "tabs", "scripting", "storage", "downloads", "alarms"],
        )
        self.assertEqual(manifest.get("host_permissions"), ["<all_urls>"])
        self.assertNotIn("sidePanel", manifest.get("permissions", []))
        self.assertNotIn("side_panel", manifest)
        self.assertEqual(manifest["action"]["default_title"], "Parish Trainer")
        self.assertEqual(manifest["action"]["default_popup"], "popup.html")
        self.assertIn('"world": "ISOLATED"', manifest_path.read_text(encoding="utf-8"))
        self.assertIn("✨ Mark this element", content_js)
        self.assertIn("Crop Bulletin Image", content_js)
        self.assertIn("toggle_toolbar", content_js)
        self.assertIn("createToolbar", content_js)
        self.assertIn('type === "mark_html"', content_js)
        self.assertIn('type === "mark_file"', content_js)
        self.assertIn('type === "mark_image"', content_js)
        self.assertIn('type === "start_crop"', content_js)
        self.assertIn('window.ph_mark_crop', content_js)
        self.assertNotIn("chrome.contextMenus", background_js)
        self.assertNotIn("mark-bulletin-image", background_js)
        self.assertIn("toggle_toolbar", background_js)
        self.assertIn("dispatch_to_tab", background_js)
        self.assertIn("chrome.scripting.executeScript", background_js)
        self.assertIn("default_popup", manifest_path.read_text(encoding="utf-8"))
        self.assertNotIn("chrome.sidePanel.open", background_js)

    def test_popup_version_and_diagnostics_controls_exist(self) -> None:
        repo_root = REPO_ROOT
        popup_html = (repo_root / "extension" / "popup.html").read_text(encoding="utf-8")
        popup_js = (repo_root / "extension" / "popup.js").read_text(encoding="utf-8")
        manifest = json.loads((repo_root / "extension" / "manifest.json").read_text(encoding="utf-8"))

        self.assertIn("version", manifest)
        self.assertRegex(manifest.get("version", ""), r"^\d+\.\d+\.\d+$")
        self.assertNotIn("update_url", manifest)
        self.assertTrue(str(manifest.get("key") or "").startswith("MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8A"))
        crx = repo_root / "docs" / "extension" / "parish_trainer.crx"
        self.assertFalse(crx.is_file())
        self.assertIn('id="ext-version"', popup_html)
        self.assertIn('id="gh-pat"', popup_html)
        self.assertIn('id="gh-repo"', popup_html)
        self.assertIn('id="diag-section"', popup_html)
        self.assertIn('id="run-diag"', popup_html)
        self.assertIn('id="diag-results"', popup_html)
        self.assertIn("chrome.runtime.getManifest()", popup_js)
        self.assertIn("gh_pat", popup_js)
        self.assertIn("gh_repo", popup_js)
        self.assertIn("dispatchToActiveTab", popup_js)
        self.assertIn('tabsSend(tabId, { type: "ph_ping" })', popup_js)

    def test_operator_console_hides_wizard_and_uses_directory_details(self) -> None:
        repo_root = REPO_ROOT
        sidepanel_html = (repo_root / "extension" / "sidepanel.html").read_text(encoding="utf-8")
        sidepanel_js = (repo_root / "extension" / "sidepanel.js").read_text(encoding="utf-8")
        self.assertIn('class="section operator-hidden"', sidepanel_html)
        self.assertIn('class="operator-hidden"', sidepanel_html)
        self.assertIn("pd-diocese-accordion", sidepanel_html)
        self.assertIn("_pdBuildParishDetails", sidepanel_js)
        self.assertIn("pd-subfolder", sidepanel_js)
        self.assertIn('id="tab-problems"', sidepanel_html)
        self.assertIn('id="tab-trainer"', sidepanel_html)
        self.assertIn('id="problems-cards"', sidepanel_html)
        self.assertIn(">Problems<", sidepanel_html)
        self.assertNotIn("Back room", sidepanel_html)
        self.assertIn("How to fix a parish (3 steps)", sidepanel_html)
        self.assertIn("<li><strong>Open site</strong>", sidepanel_html)
        self.assertIn("<li><strong>Refresh</strong>", sidepanel_html)
        howto = sidepanel_html.find('id="problems-howto"')
        harvest = sidepanel_html.find('id="problems-full-harvest-btn"')
        warning = sidepanel_html.find('id="problems-warning"')
        refresh = sidepanel_html.find('id="problems-refresh-btn"')
        self.assertTrue(0 <= howto < harvest < warning < refresh)
        self.assertEqual(
            sidepanel_html.count("<li>", howto, sidepanel_html.find("Need every parish again?")),
            3,
        )
        self.assertIn("Start here", sidepanel_js)
        self.assertIn("problems-card-next", sidepanel_js)
        self.assertIn("problems-card-advice", sidepanel_js)
        self.assertIn('"Raphoe Diocese"', sidepanel_js)
        self.assertIn("parishes/recipes/raphoe/${key}.json", sidepanel_js)
        self.assertIn("_problemsPlainStatus", sidepanel_js)
        self.assertIn("formatUkDate", sidepanel_js)

    def test_training_uses_persistent_context_with_extension_args(self) -> None:
        train_source = (REPO_ROOT / "train.py").read_text(encoding="utf-8")
        self.assertIn("launch_persistent_context", train_source)
        self.assertIn("no_viewport=True", train_source)
        self.assertIn("--disable-extensions-except=", train_source)
        self.assertIn("--load-extension=", train_source)
        self.assertNotIn("--enable-features=SidePanelPinning", train_source)
        self.assertNotIn("--side-panel-options=always-show", train_source)
        self.assertIn("--start-maximized", train_source)
        self.assertIn("--window-size=1400,900", train_source)
        self.assertIn("browser.new_context(", train_source)
        self.assertIn("new_context(accept_downloads=True, no_viewport=True)", train_source)
        self.assertIn("tempfile.mkdtemp(", train_source)

    def test_train_auto_shows_toolbar_via_postmessage(self) -> None:
        train_source = (REPO_ROOT / "train.py").read_text(encoding="utf-8")
        # Must post a window message to trigger the floating toolbar
        self.assertIn("window.postMessage", train_source)
        self.assertIn("toggle_toolbar", train_source)
        self.assertIn("from-isolated", train_source)
        # Must NOT try to open a Chrome side-panel (old incorrect approach)
        self.assertNotIn("chrome.sidePanel.open", train_source)
        # Must print a confirmation message
        self.assertIn("Parish Trainer toolbar ready", train_source)

    def test_content_js_auto_shows_toolbar_on_training_bindings(self) -> None:
        repo_root = REPO_ROOT
        content_js = (repo_root / "extension" / "content.js").read_text(encoding="utf-8")
        # Auto-show helper must check for the Playwright training bindings
        self.assertIn("ph_mark_html", content_js)
        self.assertIn("ph_mark_download_url", content_js)
        self.assertIn("ph_mark_crop", content_js)
        self.assertIn("_tryAutoShowToolbar", content_js)
        self.assertIn("chrome.runtime.onMessage.addListener", content_js)
        self.assertIn("ph_ping", content_js)
        self.assertIn("sendResponse(result)", content_js)
        self.assertIn('if (message.type === "ph_ping" || message.type === "ping") return { ok: true };', content_js)
        # Must print the confirmation message when toolbar is auto-shown
        self.assertIn("Parish Trainer toolbar ready", content_js)

    def test_background_js_does_not_auto_show_toolbar(self) -> None:
        repo_root = REPO_ROOT
        background_js = (repo_root / "extension" / "background.js").read_text(encoding="utf-8")
        # onUpdated is used to re-inject the trainer and to honor an explicit
        # Fix-now session. It must not auto-open the toolbar on every page.
        self.assertIn("tabs.onUpdated", background_js)
        self.assertIn("ph_show_toolbar", background_js)
        self.assertIn("reason: \"fix_now\"", background_js)
        self.assertIn("toggle_toolbar", background_js)
        self.assertNotIn("reason: \"auto_show\"", background_js)

    def test_background_normalizes_recipe_to_single_terminal_url(self) -> None:
        repo_root = REPO_ROOT
        background_js = (repo_root / "extension" / "background.js").read_text(encoding="utf-8")
        self.assertIn("function _normalizeRecipeTerminalSteps", background_js)
        self.assertIn(
            'new Set(["download", "image", "image_stack", "html", "print_to_pdf", "crop_screenshot"])',
            background_js,
        )
        self.assertIn("idx === lastTerminalIdx", background_js)

    def test_main_deletes_single_pdfs_after_diocese_mega(self) -> None:
        source = (REPO_ROOT / "main.py").read_text(encoding="utf-8")
        self.assertIn("Deleted", source)
        self.assertIn("single PDF file(s)", source)
        self.assertIn("CURRENT_DIR / result.file_path.name", source)
        self.assertIn("RAW_DIR / result.file_path.name", source)

    def test_harvest_workflow_runs_tests_before_harvester(self) -> None:
        repo_root = REPO_ROOT
        workflow = (repo_root / ".github" / "workflows" / "harvest.yml").read_text(encoding="utf-8")
        self.assertIn("run_tests:", workflow)
        self.assertIn("pip install pytest", workflow)
        self.assertIn("- name: Run tests", workflow)
        self.assertIn("python -m pytest -v --tb=short", workflow)
        self.assertIn("Upload harvest docs snapshot", workflow)
        self.assertIn("Rebuild diocese pages from latest main templates", workflow)
        self.assertIn("ocr/bulletin_layout.py", workflow)
        self.assertLess(
            workflow.index("Rebuild diocese pages from latest main templates"),
            workflow.index("Upload harvest docs snapshot"),
        )
        test_step = workflow.split("- name: Run tests", 1)[1].split("- name:", 1)[0]
        self.assertNotIn("continue-on-error: true", test_step)
        self.assertNotIn("Note test failures (harvest continues)", workflow)
        self.assertIn("[skip ci]", workflow)
        test_yml = (repo_root / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")
        self.assertIn('pymupdf>=1.24.0', test_yml)
        self.assertIn("[skip ci]", test_yml)
        self.assertIn("continue-on-error: true", workflow)
        self.assertIn("id: commit_harvest", workflow)
        self.assertIn("mega_pdf/*_mega_bulletin.pdf", workflow)
        self.assertIn("S2: do not commit PDFs", workflow)
        self.assertIn("scripts/push_harvest_results.py", workflow)
        self.assertIn("always() && !cancelled()", workflow)
        self.assertIn("needs.diocese.result != 'cancelled'", workflow)
        self.assertIn("Report diocese slice coverage", workflow)
        self.assertNotIn("git add -f parishes/newsletter_brain.json", workflow)
        self.assertNotIn("git add -f parishes/site_patterns.json", workflow)
        self.assertIn('HARVEST_MEGA_PDF: "1"', workflow)
        self.assertIn("cron: '0 13 * * 0'", workflow)
        self.assertIn("timezone: 'Europe/Dublin'", workflow)
        self.assertNotIn("cron: '0 14 * * 0'", workflow)
        self.assertIn("timeout-minutes: 360", workflow)
        self.assertIn("Warn if git commit failed", workflow)
        self.assertLess(workflow.index("- name: Run tests"), workflow.index("- name: Run Bulletin Harvester"))
        self.assertEqual(workflow.count("run: bash scripts/set_up_runner.sh"), 2)
        set_up = (repo_root / "scripts" / "set_up_runner.sh").read_text(encoding="utf-8")
        self.assertIn("ghostscript", set_up)
        self.assertIn("gs --version", set_up)
        stitcher = (repo_root / "harvester" / "stitcher.py").read_text(encoding="utf-8")
        self.assertIn("compress_pdf_inplace", stitcher)
        self.assertIn("write_first_page_preview", stitcher)
        commit_step = workflow.split("- name: Commit bulletins back to repo", 1)[1]
        self.assertNotIn("continue-on-error: true", commit_step.split("- name:", 1)[0])

    def test_deploy_pages_builds_extension_update_assets(self) -> None:
        workflow = (REPO_ROOT / ".github" / "workflows" / "deploy-pages.yml").read_text(encoding="utf-8")
        self.assertIn("push:", workflow)
        self.assertIn("docs/**", workflow)
        self.assertIn("extension/**", workflow)
        self.assertNotIn("- updates.xml", workflow)
        self.assertIn("mega_pdf/**", workflow)
        self.assertIn("Generate OCR bulletin viewers", workflow)
        self.assertIn("Harvest Parish Bulletins", workflow)
        self.assertNotIn("github.event.workflow_run.conclusion == 'failure'", workflow)
        self.assertIn("Download mega PDF artifacts from harvest run", workflow)
        self.assertIn("TRIGGERING_WORKFLOW:", workflow)
        self.assertIn("Download mega PDFs from latest harvest (OCR/docs-only deploys)", workflow)
        self.assertIn("Mega PDFs already present from the triggering harvest run", workflow)
        self.assertIn('select((.name | test("mega-bulletin-pdf"; "i")) and (.expired == false))', workflow)
        self.assertIn("--limit 80", workflow)
        self.assertIn("gh run download", workflow)
        self.assertIn("actions/download-artifact@v4", workflow)
        self.assertIn("if: github.event_name == 'workflow_run'", workflow)
        self.assertIn("run-id: ${{ github.event.workflow_run.id }}", workflow)
        self.assertIn('pattern: "*-mega-bulletin-pdf"', workflow)
        self.assertIn("Verify mega PDFs for Pages deploy", workflow)
        self.assertIn("WORKFLOW_RUN_ID: ${{ github.event.workflow_run.id || '' }}", workflow)
        self.assertIn("path: _harvest_artifacts", workflow)
        self.assertIn("github.event.workflow_run.path == '.github/workflows/harvest.yml'", workflow)
        self.assertIn("github.event.workflow_run.path == '.github/workflows/ocr-bulletin.yml'", workflow)
        self.assertIn("scripts/stage_mega_pdf_pair.py mega_pdf docs/mega_pdf _harvest_artifacts", workflow)
        self.assertIn("scripts.verify_ocr_sources _site", workflow)
        self.assertIn("done < <(find _harvest_artifacts -type f -name '*_mega_bulletin.pdf' -print0)", workflow)
        self.assertIn("Apply workflow docs snapshots to checkout", workflow)
        self.assertIn("harvest-docs-*", workflow)
        self.assertIn("ocr-docs-*", workflow)
        self.assertIn('pdfs=(mega_pdf/*_mega_bulletin.pdf)', workflow)
        self.assertIn('if [ "${EVENT_NAME}" = "workflow_run" ] && [ "${TRIGGERING_WORKFLOW}" = ".github/workflows/harvest.yml" ] && [ ${#pdfs[@]} -eq 0 ]; then', workflow)
        self.assertIn("deploying diocese pages without fresh mega PDFs", workflow)
        self.assertIn("Error: mega PDF is missing or empty:", workflow)
        self.assertIn("Error: file does not look like a PDF:", workflow)
        self.assertIn('if [ ! -s "${pdf}" ]; then', workflow)
        self.assertIn("exit 1", workflow)
        self.assertIn("Build Pages site (mega PDFs + extension zip)", workflow)
        self.assertIn("EXTENSION_PREV_VERSION", workflow)
        self.assertIn("Publish deploy summary", workflow)
        self.assertIn("cp -a docs/. _site/", workflow)
        self.assertIn("mkdir -p _site/mega_pdf", workflow)
        self.assertIn("cp -a mega_pdf/. _site/mega_pdf/", workflow)
        self.assertIn("Applied OCR docs/parishes snapshot", workflow)
        self.assertNotIn("find docs/mega_pdf -maxdepth 1 -type f -name '*.pdf' -delete", workflow)
        self.assertIn("Mega PDFs stay in docs/mega_pdf", workflow)
        self.assertIn("S2: harvest artifacts win", workflow)
        self.assertIn("Keep smaller committed", workflow)
        self.assertIn("parish_trainer.zip", workflow)
        self.assertIn("rm -f _site/updates.xml _site/extension/parish_trainer.crx", workflow)
        self.assertNotIn("scripts/write_updates_xml.py", workflow)
        self.assertNotIn("scripts/pack_extension_crx.py", workflow)
        self.assertIn(
            "( cd extension && zip -qr ../_site/extension/parish_trainer.zip . )",
            workflow,
        )
        self.assertNotIn("zip -qr _site/extension/parish_trainer.zip extension\n", workflow)
        self.assertIn("manifest.json at the zip root", workflow)
        self.assertNotIn('CODEBASE_BASE="https://www.parishpress.ie"', workflow)
        self.assertNotIn("EXTENSION_UPDATES_URL", workflow)

    def test_ocr_bulletin_workflow_configuration(self) -> None:
        workflow = (REPO_ROOT / ".github" / "workflows" / "ocr-bulletin.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("schedule:", workflow)
        self.assertIn("cron: '0 22 * * 0'", workflow)
        self.assertIn("timezone: 'Europe/Dublin'", workflow)
        self.assertIn('workflows: ["Harvest Parish Bulletins"]', workflow)
        self.assertIn("github.event.workflow_run.conclusion == 'success'", workflow)
        self.assertIn("github.event.workflow_run.conclusion == 'failure'", workflow)
        self.assertIn("github.event.workflow_run.head_branch == 'main'", workflow)
        self.assertNotIn("github.event.workflow_run.display_title", workflow)
        self.assertIn("github.event_name == 'schedule'", workflow)
        self.assertIn("Download harvest report for site rebuild", workflow)
        self.assertIn("Upload OCR docs snapshot", workflow)
        self.assertIn("docs/parishes/", workflow)
        self.assertIn("docs/mega_pdf/", workflow)
        self.assertIn('cp "${pdf_path}" "${index_path}" docs/mega_pdf/', workflow)
        self.assertIn('WEEK="${{ steps.stage.outputs.week }}"', workflow)
        self.assertIn("id: commit_ocr", workflow)
        self.assertIn("OCR push attempt", workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)
        self.assertNotIn("github.event.workflow_run.event == 'workflow_run'", workflow)
        self.assertIn("poppler-utils", workflow)
        self.assertIn("requirements-ocr.txt", workflow)
        self.assertIn("Download mega PDF artifacts from harvest run", workflow)
        self.assertIn("actions/download-artifact@v4", workflow)
        self.assertIn('pattern: "*-mega-bulletin-pdf"', workflow)
        self.assertIn("steps.harvest_run.outputs.run_id", workflow)
        self.assertIn("mega-bulletin-pdf", workflow)
        self.assertIn("Validate and stage the current harvest PDF and page index", workflow)
        self.assertNotIn("PAGES_BASE", workflow)
        self.assertIn("Wrong week or PDF name", workflow)
        self.assertIn("Rebuild diocese pages", workflow)
        self.assertIn("site_builder import run", workflow)
        self.assertIn("ocr/convert_bulletin.py", workflow)
        self.assertIn("ocr/generate_bulletin_pages.py", workflow)
        self.assertIn("GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}", workflow)
        # No OpenAI key is held; the wiring was removed at Frank's request (27/12/2026).
        self.assertNotIn("OPENAI_API_KEY: ${{", workflow)
        self.assertIn("git add docs", workflow)

    def test_ocr_staging_rejects_old_index_and_accepts_matching_pair(self) -> None:
        workflow = (REPO_ROOT / ".github/workflows/ocr-bulletin.yml").read_text(encoding="utf-8")
        stage = workflow.split("- name: Validate and stage", 1)[1]
        script = dedent(stage.split("python - <<'PY'\n", 1)[1].split("\n          PY", 1)[0])
        today = datetime.now(ZoneInfo("Europe/Dublin")).date()
        sunday = today - timedelta(days=(today.weekday() + 1) % 7)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "raw"
            raw.mkdir()
            staged = root / "staged"
            script = script.replace("/tmp/ocr-bulletins/raw", raw.as_posix())
            script = script.replace("/tmp/ocr-bulletins/staged", staged.as_posix())
            report_root = root / "_harvest_bulletins"
            report_root.mkdir()
            (report_root / "report.json").write_text(
                json.dumps({"target_date": sunday.isoformat()}), encoding="utf-8"
            )
            pdf = raw / "raphoe_mega_bulletin.pdf"
            pdf.write_bytes(b"%PDF-test")
            index = pdf.with_suffix(".pages.json")
            output = root / "outputs"
            env = {**os.environ, "GITHUB_OUTPUT": str(output)}

            for edition in (sunday - timedelta(days=7), sunday):
                with self.subTest(edition=edition):
                    index.write_text(
                        json.dumps({"date": edition.isoformat(), "pdf": pdf.name}), encoding="utf-8"
                    )
                    result = subprocess.run(
                        [sys.executable, "-c", script], cwd=root, env=env,
                        capture_output=True, text=True, check=False,
                    )
                    if edition != sunday:
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("Wrong week or PDF name", result.stdout)
                        self.assertIn("No valid current-week PDF and page-map pairs were staged", result.stderr)
                        self.assertFalse(output.exists())
                    else:
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual((staged / pdf.name).read_bytes(), pdf.read_bytes())
                        self.assertEqual((staged / index.name).read_bytes(), index.read_bytes())
                        self.assertEqual(output.read_text().strip(), f"week={sunday}")

    def test_ocr_convert_provider_fallback_order(self) -> None:
        source = (REPO_ROOT / "ocr" / "convert_bulletin.py").read_text(encoding="utf-8")
        self.assertIn('label = "Trying" if attempt == 1 else "Retrying"', source)
        self.assertIn("Mistral OCR (mistral-ocr-latest) on PDF ...", source)
        self.assertIn("Running image OCR with Gemini (Flash-Lite list) fallback ...", source)
        self.assertIn("Running image OCR with GitHub Models (gpt-4o-mini) fallback ...", source)
        self.assertIn("Running image OCR with OpenAI gpt-4o-mini fallback ...", source)
        self.assertIn("Tier 0 text extraction as fallback", source)
        mistral_idx = source.find("Mistral OCR (mistral-ocr-latest) on PDF ...")
        gemini_idx = source.find("Running image OCR with Gemini (Flash-Lite list) fallback ...")
        github_idx = source.find("Running image OCR with GitHub Models (gpt-4o-mini) fallback ...")
        openai_idx = source.find("Running image OCR with OpenAI gpt-4o-mini fallback ...")
        tier0_idx = source.find("Tier 0 text extraction as fallback")
        self.assertGreaterEqual(mistral_idx, 0)
        self.assertGreaterEqual(gemini_idx, 0)
        self.assertGreaterEqual(github_idx, 0)
        self.assertGreaterEqual(openai_idx, 0)
        self.assertGreaterEqual(tier0_idx, 0)
        self.assertLess(mistral_idx, gemini_idx)
        self.assertLess(gemini_idx, github_idx)
        self.assertLess(github_idx, openai_idx)
        self.assertLess(openai_idx, tier0_idx)

    def test_ocr_convert_beautifying_markup(self) -> None:
        source = (REPO_ROOT / "ocr" / "convert_bulletin.py").read_text(encoding="utf-8")
        self.assertIn('class="b-table"', source)
        self.assertIn('"b-title"', source)
        self.assertIn("_is_table_separator", source)
        self.assertIn('class="page-label"', source)

    def test_extension_version_bump_workflow_configuration(self) -> None:
        workflow = (REPO_ROOT / ".github" / "workflows" / "bump-extension-version.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertNotIn("push:\n    branches: [main]", workflow)
        self.assertIn('manifest_path = Path("extension/manifest.json")', workflow)
        self.assertIn("version must be major.minor.patch", workflow)
        self.assertIn('git commit -m "chore: bump extension version [skip ci]"', workflow)

    def test_bulletin_page_limit_constant(self) -> None:
        self.assertEqual(_MAX_BULLETIN_PAGES, 4)

    def test_parish_header_has_new_window_link(self) -> None:
        repo_root = REPO_ROOT
        stitcher_source = (repo_root / "harvester" / "stitcher.py").read_text(encoding="utf-8")
        tree = ast.parse(stitcher_source)
        header_fn = next(
            (
                node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == "_build_parish_header_pdf"
            ),
            None,
        )
        self.assertIsNotNone(header_fn, "Could not find _build_parish_header_pdf function in stitcher.py")
        link_calls = [
            node for node in ast.walk(header_fn)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "linkURL"
        ]
        self.assertTrue(link_calls)
        has_new_window = any(
            any(
                kw.arg == "newWindow"
                and isinstance(kw.value, ast.Constant)
                and kw.value.value is True
                for kw in call.keywords
            )
            for call in link_calls
        )
        self.assertTrue(has_new_window)

    def test_stitch_mega_pdf_skips_oversized_bulletins(self) -> None:
        """An undated PDF over _MAX_BULLETIN_PAGES is excluded. It has no issue date."""
        try:
            import pypdf
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas as rl_canvas
        except ImportError:
            self.skipTest("reportlab or pypdf not available")

        def _make_pdf(n_pages: int) -> bytes:
            buf = io.BytesIO()
            c = rl_canvas.Canvas(buf, pagesize=A4)
            for i in range(n_pages):
                c.drawString(72, 750, f"Page {i + 1} of {n_pages} — parish bulletin content here.")
                c.showPage()
            c.save()
            buf.seek(0)
            return buf.read()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            current_dir = root / "current"
            bulletins_dir = root / "bulletins"
            current_dir.mkdir()
            bulletins_dir.mkdir()

            # Write a 2-page PDF (should be included) and a 5-page PDF (should be excluded)
            ok_pdf = current_dir / "ok_parish.pdf"
            ok_pdf.write_bytes(_make_pdf(2))
            big_pdf = current_dir / "big_parish.pdf"
            big_pdf.write_bytes(_make_pdf(5))

            from datetime import date
            from harvester.fetcher import FetchResult

            results = [
                FetchResult(
                    key="ok_parish",
                    display_name="OK Parish",
                    status="ok",
                    url="https://ok.example.org/",
                    file_path=ok_pdf,
                    file_type="pdf",
                ),
                FetchResult(
                    key="big_parish",
                    display_name="Big Parish",
                    status="ok",
                    url="https://big.example.org/",
                    file_path=big_pdf,
                    file_type="pdf",
                ),
            ]

            import contextlib
            import io as _io
            captured = _io.StringIO()
            with contextlib.redirect_stdout(captured):
                stitch_mega_pdf(
                    results,
                    current_dir=current_dir,
                    bulletins_dir=bulletins_dir,
                    target=date(2026, 4, 27),
                )

            output = captured.getvalue()
            # The oversized PDF should have been skipped with a warning
            self.assertIn("big_parish", output)
            self.assertIn("5 pages", output)

            # The mega PDF must exist and contain only pages from the 2-page bulletin
            mega = bulletins_dir / "all_bulletins_2026-04-27.pdf"
            self.assertTrue(mega.exists())
            reader = pypdf.PdfReader(str(mega))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
            self.assertNotIn("Missing & Online-Only", text)
            # Mega PDF should have pages from the ok bulletin only — no
            # trailing missing/online-only sheet.
            ok_page_count = 2  # both pages have real text
            self.assertEqual(len(reader.pages), ok_page_count)

    def test_stitch_mega_pdf_includes_long_bulletin_with_fresh_heading(self) -> None:
        """A long PDF whose heading date is the target Sunday is included.

        An undated long PDF, and a long PDF with a stale heading date, stay out.
        """
        try:
            import pypdf
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas as rl_canvas
        except ImportError:
            self.skipTest("reportlab or pypdf not available")

        from datetime import date
        from harvester.config import MIN_PDF_BYTES
        from harvester.fetcher import FetchResult

        target = date(2026, 4, 27)

        def _make_pdf(lines_per_page: list[list[str]]) -> bytes:
            buf = io.BytesIO()
            c = rl_canvas.Canvas(buf, pagesize=A4)
            for lines in lines_per_page:
                y = 750
                for line in lines:
                    c.drawString(72, y, line)
                    y -= 18
                c.showPage()
            c.save()
            buf.seek(0)
            return buf.read()

        def _pad(path: Path, raw: bytes) -> None:
            path.write_bytes(raw + b"\n% " + b"0" * MIN_PDF_BYTES)

        filler = "weekly notices and mass times for the parish here."
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            current_dir = root / "current"
            bulletins_dir = root / "bulletins"
            current_dir.mkdir()
            bulletins_dir.mkdir()

            short_pdf = current_dir / "short_parish.pdf"
            _pad(short_pdf, _make_pdf([
                [f"SHORT OK INCLUDED {filler}"],
                [f"SHORT OK INCLUDED page two {filler}"],
            ]))
            undated_pdf = current_dir / "undated_parish.pdf"
            _pad(undated_pdf, _make_pdf([
                [f"UNDATED LONG EXCLUDED {filler}"] for _ in range(5)
            ]))
            fresh_pdf = current_dir / "fresh_parish.pdf"
            fresh_pages = [
                ["Parish Bulletin 26th April 2026", f"FRESH LONG INCLUDED {filler}"]
            ]
            fresh_pages.extend(
                [[f"FRESH LONG INCLUDED page {i} {filler}"] for i in range(2, 7)]
            )
            _pad(fresh_pdf, _make_pdf(fresh_pages))
            stale_pdf = current_dir / "stale_parish.pdf"
            _pad(stale_pdf, _make_pdf([
                ["Parish Bulletin 23rd February 2025", f"STALE LONG EXCLUDED {filler}"]
            ] + [[f"STALE LONG EXCLUDED page {i} {filler}"] for i in range(2, 8)]))

            results = [
                FetchResult(
                    key="short_parish",
                    display_name="Short Parish",
                    status="ok",
                    url="https://short.example.org/",
                    file_path=short_pdf,
                    file_type="pdf",
                ),
                FetchResult(
                    key="undated_parish",
                    display_name="Undated Parish",
                    status="ok",
                    url="https://undated.example.org/",
                    file_path=undated_pdf,
                    file_type="pdf",
                ),
                FetchResult(
                    key="fresh_parish",
                    display_name="Fresh Parish",
                    status="ok",
                    url="https://fresh.example.org/",
                    file_path=fresh_pdf,
                    file_type="pdf",
                ),
                FetchResult(
                    key="stale_parish",
                    display_name="Stale Parish",
                    status="ok",
                    url="https://stale.example.org/",
                    file_path=stale_pdf,
                    file_type="pdf",
                ),
            ]

            import contextlib
            import io as _io
            captured = _io.StringIO()
            with contextlib.redirect_stdout(captured):
                stitch_mega_pdf(
                    results,
                    current_dir=current_dir,
                    bulletins_dir=bulletins_dir,
                    target=target,
                )

            output = captured.getvalue()
            self.assertIn("undated_parish", output)
            self.assertIn("stale_parish", output)
            self.assertIn("fresh_parish", output)
            self.assertIn("this week's bulletin", output)

            mega = bulletins_dir / "all_bulletins_2026-04-27.pdf"
            self.assertTrue(mega.exists())
            reader = pypdf.PdfReader(str(mega))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
            self.assertIn("SHORT OK INCLUDED", text)
            self.assertIn("FRESH LONG INCLUDED", text)
            self.assertNotIn("UNDATED LONG EXCLUDED", text)
            self.assertNotIn("STALE LONG EXCLUDED", text)
            self.assertNotIn("23rd February 2025", text)
            self.assertEqual(len(reader.pages), 8)

    def test_build_parish_header_pdf_sets_new_window_for_website_link(self) -> None:
        mock_canvas = MagicMock()
        mock_canvas.stringWidth.return_value = 100.0
        canvas_module = SimpleNamespace(Canvas=MagicMock(return_value=mock_canvas))
        colors_module = SimpleNamespace(
            Color=MagicMock(return_value=object()),
            black=object(),
            blue=object(),
        )

        _build_parish_header_pdf(
            "Example Parish",
            "https://example.org/",
            (595.0, 842.0),
            colors_module,
            canvas_module,
        )

        self.assertTrue(mock_canvas.linkURL.called)
        self.assertTrue(mock_canvas.linkURL.call_args.kwargs.get("newWindow"))


class UrlDateParsingAndScoringTests(unittest.TestCase):
    """Unit tests for URL date extraction and candidate ranking helpers."""

    def test_extract_date_iso_format(self) -> None:
        from harvester.utils import extract_date_from_string
        from datetime import date as _date
        self.assertEqual(extract_date_from_string("2026-04-26"), _date(2026, 4, 26))
        self.assertEqual(extract_date_from_string("2026-05-03"), _date(2026, 5, 3))
        self.assertEqual(extract_date_from_string("2025-12-28"), _date(2025, 12, 28))

    def test_extract_date_iso_nodash(self) -> None:
        from harvester.utils import extract_date_from_string
        from datetime import date as _date
        self.assertEqual(extract_date_from_string("20260426"), _date(2026, 4, 26))
        self.assertEqual(extract_date_from_string("20260503"), _date(2026, 5, 3))

    def test_extract_date_weekend_yyyymmdddd(self) -> None:
        # Kilmore GoDaddy: 2026100304.pdf is the weekend of 3–4 October 2026.
        from harvester.utils import extract_date_from_string
        from harvester.bulletin_freshness import extract_bulletin_date
        from datetime import date as _date

        name = "2026100304.pdf"
        url = (
            "https://img1.wsimg.com/blobby/go/"
            "2400e7cd-c228-4722-a1c8-7b93b0d8a8f3/2026100304.pdf"
        )
        self.assertEqual(extract_date_from_string(name), _date(2026, 10, 4))
        self.assertEqual(extract_bulletin_date(url), _date(2026, 10, 4))
        self.assertEqual(extract_date_from_string("20260426"), _date(2026, 4, 26))
        self.assertIsNone(extract_date_from_string("20261003041"))

    def test_extract_date_ddmmyyyy(self) -> None:
        from harvester.utils import extract_date_from_string
        from datetime import date as _date
        self.assertEqual(extract_date_from_string("26042026"), _date(2026, 4, 26))

    def test_extract_date_slug_ordinal(self) -> None:
        from harvester.utils import extract_date_from_slug
        from datetime import date as _date
        # Antrim-style: "26th-April-2026" and "3rd-May-2026"
        self.assertEqual(extract_date_from_slug("26th-April-2026"), _date(2026, 4, 26))
        self.assertEqual(extract_date_from_slug("3rd-May-2026"), _date(2026, 5, 3))
        self.assertEqual(extract_date_from_slug("1st-January-2026"), _date(2026, 1, 1))
        self.assertEqual(extract_date_from_slug("22nd-November-2026"), _date(2026, 11, 22))

    def test_extract_date_slug_month_abbrev_trailing_dot(self) -> None:
        # Gurteen ChurchTV: 27-Sept.-2026.pdf under stale /uploads/2021/02/
        from harvester.utils import extract_date_from_slug, extract_date_from_string
        from harvester.bulletin_freshness import extract_bulletin_date
        from datetime import date as _date

        name = "Gurteen-Parish-Newsletter-27-Sept.-2026.pdf"
        url = (
            "https://www.churchtv.ie/wp-content/uploads/2021/02/"
            "Gurteen-Parish-Newsletter-27-Sept.-2026.pdf"
        )
        self.assertEqual(extract_date_from_slug(name), _date(2026, 9, 27))
        self.assertEqual(extract_date_from_string(name), _date(2026, 9, 27))
        self.assertEqual(extract_bulletin_date(url), _date(2026, 9, 27))

    def test_extract_date_year_monthname_day_glued(self) -> None:
        # Kilvarnet (Collooney): 2026Sept27RCB.pdf on GoDaddy wsimg CDN
        from harvester.utils import extract_date_from_string
        from harvester.bulletin_freshness import extract_bulletin_date
        from datetime import date as _date

        name = "2026Sept27RCB.pdf"
        url = (
            "https://img1.wsimg.com/blobby/go/feef6feb-5174-4089-b09e-a49e1802623a/"
            "downloads/1407acee-409a-4b68-8109-8ca794d908f3/2026Sept27RCB.pdf"
        )
        self.assertEqual(extract_date_from_string(name), _date(2026, 9, 27))
        self.assertEqual(extract_date_from_string("2026Aug30RCB.pdf"), _date(2026, 8, 30))
        self.assertEqual(extract_date_from_string("2026July14RCB.pdf"), _date(2026, 7, 14))
        self.assertEqual(extract_bulletin_date(url), _date(2026, 9, 27))
        self.assertEqual(
            extract_date_from_string("2026-August-16-Twentieth-Sunday.pdf"),
            _date(2026, 8, 16),
        )

    def test_extract_date_wix_split_year(self) -> None:
        from harvester.utils import extract_date_from_string
        from datetime import date as _date
        self.assertEqual(
            extract_date_from_string("Parish Bulletin 13th September 2 2026.pdf"),
            _date(2026, 9, 13),
        )
        self.assertEqual(
            extract_date_from_string("Parish Bulletin 6th September 2 2026.pdf"),
            _date(2026, 9, 6),
        )
        self.assertEqual(
            extract_date_from_string("Parish Bulletin 7th June 2026.pdf"),
            _date(2026, 6, 7),
        )

    def test_extract_date_slug_plain_dash(self) -> None:
        from harvester.utils import extract_date_from_slug
        from datetime import date as _date
        self.assertEqual(extract_date_from_slug("26-april-2026"), _date(2026, 4, 26))
        self.assertEqual(extract_date_from_slug("3-may-2026"), _date(2026, 5, 3))

    def test_extract_date_slug_underscore(self) -> None:
        from harvester.utils import extract_date_from_slug
        from datetime import date as _date
        self.assertEqual(extract_date_from_slug("5_april_2026"), _date(2026, 4, 5))

    def test_extract_date_slug_spaces(self) -> None:
        # saintmichaelthearchangel.godaddysites.com 2026-08-09: GoDaddy/wsimg
        # CDN downloads are named "Parish Bulletin 9th August 2026.pdf" —
        # %20-decoded filenames use literal spaces, not dashes/underscores.
        from harvester.utils import extract_date_from_slug
        from datetime import date as _date
        self.assertEqual(
            extract_date_from_slug("parish bulletin 9th august 2026"),
            _date(2026, 8, 9),
        )
        self.assertEqual(
            extract_date_from_slug("parish bulletin 31st may 2026"),
            _date(2026, 5, 31),
        )

    def test_rewrite_date_url_wix_slug_across_years(self) -> None:
        from harvester.utils import rewrite_date_url
        from datetime import date as _date
        example = (
            "https://www.parishofballinascreen.com/"
            "ballinascreen-desertmartin-parishes-7_june_2026"
        )
        self.assertEqual(
            rewrite_date_url(example, _date(2027, 6, 13)),
            "https://www.parishofballinascreen.com/"
            "ballinascreen-desertmartin-parishes-13_june_2027",
        )
        self.assertEqual(
            rewrite_date_url(example, _date(2028, 1, 9)),
            "https://www.parishofballinascreen.com/"
            "ballinascreen-desertmartin-parishes-9_january_2028",
        )

    def test_rewrite_date_url_preserves_ordinal_slug(self) -> None:
        from harvester.utils import rewrite_date_url
        from datetime import date as _date

        antrim = (
            "https://www-static.antrimparish.com/wp-content/uploads/2026/06/"
            "21st-June-2026.pdf"
        )
        self.assertEqual(rewrite_date_url(antrim, _date(2026, 6, 21)), antrim)
        self.assertEqual(
            rewrite_date_url(antrim, _date(2026, 6, 28)),
            "https://www-static.antrimparish.com/wp-content/uploads/2026/06/"
            "28th-June-2026.pdf",
        )

    def test_extract_candidate_date_combines_parsers(self) -> None:
        """_extract_candidate_date delegates to both extract_date_from_string and slug."""
        from harvester.fetcher import _extract_candidate_date
        from datetime import date as _date
        # ISO in a decoded URL path
        self.assertEqual(
            _extract_candidate_date("https://example.com/uploads/2026-04-26/bulletin.pdf"),
            _date(2026, 4, 26),
        )
        # Ordinal slug in filename
        self.assertEqual(
            _extract_candidate_date("https://antrimparish.com/wp-content/uploads/2026/04/26th-April-2026.pdf"),
            _date(2026, 4, 26),
        )
        # No date → None
        self.assertIsNone(_extract_candidate_date("https://example.com/bulletin.pdf"))

    def test_candidate_score_prefers_target_week_over_older(self) -> None:
        """A URL matching the target date must score higher than an older URL."""
        from harvester.fetcher import _candidate_score
        from datetime import date as _date
        target = _date(2026, 5, 3)
        may3_url = "https://antrimparish.com/wp-content/uploads/2026/05/3rd-May-2026.pdf"
        apr26_url = "https://antrimparish.com/wp-content/uploads/2026/04/26th-April-2026.pdf"
        self.assertGreater(
            _candidate_score(target, may3_url, "", 0),
            _candidate_score(target, apr26_url, "", 1),
        )

    def test_candidate_score_current_week_beats_undated(self) -> None:
        """A URL with a date in the current week outranks a URL with no date."""
        from harvester.fetcher import _candidate_score
        from datetime import date as _date
        target = _date(2026, 4, 26)
        dated_url = "https://example.com/wp-content/uploads/2026/04/26th-April-2026.pdf"
        undated_url = "https://example.com/bulletin.pdf"
        self.assertGreater(
            _candidate_score(target, dated_url, "", 0),
            _candidate_score(target, undated_url, "", 1),
        )

    def test_candidate_score_stale_dates_ranked_below_undated(self) -> None:
        """A URL with a clearly stale date scores lower than an undated URL."""
        from harvester.fetcher import _candidate_score
        from datetime import date as _date
        target = _date(2026, 5, 3)
        stale_url = "https://example.com/wp-content/uploads/2026/01/1st-January-2026.pdf"
        undated_url = "https://example.com/bulletin.pdf"
        # not_known_stale component makes stale rank below undated
        self.assertGreater(
            _candidate_score(target, undated_url, "", 1),
            _candidate_score(target, stale_url, "", 0),
        )

    def test_candidate_score_may3_over_apr26_realistic_urls(self) -> None:
        """Realistic Antrim-style URL: May 3rd ranks above April 26th on 3rd May."""
        from harvester.fetcher import _candidate_score
        from datetime import date as _date
        target = _date(2026, 5, 3)
        urls = [
            "https://www.antrimparish.com/wp-content/uploads/2026/04/26th-April-2026.pdf",
            "https://www.antrimparish.com/wp-content/uploads/2026/05/3rd-May-2026.pdf",
        ]
        scores = [_candidate_score(target, u, "", i) for i, u in enumerate(urls)]
        self.assertGreater(scores[1], scores[0], "May 3rd URL must outscore April 26th URL")


class ToolbarImprovementsTests(unittest.TestCase):
    def setUp(self):
        repo_root = REPO_ROOT
        self.content_js = (repo_root / "extension" / "content.js").read_text(encoding="utf-8")
        self.train_py = (repo_root / "train.py").read_text(encoding="utf-8")

    def test_toolbar_max_height_set(self):
        self.assertIn("maxHeight", self.content_js)
        self.assertIn("innerHeight", self.content_js)

    def test_toolbar_scroll_container(self):
        self.assertIn("ph-toolbar-scroll", self.content_js)
        self.assertIn("overflow-y: auto", self.content_js)

    def test_scroll_container_declared_before_use(self):
        # scrollContainer must be declared (createElement) before it is used
        # (setting .id / .style / .appendChild). A missing declaration caused a
        # ReferenceError that prevented the toolbar from rendering.
        decl_idx = self.content_js.find('scrollContainer = document.createElement("div")')
        use_idx  = self.content_js.find('scrollContainer.id = "ph-toolbar-scroll"')
        self.assertGreater(decl_idx, -1, "scrollContainer createElement declaration is missing")
        self.assertGreater(use_idx,  -1, "scrollContainer.id assignment is missing")
        self.assertLess(decl_idx, use_idx, "scrollContainer must be declared before it is used")

    def test_chrome_storage_guarded_in_main_world(self):
        # content.js runs in the MAIN world where chrome.storage is undefined.
        # Calls to chrome.storage.local must be guarded to avoid a TypeError crash
        # that previously prevented the toolbar from rendering.
        self.assertIn(
            'typeof chrome !== "undefined" && chrome.storage',
            self.content_js,
            "chrome.storage guard is missing in content.js",
        )

    def test_drag_clamp(self):
        # Dragging must clamp position to viewport
        self.assertIn("innerWidth - bw", self.content_js)
        self.assertIn("innerHeight - bh", self.content_js)

    def test_dock_button(self):
        self.assertIn("Snap to top-right corner", self.content_js)

    def test_chrome_interstitial_detection(self):
        self.assertIn("detectChromeInterstitial", self.content_js)
        self.assertIn("security-interstitial-content", self.content_js)
        self.assertIn("Click Advanced", self.content_js)

    def test_no_bulletin_button(self):
        self.assertIn("No bulletin here (skip)", self.content_js)
        self.assertIn("no_bulletin", self.content_js)

    def test_no_bulletin_train_handler(self):
        self.assertIn("no_bulletin", self.train_py)

    def test_pick_newest_recommended_label(self):
        self.assertIn("Recommended (newest)", self.content_js)

    def test_interstitial_result_list_scrollable(self):
        self.assertIn("ph-interstitial-banner", self.content_js)


class PickImageModeTests(unittest.TestCase):
    def setUp(self):
        repo_root = REPO_ROOT
        self.content_js = (repo_root / "extension" / "content.js").read_text(encoding="utf-8")

    def test_pick_image_mode_exists(self):
        self.assertIn("startPickImageMode", self.content_js)
        self.assertIn("stopPickImageMode", self.content_js)

    def test_pick_image_button_in_wizard(self):
        self.assertIn("Pick an image on this page", self.content_js)

    def test_pick_image_confirmation(self):
        self.assertIn("showPickImageConfirmation", self.content_js)
        self.assertIn("Pick another image too", self.content_js)

    def test_pick_image_cleans_up_on_close(self):
        self.assertIn("stopPickImageMode", self.content_js)


class DeadUrlTests(unittest.TestCase):
    def setUp(self):
        repo_root = REPO_ROOT
        self.content_js = (repo_root / "extension" / "content.js").read_text(encoding="utf-8")
        self.train_py = (repo_root / "train.py").read_text(encoding="utf-8")

    def test_dead_page_overlay_removed(self):
        self.assertNotIn("ph-dead-page-overlay", self.content_js)
        self.assertNotIn("Mark as Dead Website", self.content_js)
        self.assertNotIn("_detectAndShowDeadOverlay", self.content_js)

    def test_train_writes_dead_recipe(self):
        self.assertIn("_write_dead_recipe", self.train_py)
        self.assertIn("dead_url", self.train_py)

    def test_train_catches_navigation_errors(self):
        self.assertIn("err_name_not_resolved", self.train_py)
        self.assertIn("err_connection_refused", self.train_py)

    def test_dead_url_handler_in_mark_download(self):
        self.assertIn("dead_url", self.train_py)

    def test_bare_timeout_not_in_dead_url_errors(self):
        # "timeout" alone must NOT be a dead URL trigger (slow sites ≠ dead sites)
        self.assertNotIn('"timeout"', self.train_py.replace("'timeout'", '"timeout"'))
        # But the specific Chrome error code for timed-out connections must remain
        self.assertIn("err_connection_timed_out", self.train_py)


class WixViewerTests(unittest.TestCase):
    def setUp(self):
        repo_root = REPO_ROOT
        self.content_js = (repo_root / "extension" / "content.js").read_text(encoding="utf-8")

    def test_wix_viewer_detected(self):
        self.assertIn("wixlabs-pdf-dev.appspot.com", self.content_js)

    def test_wix_download_instruction_correct(self):
        # Must say TOP not bottom
        self.assertIn("TOP of the viewer", self.content_js)
        # Must NOT say "bottom of the viewer" for Wix
        self.assertNotIn("bottom of the viewer", self.content_js)

    def test_wix_url_extraction(self):
        self.assertIn("wixPdfUrl", self.content_js)

    def test_wix_viewer_type_in_detect(self):
        self.assertIn("wix_viewer", self.content_js)


class BlobUrlTests(unittest.TestCase):
    def setUp(self):
        repo_root = REPO_ROOT
        self.train_py = (repo_root / "train.py").read_text(encoding="utf-8")

    def test_blob_url_rejected(self):
        self.assertIn("blob:", self.train_py)
        self.assertIn("Blob URL detected", self.train_py)

    def test_network_request_monitor(self):
        self.assertIn("_seen_document_urls", self.train_py)
        self.assertIn('page.on("request"', self.train_py)

    def test_response_monitor_for_pdf_content_type(self):
        self.assertIn('page.on("response"', self.train_py)
        self.assertIn("application/pdf", self.train_py)

    def test_blob_url_substitution(self):
        self.assertIn("Substituted with real network URL", self.train_py)

    def test_blob_url_not_saved_to_recipe(self):
        self.assertIn("cannot be replayed", self.train_py)


class BulletinDateRankingTests(unittest.TestCase):
    def setUp(self):
        repo_root = REPO_ROOT
        self.content_js = (repo_root / "extension" / "content.js").read_text(encoding="utf-8")

    def test_date_first_sort_not_position_sort(self):
        # Must sort by dateScore when dates are available, not domIdx
        self.assertIn("hasFullDate", self.content_js)
        self.assertIn("dateScore", self.content_js)

    def test_inverted_position_tiebreaker(self):
        # When no dates, higher domIdx (later on page) should win
        self.assertIn("domIdx", self.content_js)
        self.assertIn("b.domIdx", self.content_js)

    def test_date_badge_shown_in_picker(self):
        self.assertIn("📅", self.content_js)

    def test_reversed_page_warning(self):
        self.assertIn("lists oldest first", self.content_js)

    def test_undated_links_separated(self):
        self.assertIn("No date found", self.content_js)

    def test_named_bulletins_handled(self):
        self.assertIn("easter sunday", self.content_js.lower())
        self.assertIn("christmas", self.content_js.lower())

    def test_bulletin_date_sort_fn_exists(self):
        self.assertIn("_bulletinDateSortFn", self.content_js)

    def test_get_display_date_helper_exists(self):
        self.assertIn("getDisplayDate", self.content_js)

    def test_this_week_candidate_highlight(self):
        self.assertIn("thisWeekCandidate", self.content_js)

    def test_dom_idx_stored_in_scored(self):
        # scored objects must carry domIdx for the sort comparator to use
        self.assertIn("domIdx: idx", self.content_js)


if __name__ == "__main__":
    unittest.main()
