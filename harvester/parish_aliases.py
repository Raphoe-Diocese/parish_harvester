"""Known same-parish recipe aliases. Do not invent extras.

Proved only: shared bulletin / official host / Frank (Ballycastle).
Directory leftovers with no recipe key (Kircubbin, Newcastle, Crossgar,
Loughshore churches) are not listed here.
"""

from __future__ import annotations

import re

# alias recipe key -> canonical recipe key (the one that has the PDF)
ALIAS_TO_CANONICAL: dict[str, str] = {
    "ballintra": "drumholm-parish",
    "kilmacrenan": "drive-1kna8f6t54",
    "armoy": "ballycastleparish",
    "ballintoy": "ballycastleparish",
    "clontibret": "castleblayney",
    "tyholland": "monaghanrackwallace",
    "desertmartinparish": "parishofballinascreen",
    "parishofstjohncoleraine": "dmaparish",
    "galloonparish": "newtownbutler",
    "lisnaskeamaguiresbridgeparish": "lisnaskeamaguiresbridge",
    "rathmullan": "milfordrathmullanparishes",
    "streete": "rathowen",
    "fenagh": "mohill",
    "gortletteragh": "mohill",
    "leganballycloghan": "ardaghandmoydow",
    "grangepark": "edenmore",
    "moone": "narraghmore",
    "butlerstown": "stpaulswaterford",
    "newcastlefourmilewater": "ardfinnan",
    "touraneena": "ardfinnan",
    "strabane": "camusparish",  # Strabane is the parish of Camus (diocese: "Strabane (Camus)")
    "strangford": "saulandballeeparish",
    "glenarm": "carnlough",
    "kilkerley": "darveranddromiskin",
    "knockbridge": "darveranddromiskin",
    "louth": "darveranddromiskin",
    "portrushandbushmills": "portstewartparish",
    # 04/12/2026: shared bulletins that were only a note in the recipe.
    "ardfieldrathbarry": "barryroe",
    "clonakilty": "barryroe",
    "kilmeencastleventry": "barryroe",
    "rosscarberylisavaird": "barryroe",
    "timoleague": "barryroe",
    "caheragh": "bantry",
    "goleen": "bantry",
    "muintirbhaire": "bantry",
    "schull": "bantry",
    "drumgooland": "dromara",
    "kinsealy": "portmarnock",
    "newcastledublin": "saggart",
    "ballinderreen": "kinvara",
    "ballyfin": "mountrath",
    "bennekerry": "askea",
    "tinryland": "askea",
    "nurneykildangan": "kildareparish",
    "sallins": "naas",
    "twomilehouse": "naas",
    "bournea": "roscrea",
    "kyleandknock": "roscrea",
    "crusheen": "corofin",
    "ruandysart": "corofin",
    "tubberkilkeedy": "corofin",
    "shannon": "newmarketonfergus",
    "sixmilebridge": "newmarketonfergus",
    "coolcappakilcolman": "shanagoldenrobertstownfoynes",
    "glin": "shanagoldenrobertstownfoynes",
    "loughillballyhahill": "shanagoldenrobertstownfoynes",
    "stmarys": "stnicholas",
    "ardcath": "curraha",
    "holyfamilydrogheda": "stmarysdrogheda",
    "glenmore": "rosbercon",
    "slieverue": "ferrybank",
    "kilmeena": "westportaughaval",
    "duniryabbey": "tynagh",
    # 12/12/2026 (Frank: amalgamated parishes). Same parish listed twice —
    # the diocese's own Christmas list names them "Lifford (Clonleigh)",
    # "Garvagh (Errigal)", "Strabane (Camus)"; Caragh has two diocese cards
    # with the same church and parish priest.
    "lifford": "clonleighparish",
    "garvagh": "errigalparish",
    "caragh": "caraghprosperous",
    # No newsletter of their own: printed in the neighbour's weekly newsletter
    # (each recipe says "Harvest once under ..."). Shown as one row, not as a
    # separate parish with "no newsletter online".
    "bohola": "straide",
    "mourneabbey": "mallow",
    "newtownshandrum": "charleville",
    "parishofsionmills": "melmountparish",
    "seagoe": "moyraverty",
    "valleymount": "blessington",
}

