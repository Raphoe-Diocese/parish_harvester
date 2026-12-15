"""Ballyhale, Thomastown, Mooncoin, Sutton and Killina: the wrong files picked up on 14/12/2026 are held (Frank, 14/12/2026)."""
import hashlib
import json
from dataclasses import replace

import fitz
import pytest

from scripts.withhold_misfiled_kerry import REVIEWED, apply_incident

DIGESTS = {
    "ballyhale": "b79f583d8bceaf86fec4e1244273b629153901134f6b766863fac2a7b20c8a33",
    "thomastown": "73125452b5c3a40a0debc8aa28bf080015115a58f967e12ab318dd510bbf9267",
    "mooncoin": "102fb50a6e0e34685234ad953c1a97cd788238a26f27b08e6b31ac7b3021bd15",
    "sutton": "ec38ca369ba94272c3c9bb4441c33eb188fb0598bd27c3d13a66e19b81ae3784",
    "killina": "c336dd49d221518c32d01211d109ad284419a307c5a77ab227d3c353fd50c36c",
}
DIOCESES = {"sutton": "dublin", "killina": "meath"}


def rule_for(key):
    rules = [r for r in REVIEWED if key in r.names and r.digest == DIGESTS[key]]
    assert len(rules) == 1
    return rules[0]


def make_pdf(path, labels):
    with fitz.open() as pdf:
        for label in labels:
            pdf.new_page().insert_text((50, 50), label)
        pdf.save(path)


@pytest.mark.parametrize("key", DIGESTS)
def test_rule_uses_real_digest_and_holds_the_13_12_week(key):
    rule = rule_for(key)
    assert rule.diocese == DIOCESES.get(key, "ossory")
    assert rule.digest == DIGESTS[key]
    assert rule.kind == "reviewed"
    assert rule.issue == "2026-12-13"


def build_site(tmp_path, key, other_bytes):
    rule = rule_for(key)
    folder = tmp_path / "parishes" / rule.diocese
    folder.mkdir(parents=True)
    single = folder / f"{key}.pdf"
    make_pdf(single, ["wrong one", "wrong two"])
    if other_bytes:
        make_pdf(single, ["the real newsletter"])
    for suffix in ("", "-ocr", "-pdf"):
        (folder / f"{key}{suffix}.html").write_text('<h1>Test</h1><span class="title-line">Test</span>')
    book = tmp_path / "mega_pdf" / f"{rule.diocese}_mega_bulletin.pdf"
    book.parent.mkdir()
    make_pdf(book, ["wrong one", "wrong two", "neighbour"])
    index = book.with_suffix(".pages.json")
    index.write_text(json.dumps({"date": "2026-12-13", "parishes": {
        key: {"start_page": 1, "end_page": 2}, "other": {"start_page": 3, "end_page": 3}}}))
    return rule, folder, single, book, index


@pytest.mark.parametrize("key", DIGESTS)
@pytest.mark.parametrize("other_bytes", [False, True])
def test_hold_fires_only_for_the_reviewed_bytes(tmp_path, key, other_bytes):
    rule, folder, single, book, index = build_site(tmp_path, key, other_bytes)
    # Stand-in bytes for the real file: the rule is identical apart from the digest.
    rule = replace(rule, digest=hashlib.sha256(single.read_bytes()).hexdigest()
                   if not other_bytes else DIGESTS[key])
    row = {"outcome": "ok"}
    status = {"target_date": "2026-12-13", "parishes": {key: row}}
    held = apply_incident(tmp_path, status, rule)
    ranges = json.loads(index.read_text())["parishes"]
    if other_bytes:
        # Other bytes for the same parish (a corrected file) are never held.
        assert held == set() and single.exists() and (folder / f"{key}-ocr.html").exists()
        assert key in ranges and row["outcome"] == "ok"
    else:
        assert held == {key} and not single.exists() and not (folder / f"{key}-ocr.html").exists()
        assert key not in ranges and ranges["other"]["start_page"] == 1
        assert row["outcome"] == "failed"
        assert (folder / f"{key}.html").read_text() == (folder / f"{key}-pdf.html").read_text()
        with fitz.open(book) as pages:
            assert len(pages) == 1 and "neighbour" in pages[0].get_text()


def test_hold_waits_for_its_own_week(tmp_path):
    rule, _, single, _, _ = build_site(tmp_path, "mooncoin", False)
    rule = replace(rule, digest=hashlib.sha256(single.read_bytes()).hexdigest())
    status = {"target_date": "2026-12-20", "parishes": {"mooncoin": {"outcome": "ok"}}}
    assert apply_incident(tmp_path, status, rule) == set()
    assert single.exists()
