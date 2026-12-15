"""Frank 13/12/2026: four non-newsletters published for 13/12 are withheld.

15/12/2026: Sutton and Kilmore & Killyleagh moved from named incidents to harvester/gate.py
(NOT_A_NEWSLETTER); their tests are in tests/test_gate.py and tests/test_gate_deploy.py."""
from __future__ import annotations

from scripts.withhold_misfiled_kerry import INCIDENTS, ISSUE, _almost_no_text


def _incident(key):
    return next(i for i in INCIDENTS if key in i.names and i.issue == "2026-12-13")


def test_only_the_two_picture_incidents_are_for_13_12():
    new = sorted(next(iter(i.names)) for i in INCIDENTS if i.issue == "2026-12-13")
    assert new == ["dromore", "edenderry"]
    assert ISSUE == "2026-12-06"  # older incidents stay tied to their own edition


def test_text_markers_match_the_wrong_documents_only():
    from harvester.gate import NOT_A_NEWSLETTER

    def codes(text):
        head = " ".join(text.lower().replace("&", " & ").split())
        return {c for c, pattern in NOT_A_NEWSLETTER if pattern.search(head)}

    assert codes("Child Safeguarding & Protection Service NEWSLETTER DECEMBER 2026 A Moment of Solidarity") == {"diocesan_safeguarding_newsletter"}
    assert not codes("St Fintan's Parish Sutton newsletter Third Sunday of Advent")
    assert codes("Media Permission Form Child's / young person's consent I (insert full name)") == {"policy_or_form"}
    assert not codes("Kilmore and Killyleagh parish bulletin Gaudete Sunday")


def test_pictures_are_matched_by_their_file():
    assert _almost_no_text("Dromore https://www.dromorecatholicparish.com/")
    assert _almost_no_text("[illegible] [illegible]")
    assert not _almost_no_text("PARISH of Maghera DECEMBER 2026 THIRD SUNDAY OF ADVENT Gaudete Sunday "
                               "Sunday Cycle B Psalter Week MASS TIMES Saturday Vigil 6pm Sunday 9am 11am")
    assert _incident("dromore").kind == "junk" and _incident("dromore").digest
    assert _incident("edenderry").digest
