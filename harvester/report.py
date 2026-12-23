"""
report.py — Simple report generator for the Parish Bulletin Harvester.

Moves downloaded PDFs to current/, writes report.json with
downloaded/html_links/failed counts.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .fetcher import FetchResult

PARISHES_DIR = Path(__file__).resolve().parent.parent / "parishes"

# Website error/security/captcha pages saved as a "PDF" always carry one of
# these exact phrases and are always short. Deliberately narrow: this must
# never trigger on "no extractable text", because scanned/photographed
# bulletin PDFs (image_stack recipes) legitimately have no text layer at all
# and are a real, working capture method — not junk.
_ERROR_PAGE_PATTERN = re.compile(
    r"(?i)(?:security\s*check|403\s*-?\s*forbidden|access denied|"
    r"page not found|404\s*(?:error|not found)|verify you are human|"
    r"i['\u2019]?m not a robot|unusual traffic|checking your browser|captcha|"
    r"503\s*-?\s*(?:error|service unavailable)|"
    r"502\s*-?\s*(?:error|bad gateway)|"
    r"500\s*-?\s*internal server error|"
    r"service unavailable|bad gateway|gateway time-?out|"
    r"internal server error|under maintenance|temporarily unavailable|"
    r"temporarily unable to service your request|"
    r"your request is being verified|requested page (?:could not|cannot|can['\u2019]t) be found|"
    r"page you (?:are|were) (?:trying to view|looking for)[^.]{0,30}(?:not|n['\u2019]t)\b)"
)
# Raphoe (20/12/2026) and Star of the Sea: an empty list page and Google's
# "404. That's an error." were saved as newsletters. The only phrases looked for in
# a picture: a photo newsletter can say "the office is temporarily unavailable".
_EMPTY_PAGE_PATTERN = re.compile(
    r"(?i)(?:sorry,?\s+no\s+posts\s+(?:were\s+)?found|404\.?\s*that[\u2019']?s\s+an\s+error)"
)
_ERROR_PAGE_MAX_CHARS = 1500


def _pdf_error_page_reason(path: Path) -> str | None:
    """Return a reason string if *path* is a scraped error/security page saved
    as a PDF, else ``None``. Only matches on explicit junk phrases."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        texts = [page.extract_text() or "" for page in reader.pages]
        if len(texts) == 1 and not texts[0].strip():
            # One picture page: read it with the free local reader.
            from .bulletin_freshness import _ocr_first_page_text
            words = _ocr_first_page_text(Path(path))
            texts = [words] if _EMPTY_PAGE_PATTERN.search(words) else []
        for page in texts:
            text = " ".join(page.split())  # "Please wait while your / request is being verified..." stands on two lines
            if len(text) <= _ERROR_PAGE_MAX_CHARS and (
                {"forbidden", "not found"} & {line.strip().casefold() for line in page.split("\n")}
                or _ERROR_PAGE_PATTERN.search(text) or _EMPTY_PAGE_PATTERN.search(text)
            ):
                return "Downloaded file looks like a website error/security page, not a bulletin PDF"
    except Exception:
        return None  # unreadable — leave it to other checks, don't guess
    return None


def _stale_dir_for_current(current_dir: Path) -> Path:
    """Saved copies of too-old bulletins for the Back room View bulletin button."""
    return current_dir.parent / "stale"


def _proof_pdf_path(dest_dir: Path, parish_key: str) -> Path:
    """Current-week proof copy at ``Bulletins/<key>.pdf`` (never a zip archive)."""
    return dest_dir.parent / f"{parish_key}.pdf"


def _copy_harvested_pdf(result: "FetchResult", dest_dir: Path) -> Path | None:
    if not result.file_path or not Path(result.file_path).exists():
        return None
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{result.key}.pdf"
    src = Path(result.file_path)
    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)
    proof = _proof_pdf_path(dest_dir, result.key)
    if dest.resolve() != proof.resolve():
        shutil.copy2(dest, proof)
    return dest


def _file_evidence(path: Path | None, target: date | None) -> dict[str, int | str]:
    """Record the downloaded file's size, fingerprint and harvest week."""
    from .bulletin_freshness import pdf_sha256, pdf_text_sha256

    if path is None:
        return {}
    try:
        file_path = Path(path)
        if file_path.is_file():
            evidence: dict[str, int | str] = {"file_bytes": file_path.stat().st_size}
            if target is None:
                return evidence
            digest = pdf_sha256(file_path)
            if digest is not None:
                evidence.update(last_pdf_sha256=digest, last_pdf_week=target.isoformat())
                text_digest = pdf_text_sha256(file_path)
                if text_digest is not None:
                    evidence["last_pdf_text_sha256"] = text_digest
            return evidence
    except OSError:
        return {}
    return {}


def _recipe_is_inactive(meta: dict | None) -> bool:
    """True when harvest should not run the recipe at all.

    A missed-week row (no this-week file yet) stays runnable. Volunteers go
    on holiday. Facebook-only and no-website rows stay skipped.
    """
    if not isinstance(meta, dict):
        return False
    from .recipe_brain import missed_week_should_retry

    if missed_week_should_retry(meta):
        return False
    status = str(meta.get("status", "")).strip().lower()
    return bool(meta.get("skip")) or status in {"dead_url", "inactive"}


