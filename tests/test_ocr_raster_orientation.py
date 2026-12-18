from pathlib import Path
import subprocess

from PIL import Image
import pytest

from ocr import sparse_page_ocr as ocr


ROTATE = "Rotate: 90\nOrientation confidence: 5.10\n"
UPRIGHT = "Rotate: 0\nOrientation confidence: 18.00\n"


@pytest.fixture
def raster(monkeypatch):
    monkeypatch.setattr(ocr.shutil, "which", lambda program: "/usr/bin/tesseract")
    image = Image.new("RGB", (240, 160), "white")
    image.putpixel((0, 0), (0, 0, 0))
    return image


@pytest.mark.parametrize("osd", [UPRIGHT, "", "Rotate: 90\nOrientation confidence: 3.49\n"])
def test_upright_uncertain_and_missing_orientation_do_not_probe(monkeypatch, raster, osd):
    monkeypatch.setattr(ocr, "_orientation_probe", lambda image, args, deadline: osd)
    def unexpected(image, deadline):
        pytest.fail("No candidate should be re-read")
    monkeypatch.setattr(ocr, "_orientation_word_score", unexpected)
    assert ocr.orient_ocr_raster(raster) is raster


@pytest.mark.parametrize("scores", [
    [(400, .58), (420, .60), (60, .12)],
    [(5, .003), (63, .63), (51, .51)],
    [(5, .003), (24, .60), (1, .01)],
])
def test_native_good_or_ambiguous_rotations_are_not_replaced(monkeypatch, raster, scores):
    monkeypatch.setattr(ocr, "_orientation_probe", lambda image, args, deadline: ROTATE)
    # Keep result identity independent of worker scheduling.
    def score(image, deadline):
        index = 0 if image.width > image.height else 1 if image.getpixel((159, 0)) == (0, 0, 0) else 2
        return scores[index]
    monkeypatch.setattr(ocr, "_orientation_word_score", score)
    assert ocr.orient_ocr_raster(raster) is raster


def test_timeout_keeps_source_raster(monkeypatch, raster):
    def timeout(*args):
        raise subprocess.TimeoutExpired("tesseract", 20)
    monkeypatch.setattr(ocr, "_orientation_probe", timeout)
    assert ocr.orient_ocr_raster(raster) is raster


def test_clonduff_confidence_control_rotates_raster_only(monkeypatch, raster):
    monkeypatch.setattr(ocr, "_orientation_probe", lambda image, args, deadline: ROTATE)
    # Counts independently measured on the public Clonduff bulletin page 1.
    def score(image, deadline):
        if image.width > image.height:
            return 5, 5/1756
        if image.getpixel((159, 0)) == (0, 0, 0):
            return 637, 637/1016
        return 85, 85/1037
    monkeypatch.setattr(ocr, "_orientation_word_score", score)
    fixed = ocr.orient_ocr_raster(raster)
    assert fixed.size == (160, 240)
    assert fixed.getpixel((159, 0)) == (0, 0, 0)
    assert raster.size == (240, 160)
    assert raster.getpixel((0, 0)) == (0, 0, 0)


@pytest.mark.parametrize("orient", [False, True])
def test_column_read_preserves_pdf_bytes_page_and_string_contract(monkeypatch, tmp_path, raster, orient):
    from ocr import ocr_cache

    pdf = tmp_path / "parish.pdf"
    original = b"%PDF-1.7\nfixture; render is mocked"
    pdf.write_bytes(original)

    def render(path, index):
        assert Path(path) == pdf and index == 2  # third printed page
        return raster
    monkeypatch.setattr(ocr, "render_pdf_page_image", render)

    def cached(kind, path, key, read):
        assert kind == ("tesseract-columns-oriented-v1" if orient else "tesseract-columns") and Path(path) == pdf and key == "2"
        return read()
    monkeypatch.setattr(ocr_cache, "cached_pdf_result", cached)
    monkeypatch.setattr(ocr, "orient_ocr_raster", lambda image: image.rotate(-90, expand=True))

    def gutters(body):
        assert body.size == ((160, 232) if orient else (240, 155))  # corrected orientation before column detection
        return []
    monkeypatch.setattr(ocr, "column_gutter_xs", gutters)
    monkeypatch.setattr(ocr, "_tesseract_image", lambda image, **kw: "Christmas Mass 6pm")
    result = ocr.ocr_pdf_page_lines(pdf, 2, orient=True) if orient else ocr.ocr_pdf_page_lines(pdf, 2)
    assert result == ["Christmas Mass 6pm"]
    assert pdf.read_bytes() == original


def test_all_probes_share_one_deadline(monkeypatch, raster):
    deadlines = []
    def probe(image, args, deadline):
        deadlines.append(deadline)
        return ROTATE
    def score(image, deadline):
        deadlines.append(deadline)
        return 1, .01
    monkeypatch.setattr(ocr, "_orientation_probe", probe)
    monkeypatch.setattr(ocr, "_orientation_word_score", score)
    assert ocr.orient_ocr_raster(raster) is raster
    assert len(deadlines) == 4 and len(set(deadlines)) == 1
