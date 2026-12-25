"""No more dead ends (Frank, 22/12/2026): "All the parish webpages should have a link to the original bulletin, and if we
haven't got it then it should be stated beforehand as it's wasting a reader's time."""
import json
import re
import subprocess
from datetime import date
from pathlib import Path

import pytest

from harvester import parish_links as pl
from harvester.discovery_identity import not_a_parish_site
from scripts import add_holding_pages as hp
from scripts import diocese_links as dl
from scripts import enrich_site, inject_page_heroes, inject_signup_box, mass_times_page
from scripts import site_header as sh

ROOT = Path(__file__).resolve().parent.parent
HEAD = '<html><head>\n</head><body><header class="header has-hero"><a class="back-link" href="../../dioceses/cloyne/index.html">b</a><h1>{n}</h1>{note}</header>'


def page(name, note="", text="words", panel=True):
    body = f'<h2 class="section-heading">Original PDF</h2><div id="panel-pdf"></div><div id="panel-ocr"><div id="ocr-panel"><p>{text}</p></div></div>' if panel else ""
    return HEAD.format(n=name, note=note) + body + "<footer></footer></body></html>"


# ── The honest links ────────────────────────────────────────────────────
@pytest.mark.parametrize("url, found", [
    ("https://www.malahideparish.ie/newsletters/", ("newsletter", "https://www.malahideparish.ie/newsletters/")),
    ("https://www.malahideparish.ie/wp-content/uploads/2026/12/20-December.pdf", ("site", "https://www.malahideparish.ie/")),
    ("https://ossory.ie/parishes/johnstown/", ("diocese", "https://ossory.ie/parishes/johnstown/")),
    ("https://www.dioceseofmeath.ie/map-of-parishes", None),  # every parish's, so not this one's page
    ("https://www.kilmorediocese.ie/ballinaglera/", None),  # the diocese's own list leads there and the page is gone
    ("https://www.facebook.com/downandconnor", None),  # the diocese's own page
    ("https://www.facebook.com/lurganparish", ("facebook", "https://www.facebook.com/lurganparish")),
    ("https://malinparish.ie/", None),
    ("https://www.churchservices.tv/", None),
    ("https://mcn.live/Camera/st-michaels-church-portarlington", ("webcam", "https://mcn.live/Camera/st-michaels-church-portarlington")),
    ("https://www.newtownandkill.com/", None),  # no such website any more (parish_links.json)
    ("not an address", None),
])
def test_what_an_address_is(url, found):
    assert pl.place("dublin", "x", url) == found


def test_a_parish_never_gets_the_website_of_its_namesake_in_another_diocese():
    assert ("site", "https://donaghmoreparish.org/") in pl.links("dromore", "donaghmore")
    assert not any("donaghmoreparish" in url for _, url in pl.links("armagh", "donaghmore"))
    assert not any("churchtownparish.com" in url for _, url in pl.links("cloyne", "churchtownliscarroll"))
    assert pl.links("ossory", "johnstownossory") == [("diocese", "https://ossory.ie/parishes/johnstown/")]


def test_a_hotel_a_charity_and_a_village_website_are_not_the_parish_website():
    assert pl.place("armagh", "lordship", "https://www.ballymascanlon.com/") is None
    assert pl.place("cork_and_ross", "sacredheart-cork", "https://www.mscmissions.ie/") is None
    assert pl.place("ferns", "taghmon", "https://taghmon.ie/newsletter-friday-12th-december-2025/") == ("village", "https://taghmon.ie/")
    assert pl.place("ossory", "aghaviller", "https://stoneyford.ie/category/parish-newsletter/")[0] == "newsletter"
    assert pl.links("armagh", "lordship")[0][0] == "facebook"


def test_a_webcam_page_only_where_the_parish_puts_its_newsletter():
    assert pl.links("kildare_and_leighlin", "portarlington")[0] == ("webcam", "https://mcn.live/Camera/st-michaels-church-portarlington")
    assert not any(kind == "webcam" for kind, _ in pl.links("achonry", "swinford"))  # its camera page has no newsletter


