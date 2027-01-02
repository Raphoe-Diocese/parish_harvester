from scripts import office_hours as oh


def test_times_are_copied_word_for_word():
    assert oh.hours_in("Parish Office Hours: Monday to Friday 10am - 1pm. Phone 074 000") == "Monday to Friday 10am - 1pm"
    assert oh.hours_in("The office is open Tue, Wed & Fri 11am-3pm for Mass cards") == "Tue, Wed & Fri 11am-3pm"
    assert oh.hours_in("The parish office will be closed until Monday 5th January") == ""
    assert oh.hours_in("Office hours: please ring first") == ""


def test_kept_only_when_three_weeks_agree():
    said = "Monday 10am - 1pm"
    assert oh.agreed({(2026, 49): said, (2026, 50): said, (2026, 51): said, (2026, 52): "Friday 9am - 1pm"}) == said
    assert oh.agreed({(2026, 49): said, (2026, 50): said}) == ""
