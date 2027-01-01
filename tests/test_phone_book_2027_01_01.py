"""The Parish Phone Book builds, and researched cards never double a number (Frank, 01/01/2027)."""
from scripts import phone_book


def test_builds_every_parish(tmp_path):
    book = phone_book.book_data()
    parishes = phone_book.load("contact_newsletters.json")["dioceses"]
    assert all(set(ps) <= set(book[d]["p"]) for d, ps in parishes.items())
    assert all("116 123" in body for d in book.values() for _, body in d["p"].values())
    phone_book.main(tmp_path)
    assert (tmp_path / "phone-book" / "index.html").is_file()


def test_merge_skips_a_number_already_there():
    body = '<details><summary>Quill</summary><a href="tel:0000000001">a</a></details>'
    card = '<div class="card"><a href="tel:0000000001">a</a></div>'
    assert phone_book.merge(body, {"Quill": [card]}) == body
    assert "tel:0000000002" in phone_book.merge(body, {"Plume": [card.replace("1", "2")]})


def test_every_parish_has_a_contact():
    bare = [name for d in phone_book.book_data().values() for name, body in d["p"].values() if "We do not have a contact" in body]
    assert bare == []


def test_office_cards_leave_lay_people_off():
    rows = [{"kind": "phone", "label": "Quill Plume", "value": "000 000 0001", "context": ""},
            {"kind": "phone", "label": "Organist: Fern", "value": "000 000 0002", "context": ""},
            {"kind": "phone", "label": "Parish office", "value": "000 000 0003", "context": ""}]
    out = phone_book.office_cards(rows)
    assert "0003" in out and "0001" not in out and "0002" not in out


def test_local_extras_name_real_parishes():
    book = phone_book.book_data()
    for d, parishes in phone_book.load("phone_book_local.json").items():
        assert set(parishes) == set(book[d]["p"])
