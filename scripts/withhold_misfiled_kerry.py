"""Remove verified wrong-parish bulletins from a Pages staging tree.

Kept at publish time as well as preventing unsafe media selection in the
harvester: GitHub Pages can rebuild from a previously generated artifact.
"""
from __future__ import annotations

import hashlib
import html
from datetime import date
import json
import re
import sys
from dataclasses import dataclass
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harvester.diocese_intro import public_diocese_slug
from scripts.add_holding_pages import holding_page
from scripts import gortahork_early_issue, stamullen_reader

KEYS = frozenset(
    "adrigole ballylongford ballymacelligott brosna eyeries glengarriff "
    "knocknagoshel listowel sneem".split()
)
ISSUE = "2026-12-06"
DIGEST = "3e56c20ee04afb9fec903e02e5c6832baa0ee1daddcbc24374eb4cfff942cb7d"
NAMES = {
    "adrigole": "Adrigole", "ballylongford": "Ballylongford",
    "ballymacelligott": "Ballymacelligott", "brosna": "Brosna", "eyeries": "Eyeries",
    "glengarriff": "Glengarriff", "knocknagoshel": "Knocknagoshel",
    "listowel": "Listowel", "sneem": "Sneem",
}
MASTHEAD = re.compile(r'<header class="ocr-parish-masthead"[^>]*data-parish-name="([^"]*)"[^>]*>.*?</header>', re.S)
PAGELABEL = re.compile(r'(<p class="page-label">Page )(\d+)(</p>)')
PAGEINDEX = re.compile(r'(<script type="application/json" id="parish-page-index">)(.*?)(</script>)', re.S)


def milltown_copy(text: str) -> bool:
    text = " ".join(html.unescape(text).lower().split())
    return "milltown@dioceseofkerry.ie" in re.sub(r"\s+", "", text) and (
        "milltownlistryparish.com" in text or "milltown monthly prayer meeting" in text
    )


@dataclass(frozen=True)
class Incident:
    diocese: str
    names: dict[str, str]
    digest: str
    identifies: Callable[[str], bool]
    sources: dict[str, str]
    # "old": a genuine newsletter of the parish that is not this week's. It leaves the combined PDF
    # and text book, but the parish page keeps it under a dated banner (Frank 08/12/2026).
    kind: str = "wrong"
    # The edition this incident is about; other weeks' combined PDFs are left alone.
    issue: str = ISSUE
    printed: date | None = None


EDENDERRY_LOGO_DIGEST = "7f6e93ab8d5bc795f4789e4ffbcaefd4fecd13ca85e14df7877c6e5268e63e2e"
DROMORE_FLYER_DIGEST = "9ca9e3e960a405ab4103340c1e2d2aa0168350b733a46cd5c7dd5030e59a08d6"


def _almost_no_text(text: str) -> bool:
    """A picture with no newsletter text, such as Edenderry's logo on 13/12/2026."""
    plain = html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("[illegible]", " ")
    return len(plain.split()) < 15


