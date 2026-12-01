"""01/12/2026: a fresh download must never be judged by an older saved copy.

Arklow's 29/11/2026 newsletter (Newsletter_29th_November_2026.pdf) was
rejected as 04/10/2026 because the date check fell back to the committed
proof copy Bulletins/arklow.pdf — the 4 October issue — and a stale verdict
never refreshes that copy, so the parish stayed 'stale' week after week.
"""
from datetime import date
from pathlib import Path

import fitz

from harvester import bulletin_freshness as bf
from harvester.fetcher import FetchResult

TARGET = date(2026, 11, 29)
URL = "http://www.arklowparish.ie/publications/newsletter/Newsletter_29th_November_2026.pdf"


def _pdf(path: Path, text: str) -> Path:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=14)
    doc.save(path)
    return path


def test_missing_download_is_not_replaced_by_old_proof_copy(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    (root / "Bulletins").mkdir(parents=True)
    _pdf(root / "Bulletins" / "arklow.pdf", "Arklow Parish Newsletter 4th October 2026")
    monkeypatch.setattr(bf, "__file__", str(root / "harvester" / "bulletin_freshness.py"))
    monkeypatch.setattr(bf, "_parish_status_row", lambda key, status_path=None: {})
    result = FetchResult(
        key="arklow", display_name="Arklow", status="ok", url=URL,
        file_path=tmp_path / "raw" / "arklow.pdf",  # moved away already
        file_type="pdf",
    )
    verdict = bf.freshness_verdict_for_ok_result(result, TARGET)
    assert verdict.status != "stale", verdict
    assert verdict.extracted_date != date(2026, 10, 4)


def test_reclassify_ignores_proof_copy_that_is_not_this_rows_file(tmp_path, monkeypatch):
    current = tmp_path / "Bulletins" / "current"
    current.mkdir(parents=True)
    _pdf(tmp_path / "Bulletins" / "arklow.pdf", "Arklow Parish Newsletter 4th October 2026")
    monkeypatch.setattr(bf, "_parish_status_row", lambda key, status_path=None: {})
    report = {
        "target_date": TARGET.isoformat(),
        "downloaded": [{
            "parish": "arklow", "display_name": "Arklow", "url": URL,
            "file": "arklow.pdf", "last_pdf_sha256": "not-the-old-copy",
        }],
    }
    rejected = bf.reclassify_stale_downloaded_in_report(report, TARGET, current_dir=current)
    assert rejected == []
    assert [r["parish"] for r in report["downloaded"]] == ["arklow"]


def test_reclassify_still_rejects_a_genuinely_old_current_file(tmp_path, monkeypatch):
    current = tmp_path / "Bulletins" / "current"
    current.mkdir(parents=True)
    _pdf(current / "oldparish.pdf", "Old Parish Newsletter Sunday 4th October 2026")
    monkeypatch.setattr(bf, "_parish_status_row", lambda key, status_path=None: {})
    report = {
        "target_date": TARGET.isoformat(),
        "downloaded": [{
            "parish": "oldparish", "display_name": "Old Parish",
            "url": "https://example.ie/newsletter.pdf", "file": "oldparish.pdf",
        }],
    }
    rejected = bf.reclassify_stale_downloaded_in_report(report, TARGET, current_dir=current)
    assert [r["key"] for r in rejected] == ["oldparish"]
