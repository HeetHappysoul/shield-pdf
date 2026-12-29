"""The trained model and the fixed rules together, on clean readings."""

import pytest
from helpers import row

from shield_pdf import decide, scoring
from shield_pdf.clues import clues_for
from shield_pdf.match import compare
from shield_pdf.picture import SeenWord
from shield_pdf.report import Result
from shield_pdf.textlayer import StoredWord


def judged(
    stored: str, seen: str, ink: float = 0.2, share: float = 1.0, nearby: int = 0
):
    printed = row(SeenWord, seen)
    (d,) = compare(row(StoredWord, stored), printed, printed).differences
    clued = clues_for(d, ink, nearby)
    model = scoring.load()
    return decide.judge(clued, model.score(clued), model.cutoffs, 1, share)


@pytest.mark.parametrize("stored", ["99.00", "49.00", "490.00", "9.90", "4.98"])
def test_every_size_of_change_to_an_amount_is_serious(stored):
    found = judged(f"Turnover in Cr {stored}", "Turnover in Cr 4.90")
    assert found.level is Result.SERIOUS


@pytest.mark.parametrize(
    ("stored", "seen"),
    [
        ("Rs. 4.90 Lakh", "Rs. 4.90 Crore"),
        ("The client is eligible", "The client is not eligible"),
        ("Valid until 31.03.2028", "Valid until 31.03.2026"),
        ("Rs. 21,56,137/-", "Rs. 21,56,173/-"),
        ("Loan account is open", "Loan account is closed"),
        ("Paid within 6 years", "Paid within 6 months"),
        ("Name Tarini Shah", "Name Meenal Shah"),
    ],
)
def test_units_dates_and_a_missing_not_are_serious(stored, seen):
    assert judged(stored, seen).level is Result.SERIOUS


@pytest.mark.parametrize(
    ("stored", "seen"), [("Tota1 amount", "Total amount"), ("tbe client", "the client")]
)
def test_ordinary_misread_words_are_ignored(stored, seen):
    assert judged(stored, seen) is None


def test_a_number_that_was_cut_short_is_not_serious():
    found = judged("Total 349.81", "Total 17,349.81")
    assert found is None or found.level is Result.LOOK


def test_a_changed_amount_on_a_very_messy_page_still_gets_a_look():
    found = judged("Rs. 7,250.00", "Rs. 5,250.00", nearby=200)
    assert found.level is Result.LOOK


def test_nothing_is_serious_when_most_of_the_page_does_not_line_up():
    found = judged("Rs. 99.00 Cr", "Rs. 4.90 Cr", share=0.3)
    assert found.level is Result.LOOK


def test_text_in_a_script_that_ocr_cannot_read_is_never_serious():
    words = row(StoredWord, "कुल राशि का भुगतान किया गया")
    (d,) = compare(words, [], []).differences
    clued = clues_for(d, ink=0.0)
    model = scoring.load()
    found = decide.judge(clued, model.score(clued), model.cutoffs, 1)
    assert found.level is Result.LOOK


@pytest.mark.parametrize(
    ("stored", "seen"),
    [
        ("The client is not eligible", "The client is eligible"),
        ("The client can", "The client cannot"),
        ("Interest of 41.1 paid", "Interest of 4.11 paid"),
    ],
)
def test_a_lost_not_and_a_moved_point_are_serious(stored, seen):
    assert judged(stored, seen).level is Result.SERIOUS


def test_a_whole_different_word_needs_a_look():
    found = judged("Payable to Tarini Kothariya", "Payable to Meenal Kothariya")
    assert found is not None and found.stored == "Tarini"
