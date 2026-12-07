"""Hero photos for diocese and parish pages (Frank, 07/12/2026).

Diocese pages use that diocese's cathedral photo, the same licensed
Wikimedia Commons image as its homepage slide (``site_builder.HERO_SLIDES``).
A parish page uses its own church photo when one is listed in
``parishes/parish_hero_images.json``; otherwise its diocese's cathedral.

Every photo must be free to reuse (public domain, CC BY or CC BY-SA, checked
on its Commons file page) and carries its credit line, shown small on the
photo as the licence requires.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PARISH_HERO_FILE = REPO_ROOT / "parishes" / "parish_hero_images.json"

# Page/evidence keys that differ from the homepage slide keys.
_ALIASES = {
    "ardagh": "ardagh-and-clonmacnoise",
    "galway": "galway-kilmacduagh-and-kilfenora",
    "kilfenora-and-kilmacduagh": "galway-kilmacduagh-and-kilfenora",
}


@dataclass(frozen=True)
class HeroImage:
    image: str
    credit: str = ""
    place: str = ""
    position: str = "center"


def _slug(diocese_key: str) -> str:
    key = str(diocese_key or "").strip().lower().replace("_", "-")
    for suffix in ("-diocese",):
        if key.endswith(suffix):
            key = key[: -len(suffix)]
    return _ALIASES.get(key, key)


def diocese_hero(diocese_key: str) -> HeroImage | None:
    """The diocese's cathedral photo, or None when it has none."""
    from harvester.site_builder import HERO_SLIDES  # late import: site_builder imports ocr pages

    slug = _slug(diocese_key)
    for slide in HERO_SLIDES:
        if slide.diocese_key == slug and slide.image:
            return HeroImage(
                image=slide.image,
                credit=slide.credit or "",
                place=slide.title,
                position=slide.position or "center",
            )
    return None


def _parish_overrides(path: Path | None = None) -> dict:
    try:
        data = json.loads((path or PARISH_HERO_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    parishes = data.get("parishes") if isinstance(data, dict) else None
    return parishes if isinstance(parishes, dict) else {}


def parish_hero(parish_key: str, diocese_key: str, *, path: Path | None = None) -> HeroImage | None:
    """The parish's own church photo if listed, else its diocese's cathedral."""
    row = _parish_overrides(path).get(str(parish_key or ""))
    if isinstance(row, dict) and str(row.get("image") or "").startswith(("https://", "assets/", "/")):
        credit = str(row.get("credit") or "").strip()
        if credit:  # a photo without its licence credit is never shown
            return HeroImage(
                image=str(row["image"]),
                credit=credit,
                place=str(row.get("place") or ""),
                position=str(row.get("position") or "center"),
            )
    return diocese_hero(diocese_key)
