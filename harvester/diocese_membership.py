"""Which diocese each parish belongs to — one answer, from the evidence files.

The evidence files (``parishes/<diocese>_bulletin_urls.txt``, listed in
``parishes/dioceses.json``) are the harvest list, so they are the single
source of truth for parish -> diocese. Everything public (diocese pages,
parish counts, holding pages, Christmas and What's on listings) must agree
with them.

Why this exists (Frank 11/12/2026): the Parish Trainer filed recipes under
whichever diocese was picked last, so Foxford and Gurteen (Achonry) were
listed on the Derry page, Ballaghaderreen (Achonry) on Clogher, and
Cloghan-Banagher (Ardagh & Clonmacnoise) on Achonry. A recipe file in a
folder is NOT proof the parish belongs to that diocese. Ask this module.

``scripts/check_diocese_placement.py`` (run by the tests) fails when any
file disagrees with this module.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
PARISHES_DIR = REPO_ROOT / "parishes"

# Public URL slugs and old names that point at a recipe folder.
_FOLDER_ALIASES = {
    "ardagh-and-clonmacnoise": "ardagh",
    "ardagh_and_clonmacnoise": "ardagh",
    "galway-kilmacduagh-and-kilfenora": "galway",
    "galway_kilmacduagh_and_kilfenora": "galway",
    "kilfenora-and-kilmacduagh": "galway",
}


def folder_for(diocese: str) -> str:
    """Recipe folder (``cork_and_ross``) for a folder, slug or evidence stem."""
    key = (diocese or "").strip().lower()
    key = _FOLDER_ALIASES.get(key, key).replace("-", "_")
    return key.removesuffix("_diocese")


@lru_cache(maxsize=None)
def _evidence_stems(parishes_dir: str) -> dict[str, str]:
    """{recipe folder: evidence stem} from dioceses.json."""
    path = Path(parishes_dir) / "dioceses.json"
    try:
        rows = json.loads(path.read_text(encoding="utf-8")).get("dioceses", [])
    except (OSError, ValueError):
        rows = []
    out: dict[str, str] = {}
    for row in rows:
        folder = str(row.get("key") or "").strip()
        evidence = Path(str(row.get("evidence_file") or "")).name
        if folder and evidence.endswith("_bulletin_urls.txt"):
            out[folder] = evidence.removesuffix("_bulletin_urls.txt")
    return out


# Same key rules as harvester.fetcher.parse_evidence_file, without importing
# Playwright (the Pages deploy runs these checks with no browser installed).
# tests/test_diocese_placement.py proves the two parsers agree.
_HEADER = re.compile(r"#\s*[-\u2013\u2014]{2,}\s*(.+?)\s*[-\u2013\u2014]{2,}\s*$")


def _url_to_key(url: str, header_name: str = "") -> str:
    parsed = urlparse(url)
    hostname = re.sub(r"^www\d*\.", "", parsed.netloc.lower())
    if re.search(r"\bi\d+\.wp\.com\b", hostname):
        path_parts = parsed.path.strip("/").split("/")
        if path_parts:
            real_domain = re.sub(r"^www\d*\.", "", path_parts[0].lower())
            parts = real_domain.split(".")
            if len(parts) >= 2:
                return parts[0]
    if any(cdn in hostname for cdn in ("filesafe.space", "google.com")):
        if header_name:
            return re.sub(r"[^a-z0-9]", "", header_name.lower().split("(")[0].strip())
        return re.sub(r"[^a-z0-9]", "", hostname.split(".")[0])
    parts = hostname.split(".")
    return parts[0] if parts else hostname


def parse_evidence_parishes(path: Path) -> list[tuple[str, str]]:
    """[(key, display name)] for every harvested block of one evidence file."""
    out: list[tuple[str, str]] = []
    name = override = None
    urls: list[str] = []

    def flush() -> None:
        if urls:
            out.append((override or _url_to_key(urls[0], name or ""), name or ""))

    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line:
            continue
        header = _HEADER.match(line)
        if header:
            flush()
            name, override, urls = header.group(1).strip(), None, []
            continue
        if line.startswith("#"):
            if line.lower().startswith("# key:"):
                override = line.split(":", 1)[1].strip()
            continue
        line = re.sub(r"^[\-\*\u2022]\s+", "", line)
        if line.startswith("http"):
            urls.append(line)
    flush()
    return out


@lru_cache(maxsize=None)
def _keys_by_folder(parishes_dir: str) -> dict[str, frozenset[str]]:
    out: dict[str, frozenset[str]] = {}
    for folder, stem in _evidence_stems(parishes_dir).items():
        path = Path(parishes_dir) / f"{stem}_bulletin_urls.txt"
        entries = parse_evidence_parishes(path) if path.is_file() else []
        out[folder] = frozenset(key for key, _ in entries)
    return out


def dioceses(parishes_dir: Path | None = None) -> list[str]:
    """Every recipe folder that has an evidence file."""
    return sorted(_evidence_stems(str(parishes_dir or PARISHES_DIR)))


def evidence_keys(diocese: str, parishes_dir: Path | None = None) -> frozenset[str]:
    """Parish keys on this diocese's harvest list (empty if the diocese is unknown)."""
    return _keys_by_folder(str(parishes_dir or PARISHES_DIR)).get(folder_for(diocese), frozenset())


