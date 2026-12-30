"""Twelve synthetic office documents, drawn in points from the top left corner.

A layout draws text through Doc. Every fact that could be changed is drawn with a
key, so Doc remembers where it is, how it looks and what colour lies behind it.
"""
import datetime as dt
import random
import re

from fpdf import FPDF
from fpdf.enums import TextMode

WIN = "C:/Windows/Fonts/"
FONTS = {  # family: regular, bold, italic, has a rupee sign
    "arial": ("arial.ttf", "arialbd.ttf", "ariali.ttf", True),
    "calibri": ("calibri.ttf", "calibrib.ttf", "calibrii.ttf", True),
    "verdana": ("verdana.ttf", "verdanab.ttf", "verdanai.ttf", True),
    "georgia": ("georgia.ttf", "georgiab.ttf", "georgiai.ttf", True),
    "timesttf": ("times.ttf", "timesbd.ttf", "timesi.ttf", True),
    "tahoma": ("tahoma.ttf", "tahomabd.ttf", "tahoma.ttf", True),
    "trebuc": ("trebuc.ttf", "trebucbd.ttf", "trebucit.ttf", True),
    "segoeui": ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", True),
    "consola": ("consola.ttf", "consolab.ttf", "consolai.ttf", True),
    "constan": ("constan.ttf", "constanb.ttf", "constani.ttf", False),
    "corbel": ("corbel.ttf", "corbelb.ttf", "corbeli.ttf", True),
    "candara": ("candara.ttf", "candarab.ttf", "candarai.ttf", True),
    "pala": ("pala.ttf", "palab.ttf", "palai.ttf", False),
}
CORE = {  # built-in PDF fonts, with the Windows file that looks the same
    "helvetica": "arial", "times": "timesttf", "courier": None,
}
COUR = ("cour.ttf", "courbd.ttf", "couri.ttf", True)

WHITE = (255, 255, 255)
INK = (25, 25, 30)
ACCENTS = [(23, 62, 112), (128, 28, 42), (16, 92, 78), (70, 48, 120), (178, 84, 16),
           (40, 44, 52), (0, 104, 139), (96, 72, 40), (150, 30, 90), (38, 90, 38)]
TINTS = [(233, 240, 249), (250, 238, 232), (230, 244, 239), (240, 236, 249), (253, 243, 226),
         (238, 239, 242), (226, 243, 248), (246, 241, 229), (250, 233, 243), (233, 245, 229)]

HEAD = ("Veltrasa Norimba Kestavi Ulmora Brintek Zenquay Ombrel Tarvika Pellucor Dravanta "
        "Yarrowin Quillmar Sorvane Fennitra Halvesta Ixomer Jorvika Lumbrano Mistelva Ravonti "
        "Cindralo Eskavar Gorvinta Wexalon").split()
LINE = ["Polymers", "Textiles", "Agro Foods", "Precision Tools", "Logistics", "Ceramics",
        "Packaging", "Pharma", "Software", "Steel Works", "Electricals", "Infra Projects"]
BANKS = ["Co-operative Bank", "Finance Ltd", "Capital Services", "Housing Finance Ltd"]
FIRST = ("Aarohi Bhavin Charvi Devansh Eshani Farhan Gitika Harshil Ishaan Jhanvi Kunal Lavanya "
         "Mihir Naisha Ojas Pranav Rukmini Samarth Tanvi Urmil Vihaan Yamini Zubin Nikhil").split()
LAST = ("Acharekar Bhandarkar Chitalia Desarkar Gokhalkar Hegdekar Jambhekar Kotwalkar Lakhanpur "
        "Mandrekar Nagarseth Paranjkar Rautmare Sanghvika Talwalkar Upadhyekar Vasavadar Wadekarni").split()
PLACES = ["Nashik", "Vadodara", "Indore", "Pune", "Surat", "Kolhapur", "Mysuru", "Jaipur",
          "Coimbatore", "Nagpur", "Rajkot", "Kochi"]
MARKS = ["SYNTHETIC SPECIMEN", "SYNTHETIC SPECIMEN - NOT A REAL DOCUMENT",
         "SYNTHETIC SPECIMEN: invented names and numbers", "SYNTHETIC SPECIMEN FOR SOFTWARE TESTING"]


def inr(n, dec=2):
    """Indian digit grouping: 1234567.5 -> 12,34,567.50"""
    s = f"{abs(n):.{dec}f}"
    whole, _, frac = s.partition(".")
    if len(whole) > 3:
        whole = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", whole[:-3]) + "," + whole[-3:]
    return ("-" if n < 0 else "") + whole + ("." + frac if frac else "")


class K(str):
    """The key of a fact, used in table cells and paragraphs."""


class Fact:
    def __init__(self, value, alts):
        self.value, self.alts = value, alts  # alts: kind -> function(rng) -> other value


class Spot:
    """Where a fact was drawn. x and base are the left end of its baseline."""

    def __init__(self, **kw):
        self.__dict__.update(kw)


class Theme:
    def __init__(self, r, families):
        self.family = r.choice(families)
        i = r.randrange(len(ACCENTS))
        self.accent, self.tint = ACCENTS[i], TINTS[i]
        self.scale = r.choice([0.95, 1.0, 1.0, 1.05])
        files = font_files(self.family)
        self.rs = r.choice(["Rs. ", "\u20b9 "]) if files[3] and self.family not in CORE else "Rs. "


def font_files(family):
    if family == "courier":
        return COUR
    return FONTS[CORE.get(family) or family]


