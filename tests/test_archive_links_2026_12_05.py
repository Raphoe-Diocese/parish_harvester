"""Archive links on diocese and parish pages (05/12/2026, Frank)."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


folders_mod = _load("drive_archive_folders")
enrich = _load("enrich_site")
archive = _load("build_drive_archive")

PARISH_HTML = (
    '<html><body><a class="download-link-top pdf-force-download" href="x.pdf">Download PDF</a><div>bulletin</div>\n'
    '<section class="parish-section"><h2>Other RAPHOE Parishes</h2></section>\n'
    "<footer>f</footer></body></html>"
)


class JoinTests(unittest.TestCase):
    def test_join_maps_names_to_drive_ids(self):
        folder_map = {"raphoe": {"name": "Raphoe Diocese", "parishes": {"ardara": "Ardara", "glenties": "Glenties"}}}
        dirs = [
            {"Path": "Raphoe Diocese", "ID": "D1", "IsDir": True},
            {"Path": "Raphoe Diocese/Ardara", "ID": "P1", "IsDir": True},
        ]
        out = folders_mod.join(folder_map, dirs)
        self.assertEqual(out["raphoe"]["folder_id"], "D1")
        self.assertEqual(out["raphoe"]["parishes"], {"ardara": {"name": "Ardara", "folder_id": "P1"}})
        self.assertFalse(out["raphoe"]["public"])

    def test_join_keeps_earlier_ids_and_public_flag(self):
        previous = {"raphoe": {"folder_id": "D1", "public": True,
                               "parishes": {"glenties": {"name": "Glenties", "folder_id": "P2"}}}}
        folder_map = {"raphoe": {"name": "Raphoe Diocese", "parishes": {"glenties": "Glenties"}}}
        out = folders_mod.join(folder_map, [], previous)
        self.assertEqual(out["raphoe"]["folder_id"], "D1")
        self.assertTrue(out["raphoe"]["public"])
        self.assertEqual(out["raphoe"]["parishes"]["glenties"]["folder_id"], "P2")

    def test_merge_folder_map_keeps_earlier_parishes(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "map.json"
            archive.merge_folder_map(path, {"raphoe": {"name": "Raphoe Diocese", "parishes": {"ardara": "Ardara"}}})
            data = archive.merge_folder_map(path, {"raphoe": {"name": "Raphoe Diocese", "parishes": {"inver": "Inver"}}})
            self.assertEqual(data["raphoe"]["parishes"], {"ardara": "Ardara", "inver": "Inver"})


class PublicCheckTests(unittest.TestCase):
    def test_public_folder_page_with_sign_in_button(self):
        body = ('<html><head><title>Raphoe Diocese - Google Drive</title></head><body>'
                '<a href="https://accounts.google.com/ServiceLogin?x">Sign in</a> Ardara</body></html>')
        self.assertTrue(folders_mod.is_public_folder_page(body, "Raphoe Diocese"))

    def test_ampersand_in_name(self):
        body = "<title>Down &amp; Connor Diocese - Google Drive</title>"
        self.assertTrue(folders_mod.is_public_folder_page(body, "Down & Connor Diocese"))

    def test_sign_in_or_no_access_page_is_not_public(self):
        self.assertFalse(folders_mod.is_public_folder_page("<title>Google Drive: Sign-in</title>", "Raphoe Diocese"))
        self.assertFalse(folders_mod.is_public_folder_page(
            "<title>Raphoe Diocese - Google Drive</title> You need access", "Raphoe Diocese"))


class SiteLinkTests(unittest.TestCase):
    def _site(self, td: str) -> Path:
        site = Path(td)
        (site / "dioceses" / "raphoe").mkdir(parents=True)
        (site / "dioceses" / "raphoe" / "index.html").write_text(PARISH_HTML, encoding="utf-8")
        (site / "parishes" / "raphoe").mkdir(parents=True)
        (site / "parishes" / "raphoe" / "ardara.html").write_text(PARISH_HTML, encoding="utf-8")
        (site / "parishes" / "raphoe" / "ardara-ocr.html").write_text(PARISH_HTML, encoding="utf-8")
        return site

    def test_public_folders_are_linked_before_the_parish_list(self):
        folders = {"raphoe": {"name": "Raphoe Diocese", "folder_id": "D1", "public": True,
                              "parishes": {"ardara": {"name": "Ardara", "folder_id": "P1"}}}}
        with tempfile.TemporaryDirectory() as td:
            site = self._site(td)
            self.assertEqual(enrich.add_archive_links(site, folders), 2)
            dio = (site / "dioceses" / "raphoe" / "index.html").read_text(encoding="utf-8")
            par = (site / "parishes" / "raphoe" / "ardara.html").read_text(encoding="utf-8")
            self.assertIn("https://drive.google.com/drive/folders/D1", dio)
            self.assertIn("Open the Raphoe Diocese archive", dio)
            self.assertIn("https://drive.google.com/drive/folders/P1", par)
            self.assertIn("Open Ardara&#x27;s past newsletters", par)
            self.assertLess(par.index("archive-section"), par.index('<section class="parish-section">'))
            # top button sits right after the Download PDF button
            self.assertIn('Download PDF</a> <a class="download-link-top archive-link-top"', par)
            self.assertIn("Past newsletters (archive)", par)
            self.assertIn("Past weeks (archive)", dio)
            # text page untouched; running twice adds nothing
            self.assertNotIn("archive-section", (site / "parishes" / "raphoe" / "ardara-ocr.html").read_text())
            self.assertEqual(enrich.add_archive_links(site, folders), 0)

    def test_private_folders_are_not_linked(self):
        folders = {"raphoe": {"name": "Raphoe Diocese", "folder_id": "D1", "public": False,
                              "parishes": {"ardara": {"name": "Ardara", "folder_id": "P1"}}}}
        with tempfile.TemporaryDirectory() as td:
            site = self._site(td)
            self.assertEqual(enrich.add_archive_links(site, folders), 0)
            self.assertNotIn("drive.google.com", (site / "parishes" / "raphoe" / "ardara.html").read_text())

    def test_long_diocese_slug(self):
        folders = {"galway": {"name": "Galway Diocese", "folder_id": "G1", "public": True, "parishes": {}}}
        with tempfile.TemporaryDirectory() as td:
            site = Path(td)
            page = site / "dioceses" / "galway-kilmacduagh-and-kilfenora" / "index.html"
            page.parent.mkdir(parents=True)
            page.write_text(PARISH_HTML, encoding="utf-8")
            self.assertEqual(enrich.add_archive_links(site, folders), 1)
            self.assertIn("folders/G1", page.read_text())


if __name__ == "__main__":
    unittest.main()


def test_a_parish_with_no_newsletter_this_week_keeps_its_address():
    """21/12/2026: the weekly rewrite forgot 181 parishes, so their archive links vanished."""
    previous = {"raphoe": {"name": "Raphoe Diocese", "folder_id": "R", "public": True, "parishes": {
                    "inverparish": {"name": "Inver", "folder_id": "I"}, "ardara": {"name": "Ardara", "folder_id": "OLD"}}},
                "killala": {"name": "Killala Diocese", "folder_id": "K", "public": True, "parishes": {}}}
    out = folders_mod.join({"raphoe": {"name": "Raphoe Diocese", "parishes": {"ardara": "Ardara"}}},
                           [{"Path": "Raphoe Diocese", "ID": "R", "IsDir": True},
                            {"Path": "Raphoe Diocese/Ardara", "ID": "NEW", "IsDir": True}], previous)
    assert out["raphoe"]["parishes"] == {"ardara": {"name": "Ardara", "folder_id": "NEW"},
                                         "inverparish": {"name": "Inver", "folder_id": "I"}}
    assert out["killala"]["folder_id"] == "K"


def test_the_forgotten_addresses_are_back():
    import json
    data = json.loads((Path(__file__).parents[1] / "parishes/drive_archive_folders.json").read_text(encoding="utf-8"))
    for folder, key in (("raphoe", "inverparish"), ("dublin", "baldoyle"), ("dublin", "bohernabreena"),
                        ("cork_and_ross", "carrigaline"), ("cork_and_ross", "crosshaven"), ("clonfert", "loughrea")):
        assert data[folder]["parishes"][key]["folder_id"], key
