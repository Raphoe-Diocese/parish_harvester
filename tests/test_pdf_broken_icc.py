"""Broken (empty) ICC colour profiles must be rewritten as plain Device colour."""
import pymupdf

from harvester import pdf_tidy


def _pdf_with_broken_icc(path):
    doc = pymupdf.open()
    page = doc.new_page()
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 8, 8), False)
    pix.set_rect(pix.irect, (200, 30, 30))
    xref = page.insert_image(page.rect, pixmap=pix)
    prof = doc.get_new_xref()
    doc.update_object(prof, "<</N 3>>")
    doc.update_stream(prof, b"")
    cs = doc.get_new_xref()
    doc.update_object(cs, f"[/ICCBased {prof} 0 R]")
    doc.xref_set_key(xref, "ColorSpace", f"{cs} 0 R")
    doc.save(str(path))
    doc.close()


def test_repair_doc_rewrites_broken_icc(tmp_path):
    src = tmp_path / "a.pdf"
    _pdf_with_broken_icc(src)
    doc = pymupdf.open(str(src))
    assert pdf_tidy.render_error(doc[0])
    done = pdf_tidy.repair_doc(doc)
    assert done and len(doc) == 1
    assert pdf_tidy.render_error(doc[0]) is None
    xref = doc[0].get_images(full=True)[0][0]
    assert doc.xref_object(xref).count("ICCBased") == 0 or "DeviceRGB" in doc.xref_object(int(doc.xref_get_key(xref, "ColorSpace")[1].split()[0]))


def test_tidy_pdf_writes_repaired_copy(tmp_path):
    src, dst = tmp_path / "a.pdf", tmp_path / "out.pdf"
    _pdf_with_broken_icc(src)
    rep = pdf_tidy.tidy_pdf(src, dst)
    assert rep is not None and rep.changed and rep.repaired
    out = pymupdf.open(str(dst))
    assert len(out) == 1 and pdf_tidy.render_error(out[0]) is None
    assert any("repaired" in line for line in rep.log_lines("x"))
