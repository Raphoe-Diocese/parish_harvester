"""Websites that ask a visitor to prove that he is human. We are not, and we say so (harvester.config.OUR_NAME): such a website is left alone.

Until 23/12/2026 the harvest asked it up to sixty times in a row, until one of the answers was the page. Now the first such answer is the last
word of that website for the rest of the run. The next run, on another day or another machine, asks it once more.
"""
from __future__ import annotations

import asyncio
import re
from urllib.parse import urlparse

# SiteGround's and Cloudflare's doors. A page with a contact form carries "recaptcha", and Cloudflare's own script stands on many an open page.
_ADDRESS = re.compile(r"/\.well-known/(?:sg)?captcha|/cdn-cgi/challenge-platform/\S*(?:chl_page|/chl_)", re.I)
_PAGE = re.compile(rb"/\.well-known/(?:sg)?captcha|robot challenge screen|<title>\s*just a moment|cf[-_]chl[-_]opt|_incapsula_resource|"
                   rb"verify(?:ing)? (?:that )?you are (?:a )?human|checking your browser before|please wait while your request is being verified", re.I)
SAYS = "the website asks visitors to prove that they are human"

_left: set[str] = set()


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def is_its_address(url: str) -> bool:
    return bool(_ADDRESS.search(url or ""))


def shown(body: bytes) -> bool:
    """Is this answer such a page, and not the page that was asked for?"""
    return body[:5] != b"%PDF-" and bool(_PAGE.search(body[:20_000]))


def leave_alone(url: str) -> None:
    _left.add(_host(url))


def left_alone(url: str) -> bool:
    return _host(url) in _left


def watch(context):
    """The browser's window is closed when a website sends it to such a page."""
    async def close() -> None:
        try:
            await context.close()
        except Exception:  # noqa: BLE001 - it is closed already
            pass

    def asked(request) -> None:
        if is_its_address(request.url) and not left_alone(request.url):
            leave_alone(request.url)
            asyncio.ensure_future(close())

    context.on("request", asked)
    return context
