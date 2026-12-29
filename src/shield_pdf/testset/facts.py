"""Makes up the companies, IDs, amounts and dates. None of them is real.

Every PAN has an X as its fourth letter. Real PANs never use X there, because that
letter says what kind of holder it is (P for a person, C for a company, and so on).
"""

import datetime as dt
import random
import string

FIRST = """Aarohi Nandan Vistara Kesari Omkar Sahyadri Triveni Malhar Indrani Bhavika
Chaitra Devrat Falguni Girnar Harit Ishanya Jeevan Kaveri Lavanya Mihir Navrang Ojas
Pallavi Rudra Samriddhi Tapasya Utsav Varada Yamini Zenith Ankur Bhoomi Chirag Dhara
Ekta Garima Himgiri Jagruti Kiran Lotus Madhur Nirmal Pragati Rajhans Shubham Tarang
Udaan Vaibhav Akshar Neelkanth""".split()
TRADE = """Textiles Foods Exports Polymers Engineering Ceramics Packaging Chemicals
Electricals Furnishings Traders Castings Pharma Papers Logistics Agro Plastics Tools
Garments Instruments Cables Minerals Dairy Motors""".split()
ENDING = ["Private Limited", "Limited", "LLP", "and Sons", "Industries", "Enterprises"]
PEOPLE = """Rohan Meera Kunal Anita Suresh Kavita Nikhil Pooja Manoj Sneha Vikram Leena
Harish Nisha Prakash Divya""".split()
SURNAMES = """Kulwane Deshwal Marathkar Joglekarne Patwari Shindalkar Raichand Bhosekar
Tambwala Naikare Godbolane Vaidyar""".split()
BANKS = ["Specimen Sahakari Bank", "Namuna Gramin Bank", "Model Nagari Bank"]
STATES = ["27", "24", "29", "33", "07", "08", "19", "36"]
CITIES = ["Pune", "Surat", "Nashik", "Rajkot", "Mysuru", "Indore", "Nagpur", "Salem"]

_DIGITS36 = string.digits + string.ascii_uppercase


def company(rng: random.Random) -> str:
    return f"{rng.choice(FIRST)} {rng.choice(TRADE)} {rng.choice(ENDING)}"


def person(rng: random.Random) -> str:
    return f"{rng.choice(PEOPLE)} {rng.choice(SURNAMES)}"


def pan(rng: random.Random) -> str:
    letters = "".join(rng.choices(string.ascii_uppercase, k=3))
    return (
        f"{letters}X{rng.choice(string.ascii_uppercase)}"
        f"{rng.randrange(10000):04d}{rng.choice(string.ascii_uppercase)}"
    )


def gstin(rng: random.Random, holder: str) -> str:
    first = f"{rng.choice(STATES)}{holder}{rng.randint(1, 3)}Z"
    return first + gstin_check_digit(first)


def gstin_check_digit(first_14: str) -> str:
    """The last character of a GSTIN is worked out from the other 14."""
    total = 0
    for place, character in enumerate(first_14):
        product = _DIGITS36.index(character) * (1 + place % 2)
        total += product // 36 + product % 36
    return _DIGITS36[(36 - total % 36) % 36]


def number(rng: random.Random, prefix: str = "", digits: int = 8) -> str:
    return prefix + "".join(rng.choices(string.digits, k=digits))


def indian(value: int) -> str:
    """12345678 becomes 1,23,45,678."""
    text = str(value)
    head, tail = text[:-3], text[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([*groups, tail])


def date(rng: random.Random, first_year=2023, last_year=2026) -> dt.date:
    return dt.date(rng.randint(first_year, last_year), 1, 1) + dt.timedelta(
        days=rng.randrange(365)
    )


def written(day: dt.date, style: int) -> str:
    return [
        f"{day:%d/%m/%Y}",
        f"{day:%d-%m-%Y}",
        f"{day.day} {day:%B %Y}",
        f"{day:%d-%b-%Y}",
        f"{day:%d.%m.%Y}",
    ][style % 5]
