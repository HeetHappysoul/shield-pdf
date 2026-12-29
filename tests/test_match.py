from dataclasses import replace

import pytest
from helpers import row

from shield_pdf.match import compare, plain
from shield_pdf.picture import SeenWord
from shield_pdf.textlayer import StoredWord


def differences(stored, seen, second=None):
    return compare(
        row(StoredWord, stored), row(SeenWord, seen), row(SeenWord, second or seen)
    ).differences


def test_same_text_has_no_difference():
    result = compare(row(StoredWord, "Rs. 4.90 Cr"), row(SeenWord, "Rs. 4.90 Cr"), [])
    assert result.differences == []
    assert result.places == result.same == 3


def test_changed_amount_is_found_with_both_readings():
    (d,) = differences("Total 99.0 Cr", "Total 4.90 Cr")
    assert (d.kind, d.stored, d.seen, d.second) == ("changed", "99.0", "4.90", "4.90")
    assert d.before == "Total"
    assert d.after == "Cr"


def test_added_and_missing_words_become_one_line_each():
    stored = row(StoredWord, "Paid in full", y=0.2)
    seen = row(SeenWord, "Not valid", y=0.8)
    found = compare(stored, seen, seen).differences
    assert [(d.kind, d.stored, d.seen) for d in found] == [
        ("added", "Paid in full", ""),
        ("missing", "", "Not valid"),
    ]


def test_joined_and_split_words_are_not_differences():
    joined = [StoredWord("Rs.4.90", (0.10, 0.5, 0.18, 0.515))]
    split = [
        SeenWord("Rs.", (0.10, 0.5, 0.13, 0.515), 1.0, 0),
        SeenWord("4.90", (0.14, 0.5, 0.18, 0.515), 1.0, 0),
    ]
    assert compare(joined, split, split).differences == []


@pytest.mark.parametrize(
    ("a", "b"),
    [("“Total”", '"total"'), ("Limited,", "LIMITED"), ("Rs. 4.90", "rs 4.90")],
)
def test_harmless_writing_styles_are_equal(a, b):
    assert plain(a) == plain(b)


@pytest.mark.parametrize(
    ("a", "b"), [("4.90", "490"), ("4.90", "4.96"), ("4,90", "490")]
)
def test_marks_inside_numbers_count(a, b):
    assert plain(a) != plain(b)


@pytest.mark.parametrize(
    ("a", "b", "same"),
    [
        ("12.5", "12.50", True),
        ("825,583.00", "8,25,583", True),
        ("Rs. 4,90,000", "Rs.490,000", True),
        ("1,234", "1.234", False),
        ("12.10.2025", "12.1.2025", False),
        ("INV100", "INV1", False),
    ],
)
def test_the_same_value_in_another_style(a, b, same):
    assert (plain(a) == plain(b)) is same


def test_a_layer_that_slipped_down_at_an_angle_is_not_a_difference():
    seen = row(SeenWord, "the Secretary, Dhanalekshmi")
    stored = [
        StoredWord(w.text, (w.box[0], w.box[1] + 0.017, w.box[2], w.box[3] + 0.017))
        for w in seen
    ]
    assert compare(stored, seen, seen).differences == []


def test_two_swapped_values_are_still_changes():
    stored = row(StoredWord, "Income 50,000") + row(StoredWord, "Loan 90,000", y=0.52)
    seen = row(SeenWord, "Income 90,000") + row(SeenWord, "Loan 50,000", y=0.52)
    found = compare(stored, seen, seen).differences
    assert [(d.kind, d.stored, d.seen) for d in found] == [
        ("changed", "50,000", "90,000"),
        ("changed", "90,000", "50,000"),
    ]


def test_an_added_not_is_seen_even_beside_the_word_notice():
    stored = row(StoredWord, "is not serving a notice period")
    printed = row(SeenWord, "is not serving a notice period")
    left = printed.pop(1).box[
        0
    ]  # the forger squeezed "not" into the place of "serving"
    _, top, right, bottom = printed[1].box
    printed[1] = replace(printed[1], box=(left, top, right, bottom))
    found = compare(stored, printed, printed).differences
    assert any("not" in d.stored.split() for d in found)
