"""Two-week newsletters show their later Sunday (Portumna, 05/12/2026)."""
import unittest

from ocr.bulletin_layout import _winning_issue_line, body_should_be_hidden, read_parish_issue_date

PORTUMNA = (
    "Portumna Parish\nSunday 22nd November 2026\n"
    "Our Lord Jesus Christ, King of the Universe\n&\n"
    "Sunday 29th November 2026\nFirst Sunday of Advent\n"
)


class TwoWeekIssueTests(unittest.TestCase):
    def test_lone_ampersand_joins_the_second_sunday(self):
        self.assertEqual(_winning_issue_line(PORTUMNA, "2026-11-29")[1], "2026-11-29")
        self.assertFalse(body_should_be_hidden(PORTUMNA, "2026-11-29"))

    def test_masthead_label_uses_the_later_sunday(self):
        self.assertEqual(read_parish_issue_date(PORTUMNA, not_after="2026-11-29"), "2026-11-29")

    def test_trailing_and_on_first_line(self):
        text = "Sunday 22nd November 2026 and\nSunday 29th November 2026\n"
        self.assertEqual(_winning_issue_line(text, "2026-11-29")[1], "2026-11-29")

    def test_unjoined_later_date_is_not_the_issue(self):
        text = "Sunday 22nd November 2026\nWelcome to the parish\nSunday 29th November 2026 collection\n"
        self.assertEqual(_winning_issue_line(text, "2026-11-29")[1], "2026-11-22")

    def test_old_single_week_still_hidden(self):
        self.assertTrue(body_should_be_hidden("Sunday 15th November 2026\nNotices\n", "2026-11-29"))

    def test_second_sunday_after_harvest_is_ignored(self):
        text = "Sunday 29th November 2026\n&\nSunday 6th December 2026\n"
        self.assertEqual(_winning_issue_line(text, "2026-11-29")[1], "2026-11-29")


if __name__ == "__main__":
    unittest.main()
