"""GAMEPLAN 15: one dictionary rule instead of one-bulletin regex patches."""

import pytest

pytest.importorskip("wordfreq")

from ocr.convert_bulletin import join_split_words


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("w ho w as", "who was"),
        ("you r", "your"),
        ("w ill", "will"),
        ("De ce mbe r", "December"),
        ("Cath leen", "Cathleen"),
        ("Churc h is", "Church is"),
        ("o f the", "of the"),
        ("tickets f or t he raffle", "tickets for the raffle"),
        ("of t he Church", "of the Church"),
        ("December and re opens", "December and reopens"),
        # Left alone: real words, abbreviations, apostrophes, capitals, fadas.
        ("Castle St at 7pm", "Castle St at 7pm"),
        ("Mary’ s on", "Mary’ s on"),
        ("Kilcar C ommunity", "Kilcar Community"),
        ("PA R O CHIA L", "PA R O CHIA L"),
        ("Aifr eann na", "Aifr eann na"),
        ("I am at the door", "I am at the door"),
    ],
)
def test_join_split_words(raw: str, expected: str) -> None:
    assert join_split_words(raw) == expected
