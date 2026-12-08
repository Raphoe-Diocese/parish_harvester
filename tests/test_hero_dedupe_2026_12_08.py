import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import inject_page_heroes as ih  # noqa: E402
from ocr.parish_pages import add_shortened_note  # noqa: E402

PAGE = (
    '<head></head><body><header class="header has-hero" style="x"><h1>T</h1><p class="meta">m</p></header>'
    '<div class="mobile-jump" aria-label="s">\n<a class="mobile-jump-btn" href="#panel-ocr">Tap to read the text version</a>\n</div>'
    '<div id="panel-ocr"></div></body>'
)


def test_box_removed_when_hero_button_added():
    out = ih.add_text_button(ih.tidy_existing_hero(PAGE))
    assert "Read the text version" in out
    assert "Tap to read the text version" not in out
    assert out.count("panel-ocr") == 2  # button href + panel id


def test_box_removed_on_page_that_already_has_button():
    once = ih.add_text_button(ih.tidy_existing_hero(PAGE))
    again = ih.add_text_button(once.replace("</body>", '<div class="mobile-jump"><a>Tap</a></div></body>'))
    assert 'class="mobile-jump"' not in again


def test_box_kept_without_hero():
    plain = PAGE.replace(' has-hero', "")
    assert ih.add_text_button(plain) == plain


def test_shortened_note_button():
    out = add_shortened_note('<p class="meta">m</p>', 8, "readings and articles", "k-full.pdf")
    assert "Shortened from 8 pages: readings and articles left out.</p>" in out
    assert 'class="hero-full-link"' in out and "Full newsletter (8 pages)" in out and 'href="k-full.pdf"' in out
    assert "original PDF" not in out


def test_old_note_upgraded():
    old = ('<p class="shortened-note">Shortened from 8 pages: readings and articles left out — '
           'full newsletter: <a href="k-full.pdf" target="_blank" rel="noopener">original PDF</a></p>')
    out = ih.upgrade_shortened_note(old)
    assert "original PDF" not in out and "Full newsletter (8 pages)" in out
