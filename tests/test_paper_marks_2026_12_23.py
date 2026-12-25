"""Whose newsletter is it? (Frank, 23/12/2026: "something just grabbed from the website, which has got nothing to do with parish newsletters")"""
import json
from datetime import date
from types import SimpleNamespace

import pytest
from reportlab.pdfgen import canvas

from harvester import keep_this_week, last_look, paper_marks

T = date(2026, 12, 27)
EVERYWHERE = ("Masses for the week and all our intentions. Newsletter notices baptism wedding lotto collection envelopes choir confession rosary adoration novena eucharistic ministers readers "
              "anniversaries recently deceased bingo cemetery offertory pilgrimage Lourdes Knock school enrolment family carers credit union draw accord marriage care Trocaire boxes volunteers hall committee "
              "please remember everybody thanks welcome weekend morning evening children safeguarding diocese bishop candles flowers altar servers rota sacristy webcam radio donate online cheque standing order ")


def paper(name, priest, phone, *more, week="27th December"):
    return (f"{name} Newsletter {week} 2026. Priest {priest}. Phone (074) {phone}. office@{name.lower()}parish.ie www.{name.lower()}parish.ie. Church of Saint {name}ina, {name}more, {name}beg, "
            f"{name}town National School. {EVERYWHERE} {' '.join(more)}")


FALCARRAGH, BUNBEG, GORTAHORK = ("Falcarragh", "Gallagherson", "9135001"), ("Bunbeg", "Odonnellson", "9531002"), ("Gortahork", "Mcgeeson", "9135003")
FACTSHEET = ("Factsheet: Daniel O'Connell, The Liberator. He was born into a farming family near Cahersiveen. At a young age he was adopted by his uncle Maurice, who was wealthy. He studied in France, "
             "saw the revolution, became a barrister, founded the Catholic Association and won the election in Clare. Monster meetings were held at Tara and Clontarf before he died in Genoa. " * 2)


@pytest.fixture
def known(tmp_path, monkeypatch):
    file = tmp_path / "marks.json"
    last = "20th December"
    paper_marks.learn({"falcarragh": paper(*FALCARRAGH, "Late Aloysius Zebedee", week=last), "bunbeg": paper(*BUNBEG, "Late Bartholomew Quigg", week=last), "gortahork": paper(*GORTAHORK, week=last),
                       **{f"p{n}": paper(f"Kil{word}", f"{word}son", f"913600{n}", week=last) for n, word in enumerate(("macrennan", "gordon", "townley", "macowen", "lybegs"))},
                       "one": paper("Together", "Shareson", "9135009", week=last), "two": paper("Together", "Shareson", "9135009", week=last)}, "2026-12-20", file, fewest=1, checked=True)
    monkeypatch.setattr(paper_marks, "FILE", file)
    return file


def test_the_marks_say_whose_newsletter_it_is(known):
    whose = paper_marks.whose
    assert whose(paper(*FALCARRAGH, "Late Philomena Xavier"), "falcarragh") == paper_marks.OURS
    assert whose(paper(*BUNBEG), "falcarragh") == paper_marks.ANOTHERS == whose(paper(*BUNBEG), "new-parish")
    assert whose(FACTSHEET, "falcarragh") == paper_marks.STRANGE and whose(FACTSHEET, "new-parish") == paper_marks.UNKNOWN
    assert whose(paper("Together", "Shareson", "9135009"), "one") == paper_marks.OURS == whose(paper("Together", "Shareson", "9135009"), "two")       # one newsletter for two parishes
    assert whose(f"{paper(*FALCARRAGH)} Neighbours: {paper(*GORTAHORK)}", "falcarragh") == paper_marks.OURS                                            # with a neighbour's news in it


def test_nothing_can_be_read_in_the_file(known):
    text = known.read_text(encoding="utf-8").lower()
    assert not any(word in text for word in ("gallagherson", "9135001", "falcarraghparish", "@", "zebedee"))
    real = json.loads(paper_marks.FILE.parent.joinpath("marks.json").read_text(encoding="utf-8"))["parishes"]
    assert {"falcarragh", "bunbeg", "gortahork", "one", "two"} < set(real) and all(len(code) == 6 for codes in real.values() for code in codes.split())


OTHERS = {f"p{n}": paper(f"Kil{word}", f"{word}son", f"913600{n}", f"Late Theophilus{word}") for n, word in enumerate(("macrennan", "gordon", "townley", "macowen", "lybegs"))}