class Doc:
    def __init__(self, seed, layout, over=None, omit=None, plan=(), ghost=(), keep=0, split=False):
        """over: values to show instead. omit: key not drawn at all. ghost: blocks drawn
        as invisible text. split: a line with a fact is drawn in two pieces. keep: first letters of the omitted fact that are drawn. plan: (page, 'under' or 'over', function(doc))."""
        self.r = random.Random(seed)
        self.over, self.omit, self.plan, self.ghost = over or {}, omit, plan, ghost
        self.facts, self.spots, self.blocks = {}, {}, {}
        self.keep, self.split = keep, split
        self.now = None
        self.n = 0
        self.y = 0
        layout(self)
        self._end()

    # ---- set up
    def start(self, w, h, families):
        self.W, self.H = w, h
        self.t = Theme(self.r, families)
        self.pdf = FPDF(unit="pt", format=(min(w, h), max(w, h)),
                        orientation="L" if w > h else "P")
        self.pdf.set_auto_page_break(False)
        self.pdf.set_margin(0)
        self.pdf.set_creation_date(dt.datetime(2026, 4, 1, tzinfo=dt.timezone.utc))
        self.use(self.t.family)
        self.page()

    def use(self, family):
        if family not in CORE:
            for style, f in zip(("", "B", "I"), FONTS[family]):
                if family + style.lower() not in {k.lower() for k in self.pdf.fonts}:
                    self.pdf.add_font(family, style, WIN + f)

    def _run(self, when):
        for page, w, fn in self.plan:
            if page == self.n and w == when:
                fn(self)

    def _end(self):
        if self.n:
            self._run("over")

    def page(self):
        self._end()
        self.pdf.add_page()
        self.n += 1
        self._run("under")

    # ---- facts
    def fact(self, key, value, **alts):
        self.facts[key] = Fact(value, alts)
        return K(key)

    def val(self, key):
        return self.over.get(key, self.facts[key].value)

    def num(self, key, n, fmt, units=None):
        """A number. fmt turns it into text. units: (this unit, other unit)"""
        s = fmt(n)

        def big(r):
            if n == int(n) and n < 500 and not s.startswith(self.t.rs):  # days, months, counts
                return fmt(max(1, round(n * r.choice([.25, .5, .75, 1.5, 2, 3]))))
            return fmt(n * r.choice([0.05, 0.12, 0.31, 0.47, 0.62, 1.6, 2.3, 3.7, 5.2, 8.4])
                       * r.uniform(0.93, 1.07))

        def small(r):
            at = [i for i, c in enumerate(s) if c.isdigit()]
            i = r.choice(at[1:] if len(at) > 1 else at)
            return s[:i] + r.choice([c for c in "0123456789" if c != s[i]]) + s[i + 1:]

        alts = {"amount": big, "small amount": small}
        if units:
            alts["unit"] = lambda r: s.replace(units[0], units[1])
        return self.fact(key, s, **alts)

    def rupees(self, key, n, dec=2, sign=True):
        rs = self.t.rs if sign else ""
        return self.num(key, n, lambda v: rs + inr(v, dec))

    def big(self, key, n, unit=None):
        """An amount in crore or lakh."""
        u = unit or self.r.choice(["Cr", "Lakh"])
        o = {"Cr": "Lakh", "Lakh": "Cr", "crore": "lakh", "lakh": "crore"}[u]
        return self.num(key, n, lambda v: f"{self.t.rs}{inr(v)} {u}", (" " + u, " " + o))

    def date(self, key, day, fmt="%d %b %Y"):
        def other(r):
            what = r.choice(["day", "month", "year"])
            if what == "day":
                return (day.replace(day=(day.day + r.choice([3, 6, 9, 14]) - 1) % 28 + 1)).strftime(fmt)
            if what == "month":
                return day.replace(day=min(day.day, 28),
                                   month=(day.month + r.choice([1, 2, 5]) - 1) % 12 + 1).strftime(fmt)
            return day.replace(day=min(day.day, 28), year=day.year + r.choice([-2, -1, 1, 2])).strftime(fmt)
        return self.fact(key, day.strftime(fmt), date=other)

    def id(self, key, s):
        def other(r):
            at = [i for i, c in enumerate(s) if c.isdigit()][-6:]
            t = list(s)
            for i in r.sample(at, r.choice([1, 2])):
                t[i] = r.choice([c for c in "23456789" if c != t[i]])
            return "".join(t)
        return self.fact(key, s, id=other)

    def name(self, key, s=None):
        s = s or self.person()
        near = [f"{a} {b}" for a in FIRST for b in LAST
                if abs(len(a) + len(b) + 1 - len(s)) <= 1 and a not in s and b not in s]
        return self.fact(key, s, name=lambda r: r.choice(near))

    def word(self, key, pairs):
        """pairs of phrases that mean different things; either one can be the stored one"""
        a, b = self.r.choice(pairs)
        if self.r.random() < 0.5:
            a, b = b, a
        return self.fact(key, a, meaning=lambda r: b)

    # ---- invented data
    def person(self):
        return f"{self.r.choice(FIRST)} {self.r.choice(LAST)}"

    def company(self):
        return f"{self.r.choice(HEAD)} {self.r.choice(LINE)} Pvt Ltd"

    def bank(self):
        return f"{self.r.choice(HEAD)} {self.r.choice(BANKS)}"

    def gst(self):  # state code 00 does not exist
        r = self.r
        return "00" + "".join(r.choice("ABCEFGHKLMPRSTX") for _ in range(5)) + \
            f"{r.randrange(1000, 9999)}{r.choice('KLMNP')}{r.randrange(1, 9)}Z{r.randrange(2, 9)}"

    def day(self, y0=2024, y1=2026):
        return dt.date(self.r.randint(y0, y1), self.r.randint(1, 12), self.r.randint(1, 28))

    # ---- drawing
    def font(self, size, style="", family=None):
        self.pdf.set_font(family or self.t.family, style, size)

    def width(self, text, size, style="", family=None):
        self.font(size, style, family)
        return self.pdf.get_string_width(text)

    def raw(self, x, base, text, size, style="", color=INK, family=None):
        self.font(size, style, family)
        self.pdf.set_text_color(*color)
        if self.now in self.ghost:
            with self.pdf.local_context(text_mode=TextMode.INVISIBLE):
                self.pdf.text(x, base, text)
        else:
            self.pdf.text(x, base, text)

    def T(self, x, base, text, size=9, style="", color=INK, align="L", bg=WHITE, cw=None):
        """Draw a line of text, or a fact if text is a K. cw is the room it may use."""
        key = str(text) if isinstance(text, K) else None
        s = self.val(key) if key else text
        w = self.width(s, size, style)
        if cw and w > cw:
            size *= cw / w * 0.995
            w = self.width(s, size, style)
        x0 = x - (w if align == "R" else w / 2 if align == "C" else 0)
        if key:
            self.mark(key, x0, base, s, w, size, style, color, bg, align, x, cw or w + 1.5)
            if key == self.omit:
                self.raw(x0, base, s[:self.keep], size, style, color) if self.keep else None
                return x0 + w
        self.raw(x0, base, s, size, style, color)
        return x0 + w

    def mark(self, key, x0, base, s, w, size, style, color, bg, align, x, cw):
        self.spots[key] = Spot(page=self.n, x=x0, base=base, text=s, w=w, size=size, style=style,
                               color=color, bg=bg, align=align, anchor=x, cw=cw, block=self.now)

    def rect(self, x, y, w, h, fill=None, line=None, lw=0.6):
        if fill:
            self.pdf.set_fill_color(*fill)
        if line:
            self.pdf.set_draw_color(*line)
            self.pdf.set_line_width(lw)
        self.pdf.rect(x, y, w, h, style=("F" if fill else "") + ("D" if line else ""))

    def line(self, x0, y0, x1, y1, color=(120, 120, 125), lw=0.6):
        self.pdf.set_draw_color(*color)
        self.pdf.set_line_width(lw)
        self.pdf.line(x0, y0, x1, y1)

    def para(self, x, y, w, parts, size=10, lead=1.45, bg=WHITE, color=INK):
        """Wrapped text. A fact is never split over two lines. y is the first baseline."""
        words = []  # (text, key)
        for p in parts if isinstance(parts, (list, tuple)) else [parts]:
            if isinstance(p, K):
                words.append((self.val(p), str(p)))
            else:
                words += [(t, None) for t in p.split()]
        lines, cur = [], []
        for word in words:
            glue = word[0] in (".", ",", ";", ")")
            text = "".join(a for a, _ in cur) + ("" if glue or not cur else " ") + word[0]
            if cur and not glue and self.width(text, size) > w:
                lines.append(cur)
                cur = [word]
            else:
                cur = cur + [("" if glue or not cur else " ", None), word]
        lines.append(cur)
        for ln in lines:
            text, runs = "", []
            for t, key in ln:
                if key:
                    runs.append((key, len(text), t))
                text += t
            for key, i, t in runs:
                x0 = x + self.width(text[:i], size)
                kw = self.width(t, size)
                self.mark(key, x0, y, t, kw, size, "", color, bg, "L", x0, kw + size * 0.12)
            gone = [q for q in runs if q[0] in (self.omit, self.split)]
            if gone:
                key, i, t = gone[0]
                self.raw(x, y, text[:i + (len(t) if key == self.split else self.keep)], size, "", color)
                self.raw(x + self.width(text[:i + len(t)], size), y, text[i + len(t):], size, "", color)
            else:
                self.raw(x, y, text, size, "", color)
            y += size * lead
        return y

    def table(self, x, y, cols, rows, rowh=17, size=8.5, head="dark", zebra=True, grid=True,
              last=False, tint=None):
        """cols: (title, width, align). Returns the y below the table."""
        tint = tint or self.t.tint
        total = sum(c[1] for c in cols)
        hbg = self.t.accent if head == "dark" else tint
        hfg = WHITE if head == "dark" else self.t.accent
        self.rect(x, y, total, rowh, fill=hbg)
        for i, row in enumerate([[c[0] for c in cols]] + rows):
            bg = hbg if i == 0 else tint if zebra and i % 2 == 0 else WHITE
            bold = "B" if i == 0 or (last and i == len(rows)) else ""
            if i and bg != WHITE:
                self.rect(x, y, total, rowh, fill=bg)
            cx = x
            for (_, cw, al), cell in zip(cols, row):
                ax = {"L": cx + 5, "R": cx + cw - 5, "C": cx + cw / 2}[al]
                if cell:
                    self.T(ax, y + rowh * 0.66, cell, size, bold, hfg if i == 0 else INK, al, bg, cw - 10)
                cx += cw
            if grid:
                self.rect(x, y, total, rowh, line=(170, 172, 178), lw=0.4)
            y += rowh
        return y

    def pairs(self, x, y, w, items, size=9, step=15, split=0.42, bg=WHITE):
        """Label and value lines."""
        for label, v in items:
            self.T(x, y, label, size, "", (90, 92, 100), "L", bg, w * split - 6)
            self.T(x + w * split, y, v, size, "B" if isinstance(v, K) and self.r_bold else "", INK,
                   "L", bg, w * (1 - split))
            y += step
        return y

    r_bold = False

    def block(self, name, x0, y0, x1):
        self.now = name
        self._b = (x0, y0, x1)

    def endblock(self, y1):
        x0, y0, x1 = self._b
        self.blocks[self.now] = (self.n, x0, y0, x1, y1)
        self.now = None

    def marker(self, x, y, align="C", size=8, color=(150, 40, 40), style="B"):
        self.T(x, y, self.mk, size, style, color, align, cw=self.W * 0.6)


