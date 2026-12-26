"""A website that asks for proof of a human is asked once (practice websites, 26/12/2026: five times)."""
import asyncio

import pytest

from harvester import human_check, replay

URL = "https://www.parish.example/newsletter"


class _Response:
    def __init__(self, status, body=b"<html><p>Welcome</p></html>"):
        self.status, self._body, self.url = status, body, URL
        self.headers = {"content-type": "text/html"}

    async def body(self):
        return self._body


class _Page:
    def __init__(self, response):
        self.response, self.asked = response, 0

    async def goto(self, url, **kw):
        self.asked += 1
        return self.response


def _twice(page):
    for _ in range(2):
        with pytest.raises(replay.RecipeReplayError) as said:
            asyncio.run(_visit(page))
    return str(said.value)


async def _visit(page):
    await replay._navigate_page(page, URL, 1000)


@pytest.mark.parametrize("status", [200, 202])
def test_a_prove_you_are_human_page_is_asked_for_once(status):
    page = _Page(_Response(status, b"<html><title>Just a moment...</title></html>"))
    assert _twice(page) == human_check.SAYS
    assert page.asked == 1


def test_an_ordinary_page_is_read():
    page = _Page(_Response(200))
    asyncio.run(_visit(page))
    assert page.asked == 1 and not human_check.left_alone(URL)