# Harvest / workflow input names that are not skip-aliases. Bruckless is the
# real recipe ``drive-1rjeey-ayy`` — Frank should not have to type the Drive id.
HARVEST_INPUT_ALIASES: dict[str, str] = {
    "bruckless": "drive-1rjeey-ayy",
}

# One A–Z name for the canonical parish (includes the alias in brackets).
COMBINED_DISPLAY_NAMES: dict[str, str] = {
    "dmaparish": "Coleraine (Dunboe, Macosquin, Aghadowey)",
    "parishoflisburn": "Blaris (Lisburn)",
    "drumholm-parish": "Drumholm (Ballintra)",
    "drive-1kna8f6t54": "Gartan/Termon (Kilmacrenan)",
    "ballycastleparish": "Ballycastle (Armoy & Ballintoy)",
    "castleblayney": "Castleblayney / Muckno (Clontibret)",
    "monaghanrackwallace": "Monaghan & Rackwallace (Tyholland)",
    "parishofballinascreen": "Ballinascreen (Desertmartin)",
    "newtownbutler": "Newtownbutler (Galloon)",
    "lisnaskeamaguiresbridge": "Lisnaskea-Maguiresbridge (Aghalurcher)",
    "milfordrathmullanparishes": "Milford & Rathmullan",
    "rathowen": "Rathowen & Streete",
    "mohill": "Mohill (Fenagh & Gortletteragh)",
    "ardaghandmoydow": "Ardagh and Moydow (Legan & Ballycloghan)",
    "edenmore": "Edenmore (Grange Park)",
    "narraghmore": "Narraghmore and Moone",
    "stpaulswaterford": "St Paul's (Butlerstown)",
    # Formally one "St Carlo Acutis Parish Pastoral Area" since 12/10/2025.
    "ardfinnan": "St Carlo Acutis Parish (Ardfinnan, Newcastle & Fourmilewater, Touraneena)",
    "clonleighparish": "Lifford (Clonleigh), Strabane Pastoral Area",
    "camusparish": "Strabane (Camus), Strabane Pastoral Area",
    "errigalparish": "Garvagh (Errigal)",
    "melmountparish": "Melmount & Sion Mills",
    # Raphoe "Areas covered": Doe/Creeslough is in Dunfanaghy (Clondahorkey);
    # Lettermacaward is in Dungloe (Templecrone). List names only — the OCR
    # section names stay as the newsletters print them.
    "holy-cross-church": "Dunfanaghy & Creeslough (Clondahorkey)",
    "drive-1hh7w-ew0v": "Dungloe (Templecrone & Lettermacaward)",
    "caraghprosperous": "Caragh (Prosperous)",
    "straide": "Straide & Bohola",
    "mallow": "Mallow & Mourneabbey",
    "charleville": "Charleville & Newtownshandrum",
    "moyraverty": "Moyraverty & Seagoe (Craigavon, Derrymacash)",
    "blessington": "Blessington & Valleymount",
    "saulandballeeparish": "Saul and Ballee (Strangford & Kilclief)",
    "carnlough": "Carnlough & Glenarm (Tickmacreevan)",
    "darveranddromiskin": "Darver & Dromiskin (Kilkerley, Knockbridge & Louth)",
    "portstewartparish": "Portstewart (Portrush & Bushmills)",
    "barryroe": "OneFaith: Barryroe, Clonakilty, Timoleague, Ardfield & Rathbarry, Kilmeen & Castleventry, Rosscarbery & Lisavaird",
    "bantry": "Bantry Family: Bantry, Caheragh, Goleen, Muintir Bháire, Schull",
    "dromara": "Dromara (Drumgooland)",
    "portmarnock": "Portmarnock (Kinsealy)",
    "saggart": "Saggart (Newcastle)",
    "kinvara": "Kinvara (Ballinderreen)",
    "mountrath": "Mountrath (Ballyfin)",
    "askea": "Askea (Bennekerry, Tinryland)",
    "kildareparish": "Kildare (Nurney/Kildangan)",
    "naas": "Naas (Sallins, Two Mile House)",
    "roscrea": "Roscrea (Bournea, Kyle & Knock)",
    "corofin": "Corofin (Crusheen, Ruan & Dysart, Tubber)",
    "newmarketonfergus": "Newmarket-on-Fergus (Shannon, Sixmilebridge)",
    "shanagoldenrobertstownfoynes": "Shannon West: Shanagolden, Robertstown, Foynes, Glin, Loughill-Ballyhahill, Coolcappa-Kilcolman",
    "stnicholas": "St Nicholas (St Mary's)",
    "curraha": "Curraha (Ardcath)",
    "stmarysdrogheda": "Drogheda (St Mary's & Holy Family)",
    "rosbercon": "Rosbercon (Glenmore)",
    "ferrybank": "Ferrybank (Slieverue)",
    "westportaughaval": "Westport (Aughaval & Kilmeena)",
    "tynagh": "Tynagh & Killeen (Abbey & Duniry)",
}

