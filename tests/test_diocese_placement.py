"""Every parish under its own diocese, everywhere (Frank 11/12/2026).

Achonry's Foxford and Gurteen were on the Derry page, Ballaghaderreen on
Clogher, Cloghan-Banagher (Ardagh) on Achonry, Raphoe's "missing" list had
Derry's Burt, Inch & Fahan, and diocese-blind name aliases put "Milford &
Rathmullan" on Cloyne, "Ballycastle (Armoy & Ballintoy)" on Killala and
"St Paul's (Butlerstown)" on Down & Connor and Limerick. These tests keep
all of it from coming back.
"""
import json
import subprocess
import sys
from pathlib import Path

from harvester import diocese_membership as dm
from harvester.parish_aliases import canonical_key_for_name, collapse_named_links

ROOT = Path(__file__).resolve().parent.parent


def test_whole_repo_has_every_parish_in_its_own_diocese():
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_diocese_placement as check

    errors = check.check(ROOT)
    assert errors == [], "\n".join(errors)


def test_check_script_runs_from_the_command_line():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_diocese_placement.py")],
                         capture_output=True, text=True, cwd=ROOT)
    assert out.returncode == 0, out.stdout + out.stderr
    assert "Diocese placement: OK" in out.stdout


def test_light_parser_matches_the_harvester_parser():
    from harvester.fetcher import parse_evidence_file

    for row in json.loads((ROOT / "parishes" / "dioceses.json").read_text(encoding="utf-8"))["dioceses"]:
        stem = Path(row["evidence_file"]).name.removesuffix("_bulletin_urls.txt")
        full = [(e.key, e.display_name) for e in parse_evidence_file(stem)]
        assert dm.parse_evidence_parishes(ROOT / row["evidence_file"]) == full, row["key"]


def test_known_parishes_have_the_right_home():
    assert dm.diocese_of("foxford") == "achonry"
    assert dm.diocese_of("gurteen") == "achonry"
    assert dm.diocese_of("ballaghaderreen") == "achonry"
    assert dm.diocese_of("cloghanbanagher") == "ardagh"
    assert dm.diocese_of("fahanparish") == "derry"
    assert dm.diocese_of("donaghmorearmagh") == "armagh"
    assert dm.diocese_of("donaghmore") == "dromore"
    assert dm.diocese_of("milfordcloyne") == "cloyne"
    assert dm.diocese_of("milfordrathmullanparishes") == "raphoe"
    assert not dm.belongs("foxford", "derry")


def test_same_name_in_two_dioceses_is_never_merged_across_them():
    # Without a diocese a shared name is left alone.
    assert canonical_key_for_name("Milford") is None
    assert canonical_key_for_name("Ballycastle") is None
    assert canonical_key_for_name("St Paul's") is None
    # With one, only that diocese's parish matches.
    assert canonical_key_for_name("Milford", "cloyne") is None
    assert canonical_key_for_name("Milford", "raphoe") == "milfordrathmullanparishes"
    assert canonical_key_for_name("Ballycastle", "killala") is None
    assert canonical_key_for_name("Ballycastle", "down-and-connor") == "ballycastleparish"
    assert canonical_key_for_name("St Paul's", "limerick") is None
    assert canonical_key_for_name("St. Paul's", "waterford_and_lismore") == "stpaulswaterford"
    # Unique names still merge without a diocese.
    assert canonical_key_for_name("Ballintra") == "drumholm-parish"
    assert collapse_named_links([("Milford", "u")], diocese="cloyne") == [("Milford", "u")]
    assert collapse_named_links([("Ballycastle", "u")], diocese="killala") == [("Ballycastle", "u")]


def test_diocese_pages_list_only_that_dioceses_parishes(tmp_path):
    from harvester.diocese_intro import build_diocese_week_summary

    derry = build_diocese_week_summary("derry", parish_status={})
    names = [n.name.lower() for n in derry.never_publish + derry.missing + derry.stale]
    assert not any("foxford" in n or "churchtv" in n or "misfiled" in n for n in names)
    achonry = build_diocese_week_summary("achonry", parish_status={})
    from harvester.parish_aliases import is_alias_key
    assert achonry.total == len([k for k in dm.listed_keys("achonry") if not is_alias_key(k)])
    assert "Cloghan-Banagher" not in [n.name for n in achonry.never_publish]


def test_site_builder_skips_recipes_of_other_dioceses():
    from harvester import site_builder

    stems = {p.stem for p in site_builder._recipe_files("derry")}
    assert stems <= dm.listed_keys("derry")
    assert "dmaparish" in stems


