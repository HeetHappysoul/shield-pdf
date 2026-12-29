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