# Display-name spellings that must collapse to the same grid / jump row.
_NAME_TO_CANONICAL: dict[str, str] = {
    # The diocesan Coleraine entry and the parish PDF identify the same parish.
    "coleraine (st john)": "dmaparish",
    "parish of st john coleraine": "dmaparish",
    "dma parish (claudy area)": "dmaparish",  # historical mislabel, not bare Claudy
    "coleraine (dunboe, macosquin, aghadowey)": "dmaparish",
    "ballintra": "drumholm-parish",
    "ballintra parish": "drumholm-parish",
    "drumholm": "drumholm-parish",
    "drumholm (ballintra)": "drumholm-parish",
    "kilmacrenan": "drive-1kna8f6t54",
    "gartan/termon": "drive-1kna8f6t54",
    "gartan / termon": "drive-1kna8f6t54",
    "gartan/termon (kilmacrenan)": "drive-1kna8f6t54",
    "armoy": "ballycastleparish",
    "ballintoy": "ballycastleparish",
    "ballycastle": "ballycastleparish",
    "ballycastle (ramoan)": "ballycastleparish",
    "ballycastle (armoy & ballintoy)": "ballycastleparish",
    "clontibret": "castleblayney",
    "clontibret (bulletin with castleblayney / muckno)": "castleblayney",
    "castleblayney": "castleblayney",
    "castleblayney / muckno (clontibret)": "castleblayney",
    "tyholland": "monaghanrackwallace",
    "tyholland (bulletin with monaghan & rackwallace)": "monaghanrackwallace",
    "monaghan & rackwallace (tyholland)": "monaghanrackwallace",
    "desertmartin": "parishofballinascreen",
    "desertmartinparish": "parishofballinascreen",
    "ballinascreen": "parishofballinascreen",
    "ballinascreen (desertmartin)": "parishofballinascreen",
    "ballinascreen (& desertmartin amalgamated)": "parishofballinascreen",
    "galloon": "newtownbutler",
    "galloonparish": "newtownbutler",
    "newtownbutler": "newtownbutler",
    "newtownbutler (galloon)": "newtownbutler",
    "lisnaskea-maguiresbridge": "lisnaskeamaguiresbridge",
    "lisnaskea-maguiresbridge (aghalurcher)": "lisnaskeamaguiresbridge",
    "lisnaskeamaguiresbridgeparish": "lisnaskeamaguiresbridge",
    "rathmullan": "milfordrathmullanparishes",
    "milford": "milfordrathmullanparishes",
    "milford kilkeel": "milfordrathmullanparishes",
    "milford & rathmullan": "milfordrathmullanparishes",
    "streete": "rathowen",
    "streete (bulletin with rathowen)": "rathowen",
    "rathowen": "rathowen",
    "rathowen & streete": "rathowen",
    "rathowen (rathaspic & russagh)": "rathowen",
    "fenagh": "mohill",
    "fenagh (bulletin with mohill)": "mohill",
    "gortletteragh": "mohill",
    "gortletteragh (bulletin with mohill)": "mohill",
    "mohill": "mohill",
    "mohill (includes fenagh & gortletteragh)": "mohill",
    "mohill (fenagh & gortletteragh)": "mohill",
    "leganballycloghan": "ardaghandmoydow",
    "legan": "ardaghandmoydow",
    "legan & ballycloghan": "ardaghandmoydow",
    "legan & ballycloghan (bulletin with ardagh and moydow)": "ardaghandmoydow",
    "ardagh and moydow": "ardaghandmoydow",
    "ardagh and moydow (legan & ballycloghan)": "ardaghandmoydow",
    "grange park": "edenmore",
    "grangepark": "edenmore",
    "edenmore": "edenmore",
    "edenmore (grange park)": "edenmore",
    "moone": "narraghmore",
    "narraghmore": "narraghmore",
    "narraghmore and moone": "narraghmore",
    "butlerstown": "stpaulswaterford",
    "st paul's": "stpaulswaterford",
    "st paul's (butlerstown)": "stpaulswaterford",
    "ardfinnan": "ardfinnan",
    "ardfinnan (newcastle & fourmilewater, touraneena)": "ardfinnan",
    "newcastle & fourmilewater": "ardfinnan",
    "newcastle & fourmilewater (bulletin with ardfinnan)": "ardfinnan",
    "touraneena": "ardfinnan",
    "touraneena (bulletin with ardfinnan)": "ardfinnan",
    "strabane": "camusparish",
    "camus": "camusparish",
    "strabane (camus)": "camusparish",
    "lifford": "clonleighparish",
    "lifford (clonleigh)": "clonleighparish",
    "clonleigh": "clonleighparish",
    "clonleigh (strabane pastoral area)": "clonleighparish",
    "clonleigh & strabane (strabane pastoral area)": "clonleighparish",
    "strangford": "saulandballeeparish",
    "strangford (kilclief)": "saulandballeeparish",
    "kilclief": "saulandballeeparish",
    "saul and ballee": "saulandballeeparish",
    "saul and ballee (strangford & kilclief)": "saulandballeeparish",
    "glenarm": "carnlough",
    "glenarm (tickmacreevan)": "carnlough",
    "tickmacreevan": "carnlough",
    "carnlough": "carnlough",
    "carnlough & glenarm (tickmacreevan)": "carnlough",
    "portrush and bushmills": "portstewartparish",
    "portrush & bushmills": "portstewartparish",
    "portstewart": "portstewartparish",
    "portstewart (portrush & bushmills)": "portstewartparish",
    "kilkerley": "darveranddromiskin",
    "knockbridge": "darveranddromiskin",
    "louth": "darveranddromiskin",
    "darver & dromiskin": "darveranddromiskin",
    "our lady queen of peace pastoral area": "darveranddromiskin",
    "darver & dromiskin (kilkerley, knockbridge & louth)": "darveranddromiskin",
    # 04/12/2026 shared bulletins
    "ardfield & rathbarry": "barryroe",
    "clonakilty": "barryroe",
    "kilmeen & castleventry": "barryroe",
    "rosscarbery & lisavaird": "barryroe",
    "timoleague": "barryroe",
    "caheragh": "bantry",
    "goleen": "bantry",
    "muintir bháire": "bantry",
    "schull": "bantry",
    "drumgooland": "dromara",
    "kinsealy": "portmarnock",
    "newcastle": "saggart",
    "ballinderreen": "kinvara",
    "ballyfin": "mountrath",
    "bennekerry": "askea",
    "tinryland": "askea",
    "nurney/kildangan": "kildareparish",
    "sallins": "naas",
    "two mile house": "naas",
    "bournea (couraganeen)": "roscrea",
    "bournea (couraganeen) (bulletin with roscrea)": "roscrea",
    "kyle and knock": "roscrea",
    "kyle and knock (bulletin with roscrea)": "roscrea",
    "crusheen (inchicronan)": "corofin",
    "crusheen (inchicronan) (bulletin with corofin / imeall bóirne)": "corofin",
    "ruan & dysart": "corofin",
    "ruan & dysart (bulletin with corofin / imeall bóirne)": "corofin",
    "tubber (kilkeedy)": "corofin",
    "tubber (kilkeedy) (bulletin with corofin / imeall bóirne)": "corofin",
    "shannon": "newmarketonfergus",
    "shannon (bulletin with newmarket-on-fergus)": "newmarketonfergus",
    "sixmilebridge": "newmarketonfergus",
    "sixmilebridge (bulletin with newmarket-on-fergus)": "newmarketonfergus",
    "coolcappa - kilcolman": "shanagoldenrobertstownfoynes",
    "glin": "shanagoldenrobertstownfoynes",
    "loughill - ballyhahill": "shanagoldenrobertstownfoynes",
    "st mary's": "stnicholas",
    "ardcath": "curraha",
    "drogheda (holy family)": "stmarysdrogheda",
    "glenmore": "rosbercon",
    "slieverue": "ferrybank",
    "kilmeena": "westportaughaval",
    "barryroe": "barryroe",
    "barryroe (ardfield & rathbarry, clonakilty, kilmeen & castleventry, rosscarbery & lisavaird & timoleague)": "barryroe",
    "bantry": "bantry",
    "bantry (caheragh, goleen, muintir bháire & schull)": "bantry",
    "dromara": "dromara",
    "dromara (drumgooland)": "dromara",
    "portmarnock": "portmarnock",
    "portmarnock (kinsealy)": "portmarnock",
    "saggart": "saggart",
    "saggart (newcastle)": "saggart",
    "kinvara": "kinvara",
    "kinvara (ballinderreen)": "kinvara",
    "mountrath": "mountrath",
    "mountrath (ballyfin)": "mountrath",
    "askea": "askea",
    "askea (bennekerry & tinryland)": "askea",
    "kildare": "kildareparish",
    "kildare (nurney/kildangan)": "kildareparish",
    "naas": "naas",
    "naas (sallins & two mile house)": "naas",
    "roscrea (includes bournea and kyle & knock)": "roscrea",
    "roscrea (includes bournea and kyle & knock) (bournea (couraganeen) & kyle and knock)": "roscrea",
    "corofin (kilnaboy & rath, includes crusheen, ruan & dysart, tubber)": "corofin",
    "corofin (kilnaboy & rath, includes crusheen, ruan & dysart, tubber) (crusheen (inchicronan), ruan & dysart & tubber (kilkeedy))": "corofin",
    "newmarket-on-fergus (includes shannon & sixmilebridge)": "newmarketonfergus",
    "newmarket-on-fergus (includes shannon & sixmilebridge) (shannon & sixmilebridge)": "newmarketonfergus",
    "shanagolden - robertstown - foynes": "shanagoldenrobertstownfoynes",
    "shanagolden - robertstown - foynes (coolcappa - kilcolman, glin & loughill - ballyhahill)": "shanagoldenrobertstownfoynes",
    "st nicholas": "stnicholas",
    "st nicholas (st mary's)": "stnicholas",
    "curraha": "curraha",
    "curraha (ardcath)": "curraha",
    "drogheda (st mary's)": "stmarysdrogheda",
    "drogheda (st mary's) (drogheda (holy family))": "stmarysdrogheda",
    "rosbercon": "rosbercon",
    "rosbercon (glenmore)": "rosbercon",
    "ferrybank": "ferrybank",
    "ferrybank (slieverue)": "ferrybank",
    "westport (aughaval)": "westportaughaval",
    "westport (aughaval) (kilmeena)": "westportaughaval",
    "onefaith: barryroe, clonakilty, timoleague, ardfield & rathbarry, kilmeen & castleventry, rosscarbery & lisavaird": "barryroe",
    "bantry family: bantry, caheragh, goleen, muintir bháire, schull": "bantry",
    "askea (bennekerry, tinryland)": "askea",
    "naas (sallins, two mile house)": "naas",
    "roscrea (bournea, kyle & knock)": "roscrea",
    "corofin (crusheen, ruan & dysart, tubber)": "corofin",
    "newmarket-on-fergus (shannon, sixmilebridge)": "newmarketonfergus",
    "shannon west: shanagolden, robertstown, foynes, glin, loughill-ballyhahill, coolcappa-kilcolman": "shanagoldenrobertstownfoynes",
    "drogheda (st mary's & holy family)": "stmarysdrogheda",
    "westport (aughaval & kilmeena)": "westportaughaval",
    "duniry & abbey": "tynagh",
    "tynagh & killeen (abbey & duniry)": "tynagh",
    # 12/12/2026 amalgamated / joint-newsletter parishes (see ALIAS_TO_CANONICAL)
    "lifford (clonleigh), strabane pastoral area": "clonleighparish",
    "strabane (camus), strabane pastoral area": "camusparish",
    "garvagh": "errigalparish",
    "errigal": "errigalparish",
    "garvagh (errigal)": "errigalparish",
    "melmount": "melmountparish",
    "melmount (mourne)": "melmountparish",
    "melmount (& camus)": "melmountparish",
    "dunfanaghy": "holy-cross-church",
    "dunfanaghy & creeslough (clondahorkey)": "holy-cross-church",
    "templecrone": "drive-1hh7w-ew0v",
    "dungloe (templecrone & lettermacaward)": "drive-1hh7w-ew0v",
    "sion mills": "melmountparish",
    "melmount & sion mills": "melmountparish",
    "caragh": "caraghprosperous",
    "caragh (prosperous)": "caraghprosperous",
    "straide": "straide",
    "bohola": "straide",
    "straide & bohola": "straide",
    "mallow": "mallow",
    "mourne abbey": "mallow",
    "mourne abbey (bulletin with mallow)": "mallow",
    "mallow & mourneabbey": "mallow",
    "charleville": "charleville",
    "newtownshandrum": "charleville",
    "newtownshandrum (bulletin with charleville)": "charleville",
    "charleville & newtownshandrum": "charleville",
    "moyraverty (craigavon)": "moyraverty",
    "seagoe (derrymacash)": "moyraverty",
    "seagoe (bulletin with moyraverty)": "moyraverty",
    "moyraverty & seagoe (craigavon, derrymacash)": "moyraverty",
    "blessington": "blessington",
    "valleymount": "blessington",
    "valleymount (bulletin with blessington)": "blessington",
    "blessington & valleymount": "blessington",
    "st carlo acutis parish (ardfinnan, newcastle & fourmilewater, touraneena)": "ardfinnan",
}
_NAME_TO_CANONICAL_NORM: dict[str, str] = {
    re.sub(r"[^a-z0-9]+", "", key): value for key, value in _NAME_TO_CANONICAL.items()
}

