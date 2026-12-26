"""The text of a newsletter says what the paper says (Frank, 25/12/2026: "if the OCR is not right, then nothing's right either").

Every line here stood wrong on parishpress.ie on 20/12/2026, or was put wrong by an earlier version of the text step. All 547 newsletters of that
Sunday were compared with their PDFs, word by word.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pymupdf
import pytest

from ocr import convert_bulletin as cb
from ocr import sparse_page_ocr as spo
from ocr import text_extract as te
from ocr import vision_cache
from ocr.bulletin_layout import _is_url_only_line, structure_ocr_html

clean = cb.clean_ocr_line


# ── Words, numbers and names that had gone ──────────────────────────────

@pytest.mark.parametrize("line", [
    "10:00 St. Stephen’s Day",
    "29 St. Mary’s Villas",
    "Love always, Amy x x",
    "cuori e pensieri",
    "ChildLine 0800 1111 and LifeLine 0808 808 8000",
    "THE PARISH OFFICE The Parish Office will close on Wednesday",
    "No Mass No Mass",
    "Childline 1800 66 66 66, Pieta House 1800 247 247, Samaritans 1850 60 90 90, drugs helpline 1800 459 459",
    "John McGlynn (M.M.), Dymphna Kelly (1st Anniv.) and all age groups",
    "O come let us adore Him, say yes to Him",
    "SuperValu vouchers and iPads for the school",
    "Paula Casey & Karen Carey, T & B Marron",
    "R & J Lyness, P J Rooney and Rose E Ward",
    "DONATIONS: 1 x €20; 1 x €15; 2 x €10",
    "POLISH CONFESSIONS ~ Spowiedź po polsku będzie 20 grudnia (w niedzielę) od 18.00",
    "Paul. Collection for St. V de P in our own church",
    "Iósaef, agus ba é ab ainm don mhaighdean, Muire. A mholfas mé os gach dúil.",
    "Crib Donations In Aid of BUMBLEance",
    "Mass at 7.00 p.m., Sunday at 10.00 a.m.",
    "Session 1: 9.30am – 12.00pm Session 2: 11.30am – 2.00pm",
    "Week 2: 11am",
    "We welcome Agus a bhean Maire Ui Dhomhnaill",
])
def test_the_line_stays_as_it_is_printed(line):
    assert clean(line) == line


@pytest.mark.parametrize("read, right", [
    ("Sunday $3^{\\text{rd}}$ January at $11\\text{ a.m.}$", "Sunday 3rd January at 11 a.m."),
    ("Sat 20<sup>th</sup> Dec", "Sat 20th Dec"),
    ("PrInCe of PeaCe ChurCh, foSSa", "Prince of Peace Church, Fossa"),
    ("7: 00 pm and 10: 30 am", "7:00pm and 10:30am"),
    ("F r. Christy Fitzgerald 021-4889103", "Fr. Christy Fitzgerald 021-4889103"),
    ("he didn·t reject him, a very signi·cant bene·t", "he didn’t reject him, a very significant benefit"),
    ("Parish O·ce: Kathleen O·Hare", "Parish Office: Kathleen O’Hare"),
    ("Masses Monday · Friday 10.00am", "Masses Monday – Friday 10.00am"),
])
def test_the_line_is_put_right(read, right):
    assert clean(read) == right


def test_a_heading_printed_twice_is_said_once_and_a_number_never_halved():
    assert clean("SUNDAY SUNDAY") == "SUNDAY"
    assert clean("Masses 10am 10am 7pm") == "Masses 10am 10am 7pm"


def test_new_lines_in_a_table_box_stay_new_lines():
    html = "\n".join(cb.render_markdown_lines(["| Day | Masses |", "|---|---|", "| Sunday | 9:00 am Mass<br>11:30 pm Vigil Mass |"]))
    assert "9:00am Mass<br>" in html.replace("9:00 am", "9:00am") and "11:30" in html


def test_an_address_with_a_telephone_number_behind_it_is_not_an_address_alone():
    line = "www.killavullenparish.ie Fr. Gerard Condon PP. Tel.: 022-46578;"
    assert not _is_url_only_line(line)
    assert _is_url_only_line("www. killavullenparish. ie") and _is_url_only_line("https://foxfordparish.com/ news/latest")
    page = structure_ocr_html(f"<p>{line}</p><p>Please take this home</p>", single_parish_name="Killavullen")
    assert "022-46578" in page and "Gerard Condon" in page


# ── Lines of the paper ──────────────────────────────────────────────────

def lines_of(tmp_path: Path, words: list[tuple[float, float, str]], size: float = 10, more=None) -> list[str]:
    doc = pymupdf.open()
    page = doc.new_page(width=600, height=800)
    for x, y, text in words:
        page.insert_text((x, y), text, fontsize=size)
    if more:
        more(page)
    doc.save(tmp_path / "paper.pdf")
    doc.close()
    with pymupdf.open(tmp_path / "paper.pdf") as paper:
        return te._page_lines_with_headings(paper[0])


def test_a_day_and_its_hour_on_one_height_are_one_line(tmp_path):
    assert "Sunday 10.00 am" in lines_of(tmp_path, [(50, 100, "Sunday"), (160, 100, "10.00 am"), (50, 114, "Monday"), (160, 114, "9.00 am")])


def test_a_sentence_goes_on_where_the_paper_broke_it_for_want_of_room(tmp_path):
    out = lines_of(tmp_path, [
        (50, 100, "The parish office will close for Christmas on Wednesday at"),
        (50, 112, "noon and will open again on Monday 4th January at nine. We"),
        (50, 124, "thank all who helped."),
        (50, 160, "Sat 26th 7.30pm Joan Nolan, Wilkinstown and all the family"),
        (50, 172, "Sun 27th 11.00am Paddy and Ellen Connors, The Hill, and son"),
        (50, 184, "Mon 28th 9.30am Mary Doyle"),
    ])
    assert "The parish office will close for Christmas on Wednesday at noon and will open again on Monday 4th January at nine. We thank all who helped." in out
    assert [line[:8] for line in out[-3:]] == ["Sat 26th", "Sun 27th", "Mon 28th"]


def test_a_verse_keeps_its_lines(tmp_path):
    out = lines_of(tmp_path, [(50, 100, "Many the thoughts I give to you,"), (50, 112, "As the long hours go by,"), (50, 124, "And still I sing")])
    assert len(out) == 3


def test_a_line_set_letter_by_letter_is_read_by_its_gaps(tmp_path):
    def spaced(page):
        x = 50
        for letter in "Flan McCarthy (2nd Anniversary)":
            if letter == " ":
                x += 5
                continue
            page.insert_text((x, 100), letter + " ", fontsize=10)
            x += pymupdf.get_text_length(letter, fontsize=10) + 2.2
    assert lines_of(tmp_path, [], more=spaced) == ["Flan McCarthy (2nd Anniversary)"]


def test_the_dictionary_helps_where_every_gap_is_the_same():
    assert te._words_in("CONTRIBUTIONTOTHECOLLECTION") == ["CONTRIBUTION", "TO", "THE", "COLLECTION"]
    assert te._words_in("PRIESTS€810") == ["PRIESTS", "€810"]


def test_a_scanners_single_words_are_lines_again(tmp_path):
    words, y = [], 100
    for line in ("When the prophets of Israel spoke of history,", "they imagined it as another thunderous event", "like Exodus or Mount Sinai."):
        x = 50.0
        for n, word in enumerate(line.split()):
            words.append((x, y, word))
            x += pymupdf.get_text_length(word, fontsize=10) + 6 + 3 * (n % 3)
        y += 12
    assert lines_of(tmp_path, words) == ["When the prophets of Israel spoke of history, they imagined it as another thunderous event like Exodus or Mount Sinai."]


def test_a_week_table_is_read_down_its_columns(tmp_path):
    """Read across, Monday had the Mass of Tuesday, for Monday has none (Ovens & Farran)."""
    days, first, hours = "Sun Sun Mon Tue Wed Thu Fri".split(), ["Farran", "Ovens", "", "Farran", "Ovens", "Farran", "Ovens"], ["9:30am", "11am", "", "9:30am", "9:30am", "9:30am", "9:30am"]
    words = [(50 + 60 * n - pymupdf.get_text_length(text, fontsize=10) / 2, 100 + 12 * row, text) for row, texts in enumerate((days, first, hours)) for n, text in enumerate(texts) if text]
    out = lines_of(tmp_path, words + [(50, 160, "Vigil Mass 6pm Saturdays")])
    assert out[:3] == ["Sun: Farran 9:30am", "Sun: Ovens 11am", "Tue: Farran 9:30am"] and not any(line.startswith("Mon") for line in out)
    assert "Vigil Mass 6pm Saturdays" in out


def test_times_and_the_names_beside_them_are_one_list(tmp_path):
    times, names = ["Sat 6pm", "Sun 10am", "Sun 12 Noon", "Mon 10am"], ["Maureen Clarke (1A)", "Gareth Willis (BR)", "Pete Brady (MM)", "Bridie Beirne"]
    out = lines_of(tmp_path, [], more=lambda page: [
        page.insert_textbox((50, 90, 120, 200), "\n".join(times), fontsize=10), page.insert_textbox((122, 90, 300, 200), "\n".join(names), fontsize=10)])
    assert out == [f"{a} {b}" for a, b in zip(times, names)]


def test_a_raised_th_as_big_as_its_day_goes_back_to_it(tmp_path):
    def paper(page):
        page.insert_text((50, 100), "Card winners on Thursday 17", fontsize=13)
        page.insert_text((50 + pymupdf.get_text_length("Card winners on Thursday 17", fontsize=13), 95), "th", fontsize=13)
        page.insert_text((50, 130), "December and all the rest of the notices of this week", fontsize=13)
    out = lines_of(tmp_path, [], more=paper)
    assert any("Thursday 17th" in line for line in out) and "th" not in out


# ── Pictures ────────────────────────────────────────────────────────────

TYPED = ["The parish office will close on Wednesday and will open again on Monday the fourth of January at nine in the morning."] * 4
BANNER = ["Parish of Example", "https://example.com/bulletin.pdf"]


def test_every_picture_page_is_read_and_no_typed_page_is_sent_for_nothing():
    """Dublin had 24 picture pages and only ten were read; three quotations on a typed page passed for a garbled one."""
    quotes = [*TYPED, "“Rejoice” said the angel. “Do not be afraid” he said. “Let it be done to me” said Mary."]
    assert spo.ocr_lines_look_smashed(quotes)
    assert spo.choose_vision_page_indexes([quotes, *[BANNER] * 24, quotes]) == list(range(1, 25))


def test_a_photo_that_nobody_read_says_so_and_shows_no_guess():
    guess = ["RATHOWEN 1AM Boherquill Spm Sat2oth No intention Wesinesday"] * 8
    out = spo.leave_unread_pictures_blank([TYPED, guess, ["read by Gemini " * 20], BANNER], [TYPED, BANNER, BANNER, BANNER], {2})
    assert out == [TYPED, [*BANNER, spo.UNREAD_NOTE], ["read by Gemini " * 20], BANNER]
    assert not spo.page_ocr_needs_image_repair(out[1], BANNER), "Tesseract must not write over it when the pages are built"


def test_half_a_page_is_known_for_half_a_page(tmp_path, monkeypatch):
    """Clonmel's newsletter stood on the site without its Christmas Masses: Groq had stopped after 950 tokens."""
    from PIL import Image

    page = Image.new("RGB", (4, 4), "white")
    half = {"reader": "Groq qwen", "lines": ["word " * 100] * 6, "saved": "2099-01-01"}
    assert vision_cache.is_weak(half) and not vision_cache.is_weak({**half, "reader": "Gemini"})
    (tmp_path / "ocr_vision_cache.json").write_text(json.dumps({vision_cache.image_key(page): half}))  # conftest.py keeps it there
    for key in ("GEMINI_API_KEY", "GROQ_API_KEY", "GITHUB_TOKEN", "OPENAI_API_KEY", "OCR_SPACE_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    pages, _ = cb.ocr_selected_images_with_fallbacks([page])
    assert pages[0][-1] == spo.CUT_NOTE


def test_an_answer_cut_off_is_no_answer(monkeypatch):
    from PIL import Image

    answer = SimpleNamespace(choices=[SimpleNamespace(finish_reason="length", message=SimpleNamespace(content="Half a page"))])
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_: answer)))
    monkeypatch.setenv("GROQ_API_KEY", "x")
    with patch("openai.OpenAI", return_value=client), pytest.raises(cb.PageCutOff):
        cb.ocr_images_with_groq([Image.new("RGB", (8, 8), "white")])


