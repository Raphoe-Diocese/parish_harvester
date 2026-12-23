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
                       "one": paper("Together", "Shareson", "9135009", week=last), "two": paper("Together", "Shareson", "9135009", week=last)}, file, fewest=1)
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


def test_it_knows_a_parish_better_every_sunday(known):
    start = paper_marks.known(known)
    before = start["falcarragh"]
    others = {f"p{n}": paper(f"Kil{word}", f"{word}son", f"913600{n}") for n, word in enumerate(("macrennan", "gordon", "townley", "macowen", "lybegs"))}
    paper_marks.learn({"falcarragh": paper(*FALCARRAGH, "Late Philomena Xavier"), "bunbeg": paper(*BUNBEG), **{key: f"{text} Late Theophilus{'abcde'[int(key[1])]}" for key, text in others.items()}}, known, fewest=1, old=frozenset({"p1"}))
    after = paper_marks.known(known)
    gone, came = paper_marks._code("zebedee"), paper_marks._code("philomena")
    assert gone in before and gone not in after["falcarragh"] and came in after["falcarragh"] and paper_marks._code("9135001") in after["falcarragh"]
    assert len(after["gortahork"]) > 4 and len(after) == 10                                                            # no newsletter this week: nothing forgotten
    assert after["p1"] == start["p1"] and after["p0"] != start["p0"]                                                                                  # kept from last Sunday: nothing new to learn
    assert paper_marks.learn({"falcarragh": FACTSHEET}, known) == 0                                                                                   # too few to tell what is common
    paper_marks.learn({"falcarragh": FACTSHEET}, known, fewest=1)                                                                                               # a wrong one that slipped through
    assert paper_marks.whose(paper(*FALCARRAGH), "falcarragh") == paper_marks.OURS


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
    assert why(FACTSHEET, "new-parish") == "" and why("Mass times") == ""                                                                              # nothing to go by
    result = SimpleNamespace(key="falcarragh", display_name="Falcarragh", status="ok", is_stale=False, stale_reason="", file_path=_pdf(tmp_path / "q.pdf", FACTSHEET), url="https://a.ie/x.pdf", diagnosis={},
                             error="", refused_path=None)
    monkeypatch.setattr("harvester.bulletin_freshness.mark_result_stale", lambda got, verdict: setattr(got, "is_stale", True))
    assert keep_this_week.refuse_other_documents([result], T) == {"falcarragh": "it has nothing of this parish's newsletter in it"} and result.is_stale


def test_the_second_way_in_goes_by_the_marks_wherever_the_paper_is_kept(known, tmp_path):
    """The referee's: a neighbour's on this parish's own website, in its own series, under a heading that names the neighbour, or as a scan."""
    ask = lambda text, key="falcarragh", own=True, said="Newsletter 27th December", last="https://a.ie/files/newsletter-20-12-2026.pdf": last_look.proof(  # noqa: E731
        _pdf(tmp_path / "p.pdf", text), "https://a.ie/neighbours/newsletter-27-12-2026.pdf", T, None, last, own, said, True, "Falcarragh", key)
    week = "Sunday 27th December 11am. Monday 28th December 10am. Friday 1st January 11am."
    assert ask(paper(*FALCARRAGH, week)) and ask(paper(*FALCARRAGH, week), own=False)
    assert not ask(paper(*BUNBEG, week)) and not ask(f"{paper(*BUNBEG, week)} and Falcarragh") and not ask(f"{FACTSHEET} {EVERYWHERE} Mass {week}")
    bunbegs = f"Bunbeg Parish Newsletter 27th December 2026 {EVERYWHERE} {week}"
    known.unlink()                                                                                                                                    # nothing known of any parish: by the names
    assert not ask(bunbegs) and not ask(bunbegs, said="Our neighbours: Bunbeg Parish Newsletter") and ask(bunbegs.replace("Bunbeg", "Falcarragh"), own=False)


def test_the_marks_on_file():
    marks = paper_marks.known()
    assert len(marks) > 500 and all(len(codes) <= paper_marks.MOST for codes in marks.values())