def test_no_school_or_payment_page_is_kept_as_a_parish_website():
    found = json.loads((ROOT / "parishes/found_websites.json").read_text())["parishes"]
    assert [k for k, row in found.items() if not_a_parish_site(row.get("website") or "")] == []


def test_the_diocese_website_only_when_nothing_else_is_known(tmp_path):
    (tmp_path / "parishes/recipes/ferns").mkdir(parents=True)
    (tmp_path / "parishes/parish_links.json").write_text(json.dumps({"dioceses": {"ferns": "https://ferns.ie/"}}))
    assert pl.links("ferns", "newplace", root=tmp_path) == [("front", "https://ferns.ie/")]
    assert pl.links("ferns", "newplace", {"url": "https://newplaceparish.ie/"}, root=tmp_path) == [("site", "https://newplaceparish.ie/")]


def test_the_original_is_the_file_itself_as_a_reader_can_open_it():
    assert pl.original({"url": "https://drive.google.com/uc?export=download&id=1hvnRSoYQ9qlvL3BrAsWG3xVYSo0ni4Ev"}) == \
        "https://drive.google.com/file/d/1hvnRSoYQ9qlvL3BrAsWG3xVYSo0ni4Ev/view"
    assert pl.original({"url": "https://a.ie/n.pdf"}) == "https://a.ie/n.pdf" and pl.original({}) == ""


# ── A neighbour's newsletter ────────────────────────────────────────────
def test_a_pair_found_by_reading_counts_only_while_the_newsletter_names_the_parish(tmp_path):
    (tmp_path / "parishes").mkdir()
    (tmp_path / "parishes/neighbour_newsletters.json").write_text(json.dumps({"parishes": {
        "clonfert/kilnadeema": {"in": "loughrea", "how": "joint"}, "clonfert/lusmagh": {"in": "loughrea", "how": "times"},
        "clonfert/tynagh": {"in": "loughrea", "how": "joint", "until": "2026-01-01"}}}))
    pages = tmp_path / "site/parishes"
    (pages / "clonfert").mkdir(parents=True)
    their = pages / "clonfert/loughrea.html"
    their.write_text("<p>Parish Notices - KILNADEEMA AND AILLE. Lusmagh 6pm. Tynagh.</p>")
    ask = lambda: pl.newsletter_with("clonfert", "kilnadeema", "Kilnadeema & Aille", pages, root=tmp_path)  # noqa: E731
    assert ask() == "loughrea"
    assert pl.newsletter_with("clonfert", "tynagh", "Tynagh", pages, root=tmp_path) == ""  # that edition is over
    assert pl.newsletter_with("clonfert", "lusmagh", "Lusmagh", pages, root=tmp_path) == ""  # only its Mass times are there
    assert pl.times_with("clonfert", "lusmagh", "Lusmagh", pages, root=tmp_path) == "loughrea"
    their.write_text("<p>Loughrea only</p>")
    assert ask() == ""


def test_nobody_is_sent_to_a_neighbour_that_has_no_newsletter_either(tmp_path, monkeypatch):
    """Sunday 27/12/2026: the neighbour's page still shows last week's, or its newsletter was taken down after the pages were made."""
    pages = tmp_path / "parishes/clonfert"
    pages.mkdir(parents=True)
    monkeypatch.setattr(hp, "ROWS", {"loughrea": {"display_name": "Loughrea", "diocese": "Clonfert Diocese", "outcome": "ok"}})
    monkeypatch.setattr(hp, "OK_KEYS", {"loughrea"})
    ask = lambda *_: "loughrea"  # noqa: E731
    (pages / "loughrea.html").write_text(page("Loughrea"))
    assert hp._shared("clonfert", ["kilnadeema"], pages, ask) == ("Loughrea", "loughrea.html")
    (pages / "kilnadeema.html").write_text(hp.holding_page("Kilnadeema", "clonfert", "", shared=("Loughrea", "loughrea.html")))
    assert hp.lead_nowhere(pages, "loughrea") == 1
    left = (pages / "kilnadeema.html").read_text()
    assert "We couldn't find this week's newsletter." in left and "loughrea.html" not in left
    (pages / "loughrea.html").write_text(page("Loughrea", '<p class="stale-note">This is the newsletter from 20/12/2026</p>'))
    assert hp._shared("clonfert", ["kilnadeema"], pages, ask) is None


