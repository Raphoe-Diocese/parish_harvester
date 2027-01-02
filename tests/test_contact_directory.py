"""Parish contacts directory (scripts/contact_directory.py, Frank 11/12/2026)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import contact_directory as cd  # noqa: E402


def _page(sections: dict[str, list[str]]) -> str:
    body = []
    for name, lines in sections.items():
        body.append(f'<header class="ocr-parish-masthead" data-parish-name="{name}"><h2 class="ocr-parish-name">{name}</h2></header>')
        for ln in lines:
            if ln.startswith("#"):
                body.append(f'<h4 class="b-sub">{ln[1:]}</h4>')
            else:
                body.append(f"<p>{ln}</p>")
    return '<div class="ocr-body" id="ocr-text">' + "\n".join(body) + "</div>"


def test_phone_keys():
    assert cd.phone_key("074-9548902") == "+353749548902"        # Donegal landline starts 07
    assert cd.phone_key("087 416 4426") == "+353874164426"
    assert cd.phone_key("028 9080 8030") == "+442890808030"
    assert cd.phone_key("048 9080 8030") == "+442890808030"       # NI dialled from the Republic
    assert cd.phone_key("07519 297330") == "+447519297330"
    assert cd.phone_key("+353 (0)74 9731013") == "+353749731013"
    assert cd.phone_key("116 123") == "116123"
    assert cd.phone_key("1800 303 416") == "1800303416"
    assert cd.phone_key("9123770") is None                         # local, no area code


def test_labels_from_heading_name_and_line_above():
    lines = [("Parish Office", "Parish Office"), ("Parish Office", "074-9548902"),
             ("Email", "Email"), ("Email", "pp.annagry@gmail.com"),
             ("", "St Vincent de Paul: If you need assistance from the S.V.P."),
             ("", "contact: 0874153727 ."),
             ("", "For more information please contact Mary on 087 123 4567."),
             ("", "Registered charity CHY7373 087 765 4321")]
    got = {f.key: f.label for f in cd.contacts_in_lines(lines)}
    assert got["+353749548902"] == "Parish Office"
    assert got["pp.annagry@gmail.com"] == "Parish Office"
    assert got["+353874153727"] == "St Vincent de Paul"
    assert got["+353871234567"] == "Mary"
    assert cd.category_for("St Vincent de Paul", "") == "svp"
    assert cd.category_for("Killybegs Men's Shed", "") == "sheds"
    assert cd.category_for("", "Bingo every Friday in the hall") == "bingo"


def test_each_contact_listed_once_and_shared_ones_go_diocese_wide():
    data = cd.load_data(Path("/nonexistent"))
    safeguarding = "Designated Liaison Person: Jane Doe 086 111 2222"
    week = _page({
        "Annagry": ["#Parish Office", "074 111 1111", safeguarding, "Annagry Men's Shed 087 555 0001"],
        "Ardara": ["#Parish Office", "074 222 2222", safeguarding],
        "Glenties": ["#Parish Office", "074 333 3333", safeguarding],
    })
    for issue in ("2026-11-22", "2026-11-29", "2026-12-06"):   # a club is listed once printed in 3 weeks
        cd.ingest_page(data, "raphoe", issue, week)
    # an older week where Ardara's page was filed under the wrong header
    cd.ingest_page(data, "raphoe", "2026-11-01", _page({"Glenties": ["#Parish Office", "074 222 2222"]}))
    model = cd.build_model(data, office={})
    d = model["dioceses"]["raphoe"]
    wide = {r["key"] for r in d["wide"]}
    assert wide == {"+353861112222"}
    owners = {}
    for p in d["parishes"]:
        for r in p["contacts"]:
            assert r["key"] not in owners, "listed twice"
            owners[r["key"]] = p["name"]
    assert owners["+353742222222"] == "Ardara"            # most recent week wins on a tie, not the misfile
    assert owners["+353875550001"] == "Annagry"
    assert "+353861112222" not in owners


def test_pages_render_links_in_new_tabs(tmp_path):
    data = cd.load_data(Path("/nonexistent"))
    for issue in ("2026-11-22", "2026-11-29", "2026-12-06"):
        cd.ingest_page(data, "raphoe", issue, _page({
            "Annagry": ["#Parish Office", "074 111 1111", "Annagry Community Games: www.annagrygames.ie",
                        "Food bank: foodbank@annagry.ie"]}))
    model = cd.build_model(data, office={})
    n = cd.write_site(tmp_path, model, "2026-12-11")
    assert n == 27
    page = (tmp_path / "directory" / "raphoe" / "index.html").read_text(encoding="utf-8")
    assert 'href="tel:+353741111111"' in page
    assert 'href="https://www.annagrygames.ie" target="_blank" rel="noopener"' in page
    assert "Food banks &amp; meals" in page
    assert "11/12/2026" in page                          # UK dates
    index = (tmp_path / "directory" / "index.html").read_text(encoding="utf-8")
    assert 'href="/directory/raphoe/" target="_blank" rel="noopener"' in index


# ---------------------------------------------------------------- Frank 12/12/2026
WEEKS = ("2026-11-22", "2026-11-29", "2026-12-06")


def _parish(model, dio, name):
    return next(p for p in model["dioceses"][dio]["parishes"] if p["name"] == name)


def test_one_off_events_appeals_and_tickets_are_left_out():
    data = cd.load_data(Path("/nonexistent"))
    lines = ["#Parish Office", "074 111 1111",
             "#Christmas Concert", "Tickets €20 from Mary on 087 100 0001.",
             "#Gaza Appeal", "Donations to John 087 100 0002.",
             "#Fair Deal Scheme Talk", "Booking essential please contact Alice Teehan 087 100 0003.",
             "#Cathedral Reroofing Project", "Contact Tom on 087 100 0004.",
             "#Table Quiz", "Friday 27th November. Contact Pat 087 100 0005.",
             "#Annagry Bingo", "Bingo every Friday night, contact 087 100 0006.",
             "#Vacancy for Administrator at a community centre", "Apply to job-contact@example.com."]
    for issue in WEEKS:
        cd.ingest_page(data, "raphoe", issue, _page({"Annagry": lines}))
    # a club printed in one week only is not yet a regular contact
    cd.ingest_page(data, "raphoe", "2026-12-06", _page({"Ardara": ["#Ardara Men's Shed", "087 100 0007"]}))
    model = cd.build_model(data, office={})
    keys = {r["key"] for p in model["dioceses"]["raphoe"]["parishes"] for r in p["contacts"]}
    assert "+353741111111" in keys and "+353871000006" in keys
    for n in range(1, 6):
        assert f"+35387100000{n}" not in keys, n
    assert "+353871000007" not in keys
    assert "job-contact@example.com" not in keys


def test_misread_numbers_and_emails_are_listed_once():
    data = cd.load_data(Path("/nonexistent"))
    for issue in WEEKS[:2]:
        cd.ingest_page(data, "raphoe", issue, _page({"Glenties": [
            "#St Vincent de Paul", "Contact the SVP on 086 065 8310."]}))
    cd.ingest_page(data, "raphoe", WEEKS[2], _page({"Glenties": [
        "#St Vincent de Paul", "Contact the SVP on 086 065 3310.",
        "#Parish Office", "parishofiniskeel@gmail.com", "#Parish Office", "parisho0niskeel@gmail.com"]}))
    cd.ingest_page(data, "raphoe", WEEKS[1], _page({"Glenties": ["#Parish Office", "parishofiniskeel@gmail.com"]}))
    keys = {r["key"] for r in _parish(cd.build_model(data, office={}), "raphoe", "Glenties")["contacts"]}
    assert "+353860658310" in keys and "+353860653310" not in keys     # the reading printed most
    assert "parishofiniskeel@gmail.com" in keys and "parisho0niskeel@gmail.com" not in keys


def test_another_parishs_website_or_email_is_not_filed_under_a_parish():
    data = cd.load_data(Path("/nonexistent"))
    for issue in WEEKS:
        cd.ingest_page(data, "cashel_and_emly", issue, _page({
            "Killenaule & Moyglass": ["#Parish Office", "Email parishcentre@thurlesparish.ie"],
            "Thurles": ["#Parish Office", "Email parishcentre@thurlesparish.ie"]}))
    model = cd.build_model(data, office={})
    assert not any(r["key"] == "parishcentre@thurlesparish.ie"
                   for r in _parish(model, "cashel_and_emly", "Killenaule & Moyglass")["contacts"])
    assert any(r["key"] == "parishcentre@thurlesparish.ie"
               for r in _parish(model, "cashel_and_emly", "Thurles")["contacts"])


def test_junk_labels_are_not_shown():
    assert cd.tidy_label("Hours) for Killenaule and Majella Walsh") == "Majella Walsh"
    assert cd.tidy_label("Parish Office Hours) for Killenaule go") == "Parish office"
    assert cd.tidy_label("Contact 0504 – 35772") == ""
    assert cd.tidy_label("Glasreer, Pree D1 ESTE") == ""
    assert cd.tidy_label("Fy), .focustonysunday | Sam Há &") == ""
    assert cd.tidy_label("To find out more") == ""
    assert cd.tidy_label("WEEKENDS") == ""
    assert cd.tidy_label("FR. Moladh duit, a Chríost") == ""
    assert cd.tidy_label("Donegal Town, Co. Donegal") == ""
    assert cd.tidy_label("Parish email address") == "Parish office"
    assert cd.tidy_label("To Book A Baptism Please") == "Baptisms"
    assert cd.tidy_label("Glaoigh nó téacsáil Mairéad ar") == "Mairéad"
    assert cd.tidy_label("Fr Joseph Ndiraba") == "Fr Joseph Ndiraba"
    assert cd.tidy_label("St Vincent De Paul Bruckless/Dunkineely") == "St Vincent De Paul Bruckless/Dunkineely"
    assert cd.tidy_label("Ph: Mary") == "Mary"
    assert cd.tidy_label("In case of emergency contact the Priest on Duty") == "Priest on duty (emergencies)"
    assert cd.tidy_label("Sincere thanks") == "" and cd.tidy_label("All ages welcome") == ""
    assert cd.tidy_label("Community Employment Programme Va") == "Community Employment Programme"


def test_small_ads_and_cut_off_emails_are_left_out():
    data = cd.load_data(Path("/nonexistent"))
    for issue in WEEKS:
        cd.ingest_page(data, "derry", issue, _page({"Cappagh & Killyclogher Parish": [
            "#Parish Office", "info@cappaghparish.com", "Fr Malachy Gallagher malachy.gallagher@derrydiocese.org",
            "#St Vincent de Paul", "gallagher@derrydiocese.org",
            "#Crazy Paving Expert", "Free quotes 087 123 9999",
            "#Found", "Car key near the bridge, ring 086 068 6048"]}))
    keys = {r["key"] for r in _parish(cd.build_model(data, office={}), "derry", "Cappagh & Killyclogher Parish")["contacts"]}
    assert "info@cappaghparish.com" in keys and "gallagher@derrydiocese.org" not in keys
    assert "malachy.gallagher@derrydiocese.org" not in keys      # there is an office: no priests list (Frank 02/01/2027)
    assert "+353871239999" not in keys and "+353860686048" not in keys


def test_every_parish_gets_basic_contacts_and_a_short_source(tmp_path):
    data = cd.load_data(Path("/nonexistent"))
    for issue in WEEKS:
        cd.ingest_page(data, "cashel_and_emly", issue, _page({
            "Killenaule & Moyglass": ["#Parish Office", "Parish email address: killenauleweb@gmail.com "
                                      "(Newsletter available at www.killenaule.net)"]}))
    office = {"dioceses": {"cashel_and_emly": {"tipperary": {
        "name": "Tipperary", "checked": "2026-12-12", "sources": ["https://cashel-emly.ie/parish/tipperary/"],
        "facebook": ["https://www.facebook.com/TipperaryParish"],
        "contacts": [{"kind": "phone", "key": "+353625111111", "value": "062 5111111", "href": "tel:+353625111111",
                      "label": "Call Now Button", "context": "Call Now Button: 062 5111111", "source": "https://cashel-emly.ie/parish/tipperary/"}]}}}}
    (tmp_path / "parishes" / "cashel_and_emly").mkdir(parents=True)
    (tmp_path / "parishes" / "cashel_and_emly" / "killenaulemoyglass.html").write_text("x", encoding="utf-8")
    (tmp_path / "parishes" / "cashel_and_emly" / "killenaulemoyglass.pdf").write_bytes(b"%PDF")      # its newsletter of this week
    model = cd.build_model(data, site=tmp_path, office=office)   # Tipperary has no newsletter page this week
    cd.write_site(tmp_path, model, "2026-12-12")
    page = (tmp_path / "directory" / "cashel-and-emly" / "index.html").read_text(encoding="utf-8")
    kill = page[page.index("<h2>Killenaule &amp; Moyglass</h2>"):]
    kill = kill[:kill.index("</section>")]
    assert "last printed" not in kill.lower()          # Frank 02/01/2027: no dates on the page
    assert "Parish office" in kill and 'href="mailto:killenauleweb@gmail.com"' in kill
    assert 'href="/parishes/cashel_and_emly/killenaulemoyglass.html" target="_blank" rel="noopener">newsletter</a>' in kill
    assert "<q>" not in page and "Newsletter available at" not in page      # no quoted newsletter text
    assert 'href="tel:+35361317327"' in kill                                 # SVP Mid West regional office
    tipp = page[page.index("<h2>Tipperary</h2>"):]
    tipp = tipp[:tipp.index("</section>")]
    assert "We couldn’t find this week’s newsletter — basic contacts only." in tipp
    assert 'href="tel:+353625111111"' in tipp
    assert "Now Button" not in tipp
    assert 'href="https://cashel-emly.ie/parish/tipperary/" target="_blank" rel="noopener">diocese website</a>' in tipp
    assert "checked" not in tipp
    assert 'href="https://www.facebook.com/TipperaryParish" target="_blank" rel="noopener">Facebook</a>' in tipp
    assert 'id="svp-offices"' in page


def test_a_schools_mail_in_a_newsletter_is_not_the_parish_office():
    data = cd.load_data(Path("/nonexistent"))
    for issue in WEEKS:
        cd.ingest_page(data, "kerry", issue, _page({"Rathmore": [
            "#Parish Office", "If you wish to express your viewpoint on the proposal, please write to office@hollymountns.ie",
            "Parish email address: rathmoreparish@gmail.com"]}))
    model = cd.build_model(data, office={})
    rathmore = next(p for p in model["dioceses"]["kerry"]["parishes"] if p["name"] == "Rathmore")
    assert [c["key"] for c in rathmore["contacts"] if c["kind"] == "email"] == ["rathmoreparish@gmail.com"]


def test_a_card_promises_this_weeks_newsletter_only_where_there_is_one(tmp_path):
    folder = tmp_path / "parishes" / "dromore"
    folder.mkdir(parents=True)
    (folder / "newry.html").write_text("x", encoding="utf-8")
    (folder / "newry.pdf").write_bytes(b"%PDF")
    (folder / "saval.html").write_text('<meta name="pp-holding-page"><a class="pp-go" data-kind="here" href="newry.html" style="x">'
                                       "Read this week's Newry newsletter</a>", encoding="utf-8")
    (folder / "dromara.html").write_text('<meta name="pp-holding-page"><h2>We couldn’t find this week’s newsletter.</h2>', encoding="utf-8")
    here = lambda key: cd.newsletter_here(tmp_path, f"/parishes/dromore/{key}.html")  # noqa: E731
    assert here("newry") == ("This week’s newsletter", "/parishes/dromore/newry.html")
    assert here("saval") == ("This week’s newsletter (with Newry)", "/parishes/dromore/newry.html")
    assert here("dromara") is None and cd.newsletter_here(tmp_path, None) is None
    data = cd.load_data(Path("/nonexistent"))
    for issue in WEEKS:
        cd.ingest_page(data, "dromore", issue, _page({"Dromara": ["#Parish Office", "Parish email address: dromaraoffice@gmail.com"]}))
    cd.write_site(tmp_path, cd.build_model(data, site=tmp_path, office={}), "2026-12-12")
    page = (tmp_path / "directory" / "dromore" / "index.html").read_text(encoding="utf-8")
    card = lambda name: page[page.index(f"<h2>{name}</h2>"):].split("</section>")[0]  # noqa: E731
    assert "This week’s newsletter" not in card("Dromara") and "dromara.html" not in card("Dromara")
    assert "Source: newsletter" in card("Dromara")       # still said where it came from
    assert ">This week’s newsletter (with Newry)</a>" in card("Saval") and "We couldn’t find" not in card("Saval")


def test_five_digit_local_numbers_and_office_names():
    assert cd.phone_key("062 52727") == "+3536252727"          # Tipperary still has five-digit numbers
    assert cd.phone_key("0749 1234") is None
    assert cd.phone_key("027 56398") == cd.phone_key("+353 27 56398") == cd.phone_key("02756398") == "+3532756398"      # Bantry
    assert cd.phone_key("(098) 25551") == "+3539825551" and cd.phone_key("047-81122") == "+3534781122"      # Westport, Monaghan
    assert cd.phone_key("02 29 12 31") is None                 # the numbers of a draw
    assert cd.far_from("+3539721154", "kildare_and_leighlin") and not cd.far_from("+3539721154", "killala")   # a slip on Bagenalstown's page
    assert not cd.far_from("+3532756398", "cork_and_ross") and not cd.far_from("+353214346711", "raphoe")
    assert cd.phone_key("028 9269 2218") == "+442892692218"    # Northern Ireland, not Skibbereen
    rows = [
        {"kind": "phone", "key": "+35350421497", "value": "0504 21497", "label": "Parish office", "raw_label": "",
         "context": "T: 0504 21497"},
        {"kind": "phone", "key": "+35350422505", "value": "0504 22505", "label": "Very Rev. James Purcell PP",
         "raw_label": "Very Rev. James Purcell PP", "context": "Tel: 0504 22505 E-mail office: jim@x.ie"},
        {"kind": "email", "key": "jim@x.ie", "value": "jim@x.ie", "label": "Parish office", "raw_label": "",
         "context": "Tel: 0504 22505 E-mail office: jim@x.ie"},
        {"kind": "phone", "key": "+35350422229", "value": "0504 22229", "label": "Thurles Parish Centre",
         "raw_label": "Thurles Parish Centre", "context": "Thurles Parish Centre: Tel: 0504 22229"},
    ]
    got = cd.best_office(rows, phones=2)
    assert [r["value"] for r in got] == ["0504 22229", "0504 22505", "jim@x.ie"]   # office, priest; not the stray
    assert got[-1]["label"] == "Very Rev. James Purcell PP"                     # email printed with his number


def test_svp_regional_office_for_every_diocese():
    assert set(cd.DIOCESE_SVP) == set(cd.DIOCESES)
    for regions in cd.DIOCESE_SVP.values():
        assert regions and all(r in cd.SVP_REGIONS for r in regions)
    for name, counties, phone, email, src in cd.SVP_REGIONS.values():
        assert cd.phone_key(phone) and "@" in email and src.startswith("https://")


def test_event_dates_are_read():
    got = cd.dates_in("Nov. 25th, 6.00pm - 9.30pm, TUS Thurles", "2026-11-22")
    assert got and got[0].isoformat() == "2026-11-25"
    assert cd.dates_in("Tuesday 10th December at 2:30pm", "2026-11-11")[0].isoformat() == "2026-12-10"
    assert cd.dates_in("before 31 October", "2026-10-25")[0].isoformat() == "2026-10-31"
    assert cd.dates_in("Parish Office open Monday to Friday 10am – 1pm", "2026-12-06") == []


def test_clear_name_says_what_a_number_is_for():
    """Frank, 02/01/2027: odd names out, one line per role."""
    def row(label, category="office", kind="phone", key="+353740000000", **extra):
        return {"label": label, "category": category, "kind": kind, "key": key, **extra}
    assert cd.clear_name(row("Parish OÀce"), "") == "Parish office"
    assert cd.clear_name(row("Quill Plume"), "") == ""                       # who is this? left out
    assert cd.clear_name(row("Quill Plume", official="diocese website"), "") == "Parish contact"
    assert cd.clear_name(row("Disable Preloader", kind="email", key="parishoffice@x.ie"), "") == "Parish office"
    assert cd.clear_name(row("LIFELINE ( For those in despair )", "helplines"), "") == "Lifeline"
    assert cd.clear_name(row("ST VINCENT de PAUL Helpline", "svp"), "") == "St Vincent de Paul"
    assert cd.clear_name(row("Mass cards also available", "community"), "") == ""
    assert cd.clear_name(row("Annagry Community Games", "community", "web"), "") == "Annagry Community Games"


def test_one_line_per_name_and_each_number_once():
    rows = [{"label": "Parish office", "kind": "phone", "key": k, "newsletter": n}
            for k, n in (("+353741111111", "a"), ("+353741111111", "b"), ("+353742222222", "b"))]
    groups = cd._group_rows(rows)
    assert len(groups) == 1 and {r["key"] for r in groups[0][1]} == {"+353741111111", "+353742222222"}


def test_the_role_printed_with_a_name_is_kept():
    r = {"label": "Quill Plume", "said": "Parish Office: Quill Plume", "category": "office", "kind": "phone", "key": "+353740000001"}
    assert cd.clear_name(r, "") == "Parish office"
    assert cd.clear_name(dict(r, said="Vetting Office"), "") == "Vetting office"


def test_an_office_row_under_another_heading_joins_the_office():
    r = {"label": "Parish Office", "category": "church_groups", "kind": "phone", "key": "+353740000002",
         "value": "074 000 0002"}
    p = {"name": "Fernhill", "contacts": [r], "official": []}
    cd.keep_useful(p)
    assert [x["category"] for x in p["contacts"]] == ["office"]


def test_parishes_with_more_than_the_basics_are_marked():
    assert cd.has_extras({"contacts": [{"category": "sheds"}]})
    assert not cd.has_extras({"contacts": [{"category": "office"}, {"category": "svp"}]})


def test_hand_fixes_touch_only_their_own_parish():
    def card(name, stem):
        row = {"kind": "phone", "key": "+353539123337", "value": "053 9123337", "href": "tel:+353539123337",
               "label": "Parish office", "category": "office", "last": ""}
        return {"name": name, "newsletters": [(f"/parishes/ferns/{stem}.html", "")], "contacts": [row],
                "official": [], "svp": []}
    model = {"dioceses": {"ferns": {"parishes": [card("Clonard", "clonard"), card("Other", "other")]}}}
    fixes = {"note": "x", "ferns": {"clonard": {"remove": ["+353539123337"],
                                                "add": [["food", "Meals on Wheels", "053 912 3337"]]},
                                    "nowhere": {}}}
    assert cd.apply_fixes(model, fixes) == ["ferns/nowhere"]
    fixed, other = model["dioceses"]["ferns"]["parishes"]
    assert [(r["category"], r["label"], r["key"]) for r in fixed["contacts"]] == [
        ("food", "Meals on Wheels", "+353539123337")]
    assert other["contacts"][0]["category"] == "office"


def test_hand_fix_file_is_usable():
    import json
    saved = json.loads((cd.ROOT / "parishes" / "directory_fixes.json").read_text(encoding="utf-8"))
    for dio, parishes in saved.items():
        if dio == "note":
            continue
        assert dio in cd.DIOCESES
        for fix in parishes.values():
            assert all(fix.get("remove", []))
            for category, label, value in fix.get("add", []):
                assert category in cd.CATEGORY_HEAD and label
                assert "@" in value or cd.phone_key(value), value
