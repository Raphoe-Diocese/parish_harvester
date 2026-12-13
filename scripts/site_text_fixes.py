"""Deploy-time fixes on the published site (Frank 12/12/2026).

1. Parish pages that link back to their diocese by its folder name
   (../../dioceses/cork_and_ross/) are pointed at the real page
   (../../dioceses/cork-and-ross/). The old address gave "page not found".
2. Newsletter text pages: some parish PDFs store joined letters (ffi, fi,
   fl, ff, tt) as odd characters, so the text read "Parish Oĸce" or
   "ConĮrmation". Two of them always mean the same letters. The others are
   only replaced when the result is a word the newsletters use elsewhere,
   so real names such as Domagała or Budău are left alone.

Usage: python3 scripts/site_text_fixes.py _site
"""
from __future__ import annotations

import collections
import itertools
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harvester.diocese_intro import public_diocese_slug  # noqa: E402

# Never real letters in these newsletters: always joined letters.
CERTAIN = {
    "ĸ": "ffi",  # ĸ  "Oĸce" -> "Office"
    "Į": "fi",   # Į  "ConĮrmation" -> "Confirmation"
    "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi",
    "ﬄ": "ffl", "ﬅ": "ft", "ﬆ": "st",
}
# Words the odd-letter rule can't settle, checked by eye (Frank 13/12/2026).
EXACT = {
    "RooƂng": "Roofing", "ProoƂng": "Proofing", "SofƂts": "Soffits", "Enāeld": "Enfield",
    "Ňashings": "Flashings", "McCaƯery": "McCaffery", "Máirơn": "Máirtín",
    "Bainisơochta": "Bainistíochta", "Trōcaire": "Trócaire", "Cafė": "Café",
}
# "$6^{\text{th}}$" (maths code from the text reader) -> "6th"
MATHS_ORDINAL = re.compile(r"\$(\d{1,2})\^\{\\text\{(st|nd|rd|th)\}\}\$")
CANDIDATES = ("fi", "fl", "ff", "ffi", "ffl", "ft", "ti", "tt", "tti", "fft")  # Calibri has "tti"
ODD = re.compile(r"[Ā-ɏ]")
LETTERS = "A-Za-zÀ-ɏﬀ-ﬆ"
WORD = re.compile(f"[{LETTERS}]+")
ODD_WORD = re.compile(f"[{LETTERS}]*[Ā-ɏﬀ-ﬆ][{LETTERS}]*")
CODE = re.compile(r"(<(script|style)\b.*?</\2>)", re.S | re.I)
DIOCESE_HREF = re.compile(r'(href=")((?:\.\./)+|/)dioceses/([A-Za-z0-9_-]+)/')


def fix_diocese_links(site: Path) -> int:
    """Point parish pages at the diocese page that exists. Returns pages changed."""
    dioceses = site / "dioceses"
    parishes = site / "parishes"
    if not dioceses.is_dir() or not parishes.is_dir():
        return 0
    real = {p.name for p in dioceses.iterdir() if p.is_dir()}

    def repoint(m: re.Match) -> str:
        folder = m.group(3)
        if folder in real:
            return m.group(0)
        slug = public_diocese_slug(folder)
        return f"{m.group(1)}{m.group(2)}dioceses/{slug}/" if slug in real else m.group(0)

    changed = 0
    for page in parishes.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        fixed = DIOCESE_HREF.sub(repoint, text)
        if fixed != text:
            page.write_text(fixed, encoding="utf-8")
            changed += 1
    return changed


def _outside_code(text: str, fn) -> str:
    parts = CODE.split(text)
    out = []
    i = 0
    while i < len(parts):
        out.append(fn(parts[i]))
        if i + 1 < len(parts):
            out.append(parts[i + 1])  # the script/style block, untouched
        i += 3
    return "".join(out)


def vocabulary(texts) -> collections.Counter:
    """Words the newsletters spell normally (three or more times)."""
    counts: collections.Counter = collections.Counter()
    for text in texts:
        _outside_code(text, lambda part: counts.update(
            w.lower() for w in WORD.findall(part) if len(w) >= 3 and not ODD_WORD.fullmatch(w)
        ) or part)
    return collections.Counter({w: n for w, n in counts.items() if n >= 3})


def fix_word(word: str, vocab: collections.Counter) -> str:
    if word in EXACT:
        return EXACT[word]
    fixed = "".join(CERTAIN.get(c, c) for c in word)
    odd = [i for i, c in enumerate(fixed) if ODD.match(c)]
    if not odd or len(odd) > 3:
        return fixed
    best, best_n = fixed, 0
    for combo in itertools.product(CANDIDATES, repeat=len(odd)):
        chars = list(fixed)
        for i, rep in zip(odd, combo):
            chars[i] = rep
        candidate = "".join(chars)
        n = vocab.get(candidate.lower(), 0)
        if n > best_n:
            best, best_n = candidate, n
    return best


def fix_text(text: str, vocab: collections.Counter) -> tuple[str, int]:
    count = 0

    def repl(m: re.Match) -> str:
        nonlocal count
        new = fix_word(m.group(0), vocab)
        if new != m.group(0):
            count += 1
        return new

    def fix_part(part: str) -> str:
        nonlocal count
        part, n = MATHS_ORDINAL.subn(r"\1\2", part)
        count += n
        return ODD_WORD.sub(repl, part)

    return _outside_code(text, fix_part), count


def fix_ligatures(site: Path) -> int:
    """Fix joined letters on the newsletter text pages. Returns words fixed."""
    pages = sorted(site.glob("bulletins/*-ocr.html")) + sorted(site.glob("parishes/*/*-ocr.html"))
    texts = {p: p.read_text(encoding="utf-8") for p in pages}
    vocab = vocabulary(texts.values())
    total = 0
    for page, text in texts.items():
        if not ODD_WORD.search(text) and "^{" not in text:
            continue
        fixed, n = fix_text(text, vocab)
        if n:
            page.write_text(fixed, encoding="utf-8")
            total += n
    return total


def main(argv: list[str]) -> int:
    site = Path(argv[1] if len(argv) > 1 else "_site")
    links = fix_diocese_links(site)
    words = fix_ligatures(site)
    print(f"Diocese links fixed on {links} parish pages; {words} joined-letter words fixed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