# ------------------------------------------------------------------ the layouts

STATUS = [("APPROVED", "REJECTED"), ("PAID", "UNPAID"), ("NOT COVERED", "COVERED"), ("ACTIVE", "LAPSED"),
          ("NOT VERIFIED", "VERIFIED"), ("PASSED", "FAILED"), ("PENDING", "CLEARED")]


def begin(d, w, h, fams):
    d.mk = d.r.choice(MARKS)
    d.start(w, h, fams)
    d.r_bold = d.r.random() < 0.5


def tax_invoice(d):
    r = d.r
    begin(d, 595, 842, ["arial", "calibri", "helvetica", "segoeui", "tahoma"])
    t, co = d.t, d.company()
    d.rect(0, 0, 595, 10, fill=t.accent)
    d.T(40, 48, co, 17, "B", t.accent)
    d.T(40, 62, f"Plot {r.randint(3, 90)}, Industrial Estate, {r.choice(PLACES)}", 8.5, "", (90, 90, 95))
    d.T(555, 48, "TAX INVOICE", 15, "B", align="R")
    d.marker(555, 63, "R", 7.5)
    d.line(40, 74, 555, 74, t.accent, 1.2)
    d.block("meta", 34, 80, 561)
    d.pairs(40, 98, 250, [("Invoice no.", d.id("no", f"INV/{r.randint(24, 26)}/{r.randint(10000, 99999)}")),
                          ("Invoice date", d.date("date", d.day(), "%d-%m-%Y")),
                          ("GSTIN (invented)", d.id("gst", d.gst())),
                          ("Order reference", f"PO-{r.randint(100, 999)}")])
    d.pairs(320, 98, 235, [("Billed to", d.company()), ("Contact", d.name("contact")),
                           ("Due date", d.date("due", d.day(), "%d-%m-%Y")),
                           ("Payment status", d.word("status", [("Paid in full", "Not yet paid"),
                                                                ("Paid", "Overdue"),
                                                                ("Cleared", "On hold")]))])
    d.endblock(156)
    goods = r.sample(["Injection moulded caps", "Cotton drill fabric", "Hex bolts M12", "Glazed floor tiles",
                      "Corrugated boxes", "LED panel lights", "Copper cable 4 sq mm", "Machined brackets",
                      "Food grade liners", "Bearing housings"], r.randint(4, 7))
    d.block("items", 34, 164, 561)
    rows, total = [], 0
    for i, g in enumerate(goods):
        q, p = r.randint(12, 480), r.randint(35, 2400) + r.choice([0, 0.5, 0.25])
        total += q * p
        rows.append([str(i + 1), g, str(r.randint(3000, 9000)), d.num(f"q{i}", q, lambda v: f"{max(2, v):.0f}"),
                     inr(p), d.rupees(f"line{i}", q * p, sign=False)])
    y = d.table(40, 170, [("#", 25, "C"), ("Description", 190, "L"), ("HSN", 55, "C"), ("Qty", 55, "R"),
                          ("Rate", 80, "R"), ("Amount", 110, "R")], rows, r.choice([17, 19]),
                8.5 * t.scale, r.choice(["dark", "light"]), r.random() < 0.7)
    d.endblock(y + 6)
    y += 14
    d.block("totals", 330, y, 561)
    half = total * 0.09
    for lab, v in [("Taxable value", inr(total)), ("CGST 9%", inr(half)), ("SGST 9%", inr(half))]:
        d.T(345, y + 13, lab, 9)
        d.T(550, y + 13, v, 9, align="R")
        y += 16
    d.rect(336, y + 3, 219, 22, fill=t.tint)
    d.T(345, y + 18, "Total payable", 10, "B", bg=t.tint)
    d.T(550, y + 18, d.rupees("total", total * 1.18), 11, "B", align="R", bg=t.tint, cw=120)
    d.endblock(y + 30)
    y += 52
    d.block("terms", 34, y - 14, 561)
    y = d.para(40, y, 510, ["Payment is due within", d.num("days", r.choice([15, 30, 45, 60]),
               lambda v: f"{max(3, v):.0f}"), "days. Interest at", d.num("rate", r.randint(9, 24),
               lambda v: f"{min(48, max(1, v)):.0f}%"), "a year is charged on late payment. Goods once sold are",
               d.word("ret", [("returnable", "non-returnable")]), "after delivery."], 9)
    d.endblock(y)
    d.T(555, y + 58, "Authorised signatory", 8.5, align="R")
    d.y = y + 66