def test_a_photo_below_a_typed_heading_is_read_and_its_words_stay(tmp_path):
    """St Pappin's: "Parish Newsletter New Roof on Holy Spirit Church" is typed, the newsletter below it a photo."""
    from PIL import Image

    Image.new("RGB", (300, 300), "grey").save(tmp_path / "photo.png")
    doc = pymupdf.open()
    page = doc.new_page(width=600, height=800)
    typed = "St Pappin's Parish Newsletter. New Roof on Holy Spirit Church. Every one of our parishioners is thanked for the great help given in this long year, and for " \
            "the many kind words sent to us from near and far away."
    page.insert_textbox((40, 40, 560, 120), typed, fontsize=11)
    page.insert_image((40, 130, 560, 780), filename=str(tmp_path / "photo.png"))
    doc.save(tmp_path / "p.pdf")
    doc.close()
    pages = te.extract_all_page_lines(tmp_path / "p.pdf")
    assert not te.page_is_sparse(pages[0]) and te.pictures_below_a_heading(tmp_path / "p.pdf", pages) == [0]
    from ocr.parish_pages import ocr_html_from_embedded_pdf

    assert ocr_html_from_embedded_pdf(tmp_path / "p.pdf") is None, "the typed words alone are not the newsletter"
    whole = pages[0] + ["Christmas Eve 6pm and 8pm, Christmas Day 9am, 10am and 11.30am. " * 12]
    assert te.prefer_embedded_page_text(tmp_path / "p.pdf", [whole]) == [whole]
    kept = spo.prefer_embedded_pages_in_ocr_html(cb.build_html_content([whole]), tmp_path / "p.pdf")
    assert "Christmas Eve 6pm" in kept


