"""Verified negative parish provenance, not a general hostname allowlist."""
from urllib.parse import urlparse


# Ferns' Kilrush/Askamore and Killaloe's St Senan's, Kilrush, are distinct.
# The Clare PDF has a valid date but is not issued for the Wexford parish.
# Authorities: https://ferns.ie/kilrush/ and https://www.kilrushparish.com/our-parish/
_DISPROVED_ORIGINS = {"kilrush": frozenset({"kilrushparish.com"})}


def disproved_parish_origin(parish_key: str, *urls: str) -> bool:
    """Reject only confirmed wrong parish/host pairs, not novel sources."""
    blocked = _DISPROVED_ORIGINS.get(parish_key)
    if not blocked:
        return False
    for url in urls:
        try:
            host = (urlparse(url or "").hostname or "").lower().rstrip(".").removeprefix("www.")
        except ValueError:
            continue  # normal URL validation handles malformed input separately
        if host in blocked:
            return True
    return False