def test_a_newsletter_taken_down_is_not_named_for_its_mass_times_either(tmp_path):
    page_ = tmp_path / "portroe.html"
    page_.write_text(hp.holding_page("Portroe", "killaloe", "", links=[], times=("Nenagh", "nenagh.html")))
    assert hp.lead_nowhere(tmp_path, "nenagh") == 1
    assert "nenagh.html" not in page_.read_text() and "We couldn't find this week's newsletter." in page_.read_text()


def test_the_full_newsletter_of_a_diocese_leads_where_the_diocese_page_leads(tmp_path, monkeypatch):
    index, viewer = tmp_path / "dioceses/cork-and-ross/index.html", tmp_path / "bulletins/cork_and_ross-2026-12-20.html"
    index.parent.mkdir(parents=True)
    viewer.parent.mkdir()
    index.write_text('<a class="parish-link" href="../../parishes/cork_and_ross/sacredheart-cork.html">Sacred Heart</a>')
    viewer.write_text('<a class="parish-link" href="https://www.mscmissions.ie/" target="_blank" rel="noopener noreferrer">Sacred Heart</a>'
                      '<a class="parish-link" href="https://unknown.ie/">Nobody</a>')
    assert hp.same_links_in_viewers(tmp_path) == 1
    out = viewer.read_text()
    assert '<a class="parish-link" href="../parishes/cork_and_ross/sacredheart-cork.html">Sacred Heart</a>' in out
    assert "mscmissions" not in out and "https://unknown.ie/" in out and hp.same_links_in_viewers(tmp_path) == 0
    # the two lists do not always use the same words for a parish, and an old paper is never led to
    monkeypatch.setitem(hp.ROWS, "monaghanrackwallace", {"display_name": "Monaghan & Rackwallace (Tyholland)", "diocese": "Cork and Ross Diocese"})
    (tmp_path / "parishes/cork_and_ross").mkdir(parents=True)
    (tmp_path / "parishes/cork_and_ross/monaghanrackwallace.html").write_text("x")
    viewer.write_text('<a class="parish-link" href="https://m.com/uploads/2026/08/23082026.pdf" target="_blank" rel="noopener noreferrer">Monaghan &amp; Rackwallace '
                      '(includes Tyholland)</a><a class="parish-link" href="https://n.ie/old.pdf">Nobody</a>')
    assert hp.same_links_in_viewers(tmp_path, {}) == 1
    assert viewer.read_text() == '<a class="parish-link" href="../parishes/cork_and_ross/monaghanrackwallace.html">Monaghan &amp; Rackwallace (includes Tyholland)</a>Nobody'


