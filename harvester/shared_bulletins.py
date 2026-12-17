"""Genuine joint bulletins vs wrong copies (Frank 08/12/2026).

Some parishes really share one newsletter (Bray, a pastoral area, a family of
parishes). Everything else that arrives byte-identical (or with identical text)
under two parish names is a wrong copy -- Kerry's diocese media library once put
Milltown's newsletter under 14 other parishes.

A joint bulletin is declared in the parishes' recipes with
``"shared_bulletin_with": ["otherkey", ...]``. Parishes with no recipe file are
declared in ``parishes/shared_bulletins.json`` (``{"groups": [[key, key], ...]}``).
Declarations are symmetric: either side naming the other is enough. Known
aliases (``parish_aliases``) count as shared too.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

PARISHES_DIR = Path(__file__).resolve().parent.parent / "parishes"
_cache: dict[str, dict[str, set[str]]] = {}


def _add(partners: dict[str, set[str]], keys) -> None:
    keys = [str(k).strip() for k in keys if str(k).strip()]
    for a in keys:
        for b in keys:
            if a != b:
                partners.setdefault(a, set()).add(b)


def load_partners(parishes_dir: Path | None = None) -> dict[str, set[str]]:
    """{parish key: keys it declares (or is declared) to share a bulletin with}."""
    base = Path(parishes_dir) if parishes_dir else PARISHES_DIR
    cache_key = str(base)
    if cache_key in _cache:
        return _cache[cache_key]
    partners: dict[str, set[str]] = {}
    recipes = base / "recipes"
    if recipes.is_dir():
        for path in recipes.glob("*/*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(data, dict) and data.get("shared_bulletin_with"):
                key = str(data.get("parish_key") or path.stem)
                _add(partners, [key, *list(data["shared_bulletin_with"])])
    central = base / "shared_bulletins.json"
    if central.is_file():
        try:
            for group in json.loads(central.read_text(encoding="utf-8")).get("groups", []):
                _add(partners, group)
        except (OSError, json.JSONDecodeError, AttributeError):
            pass
    try:
        from .parish_aliases import ALIAS_TO_CANONICAL

        by_canonical: dict[str, list[str]] = {}
        for alias, canonical in ALIAS_TO_CANONICAL.items():
            by_canonical.setdefault(canonical, []).append(alias)
        for canonical, aliases in by_canonical.items():
            _add(partners, [canonical, *aliases])
    except Exception:  # pragma: no cover - aliases are optional here
        pass
    _cache[cache_key] = partners
    return partners


def is_declared_shared(a: str, b: str, parishes_dir: Path | None = None) -> bool:
    partners = load_partners(parishes_dir)
    return b in partners.get(a, set()) or a in partners.get(b, set())


def normalized_source_url(url: str) -> str:
    """URL without the harvester's own ``bulletin_date`` marker (so two parishes
    given the same file compare equal), Google Drive reduced to its file id."""
    url = str(url or "").strip()
    if not url:
        return ""
    parsed = urlparse(url)
    query = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if k != "bulletin_date"]
    # Host names ignore case. File paths and Drive IDs can be case-sensitive.
    return urlunparse(parsed._replace(netloc=parsed.netloc.lower(), query=urlencode(query), fragment=""))


def _name_in_text(display_name: str, text: str) -> bool:
    tokens = [t for t in re.split(r"[^a-z]+", (display_name or "").lower().split("(")[0])
              if len(t) > 3 and t not in {"parish", "saint", "church"}]
    return bool(tokens) and all(t in text for t in tokens[:2])


def reject_wrong_copies(results, target, other_rows: dict | None = None, parishes_dir: Path | None = None) -> dict[str, str]:
    """Harvest guard: ``{parish key: reason}`` for ok results that are the same file
    (same PDF bytes, same extracted text, or same source address) as a *different*
    parish's file harvested this week, unless the two declare ``shared_bulletin_with``.

    ``other_rows`` is the saved status for parishes outside this batch (other
    dioceses harvested earlier this week); only rows for ``target``'s week count.
    When a collision has one parish whose own name is printed in the file, that
    parish keeps it and the rest are rejected; with no such parish all are
    rejected (better a holding page than someone else's newsletter).
    """
    from .bulletin_freshness import pdf_sha256, pdf_text_sha256

    week = str(target)
    entries: list[dict] = []
    for r in results:
        if getattr(r, "status", "") != "ok" or not getattr(r, "file_path", None) or not Path(r.file_path).exists():
            continue
        path = Path(r.file_path)
        entries.append({
            "key": r.key, "name": getattr(r, "display_name", "") or r.key, "path": path, "batch": True,
            "sha": pdf_sha256(path) or "", "text": pdf_text_sha256(path) or "",
            "url": normalized_source_url(getattr(r, "url", "")),
        })
    in_batch = {e["key"] for e in entries}
    for key, row in (other_rows or {}).items():
        if key in in_batch or not isinstance(row, dict) or row.get("outcome") != "ok":
            continue
        if str(row.get("last_pdf_week") or "") != week:
            continue
        entries.append({
            "key": key, "name": row.get("display_name") or key, "path": None, "batch": False,
            "sha": row.get("last_pdf_sha256") or "", "text": row.get("last_pdf_text_sha256") or "",
            "url": normalized_source_url(row.get("url") or ""),
        })

    def same(a: dict, b: dict) -> str:
        if a["sha"] and a["sha"] == b["sha"]:
            return "same PDF bytes"
        if a["text"] and a["text"] == b["text"]:
            return "same newsletter text"
        if a["url"] and a["url"] == b["url"] and not _is_generic_download(a["url"]):
            return "same source file"
        return ""

    rejected: dict[str, str] = {}
    text_cache: dict[str, str] = {}

    def own_text(e: dict) -> str:
        if e["key"] not in text_cache:
            text_cache[e["key"]] = _pdf_text(e["path"]) if e["path"] else ""
        return text_cache[e["key"]]

    # A misfiled copy is not evidence against the actual owner. Remove it
    # from both sides of comparisons, including saved receipts from this week.
    candidates = []
    for e in entries:
        source = urlparse(e["url"])
        if (e["key"] == "edenderry" and source.hostname in {"www.edenderryparish.ie", "edenderryparish.ie"}
                and source.path.lower().endswith("/edenderry-parish-logo-footer.png")):
            if e["batch"]:
                rejected[e["key"]] = "Edenderry logo artwork, not a newsletter"
            continue
        if (e["key"] == "glounthaune" and source.hostname in {"parishestogether.ie", "www.parishestogether.ie"}
                and re.search(r"/(?:Carraig|Glanmire|Wgh)-[^/]+[.]pdf$", source.path, re.I)):
            if e["batch"]:
                rejected[e["key"]] = "Wrong parish file for Glounthaune on Parishes Together"
            continue
        candidates.append(e)

    for e in candidates:
        if not e["batch"]:
            continue
        clash = [o for o in candidates if o["key"] != e["key"] and same(e, o)
                 and not is_declared_shared(e["key"], o["key"], parishes_dir)]
        if not clash:
            continue
        mine = _name_in_text(e["name"], own_text(e).lower())
        theirs = [o for o in clash if o["batch"] and _name_in_text(o["name"], own_text(o).lower())]
        if mine and not theirs:
            continue
        reason = same(e, clash[0])
        rejected[e["key"]] = (
            f"{reason} as {clash[0]['key']}'s newsletter this week and the two are not declared "
            "shared_bulletin_with: held back so one parish does not show another's newsletter"
        )
    return rejected


def _is_generic_download(url: str) -> bool:
    """Google Drive/other generic download endpoints: the file id is in the query, equal url means equal file anyway;
    but a bare endpoint with no id carries no information."""
    p = urlparse(url)
    return not p.query and p.path.rstrip("/") in {"/download", "/uc", ""}


def _pdf_text(path: Path) -> str:
    from .bulletin_freshness import read_pdf_page_texts

    try:
        return " ".join(read_pdf_page_texts(path))
    except Exception:
        return ""
