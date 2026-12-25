"""Pictures: read whole, and read wherever they stand (25/12/2026).

The text page of Ballyfermot had a verse of a carol and not one of the Christmas Masses that stood beside it in a picture. Tullamore's, Kilkenny
city's and Whitehall's were pictures on typed pages, which nobody had read. Bekan's saved words ended at its second church.
"""
from __future__ import annotations

import io
import json

import pymupdf
import pytest
from PIL import Image

from ocr import convert_bulletin as cb
from ocr import picture_words as pw
from ocr import second_look
from ocr import sparse_page_ocr as spo
from ocr import vision_cache

PAGE = Image.new("RGB", (6, 6), "white")
WHOLE = ["Christmas Masses in Bekan", "Brickens Christmas Eve seven o'clock", "Logboy Christmas morning at ten", "Bekan Christmas morning half eleven",
         "Collection thanks everybody", "Parish office closed until January", "Bookings through Catherine please", "Weekend readers wanted urgently"]
WORDS = second_look.sure_words("\n".join(WHOLE))
HALF = WHOLE[:3]


# ── Was the whole page read? ────────────────────────────────────────────

def test_a_paragraph_that_is_not_there_is_noticed():
    assert second_look.most_missing(WORDS, WHOLE) == 0
    assert second_look.most_missing(WORDS, HALF) >= second_look.MISSING_IN_A_ROW
    assert second_look.most_missing(["rowen", "among", *WORDS[:10], "seven"], WHOLE) <= 2, "a misread word here and there is the plain reader's own"
    leaflet = "liturgical texts archbishop dublin excerpts translation roman commission english liturgy corporation rights reserved permission".split()
    assert second_look.most_missing(leaflet, WHOLE) < second_look.MISSING_IN_A_ROW, "the small print of a Mass leaflet may be left out"


def _readers(monkeypatch, **answers):
    """Only these readers have a key; each gives its answer and is counted."""
    asked: list[str] = []
    for key in ("GEMINI_API_KEY", "GROQ_API_KEY", "GITHUB_TOKEN", "OPENAI_API_KEY", "OCR_SPACE_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    names = {"gemini": ("GEMINI_API_KEY", "ocr_images_with_gemini"), "other": ("GEMINI_API_KEY", "ocr_images_with_geminis_other_model"),
             "groq": ("GROQ_API_KEY", "ocr_images_with_groq"), "openai": ("OPENAI_API_KEY", "ocr_images_with_openai")}
    for name, lines in answers.items():
        key, function = names[name]
        monkeypatch.setenv(key, "x")

        def read(images, name=name, lines=lines):
            asked.append(name)
            if lines is None:
                raise RuntimeError("busy")
            return [list(lines)], name

        monkeypatch.setattr(cb, function, read)
    if "gemini" in answers and "other" not in answers:
        monkeypatch.setattr(cb, "ocr_images_with_geminis_other_model", lambda images: (_ for _ in ()).throw(RuntimeError("no other model")))
    monkeypatch.setattr(cb, "_pace", lambda name: None)
    monkeypatch.setattr(cb, "provider_switched_off", lambda name: False)
    monkeypatch.setattr(second_look, "plain_text", lambda image: "\n".join(WHOLE))
    return asked


def test_another_reader_is_asked_when_words_were_left_out(monkeypatch, tmp_path):
    asked = _readers(monkeypatch, gemini=HALF, other=HALF[:2], groq=WHOLE)
    pages, _ = cb.ocr_selected_images_with_fallbacks([PAGE])
    assert pages == [WHOLE] and asked == ["gemini", "other", "groq"]
    asked.clear()
    assert cb.ocr_selected_images_with_fallbacks([PAGE])[0] == [WHOLE] and not asked, "the whole one is kept"


def test_the_fullest_reading_stands_and_says_that_a_part_is_missing(monkeypatch):
    asked = _readers(monkeypatch, gemini=HALF[:1], groq=HALF, openai=WHOLE)
    pages, _ = cb.ocr_selected_images_with_fallbacks([PAGE])
    assert pages == [[*HALF, spo.CUT_NOTE]] and asked == ["gemini", "groq"], "the paid reader is not asked for a second look"
    asked.clear()
    assert cb.ocr_selected_images_with_fallbacks([PAGE])[0] == [[*HALF, spo.CUT_NOTE]] and not asked, "nobody is asked twice"


