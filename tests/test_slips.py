"""The table of common scanner slips."""

import pytest

from shield_pdf import slips


@pytest.mark.parametrize(
    ("stored", "seen", "swaps"),
    [
        ("4490", "1490", [("1", "4")]),
        ("12", "34", [("3", "1"), ("4", "2")]),
        ("349.81", "17349.81", None),  # cut short, not swapped
        ("tnv7", "inv7", None),
        ("4.90", "4.90", None),
    ],
)
def test_swapped_digits(stored, seen, swaps):
    assert slips.digit_swaps(stored, seen) == swaps


def test_a_common_slip_scores_higher_than_a_rare_one():
    counts = slips.count([[("1", "4")]] * 9 + [[("5", "6")], None])
    assert counts == {"14": 9, "56": 1}
    common = slips.how_usual([("1", "4")], counts)
    rare = slips.how_usual([("5", "1")], counts)
    assert common > 0 > rare
    assert slips.how_usual(None, counts) == 0


def test_a_broken_reading_is_not_counted():
    assert slips.count([[("1", "4"), ("2", "3"), ("5", "6")]]) == {}


def test_the_saved_table_knows_that_1_is_often_read_as_4():
    assert slips.usual("4490", "1490") > 1 > slips.usual("5490", "1490")
