"""Did the reader give the whole page? The plain reader on our own machine (Tesseract, free) goes over every picture after it.

25/12/2026: the saved words of Bekan's newsletter of 20/12 ended at its second church, half a column of Clonmel's was not there, and nothing told
us. The plain reader's words are too poor to print, but good enough to count. Of that Sunday's 80 picture pages with words the 67 whole ones had at
most three of its words missing in a row, the nine faulty ones 8 to 98; the other four lacked the small print of a Mass leaflet.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

MISSING_IN_A_ROW = 8
_LONGEST_SIDE = 1754  # an A4 page at 150 dots to the inch
_SMALL_PRINT = frozenset(
    "archbishop bible catholic chapman commission copyright corporation dublin english excel excerpts geoffrey grail international jerusalem "
    "liturgical liturgy missal original permission psalm psalms published publications publish publisher reserved rights roman scripture "
    "scriptures texts translation version".split()
)


def plain_text(image) -> str:
    """What the plain reader makes of a picture: words wherever they stand, line by line. Nobody is shown this."""
    if image is None or not shutil.which("tesseract"):
        return ""
    picture = image.convert("RGB")
    longest = max(picture.size)
    if longest > _LONGEST_SIDE:
        picture = picture.resize([max(1, round(side * _LONGEST_SIDE / longest)) for side in picture.size])
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "picture.png"
        picture.save(path, compress_level=1)
        try:
            done = subprocess.run(
                ["tesseract", str(path), "-", "-l", "eng", "--psm", "11"],
                capture_output=True, text=True, errors="replace", timeout=180, env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            )
        except (subprocess.SubprocessError, OSError):
            return ""
    return done.stdout or ""


def bare(text: str) -> str:
    """Letters and digits only."""
    return re.sub(r"[^a-z0-9áéíóú]", "", text.lower())


def sure_words(text: str, shortest: int = 5) -> list[str]:
    """The words of a dictionary among them, in their order. On a photo without words these are none or two."""
    try:
        from wordfreq import zipf_frequency
    except Exception:  # noqa: BLE001 - optional, as in sparse_page_ocr
        return []
    words = (bare(piece) for piece in re.split(r"[\s,.;:()/&|-]+", text))
    return [word for word in words if len(word) >= shortest and word.isalpha() and zipf_frequency(word, "en") >= 3.0]


def full_of_words(text: str) -> bool:
    """In any language: an Irish or a Polish page has hardly a word of the English dictionary."""
    return len(re.findall(r"[A-Za-zÀ-ÿ]{4,}", text)) >= 30


def half_is_missing(text: str, lines: list[str] | None) -> bool:
    """Is the answer less than half as long as what the plain reader saw, on a page that is not in English (*text*: its words)? There
    ``most_missing`` has no words to count: half of an Irish or a Polish page could be gone and nobody noticed."""
    long_words = lambda words: len(re.findall(r"[^\W\d_]{4,}", words))  # noqa: E731
    seen = long_words(text)
    return seen >= 60 and len(sure_words(text, shortest=4)) < 0.4 * seen and long_words(" ".join(lines or [])) < 0.5 * seen


def left_out(text: str, lines: list[str] | None) -> int:
    """How many words in a row the answer *lines* lacks of what the plain reader saw (*text*), in any language."""
    return max(most_missing(sure_words(text), lines), MISSING_IN_A_ROW if half_is_missing(text, lines) else 0)


def most_missing(words: list[str], lines: list[str] | None) -> int:
    """How many of *words* are missing from *lines* where most are missing in a row (four of five). A leaflet's small print does not count."""
    here = bare("".join(lines or []))
    gone = [word not in here for word in words]
    most = 0
    for start, first in enumerate(gone):
        if not first:
            continue
        count = other = 0
        for place in range(start, min(len(words), start + 150)):
            count += gone[place]
            other += gone[place] and words[place] not in _SMALL_PRINT
            if gone[place] and count >= 0.8 * (place - start + 1) and other >= 0.4 * count:
                most = max(most, other)
    return most


def go_over(images: list) -> list[str]:
    """``plain_text`` for several pictures, as many at once as the machine is given."""
    from ocr.sparse_page_ocr import tesseract_workers

    workers = min(tesseract_workers(), len(images))
    if workers <= 1:
        return [plain_text(image) for image in images]
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(plain_text, images))
