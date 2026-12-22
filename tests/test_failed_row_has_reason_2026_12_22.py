"""20/12/2026: Kildare was reported as failed with an empty error."""

import json
from datetime import date

from harvester.fetcher import FetchResult
from harvester.report import generate_report


def test_failed_rows_always_say_what_happened(tmp_path):
    results = [
        FetchResult(key="a", display_name="A", status="ok", url="https://x/a.pdf",
                    file_path=tmp_path / "gone.pdf"),
        FetchResult(key="b", display_name="B", status="error", url="https://x/b", error=""),
    ]
    generate_report(results, tmp_path / "raw", tmp_path / "current", tmp_path / "report.json",
                    tmp_path / "report.txt", date(2026, 12, 20))
    failed = json.loads((tmp_path / "report.json").read_text())["failed"]
    errors = {row["parish"]: row["error"] for row in failed}
    assert "file was not there" in errors["a"]
    assert "gave no reason" in errors["b"]
