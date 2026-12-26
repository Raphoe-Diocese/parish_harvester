"""Files that are not there, and websites that do not answer. Each such file is asked for once in a run.

The harvest guesses this Sunday's address from the last one's. Three steps made the same guess, each parish was gone through up to three times, and
every guess was tried as .docx, .jpg, .jpeg and .png too, eight weeks back: a hundred missing files in a minute (Downpatrick, 25/12/2026). That
is how a burglar's program knocks, and the doorkeepers of the websites shut the door on the newsletter as well.

A website that gave no answer six times in a row is given a rest of three minutes: Edgeworthstown's and Mohill's were down on 25/12/2026, were
asked 281 times all the same, and Ardagh took 26 minutes instead of eight.
"""
from __future__ import annotations

import time
from urllib.parse import urlparse

PATIENCE, REST = 6, 180.0  # answers that did not come, seconds

_gone: set[str] = set()
_silent: dict[str, tuple[int, float]] = {}
_spoke: set[str] = set()  # websites that answered in this run


def note(url: str) -> None:
    _gone.add(url)


def gone(url: str) -> bool:
    """This run was told already that there is no such file (404, 410)."""
    return url in _gone


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def no_answer(url: str, *, waited: bool = False) -> None:
    """*waited*: it was given minutes, not seconds. When it has not answered once in this run, that is enough to know."""
    host = _host(url)
    times = PATIENCE if waited and host not in _spoke else _silent.get(host, (0, 0.0))[0] + 1
    _silent[host] = (times, time.monotonic())


def answered(url: str) -> None:
    _spoke.add(_host(url))
    _silent.pop(_host(url), None)


def silent(url: str) -> bool:
    times, last = _silent.get(_host(url), (0, 0.0))
    return times >= PATIENCE and time.monotonic() - last < REST


def forget() -> None:
    _gone.clear()
    _silent.clear()
    _spoke.clear()
