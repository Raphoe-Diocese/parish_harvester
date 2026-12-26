"""The cleaning of a newsletter's text may mend a broken word. It must never lose one, join two or break one.

Measured on 25/12/2026 on the 547 newsletters of 20/12: the older passes, each written for one torn newsletter and run over all of them, had wiped
out 500 dates and hours of picture newsletters ("Sunday $3^{\\text{rd}}$ January" became "Sunday January"), the names McGlynn and Dymphna, every
"(M.M.)", the "p.m." of "7.00 p.m., Sunday", and "age" in "all age groups"; and they had joined real words ("O come" to "Ocome", "say yes" to
"sayyes", "ach tá" to "achtá"). Readers believe what stands there. So whatever a pass does is checked here against the words that went in:

- a real word, a number, an hour, a name or a Mass code that is gone brings the whole line back as it was, with only its letters put right;
- two real words that were joined are taken apart again;
- a name, an address or a make that was broken ("SuperValu", "iPads", "Caroline.Maguire@alone.ie") is made whole.
"""
from __future__ import annotations

import functools
import re
import unicodedata

# ── What an AI reader writes for a raised "th" ──────────────────────────

_MATH = re.compile(r"[$\\^]|<\s*su[pb]\s*>", re.I)
_SIGNS = {
    "bullet": "•", "cdot": "·", "times": "×", "pounds": "£", "euro": "€", "circ": "°", "degree": "°", "dagger": "†", "ldots": "…", "dots": "…", "cdots": "…",
    "rightarrow": "→", "to": "→", "sim": "~", "approx": "≈", "geq": "≥", "leq": "≤", "div": "÷", "pm": "±", "prime": "′", "checkmark": "✓", "star": "★",
    "heartsuit": "♥", "quad": " ", "qquad": " ", "left": "", "right": "", "displaystyle": "",
}