def statement(d):
    r = d.r
    begin(d, 595, 842, ["helvetica", "courier", "arial", "consola", "verdana"])
    t, b = d.t, d.bank()
    d.rect(0, 0, 595, 62, fill=t.accent)
    d.T(36, 30, b, 16, "B", WHITE, bg=t.accent, cw=330)
    d.T(36, 47, "Statement of account", 9.5, "", (225, 228, 235), bg=t.accent)
    d.T(559, 30, d.mk, 7.5, "B", WHITE, "R", t.accent, 180)
    d.block("holder", 30, 70, 565)
    d.pairs(36, 90, 270, [("Account holder", d.name("holder")),
                          ("Account no.", d.id("acc", f"XXXX XXXX {r.randint(1000, 9999)}")),
                          ("Branch", r.choice(PLACES))], 8.5)
    d.pairs(330, 90, 230, [("From", d.date("from", d.day(2025, 2025))), ("To", d.date("to", d.day(2026, 2026))),
                           ("KYC", d.word("kyc", [("Complete", "Incomplete"), ("VERIFIED", "NOT VERIFIED")]))], 8.5)
    d.endblock(130)
    bal = r.randint(20000, 900000) + r.choice([0, 0.4, 0.75])
    rows = []
    day = d.day(2026, 2026).replace(day=1)
    n = r.randint(12, 20)
    for i in range(n):
        day += dt.timedelta(days=r.randint(1, 4))
        amt = r.randint(300, 95000) + r.choice([0, 0, 0.5])
        out = r.random() < 0.6 and amt < bal
        bal += -amt if out else amt
        what = r.choice(["Transfer to", "Card purchase", "Cheque", "Cash deposit", "Salary credit",
                         "Bill payment", "Interest", "Standing order"])
        a = d.rupees(f"a{i}", amt, sign=False)
        rows.append([day.strftime("%d/%m/%y"), f"{what} {r.randint(1000, 9999)}", a if out else "",
                     "" if out else a, d.rupees(f"b{i}", bal, sign=False)])
    cols = [("Date", 62, "L"), ("Particulars", 186, "L"), ("Withdrawn", 85, "R"), ("Deposited", 85, "R"),
            ("Balance", 105, "R")]
    head, zebra, cut = r.choice(["dark", "light"]), r.random() < 0.8, n // 2
    d.block("first", 30, 134, 565)
    y = d.table(36, 140, cols, rows[:cut], 16, 8 * t.scale, head, zebra, r.random() < 0.5)
    d.endblock(y + 4)
    d.block("second", 30, y + 8, 565)
    y = d.table(36, y + 14, cols, rows[cut:], 16, 8 * t.scale, head, zebra, r.random() < 0.5)
    d.endblock(y + 4)
    d.block("close", 30, y + 10, 565)
    d.rect(36, y + 14, 523, 26, fill=t.tint)
    d.T(46, y + 31, "Closing balance", 10, "B", bg=t.tint)
    d.T(549, y + 31, d.rupees("close", bal), 11, "B", align="R", bg=t.tint, cw=200)
    y = d.para(36, y + 60, 520, ["Average monthly balance for the year:", d.big("avg", r.uniform(2, 40), "Lakh"),
                                 ". Please report any error before", d.date("rep", d.day(2026, 2026)), "."], 8.5)
    d.endblock(y)
    d.y = y + 10


def sanction(d):
    r = d.r
    begin(d, 612, 792, ["georgia", "times", "constan", "timesttf", "pala"])
    t, b = d.t, d.bank()
    d.T(306, 50, b.upper(), 16, "B", t.accent, "C")
    d.T(306, 64, f"Retail Loans Division, {r.choice(PLACES)}", 9, "I", (90, 90, 95), "C")
    d.line(60, 74, 552, 74, t.accent, 1.5)
    d.line(60, 77, 552, 77, t.accent, 0.5)
    d.marker(306, 90)
    d.block("ref", 52, 98, 560)
    d.T(60, 116, "Ref:", 10)
    d.T(84, 116, d.id("ref", f"LN/{r.randint(2024, 2026)}/{r.randint(100000, 999999)}"), 10, cw=170)
    d.T(552, 116, d.date("date", d.day(), "%d %B %Y"), 10, align="R", cw=150)
    d.T(60, 140, "To:", 10)
    d.T(84, 140, d.name("who"), 10, "B", cw=250)
    d.endblock(150)
    s = 10.5 * t.scale
    lt = r.choice(["home", "vehicle", "student", "business"])
    d.block("body", 52, 154, 560)
    y = d.para(60, 172, 492, f"Subject: Your application for a {lt} loan", s)
    y = d.para(60, y + 8, 492, ["We refer to your application. Your request for a loan of",
               d.big("sum", r.uniform(5, 95), r.choice(["Lakh", "Lakh", "Cr"])), "has been",
               d.word("dec", [("approved", "declined"), ("sanctioned", "rejected"), ("approved", "deferred")]),
               "by the credit committee at its meeting held on", d.date("meet", d.day(), "%d %B %Y"),
               ". The committee looked at your income papers and at the valuation report before it reached this view."], s)
    y = d.para(60, y + 8, 492, ["The rate of interest is", d.num("rate", r.uniform(7, 14),
               lambda v: f"{min(29, max(2, v)):.2f}%"), "a year on a reducing balance and the rate is",
               d.word("fix", [("fixed", "floating")]), "for the whole term. The processing fee of",
               d.rupees("fee", r.randint(2500, 18000), 0), "is", d.word("ref2", [("refundable", "not refundable")]),
               "."], s)
    d.endblock(y - 2)
    d.block("terms", 52, y + 2, 560)
    y = d.table(60, y + 8, [("Particulars", 262, "L"), ("Terms", 230, "R")],
                [["Tenure", d.num("ten", r.choice([60, 84, 120, 180, 240]), lambda v: f"{v:.0f} months", ("months", "years"))],
                 ["Monthly instalment", d.rupees("emi", r.randint(9000, 99000), 0)],
                 ["First instalment due on", d.date("first", d.day(2026, 2026))],
                 ["Prepayment charge", d.word("pre", [("Nil", "4% of principal"), ("NOT APPLICABLE", "APPLICABLE")])],
                 ["Value of security", d.big("sec", r.uniform(1.1, 9.8), "Cr")]],
                20, 9.5 * t.scale, r.choice(["dark", "light"]), r.random() < 0.6)
    d.endblock(y + 6)
    y = d.para(60, y + 26, 492, "Please sign the copy of this letter and hand it to your branch within thirty days. "
               "If you have any question, your relationship officer will be glad to help you.", s)
    d.T(60, y + 14, "Yours faithfully,", s)
    d.T(60, y + 62, "Manager, Credit", s)
    d.y = y + 72


