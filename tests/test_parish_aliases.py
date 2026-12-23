from __future__ import annotations

import json
import unittest
from pathlib import Path

from harvester.fetcher import FetchResult
from harvester.parish_aliases import (
    ALIAS_TO_CANONICAL,
    DRIVE_FOLDER_LISTING_ERROR,
    HARVEST_INPUT_ALIASES,
    canonical_key,
    collapse_named_links,
    combined_display_name,
    is_alias_key,
    is_drive_folder_listing,
    reject_drive_folder_listing,
    resolve_harvest_key,
)
from ocr.generate_bulletin_pages import render_parish_link_grid

REPO_ROOT = Path(__file__).resolve().parent.parent


class ParishAliasTests(unittest.TestCase):
    def test_only_proved_aliases(self) -> None:
        self.assertEqual(
            ALIAS_TO_CANONICAL,
            {
                "ballintra": "drumholm-parish",
                "kilmacrenan": "drive-1kna8f6t54",
                "armoy": "ballycastleparish",
                "ballintoy": "ballycastleparish",
                "clontibret": "castleblayney",
                "tyholland": "monaghanrackwallace",
                "desertmartinparish": "parishofballinascreen",
                "parishofstjohncoleraine": "dmaparish",
                "galloonparish": "newtownbutler",
                "lisnaskeamaguiresbridgeparish": "lisnaskeamaguiresbridge",
                "rathmullan": "milfordrathmullanparishes",
                "streete": "rathowen",
                "fenagh": "mohill",
                "gortletteragh": "mohill",
                "leganballycloghan": "ardaghandmoydow",
                "grangepark": "edenmore",
                "moone": "narraghmore",
                "butlerstown": "stpaulswaterford",
                "newcastlefourmilewater": "ardfinnan",
                "touraneena": "ardfinnan",
                "strabane": "camusparish",
                "strangford": "saulandballeeparish",
                "glenarm": "carnlough",
                "kilkerley": "darveranddromiskin",
                "knockbridge": "darveranddromiskin",
                "louth": "darveranddromiskin",
                "portrushandbushmills": "portstewartparish",
                # 04/12/2026: proved shared bulletins that were only recipe notes.
                "ardfieldrathbarry": "barryroe",
                "clonakilty": "barryroe",
                "kilmeencastleventry": "barryroe",
                "rosscarberylisavaird": "barryroe",
                "timoleague": "barryroe",
                "caheragh": "bantry",
                "goleen": "bantry",
                "muintirbhaire": "bantry",
                "schull": "bantry",
                "drumgooland": "dromara",
                "kinsealy": "portmarnock",
                "newcastledublin": "saggart",
                "ballinderreen": "kinvara",
                "ballyfin": "mountrath",
                "bennekerry": "askea",
                "tinryland": "askea",
                "nurneykildangan": "kildareparish",
                "sallins": "naas",
                "twomilehouse": "naas",
                "bournea": "roscrea",
                "kyleandknock": "roscrea",
                "crusheen": "corofin",
                "ruandysart": "corofin",
                "tubberkilkeedy": "corofin",
                "shannon": "newmarketonfergus",
                "sixmilebridge": "newmarketonfergus",
                "coolcappakilcolman": "shanagoldenrobertstownfoynes",
                "glin": "shanagoldenrobertstownfoynes",
                "loughillballyhahill": "shanagoldenrobertstownfoynes",
                "stmarys": "stnicholas",
                "ardcath": "curraha",
                "holyfamilydrogheda": "stmarysdrogheda",
                "glenmore": "rosbercon",
                "slieverue": "ferrybank",
                "kilmeena": "westportaughaval",
                "duniryabbey": "tynagh",
                "lifford": "clonleighparish",
                "garvagh": "errigalparish",
                "caragh": "caraghprosperous",
                "bohola": "straide",
                "mourneabbey": "mallow",
                "newtownshandrum": "charleville",
                "parishofsionmills": "melmountparish",
                "seagoe": "moyraverty",
                "valleymount": "blessington",
            },
        )

    def test_coleraine_grid_merges_retired_row_without_touching_claudy(self) -> None:
        self.assertEqual(canonical_key("parishofstjohncoleraine"), "dmaparish")
        label = "Coleraine (Dunboe, Macosquin, Aghadowey)"
        sources = [
            ("Coleraine (St John)", "https://derrydiocese.org/parishes/coleraine"),
            ("DMA Parish (Claudy area)", "https://dmaparish.com/pdf/061226.pdf"),
            ("Claudy", "https://parishofclaudy.com/"),
        ]
        self.assertEqual(collapse_named_links(sources), [
            sources[2], (label, sources[1][1]),
        ])
        grid = render_parish_link_grid(sources, {
            "colerainedunboemacosquinaghadowey": "../../parishes/derry/dmaparish.html",
        })
        self.assertIn('href="../../parishes/derry/dmaparish.html"', grid)
        self.assertNotIn("Claudy area", grid)
        self.assertIn(">Claudy</a>", grid)

    def test_ballintra_is_drumholm(self) -> None:
        self.assertTrue(is_alias_key("ballintra"))
        self.assertEqual(canonical_key("ballintra"), "drumholm-parish")
        self.assertEqual(combined_display_name("ballintra"), "Drumholm (Ballintra)")
        self.assertEqual(combined_display_name("drumholm-parish"), "Drumholm (Ballintra)")
        self.assertFalse(is_alias_key("drumholm-parish"))

    def test_kilmacrenan_shares_gartan_termon_drive_file(self) -> None:
        gartan = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "raphoe" / "drive-1kna8f6t54.json").read_text(
                encoding="utf-8"
            )
        )
        kilmac = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "raphoe" / "kilmacrenan.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertIn("1KnA8F6t54", gartan.get("start_url", ""))
        self.assertIn("1KnA8F6t54", kilmac.get("start_url", ""))
        self.assertEqual(kilmac.get("alias_of"), "drive-1kna8f6t54")
        self.assertEqual(canonical_key("kilmacrenan"), "drive-1kna8f6t54")
        self.assertEqual(
            combined_display_name("drive-1kna8f6t54"),
            "Gartan/Termon (Kilmacrenan)",
        )

    def test_collapse_drops_duplicate_ballintra_row(self) -> None:
        collapsed = collapse_named_links(
            [
                ("Ballintra Parish", "https://www.facebook.com/donalquinn1959"),
                (
                    "Drumholm",
                    "https://www.parishpress.net/wp-content/uploads/parish-bulletins/donegal/raphoe/drumholm-parish/bulletin.pdf",
                ),
                ("Ardara", "http://ardara.ie/news/"),
            ]
        )
        names = [name for name, _url in collapsed]
        self.assertEqual(names.count("Drumholm (Ballintra)"), 1)
        self.assertNotIn("Ballintra Parish", names)
        self.assertIn("Ardara", names)
        drumholm_url = dict(collapsed)["Drumholm (Ballintra)"]
        self.assertIn("drumholm-parish/bulletin.pdf", drumholm_url)
        self.assertNotIn("facebook.com", drumholm_url)

    def test_grid_uses_one_drumholm_ballintra_name(self) -> None:
        html = render_parish_link_grid(
            [
                ("Ballintra Parish", "https://www.facebook.com/donalquinn1959"),
                (
                    "Drumholm",
                    "https://www.parishpress.net/wp-content/uploads/parish-bulletins/donegal/raphoe/drumholm-parish/bulletin.pdf",
                ),
            ]
        )
        self.assertIn("Drumholm (Ballintra)", html)
        self.assertNotIn("Ballintra Parish", html)
        self.assertEqual(html.count("parish-item"), 1)

    def test_recipes_keep_drumholm_pdf_and_mark_ballintra_alias(self) -> None:
        ballintra = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "raphoe" / "ballintra.json").read_text(
                encoding="utf-8"
            )
        )
        drumholm = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "raphoe" / "drumholm-parish.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(ballintra.get("alias_of"), "drumholm-parish")
        self.assertTrue(ballintra.get("skip"))
        self.assertEqual("https://www.parishpress.net/bulletin/raphoe/drumholm-parish", drumholm.get("start_url", ""))
        self.assertNotEqual(drumholm.get("skip"), True)

    def test_armoy_and_ballintoy_are_ballycastle(self) -> None:
        self.assertTrue(is_alias_key("armoy"))
        self.assertTrue(is_alias_key("ballintoy"))
        self.assertEqual(canonical_key("armoy"), "ballycastleparish")
        self.assertEqual(canonical_key("ballintoy"), "ballycastleparish")
        self.assertEqual(
            combined_display_name("ballycastleparish"),
            "Ballycastle (Armoy & Ballintoy)",
        )
        armoy = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "down_and_connor" / "armoy.json").read_text(
                encoding="utf-8"
            )
        )
        ballintoy = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "down_and_connor" / "ballintoy.json").read_text(
                encoding="utf-8"
            )
        )
        host = json.loads(
            (
                REPO_ROOT / "parishes" / "recipes" / "down_and_connor" / "ballycastleparish.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(armoy.get("alias_of"), "ballycastleparish")
        self.assertEqual(ballintoy.get("alias_of"), "ballycastleparish")
        self.assertTrue(armoy.get("skip"))
        self.assertTrue(ballintoy.get("skip"))
        self.assertEqual(host.get("display_name"), "Ballycastle (Ramoan & Ballintoy)")
        self.assertEqual(host.get("start_url"), "https://www.ballycastleparish.com/bulletins")
        self.assertTrue(host.get("parish_scoped_only"))
        self.assertNotEqual(host.get("skip"), True)

    def test_proved_clogher_and_derry_shared_bulletins(self) -> None:
        self.assertEqual(canonical_key("clontibret"), "castleblayney")
        self.assertEqual(canonical_key("tyholland"), "monaghanrackwallace")
        self.assertEqual(canonical_key("desertmartinparish"), "parishofballinascreen")
        clontibret = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "clogher" / "clontibret.json").read_text(
                encoding="utf-8"
            )
        )
        tyholland = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "clogher" / "tyholland.json").read_text(
                encoding="utf-8"
            )
        )
        desertmartin = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "derry" / "desertmartinparish.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(clontibret.get("alias_of"), "castleblayney")
        self.assertEqual(tyholland.get("alias_of"), "monaghanrackwallace")
        self.assertEqual(desertmartin.get("alias_of"), "parishofballinascreen")
        self.assertTrue(clontibret.get("skip"))
        self.assertTrue(tyholland.get("skip"))
        self.assertTrue(desertmartin.get("skip"))

    def test_shared_url_doubles_collapse(self) -> None:
        self.assertEqual(canonical_key("galloonparish"), "newtownbutler")
        self.assertEqual(canonical_key("rathmullan"), "milfordrathmullanparishes")
        self.assertEqual(
            canonical_key("lisnaskeamaguiresbridgeparish"), "lisnaskeamaguiresbridge"
        )
        self.assertEqual(combined_display_name("newtownbutler"), "Newtownbutler (Galloon)")
        self.assertEqual(
            combined_display_name("milfordrathmullanparishes"), "Milford & Rathmullan"
        )
        galloon = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "clogher" / "galloonparish.json").read_text(
                encoding="utf-8"
            )
        )
        rathmullan = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "raphoe" / "rathmullan.json").read_text(
                encoding="utf-8"
            )
        )
        milford = json.loads(
            (
                REPO_ROOT / "parishes" / "recipes" / "raphoe" / "milfordrathmullanparishes.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(galloon.get("alias_of"), "newtownbutler")
        self.assertEqual(rathmullan.get("alias_of"), "milfordrathmullanparishes")
        self.assertTrue(galloon.get("skip"))
        self.assertTrue(rathmullan.get("skip"))
        self.assertEqual(milford.get("display_name"), "Milford & Rathmullan")
        self.assertNotEqual(milford.get("skip"), True)

    def test_bruckless_harvest_input_is_not_a_skip_alias(self) -> None:
        self.assertEqual(HARVEST_INPUT_ALIASES["bruckless"], "drive-1rjeey-ayy")
        self.assertNotIn("bruckless", ALIAS_TO_CANONICAL)
        self.assertEqual(resolve_harvest_key("bruckless"), "drive-1rjeey-ayy")
        self.assertEqual(resolve_harvest_key("Bruckless"), "drive-1rjeey-ayy")
        self.assertEqual(resolve_harvest_key("drive-1rjeey-ayy"), "drive-1rjeey-ayy")
        self.assertEqual(resolve_harvest_key("ballintra"), "ballintra")
        recipe = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "raphoe" / "drive-1rjeey-ayy.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(recipe.get("display_name"), "Bruckless")
        self.assertFalse(recipe.get("skip"))

    def test_drive_folder_listing_never_stays_ok(self) -> None:
        folder = "https://drive.google.com/drive/folders/1jPOi4GRU22vAxeKNe5Y_doBJ3riPh7ZK"
        file_url = "https://drive.usercontent.google.com/download?id=1fiUdWkLFOaVNqaStLuM6Doqynx59_ss-&export=download"
        self.assertTrue(is_drive_folder_listing(folder))
        self.assertFalse(is_drive_folder_listing(file_url))
        self.assertFalse(
            is_drive_folder_listing("https://drive.google.com/file/d/1KnA8F6t54NmbyeitUGgtfWxN2IqFMDOa/view")
        )
        bad = reject_drive_folder_listing(
            FetchResult(key="drive-1rjeey-ayy", display_name="Bruckless", status="ok", url=folder)
        )
        self.assertEqual(bad.status, "error")
        self.assertEqual(bad.error, DRIVE_FOLDER_LISTING_ERROR)
        good = reject_drive_folder_listing(
            FetchResult(key="drive-1rjeey-ayy", display_name="Bruckless", status="ok", url=file_url)
        )
        self.assertEqual(good.status, "ok")
        self.assertEqual(good.error, "")


    def test_legan_shares_ardagh_and_moydow(self) -> None:
        self.assertTrue(is_alias_key("leganballycloghan"))
        self.assertEqual(canonical_key("leganballycloghan"), "ardaghandmoydow")
        self.assertEqual(
            combined_display_name("ardaghandmoydow"),
            "Ardagh and Moydow (Legan & Ballycloghan)",
        )
        legan = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "ardagh" / "leganballycloghan.json").read_text(
                encoding="utf-8"
            )
        )
        host = json.loads(
            (REPO_ROOT / "parishes" / "recipes" / "ardagh" / "ardaghandmoydow.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(legan.get("alias_of"), "ardaghandmoydow")
        self.assertTrue(legan.get("skip"))
        self.assertNotEqual(host.get("skip"), True)

    def test_st_carlo_twins_alias_ardfinnan_same_html_pin(self) -> None:
        root = REPO_ROOT / "parishes" / "recipes" / "waterford_and_lismore"
        ardfinnan = json.loads((root / "ardfinnan.json").read_text(encoding="utf-8"))
        newcastle = json.loads(
            (root / "newcastlefourmilewater.json").read_text(encoding="utf-8")
        )
        touraneena = json.loads((root / "touraneena.json").read_text(encoding="utf-8"))
        page = ardfinnan["start_url"]  # 02/12/2026: home page listing, was the 7th & 8th post
        self.assertIn("stcarloacutisparish.ie/", page)
        self.assertFalse(ardfinnan.get("skip"))
        self.assertFalse(is_alias_key("ardfinnan"))
        for recipe, key in (
            (newcastle, "newcastlefourmilewater"),
            (touraneena, "touraneena"),
        ):
            self.assertEqual(recipe["parish_key"], key)
            self.assertEqual(recipe["start_url"], page)
            self.assertEqual(recipe["site_type"], ardfinnan["site_type"])
            self.assertEqual(recipe["steps"][-1]["action"], "print_to_pdf")
            self.assertTrue(recipe["steps"][-1].get("skip_listing_nav"))
            self.assertFalse(recipe.get("skip"))
            self.assertEqual(canonical_key(key), "ardfinnan")
            self.assertTrue(is_alias_key(key))
        self.assertEqual(
            combined_display_name("ardfinnan"),
            "St Carlo Acutis Parish (Ardfinnan, Newcastle & Fourmilewater, Touraneena)",
        )
        collapsed = collapse_named_links(
            [
                ("Ardfinnan", page),
                ("Newcastle & Fourmilewater", page),
                ("Touraneena", page),
            ]
        )
        names = [name for name, _url in collapsed]
        self.assertEqual(names, ["St Carlo Acutis Parish (Ardfinnan, Newcastle & Fourmilewater, Touraneena)"])


if __name__ == "__main__":
    unittest.main()


class SharedNotesAreLinked(unittest.TestCase):
    """A recipe that says 'Harvest once under X' must be an alias of X (04/12/2026).

    35 shared parishes were only notes, so the site showed Schull, Goleen,
    Clonakilty… as missing instead of under their partner's bulletin.
    """

    def test_every_harvest_once_under_note_is_an_alias(self) -> None:
        import json
        import re
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        statuses = json.loads((root / "parishes" / "parish_status.json").read_text(encoding="utf-8"))["parishes"]
        missing = []
        for path in sorted((root / "parishes" / "recipes").glob("*/*.json")):
            try:
                meta = json.loads(path.read_text(encoding="utf-8-sig"))
            except ValueError:
                continue
            if meta.get("site_type") != "link_only":
                continue
            m = re.search(r"[Hh]arvest once under ([a-z0-9_-]+)", str(meta.get("reason") or ""))
            if m and m.group(1).rstrip(".") in statuses and ALIAS_TO_CANONICAL.get(path.stem) != m.group(1).rstrip("."):
                missing.append((path.stem, m.group(1)))
        self.assertEqual(missing, [])

