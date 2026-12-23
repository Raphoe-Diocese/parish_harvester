"""Keep newly generated harvest outputs when git rebase/merge hits conflicts.

Binary mega PDFs cannot be auto-merged. Generated diocese HTML and harvest
JSON often cannot either (content or add/add). This helper prefers the files
this harvest just produced, then continues.

Covered paths (this harvest wins):

* ``mega_pdf/*.pdf`` and ``docs/mega_pdf/*.pdf``
* ``docs/dioceses/**`` (and ``docs/parishes/**`` if harvest wrote them)
* ``docs/index.html``, ``docs/manifest.json``, ``docs/mega_pdf/*.pages.json``
* ``Bulletins/report.json`` (plus report.txt / dashboard / current PDFs)
* ``parishes/parish_status.json`` and the other harvest status JSON files

Source files such as ``parishes/recipes/**`` and ``harvester/*.py`` are never
auto-overwritten.

Rebase vs merge (git's ours/theirs is reversed):

* rebase / pull --rebase: ``--theirs`` is the replayed harvest commit
* merge / pull (merge): ``--ours`` is the current harvest branch
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

# Status files a single-parish run may only patch row-by-row (never whole-file).
SINGLE_PARISH_ROW_FILES = frozenset(
    {
        "parishes/parish_status.json",
        "Bulletins/report.json",
        "parishes/consecutive_failures.json",
    }
)

MEGA_PDF_DIR_NAMES = ("mega_pdf", "docs/mega_pdf")
MEGA_PDF_PREFIXES = tuple(f"{name}/" for name in MEGA_PDF_DIR_NAMES)

# Exact generated files harvest.yml / main.py write and commit.
GENERATED_HARVEST_FILES = frozenset(
    {
        "Bulletins/report.json",
        "Bulletins/report.txt",
        "Bulletins/dashboard.html",
        "docs/manifest.json",
        # Written next to manifest.json by build_manifest (02/12/2026: a
        # Ballygall test run could not push because this clashed).
        "docs/reliability.json",
        "docs/index.html",
        "parish_status.json",
        "parishes/parish_status.json",
        "parishes/consecutive_failures.json",
        "parishes/stale_bulletins.json",
        "parishes/retry_queue.json",
        "parishes/training_backlog.json",
        # Brain memory: written by the harvest, the discovery probe and the
        # batch scanner. The scanner re-adds its finds from its week ledger on
        # every run, so a harvest keeping its own copy on a clash loses nothing.
        "parishes/discovery_memory.json",
        # Where each newsletter stood, week by week (harvester/last_look.py): rebuilt from parish_status.json after every harvest.
        "parishes/where_found.json",
        # The marks of each parish's newsletter (harvester/paper_marks.py): learnt again from the newsletters after every harvest.
        "parishes/paper_marks.json",
        # First sighting of each parish's newsletter per week (harvester/arrivals.py).
        # Clashes merge both sides, keeping the earliest time (07/12/2026).
        "parishes/arrival_log.json",
    }
)

# Directory trees harvest (or harvest+OCR site build) regenerates.
GENERATED_HARVEST_PREFIXES = (
    "mega_pdf/",
    "docs/mega_pdf/",
    "docs/dioceses/",
    "docs/parishes/",
    "Bulletins/current/",
)

# Never take harvest's side for these, even if a prefix accidentally matches.
PROTECTED_SOURCE_PREFIXES = (
    "parishes/recipes/",
    "harvester/",
    "tests/",
    "extension/",
    ".github/",
)


def _normalize_repo_path(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")


def is_generated_mega_pdf(path: str) -> bool:
    """True for generated binaries under mega_pdf/ or docs/mega_pdf/."""
    normalized = _normalize_repo_path(path)
    if not normalized.endswith(".pdf"):
        return False
    return any(normalized.startswith(prefix) for prefix in MEGA_PDF_PREFIXES)


def is_protected_source_path(path: str) -> bool:
    """True for recipes, harvester code, tests, extension, and workflows."""
    normalized = _normalize_repo_path(path)
    return any(normalized.startswith(prefix) for prefix in PROTECTED_SOURCE_PREFIXES)


def is_generated_harvest_output(path: str) -> bool:
    """True for files this harvest generated and may safely keep on conflict."""
    normalized = _normalize_repo_path(path)
    if is_protected_source_path(normalized):
        return False
    if normalized in GENERATED_HARVEST_FILES:
        return True
    if is_generated_mega_pdf(normalized):
        return True
    return any(normalized.startswith(prefix) for prefix in GENERATED_HARVEST_PREFIXES)


def _run_git(
    repo: Path,
    args: list[str],
    *,
    check: bool = True,
    capture: bool = True,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        check=check,
        capture_output=capture,
        text=True,
        env=env,
    )


def git_dir(repo: Path) -> Path:
    raw = _run_git(repo, ["rev-parse", "--git-dir"]).stdout.strip()
    path = Path(raw)
    return path if path.is_absolute() else repo / path


def in_rebase(repo: Path) -> bool:
    gd = git_dir(repo)
    return (gd / "rebase-merge").exists() or (gd / "rebase-apply").exists()


def in_merge(repo: Path) -> bool:
    return (git_dir(repo) / "MERGE_HEAD").exists()


def harvest_side_flag(repo: Path) -> str:
    """Checkout flag that selects the newly generated harvest files."""
    if in_rebase(repo):
        return "--theirs"
    return "--ours"


def upstream_side_flag(repo: Path) -> str:
    """Checkout flag that selects the remote (already pushed) version."""
    return "--ours" if harvest_side_flag(repo) == "--theirs" else "--theirs"


def _load_json_file(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def merge_single_parish_row_file(rel_path: str, upstream: dict, mine: dict, parish_key: str) -> dict:
    """Merge one status file so only *parish_key* changes relative to *upstream*."""
    key = str(parish_key or "").strip()
    return merge_parish_rows_file(rel_path, upstream, mine, {key} if key else set())


def merge_parish_rows_file(rel_path: str, upstream: dict, mine: dict, parish_keys) -> dict:
    """Merge one status file so only *parish_keys* change relative to *upstream*.

    Used for single-parish tests (one key) and one-diocese runs (that
    diocese's keys). Everything else on main is kept — a Clogher run must
    never put Derry back to ``no_evidence`` (28/09/2026).
    """
    keys = {str(k or "").strip() for k in (parish_keys or ())} - {""}
    normalized = _normalize_repo_path(rel_path)
    if normalized == "parishes/parish_status.json":
        from harvester.parish_status import merge_parish_status_rows

        return merge_parish_status_rows(upstream, mine, keys)
    if normalized == "Bulletins/report.json":
        from harvester.report import merge_parish_report_rows

        return merge_parish_report_rows(upstream, mine, keys)
    out = dict(upstream) if isinstance(upstream, dict) else {}
    for key in sorted(keys):
        if key in mine:
            out[key] = mine[key]
        else:
            out.pop(key, None)
    return out


def merge_arrival_logs(upstream: dict, mine: dict) -> dict:
    """Union of two arrival logs; for the same parish and week the earliest sighting wins."""
    out: dict = {}
    for side in (upstream or {}, mine or {}):
        for key, weeks in side.items():
            if not isinstance(weeks, dict):
                continue
            dest = out.setdefault(key, {})
            for week, seen in weeks.items():
                if week not in dest or str(seen) < str(dest[week]):
                    dest[week] = seen
    return out


def diocese_parish_keys(diocese: str, parishes_dir: Path | None = None) -> set[str]:
    """Every parish key a one-diocese harvest can write: evidence rows + recipes."""
    stem = str(diocese or "").strip().lower()
    if not stem or stem == "all":
        return set()
    from harvester.config import PARISHES_DIR

    root = Path(parishes_dir) if parishes_dir is not None else PARISHES_DIR
    keys: set[str] = set()
    try:
        from harvester.fetcher import parse_evidence_file

        keys.update(e.key for e in parse_evidence_file(stem, root))
    except Exception:
        pass
    folder = root / "recipes" / stem.removesuffix("_diocese")
    if folder.is_dir():
        for path in folder.glob("*.json"):
            data = _load_json_file(path)
            keys.add(str(data.get("parish_key") or path.stem).strip())
    return {k for k in keys if k}


def unmerged_paths(repo: Path) -> list[str]:
    out = _run_git(repo, ["diff", "--name-only", "--diff-filter=U"]).stdout
    return [line.strip().replace("\\", "/") for line in out.splitlines() if line.strip()]


def _copy_repo_file(src_root: Path, dest_root: Path, rel: str) -> bool:
    src = src_root / rel
    if not src.is_file():
        return False
    target = dest_root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, target)
    return True


def snapshot_mega_pdfs(repo: Path, dest: Path) -> list[str]:
    """Copy current mega PDFs so a later rebase can restore this harvest's files."""
    dest.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    for prefix in MEGA_PDF_DIR_NAMES:
        src_dir = repo / prefix
        if not src_dir.is_dir():
            continue
        for pdf in sorted(src_dir.glob("*.pdf")):
            rel = f"{prefix}/{pdf.name}"
            if _copy_repo_file(repo, dest, rel):
                copied.append(rel)
    return copied


def restore_mega_pdfs(repo: Path, snapshot: Path) -> list[str]:
    """Write snapshotted harvest megas back into the worktree."""
    restored: list[str] = []
    for prefix in MEGA_PDF_DIR_NAMES:
        src_dir = snapshot / prefix
        if not src_dir.is_dir():
            continue
        for pdf in sorted(src_dir.glob("*.pdf")):
            rel = f"{prefix}/{pdf.name}"
            if _copy_repo_file(snapshot, repo, rel):
                restored.append(rel)
    return restored


def snapshot_harvest_outputs(repo: Path, dest: Path) -> list[str]:
    """Copy generated harvest files so rebase can restore this job's versions."""
    dest.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    seen: set[str] = set()

    def _take(rel: str) -> None:
        if rel in seen:
            return
        if _copy_repo_file(repo, dest, rel):
            seen.add(rel)
            copied.append(rel)

    for rel in sorted(GENERATED_HARVEST_FILES):
        _take(rel)
    for rel in snapshot_mega_pdfs(repo, dest):
        if rel not in seen:
            seen.add(rel)
            copied.append(rel)

    extra_dirs = (
        "docs/mega_pdf",
        "docs/dioceses",
        "docs/parishes",
        "Bulletins/current",
    )
    for prefix in extra_dirs:
        src_dir = repo / prefix
        if not src_dir.is_dir():
            continue
        for src in sorted(src_dir.rglob("*")):
            if not src.is_file():
                continue
            rel = src.relative_to(repo).as_posix()
            if is_generated_harvest_output(rel):
                _take(rel)
    return copied


def untracked_generated_outputs(repo: Path) -> list[str]:
    """Untracked worktree files that are generated harvest outputs."""
    out = _run_git(repo, ["ls-files", "--others", "--exclude-standard"]).stdout
    paths = [line.strip().replace("\\", "/") for line in out.splitlines() if line.strip()]
    return [path for path in paths if is_generated_harvest_output(path)]


def park_untracked_generated_outputs(repo: Path) -> list[str]:
    """Delete untracked generated outputs so a rebase checkout cannot trip on them.

    Callers must have snapshotted first; ``restore_parked_outputs`` puts the
    files back once the rebase is finished.
    """
    parked = untracked_generated_outputs(repo)
    for rel in parked:
        try:
            (repo / rel).unlink()
        except OSError:
            pass
    if parked:
        print("Parked untracked harvest outputs for rebase: " + ", ".join(parked))
    return parked


def restore_parked_outputs(repo: Path, snapshot: Path, parked: list[str]) -> list[str]:
    """Copy parked generated outputs back from the snapshot (skip tracked paths)."""
    restored: list[str] = []
    if not parked:
        return restored
    tracked = set(
        line.strip().replace("\\", "/")
        for line in _run_git(repo, ["ls-files"]).stdout.splitlines()
        if line.strip()
    )
    for rel in parked:
        if rel in tracked:
            continue
        if _copy_repo_file(snapshot, repo, rel):
            restored.append(rel)
    return restored


def _resolve_conflicts_for(
    repo: Path,
    *,
    snapshot: Path | None,
    keep: Callable[[str], bool],
    target_parish: str | None = None,
    parish_keys=None,
) -> tuple[list[str], list[str]]:
    unresolved = unmerged_paths(repo)
    matched = [path for path in unresolved if keep(path)]
    leftover = [path for path in unresolved if path not in matched]
    if not matched:
        return [], leftover

    flag = harvest_side_flag(repo)
    parish = str(target_parish or "").strip().lower()
    row_keys = {parish} if parish else {str(k).strip().lower() for k in (parish_keys or ()) if str(k).strip()}
    for path in matched:
        dest = repo / path
        snap_file = (snapshot / path) if snapshot is not None else None
        if _normalize_repo_path(path) == "parishes/arrival_log.json":
            _run_git(repo, ["checkout", upstream_side_flag(repo), "--", path])
            upstream = _load_json_file(dest)
            mine = _load_json_file(snap_file) if (snap_file is not None and snap_file.is_file()) else {}
            dest.write_text(json.dumps(merge_arrival_logs(upstream, mine), sort_keys=True, separators=(",", ":")),
                            encoding="utf-8")
        elif row_keys and _normalize_repo_path(path) in SINGLE_PARISH_ROW_FILES:
            # Single-parish test or one-diocese run: keep everything already
            # on main and move only the rows this run harvested. Whole-file
            # copies erased other tests (14/09) and other dioceses (28/09).
            _run_git(repo, ["checkout", upstream_side_flag(repo), "--", path])
            upstream = _load_json_file(dest)
            mine_path = snap_file if (snap_file is not None and snap_file.is_file()) else None
            mine = _load_json_file(mine_path) if mine_path else {}
            merged = merge_parish_rows_file(path, upstream, mine, row_keys)
            dest.parent.mkdir(parents=True, exist_ok=True)
            # parish_status.json stays compact: over 1 MB GitHub's contents API returns no
            # content and the extension shows no parishes (06/12/2026).
            compact = str(path).replace("\\", "/").endswith("parish_status.json")
            dest.write_text(
                json.dumps(merged, separators=(",", ":")) if compact else json.dumps(merged, indent=2),
                encoding="utf-8",
            )
        elif snap_file is not None and snap_file.is_file():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(snap_file, dest)
        else:
            _run_git(repo, ["checkout", flag, "--", path])
        _run_git(repo, ["add", "--", path])
    return matched, leftover


def resolve_mega_pdf_conflicts(
    repo: Path,
    snapshot: Path | None = None,
) -> tuple[list[str], list[str]]:
    """Resolve mega PDF conflicts so this harvest's files win.

    Returns ``(resolved_paths, leftover_unmerged_paths)``.
    """
    return _resolve_conflicts_for(repo, snapshot=snapshot, keep=is_generated_mega_pdf)


def resolve_harvest_output_conflicts(
    repo: Path,
    snapshot: Path | None = None,
    *,
    target_parish: str | None = None,
    parish_keys=None,
) -> tuple[list[str], list[str]]:
    """Resolve generated harvest-output conflicts so this job's files win.

    Recipes, harvester code, and other source files stay in leftover. With
    *target_parish* or *parish_keys*, status JSON is merged row-by-row
    instead of copied.
    """
    return _resolve_conflicts_for(
        repo,
        snapshot=snapshot,
        keep=is_generated_harvest_output,
        target_parish=target_parish,
        parish_keys=parish_keys,
    )


def continue_git_integration(repo: Path) -> None:
    """Finish the in-progress rebase or merge without opening an editor."""
    editor_env = {"GIT_EDITOR": "true", "GIT_SEQUENCE_EDITOR": "true"}
    if in_rebase(repo):
        _run_git(
            repo,
            ["-c", "core.editor=true", "rebase", "--continue"],
            extra_env=editor_env,
        )
        return
    if in_merge(repo):
        _run_git(
            repo,
            ["-c", "core.editor=true", "commit", "--no-edit"],
            extra_env=editor_env,
        )


def abort_git_integration(repo: Path) -> None:
    if in_rebase(repo):
        _run_git(repo, ["rebase", "--abort"], check=False)
    elif in_merge(repo):
        _run_git(repo, ["merge", "--abort"], check=False)


def rebase_keeping_harvest_megas(
    repo: Path,
    remote_ref: str = "origin/main",
    *,
    target_parish: str | None = None,
    parish_keys=None,
) -> None:
    """Rebase onto ``remote_ref``, keeping this harvest's generated outputs."""
    snapshot_dir = Path(tempfile.mkdtemp(prefix="harvest-outputs-"))
    try:
        snapshot_harvest_outputs(repo, snapshot_dir)
        # Untracked generated files (Bulletins/<key>.pdf, mega PDFs) that
        # origin/main now tracks make `git rebase` refuse with "untracked
        # working tree files would be overwritten by checkout" (Ardagh
        # 29/09/2026 run 36587352242). They are in the snapshot; clear them
        # so the rebase can run, then put this harvest's copies back.
        parked = park_untracked_generated_outputs(repo)
        result = _run_git(
            repo,
            ["rebase", "--autostash", remote_ref],
            check=False,
        )
        if result.returncode == 0:
            restore_parked_outputs(repo, snapshot_dir, parked)
            return
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="")
        resolved, leftover = resolve_harvest_output_conflicts(
            repo, snapshot_dir, target_parish=target_parish, parish_keys=parish_keys
        )
        if leftover:
            abort_git_integration(repo)
            raise RuntimeError(
                "Rebase conflicted on source files that cannot be auto-resolved: "
                + ", ".join(leftover)
            )
        if not resolved:
            abort_git_integration(repo)
            raise RuntimeError(
                "Rebase failed without generated harvest-output conflicts to resolve"
            )
        print(
            "Resolved harvest output conflicts in favor of this harvest: "
            + ", ".join(resolved)
        )
        continue_git_integration(repo)
        restore_parked_outputs(repo, snapshot_dir, parked)
    finally:
        shutil.rmtree(snapshot_dir, ignore_errors=True)


