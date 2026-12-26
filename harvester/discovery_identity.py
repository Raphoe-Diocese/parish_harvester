"""Verified negative parish provenance, not a general hostname allowlist."""
from urllib.parse import urlparse


# Ferns' Kilrush/Askamore and Killaloe's St Senan's, Kilrush, are distinct.
# The Clare PDF has a valid date but is not issued for the Wexford parish.
# Authorities: https://ferns.ie/kilrush/ and https://www.kilrushparish.com/our-parish/
# Churchtown in north Cork is not the Dublin parish of the same name (its recipe asked the Dublin website until 23/12/2026).
_DISPROVED_ORIGINS = {
    "kilrush": frozenset({"kilrushparish.com"}),
    "churchtownliscarroll": frozenset({"churchtownparish.com"}),
    "latton": frozenset({"tullycorbetparish.com"}),  # Ballybay's
}

# Schools, payment pages, a hotel, a charity, a friary, webcam companies and others that a diocese's parish page also links to. Until 23/12/2026 forty of them
# were kept as "the parish website": they were asked for a newsletter every Sunday, and one gave a photo of schoolchildren.
_NOT_PARISH_SITES = frozenset("""
    ballinreens.ie broadfordns.com burgessns.weebly.com castlereacs.com clonbulloguens.weebly.com clonlarans.ie coolderryns.weebly.com
    cooraclarens.scoilnet.ie croghanschool.weebly.com doonahans.com dunkerrinsns.scoilnet.ie feaklens.com flagmountns.ie
    kilbahaschool.com kilkishen.weebly.com kilkishenns.com killaloebns.com kilmihilns.ie kinnittyns.ie knockatallonns.com
    liosanhalla.scoilnet.ie milfordcommunitycouncil.wordpress.com mountshannonschool.net rathoens.wordpress.com shinronens.ie sjt.ie
    standrews.ie stciaransballygawley.org stmartinsps.co.uk suncroftns.ie templederryns.ie tinrylandns.ie
    prayerandspirituality.com pay-payzone.easypaymentsplus.com platform.payzone.ie
    ballymascanlon.com mscmissions.ie theabbeymultyfarnham.ie
    armaghpriest.com armaghprays.com resource-ni.com acnireland.org trocaire.org
""".split())
# A webcam company's front page is nobody's; the page of one church on it can carry that parish's newsletter.
_WEBCAM_COMPANIES = frozenset("ipcamlive.com twitch.tv churchmedia.tv churchservices.tv churchtv.ie mcn.live mcnmedia.tv".split())


def not_a_parish_site(url: str) -> bool:
    """True for a website known to belong to a school, a company or anybody else but a parish."""
    try:
        parts = urlparse(url or "")
        host = (parts.hostname or "").lower().rstrip(".").removeprefix("www.")
    except ValueError:
        return False
    return host in _NOT_PARISH_SITES or (host in _WEBCAM_COMPANIES and not parts.path.strip("/"))


def disproved_parish_origin(parish_key: str, *urls: str) -> bool:
    """Reject only confirmed wrong parish/host pairs, not novel sources."""
    blocked = _DISPROVED_ORIGINS.get(parish_key)
    if not blocked:
        return False
    for url in urls:
        try:
            host = (urlparse(url or "").hostname or "").lower().rstrip(".").removeprefix("www.")
        except ValueError:
            continue  # normal URL validation handles malformed input separately
        if host in blocked:
            return True
    return False
