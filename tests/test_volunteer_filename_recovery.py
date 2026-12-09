import asyncio
from datetime import date

import pymupdf
import pytest

from harvester import replay
from harvester.bulletin_freshness import _line_issue_date, bulletin_size_changed, check_bulletin_freshness

TARGET = date(2026, 12, 6)
EXAMPLE = "http://volunteer.test/wp-content/uploads/2026/11/Newsletter-29.11.2026.pdf"


def _pdf(title, date_line, extra=""):
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((30, 60), f"{title}\n{date_line}\n{extra}")
        return doc.tobytes()


def test_variants_preserve_the_known_origin_and_cover_adjacent_days_and_punctuation():
    urls = replay._nearby_pdf_filename_urls(EXAMPLE, TARGET)
    assert len(urls) == len(set(urls)) <= 6
    assert all(u.startswith("http://volunteer.test/wp-content/uploads/2026/12/") for u in urls)
    assert any("05.12.2026" in u for u in urls)
    assert any("07.12.2026" in u for u in urls)
    assert any(",12,2026" in u for u in urls)
    assert replay._nearby_pdf_filename_urls(EXAMPLE + "?id=1", TARGET) == []


@pytest.mark.parametrize(("name", "heading", "extra"), [
    ("Another Parish", "Sunday 6 December 2026", ""),
    ("Ballytown Parish", "Sunday 29 November 2026", "Sunday 6 December 2026"),
    ("Ballytown Parish", "Christmas concert Sunday 6 December 2026", ""),
    ("Ballytown Parish", "Sunday 13 December 2026", ""),
])
def test_guesses_do_not_pass_as_the_issue(name, heading, extra):
    assert not replay._has_nearby_pdf_issue_proof(_pdf(name, heading, extra), TARGET, "Ballytown Parish")


def test_flexible_branch_skips_a_wrong_parish_before_recovering_a_typo(monkeypatch, tmp_path):
    variants = replay._nearby_pdf_filename_urls(EXAMPLE, TARGET)
    wrong = variants[0]
    correct = variants[2]
    seen = []

    def fetch(url, **kwargs):
        seen.append(url)
        body = {
            replay.quote_http_url(wrong): _pdf("Newtown Parish", "Sunday 6 December 2026"),
            replay.quote_http_url(correct): _pdf("Ballytown Parish", "Sunday 6h December, 2026"),
        }.get(url)
        return (body, {"content-type": "application/pdf"}) if body else None

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fetch)
    path = tmp_path / "bulletin.pdf"
    url, kind = asyncio.run(replay._try_predicted_dated_pdf(
        EXAMPLE, path, TARGET, weeks_back=0, parish_name="Ballytown Parish"
    ))
    assert path.exists() and kind == "pdf"
    assert url.split("?")[0] == replay.quote_http_url(correct)
    assert check_bulletin_freshness(url, TARGET).extracted_date == TARGET
    assert replay.quote_http_url(wrong) in seen


def test_size_change_is_not_a_printed_date():
    assert bulletin_size_changed(174 * 1024, 187 * 1024)
    assert _line_issue_date("Sunday 6h December, 2026") == TARGET
    assert not replay._has_nearby_pdf_issue_proof(_pdf("Ballytown Parish", "No bulletin date"), TARGET, "Ballytown")


def test_new_bytes_do_not_remove_an_explicit_future_date(monkeypatch):
    from harvester.bulletin_freshness import _this_week_url_or_unknown

    monkeypatch.setenv("PP_MIDWEEK_PICKUP", "1")
    verdict = check_bulletin_freshness("https://volunteer.test/Newsletter-13.12.2026.pdf", TARGET)
    assert verdict.status == "stale" and verdict.extracted_date == date(2026, 12, 13)
    assert _this_week_url_or_unknown(verdict, TARGET) == verdict
