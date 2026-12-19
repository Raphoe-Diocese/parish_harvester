"""
cloud_folders.py — Google Drive / OneDrive folder listings with dated PDF rows.

Filenames like ``26.06.14.pdf`` use YY.MM.DD (year 2000+YY, so 27.06.14 → 2027-06-14).
"""
from __future__ import annotations

import re
from datetime import date

_YY_MM_DD_RE = re.compile(r"(?<!\d)(\d{2})\.(\d{2})\.(\d{2})(?!\d)")
_YY_MM_DD_FILE_RE = re.compile(r"(?<!\d)(\d{2})\.(\d{2})\.(\d{2})(?:\.pdf)?(?!\d)", re.IGNORECASE)

CLOUD_DATE_FORMAT_YY_MM_DD = "YY.MM.DD"


def detect_cloud_date_format(text: str) -> str | None:
    """Return format id when *text* looks like a YY.MM.DD bulletin filename."""
    if _YY_MM_DD_FILE_RE.search(text or ""):
        return CLOUD_DATE_FORMAT_YY_MM_DD
    return None


def parse_yy_mm_dd(text: str) -> date | None:
    """Parse ``YY.MM.DD`` from filename or label (2000+YY for all future years)."""
    match = _YY_MM_DD_RE.search(text or "")
    if not match:
        return None
    yy = int(match.group(1))
    mm = int(match.group(2))
    dd = int(match.group(3))
    try:
        return date(2000 + yy, mm, dd)
    except ValueError:
        return None


_DOTTED_NAME_RE = re.compile(r"(?<!\d)(\d{2})\.(\d{2})\.(\d{2})(?!\d)")


def parse_dotted_download_name(text: str, today: date | None = None) -> date | None:
    """Read ``13.12.26`` from a browser download name (not a Drive row).

    The same six digits are DD.MM.YY (13 Dec 2026) or YY.MM.DD (2013-12-26).
    Keep the readings that are real dates and take the one nearest today, as
    ``utils.extract_date_from_string`` does. Tullylish "weekly bulletin
    13.12.26.pdf" was stamped 2013-12-26 and rejected as stale (13/12/2026).
    """
    match = _DOTTED_NAME_RE.search(text or "")
    if not match:
        return None
    g1, g2, g3 = (int(match.group(i)) for i in (1, 2, 3))
    candidates: list[date] = []
    for year, month, day in ((2000 + g1, g2, g3), (2000 + g3, g2, g1)):
        try:
            candidates.append(date(year, month, day))
        except ValueError:
            pass
    if not candidates:
        return None
    anchor = today or date.today()
    return min(candidates, key=lambda d: abs((d - anchor).days))


def format_cloud_folder_label(target: date, fmt: str = CLOUD_DATE_FORMAT_YY_MM_DD, *, with_pdf: bool = True) -> str:
    """Build the visible row label for *target* (e.g. ``27.06.14.pdf`` for 2027-06-14)."""
    if fmt != CLOUD_DATE_FORMAT_YY_MM_DD:
        raise ValueError(f"Unsupported cloud folder date format: {fmt}")
    bare = f"{target.year % 100:02d}.{target.month:02d}.{target.day:02d}"
    return f"{bare}.pdf" if with_pdf else bare


def cloud_folder_date_tokens(target: date) -> list[str]:
    """Tokens to match this Sunday's row in folder listings."""
    label_pdf = format_cloud_folder_label(target, with_pdf=True)
    label_bare = format_cloud_folder_label(target, with_pdf=False)
    return [label_pdf, label_bare, label_pdf.lower(), label_bare.lower()]


def is_cloud_folder_url(url: str) -> bool:
    """True when URL is a shared cloud folder (not a single file)."""
    lower = (url or "").lower()
    if "drive.google.com" in lower and "/folders/" in lower:
        return True
    # "?id=" only caught the query as the first param; links like
    # "?cid=...&id=..." also identify a OneDrive folder.
    if "onedrive.live.com" in lower and ("id=" in lower or "/redir" in lower):
        return True
    if "sharepoint.com" in lower and any(
        marker in lower for marker in ("/documents", "/shared", "folder", "/forms/allitems.aspx")
    ):
        return True
    if "1drv.ms" in lower:
        # 1drv.ms short links encode the share type in the path:
        # /f/... = folder, /b/... or /u/... = a single file ("blob"/upload).
        # Single-file shares should go through direct document download
        # instead of folder-row picking.
        path = lower.split("1drv.ms", 1)[1] if "1drv.ms" in lower else ""
        if path.startswith(("/b/", "/u/")):
            return False
        return True
    return False


