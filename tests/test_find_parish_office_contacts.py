"""Parish office contacts from diocese pages and parish websites (Frank 12/12/2026)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import find_parish_office_contacts as f  # noqa: E402

CARD = """<html><header><a href="tel:0504 21512">050 421 512</a></header>
<nav><a href="https://www.facebook.com/cashelemly">Facebook</a></nav>
<main><h2>Parish of {name}</h2>
<p>Very Rev. James O'Donnell PP<br>Tel: {tel}<br>M: 086 818 47 87<br>
Email: <a href="mailto:{email}">{email}</a></p>
<h3>Schools</h3><p>Ballinure NS, T: 052 9156807</p><p>Fax: 052 9100000</p>
<a href="https://www.facebook.com/{fb}/">Our Facebook</a>
<a href="https://www.facebook.com/sharer.php?u=x">Share</a></main>
<footer>Archbishop's House, Thurles. Tel: 0504 21512 Email: office@cashel-emly.ie
<a href="https://www.facebook.com/cashelemly">Facebook</a></footer></html>"""


def _card(name, tel, email, fb):
    return CARD.format(name=name, tel=tel, email=email, fb=fb)


def test_card_contacts_without_header_footer_school_or_fax():
    got = f.contacts_on_page(_card("Killenaule", "052 9156244", "jimmy@gmail.com", "KillenauleParish"),
                             "https://cashel-emly.ie/parish/killenaule-moyglass/", skip_furniture=True)
    keys = {c["key"]: c["label"] for c in got["contacts"]}
    assert keys.keys() == {"+353529156244", "+353868184787", "jimmy@gmail.com"}
    assert keys["+353529156244"] == "Very Rev. James O'Donnell PP"
    assert got["facebook"] == ["https://www.facebook.com/KillenauleParish"]


def test_furniture_and_other_parishes_addresses_are_dropped():
    rows = {"cashel_and_emly": {
        "a": {"display_name": "A", "diocese_card": "https://cashel-emly.ie/parish/a/"},
        "b": {"display_name": "B", "diocese_card": "https://cashel-emly.ie/parish/b/"},
        "c": {"display_name": "C", "diocese_card": "https://cashel-emly.ie/parish/c/"},
        "thurles": {"display_name": "Thurles", "website": "http://www.thurlesparish.ie/"},
    }}
    shared = "Diocesan Safeguarding 0504 999999"
    results = []
    for key, tel in (("a", "062 511111"), ("b", "062 522222"), ("c", "062 533333")):
        page = _card(key, tel, "parishcentre@thurlesparish.ie" if key == "a" else f"{key}parish@gmail.com", key)
        page = page.replace("<h3>Schools</h3>", f"<p>{shared}</p>")
        url = f"https://cashel-emly.ie/parish/{key}/"
        job = {"diocese": "cashel_and_emly", "key": key, "name": key, "cards": [url], "sites": []}
        results.append({"job": job, "pages": [("card", url, f.contacts_on_page(page, url, True))], "errors": []})
    out = f.combine(results, rows, "2026-12-12")["cashel_and_emly"]
    a = {c["key"] for c in out["a"]["contacts"]}
    assert "+35362511111" in a                            # parish A's own office number
    assert "+353504999999" not in a                       # on all three cards: diocese furniture
    assert "+353868184787" not in a                       # the same mobile printed on every card: furniture
    assert "parishcentre@thurlesparish.ie" not in a       # Thurles's own address, not parish A's
    assert {c["key"] for c in out["b"]["contacts"]} >= {"bparish@gmail.com"}
    assert out["a"]["facebook"] == ["https://www.facebook.com/a"]
    assert out["a"]["checked"] == "2026-12-12"


def test_plan_reads_own_cards_and_own_sites_only():
    rows = {"tuam": {
        "x": {"display_name": "X", "diocese_card": "https://tuamarchdiocese.org/parish-details/?page=p&parishID"},
        "y": {"display_name": "Y", "diocese_card": "https://tuamarchdiocese.org/parish-details/?page=p&parishID",
              "website": "https://www.yparish.ie/newsletter/"},
    }}
    jobs = {j["key"]: j for j in f.plan(rows)}
    assert "x" not in jobs                                # a list page shared by every parish is not read
    assert jobs["y"]["sites"] == ["https://www.yparish.ie/newsletter/"] and jobs["y"]["cards"] == []


def test_email_label_is_not_the_number_before_it():
    got = f.contacts_on_page("<p>Tel: 0504 22505 E-mail office: jim@gmail.com</p>", "https://x.ie/", False)
    email = next(c for c in got["contacts"] if c["kind"] == "email")
    assert "0504" not in email["label"]


def test_contact_pages_found_on_own_site():
    anchors = [("https://www.yparish.ie/contact-us/", "Contact"), ("https://other.ie/contact", "Contact"),
               ("https://www.yparish.ie/news/", "News"), ("https://www.yparish.ie/parish-office", "Office")]
    assert f.contact_pages(anchors, "https://www.yparish.ie/") == [
        "https://www.yparish.ie/contact-us/", "https://www.yparish.ie/parish-office"]


def test_empty_result_keeps_last_good_one_and_unlisted_parish_goes():
    old = {"dioceses": {"dublin": {
        "balbriggan": {"name": "Balbriggan", "checked": "2026-12-05", "sources": [], "facebook": [],
                       "contacts": [{"kind": "phone", "key": "+35318412116", "value": "01 8412116"}]},
        "gone": {"name": "Gone", "checked": "2026-12-05", "sources": [], "facebook": [], "contacts": []}}}}
    new = {"dublin": {"balbriggan": {"name": "Balbriggan", "checked": "2026-12-12", "sources": ["x"],
                                     "facebook": [], "contacts": []}}}
    rows = {"dublin": {"balbriggan": {"display_name": "Balbriggan"}}}
    got = f.merge_runs(old, new, rows, "2026-12-12")["dioceses"]["dublin"]
    assert got["balbriggan"]["contacts"] and got["balbriggan"]["checked"] == "2026-12-05"
    assert "gone" not in got


NAAS = """<div class="parish-box"><h1> Parish of Naas </h1><h6>Parish Priest</h6><p>Liam Morgan PP VF</p><h6>Address</h6><address>Naas</address>
<h6>Contact</h6> <ul> <li><a href="tel:+353 45 879730">T: +353 45 879730</a></li> <li> <a href="mailto: office@naasparish.net"> Email Us </a> </li>
<li><a href="https://www.naasparish.ie" target="_blank"> Go to our website </a></li></ul></div>
<h4>St Corban's</h4><p>Paul Ennis</p><p>T: 045-875311 <a href="mailto:office@stcorbansbns.ie">Email us</a> <a href="https://x.ie">Go to our website</a></p>"""
CORK = """<h2>Parish Office</h2> <h3>Telephone: 021-4346711</h3> <p>Office Hours<br />Fax: 021 4000000</p> <h3>Address</h3><p>Western Road</p>
<h3>Sacristy</h3><p>021 4999999</p>"""