_FACEBOOK_HOST = "facebook.com"
_NORM_RE = re.compile(r"[^a-z0-9]+")


DRIVE_FOLDER_LISTING_ERROR = "Drive folder listing, not a file"


def resolve_harvest_key(value: str) -> str:
    """Map a harvest input (``bruckless``) to the recipe key."""
    key = (value or "").strip().lower()
    if not key:
        return ""
    return HARVEST_INPUT_ALIASES.get(key, key)


def is_drive_folder_listing(url: str) -> bool:
    lower = (url or "").lower()
    return "drive.google.com" in lower and "/folders/" in lower


def reject_drive_folder_listing(result: object) -> object:
    """If an ok result still points at a Drive folder, mark it failed."""
    status = getattr(result, "status", "")
    url = getattr(result, "url", "") or ""
    if status == "ok" and is_drive_folder_listing(url):
        result.status = "error"
        result.error = DRIVE_FOLDER_LISTING_ERROR
    return result


def canonical_key(parish_key: str) -> str:
    key = (parish_key or "").strip()
    return ALIAS_TO_CANONICAL.get(key, key)


def is_alias_key(parish_key: str) -> bool:
    return (parish_key or "").strip() in ALIAS_TO_CANONICAL


def combined_display_name(parish_key: str) -> str | None:
    """Combined A–Z name for a canonical or alias key, if we have one."""
    key = canonical_key(parish_key)
    return COMBINED_DISPLAY_NAMES.get(key)


