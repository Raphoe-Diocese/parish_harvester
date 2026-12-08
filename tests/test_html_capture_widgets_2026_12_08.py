from harvester import html_capture as hc


def test_share_widget_selectors_cover_heateor_and_jetpack():
    sels = " ".join(hc._IN_CONTENT_WIDGET_SELECTORS)
    assert "heateor_sss" in sels and "sharedaddy" in sels
    # the article body selector itself must never be hidden
    assert ".entry-content" not in hc._IN_CONTENT_WIDGET_SELECTORS