def test_the_offices_own_lines_come_before_the_schools_on_the_same_page(monkeypatch):
    """Naas, 23/12/2026: the numbers of six principals were kept as the parish office and the office's own was cut off."""
    own = f.own_lines(NAAS, "https://www.kandle.ie/parish/naas/")
    assert [(c["kind"], c["key"], c["label"]) for c in own] == [("phone", "+35345879730", "Parish office"), ("email", "office@naasparish.net", "Parish office")]
    assert [c["key"] for c in f.own_lines(CORK, "https://corkandross.org/parishes/sacred-heart")] == ["+353214346711"]
    assert f.own_lines(CARD, "https://cashel-emly.ie/parish/x/") == []
    monkeypatch.setattr(f, "fetch", lambda url, timeout=15: NAAS)
    # one office for three parishes: its number stands on three cards and is still theirs
    jobs = [{"diocese": "kildare_and_leighlin", "key": k, "name": k.title(), "cards": [f"https://www.kandle.ie/parish/{k}/"], "sites": []}
            for k in ("naas", "sallins", "kill")]
    made = f.combine([f.run_job(job) for job in jobs], {}, "2026-12-23")["kildare_and_leighlin"]
    for key in ("naas", "sallins", "kill"):
        assert [c["key"] for c in made[key]["contacts"] if c.get("own")] == ["+35345879730", "office@naasparish.net"], key
        assert made[key]["contacts"][0]["key"] == "+35345879730"


