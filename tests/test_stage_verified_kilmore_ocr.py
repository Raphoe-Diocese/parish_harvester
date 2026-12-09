from pathlib import Path

import pytest

from scripts import stage_verified_kilmore_ocr as mod


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    dest = tmp_path / "source"
    dest.mkdir()
    pdf = dest / mod.PDF_NAME
    receipts = tmp_path / "bulletins"
    receipts.mkdir()

    def write_pair(path: Path, text: str) -> tuple[str, str]:
        path.write_bytes(("%PDF-" + text).encode())
        path.with_suffix(".pages.json").write_text('{"fixture": "' + text + '"}')
        return mod._pair_hashes(path)

    dirty = write_pair(pdf, "dirty")
    clean = write_pair(pdf, "clean")
    write_pair(pdf, "dirty")
    monkeypatch.setattr(mod, "DIRTY_PAIR", dirty)
    monkeypatch.setattr(mod, "CLEAN_PAIR", clean)
    return pdf, receipts, tmp_path / "out", write_pair


def test_stages_verified_repair_without_mutating_source(inputs, monkeypatch):
    pdf, receipts, output, write_pair = inputs
    incidents = mod._kilmore_incidents()
    visited = []

    def sanitize(path, incident):
        visited.append(incident)
        if len(visited) == 2:
            write_pair(path / mod.PDF_NAME, "clean")

    monkeypatch.setattr(mod, "clean_pdf", sanitize)
    monkeypatch.setattr(mod, "candidate_is_bound", lambda candidate, folder: (
        folder == receipts and mod._pair_hashes(candidate) == mod.CLEAN_PAIR
    ))
    assert mod.stage_kilmore_pair(pdf, receipts, output)
    assert tuple(visited) == incidents
    assert mod._pair_hashes(output / mod.PDF_NAME) == mod.CLEAN_PAIR
    assert mod._pair_hashes(pdf) == mod.DIRTY_PAIR


def test_rejects_unknown_newer_source_without_touching_it(inputs, monkeypatch):
    pdf, receipts, output, write_pair = inputs
    newer = write_pair(pdf, "newer source")
    monkeypatch.setattr(mod, "clean_pdf", lambda *_: pytest.fail("must not sanitize other editions"))
    assert not mod.stage_kilmore_pair(pdf, receipts, output)
    assert mod._pair_hashes(pdf) == newer
    assert not output.exists()


def test_refuses_missing_or_different_receipt_and_preserves_clean_input(inputs, monkeypatch):
    pdf, receipts, output, write_pair = inputs
    write_pair(pdf, "clean")
    monkeypatch.setattr(mod, "clean_pdf", lambda *_: pytest.fail("must not rewrite clean input"))
    monkeypatch.setattr(mod, "candidate_is_bound", lambda *_: False)
    assert not mod.stage_kilmore_pair(pdf, receipts, output)
    assert mod._pair_hashes(pdf) == mod.CLEAN_PAIR
    assert not output.exists()


def test_refuses_different_sanitizer_output_even_if_matching_receipt_is_claimed(inputs, monkeypatch):
    pdf, receipts, output, write_pair = inputs
    monkeypatch.setattr(mod, "clean_pdf", lambda folder, _: write_pair(folder / mod.PDF_NAME, "unexpected"))
    monkeypatch.setattr(mod, "candidate_is_bound", lambda *_: pytest.fail("must reject changed sanitizer output"))
    assert not mod.stage_kilmore_pair(pdf, receipts, output)
    assert mod._pair_hashes(pdf) == mod.DIRTY_PAIR
    assert not output.exists()


def test_restored_dromahair_pair_applies_only_the_laragh_incident(inputs, monkeypatch):
    pdf, receipts, output, write_pair = inputs
    newer = write_pair(pdf, "restored-dromahair-with-laragh")
    clean = write_pair(pdf, "restored-dromahair-without-laragh")
    write_pair(pdf, "restored-dromahair-with-laragh")
    monkeypatch.setattr(mod, "DROMAHAIR_RESTORED_INPUT", newer)
    monkeypatch.setattr(mod, "DROMAHAIR_RESTORED_OUTPUT", clean)
    visits = []

    def sanitize(folder, incident):
        visits.append(set(incident.names))
        write_pair(folder / mod.PDF_NAME, "restored-dromahair-without-laragh")

    monkeypatch.setattr(mod, "clean_pdf", sanitize)
    monkeypatch.setattr(mod, "candidate_is_bound", lambda candidate, folder: (
        folder == receipts and mod._pair_hashes(candidate) == clean
    ))
    assert mod.stage_kilmore_pair(pdf, receipts, output)
    assert visits == [{"laraghkilmore"}]
    assert mod._pair_hashes(pdf) == newer
    assert mod._pair_hashes(output / mod.PDF_NAME) == clean
