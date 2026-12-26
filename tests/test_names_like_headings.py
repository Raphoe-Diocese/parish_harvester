"""A first name that starts like a heading word (Declan) still stays with its own surname."""
from ocr.text_extract import _begins_a_name


def test_declan_is_a_name_not_deceased():
    assert _begins_a_name("Helen Harte", "Declan")


def test_heading_words_are_not_names():
    for word in ("Deceased", "Anniversaries", "Recently", "Intentions", "Remembrance"):
        assert not _begins_a_name("Helen Harte", word)