def _norm_name(value: str) -> str:
    return _NORM_RE.sub("", (value or "").lower())


def canonical_key_for_name(display_name: str, diocese: str | None = None) -> str | None:
    """Canonical parish key for a display name — never another diocese's parish.

    Names are not unique across Ireland: Milford is in Cloyne AND Raphoe,
    Ballycastle in Killala AND Down & Connor, St Paul's in Down & Connor,
    Limerick AND Waterford. Before 11/12/2026 this table was diocese-blind, so
    Cloyne's page said "Milford & Rathmullan", Killala's "Ballycastle (Armoy &
    Ballintoy)" and Down & Connor's / Limerick's "St Paul's (Butlerstown)".

    With *diocese* the match only counts if the canonical parish is in that
    diocese. Without it, a name that another diocese also uses is left alone.
    """
    raw = (display_name or "").strip()
    if not raw:
        return None
    key = _NAME_TO_CANONICAL.get(raw.lower()) or _NAME_TO_CANONICAL_NORM.get(_norm_name(raw))
    if not key:
        return None
    from harvester.diocese_membership import dioceses, diocese_of, folder_for, name_dioceses

    home = diocese_of(key)
    if home is None:
        return key
    if diocese and folder_for(diocese) in dioceses():
        return key if folder_for(diocese) == home else None
    others = name_dioceses(raw) - {home}
    return None if others else key


