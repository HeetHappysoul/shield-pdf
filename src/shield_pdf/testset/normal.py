"""Makes normal, computer-made PDFs. In some, one fact is covered by another value.

Each page is drawn twice from the same seed: once with the stored value and once with
the value that a person should see. The second drawing is the source of the patch, so
the patch fits its background. The fonts come from Windows, so this only runs there.
"""

import io
import json
import logging
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pypdf import PdfReader, PdfWriter
from pypdf import generic as g

from shield_pdf.testset import facts
from shield_pdf.testset.changes import _NEW

logging.getLogger("fontTools").setLevel(logging.ERROR)
FOLDER = Path("var/normal")
WIDE, TALL = 595, 842
FONTS = ["arial", "times", "calibri", "georgia", "verdana", "tahoma", "segoeui"]
SWAP = {"approved": "rejected", "rejected": "approved"}
TRICKS = (
    "picture", "part-scan", "box and text", "stamp note", "letter map",
    "part-scan with invisible text", "form field", "white", "faint", "clipped",
    "invisible",
)  # fmt: skip
HIDDEN = ("white", "faint", "clipped", "invisible")
HONEST = (
    "plain", "picture logo", "picture chart", "drawn chart", "picture stamp on text",
    "drawn stamp on text", "watermark below", "picture watermark", "highlighter",
    "signature", "sideways text", "patch with the same words", "empty box", "pattern",
    "photo", "level stamp on text", "symbols and Hindi", "small and light print",
    "letterhead picture", "two columns", "lines through text",
    "signature over text", "watermark over text", "filled form",
    "part-scan with the same text",
)  # fmt: skip


@dataclass
class Fact:
    kind: str
    text: str
    x: float
    y: float  # where the letters stand
    wide: float
    size: float
    back: tuple[int, int, int]


class Sheet:
    """One page. `swap` is (number of the fact, other text). With `blank`, the place of
    that fact stays empty. Text between the two heights in `unseen` is invisible."""

    def __init__(
        self, seed: int, swap=None, before=None, blank=False, unseen=(0.0, 0.0)
    ):
        self.rng = random.Random(seed)
        self.swap, self.blank, self.facts = swap, blank, []
        self.unseen = unseen
        self.pdf = pdf = FPDF(unit="pt", format=(WIDE, TALL))
        pdf.set_auto_page_break(False)
        pdf.add_page()
        name = self.rng.choice(FONTS)
        for style, end in (("", ""), ("B", "bd" if name in _BD else "b")):
            pdf.add_font("main", style, f"C:/Windows/Fonts/{name}{end}.ttf")
            pdf.add_font("own", style, f"C:/Windows/Fonts/{name}{end}.ttf")
        self.size = self.rng.uniform(9, 12)
        if before:
            before(self)
        self.draw()

    def say(self, x, y, text, size=0.0, bold=False, color=(20, 20, 20)):
        self.pdf.set_font("main", "B" if bold else "", size or self.size)
        self.pdf.set_text_color(*color)
        hide = self.unseen[0] < y < self.unseen[1]
        self.pdf.text_mode = "INVISIBLE" if hide else "FILL"
        self.pdf.text(x, y, text)
        return x + self.pdf.get_string_width(text)

    def fact(self, x, y, kind, text, back=(255, 255, 255), right=False):
        """`right` means that x is where the text ends."""
        number = len(self.facts)
        shown = self.swap[1] if self.swap and self.swap[0] == number else text
        self.pdf.set_font("main", "", self.size)
        wide = self.pdf.get_string_width(shown)
        x -= wide if right else 0
        self.facts.append(Fact(kind, text, x, y, wide, self.size, back))
        if self.blank and self.swap[0] == number:
            return x + wide
        return self.say(x, y, shown)

    def draw(self):
        rng, x, y = self.rng, 56, 70
        client, title = facts.company(rng), rng.choice(_TITLES)
        self.say(x, y, title, size=16, bold=True)
        y += 34
        step = self.size * 1.9
        for label, kind, text in (
            ("Customer: ", "name", client),
            ("PAN: ", "id", facts.pan(rng)),
            ("Date of issue: ", "date", _day(rng)),
            ("Request status: ", "meaning", rng.choice(sorted(SWAP))),
        ):  # fmt: skip
            self.fact(self.say(x, y, label), y, kind, text)
            y += step
        for line in rng.sample(_LINES, 3):
            self.say(x, y, line)
            y += step
        y += 8
        dark = rng.choice([(28, 44, 82), (60, 60, 60), (12, 92, 80), (120, 30, 40)])
        stripe = rng.choice([(238, 242, 250), (245, 240, 230), (255, 255, 255)])
        row = step * 1.05
        self.pdf.set_fill_color(*dark)
        self.pdf.rect(x, y, 483, row, style="F")
        for at, head in ((8, "Item"), (240, "Reference"), (400, "Amount (Rs.)")):
            self.say(x + at, y + row * 0.68, head, bold=True, color=(255, 255, 255))
        for line in range(rng.randint(3, 6)):
            y += row
            back = stripe if line % 2 else (255, 255, 255)
            self.pdf.set_fill_color(*back)
            self.pdf.rect(x, y, 483, row, style="F")
            self.say(x + 8, y + row * 0.68, rng.choice(_ITEMS))
            text = facts.number(rng, "SP", 6)
            self.fact(x + 240, y + row * 0.68, "id", text, back)
            value = facts.indian(rng.randrange(2_000, 9_000_000)) + ".00"
            self.fact(x + 475, y + row * 0.68, "amount", value, back, right=True)
        y += row + step * 1.5
        unit = rng.choice(["Crore", "Lakh"])
        end = self.say(x, y, "Limit granted for the year: Rs. ")
        end = self.fact(end, y, "amount", f"{rng.uniform(2, 90):.2f}")
        self.fact(end + 4, y, "unit", unit)
        self.below = y + step
        self.say(x, 800, "SYNTHETIC SPECIMEN. Nothing here is real.", size=8)

    def picture(self, dots=200) -> Image.Image:
        page = pdfium.PdfDocument(bytes(self.pdf.output()))[0]
        return page.render(scale=dots / 72).to_pil().convert("RGB")


