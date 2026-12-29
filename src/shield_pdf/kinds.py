"""Says what kind of fact a piece of text is: an amount, unit, date, ID, name, a word
that turns the meaning around, or ordinary text."""

import datetime as dt
import re
import unicodedata

from rapidfuzz import fuzz

IMPORTANT = ("amount", "unit", "date", "id", "name", "meaning")

UNITS = {
    "cr", "crs", "crore", "crores", "lakh", "lakhs", "lac", "lacs", "thousand",
    "million", "billion", "mn", "bn",
}  # fmt: skip
_UNIT_VALUE = {"cr": 1e7, "la": 1e5, "th": 1e3, "mi": 1e6, "mn": 1e6, "bi": 1e9}
_UNIT_VALUE |= {"bn": 1e9}
_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
    r"sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
_DATE = re.compile(
    rf"\d{{1,2}}[/.-]\d{{1,2}}[/.-](?:\d{{4}}|\d{{2}})"
    rf"|\d{{1,2}}[-\s/]?{_MONTH}[-\s/,]*(?:\d{{4}}|\d{{2}})?"
    rf"|{_MONTH}[-\s,]*\d{{2,4}}|(?:19|20)\d\d(?:-\d{{2,4}})?|{_MONTH}",
    re.IGNORECASE,
)
_NUMERIC_DATE = re.compile(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})")
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_TURNS = {
    "not", "no", "never", "without", "cannot", "neither", "nor", "except", "unless",
}  # fmt: skip
_STATES = {
    "eligible", "paid", "approved", "rejected", "passed", "failed", "valid", "exempt",
    "audited", "complete", "active", "cancelled", "secured", "allowed", "compliant",
    "qualified", "satisfied", "verified", "suspended",
}  # fmt: skip
_COMPANY = re.compile(
    r"^(?:\W*[A-Z]\w+\W*){0,3}\W*(?:Private|Pvt|Limited|Ltd|LLP|Industries|Enterprises|"
    r"Traders|Corporation|and Sons|& Sons|& Co)\b",
)
_NAME_LABEL = re.compile(
    r"(?:\bname|m/s|holder|client|customer|buyer|borrower|applicant|employee|bill to|"
    r"sold to|company|entity|staff member|shri|smt|mr|mrs|ms)\W*$",
    re.IGNORECASE,
)

PAN = re.compile(r"[A-Z]{5}\d{4}[A-Z]")
GSTIN = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][A-Z\d]Z[A-Z\d]")
IFSC = re.compile(r"[A-Z]{4}0[A-Z\d]{6}")


def kind_of(text: str, before: str = "", after: str = "") -> str:
    bare = text.strip(" \t()[]{}:;,.'\"*|_-")
    words = [w.strip("()[]:;,.'\"").casefold() for w in bare.split()]
    if not words or not any(w for w in words):
        return "text"
    if any(w in _TURNS for w in words) or (
        len(words) == 1 and _state(words[0]) is not None
    ):
        return "meaning"
    if len(words) == 1 and words[0] in UNITS:
        return "unit"
    if any(looks_like_id(w) for w in bare.split()):
        return "id"
    if _DATE.fullmatch(bare):
        return "date"
    if number_in(bare) is not None and re.search(r"\d", bare):
        letters = sum(c.isalpha() for c in bare)
        digits = sum(c.isdigit() for c in bare)
        if digits >= letters:
            return "amount"
        if any(w in UNITS for w in words):
            return "amount"
    if (
        bare[:1].isupper()
        and len(re.sub(r"\W", "", bare)) > 2
        and (_COMPANY.search(f"{bare} {after}") or _NAME_LABEL.search(before))
    ):
        return "name"
    return "text"


def turns_meaning(text: str) -> bool:
    """Does it have a word like "not"? Losing one turns a sentence around."""
    return any(w.strip(".,:;()\"'").casefold() in _TURNS for w in text.split())


def other_script(text: str) -> bool:
    """Is it mostly in a script that our OCR can't read, such as Hindi or Gujarati?"""
    letters = [c for c in text if c.isalpha() or unicodedata.category(c) in "MnMc"]
    return sum(ord(c) > 0x24F for c in letters) > len(letters) / 2


_NOT = {"not", "never", "without", "cannot"}  # "no" is left out: "no." means number


def is_not(text: str) -> bool:
    """Is it one word that turns a sentence around, such as "not"?"""
    return text.strip(".,:;()\"'").casefold() in _NOT


def point_moved(stored: str, seen: str) -> bool:
    """Is it the same digits with the decimal point elsewhere, such as "4.11" and
    "41.1"? Both must have a point, because scanners often lose one."""
    a, b = (re.sub(r"[^\d.]", "", t).strip(".") for t in (stored, seen))
    if stored.count(",") != seen.count(",") or " " in stored:  # a broken reading
        return False
    same = a.replace(".", "") == b.replace(".", "")
    return same and a.count(".") == b.count(".") == 1 and a != b