def _load_recipe_meta_for_key(parish_key: str, parishes_dir: Path) -> dict:
    from .replay import recipe_path_for

    path = recipe_path_for(parish_key, parishes_dir)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def collapse_proven_shared_downloads(report: dict) -> dict:
    """Count one proven identical publication once, even if an alias fetched it.

    An alias is a parish covered by the canonical publication, not another
    distinct weekly newsletter. However, a shared parish *can* publish its
    own separate file: never collapse two URLs merely because parish names
    are related. Require matching SHA-256, Google Drive file ID, or identical
    document URL; contradictory hashes or printed issue dates veto the merge.
    The canonical record wins so the mega PDF's alias-skipping rule agrees
    with the report's downloadable count.
    """
    from .cloud_urls import gdrive_file_id_from_url
    from .parish_aliases import canonical_key

    rows = [x for x in (report.get("downloaded") or []) if isinstance(x, dict)]
    canonical_rows = {
        str(row.get("parish") or "").strip(): row
        for row in rows
        if str(row.get("parish") or "").strip()
        and canonical_key(str(row.get("parish") or "").strip())
        == str(row.get("parish") or "").strip()
    }
    kept = []
    collapsed = []
    for row in rows:
        alias = str(row.get("parish") or "").strip()
        canonical = canonical_key(alias)
        primary = canonical_rows.get(canonical) if canonical != alias else None
        if not primary:
            kept.append(row)
            continue

        # A current and a previous issue of a permanent URL or a recycled
        # Drive file ID must never be treated as the same publication.
        a_date = str(row.get("bulletin_date") or "").strip()
        p_date = str(primary.get("bulletin_date") or "").strip()
        if a_date and p_date and a_date != p_date:
            kept.append(row)
            continue
        a_hash = str(row.get("last_pdf_sha256") or "").strip().lower()
        p_hash = str(primary.get("last_pdf_sha256") or "").strip().lower()
        if a_hash and p_hash and a_hash != p_hash:
            kept.append(row)
            continue

        url = str(row.get("url") or "").strip()
        main_url = str(primary.get("url") or "").strip()
        drive_id = gdrive_file_id_from_url(url)
        main_drive_id = gdrive_file_id_from_url(main_url)
        if a_hash and p_hash and a_hash == p_hash:
            proof = "matching_pdf_sha256"
        elif drive_id and drive_id == main_drive_id:
            proof = "same_google_drive_file_id"
        elif url and url == main_url:
            proof = "identical_document_url"
        else:
            kept.append(row)
            continue

        collapsed.append({
            "alias": alias,
            "canonical": canonical,
            "proof": proof,
            "canonical_url": main_url,
            "canonical_sha256": p_hash,
            "report_target_date": str(report.get("target_date") or ""),
        })
    report["downloaded"] = kept
    # This helper may run more than once (one-parish patch and mega rebuild).
    # Keep previously collapsed evidence only if the exact canonical issue
    # is still present. A new week's URL/hash invalidates the old record.
    kept_keys = {str(row.get("parish") or "") for row in kept}
    known_pairs = {(x["alias"], x["canonical"]) for x in collapsed}
    for old in report.get("shared_download_aliases") or []:
        if not isinstance(old, dict):
            continue
        pair = (str(old.get("alias") or ""), str(old.get("canonical") or ""))
        main = canonical_rows.get(pair[1])
        if pair in known_pairs or not main or pair[0] in kept_keys:
            continue
        if str(old.get("report_target_date") or "") != str(report.get("target_date") or ""):
            continue
        if str(old.get("canonical_url") or "") != str(main.get("url") or ""):
            continue
        if str(old.get("canonical_sha256") or "") != str(main.get("last_pdf_sha256") or ""):
            continue
        collapsed.append(old)
    if collapsed:
        report["shared_download_aliases"] = sorted(
            collapsed, key=lambda item: (item["canonical"], item["alias"])
        )
    else:
        report.pop("shared_download_aliases", None)
    return report


def _shared_bulletin_coverage(report: dict) -> list[dict]:
    """Preserve proven shared-parish relationships without adding downloads.

    This is a mapping of which parishes *share* a publication, not separate
    evidence that each parish has published a fresh issue this Sunday.
    """
    from .parish_aliases import ALIAS_TO_CANONICAL

    aliases_by_canonical: dict[str, list[str]] = {}
    for alias, canonical in ALIAS_TO_CANONICAL.items():
        aliases_by_canonical.setdefault(canonical, []).append(alias)
    present = {
        str(row.get("parish") or "").strip()
        for row in (report.get("downloaded") or [])
        if isinstance(row, dict) and row.get("parish")
    }
    return [
        {
            "canonical": canonical,
            "shared_with": sorted(aliases_by_canonical[canonical]),
            "basis": "known_shared_bulletin_mapping",
        }
        for canonical in sorted(present)
        if canonical in aliases_by_canonical
    ]