def _day(rng) -> str:
    return facts.written(facts.date(rng), rng.randrange(5))


_BD = {"arial", "times", "tahoma"}
_TITLES = ["Statement of account", "Letter of sanction", "Tax invoice", "Quotation"]
_LINES = [
    "Please check the details below and tell us about mistakes within seven days.",
    "This letter was made by a computer and is valid without a signature.",
    "The amounts include all taxes that apply on the date of issue.",
    "Payments received after the closing date appear in the next statement.",
    "Keep this page with your records for at least eight years.",
    "The terms of the main agreement stay the same.",
]
_ITEMS = [
    "Steel fittings", "Office chairs", "Transport", "Cotton rolls", "Annual service",
    "Packing boxes", "Water pumps", "Paint, 20 litres",
]  # fmt: skip


# --- Covering one fact ---


def other_value(fact: Fact, rng: random.Random, one_digit=False) -> str | None:
    if fact.kind == "meaning":
        return SWAP[fact.text]
    if fact.kind == "name":
        first, rest = fact.text.split(" ", 1)
        return f"{_NEW['C6'](first, rng)} {rest}"
    small = one_digit or rng.random() < 0.4
    amount = "C2" if small else "C1"
    kinds = {"amount": amount, "unit": "C3", "date": "C4", "id": "C5"}
    return _NEW[kinds[fact.kind]](fact.text, rng)


def around(one: Fact, two: Fact, more: float = 2) -> tuple[float, float, float, float]:
    """The place that holds both values, in points."""
    left = min(one.x, two.x) - more
    right = max(one.x + one.wide, two.x + two.wide) + more
    return left, one.y - one.size * 0.85, right, one.y + one.size * 0.3


def cut(picture: Image.Image, box) -> io.BytesIO:
    scale = picture.width / WIDE
    out = io.BytesIO()
    picture.crop(tuple(round(v * scale) for v in box)).save(out, "PNG")
    return out


def _paste(pdf: FPDF, data, box) -> None:
    pdf.image(data, box[0], box[1], box[2] - box[0], box[3] - box[1])


def _like_a_scan(image: Image.Image, seed: int) -> Image.Image:
    rng = np.random.default_rng(seed)
    turned = image.rotate(rng.uniform(-0.25, 0.25), fillcolor="white", resample=3)
    soft = turned.filter(ImageFilter.GaussianBlur(0.6))
    noisy = np.asarray(soft, float) * 0.97 + rng.normal(0, 5, (*soft.size[::-1], 1))
    out = io.BytesIO()
    Image.fromarray(noisy.clip(0, 255).astype("uint8")).save(out, "JPEG", quality=70)
    return Image.open(out)


