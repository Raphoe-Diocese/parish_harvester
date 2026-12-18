import pytest

from scripts.gemini_page_reader import parse_reply


def test_reply_json_is_found_inside_a_code_fence_and_missing_lists_are_filled():
    data = parse_reply('```json\n{"page_identity": "Parish of Inver", "services": [{"day": "Sun"}]}\n```')
    assert data["services"] == [{"day": "Sun"}] and data["weekly_events"] == [] and data["unclear"] == []


@pytest.mark.parametrize("text", ["", "no json here", None, "[1, 2]"])
def test_a_reply_without_a_json_object_is_refused(text):
    with pytest.raises(ValueError):
        parse_reply(text)