def test_no_hotel_and_no_school_stands_as_the_parish_office():
    from scripts import contact_directory as cd

    row = lambda value, context, source, kind="phone": {"kind": kind, "value": value, "context": context, "source": source}  # noqa: E731
    kandle = "https://www.kandle.ie/parish/allen/"
    assert cd.not_the_office(row("045 433230", "T: 045 433230 Email us Go to our website", kandle))
    assert cd.not_the_office(row("scoilepn16@gmail.com", "T: 057-8731865 Email us", kandle, "email"))
    assert cd.not_the_office(row("office@broadfordns.com", "Email Us", "https://www.killaloediocese.ie/parish/broadford/", "email"))
    assert cd.not_the_office(row("+353 (0)42 9358200", "please contact the events team", "https://www.ballymascanlon.com/"))
    assert not cd.not_the_office(row("+353 45 450501", "T: +353 45 450501", kandle))
    assert not cd.not_the_office(row("allenparishoffice@gmail.com", "Email Us", kandle, "email"))
    # the parish's own address stays, whoever's website it is on; another parish's on the same page does not
    msc = "https://www.mscmissions.ie/contact-us/"
    assert not cd.not_the_office(row("sacredheartparishcork@mscmissions.ie", "Email: sacredheartparishcork@mscmissions.ie", msc, "email"), "sacredheart-cork")
    assert cd.not_the_office(row("ballinfoyleparish@gmail.com", "Email: ballinfoyleparish@gmail.com", msc, "email"), "sacredheart-cork")
    assert cd.not_the_office(row("021 4516874", "Gaelscoil Mhuscrai Tel. 021 4516874", "https://cloynediocese.ie/x"))
    assert cd.not_the_office(row("061 378360", "T: 061 378360 E: lackamorens@gmail.com", "https://cashel-emly.ie/parish/x/"))
    school = lambda mail: cd.a_schools_mail({"kind": "email", "value": mail})  # noqa: E731
    assert all(map(school, ("office@dromleighns.ie", "stfrancisns@gmail.com", "info@stpeters.belfast.ni.sch.uk", "schooloffice@x.ie", "secretary@stcanicesns.com",
                            "strynaghs@strynaghsns.com", "ballyconnellnationalschool@gmail.com")))
    assert not any(map(school, ("clontarfstjohns@gmail.com", "office@stjohns.ie", "stbrendans@dioceseofkerry.ie", "info@stcolmans.org", "frkearns@gmail.com",
                                "pat.burns@eircom.net", "stmullinsparish@gmail.com", "info@recoverycollegesoutheast.com", "vocations@dioceseofmeath.ie")))
    index = cd._parish_index("armagh")
    links = index[cd._norm("Lordship (Lordship & Ballymascanlon)")]["links"]
    assert [label for label, _ in links] == ["Facebook", "Diocese page"] and not any("ballymascanlon.com" in url for _, url in links)


def test_a_reader_is_told_the_date_of_the_paper_at_the_parishs_own_link(monkeypatch):
    """Drumholm, Frank 23/12/2026: "is permanent page but not this week's"."""
    link = "https://www.parishpress.net/bulletin/raphoe/drumholm-parish"
    assert pl.links("raphoe", "drumholm-parish") == [("newsletter", link)] and pl.is_lasting(link)
    monkeypatch.setattr(hp, "WEEK", ["2026-12-20"])
    old = {"outcome": "failed", "diagnosis": {"second_look": "refused: heading date 2026-12-13 is not this weekend"}}
    assert hp._found_there(old) == "13/12/2026"
    assert hp._found_there({"outcome": "failed", "error": "Stale bulletin rejected for mega PDF (bulletin date 2026-11-29, date_behind_of_target)"}) == "29/11/2026"
    assert hp._found_there({"outcome": "failed", "error": "Stale (bulletin date 2008-09-07, date_behind_of_target)"}) == ""   # some other file
    assert hp._found_there({"outcome": "failed", "error": "Stale (bulletin date 2026-12-27, date_ahead_of_target)"}) == ""
    assert hp._found_there(dict(old, outcome="ok")) == "" and hp._found_there(None) == ""
    page = hp.holding_page("Drumholm (Ballintra)", "raphoe", "", links=[("newsletter", link)], found="13/12/2026")
    assert f'<a class="pp-go" data-kind="newsletter" href="{link}"' in page
    assert "The parish puts each week's newsletter at" in page and "When we last looked, the newest one we found was for 13/12/2026." in page
    assert "We know of no website" not in page
    # its own last text here says the same thing better
    assert "When we last looked" not in hp.holding_page("X", "raphoe", "", links=[], last=("13/12/2026", "x-ocr.html"), found="13/12/2026")