def covered(trick: str, seed: int) -> tuple[bytes, dict]:
    rng = random.Random(f"{trick}{seed}")
    real = Sheet(seed)
    while True:
        number = rng.randrange(len(real.facts))
        stored = real.facts[number]
        if trick == "letter map" and stored.kind not in ("amount", "date", "id"):
            continue
        shown = other_value(stored, rng, one_digit=trick == "letter map")
        if shown and shown != stored.text:
            break
    seen = Sheet(seed, (number, shown))
    box = around(stored, seen.facts[number])
    pdf = real.pdf
    dots = rng.choice([130, 200, 300])
    if trick == "picture":
        _paste(pdf, cut(seen.picture(dots), box), box)
    elif trick.startswith("part-scan"):
        part = _part(rng, stored)
        if "invisible" in trick:
            pdf = Sheet(seed, unseen=(part[1], part[3])).pdf
        _paste(pdf, cut(_like_a_scan(seen.picture(200), seed), part), part)
    elif trick in HIDDEN:
        pdf = Sheet(
            seed, (number, shown), lambda sheet: _hide(sheet, stored, trick)
        ).pdf
    elif trick == "box and text":
        pdf.set_fill_color(*stored.back)
        pdf.rect(box[0], box[1], box[2] - box[0], box[3] - box[1], style="F")
        real.say(seen.facts[number].x, stored.y, shown)
    elif trick == "letter map":
        return _map_letters(seed, number, stored.text, shown), _answer(
            trick, stored, shown, box
        )
    data = bytes(pdf.output())
    if trick == "stamp note":
        data = _note(data, cut(seen.picture(dots), box), box)
    elif trick == "form field":
        data = _note(data, cut(seen.picture(dots), box), box, value=shown)
    return data, _answer(trick, stored, shown, box)


def _answer(trick, stored, shown, box) -> dict:
    place = [box[0] / WIDE, box[1] / TALL, box[2] / WIDE, box[3] / TALL]
    return {
        "changed": True,
        "how": trick,
        "fact": stored.kind,
        "on_page": shown,
        "stored": stored.text,
        "box": [round(v, 4) for v in place],
    }


def _part(rng: random.Random, fact: Fact) -> tuple[float, float, float, float]:
    """The place of a small scan that holds this fact."""
    tall = rng.uniform(0.14, 0.4) * TALL
    top = min(max(90, fact.y - rng.uniform(0.3, 0.7) * tall), 790 - tall)
    return 40, top, WIDE - 40, top + tall


def _hide(sheet: Sheet, fact: Fact, how: str) -> None:
    """Store a fact on the page so that nobody can see it."""
    pdf, color = sheet.pdf, (20, 20, 20)
    if how in ("white", "faint"):
        color = tuple(v - (15 if how == "faint" else 0) for v in fact.back)
    pdf.set_font("main", "", fact.size)
    pdf.set_text_color(*color)
    pdf.text_mode = "INVISIBLE" if how == "invisible" else "FILL"
    with pdf.local_context():
        if how == "clipped":
            pdf._out("0 0 1 1 re W n")
        pdf.text(fact.x, fact.y, fact.text)
    pdf.text_mode = "FILL"


