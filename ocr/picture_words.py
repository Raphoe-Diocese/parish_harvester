"""Words that stand in a picture on a typed page: a poster with the Christmas Masses, a box of Mass times put in as a photo.

Until 25/12/2026 a typed page's text had its typed words and no others. On 105 of the typed pages of 20/12 a picture held words of its own: every
Christmas Mass of Tullamore and of Kilkenny city, the week's Masses of Killorglin. The free readers read such a picture now. Its words stand below
those of the page under ``HEAD``, and when nobody could read it the page says that there is one.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

from ocr import second_look
from ocr.text_extract import page_is_sparse, page_text_is_garbage

HEAD = "From a picture on this page"
NOT_READ = "There is also a picture with words on this page, and they are not written out here. Please open the newsletter itself to see it."
# A picture is worth reading from this many words of its own, or from the smaller number when a time stands in it.
OWN_WORDS, OWN_WORDS_WITH_A_TIME = 8, 5
_TIME = re.compile(r"\b\d{1,2}(?:[.:]\d\d)?\s?(?:[ap]\.?\s?m\b|noon)|\b\d{1,2}[.:]\d\d\b", re.IGNORECASE)
# With its own tag, or after a line break: the book is cut into parishes by code that makes one paragraph of what stands together.
_LINE_IN_HTML = re.compile(rf"(?:<(?:h[1-6]|p)\b[^>]*>|<br\s*/?>)\s*(?:{re.escape(HEAD)}|{re.escape(NOT_READ)})", re.IGNORECASE)


class Picture(NamedTuple):
    page: int  # from 0
    box: tuple[float, float, float, float]  # as shares of the page's width and height


def _tokens(text: str) -> list[str]:
    return [piece for piece in (second_look.bare(part) for part in re.split(r"[\s|/,;()–—-]+", text)) if piece]


class _Typed:
    """What stands on the page already."""

    def __init__(self, lines: list[str], in_a_row: int):
        self.n, self.joined, self.runs = in_a_row, "", set()
        self.add(lines)

    def add(self, lines: list[str]) -> None:
        tokens = _tokens("\n".join(lines))
        self.joined += " " + second_look.bare("".join(lines))
        self.runs |= {tuple(tokens[k : k + self.n]) for k in range(len(tokens) - self.n + 1)}

    def known(self, lines: list[str]) -> list[list[tuple[str, bool]]]:
        """Each word of each line with: is it on the page already (as part of a run of words, or its whole line)?"""
        rows = [_tokens(line) for line in lines]
        flat = [token for row in rows for token in row]
        there = [False] * len(flat)
        for k in range(len(flat) - self.n + 1):
            if tuple(flat[k : k + self.n]) in self.runs:
                there[k : k + self.n] = [True] * self.n
        out, k = [], 0
        for row in rows:
            whole = len("".join(row)) >= 8 and "".join(row) in self.joined
            out.append([(token, whole or there[k + place]) for place, token in enumerate(row)])
            k += len(row)
        return out


def _own_words(lines: list[str], typed: _Typed) -> int:
    fresh = [token for row in typed.known(lines) for token, there in row if not there]
    return len(second_look.sure_words(" ".join(fresh), shortest=4))


def _boxes(page) -> list:
    """Where the pictures of a page are. One that was saved in strips is one picture."""
    import pymupdf

    rects = sorted((pymupdf.Rect(info["bbox"]) * page.rotation_matrix & page.rect for info in page.get_image_info()), key=lambda r: (r.y0, r.x0))
    whole: list = []
    for rect in rects:
        if rect.is_empty:
            continue
        for k, other in enumerate(whole):
            below = abs(rect.x0 - other.x0) < 2 and abs(rect.x1 - other.x1) < 2 and abs(rect.y0 - other.y1) < 2
            beside = abs(rect.y0 - other.y0) < 2 and abs(rect.y1 - other.y1) < 2 and abs(rect.x0 - other.x1) < 2
            if below or beside:
                whole[k] = other | rect
                break
        else:
            whole.append(rect)
    out: list = []
    for rect in sorted(whole, key=lambda r: -r.width * r.height):
        if rect.width < 60 or rect.height < 40 or rect.width * rect.height < 0.05 * page.rect.width * page.rect.height:
            continue
        if not any((rect & other).width * (rect & other).height >= 0.8 * rect.width * rect.height for other in out if rect.intersects(other)):
            out.append(rect)
    return sorted(out, key=lambda r: (r.y0, r.x0))


def find(pdf_path: str | Path, pages: list[list[str]], leave_out: set[int] | None = None) -> list[Picture]:
    """The pictures with words of their own on the typed pages (*pages*: the typed lines). The plain reader looks, nobody is asked."""
    import pymupdf
    from PIL import Image

    looks: list[tuple[Picture, object]] = []
    with pymupdf.open(str(pdf_path)) as doc:
        for number, lines in enumerate(pages[: doc.page_count]):
            if number in (leave_out or set()) or page_is_sparse(lines) or page_text_is_garbage(lines):
                continue
            page = doc[number]
            wide, high = page.rect.width, page.rect.height
            for box in _boxes(page):
                drawn = page.get_pixmap(dpi=170, clip=box, alpha=False)
                share = ((box.x0 - page.rect.x0) / wide, (box.y0 - page.rect.y0) / high, (box.x1 - page.rect.x0) / wide, (box.y1 - page.rect.y0) / high)
                looks.append((Picture(number, share), Image.frombytes("RGB", (drawn.width, drawn.height), drawn.samples)))
    found = []
    for (picture, _), text in zip(looks, second_look.go_over([image for _, image in looks])):
        lines = [line for line in text.splitlines() if line.strip()]
        own = _own_words(lines, _Typed(pages[picture.page], 3))
        if own >= OWN_WORDS or own >= OWN_WORDS_WITH_A_TIME and _TIME.search(text):
            found.append(picture)
    return found


def draw(pdf_path: str | Path, pictures: list[Picture]) -> list:
    """The pictures as the readers get them, sharp enough for small print. Poppler draws them, as it does the pages, so a saved read is found again."""
    from pdf2image import convert_from_path

    pages, out = {}, []
    for picture in pictures:
        if picture.page not in pages:
            pages = {picture.page: convert_from_path(str(pdf_path), dpi=300, first_page=picture.page + 1, last_page=picture.page + 1, use_cropbox=True)[0]}
        whole = pages[picture.page]
        x0, y0, x1, y1 = picture.box
        cut = whole.crop((round(x0 * whole.width), round(y0 * whole.height), round(x1 * whole.width), round(y1 * whole.height)))
        if max(cut.size) > 1754:
            cut = cut.resize([max(1, round(side * 1754 / max(cut.size))) for side in cut.size])
        out.append(cut)
    return out


def not_there_yet(lines: list[str], typed: _Typed) -> list[str]:
    """The lines of a picture that the page has not. A picture that is mostly new stays whole; where typed words lie on one, only its new parts."""
    known = typed.known(lines)
    count = sum(len(row) for row in known)
    if not count or _own_words(lines, typed) < OWN_WORDS_WITH_A_TIME:
        return []
    if sum(there for row in known for _, there in row) < 0.5 * count:
        return list(lines)
    parts: list[list[int]] = []
    for k, line in enumerate(lines):
        if not parts or line.lstrip().startswith("#"):
            parts.append([])
        parts[-1].append(k)
    out: list[str] = []
    for part in parts:
        words = [there for k in part for _, there in known[k]]
        if words and sum(words) < 0.8 * len(words):
            out += [lines[k] for k in part]
    return out if _own_words(out, typed) >= OWN_WORDS_WITH_A_TIME else []


def add(pages: list[list[str]], pictures: list[Picture], read: list[list[str] | None]) -> list[list[str]]:
    """*pages* with the words of their *pictures* below them. *read*: the lines of each, None when nobody could read it."""
    out = [list(lines or []) for lines in pages]
    for number in sorted({picture.page for picture in pictures}):
        typed, fresh, unread = _Typed(pages[number], 5), [], False
        for picture, lines in zip(pictures, read):
            if picture.page != number:
                continue
            if lines is None:
                unread = True
                continue
            new = not_there_yet(lines, typed)
            typed.add(new)
            fresh += [re.sub(r"^\s*#{1,6}\s*", "### ", line) for line in new]
        if fresh:
            out[number] += [f"## {HEAD}", *fresh]
        if unread:
            out[number] += ["", NOT_READ]
    return out


def below(page_html: str) -> str:
    """The part of a page's HTML that ``add`` put below its typed words, "" when there is none."""
    mark = _LINE_IN_HTML.search(page_html or "")
    if not mark:
        return ""
    part = page_html[mark.start() :]
    return part if not part.lower().startswith("<br") else "<p>" + re.sub(r"^<br\s*/?>\s*", "", part, flags=re.IGNORECASE)


def carry_over(typed_html: str, book_html: str, first_page: int | None = None) -> str:
    """A parish's page is made from its own PDF once more, typed words only. What stood below them in the diocese's book comes with it.
    *first_page*: the book's page where the parish begins; without it the pages are matched one by one."""
    from ocr.sparse_page_ocr import join_ocr_html_pages, split_ocr_html_pages

    if not below(book_html):
        return typed_html
    mine, book = split_ocr_html_pages(typed_html), split_ocr_html_pages(book_html)
    if first_page:
        there = {number - first_page + 1: below(body) for number, body in book}
    elif len(mine) == len(book):
        there = {number: below(body) for (number, _), (_, body) in zip(mine, book)}
    else:
        return typed_html
    return join_ocr_html_pages([(number, body + "\n" + there[number] if there.get(number) else body) for number, body in mine])