def test_checker_catches_a_misfiled_recipe(tmp_path):
    """A copy of the repo's parish lists with one recipe dropped in the wrong folder."""
    import shutil

    sys.path.insert(0, str(ROOT / "scripts"))
    import check_diocese_placement as check

    repo = tmp_path / "repo"
    (repo / "parishes" / "recipes" / "derry").mkdir(parents=True)
    for f in (ROOT / "parishes").glob("*_bulletin_urls.txt"):
        shutil.copy(f, repo / "parishes" / f.name)
    shutil.copy(ROOT / "parishes" / "dioceses.json", repo / "parishes" / "dioceses.json")
    (repo / "parishes" / "recipes" / "derry" / "foxford.json").write_text(
        json.dumps({"parish_key": "foxford", "diocese": "derry"}), encoding="utf-8")
    (repo / "parishes" / "recipes" / "derry" / "newhost.json").write_text(
        json.dumps({"parish_key": "newhost", "diocese": "derry"}), encoding="utf-8")
    (repo / "parishes" / "missing_parishes.json").write_text(json.dumps({"parishes": [
        {"key": "burt", "name": "Burt, Inch and Fahan", "diocese": "raphoe"}]}), encoding="utf-8")
    errors = "\n".join(check.check(repo))
    dm.clear_cache()
    assert "foxford' is a achonry parish, filed under derry" in errors
    assert "'newhost' is on no diocese list" in errors
    assert "'Fahan' is a derry parish" in errors


def test_a_name_containing_another_parish_key_does_not_hide_it():
    """Ballyforan contains "oran": Oran used to vanish from the Elphin list."""
    from harvester import site_builder

    links, _ = site_builder._parish_links_with_harvest("elphin", ROOT / "Bulletins" / "report.json")
    names = [l["name"] for l in links]
    assert "Oran" in names and "Ballyforan" in names


def test_amalgamated_parishes_are_shown_once():
    """Frank 12/12/2026: amalgamated / joint-newsletter parishes listed separately."""
    from harvester.parish_aliases import canonical_key, combined_display_name, is_alias_key

    # Same parish under two names (Derry's own list: "Lifford (Clonleigh)",
    # "Garvagh (Errigal)", "Strabane (Camus)"); Caragh has two diocese cards.
    assert canonical_key("lifford") == "clonleighparish"
    assert canonical_key("garvagh") == "errigalparish"
    assert canonical_key("strabane") == "camusparish"
    assert canonical_key("caragh") == "caraghprosperous"
    # No newsletter of their own: in the neighbour's newsletter.
    for alias, home in {"bohola": "straide", "mourneabbey": "mallow", "newtownshandrum": "charleville",
                        "parishofsionmills": "melmountparish", "seagoe": "moyraverty",
                        "valleymount": "blessington"}.items():
        assert is_alias_key(alias) and canonical_key(alias) == home
    assert combined_display_name("melmountparish") == "Melmount & Sion Mills"
    assert combined_display_name("charleville") == "Charleville & Newtownshandrum"
    # Raphoe: Doe is part of Dunfanaghy & Creeslough, Lettermacaward of Dungloe.
    missing = json.loads((ROOT / "parishes" / "missing_parishes.json").read_text(encoding="utf-8"))
    assert not {r["key"] for r in missing["parishes"]} & {"doe", "lettermacaward", "burt"}


def test_checker_catches_an_unshown_amalgamation(tmp_path, monkeypatch):
    import shutil
    from harvester import parish_aliases

    sys.path.insert(0, str(ROOT / "scripts"))
    import check_diocese_placement as check

    repo = tmp_path / "repo"
    shutil.copytree(ROOT / "parishes", repo / "parishes")
    missing = json.loads((repo / "parishes" / "missing_parishes.json").read_text(encoding="utf-8"))
    missing["parishes"].append({"key": "doe", "name": "Doe (Creeslough)", "diocese": "raphoe"})
    (repo / "parishes" / "missing_parishes.json").write_text(json.dumps(missing), encoding="utf-8")
    trimmed = {k: v for k, v in parish_aliases.ALIAS_TO_CANONICAL.items() if k not in {"newtownshandrum", "garvagh"}}
    monkeypatch.setattr(parish_aliases, "ALIAS_TO_CANONICAL", trimmed)
    errors = "\n".join(check.check(repo))
    dm.clear_cache()
    assert "'newtownshandrum' shares charleville's newsletter" in errors
    assert "'creeslough' is already covered by the listed parish 'Dunfanaghy & Creeslough (Clondahorkey)'" in errors
    assert "'Garvagh' [garvagh] is also named inside 'Garvagh (Errigal)'" in errors