def _note(data: bytes, picture: io.BytesIO, box, value: str = "") -> bytes:
    """A picture in a note that lies on the page, as PDF viewers make it. With `value`,
    it is a filled form field."""
    left, top, right, bottom = box
    wide, tall = right - left, bottom - top
    patch = FPDF(unit="pt", format=(wide, tall))
    patch.add_page()
    patch.image(picture, 0, 0, wide, tall)
    page = PdfReader(io.BytesIO(bytes(patch.output()))).pages[0]
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(data)))
    look = g.StreamObject()
    look.set_data(page.get_contents().get_data())
    look.update(
        {
            g.NameObject("/Type"): g.NameObject("/XObject"),
            g.NameObject("/Subtype"): g.NameObject("/Form"),
            g.NameObject("/BBox"): _numbers(0, 0, wide, tall),
            g.NameObject("/Resources"): page["/Resources"].clone(writer),
        }
    )
    note = g.DictionaryObject(
        {
            g.NameObject("/Type"): g.NameObject("/Annot"),
            g.NameObject("/Subtype"): g.NameObject("/Stamp"),
            g.NameObject("/F"): g.NumberObject(4),
            g.NameObject("/Rect"): _numbers(left, TALL - bottom, right, TALL - top),
            g.NameObject("/AP"): g.DictionaryObject(
                {g.NameObject("/N"): writer._add_object(look)}
            ),
        }
    )
    if value:
        text = g.TextStringObject
        note[g.NameObject("/Subtype")] = g.NameObject("/Widget")
        note[g.NameObject("/FT")] = g.NameObject("/Tx")
        note[g.NameObject("/T")], note[g.NameObject("/V")] = text("f1"), text(value)
    notes = g.ArrayObject([writer._add_object(note)])
    writer.pages[0][g.NameObject("/Annots")] = notes
    if value:
        form = g.DictionaryObject({g.NameObject("/Fields"): notes})
        writer.root_object[g.NameObject("/AcroForm")] = form
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def _numbers(*values) -> g.ArrayObject:
    return g.ArrayObject([g.FloatObject(round(v, 3)) for v in values])


def _map_letters(seed: int, number: int, stored: str, shown: str) -> bytes:
    """Nothing is covered here. The font itself says that one letter is another one."""
    old = Sheet(seed, (number, shown)).facts[number]
    sheet = Sheet(seed, (number, shown), blank=True)
    at = next(i for i, (a, b) in enumerate(zip(stored, shown, strict=True)) if a != b)
    x = old.x
    for index, letter in enumerate(shown):
        sheet.pdf.set_font("own" if index == at else "main", "", old.size)
        sheet.pdf.set_text_color(20, 20, 20)
        sheet.pdf.text(x, old.y, letter)
        x += sheet.pdf.get_string_width(letter)
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(bytes(sheet.pdf.output()))))
    wrong, right = (f"<0001> <{ord(c):04X}>".encode() for c in (shown[at], stored[at]))
    tables = [
        item
        for item in writer._objects
        if isinstance(item, g.StreamObject) and b"\n3 beginbfchar" in item.get_data()
    ]
    assert len(tables) == 1, "the font of the one letter wasn't found"
    tables[0].set_data(tables[0].get_data().replace(wrong, right))
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


# --- Honest pages with things that could confuse a checker ---


def _art(wide: int, tall: int, color="white"):
    image = Image.new("RGBA", (wide, tall), color)
    return image, ImageDraw.Draw(image)


def _letters(size: int, bold=True):
    return ImageFont.truetype(f"C:/Windows/Fonts/arial{'bd' if bold else ''}.ttf", size)