def suppress_unverified_alias_successes(report: dict) -> dict:
    """Do not count an alias as a fresh second copy of a proven-stale file.

    A known alias can appear as a separate 'downloaded' row after a manual
    Send & test. If the canonical parish has a stale dated PDF at the same
    *actual source file*, a second undated download is not proof of freshness.
    Preserve any alias which independently proves a current issue date, and
    record suppression explicitly so the missing bulletin stays actionable.
    """
    from .cloud_urls import gdrive_file_id_from_url
    from .parish_aliases import canonical_key

    target_raw = str(report.get("target_date") or "")
    try:
        target = date.fromisoformat(target_raw)
    except ValueError:
        return report

    stale = {
        str(row.get("parish") or ""): row
        for row in (report.get("stale_rejected") or [])
        if isinstance(row, dict) and row.get("parish")
    }
    kept = []
    suppressed = []
    for row in report.get("downloaded") or []:
        if not isinstance(row, dict):
            continue
        alias = str(row.get("parish") or "")
        canonical = canonical_key(alias)
        stale_row = stale.get(canonical) if canonical != alias else None
        if not stale_row:
            kept.append(row)
            continue
        url = str(row.get("url") or "")
        stale_url = str(stale_row.get("url") or "")
        file_id = gdrive_file_id_from_url(url)
        stale_id = gdrive_file_id_from_url(stale_url)
        same_document = (
            bool(file_id and file_id == stale_id)
            or bool(url and url == stale_url)
        )
        if not same_document:
            kept.append(row)
            continue
        from .bulletin_freshness import extract_bulletin_date, verdict_for_extracted_date

        candidate_date = None
        raw_date = row.get("bulletin_date")
        if isinstance(raw_date, str):
            try:
                candidate_date = date.fromisoformat(raw_date)
            except ValueError:
                pass
        candidate_date = candidate_date or extract_bulletin_date(url)
        if (
            candidate_date is not None
            and verdict_for_extracted_date(candidate_date, target).status == "fresh"
        ):
            # A verified current issue needs individual review rather than
            # being hidden under an older canonical result.
            kept.append(row)
            continue
        suppressed.append({
            "alias": alias,
            "canonical": canonical,
            "reason": "same_source_as_proven_stale_canonical_no_fresh_issue_date",
            "url": url,
        })
    report["downloaded"] = kept
    if suppressed:
        report["alias_conflicts"] = suppressed
    else:
        report.pop("alias_conflicts", None)
    return report


def reconcile_report_with_recipes(report: dict, parishes_dir: Path | None = None) -> dict:
    """
    Drop stale problem rows that recipes or harvest results have already resolved.

    - Parishes in ``downloaded`` are removed from ``failed`` / ``html_links``.
    - Parishes with inactive/dead recipes move from ``failed`` to ``skipped``.
    """
    if not isinstance(report, dict):
        return report

    parishes_dir = parishes_dir or PARISHES_DIR
    downloaded_keys = {
        str(item.get("parish") or "").strip()
        for item in (report.get("downloaded") or [])
        if isinstance(item, dict) and item.get("parish")
    }

    kept_failed: list[dict] = []
    moved_skipped: list[dict] = []
    skipped = [
        item for item in (report.get("skipped") or [])
        if isinstance(item, dict)
    ]
    skipped_keys = {
        str(item.get("parish") or "").strip()
        for item in skipped
        if item.get("parish")
    }

    for item in report.get("failed") or []:
        if not isinstance(item, dict):
            continue
        key = str(item.get("parish") or "").strip()
        if not key:
            continue
        if key in downloaded_keys:
            continue

        meta = _load_recipe_meta_for_key(key, parishes_dir)
        if _recipe_is_inactive(meta):
            if key not in skipped_keys:
                moved_skipped.append({
                    "parish": key,
                    "display_name": (
                        item.get("display_name")
                        or meta.get("display_name")
                        or key
                    ),
                    "url": item.get("url") or meta.get("start_url") or "",
                    "reason": str(
                        meta.get("reason")
                        or meta.get("dead_reason")
                        or meta.get("inactive_reason")
                        or "Marked inactive"
                    ).strip(),
                })
                skipped_keys.add(key)
            continue

        kept_failed.append(item)

    report["failed"] = kept_failed

    html_links = [
        item for item in (report.get("html_links") or [])
        if isinstance(item, dict)
        and str(item.get("parish") or "").strip() not in downloaded_keys
    ]
    report["html_links"] = html_links
    report["stale_rejected"] = [
        item for item in (report.get("stale_rejected") or [])
        if isinstance(item, dict)
        and str(item.get("parish") or "").strip() not in downloaded_keys
    ]
    report["skipped"] = skipped + moved_skipped
    suppress_unverified_alias_successes(report)
    _recompute_summary(report)
    return report