def test_it_knows_a_parish_better_every_sunday(known):
    start = paper_marks.known(known)
    learn = lambda week, text, **more: paper_marks.learn({"falcarragh": text, "bunbeg": paper(*BUNBEG), **OTHERS}, week, known, fewest=1, **more)  # noqa: E731
    learn("2026-12-27", paper(*FALCARRAGH, "Late Philomena Xavier"), old=frozenset({"p1"}))
    after = paper_marks.known(known)
    gone, came = paper_marks._code("zebedee"), paper_marks._code("philomena")
    assert gone in start["falcarragh"] and gone not in after["falcarragh"] and came in after["falcarragh"] and paper_marks._code("9135001") in after["falcarragh"]
    assert after["gortahork"] == start["gortahork"] and len(after) == 10                                                                             # no newsletter this week: nothing forgotten
    assert after["p1"] == start["p1"] and after["p0"] != start["p0"]                                                                                  # kept from last Sunday: nothing new to learn
    assert paper_marks.learn({"falcarragh": FACTSHEET}, "2027-01-03", known) == 0                                                                     # too few to tell what is common


def test_what_is_learnt_after_a_harvest(known, tmp_path):
    """Played through for 27/12/2026: papers kept from 20/12 passed for new ones, because the record does not say that they were kept."""
    (tmp_path / "raphoe").mkdir()
    row = {"outcome": "ok", "last_pdf_week": "2026-12-27", "last_pdf_first_seen": "2026-12-27"}
    for key, text in (("falcarragh", paper(*FALCARRAGH, "Late Philomena Xavier")), ("bunbeg", paper(*BUNBEG, "Late Philomena Xavier")), ("gortahork", paper(*GORTAHORK, "Late Philomena Xavier"))):
        _pdf(tmp_path / f"raphoe/{key}.pdf", f"{text} {EVERYWHERE * 6}")
    status = {"target_date": "2026-12-27", "parishes": {"falcarragh": row, "bunbeg": {**row, "last_pdf_first_seen": "2026-12-20"}, "gortahork": {**row, "last_pdf_week": "2026-12-20"}}}
    start = paper_marks.known(known)
    assert paper_marks.learn_from_the_site(status, known, tmp_path, fewest=1) == 1
    after = paper_marks.known(known)
    assert after["falcarragh"] != start["falcarragh"] and after["bunbeg"] == start["bunbeg"] and after["gortahork"] == start["gortahork"]


def test_a_wrong_newsletter_that_slipped_through_teaches_nothing(known):
    """The referee's: learnt twice on one Sunday (the harvest and the late pickup), it became the parish's own, for good."""
    learn = lambda week, text: paper_marks.learn({"falcarragh": text, **OTHERS}, week, known, fewest=1)  # noqa: E731
    before = paper_marks.known(known)["falcarragh"]
    for _ in range(3):
        learn("2027-01-03", FACTSHEET)
    assert paper_marks.known(known)["falcarragh"] == before and paper_marks.whose(FACTSHEET, "falcarragh") == paper_marks.STRANGE
    moved = paper("Falcarragh", "Newpriestson", "9139999").replace("Falcarraghina", "Colmcille").replace("falcarraghparish", "crossroads").replace("Falcarraghmore", "Derryconor").replace("Falcarraghbeg", "Magheroarty").replace("Falcarraghtown", "Ballyconnell")
    for week in ("2027-01-10", "2027-01-17", "2027-01-24"):                                                                                                         # everything new in the parish, three Sundays running
        learn(week, moved)
    assert paper_marks._code("9139999") in paper_marks.known(known)["falcarragh"]


def test_one_newsletter_of_a_new_parish_is_not_enough_to_turn_another_away(known, monkeypatch):
    learn = lambda week, text: paper_marks.learn({"newparish": text, **OTHERS}, week, known, fewest=1)  # noqa: E731
    learn("2026-12-27", FACTSHEET)                                                                                                                    # the wrong one, first
    real = paper("Cloghaneely", "Doohanson", "9135555")
    assert paper_marks.whose(real, "newparish") == paper_marks.UNKNOWN
    learn("2027-01-03", real)
    assert paper_marks.whose(real, "newparish") == paper_marks.OURS and paper_marks.whose(FACTSHEET, "newparish") == paper_marks.UNKNOWN
    learn("2027-01-10", paper("Cloghaneely", "Doohanson", "9135555", "Late Aloysius"))
    assert paper_marks.whose(FACTSHEET, "newparish") == paper_marks.STRANGE