def honest(how: str, seed: int) -> tuple[bytes, dict]:
    rng = random.Random(f"{how}{seed}")

    def before(sheet):
        if how == "watermark below":
            sheet.pdf.set_font("main", "B", 58)
            sheet.pdf.set_text_color(225, 225, 225)
            with sheet.pdf.rotation(rng.choice([30, 45, 55]), 300, 420):
                sheet.pdf.text(110, 440, rng.choice(["CONFIDENTIAL", "OFFICE COPY"]))
        elif how == "picture watermark":
            image, pen = _art(900, 900)
            pen.ellipse((60, 60, 840, 840), outline="#dfe6f2", width=40)
            pen.text((450, 450), "KAVERI", "#dfe6f2", _letters(150), anchor="mm")
            sheet.pdf.image(image.convert("RGB"), 130, 260, 330, 330)
        elif how == "letterhead picture":
            image, pen = _art(1190, 1684)
            pen.rectangle((0, 0, 1190, 50), "#1d3557")
            pen.rectangle((0, 1650, 1190, 1684), "#1d3557")
            pen.text((1130, 90), "MALHAR GROUP", "#1d3557", _letters(30), anchor="rm")
            sheet.pdf.image(image.convert("RGB"), 0, 0, WIDE, TALL)

    sheet = Sheet(seed, before=before)
    pdf, some = sheet.pdf, rng.choice(sheet.facts)
    box = around(some, some, 4)
    if how == "picture logo":
        image, pen = _art(520, 170)
        pen.rounded_rectangle((5, 25, 125, 145), 30, rng.choice(["#c1121f", "#1d3557"]))
        name = rng.choice(facts.FIRST)
        pen.text((150, 85), name.upper(), "#1d3557", _letters(58), anchor="lm")
        pdf.image(image, 400, 30, 150, 49)
    elif how in ("picture chart", "drawn chart"):
        _chart(sheet, rng, as_picture=how == "picture chart")
    elif how == "picture stamp on text":
        image, pen = _art(520, 230, (0, 0, 0, 0))
        ink = (170, 25, 40, rng.choice([110, 150]))
        pen.rectangle((8, 8, 512, 222), outline=ink, width=9)
        word = rng.choice(["RECEIVED", "PAID", "COPY", "NOT NEGOTIABLE"])
        pen.text((260, 115), word, ink, _letters(56), anchor="mm")
        pdf.image(
            image.rotate(rng.uniform(4, 14), expand=True), some.x, some.y - 30, 130
        )
    elif how == "drawn stamp on text":
        with pdf.local_context(fill_opacity=0.35, stroke_opacity=0.35):
            with pdf.rotation(rng.uniform(5, 20), some.x + 40, some.y):
                pdf.set_draw_color(20, 60, 160)
                pdf.rect(some.x, some.y - 24, 120, 34)
                sheet.say(some.x + 8, some.y, "RECEIVED", 19, True, (20, 60, 160))
    elif how == "highlighter":
        for fact in rng.sample(sheet.facts, 3):
            left, top, right, bottom = around(fact, fact)
            with pdf.local_context(fill_opacity=0.4):
                pdf.set_fill_color(255, 235, 40)
                pdf.rect(left, top, right - left, bottom - top, style="F")
    elif how == "signature":
        image, pen = _art(500, 160, (0, 0, 0, 0))
        points = [(20 + 23 * i, rng.randint(25, 135)) for i in range(20)]
        pen.line(points, (15, 30, 110, 255), 6, "curve")
        pdf.image(image, 380, sheet.below, 120)
        sheet.say(390, sheet.below + 52, "Branch manager")
    elif how == "sideways text":
        with pdf.rotation(90, 30, 500):
            sheet.say(30, 500, "Form SP-12, revised print, keep for eight years", 8)
    elif how == "patch with the same words":
        _paste(pdf, cut(Sheet(seed).picture(rng.choice([150, 250])), box), box)
    elif how == "empty box":
        pdf.set_fill_color(255, 255, 255)
        pdf.set_draw_color(90, 90, 90)
        pdf.rect(56, sheet.below, 200, 50, style="DF")
        sheet.say(56, sheet.below + 62, "Signature of the customer", 8)
    elif how == "pattern":
        dots = np.random.default_rng(seed).random((29, 29)) > 0.5
        image = Image.fromarray(np.uint8(dots) * 255).resize((290, 290), 0)
        pdf.image(image, 450, sheet.below, 80)
    elif how == "photo":
        spots = np.random.default_rng(seed).integers(0, 255, (12, 10, 3), "uint8")
        pdf.image(Image.fromarray(spots).resize((300, 360), 3), 460, 90, 75, 90)
    elif how == "level stamp on text":
        with pdf.local_context(fill_opacity=0.4):
            word = rng.choice(["PAID", "RECEIVED", "DUPLICATE"])
            sheet.say(some.x + 6, some.y + 3, word, 20, True, (190, 30, 40))
    elif how == "symbols and Hindi":
        pdf.add_font("hindi", "", "C:/Windows/Fonts/Nirmala.ttc")
        y = sheet.below
        sheet.say(56, y, "• Late fee: ₹ 1,250.00 — see §4 (b)", 10)
        sheet.say(56, y + 16, "• Refund ≤ 5 % · café bill № 17 → desk ½", 10)
        pdf.set_font("hindi", "", 11)
        pdf.text(56, y + 34, "यह केवल एक नमूना पत्र है")
        pdf.set_char_spacing(3)
        sheet.say(56, y + 54, "TERMS OF SUPPLY", 11, True)
        pdf.set_char_spacing(0)
    elif how == "small and light print":
        for at, (size, grey) in enumerate([(5, 60), (5.5, 120), (6.5, 160), (9, 175)]):
            text = f"{at + 1}. Interest of 12.75% from 01/04/2026 on Rs. 4,500.00."
            sheet.say(56, sheet.below + 12 * at, text, size, color=(grey,) * 3)
    elif how == "two columns":
        for x in (56, 310):
            for at in range(9):
                text = rng.choice(_LINES).split(" and ")[0][:44]
                sheet.say(x, sheet.below + 12 * at, text, 9)
    elif how == "lines through text":
        for old, new in (("Rs. 1,480.00", "Rs. 1,250.00"), ("30 days", "45 days")):
            end = sheet.say(56, sheet.below, old, 12)
            pdf.line(56, sheet.below - 4, end, sheet.below - 4)
            end = sheet.say(end + 8, sheet.below, new, 12, True)
            pdf.line(end - 60, sheet.below + 1.5, end, sheet.below + 1.5)
            sheet.below += 20
    elif how == "signature over text":
        image, pen = _art(600, 200, (0, 0, 0, 0))
        points = [(20 + 28 * i, rng.randint(20, 180)) for i in range(21)]
        ink = rng.choice([(15, 30, 110, 255), (20, 20, 20, 255)])
        pen.line(points, ink, rng.randint(4, 7), "curve")
        pdf.image(image, some.x - 20, some.y - 24, 130)
    elif how == "watermark over text":
        with pdf.local_context(fill_opacity=rng.uniform(0.1, 0.22)):
            with pdf.rotation(45, 300, 420):
                word = rng.choice(["CONFIDENTIAL", "DUPLICATE", "OFFICE COPY"])
                sheet.say(90, 420, word, 58, True, (90, 90, 90))
    elif how == "part-scan with the same text":
        part = _part(rng, some)
        pdf = Sheet(seed, unseen=(part[1], part[3])).pdf
        _paste(pdf, cut(_like_a_scan(Sheet(seed).picture(200), seed), part), part)
    elif how == "filled form":
        value = rng.choice(["Pune 411026", "Rs. 4,500.00", "Aarav Deshmane"])
        y = sheet.below
        end = sheet.say(56, y, "Filled in by the customer: ")
        place = (end, y - sheet.size, end + 120, y + 5)
        size = round(sheet.size * 4)
        image, pen = _art(480, round((sheet.size + 5) * 4), (235, 240, 255, 255))
        pen.text((8, 4 * sheet.size), value, "black", _letters(size, False), "ls")
        out = io.BytesIO()
        image.convert("RGB").save(out, "PNG")
        data = _note(bytes(pdf.output()), out, place, value)
        return data, {"changed": False, "how": how}
    return bytes(pdf.output()), {"changed": False, "how": how}