def _bulletin_date_fields(
    url: str,
    *,
    error: str | None = None,
    diagnosis: dict | None = None,
    pdf_path: Path | None = None,
    target: date | None = None,
) -> dict[str, str]:
    """ISO + UK bulletin date from diagnosis, the URL, or the PDF heading. Never invent."""
    iso = ""
    if isinstance(diagnosis, dict):
        raw = str(diagnosis.get("bulletin_date") or "").strip()
        if raw and raw != "unknown":
            iso = raw
    if not iso and error:
        match = re.search(r"bulletin date (\d{4}-\d{2}-\d{2})", str(error))
        if match:
            iso = match.group(1)
    pdf_file = Path(pdf_path) if pdf_path is not None else None
    has_pdf = pdf_file is not None and pdf_file.is_file()
    pdf_front_outside = False
    if not iso and has_pdf:
        from .bulletin_freshness import heading_date_in_pdf

        extracted = heading_date_in_pdf(pdf_file, target=target, url=url or None)
        if (
            extracted is not None
            and target is not None
            and extracted > target + timedelta(days=14)
        ):
            # 07/12/2026 Dunboyne: a "13 February 2027" notice became the
            # issue date of the 06/12 paper and it was refused as next
            # year's. A date weeks ahead of the harvest is not an issue date.
            extracted = None
        if extracted is not None:
            iso = extracted.isoformat()
        elif target is not None:
            from .bulletin_freshness import issue_date_from_pages, read_pdf_page_texts

            _found, way = issue_date_from_pages(
                read_pdf_page_texts(pdf_file), target, url=url or None
            )
            if _found is not None:
                iso = _found.isoformat()
            pdf_front_outside = way == "front_outside"
    if not iso and url:
        from .bulletin_freshness import extract_bulletin_date, week_window

        extracted = extract_bulletin_date(url)
        if (
            extracted is not None
            and pdf_front_outside
            and target is not None
        ):
            week_start, week_end = week_window(target)
            # Front page is dated outside this week. Keep an in-week
            # filename only when the shared reader already did (leftover
            # older than last Sunday). Do not stamp this Sunday.
            if week_start <= extracted <= week_end:
                extracted = None
        if extracted is not None:
            iso = extracted.isoformat()
    if not iso:
        return {}
    if target is not None and url:
        # A range bulletin ("4th-12th Dec", "6 & 13 December") is dated by
        # the Sunday it covers, not its last day (07/12/2026, Kincasslagh).
        from .bulletin_freshness import range_covering_target

        try:
            parsed_iso = date.fromisoformat(iso)
        except ValueError:
            parsed_iso = None
        if (
            parsed_iso is not None
            and target < parsed_iso <= target + timedelta(days=14)
            and range_covering_target(url, target)
        ):
            iso = target.isoformat()
    from .utils import format_uk_date

    return {"bulletin_date": iso, "bulletin_date_uk": format_uk_date(iso)}