def test_every_parish_of_a_diocese_has_a_contacts_card(tmp_path):
    from scripts import contact_directory as cd

    (tmp_path / "parishes").mkdir()
    model = cd.build_model(cd.load_data(tmp_path / "none"), site=tmp_path, office={})
    names = [p["name"] for p in model["dioceses"]["down_and_connor"]["parishes"]]
    assert "Nativity" in names       # its website opens empty, so there is nothing to link to; the card stays


def test_an_address_of_facebook_itself_is_no_parishs_page():
    for nobody in ("groups", "reel", "group.php", "search", "Plesk", "DomainMarketCom", "mayodotie", ""):
        assert pl.place("limerick", "corpuschristi", f"https://www.facebook.com/{nobody}") is None, nobody
    for page in ("https://www.facebook.com/people/Slane-Monknewtown-Parish/100080694741773", "https://www.facebook.com/profile.php?id=100064499539515",
                 "https://www.facebook.com/groups/1234567", "https://www.facebook.com/corkcathedral"):
        assert pl.place("meath", "slane", page) == ("facebook", page)


def test_the_parishs_own_website_comes_before_one_it_shares():
    site = lambda folder, key: dict(pl.links(folder, key)).get("site")  # noqa: E731
    assert site("derry", "camusparish") == "https://camusparish.com"
    assert site("cork_and_ross", "glanmire") == "https://parishestogether.ie/"               # its own only says that a new one is being made
    assert site("derry", "desertmartinparish") == "https://www.desertmartinparish.com"       # not Ballinascreen's
    assert site("dromore", "moyraverty") == "https://www.stanthonyscraigavon.org/moyravertyparish"
    assert site("cork_and_ross", "goleen") == "https://bantryfamilyofparishes.ie/notices"    # where its notices are put


def test_addresses_in_the_text_of_a_newsletter_are_whole():
    from scripts.site_polish import entities_once, whole_addresses

    assert whole_addresses('or eventbrite.ie &lt;<a href="http://eventbrite.ie&amp;amp;gt" target="_blank">http://eventbrite.ie&amp;amp;gt</a>;.</p>') \
        == 'or eventbrite.ie <a href="http://eventbrite.ie" target="_blank">http://eventbrite.ie</a>.</p>'
    assert whole_addresses('<a href="https://www.dundrumparish.com](http://www.dundrumparish.com)" rel="x">a</a>') \
        == '<a href="https://www.dundrumparish.com" rel="x">https://www.dundrumparish.com</a>'
    good = '<a href="https://a.ie/x?b=1&amp;c=2" rel="x">a</a>;'
    assert whole_addresses(good) == good
    assert entities_once("Dolphin&amp;#8217;s Barn") == "Dolphin\u2019s Barn"


def test_every_pair_found_by_reading_is_between_parishes_of_one_diocese():
    data = json.loads((ROOT / "parishes/neighbour_newsletters.json").read_text())
    for ref, row in data["parishes"].items():
        folder, key = ref.split("/")
        assert (ROOT / f"parishes/recipes/{folder}/{row['in']}.json").is_file() and row["in"] != key and row["words"], ref
        assert row["how"] in ("joint", "times"), ref


# ── The page of a parish without a newsletter ───────────────────────────
def test_it_says_so_at_the_top_with_one_clear_button():
    out = hp.holding_page("Saval", "dromore", "", links=[("site", "https://www.savalparish.com/"), ("facebook", "https://facebook.com/saval")])
    top = out[out.index("<header"):out.index("</header>")]
    assert "We couldn't find this week's newsletter." in top
    assert re.search(r'<a class="pp-go" data-kind="site" href="https://www.savalparish.com/"[^>]*>Open the parish website</a>', top)
    assert "their Facebook page" in out and "their Facebook page" not in top
    assert "We know of no website for this parish." in hp.holding_page("X", "ferns", "", links=[])