def not_lost_or_added(stored: str, seen: str) -> bool:
    """Is a "not" the only thing that differs, as in "not eligible" and "eligible", or
    "cannot" and "can"?"""

    def split(text: str) -> tuple[list[str], int]:
        words = re.findall(r"[^\W_]+", text.casefold().replace("cannot", "can not"))
        return [w for w in words if w not in _NOT], sum(w in _NOT for w in words)

    (a, nots_a), (b, nots_b) = split(stored), split(seen)
    return bool(a) and a == b and nots_a != nots_b


_WORD = re.compile(r"[^\W\d_]{4,}")


def other_word(stored: str, seen: str) -> bool:
    """Is it a whole different word, such as "Meenal" and "Tarini"? A scanner that
    misreads keeps most of the letters."""
    a, b = (t.strip(".,:;()\"'").casefold() for t in (stored, seen))
    if not (_WORD.fullmatch(a) and _WORD.fullmatch(b)):
        return False
    return fuzz.ratio(a, b) < 50 and well_formed(stored, "text")


def unit_swapped(stored: str, seen: str) -> bool:
    """Is it the same text with another unit, such as "4.90 Cr" and "4.90 Lakh"?"""
    a, b = (re.findall(r"[a-z]+|[^a-z\s]+", t.casefold()) for t in (stored, seen))
    if len(a) != len(b):
        return False
    other = [(x, y) for x, y in zip(a, b, strict=True) if x != y]
    return bool(other) and all(
        x in UNITS and y in UNITS and _UNIT_VALUE[x[:2]] != _UNIT_VALUE[y[:2]]
        for x, y in other
    )


def _state(word: str) -> str | None:
    for start in ("", "un", "in", "non", "dis", "ir"):
        if word.startswith(start) and word[len(start) :].lstrip("-") in _STATES:
            return start
    return None


def looks_like_id(word: str) -> bool:
    bare = word.strip("()[]:;,.'\"")
    if re.search(r"[,.]", bare):
        return False
    core = re.sub(r"[/-]", "", bare)
    digits = sum(c.isdigit() for c in core)
    if not core.isalnum() or _DATE.fullmatch(bare):
        return False
    if core.isdigit():
        return len(core) >= 8
    return len(core) >= 6 and digits >= 3 and core.upper() == core


def number_in(text: str) -> float | None:
    """The first number in a text: "Rs. 4,90,000.00" gives 490000."""
    found = _NUMBER.search(text)
    return float(found[0].replace(",", "")) if found else None


def value_in(text: str) -> float | None:
    """The number with its unit: "4.90 Cr" and "4,90,00,000" both give 49000000."""
    number = number_in(text)
    if number is None:
        return None
    for word in re.findall(r"[a-z]+", text.casefold()):
        if word in UNITS:
            return number * _UNIT_VALUE[word[:2]]
    return number


def well_formed(text: str, kind: str) -> bool:
    """Is the text written as a careful person would write a fact of this kind?
    Honest OCR mistakes often break the form, as in "4.9O" or "391,96.00"."""
    bare = text.strip(" ()").rstrip(" .,:;)")
    if kind == "amount":
        bare = re.sub(r"^(?:rs\.?|inr|₹|-)\s*", "", bare, flags=re.IGNORECASE)
        number, *rest = bare.split() or [""]
        if any(w.casefold().strip(".") not in UNITS for w in rest):
            return False
        whole = r"(?:\d{1,3}(?:,\d{3})*|\d{1,2}(?:,\d{2})*,\d{3}|\d+)"
        return bool(re.fullmatch(whole + r"(?:\.\d{1,2})?%?", number.lstrip("-")))
    if kind == "date":
        if found := _NUMERIC_DATE.fullmatch(bare):
            day, month, year = (int(n) for n in found.groups())
            try:
                dt.date(year, month, day)
            except ValueError:
                return False
            return 1900 < year < 2100
        return bool(_DATE.fullmatch(bare))
    if kind == "id":
        return bool(re.fullmatch(r"[A-Z\d]+(?:[/-][A-Z\d]+)*", bare))
    if kind == "unit":
        return bare.casefold() in UNITS
    return bool(re.fullmatch(r"[A-Za-z][a-z]*(?:[ '&/-]+[A-Za-z][a-z]*)*", bare))


def id_check(text: str) -> bool | None:
    """True or False if this kind of ID has rules we can test, None if it doesn't."""
    bare = re.sub(r"\W", "", text)
    if len(bare) == 15 and bare[:2].isdigit():
        return bool(GSTIN.fullmatch(bare)) and _gstin_digit(bare[:14]) == bare[14]
    digits = sum(c.isdigit() for c in bare)
    if len(bare) == 10 and bare[:3].isalpha() and digits <= 5:
        return bool(PAN.fullmatch(bare))
    if len(bare) == 11 and bare[:4].isalpha():
        return bool(IFSC.fullmatch(bare))
    return None


def _gstin_digit(first_14: str) -> str:
    symbols = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    total = 0
    for place, character in enumerate(first_14):
        product = symbols.index(character) * (1 + place % 2)
        total += product // 36 + product % 36
    return symbols[(36 - total % 36) % 36]