def test_a_saved_reading_is_looked_over_once(monkeypatch, tmp_path):
    store = tmp_path / "ocr_vision_cache.json"  # conftest.py keeps it there
    store.write_text(json.dumps({vision_cache.image_key(PAGE): {"lines": HALF, "reader": "Gemini fallback (lite)", "saved": "2099-01-01"}}))
    asked = _readers(monkeypatch, gemini=WHOLE)
    assert cb.ocr_selected_images_with_fallbacks([PAGE])[0] == [WHOLE] and asked == ["gemini"]
    store.write_text(json.dumps({vision_cache.image_key(PAGE): {"lines": WHOLE, "reader": "Gemini fallback (lite)", "saved": "2099-01-01"}}))
    assert cb.ocr_selected_images_with_fallbacks([PAGE])[0] == [WHOLE] and asked == ["gemini"]
    assert json.loads(store.read_text())[vision_cache.image_key(PAGE)]["missing"] == 0
    monkeypatch.setattr(second_look, "plain_text", lambda image: pytest.fail("looked over twice"))
    assert cb.ocr_selected_images_with_fallbacks([PAGE])[0] == [WHOLE]


def test_an_empty_answer_counts_only_for_a_photo_without_words(monkeypatch):
    _readers(monkeypatch, gemini=[])
    assert cb.ocr_selected_images_with_fallbacks([PAGE]) == (None, None)
    monkeypatch.setattr(second_look, "plain_text", lambda image: "~~ oe | ae")
    assert cb.ocr_selected_images_with_fallbacks([PAGE])[0] == [[]] and cb.LAST_WORDS_SEEN == [0]


