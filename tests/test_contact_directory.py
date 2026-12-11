"""Parish contacts directory (scripts/contact_directory.py, Frank 11/12/2026)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import contact_directory as cd  # noqa: E402


def _page(sections: dict[str, list[str]]) -> str:
    body = []
    for name, lines in sections.items():
        body.append(f'<header class="ocr-parish-masthead" data-parish-name="{name}"><h2 class="ocr-parish-name">{name}</h2></header>')
        for ln in lines:
            if ln.startswith("#"):
                body.append(f'<h4 class="b-sub">{ln[1:]}</h4>')
            else:
                body.append(f"<p>{ln}</p>")
    return '<div class="ocr-body" id="ocr-text">' + "\n".join(body) + "</div>"


def test_phone_keys():
    assert cd.phone_key("074-9548902") == "+353749548902"        # Donegal landline starts 07
    assert cd.phone_key("087 416 4426") == "+353874164426"
    assert cd.phone_key("028 9080 8030") == "+442890808030"
    assert cd.phone_key("048 9080 8030") == "+442890808030"       # NI dialled from the Republic
    assert cd.phone_key("07519 297330") == "+447519297330"
    assert cd.phone_key("+353 (0)74 9731013") == "+353749731013"
    assert cd.phone_key("116 123") == "116123"
    assert cd.phone_key("1800 303 416") == "1800303416"
    assert cd.phone_key("9123770") is None                         # local, no area code


def test_labels_from_heading_name_and_line_above():
    lines = [("Parish Office", "Parish Office"), ("Parish Office", "074-9548902"),
             ("Email", "Email"), ("Email", "pp.annagry@gmail.com"),
             ("", "St Vincent de Paul: If you need assistance from the S.V.P."),
             ("", "contact: 0874153727 ."),
             ("", "For more information please contact Mary on 087 123 4567."),
             ("", "Registered charity CHY7373 087 765 4321")]
    got = {f.key: f.label for f in cd.contacts_in_lines(lines)}
    assert got["+353749548902"] == "Parish Office"
    assert got["pp.annagry@gmail.com"] == "Parish Office"
    assert got["+353874153727"] == "St Vincent de Paul"
    assert got["+353871234567"] == "Mary"
    assert cd.category_for("St Vincent de Paul", "") == "svp"
    assert cd.category_for("Killybegs Men's Shed", "") == "sheds"
    assert cd.category_for("", "Bingo every Friday in the hall") == "bingo"


def test_each_contact_listed_once_and_shared_ones_go_diocese_wide():
    data = cd.load_data(Path("/nonexistent"))
    safeguarding = "Designated Liaison Person: Jane Doe 086 111 2222"
    week = _page({
        "Annagry": ["#Parish Office", "074 111 1111", safeguarding, "Annagry Men's Shed 087 555 0001"],
        "Ardara": ["#Parish Office", "074 222 2222", safeguarding],
        "Glenties": ["#Parish Office", "074 333 3333", safeguarding],
    })
    cd.ingest_page(data, "raphoe", "2026-12-06", week)
    # an older week where Ardara's page was filed under the wrong header
    cd.ingest_page(data, "raphoe", "2026-11-01", _page({"Glenties": ["#Parish Office", "074 222 2222"]}))
    model = cd.build_model(data)
    d = model["dioceses"]["raphoe"]
    wide = {r["key"] for r in d["wide"]}
    assert wide == {"+353861112222"}
    owners = {}
    for p in d["parishes"]:
        for r in p["contacts"]:
            assert r["key"] not in owners, "listed twice"
            owners[r["key"]] = p["name"]
    assert owners["+353742222222"] == "Ardara"            # most recent week wins on a tie, not the misfile
    assert owners["+353875550001"] == "Annagry"
    assert "+353861112222" not in owners


def test_pages_render_links_in_new_tabs(tmp_path):
    data = cd.load_data(Path("/nonexistent"))
    cd.ingest_page(data, "raphoe", "2026-12-06", _page({
        "Annagry": ["#Parish Office", "074 111 1111", "Visit www.annagryparish.ie for news",
                    "Food bank: foodbank@annagry.ie"]}))
    model = cd.build_model(data)
    n = cd.write_site(tmp_path, model, "2026-12-11")
    assert n == 27
    page = (tmp_path / "directory" / "raphoe" / "index.html").read_text(encoding="utf-8")
    assert 'href="tel:+353741111111"' in page
    assert 'href="https://www.annagryparish.ie" target="_blank" rel="noopener"' in page
    assert "Food banks &amp; meals" in page
    assert "11/12/2026" in page                          # UK dates
    index = (tmp_path / "directory" / "index.html").read_text(encoding="utf-8")
    assert 'href="/directory/raphoe/"' in index