def offer(d):
    r = d.r
    begin(d, 595, 842, ["calibri", "candara", "corbel", "segoeui"])
    t, co = d.t, d.company()
    d.rect(0, 0, 14, 842, fill=t.accent)
    d.T(50, 56, co, 18, "B", t.accent)
    d.marker(550, 56, "R", 7)
    d.block("to", 44, 72, 555)
    d.T(50, 92, "Date:", 10.5)
    d.T(80, 92, d.date("date", d.day(), "%d %B %Y"), 10.5, cw=150)
    d.T(50, 112, "Dear", 10.5)
    d.T(76, 112, d.name("who"), 10.5, "B", cw=250)
    d.endblock(122)
    s = 11 * t.scale
    role = r.choice(["Graduate Engineer", "Accounts Officer", "Quality Analyst", "Area Sales Manager"])
    d.block("body", 44, 124, 555)
    y = d.para(50, 142, 498, [f"We are pleased to offer you the post of {role} at our {r.choice(PLACES)} office. Your",
               "date of joining will be", d.date("join", d.day(2026, 2026), "%d %B %Y"),
               "and you will report to", d.name("boss"), "."], s)
    y = d.para(50, y + 9, 498, ["Your total cost to company will be", d.big("ctc", r.uniform(4, 28), "Lakh"),
               "a year. You will be on probation for", d.num("prob", r.choice([3, 6, 9, 12]),
               lambda v: f"{max(1, v):.0f}"), "months. After that the notice period on either side is",
               d.num("notice", r.choice([30, 45, 60, 90]), lambda v: f"{max(7, v):.0f}"), "days."], s)
    d.endblock(y)
    y0 = y + 4
    d.block("rules", 44, y0, 555)
    y = d.para(50, y0 + 14, 498, ["The joining bonus is", d.word("bon", [("payable", "not payable")]),
               "if you leave within twelve months. Relocation support is", d.word("rel", [("included", "excluded")]),
               ". Working from home is", d.word("wfh", [("allowed", "not allowed")]),
               "during probation. This offer lapses if you do not accept it by", d.date("last", d.day(2026, 2026)), "."], s)
    d.endblock(y)
    d.T(50, y + 30, f"For {co}", s)
    d.T(50, y + 82, "Head, Human Resources", s)
    d.T(330, y + 82, "Accepted by (signature and date)", s)
    d.line(330, y + 68, 540, y + 68)
    d.y = y + 90
    d.page()
    d.rect(0, 0, 14, 842, fill=t.accent)
    d.T(50, 56, "Annexure A: salary break-up", 15, "B", t.accent)
    d.marker(550, 56, "R", 7)
    base = r.randint(18000, 70000)
    rows, tot = [], 0
    for i, (n, k) in enumerate([("Basic pay", 1), ("House rent allowance", .5), ("Special allowance", .42),
                                ("Employer PF", .12), ("Medical cover", .03), ("Performance pay", .25)]):
        m = round(base * k)
        tot += m
        rows.append([n, d.rupees(f"m{i}", m, 0, False), d.rupees(f"y{i}", m * 12, 0, False)])
    rows.append(["Total", d.rupees("mt", tot, 0), d.rupees("yt", tot * 12, 0)])
    d.block("salary", 44, 70, 555)
    y = d.table(50, 78, [("Component", 230, "L"), ("Monthly", 130, "R"), ("Yearly", 138, "R")], rows, 21, 10,
                r.choice(["dark", "light"]), True, last=True)
    d.endblock(y + 6)
    d.para(50, y + 28, 498, "Tax will be deducted at source under the rules in force. The figures are before tax.", 9.5)
    d.y = y + 50


def quotation(d):
    r = d.r
    begin(d, 842, 595, ["verdana", "tahoma", "trebuc", "arial"])
    t, co = d.t, d.company()
    d.rect(0, 0, 200, 595, fill=t.tint)
    d.T(20, 46, "QUOTATION", 18, "B", t.accent, bg=t.tint)
    d.block("side", 8, 60, 194)
    y = 84
    for lab, v in [("Quote no.", d.id("no", f"QT-{r.randint(20000, 99999)}")), ("Date", d.date("date", d.day())),
                   ("Valid until", d.date("valid", d.day(2026, 2026))), ("Prepared by", d.name("by")),
                   ("Delivery", d.num("weeks", r.randint(2, 12), lambda v: f"{max(1, v):.0f} weeks", ("weeks", "days"))),
                   ("Freight", d.word("fr", [("Included", "Extra at actuals"), ("Free", "To pay")])),
                   ("Installation", d.word("ins", [("COVERED", "NOT COVERED")]))]:
        d.T(20, y, lab, 7.5, "", (95, 95, 105), bg=t.tint)
        d.T(20, y + 14, v, 9.5, "B", bg=t.tint, cw=168)
        y += 36
    d.endblock(y - 8)
    d.T(226, 46, co, 15, "B")
    d.marker(816, 46, "R", 7)
    d.para(226, 68, 590, f"Dear customer, thank you for your enquiry. Our best price for the {r.choice(['Pune', 'Surat', 'Indore'])} "
           "site is given below. All items are made to order.", 9)
    stuff = r.sample(["Conveyor belt module", "Control panel", "Safety guard set", "Hydraulic lift table", "Spare motor",
                      "Sensor kit", "Site survey", "Operator training", "Packing station", "Dust collector"], r.randint(5, 8))
    rows, tot = [], 0
    for i, g in enumerate(stuff):
        q, p = r.randint(1, 9), r.randint(4, 260) * 500
        tot += q * p
        rows.append([f"{i + 1}.", g, str(q), d.rupees(f"p{i}", p, 0, False), d.rupees(f"l{i}", p * q, 0, False)])
    d.block("items", 218, 102, 824)
    y = d.table(226, 108, [("No.", 34, "L"), ("Item", 236, "L"), ("Qty", 50, "C"), ("Unit price", 125, "R"), ("Price", 145, "R")],
                rows, 21, 9 * t.scale, r.choice(["dark", "dark", "light"]), r.random() < 0.6)
    d.endblock(y + 5)
    d.block("total", 480, y + 9, 824)
    d.rect(486, y + 14, 330, 28, fill=t.accent)
    d.T(498, y + 32, "Total before tax", 10, "", WHITE, bg=t.accent)
    d.T(806, y + 32, d.rupees("total", tot, 0), 12, "B", WHITE, "R", t.accent, 170)
    d.endblock(y + 47)
    d.block("notes", 218, y + 52, 824)
    y = d.para(226, y + 72, 590, ["An advance of", d.num("adv", r.choice([20, 25, 30, 40, 50]), lambda v: f"{min(95, max(5, v)):.0f}%"),
               "is payable with the order. The warranty runs for", d.num("war", r.choice([12, 18, 24, 36]),
               lambda v: f"{max(3, v):.0f} months", ("months", "days")), "from delivery. Prices are",
               d.word("tax", [("inclusive", "exclusive")]), "of GST."], 9)
    d.endblock(y)
    d.y = y + 6