def plain_math(text: str) -> str:
    """"$20^{\\text{th}}$ Dec" is "20th Dec", "$11\\text{ a.m.}$" is "11 a.m."."""
    if not text or not _MATH.search(text):
        return text
    out = re.sub(r"\s*<\s*sup\s*>\s*(.*?)\s*<\s*/\s*sup\s*>", r"\1", text, flags=re.I)
    out = re.sub(r"<\s*/?\s*su[pb]\s*>", "", out, flags=re.I)
    if "\\" in out or "^" in out:
        for _ in range(4):
            before = out
            out = re.sub(r"\\(?:text|math|operatorname|rm|bf|it)[a-z]*\s*\{([^{}]*)\}", r"\1", out)
            out = re.sub(r"\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"\1/\2", out)
            out = re.sub(r"\{\s*\}\s*(?=\^)", "", out)
            out = re.sub(r"\s*\^\s*\{\s*([^{}]*?)\s*\}", r"\1", out)
            out = re.sub(r"_\s*\{([^{}]*)\}", r"\1", out)
            if out == before:
                break
        out = re.sub(r"(?<=\d)\s*\^\s*(?=(?:st|nd|rd|th)\b)", "", out)
        out = re.sub(r"\\([%&#_$€£])", r"\1", out)
        out = re.sub(r"\\([a-zA-Z]+)\s?", lambda m: _SIGNS.get(m[1], m[0]), out)
        out = re.sub(r"\\[,;:! ]", " ", out)
    # The dollar signs around it. "$50 and $60" are prices.
    out = re.sub(r"\$(?=\S)([^$]{1,120}?)(?<=\S)\$(?!\d)", r"\1", out)
    out = re.sub(r"(\d{1,2})\s+(st|nd|rd|th)\b", r"\1\2", out)
    return re.sub(r"[ \t]{2,}", " ", out)


_DOTTED = re.compile(r"(?<![\w@./·])[A-Za-zÀ-ÿ’']*·[A-Za-zÀ-ÿ’']+(?![\w@/·])")


def mend_middle_dots(text: str) -> str:
    """A scanner that has no sign for "’", "fi" and "fl" writes a dot: "didn·t", "O·Hare", "signi·cant", "O·ce" (Lisburn and Newry, every week)."""
    if "·" not in text:
        return text
    day = r"(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?s?"
    text = re.sub(rf"\b({day}) · (?={day}\b)", r"\1 – ", text, flags=re.I)  # "Monday · Friday 10.00am" is not Monday and Friday
    text = re.sub(r"(?<=\S) · (?=\S)", " • ", text)

    def one(match: re.Match) -> str:
        word = re.sub(r"(?<=n)·(?=t$)|(?<=[A-Za-z])·(?=(?:s|re|ve|ll|d|m)$)|(?<=\bO)·(?=[A-Z])", "’", match[0])
        if word.count("·") != 1:
            return word
        found = [(_often(_letters(word.replace("·", sign)).lower()), word.replace("·", sign)) for sign in ("fi", "fl", "ff", "ffi", "ffl")]
        best = max(found)
        if best[0] < 2.5:
            return word
        return best[1][:1].upper() + best[1][1:] if word[:1].isupper() else best[1]

    return _DOTTED.sub(one, text)


# ── What counts as a word ───────────────────────────────────────────────

_SHORT = frozenset("""a i o am an as at be by do go he if in is it me my no of on or so to up us we ad ah al de du la le un el oh ok tv
    á é í ó ú na ar ag mo do sa se is ba bí gur dá dó dí ón an ár ní sé sí tá mé tú thú muid ann inn ina iad ach bhí nó má más fiú aon leis faoi agus
    st fr dr mr mrs ms co rd sr jr nr tel mob ph rev pp cc pm vf bv vg sj op ie eg etc no nos vs min max ref tbc tba hrs hr yrs yr mth mths wk wks sun mon tue tues wed thu thur
    thurs fri sat jan feb mar apr jun jul aug sep sept oct nov dec dec'd mem anniv ann rec recd int intl ml xl ltd plc rip mm mc aa gaa hse esb rte ira usa uk eu ni roi
    bic iban bt vat ceo gp nct id dvd cd pdf qr app utd er em til tis twas o'er rn acu aisce agat agam againn agaibh aige aici""".split())
_CODE = re.compile(r"\(?[A-Za-z]{1,3}(?:[./’'&+-][A-Za-z]{0,3}){0,4}\)?")
_FADA = re.compile(r"[áéíóúÁÉÍÓÚ]")


def _letters(token: str) -> str:
    return re.sub(r"[^A-Za-zÀ-ÿ]", "", token)


@functools.lru_cache(maxsize=100_000)
def _often(word: str) -> float:
    try:
        from wordfreq import zipf_frequency
    except Exception:  # pragma: no cover - optional dependency
        return 0.0
    return zipf_frequency(word, "en")


@functools.lru_cache(maxsize=100_000)
def is_word(token: str) -> bool:
    """Can this stand alone in a newsletter: a word, a name, an abbreviation, an Irish word?"""
    from ocr.convert_bulletin import _local_place_words

    low = _letters(token).lower()
    if not low:
        return False
    if low in _SHORT or low in _local_place_words():
        return True
    if len(low) >= 2 and _FADA.search(token):
        return True
    return len(low) >= 3 and _often(low) >= (3.0 if len(low) == 3 else 2.4)


_NAME = re.compile(r"[A-ZÁÉÍÓÚ][a-zà-ÿ]{3,}|[A-ZÁÉÍÓÚ]{4,}")
_ONE_NAME = re.compile(r"[^\w\s]?(?:Mc|Mac|O[’'])?[A-ZÁÉÍÓÚ][a-zà-ÿ]{2,}[^\w\s]?")
_SCRAP = re.compile(r"([A-Za-z])\1{3,}|^(?:([A-Za-z])\2){3,}$|[bcdfghjklmnpqrstvwxz]{7}", re.I)
_KNOWN_SCRAPS = frozenset({"scedi", "yii", "iito", "darkne"})  # of photos, seen on the live pages


def _matters(token: str) -> bool:
    """Would a reader miss this when it is gone?"""
    if re.search(r"\d", token):
        return not re.fullmatch(r"\W*\d\W*", token) or not re.search(r"[{}|<>\\^]", token)
    letters = _letters(token)
    if any(char.isalpha() and not re.match(r"[A-Za-zÀ-ÿ]", char) and ord(char) > 0x36F for char in token):
        return True  # "Happy Christmas" in Ukrainian, Arabic or Hebrew
    if not letters or letters.lower() in _KNOWN_SCRAPS or re.search(r"[A-Za-z]\)\"+[A-Za-z]", token):
        return False
    if _is_address(token):
        return True
    if re.fullmatch(r"\(?[ivx]{1,4}\)\.?,?", token):
        return True  # "(ii)"
    if len(letters) == 1:
        return letters in "AIO" and not letters == token or bool(re.search(r"[.:()\[\]\"“”‘’']", token)) and letters.isupper()
    if letters.lower() in _SHORT or len(letters) <= 6 and re.search(r"[./()\[\]]", token) and (letters[:1].isupper() or re.search(r"[(\[]", token)):
        return True
    if re.fullmatch(r"[^\W\d_]{3,}(?:\|[^\W\d_]{3,})+", token):
        return any(_matters(part) or bool(_ONE_NAME.fullmatch(part)) for part in token.split("|"))
    if _ONE_NAME.fullmatch(token) and re.search(r"[aeiouyáéíóú]", token, re.I) and not _SCRAP.search(token):
        return True  # a name with one sign against it: "Bru|", "~Clynch"
    # At every sign, not only at a comma: "McClorey|", "†Gormley" and "=Mulgrew" are names (Newry's list has a line between its names).
    for part in re.split(r"[^A-Za-zÀ-ÿ{}<>\\^~]+", token):
        if not part or _SCRAP.search(part):
            continue
        if is_word(part) or _NAME.fullmatch(part) and re.search(r"[aeiouyáéíóú]", part, re.I):
            return True
        if len(part) >= 3 and len(re.findall(r"[A-Z]", part)) >= 2 and re.fullmatch(r"[A-Za-zÀ-ÿ]+", part):
            return True  # SVdP, McCrystall, HSE
    return False


# ── Before and after ────────────────────────────────────────────────────

def _key(token: str) -> str:
    plain = unicodedata.normalize("NFKC", token).lower()
    return re.sub(r"[\W_]+", "", plain)


def _missing(before: list[str], after: list[str]) -> list[str]:
    """The tokens of *before* whose letters are not in *after*, in their order."""
    there, spans = "", []
    for token in before:
        spans.append((len(there), len(there) + len(_key(token))))
        there += _key(token)
    here = "".join(_key(token) for token in after)
    if there == here:
        return []
    from difflib import SequenceMatcher

    kept = bytearray(len(there))
    for a, _b, size in SequenceMatcher(None, there, here, autojunk=False).get_matching_blocks():
        kept[a:a + size] = b"\x01" * size
    return [token for token, (start, end) in zip(before, spans) if end > start and sum(kept[start:end]) < 0.6 * (end - start)]


def _is_address(token: str) -> bool:
    return "@" in token or bool(re.search(r"^(?:https?:|www\.)|\w\.(?:ie|com|org|net|co\.uk|org\.uk|eu|tv|info|live|online|church|website|me|io)\b", token, re.I))


def _windows(parts: list[str], word: str, start: int = 0) -> tuple[int, int] | None:
    """Where the letters of *word* stand as several tokens in a row in *parts*, looked for from *start* on and then from the beginning."""
    for i in [*range(start, len(parts)), *range(min(start, len(parts)))]:
        if not parts[i] or not word.startswith(parts[i]) or parts[i] == word:
            continue
        joined, j = "", i
        while j < len(parts) and len(joined) < len(word):
            joined += parts[j]
            j += 1
        if joined == word and j - i > 1:
            return i, j
    return None


_TAILS = frozenset("ing ings ion ions tion tions ment ments ness ly ed er ers est ry ful ity ies able ible ance ence ous ive ism ist ted ting".split())


# "Twenty -fourth", "gender -based" are one. "December -Mass" is two.
_HYPHEN = re.compile(r"[a-zà-ÿ]-(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|one|two|three|four|five|six|seven|eight|nine|based|fund|term|time|"
                     r"made|style|free|friendly|long|wide|going|like|old|end|week|year|side|led|raising|raiser|operation|ordinate|ordinator)s?\W*$", re.I)


def _wrongly_joined(parts: list[str], at_the_start: bool = False) -> bool:
    """"say yes" gives no word. "w ill" and "C lonmany" do, and "10:00 am" is an hour."""
    if any(re.search(r"\d", part) for part in parts):
        return False
    words = [part for part in parts if _letters(part)]
    if len(words) < 2:
        return False
    first, second = _letters(words[0]).lower(), _letters(words[1]).lower()
    if (first, second) == ("v", "de"):
        return True  # St V de Paul
    if len(words) == 2 and len(first) == 1 and not at_the_start and second in _SHORT and _often(second) > _often(first + second) + 1.5:
        return True  # "St. V de P in our own church" is not about a pin. "T he" is "The".
    if any(_FADA.search(part) for part in words) and not any(re.fullmatch(r"[^aeiouáéíóú]", _letters(part), re.I) for part in words):
        return True  # "mé os", "ba é ab": Irish is written in short words. Only a lone consonant belongs to its neighbour.
    whole = "".join(_letters(part) for part in words).lower()
    from ocr.convert_bulletin import _local_place_words

    rare = any(_often(part) < 3.0 and part not in _SHORT for part in (_letters(word).lower() for word in words))
    if (_often(whole) >= 3.0 or whole in _local_place_words()) and (rare or _letters(words[-1]).lower() in _TAILS):
        return False  # "KILL ARNEY", "support ing"
    if all(is_word(part) for part in words) or any("@" in part for part in words):
        return True
    if _often(whole) >= 1.6 or is_word(whole) or words[0].lower() == "www.":
        return False
    if _letters(words[0]) in ("Mc", "MC", "Mac"):  # "Mc Aviney" is McAviney. "Mac Donnacha" is written so in Irish.
        return _letters(words[0]) == "Mac"
    if _letters(words[-1]) in ("e", "i", "o", "u", "w", "y", "z", "x"):
        return True  # "cuori e pensieri", "Zdrowia i radości", "Amy x x": a word of its own in other languages, or a kiss
    lone = sum(len(_letters(part)) == 1 and not is_word(part) for part in words)
    return not (lone >= 2 or lone and not any(is_word(part) for part in words))


def _wrongly_split(token: str, parts: list[str]) -> bool:
    """"SuperValu", "iPads", "SVdP" and addresses are one. "ChristmasRetreat", "Bridge.The" and "25thDecember" are two."""
    if _is_address(token):
        return True
    if re.search(r"\d", token):
        return False
    if re.search(r"[.,;:!?)][A-Za-zÀ-ÿ]", token):
        return False
    if not all(is_word(part) for part in parts):
        return True
    if not re.search(r"[a-zà-ÿ][A-ZÀ-Þ]", token):
        return False
    long = [len(_letters(part)) for part in parts]
    return not (min(long) >= 4 or min(long) == 3 and max(long) >= 5 and all(_often(_letters(part).lower()) >= 4.0 for part in parts))


_IRISH = frozenset("agus an na is ar ag le go ach mar nach gach leis seo sin atá tá bhí sé sí muid linn libh acu ina iad ní níl bheith chun faoi féin eile dé aifreann gcinn".split())


def _a_reader_misses(tokens: list[str], places: list[int], line: list[str]) -> bool:
    """Is one of the *tokens* that are gone more than the scraps of a photo? "eta 2 eae jeboi 4x}" is scraps, though eta is a word."""
    spaced = sum(len(token) == 1 and token.isalpha() for token in line) >= 4
    irish = sum(bool(_FADA.search(token)) or _letters(token).lower() in _IRISH for token in line) >= 3
    say = [_matters(token) or not spaced and bool(re.fullmatch(r"\W*[A-Z]{2}\W*", token)) or irish and len(_letters(token)) > 1 for token in tokens]
    start = 0
    for n in range(1, len(tokens) + 1):
        if n < len(tokens) and places[n] <= places[n - 1] + 2:
            continue
        said, run = say[start:n], tokens[start:n]
        torn = sum(bool(re.search(r"[{}|\\^<>~]", token)) for token in run)
        if any(said) and not (torn and len(run) >= 3 and (sum(not one for one in said) + torn) * 2 >= len(run)):
            return True
        start = n
    return False


def keep_words(before: str, after: str, light) -> str:
    """*after*, the cleaned form of *before*, as far as it lost, joined and broke nothing. *light* mends only the letters of a line."""
    if after == before:
        return after
    said = light(before)
    old, new = said.split(), after.split()
    known, here = [_key(token) for token in old], [_key(token) for token in new]
    whole, changed, used = set(known), False, set()
    for place, word in enumerate(here):
        if word and word not in whole and (found := _windows(known, word, max(used, default=-1) + 1)):
            used.update(range(*found))
            if _wrongly_joined(old[found[0]:found[1]], at_the_start=found[0] == 0) and not _HYPHEN.search(new[place]):
                new[place], changed = " ".join(old[found[0]:found[1]]), True
    if changed:
        new = " ".join(new).split()
        here = [_key(token) for token in new]
    there, lost = set(here), []
    for place, (token, word) in enumerate(zip(old, known)):
        if not word or word in there or place in used:
            continue
        if found := _windows(here, word):
            if _wrongly_split(token, new[found[0]:found[1]]):
                new[found[0]:found[1]] = [token]
                here[found[0]:found[1]] = [word]
                changed = True
        else:
            lost.append(place)  # gone, or cut at another place: "SVdeP would" had become "SVde Pwould"
    gone = {id(token) for token in _missing(old, new)}
    lost = sorted({*lost, *(place for place, token in enumerate(old) if id(token) in gone)})
    if _a_reader_misses([old[place] for place in lost], lost, old):
        return said
    return " ".join(new) if changed else after


# ── Lettering of small capitals ─────────────────────────────────────────

_SHREDDED = re.compile(r"(?<![A-Za-zÀ-ÿ@.])[A-Za-z]*[a-z][A-Z][A-Za-z]*(?![A-Za-zÀ-ÿ])")


def mend_small_capitals(text: str) -> str:
    """"PrInCe of PeaCe ChurCh, foSSa" is how a PDF gives small capitals: "Prince of Peace Church, Fossa"."""
    from ocr.convert_bulletin import _KEEP_CAMEL, _local_place_words

    found = [word for word in _SHREDDED.findall(text) if word.lower() not in _KEEP_CAMEL and not re.match(r"(?:Mc|Mac|O|D[ei]|Fitz|i|e)[A-Z][a-z]+$", word)
             and (_often(word.lower()) >= 2.5 or word.lower() in _local_place_words())]
    turns = sum(len(re.findall(r"(?<=[a-z])(?=[A-Z])", word)) for word in found)
    if len(found) < 2 and turns < 2:
        return text

    def small(match: re.Match) -> str:
        word = match[0]
        if word not in found:
            return word
        low = word.lower()
        return low[:1].upper() + low[1:] if word[:1].isupper() or low in _local_place_words() else low
    return re.sub(r"(?<=[a-z])([’'])S\b", r"\1s", _SHREDDED.sub(small, text))
