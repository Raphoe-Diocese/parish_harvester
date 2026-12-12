from scripts import contact_directory as cd


def test_verified_public_contacts_survive_ocr_heading_pollution(monkeypatch):
    monkeypatch.setattr(cd, "_parish_index", lambda _diocese: {})
    issue = "2026-12-06"
    rows = {}
    for number, bad_label in (
        ("01 873 26 99", "Family Carers Ireland"),
        ("0818 222 024", "Volunteer Training"),
        ("0818 44 55 00", "Banna Ceoil"),
        ("01 873 2698", "Unrelated helpline remains unchanged"),
    ):
        key = cd.phone_key(number)
        rows[key] = dict(kind="phone", value=number, href="tel:" + key,
                         label=bad_label, about="Wrong neighbouring topic",
                         context="Choir Practice: Monday nights",
                         # printed three weeks running: a regular contact (Frank 12/12/2026)
                         first="2026-11-22", last=issue, issues=["2026-11-22", "2026-11-29", issue])
    data = {"dioceses": {d: {"Parish": rows} for d in ("raphoe", "meath", "dublin")}}
    index = {r["key"]: r for r in cd.build_model(data)["national"]}
    for key, label in (
        ("+35318732699", "Al-Anon Family Groups"),
        ("+353818222024", "ALONE"),
        ("+353818445500", "Tusla Birth Information and Tracing"),
    ):
        row = index[key]
        assert row["label"] == label
        assert row["href"] == "tel:" + key
        assert cd.phone_key(row["value"]) == key
        assert "Official source" in cd._rows_html([row])
        assert "Choir Practice" not in cd._rows_html([row])
    assert index["+35318732698"]["label"] == "Unrelated helpline remains unchanged"
    assert rows["+35318732699"]["label"] == "Family Carers Ireland"