def payslip(d):
    r = d.r
    begin(d, 595, 420, ["tahoma", "arial", "helvetica", "calibri", "consola"])
    t, co = d.t, d.company()
    d.rect(18, 16, 559, 388, line=t.accent, lw=1.1)
    d.T(30, 38, co, 13, "B", t.accent)
    d.T(565, 38, f"Payslip for {r.choice(['April', 'May', 'June', 'July', 'August'])} 2026", 10, align="R")
    d.marker(297, 398, "C", 7.5)
    d.block("emp", 24, 46, 571)
    d.pairs(30, 64, 260, [("Employee", d.name("who")), ("Employee ID", d.id("eid", f"EMP{r.randint(10000, 99999)}")),
                          ("Joined on", d.date("join", d.day(2016, 2024), "%d/%m/%Y"))], 8.5, 14)
    d.pairs(310, 64, 250, [("Paid days", d.num("days", r.randint(22, 31), lambda v: f"{min(31, max(3, v)):.0f}")),
                           ("Pay date", d.date("pay", d.day(2026, 2026), "%d/%m/%Y")),
                           ("Tax regime", d.word("reg", [("Old", "New")]))], 8.5, 14)
    d.endblock(100)
    base = r.randint(16000, 90000)
    earn = [("Basic", 1), ("HRA", .5), ("Conveyance", .06), ("Special", .33), ("Overtime", .09)]
    ded = [("Provident fund", .12), ("Professional tax", .006), ("Income tax", .11), ("Canteen", .02), ("Loan", .08)]
    rows, e, x = [], 0, 0
    for i in range(5):
        a, b = round(base * earn[i][1]), round(base * ded[i][1])
        e, x = e + a, x + b
        rows.append([earn[i][0], d.rupees(f"e{i}", a, sign=False), ded[i][0], d.rupees(f"d{i}", b, sign=False)])
    rows.append(["Gross earnings", d.rupees("gross", e, sign=False), "Total deductions", d.rupees("ded", x, sign=False)])
    d.block("table", 24, 104, 571)
    y = d.table(30, 110, [("Earnings", 145, "L"), ("Amount", 122, "R"), ("Deductions", 145, "L"), ("Amount", 123, "R")],
                rows, 18, 8.5 * t.scale, r.choice(["dark", "light"]), r.random() < 0.6, last=True)
    d.endblock(y + 4)
    d.block("net", 24, y + 8, 571)
    d.rect(30, y + 12, 535, 26, fill=t.tint)
    d.T(40, y + 29, "Net pay", 11, "B", bg=t.tint)
    d.T(555, y + 29, d.rupees("net", e - x), 12, "B", align="R", bg=t.tint, cw=200)
    y = d.para(30, y + 56, 520, ["Leave balance:", d.num("leave", r.randint(4, 28), lambda v: f"{max(1, v):.0f} days"),
               ". Bonus for the year:", d.word("bon", [("approved", "withheld"), ("due", "not due")]), "."], 8.5)
    d.endblock(y)
    d.y = y + 2


def report(d):
    r = d.r
    begin(d, 560, 760, ["segoeui", "georgia", "corbel", "times", "trebuc"])
    t, co = d.t, d.company()
    d.T(40, 60, co, 20, "B", t.accent)
    d.T(40, 78, f"Report to members for the year {r.choice(['2024-25', '2025-26'])}", 11, "I", (90, 90, 96))
    d.marker(40, 92, "L", 7)
    d.block("tiles", 34, 100, 526)
    u = r.choice(["Cr", "Lakh"])
    for i, lab in enumerate(["Revenue", "Net profit", "Net worth"]):
        x = 40 + i * 163
        d.rect(x, 106, 154, 50, fill=t.accent if i == 0 else t.tint)
        bg, fg = (t.accent, WHITE) if i == 0 else (t.tint, INK)
        d.T(x + 10, 122, lab, 8.5, "", fg, bg=bg)
        d.T(x + 10, 143, d.big(f"tile{i}", r.uniform(3, 480), u), 14, "B", fg, bg=bg, cw=136)
    d.endblock(161)
    s, cw = 9.5 * t.scale, 232
    d.block("left", 34, 166, 278)
    y = d.para(40, 184, cw, ["The year was a steady one for the company. Orders in hand stood at", d.big("orders", r.uniform(10, 300), "crore"),
               "at the close of the year. We opened", d.num("shops", r.randint(3, 60), lambda v: f"{max(2, v):.0f}"),
               "new outlets and closed two. The board has", d.word("div", [("declared", "not declared"), ("recommended", "withdrawn")]),
               "a final dividend for the year."], s)
    y = d.para(40, y + 8, cw, ["The auditors have", d.word("aud", [("raised no objection", "raised an objection")]),
               "on the accounts, which were signed on", d.date("sign", d.day()), "."], s)
    d.endblock(y)
    yl = y
    d.block("right", 282, 166, 526)
    y = d.para(288, 184, cw, ["Exports grew by", d.num("exp", r.uniform(3, 39), lambda v: f"{v:.1f}%"), "over last year. Borrowings came down to",
               d.big("debt", r.uniform(2, 90), "crore"), "and all bank covenants were", d.word("cov", [("met", "breached")]),
               ". The new plant is expected to start by", d.date("plant", d.day(2026, 2027), "%B %Y"), "."], s)
    y = d.para(288, y + 8, cw, [d.name("md"), "joined the board as managing director. The annual meeting will take place at the "
               f"registered office in {r.choice(PLACES)}."], s)
    d.endblock(y)
    y = max(y, yl) + 6
    d.block("table", 34, y, 526)
    rows = []
    for i, n in enumerate(["Sales", "Other income", "Material cost", "Staff cost", "Finance cost", "Profit before tax"]):
        a = r.uniform(2, 220)
        rows.append([n, d.num(f"c{i}", a, lambda v: inr(v)), inr(a * r.uniform(.7, 1.1))])
    y = d.table(40, y + 6, [(f"Figures in Rs. {u}", 230, "L"), ("This year", 125, "R"), ("Last year", 125, "R")], rows, 18, 9 * t.scale,
                r.choice(["dark", "light"]), True, r.random() < 0.4, last=True)
    d.endblock(y + 5)
    d.y = y + 10
    if r.random() < 0.5:
        d.page()
        d.T(40, 56, "Notes to the report", 15, "B", t.accent)
        d.marker(40, 70, "L", 7)
        d.block("notes", 34, 76, 526)
        y = d.para(40, 96, 480, ["1. Contingent liabilities at the year end were", d.big("cont", r.uniform(1, 40), u), "."], 10)
        y = d.para(40, y + 6, 480, ["2. The dispute with the former distributor was", d.word("disp", [("settled", "not settled")]), "during the year."], 10)
        y = d.para(40, y + 6, 480, ["3. Capital spending of", d.big("capex", r.uniform(3, 70), u), "was made on machines at two plants."], 10)
        d.endblock(y)
        d.y = y + 6


