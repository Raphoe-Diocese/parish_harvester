"""Honest diocese-page intro: welcome, this-week counts, never-publish, stale.

Counts come from recipes and the current PDF index when available. Never invent N of M, bishop
details, phones, or emails. Alias keys (Ballintra, Kilmacrenan) are
folded into their canonical parish.
"""

from __future__ import annotations

import json
import re
from collections.abc import Collection
from dataclasses import dataclass, field
from pathlib import Path

from harvester.diocese_membership import listed_keys
from harvester.parish_aliases import (
    combined_display_name,
    is_alias_key,
    name_lookup_keys,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class NamedLink:
    name: str
    url: str = ""
    note: str = ""


@dataclass
class DioceseWeekSummary:
    diocese_display_name: str
    found: int = 0
    total: int = 0
    never_publish: list[NamedLink] = field(default_factory=list)
    stale: list[NamedLink] = field(default_factory=list)
    missing: list[NamedLink] = field(default_factory=list)
    # Reader-facing groups (each parish appears in at most one):
    facebook_only: list[NamedLink] = field(default_factory=list)
    no_online: list[NamedLink] = field(default_factory=list)
    not_posted: list[NamedLink] = field(default_factory=list)  # note = "usually online by Tuesday"
    last_known: list[NamedLink] = field(default_factory=list)  # note = "DD/MM/YYYY"


# Site keys that do not map to their recipe/evidence stem by a plain
# hyphen→underscore swap. Ardagh & Clonmacnoise (29/09/2026) harvests as
# ``ardagh_diocese`` with ``recipes/ardagh`` while the public URL is
# /dioceses/ardagh-and-clonmacnoise/ — without this the page stayed a
# placeholder with no "N of M found" line.
_RECIPE_FOLDER_ALIASES = {
    "ardagh-and-clonmacnoise": "ardagh",
    "ardagh_and_clonmacnoise": "ardagh",
    # Public URL is /dioceses/galway-kilmacduagh-and-kilfenora/; recipes live in galway/.
    "galway-kilmacduagh-and-kilfenora": "galway",
    "galway_kilmacduagh_and_kilfenora": "galway",
}


def recipe_folder_name(diocese_key: str) -> str:
    key = (diocese_key or "").strip()
    return _RECIPE_FOLDER_ALIASES.get(key) or key.replace("-", "_")


def public_diocese_slug(diocese_key: str) -> str:
    """Public route for a recipe or published asset stem."""
    key = recipe_folder_name(diocese_key)
    return next(
        (slug for slug, stem in _RECIPE_FOLDER_ALIASES.items() if "-" in slug and stem == key),
        key.replace("_", "-"),
    )


def welcome_line(diocese_display_name: str) -> str:
    display = (diocese_display_name or "").strip() or "this diocese"
    short = display.removesuffix(" Diocese").strip() or display
    if short.lower() == "down and connor":
        short = "Down & Connor"
    return f"Welcome to the Diocese of {short}."


def _parishes_map(payload: object) -> dict[str, dict]:
    if not isinstance(payload, dict):
        return {}
    nested = payload.get("parishes")
    if isinstance(nested, dict):
        return {
            str(key): value
            for key, value in nested.items()
            if isinstance(value, dict)
        }
    return {
        str(key): value
        for key, value in payload.items()
        if isinstance(value, dict) and "outcome" in value
    }


def _load_json(path: Path | None) -> object:
    if not path or not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _http_url(value: str) -> str:
    text = (value or "").strip()
    if text.startswith(("http://", "https://")):
        return text
    return ""


# Official diocese parish pages already stored on recipes. Do not invent hosts.
_DIOCESE_PAGE_HOSTS = (
    "raphoediocese.ie",
    "clogherdiocese.ie",
    "downandconnordiocese.com",
    "derrydiocese.org",
    "cloynediocese.ie",
    "achonryelphin.ie",
    "armagharchdiocese.org",
    "cashel-emly.ie",
    "ferns.ie",
    "dromorediocese.org",
    "clonfertgalway.ie",
    "galwaydiocese.ie",
)

# Footer / site-wide diocese Facebook pages. Never use these as a parish link.
_DIOCESE_FACEBOOK = (
    "facebook.com/dioceseofcloyne",
    "facebook.com/achonryelphin",
    "facebook.com/archdioceseofarmagh",
    "facebook.com/downandconnor",
)


def _is_diocese_facebook(url: str) -> bool:
    text = (url or "").lower().split("?", 1)[0].rstrip("/")
    return any(text.endswith(page) or page in text for page in _DIOCESE_FACEBOOK)

# Kept so older imports keep working; the page now uses the group headings below.
NEVER_PUBLISH_HEADING = "Newsletter on Facebook only"
NEVER_PUBLISH_NOTE = "We can't collect these. Please see their Facebook page."
FACEBOOK_ONLY_HEADING = NEVER_PUBLISH_HEADING
FACEBOOK_ONLY_NOTE = NEVER_PUBLISH_NOTE
NO_ONLINE_HEADING = "No newsletter online"
NO_ONLINE_NOTE = "We haven't found a newsletter online for these parishes yet."  # Frank 12/12/2026
OLD_NO_ONLINE_NOTE = "These parishes do not publish a newsletter online."
NOT_POSTED_HEADING = "Not posted yet this week"
NOT_POSTED_NOTE = "These parishes put their newsletter online, but this Sunday's is not there yet."
LAST_KNOWN_HEADING = "No newsletter online for some weeks"
LAST_KNOWN_NOTE = "These parishes have not put a newsletter online since the date shown."
LONG_FAILING_WEEKS = 4
OFFICE_NOTE = (
    "Parish office? Email your newsletter to bulletins@parishpress.ie "
    "and it will appear here every week."
)
STALE_HEADING = LAST_KNOWN_HEADING
STALE_NOTE = ""


# Frank 07/12/2026: these parishes do not publish a newsletter anywhere online,
# even though a Facebook page exists. Keyed by recipe key.
_NO_NEWSLETTER_ONLINE = {"gaoth-dobhair"}


def _uk_date(iso: str) -> str:
    text = (iso or "").strip()[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return f"{text[8:10]}/{text[5:7]}/{text[0:4]}"
    return ""


def _is_facebook(href: str) -> bool:
    return "facebook.com" in _host(href) and not _is_diocese_facebook(href)


def _host(url: str) -> str:
    text = (url or "").lower()
    if "://" in text:
        text = text.split("://", 1)[1]
    return text.split("/", 1)[0].removeprefix("www.")


def _candidate_urls(row: dict, recipe: dict, extra: list[str] | None = None) -> list[str]:
    found: list[str] = []
    for raw in list(extra or []) + [
        recipe.get("start_url"),
        (row or {}).get("url"),
        recipe.get("facebook"),
        (row or {}).get("facebook"),
    ]:
        href = _http_url(str(raw or ""))
        if href and href not in found:
            found.append(href)
    for step in recipe.get("steps") or []:
        if not isinstance(step, dict):
            continue
        href = _http_url(str(step.get("url") or step.get("href") or ""))
        if href and href not in found:
            found.append(href)
    return found


def share_url(
    row: dict,
    recipe: dict,
    *,
    contact_facebook: str = "",
    contact_website: str = "",
) -> str:
    """Reader link: parish Facebook, else parish website, else official diocese page.

    A diocese Facebook page (Cloyne, Armagh, Achonry & Elphin footer) is not
    a parish link. Skip it so the reader is not dumped on the diocese page.
    """
    candidates = _candidate_urls(
        row,
        recipe,
        extra=[contact_facebook, contact_website],
    )
    for href in candidates:
        if "facebook.com" in _host(href) and not _is_diocese_facebook(href):
            return href
    for href in candidates:
        if _is_diocese_facebook(href):
            continue
        if _host(href) and _host(href) not in _DIOCESE_PAGE_HOSTS:
            return href
    for href in candidates:
        if _host(href) in _DIOCESE_PAGE_HOSTS:
            return href
    return candidates[0] if candidates else ""


def _contacts_for_diocese(diocese_key: str) -> dict[str, dict]:
    folder = recipe_folder_name(diocese_key)
    path = REPO_ROOT / "parishes" / f"{folder}_diocese_contacts.json"
    payload = _load_json(path)
    return payload if isinstance(payload, dict) else {}


def _recipe_display(payload: dict, key: str) -> str:
    return (
        combined_display_name(key)
        or str(payload.get("display_name") or payload.get("parish_name") or "").strip()
        or key.replace("-", " ").replace("_", " ").title()
    )


def _iter_recipes(recipe_dir: Path) -> list[tuple[str, dict]]:
    rows: list[tuple[str, dict]] = []
    if not recipe_dir.is_dir():
        return rows
    for path in sorted(recipe_dir.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        key = str(payload.get("parish_key") or path.stem).strip() or path.stem
        rows.append((key, payload))
    return rows


def build_diocese_week_summary(
    diocese_key: str,
    *,
    diocese_display_name: str = "",
    recipes_root: Path | None = None,
    parish_status: dict | None = None,
    parish_status_path: Path | None = None,
    published_parishes: Collection[str] | None = None,
    target_date: str = "",
    arrival_log: dict | None = None,
) -> DioceseWeekSummary:
    """Count this week's bulletins from recipes + parish_status.

    *total* is every distinct parish after alias collapse (including
    Facebook / link-only skip rows). Frank 29/09/2026 night: Ardagh is not
    "2/4" — the diocese has ~40 parishes; skip rows still belong in M.
    A current publication index takes precedence over the harvest status.
    """
    display = (diocese_display_name or "").strip() or (
        diocese_key.replace("_", " ").replace("-", " ").title() + " Diocese"
    )
    summary = DioceseWeekSummary(diocese_display_name=display)
    repo_recipes = REPO_ROOT / "parishes" / "recipes"
    root = recipes_root or repo_recipes
    using_repo_recipes = (
        recipes_root is None or Path(root).resolve() == repo_recipes.resolve()
    )
    recipe_dir = Path(root) / recipe_folder_name(diocese_key)
    status_map = parish_status if parish_status is not None else _parishes_map(
        _load_json(parish_status_path or (REPO_ROOT / "parishes" / "parish_status.json"))
    )
    contacts = _contacts_for_diocese(diocese_key) if using_repo_recipes else {}
    if not target_date and parish_status is None:
        status_payload = _load_json(parish_status_path or (REPO_ROOT / "parishes" / "parish_status.json"))
        if isinstance(status_payload, dict):
            target_date = str(status_payload.get("target_date") or "")
    target_date = (target_date or "").strip()[:10]
    if arrival_log is None:
        from harvester.arrivals import load_log

        arrival_log = load_log() if using_repo_recipes else {}

    # Only parishes on THIS diocese's harvest list. A recipe file sitting in the
    # folder is not proof: the trainer used to file new recipes under the last
    # diocese picked (Foxford/Gurteen on Derry, Cloghan-Banagher on Achonry,
    # Frank 11/12/2026). Duplicate copies (keashparish beside keash) drop too.
    members = listed_keys(recipe_folder_name(diocese_key)) if using_repo_recipes else None
    for key, recipe in _iter_recipes(recipe_dir):
        if is_alias_key(key):
            continue
        if members is not None and key not in members:
            continue
        row = status_map.get(key) if isinstance(status_map.get(key), dict) else {}
        name = _recipe_display(recipe, key)
        if not name and isinstance(row, dict):
            name = str(row.get("display_name") or key)
        url = _http_url(str((row or {}).get("url") or recipe.get("start_url") or ""))
        outcome = str((row or {}).get("outcome") or "").strip().lower()
        skipped = bool(recipe.get("skip")) or outcome == "skipped"
        summary.total += 1
        if published_parishes is not None and key in published_parishes:
            summary.found += 1
            continue
        if skipped:
            contact = contacts.get(key) if isinstance(contacts.get(key), dict) else {}
            link = share_url(
                row or {},
                recipe,
                contact_facebook=str((contact or {}).get("facebook") or ""),
                contact_website=str((contact or {}).get("website") or ""),
            )
            summary.never_publish.append(NamedLink(name=name, url=link))
            if key in _NO_NEWSLETTER_ONLINE:
                summary.no_online.append(NamedLink(name=name))
            elif str(recipe.get("site_type") or "") == "facebook_page" or _is_facebook(link):
                summary.facebook_only.append(NamedLink(name=name, url=link))
            else:
                summary.no_online.append(NamedLink(name=name))
            continue
        if published_parishes is None and outcome == "ok":
            summary.found += 1
            continue
        contact = contacts.get(key) if isinstance(contacts.get(key), dict) else {}
        link = (
            share_url(
                row or {},
                recipe,
                contact_facebook=str((contact or {}).get("facebook") or ""),
                contact_website=str((contact or {}).get("website") or ""),
            )
            or url
        )
        if published_parishes is not None or outcome == "stale":
            unavailable = summary.missing if published_parishes is not None else summary.stale
            unavailable.append(NamedLink(name=name, url=link))
        if published_parishes is not None or outcome != "ok":
            # Honest group for readers: nothing for this Sunday yet, or only an older one.
            has_page = bool(link) and not _is_facebook(link)
            last = str((row or {}).get("bulletin_date") or (row or {}).get("last_pdf_week") or "")[:10]
            try:
                failures = int((row or {}).get("consecutive_failures") or 0)
            except (TypeError, ValueError):
                failures = 0
            week_ago = ""
            if target_date:
                try:
                    from datetime import date, timedelta

                    week_ago = (date.fromisoformat(target_date) - timedelta(days=7)).isoformat()
                except ValueError:
                    week_ago = ""
            if last and week_ago and last < week_ago and _uk_date(last):
                # Newest newsletter we have is older than last Sunday's: not just "late this week".
                summary.last_known.append(
                    NamedLink(name=name, url=link if has_page else "", note=_uk_date(last))
                )
            elif not last and failures >= LONG_FAILING_WEEKS:
                summary.last_known.append(NamedLink(name=name, url=link if has_page else ""))
            else:
                from harvester.arrivals import usual_day

                day = usual_day(key, arrival_log)
                summary.not_posted.append(
                    NamedLink(
                        name=name,
                        url=link if has_page else "",
                        note=f"usually online by {day}" if day else "",
                    )
                )
            continue

    summary.never_publish.sort(key=lambda item: item.name.lower())
    summary.stale.sort(key=lambda item: item.name.lower())
    summary.missing.sort(key=lambda item: item.name.lower())
    for group in (summary.facebook_only, summary.no_online, summary.not_posted, summary.last_known):
        group.sort(key=lambda item: item.name.lower())
    return summary


def _esc(text: str) -> str:
    return (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _name_list_html(
    items: list[NamedLink],
    *,
    with_late_link: bool = False,
    link_text: str = "",
) -> str:
    bits: list[str] = []
    for item in items:
        name = _esc(item.name)
        href = _http_url(item.url)
        note = f" — {_esc(item.note)}" if item.note else ""
        if link_text and href:
            # Name links to the parish's own page on this site (the deploy step
            # swaps this link); the second link goes to where the news is.
            bits.append(
                f"<li><a href=\"{_esc(href)}\" target=\"_blank\" "
                f'rel="noopener noreferrer">{name}</a>{note} — '
                f"<a href=\"{_esc(href)}\" target=\"_blank\" "
                f'rel="noopener noreferrer">{_esc(link_text)}</a></li>'
            )
        elif with_late_link and href:
            bits.append(
                f"<li>{name}{note} — <a href=\"{_esc(href)}\" target=\"_blank\" "
                f'rel="noopener noreferrer">last known link</a></li>'
            )
        elif href:
            bits.append(
                f"<li><a href=\"{_esc(href)}\" target=\"_blank\" "
                f'rel="noopener noreferrer">{name}</a>{note}</li>'
            )
        else:
            bits.append(f"<li>{name}{note}</li>")
    return f'<ul class="intro-names">{"".join(bits)}</ul>'


def _group_html(css: str, heading: str, note: str, items: list[NamedLink], **kw) -> str:
    note_html = f'<p class="{css}-note">{_esc(note)}</p>' if note else ""
    return (
        f'<div class="{css}">'
        f"<h3>{_esc(heading)}</h3>"
        f"{note_html}"
        f"{_name_list_html(items, **kw)}"
        "</div>"
    )


OFFICE_EMAIL = "bulletins@parishpress.ie"


def office_note_html() -> str:
    """Office line with the address as a tap-to-email link (Frank 12/12/2026)."""
    link = f'<a href="mailto:{OFFICE_EMAIL}">{OFFICE_EMAIL}</a>'
    return _esc(OFFICE_NOTE).replace(_esc(OFFICE_EMAIL), link, 1)


def _link_office_email(html: str) -> str:
    """Published pages from before 12/12/2026 show the address as plain text."""
    plain = f'<p class="intro-office">{_esc(OFFICE_NOTE)}</p>'
    html = html.replace(plain, f'<p class="intro-office">{office_note_html()}</p>')
    old_note = f'<p class="intro-never-note">{_esc(OLD_NO_ONLINE_NOTE)}</p>'
    return html.replace(old_note, f'<p class="intro-never-note">{_esc(NO_ONLINE_NOTE)}</p>')


def render_diocese_intro_html(summary: DioceseWeekSummary) -> str:
    """Short professional intro. No bishop, phone, or email unless already supplied."""
    welcome = _esc(welcome_line(summary.diocese_display_name))
    if summary.total > 0:
        count = f"{summary.found} of {summary.total} parishes have a newsletter here this week."
    else:
        count = "This page will show how many parishes have a newsletter here once this week's are in."
    parts = [
        '<section class="diocese-intro" aria-label="This week\'s newsletters">',
        f"<p class=\"intro-welcome\">{welcome}</p>",
        f"<p class=\"intro-count\">{_esc(count)}</p>",
    ]
    groups = False
    if summary.facebook_only:
        groups = True
        parts.append(
            _group_html(
                "intro-never", FACEBOOK_ONLY_HEADING, FACEBOOK_ONLY_NOTE,
                summary.facebook_only, link_text="their Facebook page",
            )
        )
    if summary.no_online:
        groups = True
        parts.append(_group_html("intro-never", NO_ONLINE_HEADING, NO_ONLINE_NOTE, summary.no_online))
    if summary.not_posted:
        groups = True
        parts.append(
            _group_html("intro-stale", NOT_POSTED_HEADING, NOT_POSTED_NOTE, summary.not_posted)
        )
    if summary.last_known:
        groups = True
        items = [
            NamedLink(
                name=i.name, url=i.url,
                note=f"no newsletter online since {i.note}" if i.note else "",
            )
            for i in summary.last_known
        ]
        parts.append(_group_html("intro-stale", LAST_KNOWN_HEADING, LAST_KNOWN_NOTE, items))
    if groups or summary.total > 0:
        parts.append(f'<p class="intro-office">{office_note_html()}</p>')
    parts.append("</section>")
    return "\n".join(parts)


def load_mega_page_index(
    docs_dir: Path, diocese_key: str, *, expected_week: str | None = None
) -> dict[str, int]:
    """Map parish display names (and keys) to 1-based mega-PDF start pages."""
    stem = recipe_folder_name(diocese_key)
    path = Path(docs_dir) / "mega_pdf" / f"{stem}_mega_bulletin.pages.json"
    payload = _load_json(path)
    if not isinstance(payload, dict) or (
        expected_week is not None and payload.get("date") != expected_week
    ):
        return {}
    parishes = payload.get("parishes")
    if not isinstance(parishes, dict):
        return {}
    out: dict[str, int] = {}
    for key, row in parishes.items():
        if not isinstance(row, dict):
            continue
        try:
            start = int(row.get("start_page"))
        except (TypeError, ValueError):
            continue
        if start < 1:
            continue
        raw_name = str(row.get("display_name") or "").strip()
        label = combined_display_name(str(key)) or raw_name
        if label:
            out[label] = start
        if raw_name and raw_name not in out:
            out[raw_name] = start
        out[str(key)] = start
    return out


def lookup_internal_href(name: str, internal_hrefs: dict[str, str] | None) -> str | None:
    """Match a grid name (including combined alias names) to a parish page."""
    if not internal_hrefs:
        return None
    for token in name_lookup_keys(name):
        href = internal_hrefs.get(token)
        if href:
            return href
    return None

_OLD_INTRO_WORDING = ("stitch", "Parishes that share news", "collated", "mega")


def _index_week(docs_dir: Path, diocese_key: str) -> str:
    payload = _load_json(
        Path(docs_dir) / "mega_pdf" / f"{recipe_folder_name(diocese_key)}_mega_bulletin.pages.json"
    )
    if isinstance(payload, dict):
        return str(payload.get("date") or "")[:10]
    return ""


def refresh_published_diocese_intros(docs_dir: Path) -> None:
    """Give EVERY diocese page the honest parish groups at deploy time.

    A diocese whose newest published PDF is from an earlier week (its pages.json
    is dated before the manifest week) used to be skipped, so it kept the old
    "Parishes that share news ... to stitch" wording. Now each page is judged by
    its own newest published week, and a page still carrying the old wording is
    always rebuilt (from the recipes and parish status if there is no index).
    """
    manifest = _load_json(docs_dir / "manifest.json")
    manifest = manifest if isinstance(manifest, dict) else {}
    manifest_week = str(manifest.get("target_date") or "")[:10]
    regions = manifest.get("dioceses") or {}
    display_names = {
        key.removesuffix("_diocese"): row.get("display_name", "")
        for key, row in regions.items()
        if isinstance(row, dict)
    }
    for page in sorted((docs_dir / "dioceses").glob("*/index.html")):
        diocese = page.parent.name
        html = page.read_text(encoding="utf-8")
        if 'class="diocese-intro"' not in html:
            continue
        section = re.search(r'<section class="diocese-intro"[^>]*>.*?</section>', html, flags=re.DOTALL)
        old_wording = bool(section) and any(w in section.group(0) for w in _OLD_INTRO_WORDING)
        week = _index_week(docs_dir, diocese) or manifest_week
        published = load_mega_page_index(docs_dir, diocese, expected_week=week or None) if week else {}
        if not old_wording and (not published or f"d={week}" not in html):
            continue
        summary = build_diocese_week_summary(
            diocese,
            diocese_display_name=display_names.get(recipe_folder_name(diocese), ""),
            published_parishes=published or None,
            target_date=week,
        )
        if not summary.total:
            continue
        refreshed = re.sub(
            r'<section class="diocese-intro"[^>]*>.*?</section>',
            lambda _match: render_diocese_intro_html(summary),
            html,
            count=1,
            flags=re.DOTALL,
        )
        if refreshed != html:
            page.write_text(refreshed, encoding="utf-8")
    for page in sorted((docs_dir / "dioceses").glob("*/index.html")):
        html = page.read_text(encoding="utf-8")
        linked = _link_office_email(html)
        if linked != html:
            page.write_text(linked, encoding="utf-8")
