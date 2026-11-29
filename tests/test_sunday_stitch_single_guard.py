"""Guard against double-running Sunday harvest safety checks.

The stitch job should snapshot status once before merging, then check the
post-merge count once. Repeating either step cannot provide extra coverage.
"""
from pathlib import Path


def test_sunday_stitch_uses_one_snapshot_and_one_guard():
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/harvest.yml").read_text(
        encoding="utf-8"
    )
    stitch = workflow

    snapshot = "- name: Snapshot parish_status before merge"
    guard = "- name: Check publication coverage"
    merge = "- name: Merge slices, status, mega PDFs"

    assert stitch.count(snapshot) == 1
    assert stitch.count(merge) == 1
    assert stitch.count(guard) == 1
    assert stitch.index(snapshot) < stitch.index(merge) < stitch.index(guard)
    assert "--max-drop-ratio 0.10" in stitch
    assert "scripts/guard_ok_count.py" in stitch


def test_blocked_stitch_preserves_candidate_without_approving_it_for_ocr():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github/workflows/harvest.yml").read_text(encoding="utf-8")
    ocr = (root / ".github/workflows/ocr-bulletin.yml").read_text(encoding="utf-8")
    stitch = workflow[workflow.index("  stitch:"):]

    candidate = "- name: Preserve unapproved stitch candidate"
    guard = "- name: Check publication coverage"
    candidate_name = "harvest-diagnostic-candidate-${{ github.run_id }}"

    assert stitch.count(candidate) == 1
    assert stitch.index("- name: Merge slices, status, mega PDFs") < stitch.index(candidate)
    assert stitch.index(candidate) < stitch.index(guard)
    assert candidate_name in stitch
    assert "Bulletins/all_bulletins_*.pdf" in stitch
    assert "_approved_mega/*_mega_bulletin.pdf" in stitch
    assert "--diocese-mega-dir _approved_mega" in stitch
    assert stitch.index(guard) < stitch.index("- name: Upload mega PDF artifacts")
    assert stitch.index(guard) < stitch.index("- name: Upload harvest docs snapshot")
    assert "--complete-matrix" not in stitch
    assert "minimum = " not in stitch
    assert "Bulletins/report.json" in stitch
    assert "parishes/parish_status.json" in stitch
    assert "retention-days: 14" in stitch[stitch.index(candidate) : stitch.index(guard)]
    assert 'test("mega-bulletin-pdf"; "i")' in ocr
    assert "mega-bulletin-pdf" not in candidate_name

def test_matrix_slice_keeps_parish_pdfs_until_stitch_downloads_them():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github/workflows/harvest.yml").read_text(encoding="utf-8")
    main = (root / "main.py").read_text(encoding="utf-8")

    matrix_harvest = workflow.split("      - name: Harvest one diocese", 1)[1]
    matrix_harvest = matrix_harvest.split("      - name: Date blank ok bulletins", 1)[0]
    assert 'HARVEST_KEEP_CURRENT_PDFS: "1"' in matrix_harvest
    assert 'HARVEST_MATRIX_SLICE: "1"' in matrix_harvest
    assert 'matrix_slice = os.environ.get("HARVEST_MATRIX_SLICE") == "1"' in main
    assert 'elif args.diocese != "all" and not matrix_slice:' in main

    cleanup = main.split("# Stitch per-diocese mega PDFs", 1)[1]
    cleanup = cleanup.split('print("\\n── Manifest', 1)[0]
    keep_flag = 'os.environ.get(\n                        "HARVEST_KEEP_CURRENT_PDFS", "0"'
    assert keep_flag in cleanup
    assert "Keeping parish PDFs for stitch artifact" in cleanup
    assert cleanup.index("if keep_for_stitch:") < cleanup.index("candidate.unlink()")
