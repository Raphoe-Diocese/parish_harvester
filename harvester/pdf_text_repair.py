"""Conservative reconciliation of a known PDF font-map decoding error."""
from __future__ import annotations

import re
import unicodedata

_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def restore_verified_fadas(primary: str, independent: str) -> str:
    """Repair a misplaced Ø only when another reader confirms that exact word.

    The Raphoe 6 December PDF produces LØitheoiri and lØir in pypdf 7.3.0.
    Do not guess missing accents, replace a genuine Ø, or re-order a page.
    """
    if "Ø" not in primary or not independent:
        return primary
    words = {w.casefold() for w in _WORD.findall(unicodedata.normalize("NFC", independent))}

    def repair(match: re.Match[str]) -> str:
        word = match[0]
        if "Ø" not in word[1:] or word.startswith("Ø") or word.casefold() in words:
            return word
        candidate = word.replace("Ø", "É" if word.isupper() else "é")
        return candidate if candidate.casefold() in words else word

    return _WORD.sub(repair, primary)
