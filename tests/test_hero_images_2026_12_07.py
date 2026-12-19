"""Hero photos on diocese and parish pages (Frank, 07/12/2026)."""
from __future__ import annotations

import json
import os
from pathlib import Path

from harvester.hero_images import diocese_hero, parish_hero
from ocr.generate_bulletin_pages import render_bulletin_viewer_shell

REPO = Path(__file__).resolve().parents[1]


def _shell(**hero) -> str:
    return render_bulletin_viewer_shell(
        page_title="T", diocese_label="RAPHOE", display_name="Raphoe Diocese", headline="Ardara Parish Bulletin",
        meta_line="m", back_href="#", back_label="back", pdf_href="a.pdf", pdf_download_href="a.pdf",
        pdf_standalone_href="a-pdf.html", ocr_standalone_href="a-ocr.html", ocr_fragment="<p>x</p>",
        parish_section_heading="Other", parish_links_html="", **hero,
    )


def test_every_published_diocese_and_parish_folder_has_a_cathedral():
    names = os.listdir(REPO / "docs" / "dioceses") + os.listdir(REPO / "docs" / "parishes")
    missing = [n for n in names if (REPO / "docs" / "dioceses" / n).is_dir() or (REPO / "docs" / "parishes" / n).is_dir()
               if diocese_hero(n) is None]
    assert missing == []


def test_no_photo_keeps_the_plain_header():
    page = _shell()
    assert '<header class="header">' in page
    head = page[page.index("<header"):page.index("</header>")]
    assert "hero-credit" not in head


def test_photo_shows_with_text_and_credit():
    page = _shell(hero_image="https://upload.wikimedia.org/x.jpg", hero_text="This week's newsletter",
                  hero_credit="Photo: A / Wikimedia Commons / CC BY-SA 4.0", hero_place="St Eunan's")
    head = page[page.index('<header class="header'):page.index("</header>")]
    assert 'class="header has-hero"' in head
    assert "background-image:url(" in head
    assert "This week&#x27;s newsletter" in head
    credit = "St Eunan&#x27;s — Photo: A / Wikimedia Commons / CC BY-SA 4.0"
    assert credit not in head, "credit is not on the photo"
    assert credit in page.split("</main>")[-1] or credit in page[page.index("</header>"):], "credit at the foot"


def test_photo_without_credit_or_odd_url_is_never_shown():
    assert '<header class="header">' in _shell(hero_image="https://x/y.jpg", hero_credit="")
    assert '<header class="header">' in _shell(hero_image="javascript:alert(1)", hero_credit="c")


def test_parish_photo_overrides_cathedral_only_with_credit(tmp_path):
    f = tmp_path / "h.json"
    f.write_text(json.dumps({"parishes": {
        "ardara": {"image": "https://upload.wikimedia.org/a.jpg", "credit": "Photo: B / CC BY 4.0", "place": "Ardara church"},
        "nocredit": {"image": "https://upload.wikimedia.org/b.jpg"},
    }}))
    assert parish_hero("ardara", "raphoe", path=f).place == "Ardara church"
    assert parish_hero("nocredit", "raphoe", path=f).place.startswith("Cathedral of St. Eunan")
    assert parish_hero("other", "raphoe_diocese", path=f).place.startswith("Cathedral of St. Eunan")


def test_deploy_step_adds_photo_once(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("inj", REPO / "scripts" / "inject_page_heroes.py")
    inj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inj)
    page = _shell().replace("Ardara Parish Bulletin", "Ardara Parish Bulletin")
    (tmp_path / "parishes" / "raphoe").mkdir(parents=True)
    (tmp_path / "parishes" / "raphoe" / "ardara.html").write_text(page)
    (tmp_path / "parishes" / "raphoe" / "ardara-ocr.html").write_text(page)
    assert inj.run(tmp_path) == (0, 1)
    assert inj.run(tmp_path) == (0, 0)
    done = (tmp_path / "parishes" / "raphoe" / "ardara.html").read_text()
    assert done.count("has-hero") >= 1 and done.count('id="pp-hero-css"') == 1
    assert "Where to find Ardara&#x27;s newsletter, Mass times and notices." in done
    assert "has-hero" not in (tmp_path / "parishes" / "raphoe" / "ardara-ocr.html").read_text().split("</style>")[-1]
