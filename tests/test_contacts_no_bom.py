"""Contacts files must be plain UTF-8: several readers use encoding="utf-8",
and a byte-order mark made Ardagh count as 0 parishes in docs/manifest.json."""

from pathlib import Path

PARISHES = Path(__file__).resolve().parent.parent / "parishes"


def test_parish_contacts_have_no_byte_order_mark() -> None:
    with_bom = [
        p.name
        for p in sorted(PARISHES.glob("*_contacts.json"))
        if p.read_bytes().startswith(b"\xef\xbb\xbf")
    ]
    assert with_bom == []