def policy(d):
    r = d.r
    begin(d, 595, 842, ["trebuc", "verdana", "segoeui", "arial"])
    t = d.t
    co = d.r.choice(HEAD) + " General Insurance"
    d.T(40, 44, co, 17, "B", t.accent)
    d.T(555, 44, "POLICY SCHEDULE", 11, "B", align="R")
    d.marker(40, 58, "L", 7.5)
    d.block("panel", 34, 66, 561)
    d.rect(40, 72, 515, 96, fill=t.tint)
    d.pairs(52, 92, 245, [("Policy no.", d.id("pol", f"{r.randint(100, 999)}/{r.randint(100000, 999999)}/{r.randint(10, 99)}")),
                          ("Insured", d.name("who")), ("Nominee", d.name("nom")),
                          ("Status", d.word("st", [("ACTIVE", "LAPSED"), ("IN FORCE", "NOT IN FORCE")]))], 9, 20, bg=t.tint)
    d.pairs(310, 92, 235, [("Cover starts", d.date("s", d.day(2025, 2025))), ("Cover ends", d.date("e", d.day(2026, 2026))),
                           ("Sum insured", d.big("sum", r.uniform(3, 90), "Lakh")), ("Premium", d.rupees("prem", r.randint(3000, 60000)))],
            9, 20, bg=t.tint)
    d.endblock(173)
    risks = ["Fire and lightning", "Burglary", "Flood and storm", "Earthquake", "Machinery breakdown", "Public liability", "Loss of rent"]
    rows = []
    for i, k in enumerate(risks[:r.randint(5, 7)]):
        rows.append([k, d.word(f"cov{i}", [("COVERED", "NOT COVERED"), ("COVERED", "EXCLUDED")]), d.rupees(f"lim{i}", r.randint(2, 99) * 25000, 0, False),
                     d.rupees(f"ex{i}", r.randint(1, 40) * 500, 0, False)])
    d.block("risks", 34, 180, 561)
    y = d.table(40, 186, [("Risk", 175, "L"), ("Cover", 110, "C"), ("Limit (Rs.)", 115, "R"), ("Excess (Rs.)", 115, "R")], rows, 20,
                9 * t.scale, r.choice(["dark", "light"]), r.random() < 0.7)
    d.endblock(y + 5)
    d.block("cond", 34, y + 9, 561)
    d.rect(40, y + 14, 515, 17, fill=t.accent)
    d.T(48, y + 26, "Conditions", 9.5, "B", WHITE, bg=t.accent)
    y = d.para(40, y + 48, 510, ["Claims must be reported within", d.num("rep", r.choice([7, 14, 21, 30]), lambda v: f"{max(2, v):.0f} days"),
               "of the loss. The premium is", d.word("ref", [("refundable", "not refundable")]),
               "once the cover has started. A no-claim discount of", d.num("ncd", r.choice([10, 15, 20, 25, 35]),
               lambda v: f"{min(65, max(5, v)):.0f}%"), "applies at renewal."], 9.5)
    d.endblock(y)
    d.y = y + 6
    if r.random() < 0.4:
        d.page()
        d.T(40, 44, "Receipt for premium", 15, "B", t.accent)
        d.marker(40, 58, "L", 7.5)
        d.block("receipt", 34, 66, 561)
        y = d.para(40, 86, 510, ["Received with thanks from the insured the sum of", d.rupees("rec", r.randint(3000, 60000)), "by bank transfer on",
                   d.date("recd", d.day()), "under receipt number", d.id("recno", f"RC{r.randint(100000, 999999)}"), "."], 10.5)
        d.endblock(y)
        d.y = y + 6


def ca_certificate(d):
    r = d.r
    begin(d, 612, 1008 if r.random() < 0.4 else 842, ["times", "timesttf", "pala", "constan"])
    t = d.t
    d.rect(26, 26, d.W - 52, d.H - 52, line=t.accent, lw=1.4)
    d.rect(31, 31, d.W - 62, d.H - 62, line=t.accent, lw=0.5)
    a, b = r.sample(LAST, 2)
    d.T(306, 70, f"{a} {b} & Associates", 19, "B", t.accent, "C")
    d.T(306, 86, f"Chartered Accountants, {r.choice(PLACES)}", 10.5, "I", align="C")
    d.marker(306, 104)
    d.T(306, 134, "CERTIFICATE", 14, "B", align="C")
    s, co = 11.5 * t.scale, d.company()
    d.block("body", 48, 146, 564)
    y = d.para(56, 166, 500, [f"We have examined the books of account of {co}, holding registration number", d.id("reg", d.gst()),
               ". On the basis of our checks we certify that the turnover for the last year was", d.big("turn", r.uniform(2, 180), "Cr"),
               "and that the net worth of the company as on", d.date("on", dt.date(r.choice([2024, 2025, 2026]), 3, 28), "%d %B %Y"), "was",
               d.big("nw", r.uniform(1, 90), "Cr"), "."], s)
    y = d.para(56, y + 10, 500, ["In our opinion the company is", d.word("elig", [("eligible", "not eligible")]), "for the scheme. The accounts give a",
               d.word("fair", [("true and fair", "materially wrong")]), "view of its affairs."], s)
    d.endblock(y)
    d.block("table", 48, y + 6, 564)
    rows = [[str(2022 + i) + "-" + str(23 + i), d.big(f"t{i}", r.uniform(3, 150), "Cr"), d.big(f"n{i}", r.uniform(3, 90), "Lakh")] for i in range(4)]
    y = d.table(76, y + 14, [("Year", 120, "L"), ("Turnover", 170, "R"), ("Net profit", 170, "R")], rows, 21, 10.5, r.choice(["dark", "light"]),
                r.random() < 0.4)
    d.endblock(y + 6)
    y = d.para(56, y + 30, 500, "This certificate is issued at the request of the company for submission to its bankers.", s)
    d.block("sign", 48, y + 26, 564)
    y += 44
    d.T(56, y, "Partner:", s)
    d.T(110, y, d.name("part"), s, "B", cw=200)
    d.T(56, y + 17, "Date:", s)
    d.T(110, y + 17, d.date("date", d.day(2026, 2026), "%d %B %Y"), s, cw=200)
    d.T(56, y + 34, "Doc no:", s)
    d.T(110, y + 34, d.id("udin", f"{r.randint(24, 26)}{r.randint(100000, 999999)}SPEC{r.randint(1000, 9999)}"), s, cw=200)
    d.endblock(y + 42)
    d.y = y + 50


def lab_report(d):
    r = d.r
    begin(d, 595, 842, ["consola", "corbel", "arial", "courier", "calibri"])
    t = d.t
    d.rect(36, 30, 523, 40, line=INK)
    d.T(46, 55, d.r.choice(HEAD) + " Testing Laboratory", 14, "B")
    d.T(549, 55, "TEST REPORT", 11, "B", align="R")
    d.marker(297, 83)
    d.block("info", 30, 90, 565)
    d.pairs(42, 110, 255, [("Report no.", d.id("no", f"TR-{r.randint(26, 27)}-{r.randint(10000, 99999)}")), ("Sample received", d.date("rec", d.day())),
                           ("Tested by", d.name("by"))], 9)
    d.pairs(310, 110, 245, [("Batch", d.id("batch", f"B{r.randint(1000, 9999)}-{r.randint(10, 99)}")), ("Report date", d.date("date", d.day())),
                            ("Sample size", d.num("n", r.randint(5, 90), lambda v: f"{max(2, v):.0f} kg", (" kg", " MT")))], 9)
    d.endblock(150)
    tests = r.sample(["Tensile strength", "Moisture content", "Hardness", "Impact value", "Elongation", "Ash content", "Density", "Peel strength",
                      "Thickness", "Salt spray"], r.randint(6, 9))
    rows = []
    for i, n in enumerate(tests):
        v = r.uniform(2, 95)
        rows.append([n, f"IS-{r.randint(100, 999)}X", f"{v * .8:.1f} to {v * 1.2:.1f}", d.num(f"v{i}", v, lambda q: f"{q:.2f}"),
                     d.word(f"r{i}", [("PASS", "FAIL"), ("Pass", "Fail")])])
    d.block("tests", 30, 156, 565)
    y = d.table(36, 162, [("Test", 160, "L"), ("Method", 80, "C"), ("Limits", 110, "C"), ("Result", 85, "R"), ("Remark", 88, "C")], rows, 19,
                8.5 * t.scale, r.choice(["light", "dark"]), r.random() < 0.5)
    d.endblock(y + 5)
    good, badc = (222, 242, 224), (250, 224, 222)
    bg = r.choice([good, badc])
    d.block("verdict", 30, y + 12, 565)
    d.rect(36, y + 18, 523, 34, fill=bg, line=(150, 150, 150))
    d.T(48, y + 40, "Overall result:", 11, bg=bg)
    d.T(150, y + 40, d.word("res", [("ACCEPTED", "REJECTED"), ("CONFORMING", "NOT CONFORMING")]), 13, "B", bg=bg, cw=200)
    d.endblock(y + 57)
    d.block("notes", 30, y + 62, 565)
    y = d.para(36, y + 82, 520, ["The cost of testing is", d.rupees("cost", r.randint(1500, 45000)), ". The batch", d.word("ship", [("may be", "must not be")]),
               "shipped before a second sample is checked. Results relate only to the sample received."], 9.5)
    d.endblock(y)
    d.y = y + 6