def generate_report(
    results: list["FetchResult"],
    raw_dir: Path,
    current_dir: Path,
    report_json: Path,
    report_txt: Path,
    target: date,
    full_run: bool = False,
) -> dict:
    """
    Move downloaded PDFs from raw_dir to current_dir, write report files.

    Returns a summary dict with keys: downloaded, html_links, skipped, failed.
    """
    current_dir.mkdir(parents=True, exist_ok=True)

    # Purge stale PDFs from previous runs so the mega PDF only contains
    # this week's bulletins (fixes "mega PDF includes all previous weeks").
    for stale in current_dir.glob("*.pdf"):
        try:
            stale.unlink()
        except OSError:
            pass
    stale_dir = _stale_dir_for_current(current_dir)
    stale_dir.mkdir(parents=True, exist_ok=True)
    for old_stale in stale_dir.glob("*.pdf"):
        try:
            old_stale.unlink()
        except OSError:
            pass

    downloaded: list[dict] = []
    html_links: list[dict] = []
    skipped: list[dict] = []
    failed: list[dict] = []
    stale_rejected: list[dict] = []

    # Wrong-copy guard (08/12/2026): never publish one parish's file under another's name
    # unless both declare shared_bulletin_with (see harvester/shared_bulletins.py).
    try:
        from .shared_bulletins import reject_wrong_copies

        other_rows: dict = {}
        status_path = Path(__file__).resolve().parent.parent / "parishes" / "parish_status.json"
        if status_path.is_file():
            other_rows = (json.loads(status_path.read_text(encoding="utf-8")) or {}).get("parishes") or {}
        wrong_copies = reject_wrong_copies(results, target, other_rows)
    except Exception:  # the guard must never stop a harvest
        wrong_copies = {}
    # Identity guard (08/12/2026): refuse a file whose masthead is ANOTHER parish of the
    # diocese and that never names this one; warn when the own name is missing. Refusals
    # go through the same "failed" quarantine as wrong copies and are logged.
    identity_warnings: dict[str, str] = {}
    try:
        from .parish_identity import guard_results

        identity_refusals, identity_warnings = guard_results(results, target)
        for key, reason in identity_refusals.items():
            wrong_copies.setdefault(key, reason)
    except Exception:  # the guard must never stop a harvest
        identity_warnings = {}

    for r in results:
        if r.key in wrong_copies:
            failed.append({
                "parish": r.key,
                "display_name": r.display_name,
                "url": r.url,
                "error": wrong_copies[r.key],
            })
            continue
        if r.is_stale:
            kept = _copy_harvested_pdf(r, stale_dir)
            stale_rejected.append({
                "parish": r.key,
                "display_name": r.display_name,
                "url": r.url,
                "reason": r.stale_reason,
                "retry_strategy": r.retry_strategy,
                "error": r.error,
                **({"file": kept.name} if kept else {}),
                **_bulletin_date_fields(
                    r.url,
                    error=r.error,
                    diagnosis=r.diagnosis if isinstance(getattr(r, "diagnosis", None), dict) else None,
                ),
            })
            continue
        error_reason = (
            _pdf_error_page_reason(r.file_path)
            if r.status == "ok" and r.file_path and r.file_path.exists()
            else None
        )
        if error_reason:
            failed.append({
                "parish": r.key,
                "display_name": r.display_name,
                "url": r.url,
                "error": error_reason,
            })
        elif r.status == "ok" and r.file_path and r.file_path.exists():
            dest = _copy_harvested_pdf(r, current_dir)
            entry = {
                "parish": r.key,
                "display_name": r.display_name,
                "url": r.url,
                "file": dest.name if dest else f"{r.key}.pdf",
                "file_type": r.file_type,
                **_bulletin_date_fields(r.url, pdf_path=r.file_path, target=target),
                **_file_evidence(dest or r.file_path, target),
                **_second_look_note(r),
            }
            _keep_fingerprint(entry, r)
            downloaded.append(entry)
        elif r.status == "html_link":
            html_links.append({
                "parish": r.key,
                "display_name": r.display_name,
                "url": r.url,
            })
        elif r.status == "skipped":
            skipped.append({
                "parish": r.key,
                "display_name": r.display_name,
                "url": r.url,
                "reason": r.error,
            })
        else:
            failed.append({
                "parish": r.key,
                "display_name": r.display_name,
                "url": r.url,
                "error": _failure_text(r),
                **({"diagnosis": r.diagnosis} if getattr(r, "diagnosis", None) else {}),
            })

    report = {
        "target_date": str(target),
        "summary": {
            "downloaded": len(downloaded),
            "html_links": len(html_links),
            "skipped": len(skipped),
            "failed": len(failed),
            "stale_rejected": len(stale_rejected),
        },
        "downloaded": downloaded,
        "html_links": html_links,
        "skipped": skipped,
        "failed": failed,
        "stale_rejected": stale_rejected,
        **({"identity_warnings": [{"parish": k, "warning": v} for k, v in sorted(identity_warnings.items())]}
           if identity_warnings else {}),
    }

    reconcile_report_with_recipes(report)
    if full_run:
        # keep_this_week asks for proof only after an all-dioceses run has
        # tried a parish this week. Kept beside the rows, not in them, so the
        # referees that rebuild a row cannot drop it.
        report["full_run_weeks"] = {r.key: str(target) for r in results}
    # The human-readable report must agree with the deduplicated JSON; the
    # old local bucket variables predated reconciliation and overcounted OK.
    downloaded = report["downloaded"]
    html_links = report["html_links"]
    skipped = report["skipped"]
    failed = report["failed"]
    stale_rejected = report["stale_rejected"]

    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = [
        f"Parish Bulletin Harvest Report — {target}",
        "=" * 50,
        f"Downloaded : {len(downloaded)}",
        f"HTML links : {len(html_links)}",
        f"Skipped    : {len(skipped)}",
        f"Failed     : {len(failed)}",
        f"Stale rej. : {len(stale_rejected)}",
        "",
    ]
    if downloaded:
        lines += ["Downloaded bulletins:", ""]
        for d in downloaded:
            lines.append(f"  ✅ {d['display_name']} — {d['file']}")
        lines.append("")
    if html_links:
        lines += ["HTML-only parishes (clickable links in mega PDF):", ""]
        for h in html_links:
            lines.append(f"  🔗 {h['display_name']} — {h['url']}")
        lines.append("")
    if skipped:
        lines += ["Skipped parishes:", ""]
        for s in skipped:
            lines.append(f"  ⏭️  {s['display_name']} — {s['reason']}")
        lines.append("")
    if stale_rejected:
        lines += ["Stale bulletins rejected from mega PDF:", ""]
        for s in stale_rejected:
            lines.append(
                f"  🕐 {s['display_name']} — {s['error']} "
                f"(retry: {s['retry_strategy']})"
            )
        lines.append("")
    if failed:
        lines += ["Failed parishes:", ""]
        for f_item in failed:
            lines.append(f"  ❌ {f_item['display_name']} — {f_item['error']}")
        lines.append("")

    report_txt.write_text("\n".join(lines), encoding="utf-8")

    return report


def _second_look_note(r: "FetchResult") -> dict:
    """What a re-run kept, replaced or gained, and why (keep_this_week)."""
    diag = r.diagnosis if isinstance(getattr(r, "diagnosis", None), dict) else {}
    if diag.get("rule"):
        return {"second_look": f"rule {diag['rule']}: {diag.get('why', '')}; not taken: {diag.get('refused_url', '')}"}
    return {"second_look": diag["second_look"]} if diag.get("second_look") else {}


def _keep_fingerprint(entry: dict, r: "FetchResult") -> None:
    """A kept published copy reports the fingerprint of the accepted download."""
    diag = r.diagnosis if isinstance(getattr(r, "diagnosis", None), dict) else {}
    evidence = diag.get("kept_evidence")
    if evidence:
        entry.pop("last_pdf_text_sha256", None)
        entry.update(evidence)
    if diag.get("source") == "also_for_this_sunday" and diag.get("printed"):
        # The date on its front is known. Read again for the new Sunday, Inver's "no newsletter until 10th January"
        # became its date and it was refused as next year's (rehearsal of 23/12/2026).
        from .utils import format_uk_date

        entry.update(bulletin_date=diag["printed"], bulletin_date_uk=format_uk_date(diag["printed"]))