def push_with_mega_conflict_retry(
    repo: Path,
    *,
    remote: str = "origin",
    branch: str = "main",
    attempts: int = 5,
    target_parish: str | None = None,
    parish_keys=None,
) -> None:
    """Push HEAD to ``remote/branch``, rebasing and keeping this harvest's files.

    *target_parish* (single-parish Send & test) and *parish_keys* (one-diocese
    run) merge status JSON row-by-row so overlapping runs never erase each
    other's result.
    """
    for attempt in range(1, attempts + 1):
        push = _run_git(repo, ["push", remote, f"HEAD:{branch}"], check=False)
        if push.returncode == 0:
            print(f"✅ Pushed on attempt {attempt}")
            return
        if push.stdout:
            print(push.stdout, end="")
        if push.stderr:
            print(push.stderr, end="")
        print(f"⚠️  Push attempt {attempt} failed; fetching and rebasing…")
        fetch = _run_git(repo, ["fetch", remote, branch], check=False)
        if fetch.returncode != 0:
            print(fetch.stderr or fetch.stdout)
            raise SystemExit(1)
        try:
            rebase_keeping_harvest_megas(
                repo,
                f"{remote}/{branch}",
                target_parish=target_parish,
                parish_keys=parish_keys,
            )
        except Exception as exc:
            print(f"❌ Rebase failed; aborting. {exc}")
            abort_git_integration(repo)
            raise SystemExit(1) from exc
    print(f"❌ Could not push after {attempts} attempts.")
    raise SystemExit(1)
