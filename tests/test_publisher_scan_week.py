from datetime import date
from types import SimpleNamespace

import pytest

from harvester import bulletin_freshness as freshness

SOURCE = ("https://www.parishpress.net/wp-content/uploads/parish-bulletins/"
          "donegal/raphoe/gort-a-choirce/bulletin.pdf?t=123")
OLD = date(2026, 12, 6)
ISSUE = date(2026, 12, 13)


@pytest.fixture
def scan(tmp_path, monkeypatch):
    document = tmp_path / "bulletin.pdf"
    document.write_bytes(b"fixture")
    monkeypatch.setattr(freshness, "read_pdf_page_texts", lambda *a, **kw: [""])
    monkeypatch.setattr(freshness, "_parish_status_row", lambda _: {})
    monkeypatch.setenv("PP_MIDWEEK_PICKUP", "1")
    return SimpleNamespace(key="gort-a-choirce", url=SOURCE, file_path=document)


def test_scanned_masthead_date_prevents_midweek_mixup(scan, monkeypatch):
    monkeypatch.setattr(freshness, "_ocr_first_page_text", lambda _: "Parish masthead\n13u Nollaig 2026\nMass times")
    verdict = freshness.freshness_verdict_for_ok_result(scan, OLD)
    assert (verdict.status, verdict.extracted_date, verdict.reason) == ("stale", ISSUE, "date_ahead_of_target")


def test_same_scan_is_current_on_its_real_sunday(scan, monkeypatch):
    monkeypatch.setattr(freshness, "_ocr_first_page_text", lambda _: "Parish masthead\n13ú Nollaig 2026\nMass times")
    monkeypatch.setattr(freshness, "_parish_status_row", lambda _: {
        "last_pdf_week": OLD.isoformat(),
        "last_pdf_first_seen": "2026-12-09",
        "last_pdf_sha256": freshness.pdf_sha256(scan.file_path),
    })
    verdict = freshness.freshness_verdict_for_ok_result(scan, ISSUE)
    assert (verdict.status, verdict.extracted_date) == ("fresh", ISSUE)


@pytest.mark.parametrize("text", [
    "Parish masthead\nChristmas concert 13 December 2026\n",
    "Parish masthead\n6 December 2026\n13 December 2026\n",
    "Parish masthead\n" + "body\n" * 9 + "13 December 2026\n",
])
def test_does_not_use_body_or_conflicting_dates(scan, monkeypatch, text):
    monkeypatch.setattr(freshness, "_ocr_first_page_text", lambda _: text)
    assert freshness._publisher_scan_masthead_date(scan.file_path, SOURCE) is None


def test_other_sources_do_not_use_publisher_scan_path(scan, monkeypatch):
    def should_not_run(_):
        pytest.fail("unexpected OCR")
    monkeypatch.setattr(freshness, "_ocr_first_page_text", should_not_run)
    assert freshness._publisher_scan_masthead_date(
        scan.file_path, SOURCE.replace("www.parishpress.net", "other.example")
    ) is None


def test_the_permanent_link_reads_the_masthead_too(scan, monkeypatch):
    monkeypatch.setattr(freshness, "_ocr_first_page_text", lambda *a, **k: "Pobal Chríost Rí\n20ú Nollaig 2026\nAifrinn")
    link = "https://www.parishpress.net/bulletin/raphoe/gort-a-choirce"
    assert freshness._publisher_scan_masthead_date(scan.file_path, link) == date(2026, 12, 20)
    monkeypatch.setattr(freshness, "_ocr_first_page_text", lambda *a, **k: "Pobal Chríost Rí\n13ú Nollaig 2026\nAifrinn")
    monkeypatch.setattr(freshness, "_parish_status_row", lambda *a, **k: {})
    old = SimpleNamespace(key="gort-a-choirce", url=link, file_path=scan.file_path)
    assert freshness.freshness_verdict_for_ok_result(old, date(2026, 12, 20)).status == "stale"