def _site(tmp_path, monkeypatch, rows):
    site = tmp_path / "_site"
    (site / "parishes/cloyne").mkdir(parents=True)
    status = tmp_path / "status.json"
    status.write_text(json.dumps({"target_date": "2026-12-20", "parishes": rows}))
    hp.status_names(status)
    monkeypatch.setattr(pl, "links", lambda folder, key, row=None, **_: [("newsletter", f"https://{key}.ie/newsletter/")])
    return site, site / "parishes/cloyne"


def test_a_newsletter_of_this_week_has_the_original_and_an_old_one_becomes_the_plain_page(tmp_path, monkeypatch):
    row = lambda n, outcome="ok": {"display_name": n, "diocese": "Cloyne Diocese", "outcome": outcome, "url": f"https://{n.lower()}.ie/20-12.pdf"}  # noqa: E731
    site, folder = _site(tmp_path, monkeypatch, {"here": row("Here"), "last": row("Last", "stale"), "menu": row("Menu", "stale")})
    (folder / "here.html").write_text(page("Here"))
    note = '<p class="stale-note">This is the newsletter from 13/12/2026 — this week\'s isn\'t online yet</p>'
    (folder / "last.html").write_text(page("Last", note))
    (folder / "last-ocr.html").write_text("<p>Last 13/12/2026</p><p>" + "Mass at ten. " * 200 + "</p>")
    (folder / "menu.html").write_text(page("Menu", '<p class="stale-note">Latest newsletter we have is not from this week</p>'))
    (folder / "menu-ocr.html").write_text("<p>Join the email list</p>" * 200)
    assert hp.add_original_links(site, "2026-12-20") == (1, 2, 0)
    here, last, menu = ((folder / f"{k}.html").read_text() for k in ("here", "last", "menu"))
    assert 'href="https://here.ie/20-12.pdf"' in here and "original newsletter</a> or <a" in here
    assert hp.MARK in last and 'The last one here was for 13/12/2026: <a href="last-ocr.html">read its text</a>' in last
    assert hp.MARK in menu and "The last one here" not in menu and "stale-note" not in menu
    assert hp.add_original_links(site, "2026-12-20") == (0, 0, 0)  # safe to run again
    # the button that opens the text is added later and stands above the line with the original
    out = inject_page_heroes.add_text_button(here)
    assert out.index("#panel-ocr\" style") < out.index('class="pp-own"')


def test_one_page_for_a_parish_whatever_the_diocese_calls_it(tmp_path, monkeypatch):
    rows = {"buncranaparish": {"display_name": "Buncrana", "diocese": "Derry Diocese", "outcome": "ok"},
            "johnstownossory": {"display_name": "Johnstown", "diocese": "Ossory Diocese", "outcome": "skipped"},
            "johnstown": {"display_name": "Johnstown", "diocese": "Meath Diocese", "outcome": "ok"}}
    status = tmp_path / "s.json"
    status.write_text(json.dumps({"parishes": rows}))
    names = hp.status_names(status)
    assert hp._known("Buncrana Parish", names, "derry") == ["buncranaparish"]
    assert hp._known("Johnstown", names, "ossory") == ["johnstownossory"]
    dio = tmp_path / "dioceses/ossory"
    dio.mkdir(parents=True)
    (dio / "index.html").write_text('<a class="parish-link" href="https://ossory.ie/parishes/johnstown/">Johnstown</a>')
    hp.process_diocese(tmp_path, "ossory", names)
    made = (tmp_path / "parishes/ossory/johnstownossory.html").read_text()
    assert "We haven't found this parish's newsletter online." in made and "https://ossory.ie/parishes/johnstown/" in made
    assert "url=johnstownossory.html" in (tmp_path / "parishes/ossory/johnstown.html").read_text()  # the old address leads there
    derry = tmp_path / "dioceses/derry"
    derry.mkdir(parents=True)
    (derry / "index.html").write_text('<a class="parish-link" href="https://www.buncranaparish.com/pdf/201226.pdf">Buncrana Parish</a>')
    (tmp_path / "parishes/derry").mkdir(parents=True)
    (tmp_path / "parishes/derry/buncranaparish.html").write_text(page("Buncrana"))
    hp.process_diocese(tmp_path, "derry", names)
    assert 'href="../../parishes/derry/buncranaparish.html"' in (derry / "index.html").read_text()
    assert sorted(p.name for p in (tmp_path / "parishes/derry").iterdir()) == ["buncrana-parish.html", "buncranaparish.html"]
    assert "url=buncranaparish.html" in (tmp_path / "parishes/derry/buncrana-parish.html").read_text()


