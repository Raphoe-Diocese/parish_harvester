from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_merge_diocese_harvests_script_puts_repo_on_sys_path() -> None:
    text = (REPO / "scripts" / "merge_diocese_harvests.py").read_text(encoding="utf-8")
    assert "sys.path.insert" in text
    assert "parent.parent" in text
    # Stale referee gate imports freshness helpers (not bare FetchResult stubs).
    assert "from harvester.bulletin_freshness import" in text
    assert "build_mega_stitch_results" in text
    assert "reclassify_stale_downloaded_in_report" in text


def test_approved_diocese_pdfs_use_filtered_slice_membership(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    from unittest.mock import Mock

    from scripts import merge_diocese_harvests as merge

    monkeypatch.chdir(tmp_path)
    slices = tmp_path / "_slices"
    for diocese, keys in {"raphoe_diocese": ["first", "stale"], "derry_diocese": ["second"]}.items():
        report_path = slices / f"harvest-slice-{diocese}" / "Bulletins" / "report.json"
        report_path.parent.mkdir(parents=True)
        report_path.write_text(json.dumps({"downloaded": [{"parish": key} for key in keys]}))

    stubs = [SimpleNamespace(key="first"), SimpleNamespace(key="second")]
    monkeypatch.setattr(merge, "merge_diocese_reports", lambda _: {"target_date": "2026-11-29"})
    for referee in (
        "reject_directory_downloads",
        "reject_future_dated_downloads",
        "reject_known_diocesan_admin_downloads",
        "reject_duplicate_page_renders",
        "reclassify_stale_downloaded_in_report",
        "write_parish_status",
    ):
        monkeypatch.setattr(merge, referee, Mock(return_value=0))
    monkeypatch.setattr(merge, "build_mega_stitch_results", Mock(return_value=stubs))
    stitch = Mock()
    monkeypatch.setattr(merge, "stitch_mega_pdf", stitch)
    approved = tmp_path / "_approved_mega"
    monkeypatch.setattr("sys.argv", ["merge", "--mega", "--diocese-mega-dir", str(approved)])
    assert merge.main() == 0
    assert [(call.kwargs.get("output_path"), [stub.key for stub in call.args[0]]) for call in stitch.call_args_list] == [
        (None, ["first", "second"]),
        (approved / "derry_mega_bulletin.pdf", ["second"]),
        (approved / "raphoe_mega_bulletin.pdf", ["first"]),
    ]
