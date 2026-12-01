"""S1 stitch: merge per-diocese harvest slices into one report + parish_status."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from datetime import date

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from harvester.bulletin_freshness import (  # noqa: E402
    build_mega_stitch_results,
    reclassify_stale_downloaded_in_report,
)
from harvester.parish_status import write_parish_status  # noqa: E402
from harvester.report import merge_diocese_reports  # noqa: E402
from harvester.report_quality import (reject_directory_downloads, reject_duplicate_page_renders, reject_future_dated_downloads, reject_known_diocesan_admin_downloads)  # noqa: E402
from harvester.stitcher import stitch_mega_pdf  # noqa: E402


def _load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _find_slice_reports(slices_dir: Path) -> list[Path]:
    return sorted(slices_dir.rglob("report.json"))


def _copy_current_pdfs(report_path: Path, dest_current: Path) -> int:
    copied = 0
    current = report_path.parent / "current"
    if not current.is_dir():
        current = report_path.parent
    dest_current.mkdir(parents=True, exist_ok=True)
    for pdf in current.glob("*.pdf"):
        shutil.copy2(pdf, dest_current / pdf.name)
        copied += 1
    return copied


def _merge_consecutive(base: dict, slice_counts: dict, parish_keys: set[str]) -> dict:
    out = {str(k): int(v) for k, v in base.items() if str(k).strip()}
    for key in parish_keys:
        if key in slice_counts:
            try:
                out[key] = int(slice_counts[key])
            except (TypeError, ValueError):
                out[key] = 0
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slices-dir", default="_slices", type=Path)
    parser.add_argument("--report-json", default="Bulletins/report.json", type=Path)
    parser.add_argument("--report-txt", default="Bulletins/report.txt", type=Path)
    parser.add_argument("--current-dir", default="Bulletins/current", type=Path)
    parser.add_argument(
        "--consecutive",
        default="parishes/consecutive_failures.json",
        type=Path,
    )
    parser.add_argument("--mega", action="store_true")
    parser.add_argument("--diocese-mega-dir", type=Path)
    args = parser.parse_args()

    reports: list[dict] = []
    slice_parishes: dict[str, set[str]] = {}
    consecutive = _load_json(args.consecutive)
    copied = 0
    for path in _find_slice_reports(args.slices_dir):
        src = _load_json(path)
        if not src:
            continue
        reports.append(src)
        if args.diocese_mega_dir is not None:
            artifact = path.relative_to(args.slices_dir).parts[0]
            if not artifact.startswith("harvest-slice-"):
                raise ValueError(f"Cannot identify diocese for {path}")
            diocese = artifact.removeprefix("harvest-slice-")
            slice_parishes[diocese] = {
                str(item["parish"])
                for item in src.get("downloaded") or []
                if isinstance(item, dict) and item.get("parish")
            }
        copied += _copy_current_pdfs(path, args.current_dir)
        keys = set()
        for section in ("downloaded", "html_links", "skipped", "failed", "stale_rejected"):
            for item in src.get(section) or []:
                if isinstance(item, dict) and item.get("parish"):
                    keys.add(str(item["parish"]))
        slice_counts = _load_json(path.parent / "consecutive_failures.json")
        if not slice_counts:
            slice_counts = _load_json(path.parent.parent / "parishes" / "consecutive_failures.json")
        consecutive = _merge_consecutive(consecutive, slice_counts, keys)

    if not reports:
        raise SystemExit(f"No report.json files under {args.slices_dir}")

    merged = merge_diocese_reports(reports)
    directory_rejected = reject_directory_downloads(merged)
    if directory_rejected:
        print(f"  ⛔ Directory referee: rejected {directory_rejected} fake HTML bulletin PDFs")
    future_rejected = reject_future_dated_downloads(merged)
    if future_rejected:
        print(f"  🕐 Sunday referee: rejected {future_rejected} next-week bulletins from previous-week mega")
    admin_rejected = reject_known_diocesan_admin_downloads(merged)
    if admin_rejected:
        print(f"  ⛔ Document referee: rejected {admin_rejected} one-off diocesan admin documents")
    duplicate_rejected = reject_duplicate_page_renders(merged)
    if duplicate_rejected:
        print(f"  ⛔ Duplicate referee: rejected {duplicate_rejected} prints of the same site page")
    parts = str(merged.get("target_date") or "").split("-")
    target = (
        date(int(parts[0]), int(parts[1]), int(parts[2]))
        if len(parts) == 3
        else date.today()
    )
    # Referee gate: dated last-week rows must not stay "downloaded" or enter mega.
    stale_moved = reclassify_stale_downloaded_in_report(
        merged, target, current_dir=args.current_dir
    )
    if stale_moved:
        print(
            f"  🕐 Stale referee: moved {len(stale_moved)} downloaded → stale_rejected"
        )

    args.report_json.parent.mkdir(parents=True, exist_ok=True)
    args.report_json.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    summary = merged.get("summary") or {}
    args.report_txt.write_text(
        "Merged diocese harvest\n"
        f"target_date: {merged.get('target_date')}\n"
        f"downloaded: {summary.get('downloaded', 0)}\n"
        f"failed: {summary.get('failed', 0)}\n"
        f"stale_rejected: {summary.get('stale_rejected', 0)}\n"
        f"pdfs_copied: {copied}\n",
        encoding="utf-8",
    )
    args.consecutive.parent.mkdir(parents=True, exist_ok=True)
    args.consecutive.write_text(json.dumps(consecutive, indent=2), encoding="utf-8")
    write_parish_status(report_path=args.report_json)
    if args.mega:
        # Only report "downloaded" PDFs — never every file left on disk.
        stubs = build_mega_stitch_results(merged, args.current_dir, target)
        args.report_json.write_text(json.dumps(merged, indent=2), encoding="utf-8")
        summary = merged.get("summary") or {}
        args.report_txt.write_text(
            "Merged diocese harvest\n"
            f"target_date: {merged.get('target_date')}\n"
            f"downloaded: {summary.get('downloaded', 0)}\n"
            f"failed: {summary.get('failed', 0)}\n"
            f"stale_rejected: {summary.get('stale_rejected', 0)}\n"
            f"pdfs_copied: {copied}\n",
            encoding="utf-8",
        )
        write_parish_status(report_path=args.report_json)
        print(f"  📚 Mega stitch: {len(stubs)} this-week PDF(s) after stale gate")
        stitch_mega_pdf(
            stubs,
            current_dir=args.current_dir,
            bulletins_dir=args.report_json.parent,
            target=target,
            mega_excludes_path=Path("parishes/mega_excludes.json"),
        )
        if args.diocese_mega_dir is not None:
            args.diocese_mega_dir.mkdir(parents=True, exist_ok=True)
            for diocese, keys in sorted(slice_parishes.items()):
                diocese_stubs = [stub for stub in stubs if stub.key in keys]
                if not diocese_stubs:
                    continue
                short = diocese.removesuffix("_diocese")
                contacts = Path("parishes") / f"{diocese}_contacts.json"
                stitch_mega_pdf(
                    diocese_stubs,
                    current_dir=args.current_dir,
                    bulletins_dir=args.report_json.parent,
                    target=target,
                    contacts_path=contacts,
                    mega_excludes_path=Path("parishes/mega_excludes.json"),
                    output_path=args.diocese_mega_dir / f"{short}_mega_bulletin.pdf",
                )
    print(f"Merged {len(reports)} diocese reports → {args.report_json} ({copied} PDFs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