def diocese_of(key: str, parishes_dir: Path | None = None) -> str | None:
    """Recipe folder of the one diocese whose list has ``key``; None if none (or ambiguous)."""
    homes = dioceses_of(key, parishes_dir)
    return homes[0] if len(homes) == 1 else None


def dioceses_of(key: str, parishes_dir: Path | None = None) -> list[str]:
    key = (key or "").strip()
    return sorted(f for f, keys in _keys_by_folder(str(parishes_dir or PARISHES_DIR)).items() if key in keys)


# Real parishes of a diocese that have a recipe but no evidence block (no
# harvestable URL). Keep tiny; give the reason. Everything else must be on
# the evidence list to appear on a diocese page.
RECIPE_ONLY_PARISHES: dict[str, dict[str, str]] = {
    "raphoe": {"gaoth-dobhair": "Gweedore (Derrybeg): Facebook page only"},
}


def listed_keys(diocese: str, parishes_dir: Path | None = None) -> frozenset[str]:
    """Parishes a diocese page may list: its evidence keys plus RECIPE_ONLY_PARISHES."""
    folder = folder_for(diocese)
    return evidence_keys(folder, parishes_dir) | frozenset(RECIPE_ONLY_PARISHES.get(folder, {}))


def belongs(key: str, diocese: str, parishes_dir: Path | None = None) -> bool:
    """True when ``key`` is on ``diocese``'s harvest list.

    If the diocese has no evidence file at all (an unknown folder), nothing
    belongs to it.
    """
    return (key or "").strip() in evidence_keys(diocese, parishes_dir)


_NAME_NORM = re.compile(r"[^a-z0-9]+")


def _norm_names(name: str) -> set[str]:
    raw = (name or "").lower()
    out = {_NAME_NORM.sub("", raw), _NAME_NORM.sub("", re.sub(r"\([^)]*\)", " ", raw))}
    out.discard("")
    return out


@lru_cache(maxsize=None)
def _names_by_folder(parishes_dir: str) -> dict[str, frozenset[str]]:
    """{folder: normalised parish names} from evidence headers and contacts."""
    out: dict[str, frozenset[str]] = {}
    for folder, stem in _evidence_stems(parishes_dir).items():
        names: set[str] = set()
        path = Path(parishes_dir) / f"{stem}_bulletin_urls.txt"
        for _key, name in parse_evidence_parishes(path) if path.is_file() else []:
            names |= _norm_names(name)
        try:
            contacts = json.loads((Path(parishes_dir) / f"{stem}_contacts.json").read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            contacts = {}
        for row in contacts.values() if isinstance(contacts, dict) else []:
            if isinstance(row, dict):
                names |= _norm_names(str(row.get("display_name") or ""))
        out[folder] = frozenset(names)
    return out


def name_dioceses(name: str, parishes_dir: Path | None = None) -> set[str]:
    """Dioceses that have a parish called *name* (their names with or without brackets)."""
    wanted = _NAME_NORM.sub("", (name or "").lower())
    return {f for f, names in _names_by_folder(str(parishes_dir or PARISHES_DIR)).items() if wanted and wanted in names}


def clear_cache() -> None:
    _evidence_stems.cache_clear()
    _keys_by_folder.cache_clear()
    _names_by_folder.cache_clear()
