from datetime import date

from harvester.replay import reconcile_filename_date as r


def test_typo_month_uses_upload_date():
    assert r(date(2026, 9, 6), date(2026, 12, 7)) == date(2026, 12, 7)   # Donnycarney 6.9.2026
    assert r(date(2026, 11, 6), date(2026, 12, 2)) == date(2026, 12, 2)  # Palmerstown 05-06-Nov


def test_agreeing_dates_and_other_cases_keep_filename_date():
    assert r(date(2026, 11, 29), date(2026, 12, 1)) == date(2026, 11, 29)
    assert r(date(2025, 12, 7), date(2026, 12, 7)) == date(2025, 12, 7)   # back-fill from an older year
    assert r(date(2026, 12, 13), date(2026, 12, 7)) == date(2026, 12, 13)
    assert r(None, date(2026, 12, 7)) == date(2026, 12, 7)
    assert r(date(2026, 12, 6), None) == date(2026, 12, 6)