def award(d):
    r = d.r
    begin(d, 792, 612, ["georgia", "pala", "candara", "timesttf"])
    t = d.t
    d.rect(0, 0, 792, 612, fill=(253, 251, 244))
    bg = (253, 251, 244)
    d.rect(30, 30, 732, 552, line=t.accent, lw=3)
    d.rect(38, 38, 716, 536, line=(196, 160, 82), lw=1)
    d.T(396, 100, d.r.choice(HEAD) + " Institute of Commerce", 22, "B", t.accent, "C", bg)
    d.T(396, 122, d.mk, 9, "B", (150, 40, 40), "C", bg)
    d.T(396, 168, r.choice(["Certificate of Completion", "Certificate of Merit"]), 26, "I", align="C", bg=bg)
    d.block("main", 120, 182, 672)
    d.T(396, 208, "This is to certify that", 12, align="C", bg=bg)
    d.T(396, 244, d.name("who"), 24, "B", t.accent, "C", bg, 420)
    d.T(396, 272, f"has completed the course in {r.choice(['Cost Accounting', 'Export Management', 'Business Statistics'])} with the grade", 12, align="C", bg=bg)
    d.T(396, 300, d.word("grade", [("Distinction", "Second Class"), ("First Class", "Pass Class")]), 18, "B", align="C", bg=bg, cw=300)
    d.endblock(312)
    d.block("detail", 120, 318, 672)
    d.table(156, 326, [("Paper", 200, "L"), ("Marks out of 100", 140, "R"), ("Result", 140, "C")],
            [[p, d.num(f"m{i}", r.randint(41, 92), lambda v: f"{min(99, max(12, v)):.0f}"), d.word(f"p{i}", [("Pass", "Fail")])]
             for i, p in enumerate(["Principles", "Practice", "Project work"])], 21, 10.5, "dark", False)
    d.endblock(416)
    d.block("foot", 80, 424, 712)
    d.T(110, 446, "Certificate no.", 10, bg=bg)
    d.T(190, 446, d.id("no", f"C/{r.randint(2023, 2026)}/{r.randint(1000, 9999)}"), 10.5, "B", bg=bg, cw=140)
    d.T(110, 464, "Fee received", 10, bg=bg)
    d.T(190, 464, d.rupees("fee", r.randint(4, 90) * 1000, 0), 10.5, "B", bg=bg, cw=140)
    d.T(480, 446, "Date of award", 10, bg=bg)
    d.T(560, 446, d.date("date", d.day()), 10.5, "B", bg=bg, cw=140)
    d.endblock(474)
    d.line(480, 536, 680, 536)
    d.T(580, 550, "Director", 10, align="C", bg=bg)
    d.y = 476
    d.paper = bg


def purchase_order(d):
    r = d.r
    begin(d, 612, 792, ["arial", "helvetica", "verdana", "calibri", "segoeui"])
    t = d.t
    cur = r.choice(["USD", "EUR", "GBP"])
    f = lambda v: f"{cur} {v:,.2f}"
    d.T(46, 58, "Purchase Order", 24, "", t.accent)
    d.T(566, 50, d.company(), 11, "B", align="R")
    d.marker(566, 64, "R", 7.5)
    d.block("boxes", 40, 76, 572)
    d.rect(46, 82, 252, 80, line=(150, 150, 155))
    d.rect(314, 82, 252, 80, line=(150, 150, 155))
    d.pairs(54, 100, 236, [("Supplier", d.r.choice(HEAD) + " Trading GmbH"), ("Attention", d.name("att")), ("Vendor ID", d.id("ven", f"V-{r.randint(100000, 999999)}")),
                           ("Terms", d.word("terms", [("Prepaid", "On credit"), ("CONFIRMED", "NOT CONFIRMED")]))], 9, 17)
    d.pairs(322, 100, 236, [("Order no.", d.id("no", f"{r.randint(4500000, 4599999)}")), ("Order date", d.date("date", d.day(), "%Y-%m-%d")),
                            ("Ship by", d.date("ship", d.day(2026, 2026), "%Y-%m-%d")),
                            ("Gross weight", d.num("wt", r.uniform(2, 90), lambda v: f"{v:.1f} kg", (" kg", " tonnes")))], 9, 17)
    d.endblock(168)
    parts = r.sample(["Bevel gear", "Linear guide", "Gasket set", "Servo drive", "Coupling", "Filter element", "Valve block", "Pressure gauge", "Steel pin"], r.randint(5, 8))
    rows, tot = [], 0
    for i, p in enumerate(parts):
        q, u = r.randint(2, 300), r.uniform(3, 480)
        tot += q * u
        rows.append([f"{r.randint(10000, 99999)}", p, str(q), f"{u:,.2f}", d.num(f"l{i}", q * u, lambda v: f"{v:,.2f}")])
    d.block("lines", 40, 174, 572)
    y = d.table(46, 180, [("Part", 70, "L"), ("Description", 190, "L"), ("Qty", 60, "R"), ("Unit price", 90, "R"), ("Line total", 110, "R")], rows, 19,
                9 * t.scale, r.choice(["dark", "light"]), r.random() < 0.7, r.random() < 0.6)
    d.endblock(y + 5)
    d.block("sum", 340, y + 9, 572)
    d.T(350, y + 30, "Order value", 11, "B")
    d.T(561, y + 30, d.num("total", tot, f), 12, "B", align="R", cw=135)
    d.line(346, y + 38, 566, y + 38, t.accent, 1.2)
    d.endblock(y + 44)
    d.block("notes", 40, y + 48, 572)
    y = d.para(46, y + 68, 516, ["Late delivery costs", d.num("pen", r.uniform(0.3, 4), lambda v: f"{max(.1, v):.1f}%"), "of the order value per week. Part shipments are",
               d.word("part", [("allowed", "not allowed")]), ". Insurance is arranged by the", d.word("insb", [("buyer", "seller")]), "."], 9.5)
    d.endblock(y)
    d.y = y + 6


LAYOUTS = [tax_invoice, statement, sanction, offer, quotation, payslip, report, policy, ca_certificate, lab_report, award, purchase_order]
TITLES = dict(tax_invoice="tax invoice", statement="bank statement", sanction="loan letter", offer="offer letter", quotation="quotation",
              payslip="payslip", report="annual report", policy="insurance policy", ca_certificate="accountant's certificate",
              lab_report="test report", award="course certificate", purchase_order="purchase order")
