"""Frank 12/12/2026: amateur mistakes found on the live site."""
from __future__ import annotations

import collections
import json
from pathlib import Path

from harvester.diocese_intro import (
    NO_ONLINE_NOTE, OLD_NO_ONLINE_NOTE, _esc, _link_office_email,
)
from harvester.report import _recipe_is_inactive
from scripts import site_text_fixes as fixes
from scripts.add_holding_pages import holding_page


def test_joined_letters_that_always_mean_the_same():
    vocab = collections.Counter()
    assert fixes.fix_word("Oĸce", vocab) == "Office"
    assert fixes.fix_word("ConĮrmation", vocab) == "Confirmation"
    assert fixes.fix_word("parishoĸce", vocab) == "parishoffice"


def test_other_odd_letters_only_when_the_word_is_known():
    vocab = collections.Counter({"reflection": 9, "difference": 5, "fitting": 4, "attitudes": 3})
    assert fixes.fix_word("reŇection", vocab) == "reflection"
    assert fixes.fix_word("diƯerence", vocab) == "difference"
    assert fixes.fix_word("Įƫng", vocab) == "fitting"
    for name in ("Domagała", "Budău", "Peńas"):
        assert fixes.fix_word(name, vocab) == name
    assert fixes.fix_word("Trōcaire", vocab) == "Trócaire"


def test_scripts_are_left_alone():
    text, n = fixes.fix_text("<p>Parish Oĸce</p><script>var a='Oĸce';</script>", collections.Counter())
    assert text == "<p>Parish Office</p><script>var a='Oĸce';</script>" and n == 1


def test_parish_pages_link_to_the_real_diocese_page(tmp_path):
    (tmp_path / "dioceses" / "cork-and-ross").mkdir(parents=True)
    page = tmp_path / "parishes" / "cork_and_ross" / "x.html"
    page.parent.mkdir(parents=True)
    page.write_text('<a href="../../dioceses/cork_and_ross/index.html">Cork</a>', encoding="utf-8")
    assert fixes.fix_diocese_links(tmp_path) == 1
    assert 'href="../../dioceses/cork-and-ross/index.html"' in page.read_text(encoding="utf-8")
    assert "../../dioceses/cork-and-ross/index.html" in holding_page("X", "cork_and_ross", "")
    assert "../../dioceses/ardagh-and-clonmacnoise/index.html" in holding_page("X", "ardagh", "")


def test_new_no_newsletter_wording_reaches_published_pages():
    old = f'<p class="intro-never-note">{_esc(OLD_NO_ONLINE_NOTE)}</p>'
    assert f'<p class="intro-never-note">{_esc(NO_ONLINE_NOTE)}</p>' in _link_office_email(old)
    assert "haven" in NO_ONLINE_NOTE


def test_borrowed_documents_are_switched_off():
    cards = {
        "kildare_and_leighlin": ["abbeyleix", "allen", "ballinakill", "ballyadams", "caraghprosperous", "carbury"],
    }
    for folder, keys in cards.items():
        for key in keys:
            data = json.loads((Path("parishes/recipes") / folder / f"{key}.json").read_text(encoding="utf-8-sig"))
            assert data.get("skip") is True, key
            assert _recipe_is_inactive(data), key


def test_loughlinstown_can_only_take_a_dated_file():
    data = json.loads(Path("parishes/recipes/dublin/loughlinstown.json").read_text(encoding="utf-8"))
    assert "/Dec-" in data["href_patterns"] and "policy" in data["href_skip_patterns"]
    assert ".pdf" not in data["href_patterns"]


def test_loughlinstown_policy_is_withheld_from_the_06_12_edition():
    from scripts.withhold_misfiled_kerry import INCIDENTS

    incident = next(i for i in INCIDENTS if "loughlinstown" in i.names)
    assert incident.identifies(
        "Social Media Policy The St. Columbanus Parish, Loughlinstown, Co. Dublin Social Media Policy sets out"
    )
    assert not incident.identifies("Loughlinstown parish newsletter Second Sunday of Advent")


def test_checked_leftovers_and_maths_code():
    vocab = collections.Counter()
    assert fixes.fix_word("RooƂng", vocab) == "Roofing"
    assert fixes.fix_word("Máirơn", vocab) == "Máirtín"
    text, n = fixes.fix_text("<p>the $6^{\\text{th}}$ of December</p>", vocab)
    assert text == "<p>the 6th of December</p>" and n == 1


def test_fossa_and_laragh_repaired_with_dated_names_only():
    # Switched back on 22/12/2026: the old picks were "11th-Sunday-13th.14th" (June) and "Lenten-Programme".
    fossa = json.loads(Path("parishes/recipes/kerry/fossa.json").read_text(encoding="utf-8"))
    laragh = json.loads(Path("parishes/recipes/kilmore/laraghkilmore.json").read_text(encoding="utf-8"))
    for data in (fossa, laragh):
        assert not data.get("skip") and ".pdf" not in data["href_patterns"]
    assert "lent" in laragh["href_skip_patterns"]


def test_the_eight_that_were_held_on_13_12_are_asked_again():
    """They brought home a Holy Week sheet, a Novena flyer, a "Blank Document". Such papers are refused now, and the eight were in the practice of 25/12/2026."""
    for path in ("cloyne/ballyhea", "clogher/enniskillen", "kerry/eyeries", "kerry/killarney",
                 "ardagh/kilenummerykillery", "down_and_connor/st-colmcilles",
                 "down_and_connor/glenariffeparish", "tuam/congcrosstheneale"):
        data = json.loads((Path("parishes/recipes") / f"{path}.json").read_text(encoding="utf-8-sig"))
        assert not data.get("skip") and "13/12/2026" in " ".join(data["operator_notes"]), path
    curry = json.loads(Path("parishes/recipes/achonry/curry.json").read_text(encoding="utf-8-sig"))
    assert curry["skip"] is True and _recipe_is_inactive(curry)  # no newsletter online
