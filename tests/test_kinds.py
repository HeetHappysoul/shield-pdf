import pytest

from shield_pdf.kinds import (
    id_check,
    in_scraps,
    is_not,
    kind_of,
    not_lost_or_added,
    other_word,
    point_moved,
    turned_around,
    unit_swapped,
    value_in,
    well_formed,
)
from shield_pdf.testset import facts


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("4.90", "amount"),
        ("Rs. 4,90,00,000", "amount"),
        ("Crore", "unit"),
        ("31/03/2027", "date"),
        ("2024-25", "date"),
        ("17 May 2025", "date"),
        ("ABCXE1234F", "id"),
        ("9900123456789", "id"),
        ("not", "meaning"),
        ("ineligible", "meaning"),
        ("certificate", "text"),
        ("", "text"),
        ("()", "text"),
    ],
)
def test_kind(text, kind):
    assert kind_of(text) == kind


def test_a_name_is_known_from_the_words_around_it():
    assert kind_of("Aarohi", after="Textiles Private Limited") == "name"
    assert kind_of("Meera", before="Employee:") == "name"
    assert kind_of("Meera") == "text"


def test_the_same_value_written_in_two_ways():
    assert value_in("4,90,00,000") == value_in("4.90 Cr") == 49_000_000


@pytest.mark.parametrize(
    ("text", "kind", "good"),
    [
        ("4,90,000.00", "amount", True),
        ("490,000", "amount", True),
        ("391,96.00", "amount", False),
        ("4.9O", "amount", False),
        ("31/02/2025", "date", False),
        ("28/02/2025", "date", True),
        ("22ZXB0915031", "id", True),
        ("Textiles", "name", True),
        ("Text1les", "name", False),
    ],
)
def test_well_formed(text, kind, good):
    assert well_formed(text, kind) is good


def test_gstin_check_digit(rng):
    good = facts.gstin(rng, facts.pan(rng))
    assert id_check(good) is True
    last = "A" if good[-1] != "A" else "B"
    assert id_check(good[:-1] + last) is False
    assert id_check("INV1234567") is None


@pytest.mark.parametrize(
    ("stored", "seen", "swapped"),
    [
        ("Crore", "Lakh", True),
        ("4.90 Cr", "4.90 Lakh", True),
        ("Cr", "Crore", False),
        ("Crove", "Crore", False),
        ("4.90 Cr", "4.90 Cr", False),
        ("9.90 Cr", "4.90 Lakh", False),
        ("12 months", "12 years", True),
        ("50 kg", "50 tonnes", True),
        ("50 kgs", "50 kg", False),
    ],
)
def test_a_swapped_unit(stored, seen, swapped):
    assert unit_swapped(stored, seen) is swapped


def test_only_a_clear_not_counts():
    assert is_not("not")
    assert is_not("NOT,")
    assert not is_not("no.")  # "Invoice no."
    assert not is_not("note")


@pytest.mark.parametrize(
    ("stored", "seen", "answer"),
    [
        ("available", "not available", True),
        ("not available", "available", True),
        ("can be treated", "cannot be treated", True),
        ("not eligible", "not eligible.", False),
        ("not payable", "available", False),
    ],
)
def test_a_lost_or_added_not(stored, seen, answer):
    assert not_lost_or_added(stored, seen) is answer


@pytest.mark.parametrize(
    ("stored", "seen", "answer"),
    [
        ("41.1", "4.11", True),
        ("63.207", "632.07", True),
        ("411", "4.11", False),  # scanners often lose a point
        ("8.77500.", "8,775.00", False),
    ],
)
def test_a_moved_decimal_point(stored, seen, answer):
    assert point_moved(stored, seen) is answer


def test_a_misread_word_is_not_another_word():
    assert other_word("Tarini", "Meenal")
    assert not other_word("Kothariva", "Kothariya")
    assert other_word("Kesar Valley", "Silverneem")
    assert not other_word("pany", "Library")  # a capital letter doesn't turn small


@pytest.mark.parametrize(
    ("stored", "seen", "answer"),
    [
        ("closed", "open", True),
        ("paid", "unpaid", True),
        ("earned a profit", "earned a loss", True),
        ("Included", "excluded.", True),
        ("closed", "close", False),
        ("closed today", "open", False),
        ("the", "other", False),
    ],
)
def test_a_word_that_became_its_opposite(stored, seen, answer):
    assert turned_around(stored, seen) is answer


def test_a_name_in_scraps_is_a_broken_reading():
    assert in_scraps("Pr ive", "Private")
    assert in_scraps("E", "Enterprises")
    assert not in_scraps("Tarini", "Meenal")
    assert not in_scraps("A Shah", "B Shah")


def test_an_amount_can_end_with_a_slash_and_a_dash():
    assert well_formed("21,56,173/-", "amount")
    assert not well_formed("21,56/173", "amount")