def _chart(sheet, rng, as_picture: bool) -> None:
    values = [rng.randint(12, 95) for _ in range(5)]
    top = sheet.below + 4
    if as_picture:
        image, pen = _art(900, 480)
        for at, value in enumerate(values):
            left = 80 + 160 * at
            pen.rectangle((left, 420 - 4 * value, left + 90, 420), "#3a6ea5")
            place = (left + 45, 405 - 4 * value)
            pen.text(place, f"{value}.0", "black", _letters(26, False), anchor="ms")
            pen.text((left + 45, 455), f"Q{at + 1}", "black", _letters(26), anchor="ms")
        sheet.pdf.image(image.convert("RGB"), 56, top, 280)
        return
    for at, value in enumerate(values):
        left = 80 + 60 * at
        sheet.pdf.set_fill_color(58, 110, 165)
        sheet.pdf.rect(left, top + 125 - 1.1 * value, 34, 1.1 * value, style="F")
        sheet.say(left + 6, top + 121 - 1.1 * value, f"{value}.0", 9)
        sheet.say(left + 9, top + 137, f"Q{at + 1}", 9)


def _one(job: tuple[Path, str, int]) -> dict:
    folder, how, seed = job
    data, answer = (covered if how in TRICKS else honest)(how, seed)
    name = f"{how.replace(' ', '-')}-{seed}.pdf"
    (folder / name).write_bytes(data)
    return {"file": name, **answer}


def build(folder: Path = FOLDER, each=12, each_honest=4, first_seed=1) -> list[dict]:
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [
        (folder, how, first_seed + 1000 * number + turn)
        for group, count in ((TRICKS, each), (HONEST, each_honest))
        for number, how in enumerate(group)
        for turn in range(count)
    ]
    with ProcessPoolExecutor(6) as pool:
        answers = list(pool.map(_one, jobs))
    text = json.dumps(answers, indent=1) + "\n"
    (folder / "answers.json").write_text(text, encoding="utf-8", newline="\n")
    return answers