def test_a_number_that_says_it_is_somebody_elses_is_not_the_parish_office():
    """Killeigh's "Parish office" was "Revolut Instalment To Kevin at 087 ..." (referee, 23/12/2026)."""
    import contact_directory as cd

    said = lambda context, label="", name="Killeigh": cd.said_plainly({"context": context, "label": label}, name)  # noqa: E731
    for other in ("Revolut Instalment To Kevin at 087 1111111", "MABS - (0761) 07 20 00", "HSE: 053 943 0100", "Gretta- 086 1111111. Easter- 086 2222222.",
                  "Parish Hall booking Phone James at 087 1111111", "Would you like to join the Parish Folk Group? Please contact Trina 085 1111111",
                  "Tel. +353 (0) 1 4082568 (Civil Letter of Freedom for marriage abroad)", "PIONEERS: (087) 1111111"):
        assert not said(other), other
    assert not said("Tel: 059 647 3131", "Parish Historian") and not said("087 1111111", "For more information, please contact Eileen")
    for own in ("021 4778055", "Tel: 066 1234567", "Parish Mobile: 085-1111111", "Call us on: 043 668 6270 or complete the form below...", "Call Now Button",
                "31 Herbert Avenue, Dublin 4, D04 X2W6 \u2022 Email: [email protected]; Mobile: 086-1111111", "Killeigh 057 1111111 / Rahan: 057 2222222",
                "Tel \u2013 068 21188 / E-mail \u2013 listowel@dioceseofkerry.ie", "Monday to Thursday 9am-2pm (01 8423865) and"):
        assert said(own), own
    assert said("01 847 7740", "DONATE")      # a word of the website's menu on the line above


def test_no_other_number_is_guessed_to_be_the_office_when_its_own_is_known(tmp_path):
    import contact_directory as cd

    row = lambda value, label, **more: {"kind": "phone", "key": cd.phone_key(value), "value": value, "href": "tel:x", "label": label,  # noqa: E731
                                        "context": more.pop("context", label), "source": more.pop("source", "https://www.kandle.ie/parish/naas/"), **more}
    mail = {"kind": "email", "key": "naasparish@gmail.com", "value": "naasparish@gmail.com", "href": "mailto:x", "label": "", "context": "Email the Parish",
            "source": "https://www.kandle.ie/parish/naas/"}
    office = {"dioceses": {"kildare_and_leighlin": {"naas": {"name": "Naas", "checked": "2026-12-23", "contacts": [
        row("045 444444", "Parish Historian", context="Tel: 045 444444", source="https://www.naasparish.ie/contact"),
        row("045 111111", "", context="T: 045 111111"), row("045 222222", "Fr Joe Bloggs CC"), row("045 879730", "Parish office", own=True),
        row("045 333333", "", context="Phone: 045 333333", source="https://www.naasparish.ie/contact"), mail]}}}}
    model = cd.build_model(cd.load_data(tmp_path / "none"), site=tmp_path, office=office)
    naas = next(p for p in model["dioceses"]["kildare_and_leighlin"]["parishes"] if p["name"] == "Naas")
    # what the parish's own website gives stays, and so does a mail: Ballyphehane's stood there as "Email the Parish"
    assert {c["value"] for c in naas["official"]} == {"045 879730", "045 333333", "naasparish@gmail.com"}      # no curate where there is an office (Frank 02/01/2027)
    assert naas["official"][0]["value"] == "045 879730"