def name_lookup_keys(display_name: str) -> list[str]:
    """Normalised keys to match a grid name to an internal parish page."""
    keys: list[str] = []
    raw = (display_name or "").strip()
    if not raw:
        return keys
    primary = _norm_name(raw)
    if primary:
        keys.append(primary)
    stripped = re.sub(r"\([^)]*\)", " ", raw).strip()
    extra = _norm_name(stripped)
    if extra and extra not in keys:
        keys.append(extra)
    return keys


def _prefer_bulletin_url(current: str, candidate: str) -> str:
    """Keep the downloadable bulletin URL, not a Facebook page."""
    cur = (current or "").strip()
    cand = (candidate or "").strip()
    if not cand:
        return cur
    if not cur:
        return cand
    cur_fb = _FACEBOOK_HOST in cur.lower()
    cand_fb = _FACEBOOK_HOST in cand.lower()
    if cur_fb and not cand_fb:
        return cand
    if cand_fb and not cur_fb:
        return cur
    if cand.lower().split("?", 1)[0].endswith(".pdf") and not cur.lower().split("?", 1)[0].endswith(".pdf"):
        return cand
    return cur


def collapse_named_links(links: list[tuple[str, str]], diocese: str | None = None) -> list[tuple[str, str]]:
    """Merge alias rows so Ballintra is not listed beside Drumholm.

    Pass *diocese* (recipe folder or public slug) so a name is only merged
    with a parish of that same diocese.
    """
    merged: dict[str, tuple[str, str]] = {}
    passthrough: list[tuple[str, str]] = []
    for name, url in links:
        display = (name or "").strip()
        href = (url or "").strip()
        key = canonical_key_for_name(display, diocese)
        if not key:
            passthrough.append((display, href))
            continue
        label = COMBINED_DISPLAY_NAMES.get(key) or display
        prev = merged.get(key)
        if prev is None:
            merged[key] = (label, href)
        else:
            merged[key] = (label, _prefer_bulletin_url(prev[1], href))
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for name, url in list(merged.values()) + passthrough:
        token = _norm_name(name)
        if not token or token in seen:
            continue
        seen.add(token)
        out.append((name, url))
    out.sort(key=lambda pair: pair[0].lower())
    return out


# Old (diocese folder, page stem) -> new key, for keys that were split because two dioceses
# shared one (08/12/2026). Old page URLs under docs/parishes/<diocese>/ are redirect stubs;
# status/recipe lookups of the old key by that diocese should use the new one.
LEGACY_KEY_REDIRECTS: dict[tuple[str, str], str] = {
    ("cork_and_ross", "togher"): "togher-cork",
    ("cork_and_ross", "monkstown"): "monkstown-cork",
    ("cork_and_ross", "sacredheart"): "sacredheart-cork",
    ("armagh", "donaghmore"): "donaghmorearmagh",
}


def resolve_legacy_key(diocese: str, parish_key: str) -> str:
    """Return the current key for a pre-split (diocese, key) pair; unchanged otherwise."""
    return LEGACY_KEY_REDIRECTS.get(((diocese or "").strip(), (parish_key or "").strip()), parish_key)
