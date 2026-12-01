"""Duplicate page guard (01/12/2026): one site page printed for many parishes."""
from harvester.report_quality import reject_duplicate_page_renders


def _row(key, file_type, digest, url="https://www.dioceseofmeath.ie/"):
    return {"parish": key, "display_name": key.title(), "url": url,
            "file_type": file_type, "last_pdf_text_sha256": digest}


def test_same_homepage_print_for_many_parishes_is_rejected():
    report = {"downloaded": [
        _row("ballivor", "html_render", "aaa"),
        _row("castlepollard", "html_render", "aaa"),
        _row("kinnegad", "html_render", "aaa"),
        _row("navan", "pdf", "bbb", "https://navanparish.ie/newsletter.pdf"),
    ]}
    assert reject_duplicate_page_renders(report) == 3
    assert [r["parish"] for r in report["downloaded"]] == ["navan"]
    failed = report["failed"]
    assert {r["parish"] for r in failed} == {"ballivor", "castlepollard", "kinnegad"}
    assert all(r["reason"] == "duplicate_page_render" for r in failed)
    assert "2 other parishes" in failed[0]["error"]
    assert report["summary"]["duplicate_page_rejected"] == 3


def test_shared_pdf_bulletin_for_a_parish_group_is_kept():
    shared = "https://glentiesparish.ie/bulletin.pdf"
    report = {"downloaded": [
        _row("glenties", "pdf", "ccc", shared),
        _row("ardara", "pdf", "ccc", shared),
    ]}
    assert reject_duplicate_page_renders(report) == 0
    assert len(report["downloaded"]) == 2


def test_single_page_print_is_kept():
    report = {"downloaded": [_row("onlyone", "print_to_pdf", "ddd", "https://x.ie/news")]}
    assert reject_duplicate_page_renders(report) == 0


def test_different_prints_are_kept_and_missing_hash_ignored():
    report = {"downloaded": [
        _row("a", "html_render", "e1"),
        _row("b", "html_render", "e2"),
        _row("c", "html_render", ""),
        _row("d", "html_render", ""),
    ]}
    assert reject_duplicate_page_renders(report) == 0