def is_cloud_file_url(url: str) -> bool:
    """True when URL is a single cloud file preview (after clicking a folder row)."""
    lower = (url or "").lower()
    if "drive.google.com/file/d/" in lower:
        return True
    if "onedrive.live.com" in lower and "download" in lower:
        return True
    return False


def cloud_folder_selector_candidates(target: date, fmt: str = CLOUD_DATE_FORMAT_YY_MM_DD) -> list[str]:
    """Playwright selectors for the dated bulletin row."""
    label_pdf = format_cloud_folder_label(target, fmt, with_pdf=True)
    label_bare = format_cloud_folder_label(target, fmt, with_pdf=False)
    escaped_pdf = label_pdf.replace("'", "\\'")
    escaped_bare = label_bare.replace("'", "\\'")
    return [
        f'[role="row"]:has-text("{escaped_pdf}")',
        f'[role="gridcell"]:has-text("{escaped_pdf}")',
        f'[role="row"]:has-text("{escaped_bare}")',
        f':has-text("{escaped_pdf}")',
        f':has-text("{escaped_bare}")',
    ]


def is_cloud_folder_click_step(step: dict) -> bool:
    """True when a click step should rewrite its date each harvest."""
    if not isinstance(step, dict) or step.get("action") != "click":
        return False
    if step.get("year_folder"):
        return False
    if step.get("cloud_folder") or step.get("date_format"):
        return True
    blob = " ".join(
        str(step.get(k) or "")
        for k in ("text", "selector", "href")
    )
    return detect_cloud_date_format(blob) is not None


def is_year_folder_click_step(step: dict) -> bool:
    """True when a click step opens the Drive year folder (2026, 2027, …)."""
    return (
        isinstance(step, dict)
        and step.get("action") == "click"
        and bool(step.get("year_folder"))
    )


def year_folder_selector_candidates(year: int) -> list[str]:
    label = str(year)
    escaped = label.replace("'", "\\'")
    return [
        f'[role="row"]:has-text("{escaped}")',
        f'[role="gridcell"]:has-text("{escaped}")',
        f':has-text("{escaped}")',
    ]


def rewrite_year_folder_click_step(step: dict, target: date) -> dict:
    """Rewrite click step to open the target year's folder row."""
    if not is_year_folder_click_step(step):
        return step
    year = str(target.year)
    rewritten = dict(step)
    rewritten["text"] = year
    rewritten["year_folder"] = True
    rewritten["selector"] = year_folder_selector_candidates(target.year)[0]
    existing = [
        s.strip()
        for s in (step.get("fallback_selectors") or [])
        if isinstance(s, str) and s.strip()
    ]
    merged: list[str] = []
    for sel in [*year_folder_selector_candidates(target.year), *existing]:
        if sel not in merged:
            merged.append(sel)
    rewritten["fallback_selectors"] = merged
    return rewritten


