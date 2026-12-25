"""Files that are not there. Each is asked for once in a run.

The harvest guesses this Sunday's address from the last one's. Three steps made the same guess, each parish was gone through up to three times, and
every guess was tried as .docx, .jpg, .jpeg and .png too, eight weeks back: a hundred missing files in a minute (Downpatrick, 25/12/2026). That
is how a burglar's program knocks, and the doorkeepers of the websites shut the door on the newsletter as well.
"""
from __future__ import annotations

_gone: set[str] = set()


def note(url: str) -> None:
    _gone.add(url)


def gone(url: str) -> bool:
    """This run was told already that there is no such file (404, 410)."""
    return url in _gone


def forget() -> None:
    _gone.clear()
