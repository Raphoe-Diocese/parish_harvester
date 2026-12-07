import asyncio

from harvester.replay import _find_stacked_bulletin_image_urls


class FakePage:
    url = "https://ardboeparish.com/"

    async def eval_on_selector_all(self, selector, script):
        return [
            {"index": 0, "src": "/_assets/media/church.jpg", "naturalWidth": 2400, "naturalHeight": 1643},
            {"index": 1, "src": "/_assets/media/notice.png", "naturalWidth": 1350, "naturalHeight": 2400},
            {"index": 2, "src": "/_assets/media/sheet.png", "naturalWidth": 1801, "naturalHeight": 2399},
            {"index": 3, "src": "/_assets/media/wide.png", "naturalWidth": 4001, "naturalHeight": 3429},
        ]


def test_largest_portrait_skips_bigger_landscape_photos():
    urls = asyncio.run(_find_stacked_bulletin_image_urls(
        FakePage(), 1, selector='img[src*="_assets/media"]', min_long_side=1600, min_short_side=1100,
        prefer="largest_portrait"))
    assert urls == ["https://ardboeparish.com/_assets/media/sheet.png"]


def test_plain_largest_unchanged():
    urls = asyncio.run(_find_stacked_bulletin_image_urls(FakePage(), 1, prefer="largest"))
    assert urls == ["https://ardboeparish.com/_assets/media/wide.png"]