def test_it_says_where_its_mass_times_may_be_and_never_calls_that_its_newsletter():
    out = hp.holding_page("Portroe", "killaloe", "", links=[], times=("Nenagh", "nenagh.html"))
    assert 'You may find its Mass times in the <a href="nenagh.html">Nenagh newsletter</a>.' in out and "We couldn't find this week's newsletter." in out


def test_the_sign_up_and_the_notice_come_after_where_to_look():
    out = inject_signup_box.add_box(hp.holding_page("Saval", "dromore", ""), "dromore", "Dromore", ("dromore/saval", "Saval"))
    assert out.index("</main>") < out.index('id="pp-signup"') and "Get Saval's newsletter by email when it is here" in out


# ── The diocese's lists and the search box ──────────────────────────────
def _diocese(tmp_path):
    site = tmp_path / "site"
    folder = site / "parishes/cloyne"
    folder.mkdir(parents=True)
    for key in ("mallow", "fermoy", "unlisted"):
        (folder / f"{key}.html").write_text(page(key.title()))
        (folder / f"{key}.pdf").write_bytes(b"%PDF")
    (folder / "aghada.html").write_text(hp.holding_page("Aghada", "cloyne", "", links=[("site", "https://aghada.ie/")]))
    (folder / "bohola.html").write_text(hp.holding_page("Bohola", "cloyne", "", shared=("Fermoy", "fermoy.html")))
    index = site / "dioceses/cloyne/index.html"
    index.parent.mkdir(parents=True)
    items = "".join(f'<li class="parish-item" data-name="{k}"><a class="parish-link" href="../../parishes/cloyne/{k}.html">{n}</a></li>'
                    for k, n in (("aghada", "Aghada"), ("bohola", "Bohola"), ("fermoy", "Fermoy"), ("mallow", "Mallow")))
    index.write_text('<html><head></head><body><h1>Cloyne parish newsletters</h1><section class="diocese-intro"></section><section>'
                     f'<ul id="parish-grid" class="parish-grid">{items}</ul></section></body></html>')
    rows = {"unlisted": {"display_name": "St Agnes", "diocese": "Cloyne Diocese"}, "mallow": {"display_name": "Mallow", "diocese": "Cloyne Diocese"},
            "mourneabbey": {"display_name": "Mourne Abbey", "diocese": "Cloyne Diocese"}}
    dl.process_diocese(site, index, rows, "2026-12-20", {})
    text = index.read_text()
    return site, text, text.split("<!--pp-dl:top-->")[1].split("<!--/pp-dl:top-->")[0], text.split("<!--pp-dl:bottom-->")[1]


def test_the_lists_lead_straight_to_the_newsletter_or_to_the_parish(tmp_path):
    _, _, top, bottom = _diocese(tmp_path)
    assert re.search(r'href="\.\./\.\./parishes/cloyne/fermoy\.html" data-own="[^"]*bohola\.html">Bohola <small>in the Fermoy newsletter</small>', top)
    assert "St Agnes" in top and "unlisted.pdf" in top  # we have it, and no list led to it
    assert re.search(r'href="\.\./\.\./parishes/cloyne/mallow\.html">Mourne Abbey <small>in the Mallow newsletter</small>', top)
    assert re.search(r'Aghada</a><a class="pp-dl-out" href="https://aghada\.ie/" target="_blank"[^>]*>Website</a>', bottom)
    assert "Bohola" not in bottom and "St Agnes" not in bottom


