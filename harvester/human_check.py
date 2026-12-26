"""Websites that ask a visitor to prove that he is human. We are not, and we say so (harvester.config.OUR_NAME): such a website is left alone.

Until 23/12/2026 the harvest asked it up to sixty times in a row, until one of the answers was the page. Now the first such answer is the last
word of that website for the rest of the run. The next run, on another day or another machine, asks it once more.
"""
from __future__ import annotations

import asyncio
import re
from contextvars import ContextVar
from urllib.parse import urlparse

# SiteGround's and Cloudflare's doors. The script of a contact form ("recaptcha", "chl_api") and Cloudflare's own on every page ("jsd") are none.
_ADDRESS = re.compile(r"/\.well-known/(?:sg)?captcha|/cdn-cgi/challenge-platform/\S*chl_page", re.I)
_PAGE = re.compile(rb"/\.well-known/(?:sg)?captcha|robot challenge screen|<title>\s*just a moment|cf[-_]chl[-_]opt|incapsula incident", re.I)
_WORDS = re.compile(rb"verify(?:ing)? (?:that )?you(?:'re| are) (?:a )?human|are you (?:a robot|human)|not a robot|checking your browser|captcha|"
                    rb"your request is being verified|unusual traffic", re.I)  # on a page that says hardly anything else
SAYS = "the website asks visitors to prove that they are human"

_left: set[str] = set()
# "403 Forbidden" and the like: not asked again for that parish. Another parish's page on the same website may well be open.
_NO = frozenset({401, 403, 429})
_refusals: dict[str, set[str]] = {}
_parish: ContextVar[str] = ContextVar("parish", default="")
_met: ContextVar[list[str] | None] = ContextVar("met", default=None)


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def is_its_address(url: str) -> bool:
    return bool(_ADDRESS.search(url or ""))


def shown(body: bytes) -> bool:
    """Is this answer such a page, and not the page that was asked for?"""
    start = body[:20_000]
    if not re.search(rb"(?i)<(?:!doctype html|html|head|body|title|meta|h\d|div|p|script)\b", start):
        return False  # a newsletter; or a file store's "<Error><Code>AccessDenied</Code>": no such file
    if _PAGE.search(start):
        return True
    said = re.sub(rb"\s+", b" ", re.sub(rb"<[^>]*>", b" ", re.sub(rb"(?is)<(script|style|noscript)\b.*?</\1>", b" ", start)))
    return len(body) < 20_000 and len(said) < 600 and not re.search(rb"(?i)\.pdf|newsletter|bulletin", start) and bool(_WORDS.search(said))


def answered(url: str, status: int) -> None:
    """A page was asked for: was the answer "no"?"""
    if status in _NO and _parish.get():
        _refusals.setdefault(_parish.get(), set()).add(_host(url))


def said_no_to(parish: str) -> set[str]:
    """The websites (without "www.") that refused this parish in this run."""
    return set(_refusals.get(parish, ()))


def refused(url: str) -> bool:
    return _host(url) in _refusals.get(_parish.get(), ())


def listen(parish: str = "") -> list[str]:
    """For one parish: the list returned fills with the addresses where it was not let in, or would not go again."""
    _parish.set(parish)
    _refusals.pop(parish, None)
    met: list[str] = []
    _met.set(met)
    return met


def _note(url: str, met: list[str] | None) -> None:
    if met is not None:
        met.append(url)


def leave_alone(url: str) -> None:
    _left.add(_host(url))
    _note(url, _met.get())


def left_alone(url: str) -> bool:
    if _host(url) not in _left:
        return refused(url)
    _note(url, _met.get())
    return True


def refuse(url: str) -> str:
    """For the browser's direct downloads, which watch() does not see: the address, or an error when its website is left alone."""
    if left_alone(url):
        raise PermissionError(SAYS)
    return url


def _opens_a_page(request) -> bool:
    """Not a picture, a script or a frame that a page of another website shows."""
    try:
        return request.is_navigation_request() and request.frame.parent_frame is None
    except Exception:  # noqa: BLE001 - the browser cannot tell the frame of a page that is only opening
        return True


def watch(context):
    """The browser's window is closed when a website sends it to such a page, and when it is sent to a website that is left alone."""
    async def close() -> None:
        try:
            await context.close()
        except Exception:  # noqa: BLE001 - it is closed already
            pass

    met = _met.get()  # the browser calls from outside the parish's own task

    def asked(request) -> None:
        if is_its_address(request.url):
            _left.add(_host(request.url))
        if _host(request.url) in _left and (is_its_address(request.url) or _opens_a_page(request)):
            _note(request.url, met)
            asyncio.ensure_future(close())

    context.on("request", asked)
    return context
