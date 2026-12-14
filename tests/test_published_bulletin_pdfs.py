from pathlib import Path

import fitz
import pytest

from scripts import check_published_pdfs as checker


def reader(site, folder="raphoe", key="example"):
    directory = site / "parishes" / folder
    directory.mkdir(parents=True, exist_ok=True)
    page = directory / f"{key}.html"
    page.write_text(
        f'<a href="{key}.pdf#page=1">PDF</a><div data-pdf-url="{key}.pdf"></div>'
        '<a href="https://example.org/other.pdf">Other</a>'
    )
    return page.with_suffix(".pdf")


def document(name="Example", **options):
    with fitz.open() as pdf:
        pdf.new_page().insert_text((20, 40), f"{name} Parish Newsletter for the Third Sunday of Advent")
        return pdf.tobytes(**options)


def test_reader_and_external_link(tmp_path):
    reader(tmp_path).write_bytes(document())
    result = checker.check_site(tmp_path, final=True)
    assert not result.failures
    assert (result.checked, result.external) == (1, 1)


def test_release_restoration(tmp_path):
    reader(tmp_path)
    result = checker.check_site(tmp_path)
    assert len(result.missing) == 1 and not result.failures
    assert "missing from final site" in checker.check_site(tmp_path, final=True).failures[0]


@pytest.mark.parametrize("data", [
    b"<html>not available</html>", document()[:-100],
    document(encryption=fitz.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="reader"),
])
def test_unreadable_pdf(tmp_path, data):
    reader(tmp_path).write_bytes(data)
    assert checker.check_site(tmp_path).failures


def test_cross_diocese_namesakes(tmp_path):
    data = document()
    for folder in ("meath", "raphoe"):
        reader(tmp_path, folder).write_bytes(data)
    assert "identical PDF" in checker.check_site(tmp_path).failures[0]


def test_declared_sharing(tmp_path, monkeypatch):
    data = document()
    for key in ("first", "second"):
        reader(tmp_path, key=key).write_bytes(data)
    monkeypatch.setattr(checker, "is_declared_shared", lambda a, b: (a, b) == ("first", "second"))
    assert not checker.check_site(tmp_path).failures


def test_wrong_heading(tmp_path, monkeypatch):
    reader(tmp_path).write_bytes(document("Letterkenny"))
    status = {"parishes": {
        "example": {"diocese": "Raphoe Diocese", "display_name": "Example"},
        "letterkenny": {"diocese": "Raphoe Diocese", "display_name": "Letterkenny"},
    }}
    monkeypatch.setattr(checker.identity, "load_status", lambda: status)
    assert "letterkenny" in checker.check_site(tmp_path, status=status).failures[0]


def test_exception_applies_to_one_file_only(tmp_path):
    path = reader(tmp_path)
    path.write_bytes(b"bad")
    rule = {"sha256": checker.hashlib.sha256(b"bad").hexdigest(), "reason": "Known fault"}
    rules = {"raphoe/example": rule}
    assert checker.check_site(tmp_path, exceptions=rules).exceptions
    path.write_bytes(b"different fault")
    assert checker.check_site(tmp_path, exceptions=rules).failures


def test_repository_parish_readers():
    result = checker.check_site(Path(__file__).resolve().parents[1] / "docs")
    print(result.summary())
    assert not result.failures, "\n".join(result.failures)


def test_empty_placeholder_and_unrelated_broken_link(tmp_path):
    reader(tmp_path).write_bytes(document())
    path = reader(tmp_path, key="text-only").with_suffix(".html")
    path.write_text('<iframe data-pdf-url=""></iframe><a href="https://[broken">Contact</a>')
    result = checker.check_site(tmp_path, final=True)
    assert result.linked == 1 and not result.failures