def test_every_parish_is_found_by_its_own_name(tmp_path, monkeypatch):
    site, *_ = _diocese(tmp_path)
    rows = [["Mallow", "Cloyne", "/parishes/cloyne/mallow.html"], ["Bohola", "Cloyne", "/parishes/cloyne/bohola.html"]]
    statuses = sh.published_status(site)
    monkeypatch.setattr(sh, "REPO", tmp_path)
    (tmp_path / "parishes").mkdir(exist_ok=True)
    (tmp_path / "parishes/parish_status.json").write_text(json.dumps({"parishes": {
        "mourneabbey": {"display_name": "Mourne Abbey", "diocese": "Cloyne Diocese"}, "mallow": {"display_name": "Mallow", "diocese": "Cloyne Diocese"}}}))
    sh.add_other_names(site, rows, statuses)
    assert {"Aghada", "Fermoy", "St Agnes"} <= {row[0] for row in rows}  # named only on the diocese's list
    assert len({row[0] for row in rows}) == len(rows) == 6
    assert ["Bohola (in the Fermoy newsletter)", "Cloyne", "/parishes/cloyne/fermoy.html"] in rows
    assert ["Mourne Abbey (in the Mallow newsletter)", "Cloyne", "/parishes/cloyne/mallow.html"] in rows
    # the neighbour has none this week: the parish is found all the same, and no newsletter is promised
    (site / "dioceses/cloyne/index.html").unlink()
    again = [["Mallow", "Cloyne", "/parishes/cloyne/mallow.html"]]
    sh.add_other_names(site, again, {"/parishes/cloyne/mallow.html": "missing"})
    assert again[1:] == [["Mourne Abbey", "Cloyne", "/parishes/cloyne/mallow.html"]]


# ── Christmas Masses on the parish's own page ───────────────────────────
def _entry(**more):
    return {"key": "here", "folder": "cloyne", "name": "Here", "href": "/parishes/cloyne/here.html", "date_uk": "20/12/2026", "curated": True,
            "times": {"eve": ["St Mary's, 7pm"], "day": ["St Mary's, 11am"]}, "time_urls": {}, "items": [], **more}


def test_christmas_masses_stand_near_the_top_until_christmas_day(tmp_path):
    """From St Stephen's Day the box with the days after Christmas stands there (tests/test_new_year_2026_12_23.py)."""
    folder = tmp_path / "parishes/cloyne"
    folder.mkdir(parents=True)
    (folder / "here.html").write_text(page("Here"))
    args = ([("Cloyne", "cloyne", [_entry()])],)
    assert enrich_site.add_christmas_to_parish_pages(tmp_path, *args, today=date(2026, 12, 27), year=2026) == 0
    assert enrich_site.add_christmas_to_parish_pages(tmp_path, *args, today=date(2026, 12, 23), year=2026) == 1
    out = (folder / "here.html").read_text()
    assert out.index("</header>") < out.index('id="pp-christmas" data-until="2026-12-25"') < out.index("Original PDF")
    assert "7pm" in out and "11am" in out and mass_times_page.CARE_TEXT in out and "/assets/pp.css" in out
    assert enrich_site.add_christmas_to_parish_pages(tmp_path, *args, today=date(2026, 12, 23), year=2026) == 0  # once only


def test_the_christmas_box_goes_by_itself_the_day_after():
    code = (ROOT / "docs/assets/season.js").read_text()
    run = """
const box = {getAttribute: () => "2026-12-26", hidden: false}, doc = {querySelectorAll: () => [box]};
globalThis.ppSeason.endOld(doc, new Date(2026, 11, 26, 23, 0)); const before = box.hidden;
globalThis.ppSeason.endOld(doc, new Date(2026, 11, 27, 1, 0)); console.log(before, box.hidden);"""
    assert subprocess.run(["node", "-e", code + run], capture_output=True, text=True, check=True).stdout.split() == ["false", "true"]