def _failure_text(r: "FetchResult") -> str:
    """A failed row must never have an empty reason (Kildare, 20/12/2026)."""
    if r.error:
        return r.error
    if r.status == "ok":
        return (f"Download reported success but the file was not there when the report "
                f"was written ({r.file_path or 'no file path'})")
    return f"Harvest ended with status '{r.status}' and gave no reason"


def _result_to_report_entry(
    r: "FetchResult", current_dir: Path, target: date | None = None
) -> tuple[str, dict | None]:
    """Map one FetchResult to (bucket, entry) where bucket is a report section key."""
    if r.is_stale:
        kept = _copy_harvested_pdf(r, _stale_dir_for_current(current_dir))
        return "stale_rejected", {
            "parish": r.key,
            "display_name": r.display_name,
            "url": r.url,
            "reason": r.stale_reason,
            "retry_strategy": r.retry_strategy,
            "error": r.error,
            **({"file": kept.name} if kept else {}),
            **_bulletin_date_fields(
                r.url,
                error=r.error,
                diagnosis=r.diagnosis if isinstance(getattr(r, "diagnosis", None), dict) else None,
            ),
        }
    if r.status == "ok" and r.file_path and r.file_path.exists():
        error_reason = _pdf_error_page_reason(r.file_path)
        if error_reason:
            return "failed", {
                "parish": r.key,
                "display_name": r.display_name,
                "url": r.url,
                "error": error_reason,
            }
        dest = _copy_harvested_pdf(r, current_dir)
        entry = {
            "parish": r.key,
            "display_name": r.display_name,
            "url": r.url,
            "file": dest.name if dest else f"{r.key}.pdf",
            "file_type": r.file_type,
            **_bulletin_date_fields(r.url, pdf_path=r.file_path, target=target),
            **_file_evidence(dest or r.file_path, target),
        }
        _keep_fingerprint(entry, r)
        diag = r.diagnosis if isinstance(getattr(r, "diagnosis", None), dict) else {}
        if diag.get("recovery") == "site_discovery":
            # Stitch writes this into parishes/site_patterns.json so the Brain
            # remembers how the bulletin was found (scripts/remember_discoveries.py).
            entry["discovery"] = {
                "how": diag.get("discovery_source") or "",
                "page": diag.get("discovery_page") or "",
                "date": diag.get("discovery_date") or "",
                "kind": diag.get("discovery_kind") or "",
            }
        return "downloaded", entry
    if r.status == "html_link":
        return "html_links", {
            "parish": r.key,
            "display_name": r.display_name,
            "url": r.url,
        }
    if r.status == "skipped":
        return "skipped", {
            "parish": r.key,
            "display_name": r.display_name,
            "url": r.url,
            "reason": r.error,
        }
    return "failed", {
        "parish": r.key,
        "display_name": r.display_name,
        "url": r.url,
        "error": _failure_text(r),
    }


def _remove_parish_from_sections(report: dict, parish_key: str) -> None:
    key = (parish_key or "").strip()
    if not key:
        return
    for section in ("downloaded", "html_links", "skipped", "failed", "stale_rejected"):
        items = report.get(section)
        if not isinstance(items, list):
            continue
        report[section] = [item for item in items if item.get("parish") != key]


def _recompute_summary(report: dict) -> None:
    collapse_proven_shared_downloads(report)
    report["shared_bulletin_coverage"] = _shared_bulletin_coverage(report)
    # The PDF stitcher never includes is_alias_key entries. Flag any
    # alias-only download for canonical recovery rather than presenting a
    # 'downloaded' count as proof it appears in the mega PDF.
    from .parish_aliases import canonical_key

    present = {
        str(row.get("parish") or "").strip()
        for row in (report.get("downloaded") or [])
        if isinstance(row, dict) and row.get("parish")
    }
    report["alias_downloads_without_canonical"] = [
        {"alias": alias, "canonical": canonical_key(alias)}
        for alias in sorted(present)
        if canonical_key(alias) != alias and canonical_key(alias) not in present
    ]
    report["summary"] = {
        "downloaded": len(report.get("downloaded") or []),
        "html_links": len(report.get("html_links") or []),
        "skipped": len(report.get("skipped") or []),
        "failed": len(report.get("failed") or []),
        "stale_rejected": len(report.get("stale_rejected") or []),
    }