def rewrite_cloud_folder_click_step(step: dict, target: date) -> dict:
    """Rewrite click step to target Sunday's YY.MM.DD row (2026, 2027, 2028, …)."""
    if not is_cloud_folder_click_step(step):
        return step
    fmt = step.get("date_format") or detect_cloud_date_format(
        str(step.get("text") or step.get("selector") or "")
    )
    if not fmt:
        return step
    label_pdf = format_cloud_folder_label(target, fmt, with_pdf=True)
    rewritten = dict(step)
    rewritten["text"] = label_pdf
    rewritten["date_format"] = fmt
    rewritten["cloud_folder"] = True
    candidates = cloud_folder_selector_candidates(target, fmt)
    # candidates[0] is the most tightly-scoped selector (a role="row" match on
    # the full "YY.MM.DD.pdf" label). A bare, unscoped ":has-text(...)" used to
    # be the *primary* selector here — CSS :has-text() with no element/role
    # qualifier matches the first ancestor anywhere on the page containing that
    # date substring (which can be a large layout container, not the file row),
    # so .first frequently clicked the wrong element and selected an unrelated
    # row (found 2026-08-09, Bruckless: selecting for "26.08.09" landed on the
    # 26.02.01.pdf row instead). Use the scoped selector first; keep the bare
    # ones only as last-resort fallbacks.
    rewritten["selector"] = candidates[0]
    fallbacks = candidates[1:]
    existing = [
        s.strip()
        for s in (step.get("fallback_selectors") or [])
        if isinstance(s, str) and s.strip()
    ]
    merged: list[str] = []
    for sel in [*fallbacks, *existing]:
        if sel not in merged and sel != rewritten["selector"]:
            merged.append(sel)
    rewritten["fallback_selectors"] = merged
    return rewritten


_YEAR_ROW_RE = re.compile(r"^(19|20)\d{2}(?:\D|$)")


def listing_looks_like_year_folders(texts: list[str]) -> bool:
    """True when a Drive listing is year folders (2021…2026) and has no dated PDFs."""
    years = 0
    dated_pdfs = 0
    for text in texts:
        raw = (text or "").strip()
        if not raw:
            continue
        if parse_yy_mm_dd(raw):
            dated_pdfs += 1
            continue
        if _YEAR_ROW_RE.match(raw):
            years += 1
    return years >= 2 and dated_pdfs == 0


def newest_yy_mm_dd_label(texts: list[str]) -> str | None:
    """Return the newest ``YY.MM.DD.pdf`` label among Drive row texts."""
    best_date: date | None = None
    best_label: str | None = None
    for text in texts:
        parsed = parse_yy_mm_dd(text or "")
        if parsed is None:
            continue
        label = format_cloud_folder_label(parsed, with_pdf=True)
        if best_date is None or parsed > best_date:
            best_date = parsed
            best_label = label
    return best_label


def drive_folder_id_from_url(url: str) -> str | None:
    """Google Drive folder id from a ``/folders/ID`` link."""
    match = re.search(r"/folders/([A-Za-z0-9_-]+)", url or "")
    return match.group(1) if match else None


_DRIVE_ENTRY_ID_RE = re.compile(r'id="entry-([A-Za-z0-9_-]+)"', re.IGNORECASE)
_DRIVE_TITLE_RE = re.compile(r'class="flip-entry-title">([^<]+)', re.IGNORECASE)


def parse_drive_embedded_entries(html: str) -> list[tuple[str, str]]:
    """Pair Drive embedded-folder ids with the visible row titles."""
    ids = _DRIVE_ENTRY_ID_RE.findall(html or "")
    titles = [title.strip() for title in _DRIVE_TITLE_RE.findall(html or "")]
    count = min(len(ids), len(titles))
    return list(zip(ids[:count], titles[:count]))


def drive_year_folder_id(entries: list[tuple[str, str]], year: int) -> str | None:
    """Folder id whose title is exactly ``2026``, ``2027``, and so on."""
    label = str(year)
    for entry_id, title in entries:
        if title == label:
            return entry_id
    return None


def newest_drive_pdf_on_or_before(
    entries: list[tuple[str, str]],
    target: date,
) -> tuple[date, str] | None:
    """Newest ``YY.MM.DD.pdf`` that is not after the harvest Sunday."""
    best: date | None = None
    best_id: str | None = None
    for entry_id, title in entries:
        found = parse_yy_mm_dd(title)
        if found is None or found > target:
            continue
        if best is None or found > best:
            best = found
            best_id = entry_id
    if best is None or not best_id:
        return None
    return best, best_id


def recipe_uses_cloud_folder(steps: list) -> bool:
    """True when recipe navigates a dated cloud folder listing."""
    for step in steps:
        if not isinstance(step, dict):
            continue
        if is_year_folder_click_step(step):
            return True
        if is_cloud_folder_click_step(step):
            return True
        url = str(step.get("url") or "")
        if step.get("action") == "goto" and is_cloud_folder_url(url):
            return True
    return False
