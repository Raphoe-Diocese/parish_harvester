"""Frank 13/12/2026: four non-newsletters published for 13/12 are withheld."""
from __future__ import annotations

from scripts.withhold_misfiled_kerry import INCIDENTS, ISSUE, _almost_no_text


def _incident(key):
    return next(i for i in INCIDENTS if key in i.names and i.issue == "2026-12-13")


def test_only_the_four_new_incidents_are_for_13_12():
    new = sorted(next(iter(i.names)) for i in INCIDENTS if i.issue == "2026-12-13")
    assert new == ["dromore", "edenderry", "kilmoreandkillyleagh", "sutton"]
    assert ISSUE == "2026-12-06"  # older incidents stay tied to their own edition


def test_text_markers_match_the_wrong_documents_only():
    sutton = _incident("sutton").identifies
    assert sutton("Child Safeguarding & Protection Service NEWSLETTER DECEMBER 2026 A Moment of Solidarity")
    assert not sutton("St Fintan's Parish Sutton newsletter Third Sunday of Advent")
    form = _incident("kilmoreandkillyleagh").identifies
    assert form("Media Permission Form Child's / young person's consent I (insert full name)")
    assert not form("Kilmore and Killyleagh parish bulletin Gaudete Sunday")


def test_pictures_are_matched_by_their_file():
    assert _almost_no_text("Dromore https://www.dromorecatholicparish.com/")
    assert _almost_no_text("[illegible] [illegible]")
    assert not _almost_no_text("PARISH of Maghera DECEMBER 2026 THIRD SUNDAY OF ADVENT Gaudete Sunday "
                               "Sunday Cycle B Psalter Week MASS TIMES Saturday Vigil 6pm Sunday 9am 11am")
    assert _incident("dromore").kind == "junk" and _incident("dromore").digest
    assert _incident("edenderry").digest