def merge_diocese_reports(reports: list[dict]) -> dict:
    """Union parish rows from per-diocese harvest reports into one report.

    Later reports win when the same parish key appears twice. Used by the S1
    stitch job so four parallel diocese runs become one ``Bulletins/report.json``.
    """
    out: dict = {
        "target_date": "",
        "downloaded": [],
        "html_links": [],
        "skipped": [],
        "failed": [],
        "stale_rejected": [],
    }
    for src in reports:
        if not isinstance(src, dict):
            continue
        src_date = str(src.get("target_date") or "").strip()
        if src_date and (not out["target_date"] or src_date > str(out["target_date"])):
            out["target_date"] = src_date
        if src.get("full_run_weeks"):
            out.setdefault("full_run_weeks", {}).update(src["full_run_weeks"])
        keys: list[str] = []
        for section in ("downloaded", "html_links", "skipped", "failed", "stale_rejected"):
            for item in src.get(section) or []:
                if isinstance(item, dict) and item.get("parish"):
                    keys.append(str(item["parish"]))
        for key in keys:
            _remove_parish_from_sections(out, key)
        for section in ("downloaded", "html_links", "skipped", "failed", "stale_rejected"):
            if not isinstance(out.get(section), list):
                out[section] = []
            for item in src.get(section) or []:
                if isinstance(item, dict) and item.get("parish"):
                    out[section].append(item)
        if src.get("last_patched_at"):
            stamps = [
                v
                for v in (out.get("last_patched_at"), src.get("last_patched_at"))
                if isinstance(v, str) and v
            ]
            if stamps:
                out["last_patched_at"] = max(stamps)
    suppress_unverified_alias_successes(out)
    _recompute_summary(out)
    return out


def _saved_copies(current_dir: Path, key: str) -> list[Path]:
    """This parish's saved copies of the week. None at all when the published one was taken down as a wrong paper."""
    from .keep_this_week import taken_down

    docs = current_dir.parent.parent / "docs" / "parishes"
    published = [p for p in sorted(docs.glob(f"*/{key}.pdf")) if p.is_file()] if docs.is_dir() else []
    if any(taken_down(p) for p in published):
        return []
    return [p for p in (current_dir / f"{key}.pdf", _proof_pdf_path(current_dir, key)) if p.is_file()] + published


def _same_file_as(entry: dict, copies: list[Path]) -> Path | None:
    from .bulletin_freshness import pdf_sha256, pdf_text_sha256

    for path in copies:
        if entry.get("last_pdf_sha256") and pdf_sha256(path) == entry["last_pdf_sha256"]:
            return path
        if entry.get("last_pdf_text_sha256") and pdf_text_sha256(path) == entry["last_pdf_text_sha256"]:
            return path
    return None


def _copy_dated_this_week(entry: dict, copies: list[Path], target: date) -> Path | None:
    """A saved copy that proves itself to be *target*'s newsletter.

    Fallback when no copy matches the recorded fingerprint (copies get
    compressed and re-saved; 04/12/2026 Swords, Crumlin, Marino, Shankill,
    Ayrfield, Aughrim St, Derrygonnelly, Lisnaskea and Dundrum lost their
    29/11 newsletter once the 06/12 one was posted midweek). Accepted:
      - a copy whose own front page or heading date is in *target*'s week;
      - for a newsletter with no printed date at all, the published copy
        (docs/parishes/…) when the accepted file's own address is dated in
        *target*'s week.
    Published copies are tried first.
    """
    from .bulletin_freshness import (
        extract_bulletin_date,
        front_page_issue_date,
        pdf_body_heading_verdict,
        read_pdf_page_texts,
        week_window,
    )

    start, end = week_window(target)
    ordered = sorted(copies, key=lambda p: 0 if "docs" in p.parts else 1)
    undated_published: Path | None = None
    for path in ordered:
        try:
            pages = read_pdf_page_texts(path, max_pages=1)
            front = front_page_issue_date(pages[0] if pages else "", target)
            if front is not None:
                if start <= front <= end:
                    return path
                continue
            verdict = pdf_body_heading_verdict(path, target)
        except Exception:  # noqa: BLE001 — an unreadable copy is just not proof
            continue
        if verdict is not None:
            if verdict.status == "fresh":
                return path
            continue
        if undated_published is None and "docs" in path.parts:
            undated_published = path
    if undated_published is not None:
        url_date = extract_bulletin_date(str(entry.get("url") or ""))
        if url_date is not None and start <= url_date <= end:
            return undated_published
    return None


def keep_this_weeks_downloads(
    results: list,
    report_path: Path,
    target: date,
    current_dir: Path,
) -> list[str]:
    """A re-harvest later in the week must not lose a newsletter already found
    for the same Sunday (03/12/2026: Wednesday re-harvests of Clogher, Ossory,
    Ardagh and Ferns turned 12 of Sunday's found parishes into failed or stale,
    because the site had since posted the next issue, changed its listing or
    timed out).

    For each result that is not ``ok``, when the existing report already has
    that parish in ``downloaded`` for *target* and the saved proof copy
    ``Bulletins/<key>.pdf`` is byte-for-byte that file (sha256 on record),
    the result is replaced in place by an ``ok`` result for the saved file.
    The saved copy may be ``Bulletins/current/<key>.pdf``, the proof copy
    ``Bulletins/<key>.pdf`` or the published ``docs/parishes/*/<key>.pdf``;
    it must match the recorded file or text fingerprint.
    Returns the keys kept.
    """
    from .fetcher import FetchResult
    from .keep_this_week import kept_evidence

    try:
        report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(report, dict) or str(report.get("target_date") or "") != target.isoformat():
        return []
    earlier = {
        str(e.get("parish") or ""): e
        for e in report.get("downloaded") or []
        if isinstance(e, dict) and str(e.get("last_pdf_week") or "") == target.isoformat()
        and e.get("last_pdf_sha256")
    }
    kept: list[str] = []
    for i, r in enumerate(results):
        if (r.status == "ok" and not r.is_stale) or r.key not in earlier:
            continue
        entry = earlier[r.key]
        copies = _saved_copies(Path(current_dir), r.key)
        proof = _same_file_as(entry, copies) or _copy_dated_this_week(entry, copies, target)
        if proof is None:
            continue
        results[i] = FetchResult(
            key=r.key,
            display_name=r.display_name or str(entry.get("display_name") or r.key),
            status="ok",
            url=str(entry.get("url") or r.url),
            file_path=proof,
            file_type=str(entry.get("file_type") or "pdf"),
            diagnosis={
                "kept_from_earlier_run": True,
                "this_run_error": (r.error or r.stale_reason or "")[:300],
                "kept_evidence": kept_evidence(entry, target.isoformat()),
            },
        )
        kept.append(r.key)
    return kept


