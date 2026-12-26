"""
main.py — CLI entry point for the Parish Bulletin Harvester v2.

Usage:
    python main.py [--diocese DIOCESE] [--target-date YYYY-MM-DD] [--dry-run]
    python main.py --train "Parish Name" [--diocese DIOCESE]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import shutil
import sys
import time
from datetime import date, datetime
from pathlib import Path

from harvester.config import (
    BULLETINS_DIR,
    CURRENT_DIR,
    PARISHES_DIR,
    RAW_DIR,
    REPORT_JSON,
    REPORT_TXT,
    target_sunday,
)
from harvester.bulletin_freshness import (
    apply_freshness_safety_net,
    reclassify_stale_downloaded_in_report,
)
from harvester.dashboard_generator import generate_dashboard
from harvester.email_notifier import send_harvest_notification
from harvester.fetcher import FetchResult, ParishEntry, fetch_all, parse_evidence_file, print_newsletter_pages
from harvester.harvest_log import (
    log_result,
    print_summary,
    prune_inactive_consecutive_failures,
    update_consecutive_failures,
    update_stale_bulletins,
)
from harvester.manifest_builder import build_manifest
from harvester.priority_queue import prioritise
from harvester.report import generate_report, keep_this_weeks_downloads, patch_report_for_parishes
from harvester.parish_aliases import reject_drive_folder_listing, resolve_harvest_key
from harvester.parish_status import write_parish_status
from harvester.recipe_health import apply_dns_inactive_flags
from harvester.site_builder import run as run_site_builder
from harvester.stitcher import stitch_mega_pdf
from train import run_training


def format_uk_date(iso_date: str) -> str:
    from harvester.utils import format_uk_date as _format_uk_date

    return _format_uk_date(iso_date)


def _silence_playwright_shutdown(
    loop: asyncio.AbstractEventLoop, context: dict
) -> None:
    """Suppress TargetClosedError futures that surface during Playwright shutdown."""
    exc = context.get("exception")
    if exc is not None and type(exc).__name__ == "TargetClosedError":
        return
    loop.default_exception_handler(context)


def _diocese_for_one_parish(
    dioceses: list[str],
    target_key: str,
    parishes_dir: Path,
) -> list[str]:
    """Run a one-parish test in that parish's diocese only.

    The recipe file is visible from every diocese. Repeating the fetch once
    per diocese turned one timeout into a four-hour run (Cloyne and Wexford,
    19/10/2026).
    """
    if not target_key or len(dioceses) <= 1:
        return dioceses
    from harvester.replay import recipe_path_for

    recipe = recipe_path_for(target_key, parishes_dir)
    folder = recipe.parent.name
    if not folder or folder == "recipes":
        return dioceses
    for name in dioceses:
        if name == folder or name.removesuffix("_diocese") == folder:
            return [name]
    return dioceses


def _discover_dioceses(parishes_dir: Path) -> list[str]:
    """Return diocese names from evidence files, Raphoe first.

    Raphoe is the home diocese. The CI job can run long and time out before an
    alphabetical list reaches it, so Raphoe must always be harvested first.
    """
    names = sorted(
        p.stem.replace("_bulletin_urls", "")
        for p in parishes_dir.glob("*_bulletin_urls.txt")
    )
    names.sort(key=lambda n: (0 if "raphoe" in n.lower() else 1, n))
    return names


def _prioritise_entries(
    entries: list[ParishEntry],
    failures_path: Path = Path("parishes/consecutive_failures.json"),
) -> list[ParishEntry]:
    if os.getenv("PARISH_HARVEST_NO_PRIORITY", "").strip() == "1":
        return entries

    ordered_keys = prioritise([entry.key for entry in entries], failures_path=failures_path)
    by_key: dict[str, list[ParishEntry]] = {}
    for entry in entries:
        by_key.setdefault(entry.key, []).append(entry)

    reordered: list[ParishEntry] = []
    for key in ordered_keys:
        bucket = by_key.get(key)
        if bucket:
            reordered.append(bucket.pop(0))
    return reordered


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Parish Bulletin Harvester — evidence-driven downloader."
    )
    parser.add_argument(
        "--diocese",
        default="all",
        help=(
            "Diocese name or 'all' to run every diocese found in parishes/. "
            "(default: all)"
        ),
    )
    parser.add_argument(
        "--target-date",
        default=None,
        metavar="YYYY-MM-DD",
        help="Target Sunday date (default: auto-calculate)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch only; do not move files or stitch mega PDF",
    )
    parser.add_argument(
        "--train",
        default=None,
        metavar="PARISH_NAME",
        help="Interactive training mode: record browser steps for a parish",
    )
    parser.add_argument(
        "--target-parish",
        default=None,
        metavar="PARISH_KEY",
        help=(
            "Instantly rebuild the Mega PDF for a single parish key only. "
            "The fetcher runs only for that parish; all other PDFs are "
            "reused from the existing Bulletins/current/ cache."
        ),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logging.basicConfig(level=logging.WARNING)
    harvest_start = time.monotonic()

    if args.train:
        # Training always targets a single diocese
        diocese = args.diocese if args.diocese != "all" else "derry_diocese"
        try:
            asyncio.run(
                run_training(
                    parish_query=args.train,
                    diocese=diocese,
                    parishes_dir=PARISHES_DIR,
                )
            )
            return 0
        except Exception as exc:
            print(f"💥 Training failed: {exc}", file=sys.stderr)
            return 1

    # Resolve target date
    if args.target_date:
        try:
            target = datetime.strptime(args.target_date, "%Y-%m-%d").date()
        except ValueError:
            print(f"💥 Invalid --target-date format: {args.target_date}", file=sys.stderr)
            return 1
    else:
        target = target_sunday()

    print(f"🗓️  Target date  : {format_uk_date(target.isoformat())}")

    # Determine which dioceses to run
    if args.diocese == "all":
        dioceses = _discover_dioceses(PARISHES_DIR)
        if not dioceses:
            print("💥 No diocese evidence files found in parishes/", file=sys.stderr)
            return 1
        print(f"📋 Dioceses     : {', '.join(dioceses)}")
    else:
        dioceses = [args.diocese]
        print(f"📋 Diocese      : {args.diocese}")

    # Fetch bulletins for all requested dioceses
    all_results = []
    all_entries_by_key: dict[str, ParishEntry] = {}
    # Track results per diocese for per-diocese mega PDFs
    diocese_results: dict[str, list] = {}
    raw_target_parish = (args.target_parish or "").strip().lower()
    target_parish_key = resolve_harvest_key(raw_target_parish)
    if target_parish_key:
        dioceses = _diocese_for_one_parish(dioceses, target_parish_key, PARISHES_DIR)

    if not target_parish_key:
        dns_summary = apply_dns_inactive_flags(parishes_dir=PARISHES_DIR)
        flagged = dns_summary.get("flagged") or []
        if flagged:
            print(
                f"🏥 DNS-dead recipes auto-inactivated ({len(flagged)}): "
                f"{', '.join(flagged)}"
            )

        reactivated = dns_summary.get("reactivated") or []
        if reactivated:
            print(f"🏥 DNS recovered; retrying {', '.join(reactivated)}")

    for diocese in dioceses:
        if len(dioceses) > 1:
            print(f"\n{'═' * 58}")
            print(f"📍 Diocese: {diocese}")
            print('═' * 58)
        try:
            entries = parse_evidence_file(diocese, PARISHES_DIR)
        except FileNotFoundError as exc:
            print(f"💥 {exc}", file=sys.stderr)
            if len(dioceses) == 1:
                return 1
            continue

        # When --target-parish is set, only fetch that one parish.
        if target_parish_key:
            matched = [e for e in entries if e.key == target_parish_key]
            if not matched and raw_target_parish:
                matched = [
                    e
                    for e in entries
                    if (e.display_name or "").strip().lower() == raw_target_parish
                ]
            if not matched:
                # Send & test can push a recipe before the evidence row exists.
                # Prefer a recipe-backed entry over a hard fail that looks refused.
                from harvester.replay import load_recipe, recipe_path_for

                recipe_path = recipe_path_for(target_parish_key, PARISHES_DIR)
                if recipe_path.exists():
                    try:
                        recipe = load_recipe(recipe_path)
                    except Exception:
                        recipe = {}
                    start = str(
                        (recipe or {}).get("start_url")
                        or (recipe or {}).get("example_url")
                        or ""
                    ).strip()
                    display = str(
                        (recipe or {}).get("display_name") or target_parish_key
                    ).strip()
                    matched = [
                        ParishEntry(
                            key=target_parish_key,
                            display_name=display,
                            pattern="F",
                            content_type="pdf",
                            example_url=start,
                            bulletin_page=start,
                            all_urls=[start] if start else [],
                        )
                    ]
                    print(
                        f"⚠️  '{target_parish_key}' missing from evidence — "
                        f"testing recipe at {recipe_path.as_posix()} only.",
                        file=sys.stderr,
                    )
                else:
                    print(
                        f"⚠️  Parish key '{raw_target_parish or target_parish_key}' not found in {diocese}.",
                        file=sys.stderr,
                    )
                    continue
            target_parish_key = matched[0].key
            entries = matched

        # Sunday's second run (harvester/second_run.py): what the first one brought is not asked for again.
        first_part = os.environ.get("HARVEST_FIRST_PART", "").strip()
        if first_part and not target_parish_key:
            from harvester.parish_uploads import scan_uploads, upload_for_week
            from harvester.second_run import still_missing

            missing = still_missing(Path(first_part), target)
            if missing is not None:
                uploads = scan_uploads()
                entries = [entry for entry in entries if entry.key in missing or upload_for_week(uploads, entry.key, target)]
                print(f"🔁 Second run    : {len(entries)} parishes are still without this Sunday's newsletter, only they are asked")

        entries = _prioritise_entries(entries)
        for entry in entries:
            all_entries_by_key[entry.key] = entry
        print(f"⛪ Parishes     : {len(entries)}")
        print("\n── Fetch ───────────────────────────────────────────────────")
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        loop = asyncio.new_event_loop()
        loop.set_exception_handler(_silence_playwright_shutdown)
        asyncio.set_event_loop(loop)
        # Newsletters the parish uploaded itself this week win over the
        # recipe (harvester/parish_uploads.py, GAMEPLAN G1).
        from harvester.parish_uploads import take_uploaded_entries

        entries_to_fetch, upload_results = take_uploaded_entries(entries, target, RAW_DIR)
        try:
            results = (
                loop.run_until_complete(fetch_all(entries_to_fetch, RAW_DIR, target))
                if entries_to_fetch
                else []
            )
        finally:
            loop.close()
        if upload_results:
            # Keep the evidence-file order: the mega PDF follows it.
            order = {e.key: i for i, e in enumerate(entries)}
            results = sorted(
                upload_results + list(results),
                key=lambda r: order.get(r.key, len(order)),
            )
        results = [reject_drive_folder_listing(r) for r in results]
        # A parish with nothing new yet: what the harvest brought home instead may be a rota or a paper of another year.
        from harvester.keep_this_week import refuse_other_documents

        for key, why in refuse_other_documents(results, target).items():
            print(f"  🚫 Not this Sunday's newsletter: {key}: {why}")
        # The parish's own instructions brought nothing: look where its newsletters stood before, and on its own website.
        from harvester.last_look import last_look

        def print_pages(jobs: list) -> set[str]:
            loop = asyncio.new_event_loop()
            loop.set_exception_handler(_silence_playwright_shutdown)
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(asyncio.wait_for(print_newsletter_pages(jobs, target), timeout=600))
            except Exception as exc:  # noqa: BLE001 - a second look must never cost a diocese its harvest
                print(f"  \u26a0\ufe0f  Last look: pages could not be printed: {type(exc).__name__}: {exc}")
                return set()
            finally:
                loop.close()

        if entries_to_fetch and os.environ.get("HARVEST_LAST_LOOK", "1") != "0":
            try:
                for key, why in last_look(results, entries_to_fetch, target, RAW_DIR, print_pages=print_pages).items():
                    print(f"  \U0001f50e Last look: {key}: {why}")
            except Exception as exc:  # noqa: BLE001 - what the parishes' own instructions brought is never lost for it
                print(f"  \u26a0\ufe0f  Last look gave up: {type(exc).__name__}: {exc}")
        if not target_parish_key:
            # A re-run in the same week must never drop a parish that already
            # has this week's newsletter (03/12/2026: a Thursday re-run lost 18).
            from harvester.keep_this_week import keep_this_weeks_good

            kept = keep_this_weeks_good(results, target, RAW_DIR)
            if kept:
                print(f"  📌 Kept this week's newsletter for {len(kept)} parish(es) whose re-run failed or proved nothing: {', '.join(kept)}")
        # In the Christmas break many parishes have one paper for two or three Sundays. Listed by exact file.
        from harvester.keep_this_week import keep_papers_for_this_sunday_too

        def look_again(keys: list[str], sunday) -> list:
            """The same parishes asked for an earlier Sunday: does the page still hand over the paper we have?"""
            loop = asyncio.new_event_loop()
            loop.set_exception_handler(_silence_playwright_shutdown)
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(asyncio.wait_for(  # 23/12/2026: two parishes took 17 minutes
                    fetch_all([e for e in entries if e.key in keys], RAW_DIR / "asked_again", sunday), timeout=600
                ))
            except Exception as exc:  # noqa: BLE001 - a second question must never cost a diocese its harvest
                print(f"  ⚠️  Could not ask again: {type(exc).__name__}: {exc}")
                return []
            finally:
                loop.close()

        again = keep_papers_for_this_sunday_too(results, target, RAW_DIR, look_again=look_again)
        if again:
            print(f"  📌 Nothing newer from {len(again)} parish(es) whose last newsletter gives this Sunday's Masses too:")
            for key, why in again.items():
                print(f"       {key}: {why}")

        ok_count = sum(1 for r in results if r.status == "ok")
        html_count = sum(1 for r in results if r.status == "html_link")
        skipped_count = sum(1 for r in results if r.status == "skipped")
        err_count = sum(1 for r in results if r.status == "error")

        # Log every result to harvest_log.json
        for r in results:
            log_result(r, r.key, r.display_name)

        print(f"  ✅ Downloaded  : {ok_count}")
        print(f"  🔗 HTML links  : {html_count}")
        print(f"  ⏭️  Skipped     : {skipped_count}")
        print(f"  💥 Failed      : {err_count}")

        if err_count:
            print(f"\n  Failed parishes ({err_count}):")
            for i, r in enumerate(
                (r for r in results if r.status == "error"), start=1
            ):
                print(f"  {i:2d}. {r.display_name}")
                print(f"       URL    : {r.url}")
                print(f"       Reason : {r.error}")

        all_results.extend(results)
        diocese_results[diocese] = results

    if args.dry_run:
        print("\n⚠️  --dry-run: stopping after fetch.")
        return 0

    if not all_results:
        print("⚠️  No results to report.", file=sys.stderr)
        return 1

    if not target_parish_key:
        freshness_payload = apply_freshness_safety_net(
            all_results,
            target,
            entries_by_key=all_entries_by_key,
        )
        rejected = freshness_payload.get("rejected_from_mega") or []
        if rejected:
            print("\n── Stale safety net ────────────────────────────────────────")
            print(f"  🕐 Rejected from mega PDF: {len(rejected)}")
            for item in rejected:
                print(
                    f"     {item['display_name']}: retry via {item['retry_strategy']}"
                )
        update_consecutive_failures(all_results)
        prune_inactive_consecutive_failures()
        update_stale_bulletins(all_results, target=target)

    matrix_slice = os.environ.get("HARVEST_MATRIX_SLICE") == "1"

    # Generate combined report (across all dioceses)
    print("\n── Report ──────────────────────────────────────────────────")
    # Use first diocese for contacts lookup when running a single diocese
    primary_diocese = dioceses[0]
    contacts_path = PARISHES_DIR / f"{primary_diocese}_contacts.json"

    if target_parish_key:
        # ── Instant single-parish rebuild ──────────────────────────────
        # Update only the target parish's PDF in current_dir (do NOT purge
        # the other parishes' cached PDFs so they remain in the Mega PDF).
        CURRENT_DIR.mkdir(parents=True, exist_ok=True)
        target_result = next(
            (r for r in all_results if r.key == target_parish_key and r.status == "ok"),
            None,
        )
        if target_result and target_result.file_path and target_result.file_path.exists():
            dest = CURRENT_DIR / target_result.file_path.name
            shutil.copy2(target_result.file_path, dest)
            print(f"  📄 Updated     : {dest.name}")
        else:
            status_r = next((r for r in all_results if r.key == target_parish_key), None)
            reason = getattr(status_r, "error", None) or "unknown"
            print(f"  ⚠️  No PDF downloaded for '{target_parish_key}': {reason}")

        # Load contacts for display name lookup
        contacts: dict = {}
        if contacts_path.exists():
            try:
                contacts = json.loads(contacts_path.read_text(encoding="utf-8"))
            except Exception as exc:
                print(f"  ⚠️  Could not load contacts: {exc}")

        # Build FetchResult stubs for every PDF already in current_dir so
        # the stitcher produces a complete Mega PDF with all parishes.
        stitch_results: list[FetchResult] = []
        for pdf in sorted(CURRENT_DIR.glob("*.pdf")):
            key = pdf.stem
            info = contacts.get(key, {})
            display_name = info.get("display_name") or key.replace("_", " ").title()
            stitch_results.append(
                FetchResult(
                    key=key,
                    display_name=display_name,
                    status="ok",
                    url=info.get("website", ""),
                    file_path=pdf,
                )
            )

        print(
            f"  📚 Stitching   : {len(stitch_results)} parish PDF(s) from cache + new fetch"
        )

        update_consecutive_failures(all_results)
        prune_inactive_consecutive_failures()
        patch_report_for_parishes(
            all_results,
            REPORT_JSON,
            REPORT_TXT,
            target,
            current_dir=CURRENT_DIR,
        )
        print(f"  📄 Report JSON : {REPORT_JSON} (patched for {target_parish_key})")
        print(f"  📄 Report TXT  : {REPORT_TXT}")
    elif args.diocese != "all" and not matrix_slice:
        # One diocese (or a named subset) must MERGE into the existing report.
        # A full rewrite here wiped Raphoe/Derry/etc to "0 of N found" after the
        # Cork-only harvest (Frank 24/09/2026).
        kept = keep_this_weeks_downloads(all_results, REPORT_JSON, target, CURRENT_DIR)
        if kept:
            print(f"  📌 Kept this week's file found by an earlier run: {', '.join(kept)}")
        update_consecutive_failures(all_results)
        prune_inactive_consecutive_failures()
        patch_report_for_parishes(
            all_results,
            REPORT_JSON,
            REPORT_TXT,
            target,
            current_dir=CURRENT_DIR,
        )
        stitch_results = all_results
        print(
            f"  📄 Report JSON : {REPORT_JSON} "
            f"(patched for diocese run: {', '.join(dioceses)})"
        )
        print(f"  📄 Report TXT  : {REPORT_TXT}")
    else:
        # Matrix slices report only their own results. Including the shared
        # report lets another slice overwrite newly fetched parish rows.
        generate_report(
            all_results,
            raw_dir=RAW_DIR,
            current_dir=CURRENT_DIR,
            report_json=REPORT_JSON,
            report_txt=REPORT_TXT,
            target=target,
            # Only the all-dioceses run (one matrix slice per diocese) gets here.
            full_run=True,
        )
        stitch_results = all_results

    if not target_parish_key:
        print(f"  📄 Report JSON : {REPORT_JSON}")
        print(f"  📄 Report TXT  : {REPORT_TXT}")
        # Second gate after PDFs are copied to Bulletins/ — catches cases the
        # in-memory safety net missed (Ardara Sept body under an Oct URL).
        try:
            report_payload = json.loads(REPORT_JSON.read_text(encoding="utf-8"))
            late_rejected = reclassify_stale_downloaded_in_report(
                report_payload,
                target,
                current_dir=CURRENT_DIR,
            )
            if late_rejected:
                REPORT_JSON.write_text(
                    json.dumps(report_payload, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                print("\n── Late stale reclassify ──────────────────────────────────")
                print(f"  🕐 Removed from downloaded: {len(late_rejected)}")
                for item in late_rejected:
                    print(
                        f"     {item.get('display_name') or item.get('key')}: "
                        f"{item.get('reason')}"
                    )
                # Keep stitch list in sync so mega does not include them.
                stale_keys = {
                    str(item.get("key") or "").strip()
                    for item in late_rejected
                    if item.get("key")
                }
                for result in all_results:
                    if result.key in stale_keys and result.status == "ok":
                        result.is_stale = True
                        result.status = "error"
                        result.error = (
                            f"Stale bulletin rejected for mega PDF "
                            f"({result.key})"
                        )
        except Exception as exc:
            print(f"  ⚠️  Late stale reclassify failed (non-fatal): {exc}")

    if not target_parish_key:
        # Do not wait until the all-diocese stitch to block fake bulletins:
        # matrix workers publish their own mega PDFs/status before stitch.
        # A November report previously miscounted 140 directory HTML prints,
        # next-week issues and diocesan safeguarding paperwork as successes.
        from harvester.report_quality import (
            reject_directory_downloads,
            reject_duplicate_page_renders,
            reject_future_dated_downloads,
            reject_known_diocesan_admin_downloads,
        )

        report_payload = json.loads(REPORT_JSON.read_text(encoding="utf-8"))
        original_downloaded = {
            str(row.get("parish") or "")
            for row in report_payload.get("downloaded") or []
            if isinstance(row, dict)
        }
        directory_rejected = reject_directory_downloads(report_payload)
        future_rejected = reject_future_dated_downloads(report_payload)
        admin_rejected = reject_known_diocesan_admin_downloads(report_payload)
        duplicate_rejected = reject_duplicate_page_renders(report_payload)
        total_quality_rejected = directory_rejected + future_rejected + admin_rejected + duplicate_rejected
        if total_quality_rejected:
            surviving = {
                str(row.get("parish") or "")
                for row in report_payload.get("downloaded") or []
                if isinstance(row, dict)
            }
            rejected_keys = original_downloaded - surviving
            REPORT_JSON.write_text(
                json.dumps(report_payload, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            for result in all_results:
                if result.key in rejected_keys and result.status == "ok":
                    result.status = "error"
                    result.is_stale = True
                    result.error = (
                        "Weekly bulletin quality gate: incorrect date, "
                        "diocesan directory, unrelated administrative document "
                        "or the same site page as other parishes"
                    )
            print(
                f"  ⛔ Pre-publication quality gate: excluded {total_quality_rejected} "
                f"false bulletin successes ({directory_rejected} directory, "
                f"{future_rejected} future week, {admin_rejected} admin, "
                f"{duplicate_rejected} duplicate page)"
            )

    print("\n── Parish status ───────────────────────────────────────────")
    skip_status = os.environ.get("HARVEST_SKIP_STATUS", "0").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    try:
        if skip_status:
            print("  ⏭️  Skipped (HARVEST_SKIP_STATUS — stitch job writes the full file)")
        else:
            write_parish_status()
            print("  📄 Wrote       : parishes/parish_status.json")
    except Exception as exc:
        # parishes/parish_status.json is the single source of truth for the
        # Problems tab (see AGENTS.md). A silent failure here would let the
        # Problems tab go stale while the harvest still reports success, so
        # this must be loud and must fail the run rather than continue.
        print(f"::error::Parish status generation failed — parishes/parish_status.json was NOT updated: {exc}")
        raise

    # Generate dashboard
    print("\n── Dashboard ───────────────────────────────────────────────")
    dashboard_path = BULLETINS_DIR / "dashboard.html"
    try:
        generate_dashboard(
            report_path=REPORT_JSON,
            log_path=Path("harvest_log.json"),
            output_path=dashboard_path,
        )
    except Exception as exc:
        print(f"  ⚠️  Dashboard generation failed (non-fatal): {exc}")

    # Stitch mega PDF (opt-in via HARVEST_MEGA_PDF=1 — default is current-week parish PDFs only)
    harvest_mega = os.environ.get("HARVEST_MEGA_PDF", "0").strip().lower() in {"1", "true", "yes"}
    if not target_parish_key and harvest_mega:
        from harvester.week_audit import book_is_blocked, redownload_warnings

        blocked = book_is_blocked(all_results, target)
        for line in redownload_warnings(all_results):
            print(f"  ⚠️  {line}")
        if blocked:
            print("\n── This Sunday was missed ─────────────────────────────────")
            for line in blocked:
                print(f"  ::error::{line}")
            print("  The book was not stitched. Fix the finder, then run this diocese again.")
            return 1
    print("\n── Stitch Mega PDF ─────────────────────────────────────────")
    if target_parish_key:
        print(f"  ⏭️  Skipped (single-parish test for {target_parish_key})")
    elif not harvest_mega:
        print("  ⏭️  Skipped (current-week mode — set HARVEST_MEGA_PDF=1 to enable)")
    else:
        try:
            stitch_mega_pdf(
                stitch_results,
                current_dir=CURRENT_DIR,
                bulletins_dir=BULLETINS_DIR,
                target=target,
                contacts_path=contacts_path if contacts_path.exists() else None,
                mega_excludes_path=PARISHES_DIR / "mega_excludes.json",
            )
        except Exception as exc:
            print(f"  ⚠️  Mega PDF generation failed (non-fatal): {exc}")

    # Stitch per-diocese mega PDFs (opt-in only)
    if harvest_mega and not target_parish_key and diocese_results:
        print("\n── Per-Diocese Mega PDFs ───────────────────────────────────")
        mega_pdf_dir = Path("mega_pdf")
        mega_pdf_dir.mkdir(exist_ok=True)
        for d_name, d_results in sorted(diocese_results.items()):
            # Normalise diocese name for the output filename
            # (e.g. 'derry_diocese' → 'derry', 'down_and_connor' unchanged)
            short = d_name.removesuffix("_diocese")
            diocese_pdf = mega_pdf_dir / f"{short}_mega_bulletin.pdf"
            d_contacts = PARISHES_DIR / f"{d_name}_contacts.json"
            try:
                stitch_mega_pdf(
                    d_results,
                    current_dir=CURRENT_DIR,
                    bulletins_dir=BULLETINS_DIR,
                    target=target,
                    contacts_path=d_contacts if d_contacts.exists() else None,
                    mega_excludes_path=PARISHES_DIR / "mega_excludes.json",
                    output_path=diocese_pdf,
                )
                print(f"  📖 {short} mega PDF : {diocese_pdf}")
                if harvest_mega:
                    # Matrix diocese jobs upload these files as stitch inputs.
                    # Keep them until the downstream stitch job has merged all
                    # slices; standalone runs retain the historical cleanup.
                    keep_for_stitch = os.environ.get(
                        "HARVEST_KEEP_CURRENT_PDFS", "0"
                    ).strip().lower() in {"1", "true", "yes"}
                    if keep_for_stitch:
                        print(f"  📦 Keeping parish PDFs for stitch artifact: {short}")
                    else:
                        deleted = 0
                        for result in d_results:
                            if result.status != "ok" or not result.file_path:
                                continue
                            for candidate in (
                                CURRENT_DIR / result.file_path.name,
                                RAW_DIR / result.file_path.name,
                            ):
                                try:
                                    if candidate.exists():
                                        candidate.unlink()
                                        deleted += 1
                                except OSError:
                                    pass
                        if deleted:
                            print(f"  🗑️  Deleted {deleted} single PDF file(s) for {short}")
            except Exception as exc:
                print(f"  ⚠️  {short} mega PDF failed (non-fatal): {exc}")

    print("\n── Manifest ────────────────────────────────────────────────")
    try:
        build_manifest(
            report_path=REPORT_JSON,
            dioceses_in_run=sorted(diocese_results.keys()),
            output_path=Path("docs") / "manifest.json",
        )
        run_site_builder(report_path=REPORT_JSON, docs_dir=Path("docs"))
        print("  📄 Wrote       : docs/manifest.json")
        print("  🌐 Wrote       : docs/dioceses/*/index.html and docs/index.html")
    except Exception as exc:
        print(f"  ⚠️  Manifest generation failed (non-fatal): {exc}")

    # Print harvest log summary
    print_summary()

    # Send email notification
    print("\n── Notification ────────────────────────────────────────────")
    send_harvest_notification(REPORT_JSON, duration_seconds=time.monotonic() - harvest_start)

    return 0


if __name__ == "__main__":
    sys.exit(main())
