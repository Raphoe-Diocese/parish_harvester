from scripts import photo_credits as pc


def test_credit_line_moves_to_footer_link():
    page = ('<header class="header has-hero"></header><p class="hero-credit">Photo: X / CC BY</p>'
            '<footer><div class="footer-inner"><span>©</span><div style="display:flex"><a href="g">GitHub</a></div></div></footer></body>')
    out = pc.tidy_page(page)
    assert "hero-credit" not in out and out.count('href="/credits/"') == 1
    assert pc.tidy_page(out) == out


def test_credits_page_lists_every_cathedral():
    page = pc.credits_page()
    assert page.count("<li>") >= 26 and "commons.wikimedia.org/wiki/File:" in page


def test_commons_page_from_thumb_url():
    url = "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e8/A_b.jpg/1280px-A_b.jpg"
    assert pc.commons_page(url) == "https://commons.wikimedia.org/wiki/File:A_b.jpg"