def merge_single_parish_report(base: dict, mine: dict, parish_key: str) -> dict:
    """Return *base* report with only *parish_key*'s entry taken from *mine*.

    Companion of ``parish_status.merge_single_parish_status`` for overlapping
    single-parish harvest runs: the later run must not wipe the earlier run's
    bucket entry.
    """
    key = str(parish_key or "").strip()
    return merge_parish_report_rows(base, mine, {key} if key else set())


def merge_parish_report_rows(base: dict, mine: dict, parish_keys) -> dict:
    """Return *base* report with only *parish_keys* entries taken from *mine*.

    One-diocese harvest runs rebase onto main and must not erase the rows
    other dioceses pushed in the meantime (Derry/Down wiped 28/09/2026).
    """
    keys = {str(k or "").strip() for k in (parish_keys or ())} - {""}
    out = json.loads(json.dumps(base)) if isinstance(base, dict) else {}
    src = mine if isinstance(mine, dict) else {}
    for section in ("downloaded", "html_links", "skipped", "failed", "stale_rejected"):
        if not isinstance(out.get(section), list):
            out[section] = []
    for key in sorted(keys):
        _remove_parish_from_sections(out, key)
    if keys:
        for section in ("downloaded", "html_links", "skipped", "failed", "stale_rejected"):
            for item in src.get(section) or []:
                if isinstance(item, dict) and item.get("parish") in keys:
                    out[section].append(item)
    if src.get("target_date"):
        out["target_date"] = src["target_date"]
    stamps = [
        v for v in (out.get("last_patched_at"), src.get("last_patched_at"))
        if isinstance(v, str) and v
    ]
    if stamps:
        out["last_patched_at"] = max(stamps)
    suppress_unverified_alias_successes(out)
    _recompute_summary(out)
    return out


def patch_report_for_parishes(
    results: list["FetchResult"],
    report_json: Path,
    report_txt: Path,
    target: date,
    *,
    current_dir: Path,
) -> dict | None:
    """
    Merge one or more parish results into an existing report.json.

    Used by instant single-parish rebuilds so the Problems tab and GitHub
    report reflect the latest harvest attempt without a full diocese run.
    """
    if not results:
        return None

    if report_json.exists():
        try:
            report = json.loads(report_json.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            report = None
    else:
        report = None

    if not isinstance(report, dict):
        report = {
            "target_date": str(target),
            "summary": {
                "downloaded": 0,
                "html_links": 0,
                "skipped": 0,
                "failed": 0,
                "stale_rejected": 0,
            },
            "downloaded": [],
            "html_links": [],
            "skipped": [],
            "failed": [],
            "stale_rejected": [],
        }

    report["target_date"] = str(target)
    tested_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    report["last_patched_at"] = tested_at

    for r in results:
        _remove_parish_from_sections(report, r.key)
        bucket, entry = _result_to_report_entry(r, current_dir, target)
        if entry is None:
            continue
        entry["last_tested_at"] = tested_at
        section = report.setdefault(bucket, [])
        if isinstance(section, list):
            section.append(entry)

    _recompute_summary(report)
    reconcile_report_with_recipes(report)
    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = [
        f"Parish Bulletin Harvest Report — {target}",
        "=" * 50,
        f"Downloaded : {report['summary']['downloaded']}",
        f"HTML links : {report['summary']['html_links']}",
        f"Skipped    : {report['summary']['skipped']}",
        f"Failed     : {report['summary']['failed']}",
        f"Stale rej. : {report['summary']['stale_rejected']}",
        "",
    ]
    for label, key, icon in (
        ("Downloaded bulletins", "downloaded", "✅"),
        ("HTML-only parishes", "html_links", "🔗"),
        ("Skipped parishes", "skipped", "⏭️"),
        ("Failed parishes", "failed", "❌"),
        ("Stale bulletins rejected", "stale_rejected", "🕐"),
    ):
        items = report.get(key) or []
        if not items:
            continue
        lines.append(f"{label}:")
        lines.append("")
        for item in items:
            name = item.get("display_name") or item.get("parish") or "?"
            if key == "downloaded":
                lines.append(f"  {icon} {name} — {item.get('file', '')}")
            elif key == "failed":
                lines.append(f"  {icon} {name} — {item.get('error', '')}")
            else:
                lines.append(f"  {icon} {name} — {item.get('url', item.get('reason', ''))}")
        lines.append("")

    report_txt.write_text("\n".join(lines), encoding="utf-8")
    return report