def _signature(*markers: str) -> Callable[[str], bool]:
    def matches(text: str) -> bool:
        normalized = re.sub(r"\W+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)).lower())
        return all(marker in normalized for marker in markers)
    return matches


def _own_issue_excluded(matches: Callable[[str], bool], own_masthead: str) -> Callable[[str], bool]:
    """A copy signature that never matches the parish's own genuine issue (Kilgarvan 08/12/2026:
    its real 05/12 newsletter also mentions Beaufort and the Black Valley, so the wrong-copy
    signature withheld it as well)."""
    def identifies(text: str) -> bool:
        normalized = re.sub(r"\W+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)).lower())
        return own_masthead not in normalized and matches(text)
    return identifies


KERRY_MILLTOWN = Incident(
    "kerry", NAMES, DIGEST, milltown_copy,
    {k: "https://listowelparish.com/" if k == "listowel" else f"https://www.dioceseofkerry.ie/parish/{k}/"
     for k in KEYS},
)
BALLYOVEY_DIGEST = "4ec13372ad00241f95d773cf8501fc94d7a6811c82dc900e62fb3f1b9d36902f"
TARGET = date.fromisoformat(ISSUE)
OLD_DATES: dict[tuple[str, str], date | None] = {}


def _old_issue(text: str) -> bool:
    """Printed issue date before this harvest week and the front page does not name the Sunday."""
    from harvester.bulletin_freshness import old_issue_from_pages

    return old_issue_from_pages([text], TARGET, None) is not None


def _old(diocese: str, names: dict[str, str]) -> Incident:
    return Incident(diocese, names, "", _old_issue, {k: "" for k in names}, kind="old")


# Verified OLD newsletters inside the 06/12/2026 combined PDFs (scripts/verify_parish_identity.py).
OLD_INCIDENTS = (
    _old("raphoe", {"ardara": "Ardara"}),
    _old("armagh", {"whitecross": "Whitecross"}),
    _old("cork_and_ross", {"turnerscross": "Turner's Cross"}),
    _old("derry", {"culmoreparish": "Culmore", "steelstownparish": "Steelstown",
                   "parishofardstraweast": "Ardstraw East"}),
    _old("dublin", {"ballybrackkilliney": "Ballybrack Killiney", "bonnybrook": "Bonnybrook",
                    "kimmagemanor": "Kimmage Manor"}),
    _old("kerry", {"ardfert": "Ardfert", "stjohnskerry": "St John's Tralee"}),
    _old("kildare_and_leighlin", {"clonaslee": "Clonaslee", "kildareparish": "Kildare",
                                  "mountrath": "Mountrath"}),
)
def _curry_photo_header(text: str) -> bool:
    """The known photo has only the synthetic Curry header, not bulletin text."""
    # The combined PDF may contain several overlaid stamps, extracted
    # back-to-back by pypdf even though the rendered page shows one header.
    normalized = " ".join(text.casefold().split())
    return re.fullmatch(
        r"(?:curry https://achonrydiocese\.org/parishes/sligo/curry/ *)+", normalized
    ) is not None


INCIDENTS = (
    KERRY_MILLTOWN,
    # The 06/12 collection can contain stale pages even when the standalone
    # viewer has since been replaced. Assess those surfaces independently.
    Incident("dublin", {"ashford": "Ashford", "kilbrideandbarndarrig": "Kilbride and Barndarrig"},
             "", _signature("parish newsletter wicklow rathnew", "20016166"), {}, kind="collection"),
    Incident("kerry", {"killarney": "Killarney"}, "",
             _signature("killarney parish", "all holy week ceremonies"), {}, kind="collection"),
    Incident("tuam", {"congcrosstheneale": "Cong-Cross-The Neale"}, "",
             _signature("christmas day thursday december 25th"), {}, kind="collection"),
    Incident("meath", {"kells": "Kells"}, "",
             _signature("kells pastoral area", "sunday 13th december 2026"), {}, kind="collection"),
    Incident("achonry", {"tourlestrane": "Tourlestrane"}, "",
             _signature("tuesday 8th december 2026 mass intentions"), {}, kind="collection"),
    Incident("achonry", {"curry": "Curry"},
             "76cddf6991ca31afb6b8986873230e6622152c0a8e6df9e3486ab6ce0b17130e",
             _curry_photo_header, {"curry": "https://achonrydiocese.org/parishes/sligo/curry/"}, kind="junk"),
    Incident("meath", {"stamullen": stamullen_reader.NAME},
             "a980b84a129a1b14f7cc6654b2d5f5d7194e0b13710756f6ad3ebf379c265920",
             _signature("vision statement", "renewed personal encounter with jesus christ", "map of parishes"),
             {"stamullen": stamullen_reader.SOURCE}, kind="stamullen_web"),
    Incident("achonry", {"curry": "Curry"},
             "009deb202761a7068ef8612ad8460703a8466720a9eae3a553389bc572d025ff",
             _curry_photo_header, {"curry": "https://achonrydiocese.org/parishes/sligo/curry/"}, kind="junk"),
    # Frank 13/12/2026: not newsletters, but published as this parish's 13/12 newsletter.
    Incident("dublin", {"sutton": "Sutton"}, "",
             _signature("child safeguarding", "protection service", "newsletter december 2026"),
             {"sutton": "https://www.stfintansparish.ie/"}, issue="2026-12-13"),
    Incident("down_and_connor", {"kilmoreandkillyleagh": "Kilmore and Killyleagh"}, "",
             _signature("media permission form", "consent"),
             {"kilmoreandkillyleagh": "https://www.kilmoreandkillyleagh.com/"}, issue="2026-12-13"),
    Incident("kildare_and_leighlin", {"edenderry": "Edenderry"}, EDENDERRY_LOGO_DIGEST,
             _almost_no_text, {"edenderry": "https://www.edenderryparish.ie/"}, issue="2026-12-13"),
    # Dromore's page is a picture of a June 2026 jubilee invitation: matched by its file.
    Incident("clogher", {"dromore": "Dromore"}, DROMORE_FLYER_DIGEST, _almost_no_text,
             {"dromore": "https://www.dromorecatholicparish.com/"}, kind="junk", issue="2026-12-13"),
    # Frank 12/12/2026: the parish's 2021 Social Media Policy went out as its newsletter.
    Incident("dublin", {"loughlinstown": "Loughlinstown"}, "",
             _signature("social media policy", "st columbanus parish loughlinstown"),
             {"loughlinstown": "https://loughlinstownparish.ie/"}),
    Incident("elphin", {"ahascragh": "Ahascragh"}, BALLYOVEY_DIGEST,
             _signature("ballyovey parish", "partry", "tuar mhic"),
             {"ahascragh": "https://www.churchtv.ie/caltra/"}),
    Incident("kilmore", {"dromahair": "Dromahair"}, BALLYOVEY_DIGEST,
             _signature("ballyovey parish", "partry", "tuar mhic"),
             {"dromahair": "https://www.churchtv.ie/dromahair/"}),
    # Caltra is genuine for Ahascragh. In Kilmore, the same bulletin was
    # incorrectly saved and stamped as Dromahair during the 6 December harvest.
    Incident("kilmore", {"dromahair": "Dromahair"},
             "307c08d6283081b6e278e0fe4c7d7a4116a0efc30ba4a196c54ed8f3346212af",
             _signature("our lady of lourdes church caltra", "ahascraghcaltraparish gmail com"),
             {"dromahair": "https://www.churchtv.ie/dromahair/"}),
    Incident("down_and_connor", {"ballycastleparish": "Ballycastle"},
             "1f89681e9e1fd6c5e2f33c455873e498852d61ee1556c569b91bc8887a203911",
             _signature("loughguile downandconnor org", "st macnissi"),
             {"ballycastleparish": "https://www.ballycastleparish.com/bulletins"}),
    # 08/12/2026 identity review (north): documents that are not this parish's newsletter at all.
    Incident("clogher", {"dromore": "Dromore"}, "", _signature("diamond jubilee", "denis dolan"),
             {"dromore": "https://www.dromorecatholicparish.com/latest-bulletin/"}),
    Incident("kilmore", {"laraghkilmore": "Laragh (Stradone)"}, "", _signature("laragh parish lenten programme"),
             {"laraghkilmore": "http://laraghparish.com/wp/newsletter/"}),
    Incident("ardagh", {"kilenummerykillery": "Kilenummery & Killery"}, "", _signature("parish novena in remembrance"),
             {"kilenummerykillery": "http://www.killenummery.com/newsletter/"}),
    Incident("down_and_connor", {"st-colmcilles": "St Colmcille's"}, "", _signature("holy week at st colmcille s"),
             {"st-colmcilles": "https://st-colmcilles.net/weekly-bulletins/past-weeks-bulletins/"}),
    Incident("raphoe", {"drive-1jmslbrliw": "Raphoe"}, "",
             # That address is also stamped on top of the real newsletter (27/12/2026 was held back by mistake).
             _own_issue_excluded(_signature("parishofraphoe ie bulletin raphoe test parish"), "raphoe parish newsletter"),
             {"drive-1jmslbrliw": "https://parishofraphoe.ie/"}),
    Incident("derry", {"staroftheseacatholic": "Star of the Sea (Magilligan)"}, "",
             _signature("404 that s an error", "requested url was not found"),
             {"staroftheseacatholic": "https://staroftheseacatholic.com/"}),
    Incident("raphoe", {"drive-1jmslbrliw": "Raphoe"}, "", _signature("sorry no posts found"),
             {"drive-1jmslbrliw": "https://parishofraphoe.ie/"}),
    # Dunfanaghy's parish OCR was cut from Falcarragh's pages (name-only match); the real text is on diocesan p.10.
    Incident("raphoe", {"holy-cross-church": "Dunfanaghy"}, "", _signature("falcarraghparish", "naomhfionan com"),
             {"holy-cross-church": "https://mcn.live/Camera/holy-cross-church"}),
    # Magheralin has no pages of its own in the combined PDF; its OCR section was Lurgan's (Shankill) tail.
    Incident("dromore", {"magheralin": "Magheralin"}, "",
             _signature("st paul s tuesday 8th december at 10 00am", "st peter s tuesday 8th december at 8 00am"),
             {"magheralin": "http://www.magheralinparish.com"}),
    Incident("kerry", {"kilgarvan": "Kilgarvan"},
             "35ead17e535805b3d0241ee2debea65a3ff56073ce864e54535625e6d4dedb06",
             _own_issue_excluded(_signature("beaufort dioceseofkerry ie", "black valley"), "kilgarvan parish church of st patrick"),
             {"kilgarvan": "https://www.dioceseofkerry.ie/parish/kilgarvan/"}),
    # Cork's Togher has no recipe, so recipe_path_for("togher") finds Armagh's Togher (Co. Louth,
    # togherparish.com) and the Louth bulletin was published under Cork's Togher (08/12/2026).
    # 08/12/2026: Cork's key is now "togher-cork"; "togher" stays here to scrub the pre-rename page.
    Incident("cork_and_ross", {"togher": "Togher", "togher-cork": "Togher"},
             "29f9659a374b89e3bebf8f3be86d8012233844245387b774a9fe24c4842a0bc1",
             _signature("monasterboiceparish com", "termonfechinparish"),
             {"togher": "https://familyofparishes.ie/parishes/togher",
              "togher-cork": "https://familyofparishes.ie/parishes/togher"}),
)


PARISH_IDENTITY_HOLDS = (
    # Public split checked visually 16/12. Both pages are logo artwork.
    # The receipt is for the source PNG, not this stamped two-page PDF.
    Incident("kildare_and_leighlin", {"edenderry": "Edenderry"},
             "a417aa089d9ba138e24053e0c41df5dc13fa0aa0a8f310510be06b3112de276f",
             lambda _: False, {"edenderry": "https://www.edenderryparish.ie/"},
             kind="reviewed", issue="2026-12-13"),
    # Separate editions at parishestogether.ie/notices/newsletters. A shared
    # timetable mentions Glounthaune in the Carraig issue, so use its masthead.
    Incident("cork_and_ross", {"glounthaune": "Glounthaune"},
             "854d0baf1e62b17d9033f885ae24dd634bb28b9692e680cd73d4e72ddeb1b2e6",
             _signature("carraig na bhfear parish", "church of the immaculate conception",
                        "sunday 13th december 2026"),
             {"glounthaune": "https://parishestogether.ie/notices/newsletters"},
             issue="2026-12-13"),
)

EARLY_INCIDENTS = (
    Incident("raphoe", {gortahork_early_issue.KEY: "Gortahork"}, gortahork_early_issue.SOURCE_SHA,
             gortahork_early_issue.identifies_text, {gortahork_early_issue.KEY: gortahork_early_issue.SOURCE},
             kind="early_gortahork"),
)



# Only the exact public files reviewed on 14/12. The harvest receipt can
# describe a different format (HTML, JPEG or the unstamped original).
REVIEWED = (
    Incident("derry", {"stmarysparishcreggan": "St Mary's Parish Creggan"},
             "b8b1470b5f33a1dbe3cf8a03e9b2eb2500bcd1e901d1a792cb62758ebc15a719",
             lambda _: False, {"stmarysparishcreggan": "https://www.stmarysparishcreggan.com/bulletins"},
             kind="reviewed", issue="2026-12-13"),
    Incident("dublin", {"cityquay": "City Quay"},
             "68d5c7865ad4b10d89acedded9bcf6f156f4f0761b01e52618dc7316c16ef608",
             lambda _: False, {"cityquay": "https://cityquayparish.com/newsletter/newsletter-3rd-sunday-of-advent"},
             kind="reviewed", issue="2026-12-13"),
    Incident("meath", {"killina": "Killina"},
             "43acf02bac22ec4cffa143ff1a28adbac69a238f71d4cd66d7486d7b523f96aa",
             lambda _: False, {"killina": "https://rahanparish.ie/"},
             kind="reviewed", issue="2026-12-13"),
    Incident("ossory", {"durrow": "Durrow"},
             "762834521d03e6bc03b6b5c4b85f757c657d8fa320f552a7c8025c770b5075b2",
             lambda _: False, {"durrow": "https://www.durrow.ie/category/newsletter/"},
             kind="reviewed", issue="2026-12-13"),
    # 14/12/2026 (Frank yes): the 18:14 midweek pickup replaced the correct 13/12 files with these.
    # Ballyhale: a January 2025 issue. Thomastown: its St Patrick's Day issue (17/03/2026).
    # Mooncoin: a parish accounts page. All three get the holding page, not an old-issue banner.
    Incident("ossory", {"ballyhale": "Ballyhale"},
             "b79f583d8bceaf86fec4e1244273b629153901134f6b766863fac2a7b20c8a33",
             lambda _: False, {"ballyhale": "https://ballyhaleparish.ie/"},
             kind="reviewed", issue="2026-12-13"),
    Incident("ossory", {"thomastown": "Thomastown"},
             "73125452b5c3a40a0debc8aa28bf080015115a58f967e12ab318dd510bbf9267",
             lambda _: False, {"thomastown": "https://thomastownparish.ie/"},
             kind="reviewed", issue="2026-12-13"),
    Incident("ossory", {"mooncoin": "Mooncoin"},
             "102fb50a6e0e34685234ad953c1a97cd788238a26f27b08e6b31ac7b3021bd15",
             lambda _: False, {"mooncoin": "https://www.mooncoinparish.ie/"},
             kind="reviewed", issue="2026-12-13"),
    # 14/12/2026 (Frank yes): the 20:53 pickup on 14/12 replaced Sutton's file with the diocesan
    # Child Safeguarding & Protection Service newsletter (December 2026), which is not Sutton's.
    Incident("dublin", {"sutton": "Sutton"},
             "ec38ca369ba94272c3c9bb4441c33eb188fb0598bd27c3d13a66e19b81ae3784",
             lambda _: False, {"sutton": "https://www.stfintansparish.ie/"},
             kind="reviewed", issue="2026-12-13"),
    Incident("derry", {"iskaheenparish": "Iskaheen"},
             "3c14fd07054e642bedb04e681a107597450573b1b69afd64d040339987810f69",
             lambda _: False, {"iskaheenparish": "https://www.iskaheenparish.com/bulletin.html"},
             kind="previous", issue="2026-12-13", printed=date(2026, 12, 6)),
    # 15/12/2026 (Frank yes 14/12/2026): Killina's current file is a one-page Advent prayer picture whose
    # only text is the parish stamp, not a newsletter. Held; its published Christmas times are kept (meath.json).
    # Placed after the other "reviewed" rules and before the last "previous" one because
    # tests/test_reviewed_public_copies.py takes REVIEWED[-1] to be a "previous" rule.
    Incident("meath", {"killina": "Killina"},
             "c336dd49d221518c32d01211d109ad284419a307c5a77ab227d3c353fd50c36c",
             lambda _: False, {"killina": "https://rahanparish.ie/current-newsletter/"},
             kind="reviewed", issue="2026-12-13"),
    # 22/12/2026 (Frank yes): wrong papers in the 20/12/2026 run.
    # Killimor & Tiranascragh: its December 2023 issue (Sunday 17th December, Third Sunday of Advent).
    Incident("clonfert", {"killimor": "Killimor & Tiranascragh"},
             "11a15c95b74d06101d2c2a6e658bb4e0dc68057e74106119e12bd803a1d03a3c",
             lambda _: False, {"killimor": "https://clonfertgalway.ie/find-your-parish/"},
             kind="reviewed", issue="2026-12-20"),
    # Limavady: a prayer, not a newsletter.
    Incident("derry", {"limavadyparish": "Limavady"},
             "652e8942ce0b04480722621cb4ed42844eaa19a5c7428dce1af1f17407f2c045",
             lambda _: False, {"limavadyparish": "https://www.limavadyparish.org/"},
             kind="reviewed", issue="2026-12-20"),
    # Maghera: last week's paper (Sunday 13 December), put up as this week's.
    Incident("down_and_connor", {"parishofmaghera": "Maghera"},
             "18f6ea234bb7cbf79d09430cb7c2cc036bba56364d5521c186e9b04ad15c7862",
             lambda _: False, {"parishofmaghera": "https://www.parishofmaghera.com"},
             kind="reviewed", issue="2026-12-20"),
    # 23/12/2026 (Frank yes 22/12/2026: "put everything live"; a stale paper is worse than none).
    # Dromore, Co. Tyrone: a poster for a jubilee on 19/06/2026. Its website stopped at 14/06/2026.
    Incident("clogher", {"dromore": "Dromore"},
             "ed6f51a346ac9b10bc3439426c8ea051c31e830ed49b06c2b31239ec3d64713c",
             lambda _: False, {"dromore": "https://www.dromorecatholicparish.com/latest-bulletin/"},
             kind="reviewed", issue="2026-12-20"),
    # Greystones and Kilquade: a blurred thumbnail of an Advent Liturgy poster.
    Incident("dublin", {"greystones": "Greystones"},
             "b7bdbed90006710a7c9ac7ad3feafda27a0201fb561e76f508aefa4e0867c3b3",
             lambda _: False, {"greystones": "https://gkpastoralarea.ie/"},
             kind="reviewed", issue="2026-12-20"),
    Incident("dublin", {"kilquade": "Kilquade"},
             "1f81d77abb7d17232d6cd68e05fb47fb294463f9037860ee5f2371e79e17d467",
             lambda _: False, {"kilquade": "https://gkpastoralarea.ie/"},
             kind="reviewed", issue="2026-12-20"),
    # Fairview: its paper for 13th to 19th December; nothing newer on its website on 23/12/2026.
    Incident("dublin", {"fairview": "Fairview"},
             "fe6abeb843da43515950f81eae9703dbba83813a15c391ae14999560e1977d93",
             lambda _: False, {"fairview": "https://fairviewparish.ie/news-events/"},
             kind="reviewed", issue="2026-12-20"),
    # Moville: the parish put last week's paper online under this week's name (201226.pdf and 131226.pdf are the same file).
    Incident("derry", {"movilleparish": "Moville"},
             "2bb792984d565a415761bdf61fcb7ecb55b700eaa22579ccc12709280307f5ab",
             lambda _: False, {"movilleparish": "https://www.movilleparish.com/"},
             kind="reviewed", issue="2026-12-20"),
    # St Gerard's: the "Sunday Message" Mass leaflet, not the parish's newsletter.
    Incident("down_and_connor", {"stgerardsparish": "St Gerards"},
             "2c33da6ffd8db302cbc684a7ac819287f83632d5efd20e39b7b2121ae8159ce1",
             lambda _: False, {"stgerardsparish": "https://stgerardsparish.org/"},
             kind="reviewed", issue="2026-12-20"),
    Incident("down_and_connor", {"stmacnissirandalstown": "St MacNissi Randalstown"},
             "2900665f8e73bd3fd55d7f30e7daf37f964de3370278853d7cde7c19371c72f9",
             lambda _: False, {"stmacnissirandalstown": "https://www.stmacnissirandalstown.com/"},
             kind="previous", issue="2026-12-13", printed=date(2026, 12, 6)),
)


def _same_pages(single: Path, combined: Path, pages: range) -> bool:
    """Compare every rendered page because stitching changes the PDF bytes."""
    import fitz

    with fitz.open(single) as source, fitz.open(combined) as book:
        if len(source) != len(pages) or not pages or pages.start < 1 or pages.stop - 1 > len(book):
            return False
        for index, number in enumerate(pages):
            left, right = source[index], book[number - 1]
            if left.rect != right.rect or left.get_pixmap().digest != right.get_pixmap().digest:
                return False
        return True


def strip_ocr(text: str, names: set[str], page_map: dict[int, int],
              without_pdf: set[str] = frozenset(),
              identifies: Callable[[str], bool] = milltown_copy) -> tuple[str, set[str]]:
    """Remove only proven copy bodies, never a later genuine parish issue."""
    marks = list(MASTHEAD.finditer(text))
    parts: list[tuple[int, int, str]] = []
    removed = set()
    for i, head in enumerate(marks):
        name = html.unescape(head[1])
        if name not in names:
            continue
        if i + 1 < len(marks):
            end = marks[i + 1].start()
        else:
            # Final parish text ends at its panel boundary, not the document.
            end = text.index("</div>", head.end())
        if name in without_pdf or identifies(text[head.end():end]):
            parts.append((head.start(), end, ""))
            removed.add(name)
    for start, end, replacement in reversed(parts):
        text = text[:start] + replacement + text[end:]
    if page_map:
        text = PAGELABEL.sub(
            lambda m: f"{m[1]}{page_map.get(int(m[2]), int(m[2]))}{m[3]}", text
        )
    return text, removed


def clean_pdf(folder: Path, incident: Incident = KERRY_MILLTOWN, rows: dict | None = None) -> tuple[dict[int, int], dict]:
    index = folder / f"{incident.diocese}_mega_bulletin.pages.json"
    pdf = folder / f"{incident.diocese}_mega_bulletin.pdf"
    if not (index.is_file() and pdf.is_file()):
        return {}, {}
    layout = json.loads(index.read_text(encoding="utf-8"))
    ranges = layout["parishes"]
    if layout.get("date") != incident.issue or not (incident.names.keys() & ranges.keys()):
        return {}, {}
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(pdf)
    candidates = {}
    for key in incident.names.keys() & ranges.keys():
        row = ranges[key]
        pages = range(row["start_page"], row["end_page"] + 1)
        if incident.kind == "early_gortahork":
            if gortahork_early_issue.matches_pages([reader.pages[i - 1] for i in pages]):
                candidates[key] = set(pages)
            continue
        if incident.kind in {"reviewed", "previous"}:
            single = folder.parent / "parishes" / incident.diocese / f"{key}.pdf"
            if _same_pages(single, pdf, pages):
                candidates[key] = set(pages)
            continue
        first = reader.pages[row["start_page"] - 1].extract_text() or ""
        # An old newsletter is judged on its own front page (as at harvest time).
        if incident.kind == "old":
            from harvester.bulletin_freshness import _parse_iso_date, old_issue_from_pages

            # Judged on its own front page, as at harvest time; the recorded date is the fallback.
            printed = old_issue_from_pages([first], TARGET, _parse_iso_date((rows or {}).get(key, {}).get("bulletin_date")))
            if printed is not None:
                candidates[key] = set(pages)
                OLD_DATES[(incident.diocese, key)] = printed
        elif incident.kind != "junk" or (
            len(pages) == 1 and (rows or {}).get(key, {}).get("last_pdf_sha256") == incident.digest
        ):
            if incident.identifies(" ".join(reader.pages[i - 1].extract_text() or "" for i in pages)):
                candidates[key] = set(pages)
    if not candidates:
        return {}, {}
    dropped = set().union(*candidates.values())
    if any(dropped.intersection(range(v["start_page"], v["end_page"] + 1))
           for k, v in ranges.items() if k not in candidates):
        raise ValueError(f"{incident.diocese} quarantine has overlapping parish page ranges")
    keep = [i for i in range(1, len(reader.pages) + 1) if i not in dropped]
    page_map = {old: new for new, old in enumerate(keep, 1)}
    writer = PdfWriter()
    writer.append(reader, pages=[p - 1 for p in keep], import_outline=True)
    metadata = {k: v for k, v in (reader.metadata or {}).items() if isinstance(v, str)}
    if metadata:
        writer.add_metadata(metadata)
    temp = pdf.with_suffix(".tmp")
    with temp.open("wb") as stream:
        writer.write(stream)
    temp.replace(pdf)
    layout["parishes"] = {
        key: {**v, "start_page": page_map[v["start_page"]], "end_page": page_map[v["end_page"]]}
        for key, v in ranges.items() if key not in candidates
    }
    index.write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{incident.diocese}: removed {len(dropped)} misattributed pages from combined PDF.")
    return page_map, candidates


def apply_incident(site: Path, status: dict, incident: Incident) -> set[str]:
    rows = status.get("parishes", {})
    map_path = site / "mega_pdf" / f"{incident.diocese}_mega_bulletin.pages.json"
    layout = json.loads(map_path.read_text(encoding="utf-8")) if map_path.is_file() else {}
    if incident.kind == "early_gortahork" and layout.get("date", status.get("target_date")) != ISSUE:
        return set()
    reviewed = incident.kind in {"reviewed", "previous"}
    if reviewed:
        key, = incident.names
        single = site / "parishes" / incident.diocese / f"{key}.pdf"
        if (status.get("target_date") != incident.issue or not single.is_file()
                or hashlib.sha256(single.read_bytes()).hexdigest() != incident.digest):
            return set()
    old_layout = layout.get("parishes") or {}
    page_map, dropped = clean_pdf(site / "mega_pdf", incident, rows)
    slug = public_diocese_slug(incident.diocese)
    folder = site / "parishes" / incident.diocese
    held = set()
    if incident.kind == "collection" and not dropped:
        return held
    for key in incident.names:
        if incident.kind == "collection":
            continue
        row = rows.get(key, {})
        if incident.kind == "early_gortahork":
            if folder.is_dir():
                gortahork_early_issue.withhold_reader(folder, row)
            continue
        if incident.kind == "previous":
            printed = incident.printed
            if printed is None:
                raise ValueError(f"No reviewed issue date for {key}")
            _keep_with_banner(folder, key, row, printed)
            for view in ("ocr", "pdf"):
                path = folder / f"{key}-{view}.html"
                if path.is_file():
                    title = '<span class="title-line">'
                    label = f"Older issue {printed:%d/%m/%Y} — "
                    body = path.read_text(encoding="utf-8")
                    if title + label not in body and 'class="stale-note"' not in body:
                        path.write_text(body.replace(title, title + label, 1), encoding="utf-8")
            continue
        if incident.kind == "old":
            if key in dropped:
                _keep_with_banner(folder, key, row, OLD_DATES.get((incident.diocese, key)))
            continue
        ocr = folder / f"{key}-ocr.html"
        viewer = folder / f"{key}.html"
        pdf = folder / f"{key}.pdf"
        readers = [p for p in (ocr, viewer) if p.is_file()]
        old_status = reviewed or row.get("last_pdf_sha256") == incident.digest
        stale_body = any(incident.identifies(p.read_text(encoding="utf-8")) for p in readers)
        if incident.kind == "stamullen_web" and viewer.is_file() and not incident.identifies(
            viewer.read_text(encoding="utf-8")
        ):
            continue  # a stale receipt or alternate view must not replace a genuine new reader
        if incident.kind == "junk" and not old_status:
            continue  # known source bytes only; an unrelated genuine scan may also be textless
        if not (old_status or stale_body or key in dropped):
            continue
        # A newer genuine OCR and different source must not be hidden just
        # because an older collated artifact still carried the wrong page.
        if ocr.is_file() and not stale_body and not old_status:
            continue
        name = incident.names[key]
        url = incident.sources[key]
        folder.mkdir(parents=True, exist_ok=True)
        old_pdf_viewer = folder / f"{key}-pdf.html"
        if incident.kind == "stamullen_web":
            viewer.write_text(stamullen_reader.reader_page(), encoding="utf-8")
            for alias in (ocr, old_pdf_viewer):
                if alias.is_file():
                    alias.write_text(stamullen_reader.reader_alias(), encoding="utf-8")
            pdf.unlink(missing_ok=True)
        else:
            replacement = holding_page(name, slug, url)
            viewer.write_text(replacement, encoding="utf-8")
            if old_pdf_viewer.is_file():
                old_pdf_viewer.write_text(replacement, encoding="utf-8")
            for path in (ocr, pdf):
                path.unlink(missing_ok=True)
        held.add(key)
        if row:
            message = {
                "reviewed": "Reviewed file contained no usable weekly bulletin",
                "junk": "Non-newsletter image withheld",
                "stamullen_web": "Diocesan directory capture withheld; original web newsletter linked",
            }.get(incident.kind, "Wrong parish bulletin withheld")
            row.update(outcome="failed", url=url, last_error=message)
    if incident.kind == "early_gortahork" and not dropped:
        return held
    aliases = {
        key: {name, str(rows.get(key, {}).get("display_name") or name),
              str(old_layout.get(key, {}).get("display_name") or name)}
        for key, name in incident.names.items()
    }
    names = set().union(*aliases.values())
    without_pdf = set().union(*(aliases[k] for k in dropped))
    if dropped:
        clean_index = site / "mega_pdf" / f"{incident.diocese}_mega_bulletin.pages.json"
        published_count = len(json.loads(clean_index.read_text(encoding="utf-8"))["parishes"])
    stem = f"{incident.diocese}-{incident.issue}"
    for path in (site / "bulletins" / f"{stem}.html",
                 site / "bulletins" / f"{stem}-ocr.html",
                 site / "bulletins" / f"{stem}-pdf.html",
                 site / "dioceses" / slug / "index.html"):
        if not path.is_file():
            continue
        original = path.read_text(encoding="utf-8")
        cleaned, removed = strip_ocr(original, names, page_map, without_pdf, incident.identifies)
        if page_map:
            def map_index(m: re.Match) -> str:
                indexes = {k: page_map[v] for k, v in json.loads(m[2]).items() if v in page_map}
                return f"{m[1]}{json.dumps(indexes, separators=(',', ':'), ensure_ascii=True)}{m[3]}"
            cleaned = PAGEINDEX.sub(map_index, cleaned)
        absent = without_pdf | removed
        if absent:
            # The A–Z navigation derives its list from this pipe-separated
            # attribute in both views; the parish directory links stay.
            def prune(m: re.Match) -> str:
                return m[1] + "|".join(n for n in m[2].split("|") if html.unescape(n) not in absent) + m[3]
            cleaned = re.sub(r'(data-az-names=")([^"]*)(")', prune, cleaned)
        if dropped and path.parent.name == slug:
            cleaned = re.sub(
                r'(<p class="intro-count">(?:[^<]*?: )?)(\d+)( of \d+ parish[^<]*</p>)',
                lambda m: f"{m[1]}{published_count}{m[3]}",
                cleaned, count=1,
            )
        if dropped:
            # Previously cached combined downloads used the same issue date.
            source_check = "3" if incident.kind == "early_gortahork" else "2"
            if reviewed:
                source_check = "4"
            cleaned = re.sub(
                rf'({re.escape(incident.diocese)}_mega_bulletin\.pdf\?[^"\s#]+)(?=["#])',
                lambda m: re.sub(r"&(?:amp;)?source-check=\d+", "", m[1]) + f"&amp;source-check={source_check}",
                cleaned,
            )
        if cleaned != original:
            path.write_text(cleaned, encoding="utf-8")
    print(f"{incident.diocese}: withheld {len(held)} wrongly attributed parish viewers.")
    return held


def _keep_with_banner(folder: Path, key: str, row: dict, printed: date | None = None) -> None:
    """Parish page keeps its (old) newsletter under 'This is the newsletter from DD/MM/YYYY'."""
    from ocr.parish_pages import apply_stale_caption_to_html, stale_parish_caption

    iso = printed.isoformat() if printed else ""
    meta, note = stale_parish_caption(iso)
    if printed and str(row.get("bulletin_date") or "") > iso:
        # A newer source can have arrived before the standalone reader rebuild.
        note = f"This copy is from {printed:%d/%m/%Y}. Check the parish website for the latest issue."
    for name in (f"{key}.html", f"{key}-pdf.html"):
        page = folder / name
        if page.is_file():
            page.write_text(apply_stale_caption_to_html(page.read_text(encoding="utf-8"), meta, note), encoding="utf-8")
    if row:
        row.update(outcome="stale", last_error="Old newsletter kept out of the combined PDF")
    print(f"{folder.name}/{key}: old newsletter ({iso or 'date unknown'}) kept on the parish page with a dated banner.")


def apply(site: Path, status: dict) -> set[str]:
    held = set()
    for incident in INCIDENTS + OLD_INCIDENTS + EARLY_INCIDENTS + REVIEWED + PARISH_IDENTITY_HOLDS:
        held |= apply_incident(site, status, incident)
    return held


if __name__ == "__main__":
    status = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    apply(Path(sys.argv[1]), status)
    Path(sys.argv[3]).write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")
