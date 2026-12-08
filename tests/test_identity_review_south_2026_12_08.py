"""Identity review (south) 08/12/2026."""
from scripts import withhold_misfiled_kerry as w


def _kilgarvan():
    return next(i for i in w.INCIDENTS if i.diocese == "kerry" and "kilgarvan" in i.names)


def test_kilgarvan_own_issue_is_not_withheld():
    own = "KILGARVAN PARISH, CHURCH OF ST. PATRICK. Parish Office. Beaufort beaufort@dioceseofkerry.ie Black Valley"
    copy = "ST. MARY'S PARISH CHURCH, BEAUFORT beaufort@dioceseofkerry.ie OUR LADY OF THE VALLEY CHURCH, BLACK VALLEY"
    assert not _kilgarvan().identifies(own)
    assert _kilgarvan().identifies(copy)


def test_cork_togher_louth_copy_is_withheld():
    inc = next(i for i in w.INCIDENTS if i.diocese == "cork_and_ross")
    assert inc.identifies("St. Colmcille's Pastoral Area Newsletter www.monasterboiceparish.com www.termonfechinparish.ie")
    assert not inc.identifies("Togher Cork parish notices")