def test_gemini_says_when_it_stopped_early(monkeypatch):
    class Answer(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    body = {"candidates": [{"content": {"parts": [{"text": "Mass 10am"}]}, "finishReason": "MAX_TOKENS"}]}
    monkeypatch.setattr("urllib.request.urlopen", lambda *_, **__: Answer(json.dumps(body).encode()))
    answer = cb._GeminiRestModel("lite", "x").generate_content(["read"])
    assert (answer.text, answer.broke_off) == ("Mass 10am", "MAX_TOKENS")


# ── Pictures on typed pages ─────────────────────────────────────────────

TYPED = ["Sunday 20 December 2026 – Fourth Sunday of Advent", "Christmas Day – 9.30 am Farnivane/11.30 am Newcestown", "Parish Finances",
         "The proceeds from both churches for the month of November amounted to five thousand euro. Thank you for your generosity.",
         "Additional Ministers of the Eucharist are welcome for St Martin's church. Both men and women are welcome."]
POSTER = ["# Christmas in Tullamore", "Vigil Masses: Christmas Eve", "5pm, 7pm & 9pm | Durrow - Midnight", "Christmas Day 8.30am, 10am, 11.30am & 1pm",
          "Penitential Service: 12noon; Confessions: 2pm-4pm"]


def _pages(read, box=(0.1, 0.5, 0.9, 0.9)):
    return pw.add([TYPED], [pw.Picture(0, box)], [read])[0]


def test_a_poster_stands_below_the_typed_words_under_its_own_line():
    page = _pages(POSTER)
    assert page[: len(TYPED)] == TYPED and page[len(TYPED)] == f"## {pw.HEAD}"
    assert page[len(TYPED) + 1 :] == ["### Christmas in Tullamore", *POSTER[1:]]


def test_a_poster_that_nobody_read_is_mentioned():
    assert _pages(None) == [*TYPED, "", pw.NOT_READ]


def test_typed_words_on_a_picture_are_not_given_twice():
    assert _pages(TYPED) == TYPED
    side = ["## Mass Times", "Sunday Mass 9.30 am Farnivane", "11.30 am Newcestown", "Weekdays: Tuesday 10 am Newcestown", "Wednesday evening ten Newcestown",
            "Anniversary Masses can be booked with the office"]
    page = _pages(["## Newsletter", *TYPED, *side])
    assert page == [*TYPED, f"## {pw.HEAD}", "### Mass Times", *side[1:]], "a new part stays whole, with the times that also stand elsewhere"


def test_the_same_poster_twice_on_a_page_is_given_once():
    boxes = [pw.Picture(0, (0, 0, 0.5, 0.5)), pw.Picture(0, (0.5, 0, 1, 0.5))]
    assert pw.add([TYPED], boxes, [POSTER, POSTER])[0] == _pages(POSTER)


def _paper(path, *boxes, typed=TYPED):
    doc = pymupdf.open()
    page = doc.new_page()
    for k, line in enumerate(typed):
        page.insert_text((40, 40 + 14 * k), line, fontsize=9)
    for k, box in enumerate(boxes):
        dots = io.BytesIO()
        Image.effect_noise((60 + k, 60), 40).convert("RGB").save(dots, "PNG")
        page.insert_image(pymupdf.Rect(*box), stream=dots.getvalue(), keep_proportion=False)
    doc.save(path)
    return path


def test_which_pictures_are_read(tmp_path, monkeypatch):
    """A poster is; so is one saved in strips, once. A logo, a photo and a picture whose words are typed on the page too are not."""
    strips = [(40, 300 + 40 * k, 400, 340 + 40 * k) for k in range(3)]
    paper = _paper(tmp_path / "a.pdf", (420, 300, 580, 460), (40, 560, 300, 700), (320, 560, 580, 700), (500, 20, 540, 60), *strips)
    seen = {}

    def look(images):
        seen["count"] = len(images)
        return ["\n".join(POSTER), "~~ oe", "\n".join(POSTER), "\n".join(TYPED)]

    monkeypatch.setattr(second_look, "go_over", look)
    found = pw.find(paper, [TYPED])
    assert seen["count"] == 4 and [round(picture.box[1], 1) for picture in found] == [0.4, 0.7]
    assert pw.find(paper, [TYPED], leave_out={0}) == []
    drawn = pw.draw(paper, found)
    assert drawn[0].width == round(drawn[0].height * 3) == 1500


def test_the_parish_page_and_the_book_keep_the_words_of_a_poster(tmp_path):
    """Both are made from the PDF's typed words again after the pictures were read."""
    paper = _paper(tmp_path / "a.pdf", (40, 300, 580, 700))
    for page in (_pages(POSTER), _pages(None)):
        book = cb.build_html_content([["Another parish"] * 20, page])
        kept = spo.prefer_embedded_pages_in_ocr_html(cb.build_html_content([page]), paper)
        own = pw.carry_over(cb.build_html_content([TYPED]), spo.join_ocr_html_pages(spo.split_ocr_html_pages(book)[1:]))
        from ocr.parish_splitter import split_ocr_html_by_page_ranges

        mine = split_ocr_html_by_page_ranges(book, {"a": (1, 1), "b": (2, 2)})["b"].html  # as the pages of a parish are made
        cut = pw.carry_over(cb.build_html_content([TYPED]), mine, 2)
        for html in (kept, own, cut):
            assert html.count(pw.HEAD if pw.HEAD in book else pw.NOT_READ) == 1 and html.count("Farnivane") == 1
            assert ("Penitential Service: 12noon" in html) == (pw.HEAD in book)
    assert pw.carry_over("<p>typed</p>", "") == "<p>typed</p>"


# ── A picture page that nobody read ─────────────────────────────────────

def test_a_page_says_what_was_not_read_and_a_blank_one_says_nothing(tmp_path):
    verse = ["Be near me, Lord Jesus, I ask thee to stay close by me forever, and love me I pray"]
    doc = pymupdf.open()
    for _ in range(3):
        doc.new_page()
    doc.save(tmp_path / "empty.pdf")
    assert spo.pages_to_see(tmp_path / "empty.pdf", [[], [], []]) == set()
    paper = _paper(tmp_path / "a.pdf", (40, 300, 580, 700), typed=verse)
    assert spo.pages_to_see(paper, [verse]) == {0}
    out = spo.leave_unread_pictures_blank([verse, [], [], []], [verse, [], [], []], {3}, {0, 1, 3})
    assert out == [[*verse, "", spo.PART_NOTE], [spo.UNREAD_NOTE], [], []]