# ── The parish's own words ──────────────────────────────────────────────

def test_the_parishs_own_bulletin_stays_a_bulletin():
    from scripts.reword_pages import reword

    page = '<p>Read this bulletin</p><div class="ocr-body" id="ocr-text"><p>Please take this bulletin home</p></div>'
    assert "Please take this bulletin home" in reword(page, False, True)


@pytest.mark.parametrize("line", [
    "11.00am Marie McClorey| Deceased members of the McGreevy & Flanagan Families | Liam McMahon | Deceased",
    "10.00am †Gormley †Mulgrew †McAviney, Ballybay",
    "9.00am Mary ~McGlynn and Seán Bruen|Clynch",
    "7.30pm Bríd Uí Ghallchóir| Packie McElhinney• Dympna Quigg=",
])
def test_a_name_with_a_sign_against_it_stays(line):
    """Newry, 20/12/2026: "Marie McClorey|" had become "Marie". A name of the dead is never dropped."""
    names = re.findall(r"[^\W\d_]{4,}", line)
    said = cb.clean_ocr_line(line)
    assert all(name in said for name in names), said


def test_a_websites_menu_is_no_part_of_the_newsletter():
    """Achonry-Mullinabreena. What a parish itself writes stays, also when it says "Contact Us" or "News"."""
    menu = ["Home", "News", "Diary", "Church", "Gallery", "Community", "Message Board", "Our Mission", "Contact Us"]
    foot = ["Home | News | Diary | Gallery | Message board | Contact us", "© Copyright 2009 Achonry Mullinabreena. All rights reserved. Admin | Terms and Conditions | Privacy Policy | Design by: X"]
    paper = ["Sundays of December 10am: Nonie Marren", "Thank you. Happy Christmas everyone."]
    assert te.without_the_sites_menu([paper[0], *menu, paper[1], *foot]) == paper
    own = ["Contact Us", "Tel: 042 9740027", "News", "Home", "Mary Kelly, late of Home Farm", "Church | Hall | John Home | Mary Gallery", "Texts © Liturgy Commission. All rights reserved."]
    assert te.without_the_sites_menu(own) == own
