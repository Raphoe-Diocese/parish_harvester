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