def test_a_parish_without_a_newsletter_is_known_by_its_offices_phone(known, tmp_path, monkeypatch):
    offices = tmp_path / "offices.json"
    row = lambda *keys: {"contacts": [{"kind": "phone", "key": key} for key in keys]}  # noqa: E731
    offices.write_text(json.dumps({"dioceses": {"raphoe": {"newparish": row("+353749135555", "+353749130000"), "neighbour": row("+353749130000")}}}), encoding="utf-8")
    monkeypatch.setattr(paper_marks, "OFFICES", offices)
    assert paper_marks.whose(paper("Cloghaneely", "Doohanson", "9135555"), "newparish") == paper_marks.OURS
    assert paper_marks.whose(paper("Cloghaneely", "Doohanson", "9130000"), "newparish") == paper_marks.UNKNOWN                                        # the number of an office that two parishes share
    assert paper_marks.whose(paper(*BUNBEG, "Tel 074 9135555"), "newparish") == paper_marks.ANOTHERS


def _pdf(path, text):
    c = canvas.Canvas(str(path))
    words = text.split()
    for n in range(0, len(words), 12):
        c.drawString(40, 800 - 12 * (n // 12), " ".join(words[n:n + 12]))
    c.save()
    return path


def test_the_harvest_turns_away_what_is_not_this_parishs(known, tmp_path, monkeypatch):
    monkeypatch.setattr(keep_this_week, "another_document", lambda *a, **k: "")
    why = lambda text, key="falcarragh", name="Falcarragh": keep_this_week.not_this_parishs(_pdf(tmp_path / "p.pdf", text), key, name)  # noqa: E731
    assert why(paper(*FALCARRAGH)) == "" and why(paper(*BUNBEG)) == "it is another parish's newsletter" and why(FACTSHEET) == "it has nothing of this parish's newsletter in it"
    assert why("Parish of Falcarragh 25 December 2026 The Nativity of Our Lord. " + EVERYWHERE) == ""                                                 # Downpatrick's Mass sheet for Christmas Day
    assert why("Killala Diocese Newsletter 27th December 2026 " + EVERYWHERE, name="Killala") == "it has nothing of this parish's newsletter in it"
    assert why(FACTSHEET, "new-parish") == "" and why("Mass times") == ""                                                                              # nothing to go by
    result = SimpleNamespace(key="falcarragh", display_name="Falcarragh", status="ok", is_stale=False, stale_reason="", file_path=_pdf(tmp_path / "q.pdf", FACTSHEET), url="https://a.ie/x.pdf", diagnosis={},
                             error="", refused_path=None)
    monkeypatch.setattr("harvester.bulletin_freshness.mark_result_stale", lambda got, verdict: setattr(got, "is_stale", True))
    assert keep_this_week.refuse_other_documents([result], T) == {"falcarragh": "it has nothing of this parish's newsletter in it"} and result.is_stale


def test_the_second_way_in_goes_by_the_marks_wherever_the_paper_is_kept(known, tmp_path, monkeypatch):
    """The referee's: a neighbour's on this parish's own website, in its own series, under a heading that names the neighbour, or as a scan."""
    ask = lambda text, said="Newsletter 27th December": last_look.proof(  # noqa: E731
        _pdf(tmp_path / "p.pdf", text), "https://a.ie/neighbours/newsletter-27-12-2026.pdf", T, None, "https://a.ie/files/newsletter-20-12-2026.pdf", said, True, "Falcarragh", "falcarragh")
    week = "Sunday 27th December 11am. Monday 28th December 10am. Friday 1st January 11am."
    assert ask(paper(*FALCARRAGH, week))
    assert not ask(f"Bunbeg Parish. Holy Days: Mass in Falcarragh 7pm. {EVERYWHERE} 27th December 2026 {week}")
    assert not ask(paper(*BUNBEG, week)) and not ask(f"{paper(*BUNBEG, week)} and Falcarragh") and not ask(f"{FACTSHEET} {EVERYWHERE} Mass {week}")
    bunbegs = f"Bunbeg Parish Newsletter 27th December 2026 {EVERYWHERE} {week}"
    known.unlink()                                                                                                                                    # nothing known of any parish: by the names
    monkeypatch.setattr(paper_marks, "OFFICES", tmp_path / "none.json")
    assert not ask(bunbegs.replace("Parish ", "")) and not ask(f"St Mary's Church, {bunbegs[7:]}")                                                    # "BUNBEG NEWSLETTER"
    assert not ask(bunbegs) and not ask(bunbegs, said="Our neighbours: Bunbeg Parish Newsletter") and ask(bunbegs.replace("Bunbeg", "Falcarragh"))


@pytest.mark.parametrize("head, parish", [("Glencolmcille Parish Newsletter", "Glencolmcille (Carrick & Meenaneary)"), ("Parish of Newmarket-on-Fergus", "Newmarket-on-Fergus (includes Shannon & Sixmilebridge)"),
                                          ("St. PATRICK\u2019S Church Downpatrick", "St Patrick's Downpatrick"), ("Emly Parish Bulletin", "Emly")])
def test_the_name_at_the_head(head, parish):
    assert last_look.names_parish(head, parish, part=True)
    assert not last_look.names_parish("Bunbeg Parish Newsletter, St Patrick's Church", parish, part=True)


@pytest.mark.parametrize("head, parish, ours", [
    ("MOYVANE PARISH NEWSLETTER 27th December", "Moyvane", True), ("Parish of Downpatrick 25 December 2026 St. Patrick\u2019s", "St Patrick's Downpatrick", True), ("Newsletter of the Parish of Sneem", "Sneem", True),
    ("Fr John Murphy Parish Priest. Sneem Newsletter", "Sneem", True),
    # the referee's: the name further on is no heading, and a church of the same name stands in every county
    ("Bunbeg Parish. Holy Days: Mass in Falcarragh 7pm", "Falcarragh", False), ("Bunbeg Newsletter. Mass in Falcarragh 7pm, Gortahork 8pm", "Falcarragh", False),
    ("Corca Dhuibhne Pastoral Area Christmas Masses, Sacred Heart 7pm, St Joseph's 8pm. Parish office", "Sacred Heart", False), ("Sacred Heart Parish Newsletter", "Sacred Heart", False),
    ("Kill, Ardclough & Johnstown Parish Newsletter", "Johnstown", False), ("Killala Diocese Newsletter", "Killala", False)])
def test_whose_heading_it_is(head, parish, ours):
    assert last_look.headed(head, parish) == ours


@pytest.mark.parametrize("head, parish, together", [
    ("Parish of Glencolmcille", "Glencolmcille (Carrick & Meenaneary)", True), ("Parishes of Glencolmcille and Ardara", "Glencolmcille (Carrick & Meenaneary)", True),
    ("Parish of Ardara and Glencolmcille", "Glencolmcille (Carrick & Meenaneary)", True), ("Parishes of Ardclough and Johnstown Newsletter", "Johnstown", True), ("Straide & Bohola Newsletter", "Bohola", True),
    ("Bunbeg Parish Newsletter. Holy Days: Mass in Falcarragh 7pm", "Falcarragh", False), ("Parish of Bunbeg. Mass in Falcarragh 7pm", "Falcarragh", False),
    ("Bunbeg Parish Newsletter. Falcarragh Credit Union newsletter", "Falcarragh & Gortahork", False), ("News from Falcarragh, see Bunbeg Parish website", "Falcarragh & Gortahork", False),
    ("Bunbeg, Falcarragh and Gortahork Parish Bulletin", "Falcarragh & Gortahork", True), ("Kill – Ardclough – Johnstown Pastoral Area", "Johnstown", True)])
def test_a_newsletter_of_two_parishes_together(head, parish, together):
    """The referee's: a Christmas issue made up mostly of the neighbour's news is still this parish's when it says so. For the Sunday harvest only."""
    assert last_look.headed(head, parish, together=True) == together


def test_two_parishes_that_share_their_priests(tmp_path, monkeypatch):
    """Ashford and Wicklow: 23 of Ashford's 28 marks stand in Wicklow's newsletter as well."""
    team = "Priests: Donnellson, Oreillyson, Fitzsimonsen, Kavanaghson. Phone 0404 67196, 0404 45140. team@wicklowcluster.ie. Cluster of Wicklow, Rathnew, Ashford, Glenealy, Roundwood, Barndarrig, Brittas."
    ashford = lambda week: f"Ashford Glenealy Weekly {week} {team} Church of Holyrosaryash, Glenealychurch, Nunscrossway, Ballylusken, Killiskeyhall 0404 40224 {EVERYWHERE}"  # noqa: E731
    wicklow = lambda week: f"Wicklow Rathnew {week} {team} Church of Patrickswick, Rathnewchurch, Dunburhead, Bolarnagate, Merrymeetinghall 0404 67101 {EVERYWHERE}"  # noqa: E731
    file = tmp_path / "marks.json"
    paper_marks.learn({"ashford": ashford("20th December"), "wicklow": wicklow("20th December"), **OTHERS}, "2026-12-20", file, fewest=1, checked=True)
    monkeypatch.setattr(paper_marks, "FILE", file)
    assert paper_marks.whose(ashford("27th December"), "ashford") == paper_marks.OURS == paper_marks.whose(wicklow("27th December"), "wicklow")
    assert paper_marks.whose(ashford("27th December"), "wicklow") == paper_marks.ANOTHERS == paper_marks.whose(wicklow("27th December"), "ashford")


def test_the_marks_on_file():
    marks = paper_marks.known()
    assert len(marks) > 500 and all(len(codes) <= paper_marks.MOST for codes in marks.values())
