"""Fourteen new synthetic office documents for blind set 5, drawn in points from the top left.
Doc5 adds to the older Doc: a trick at one fact, facts left blank for form fields, and marks to keep free."""
import datetime as dt
import random

import layouts4 as L4
from layouts4 import FONTS, INK, WHITE, Doc, K, inr

FONTS.update({"gadugi": ("gadugi.ttf", "gadugib.ttf", "gadugi.ttf", False), "ebrima": ("ebrima.ttf", "ebrimabd.ttf", "ebrima.ttf", False),
              "leelawui": ("LeelawUI.ttf", "LeelaUIb.ttf", "LeelUIsl.ttf", False), "taile": ("taile.ttf", "taileb.ttf", "taile.ttf", False),
              "phagspa": ("phagspa.ttf", "phagspab.ttf", "phagspa.ttf", False)})

HEAD = ("Quoravel Bistrama Ondrelix Falkumar Trisova Wendaro Cavistra Nimbrosa Oltavane Prestoqua Zalmira Hurvento Skandrel "
        "Ambrivo Dorvalis Eltrima Garvosta Ivoxane Kelmandra Morvexa Pavontra Rostavi Tellumbra Vexmora").split()
LINE = ["Castings", "Marine Foods", "Glassworks", "Garments", "Tools", "Printing", "Furniture", "Seeds", "Cables", "Instruments", "Paints", "Traders"]
FIRST = ("Anvita Bhargav Chetana Dhruvin Ekansh Falguni Girish Hemlata Iravati Jatin Kesar Lokesh Madhavi Nirmit Omkari Pallavi "
         "Raghuvir Shaila Tushar Ujjwala Varad Wamika Yogesh Zarina").split()
LAST = ("Adhvaryam Birajkar Chandorik Dhamankar Ekbotewar Furtadoz Gavaskhot Hirlekari Inamdarik Jalgaokar Karandikas Limayekar "
        "Mhatrekar Nimbalwar Oakdekar Phanseker Ranadivas Sahasrabu").split()
PLACES = ["Velapuri", "Kanthipur", "Sonwadi", "Mirajgaon East", "Tarapith Nagar", "Lohegadh", "Ambervale", "Chandrapeth", "Neelgiri Road", "Pimpalkhed"]
MARKS = ["SYNTHETIC SPECIMEN", "SYNTHETIC SPECIMEN, all names and figures are made up", "SYNTHETIC SPECIMEN / not issued by anyone",
         "SYNTHETIC SPECIMEN - test paper only"]
GREY = (95, 96, 104)


class Doc5(Doc):
    def __init__(self, seed, layout, over=None, omit=None, plan=(), ghost=(), keep=0, trick=None, blank=()):
        """trick: (key, function(doc, spot)) draws that fact instead of the normal text."""
        self.trick, self.blank = trick, set(blank)
        self.marks, self.signs, self.title = [], [], ""
        super().__init__(seed, layout, over, omit, plan, ghost, keep)

    inpara = False

    def mark(self, *a):
        super().mark(*a)
        self.spots[a[0]].para = self.inpara

    def person(self):
        return f"{self.r.choice(FIRST)} {self.r.choice(LAST)}"

    def company(self):
        return f"{self.r.choice(HEAD)} {self.r.choice(LINE)} {self.r.choice(['Pvt Ltd', 'Ltd', 'LLP'])}"

    def name(self, key, s=None):
        s = s or self.person()
        near = [f"{a} {b}" for a in FIRST for b in LAST if abs(len(a) + len(b) + 1 - len(s)) <= 1 and a not in s and b not in s]
        return self.fact(key, s, name=lambda r: r.choice(near))

    def T(self, x, base, text, size=9, style="", color=INK, align="L", bg=WHITE, cw=None):
        key = str(text) if isinstance(text, K) else None
        if key is None or (key not in self.blank and not (self.trick and self.trick[0] == key)):
            return super().T(x, base, text, size, style, color, align, bg, cw)
        s = self.val(key)
        w = self.width(s, size, style)
        if cw and w > cw:
            size *= cw / w * .995
            w = self.width(s, size, style)
        x0 = x - (w if align == "R" else w / 2 if align == "C" else 0)
        self.mark(key, x0, base, s, w, size, style, color, bg, align, x, cw or w + 1.5)
        if key not in self.blank:
            self.trick[1](self, self.spots[key])
        return x0 + w

    def para(self, x, y, w, parts, size=10, lead=1.45, bg=WHITE, color=INK):
        """As in Doc, and a line that holds the tricked fact is drawn in pieces."""
        self.inpara = True
        y = self._para(x, y, w, parts, size, lead, bg, color)
        self.inpara = False
        return y

    def _para(self, x, y, w, parts, size, lead, bg, color):
        gone = self.trick[0] if self.trick else self.omit
        lines, cur = [], []
        for p in parts if isinstance(parts, (list, tuple)) else [parts]:
            for word in ([(self.val(p), str(p))] if isinstance(p, K) else [(t, None) for t in p.split()]):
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
                x0, kw = x + self.width(text[:i], size), self.width(t, size)
                self.mark(key, x0, y, t, kw, size, "", color, bg, "L", x0, kw + size * .12)
            hit = [q for q in runs if q[0] == gone]
            if hit:
                key, i, t = hit[0]
                n = 0 if self.trick else self.keep
                self.raw(x, y, text[:i + n], size, "", color)
                if self.trick:
                    self.trick[1](self, self.spots[key])
                self.raw(x + self.width(text[:i + len(t)], size), y, text[i + len(t):], size, "", color)
            else:
                self.raw(x, y, text, size, "", color)
            y += size * lead
        return y

    def raw(self, x, base, text, size, style="", color=INK, family=None):
        if text:
            super().raw(x, base, text, size, style, color, family)

    def marker(self, x, y, align="C", size=8, color=(150, 40, 40), style="B", bg=WHITE):
        self.T(x, y, self.mk, size, style, color, align, bg, cw=self.W * .6)
        w = min(self.W * .6, self.width(self.mk, size, style))
        x0 = x - (w if align == "R" else w / 2 if align == "C" else 0)
        self.marks.append((self.n, x0 - 3, y - size - 3, x0 + w + 3, y + 5))

    def sign(self, x, y, who, role, size=9, align="L"):
        """Where a person signs: a line, a printed name (a fact) and a role."""
        a = x if align == "L" else x - 150
        self.line(a, y, a + 150, y)
        self.T(a + 2, y + 12, who, size, "B", cw=170)
        self.T(a + 2, y + 24, role, size - 1, "", GREY)
        self.signs.append((self.n, a, y))


def begin(d, size, fams, paper=None):
    d.mk = d.r.choice(MARKS)
    d.paper = paper or WHITE
    d.start(*size, fams)
    d.r_bold = d.r.random() < .5
    fill(d)


def fill(d):
    if d.paper != WHITE:
        d.rect(0, 0, d.W, d.H, fill=d.paper)


A4, LETTER, WIDE = (595, 842), (612, 792), (842, 595)


def n0(lo=1, hi=10 ** 9):
    return lambda v: f"{min(hi, max(lo, v)):.0f}"


def power_bill(d):
    r = d.r
    begin(d, A4, ["gadugi", "arial", "helvetica", "leelawui", "segoeui"])
    t, name = d.t, f"{r.choice(HEAD)} Power Supply"
    d.rect(0, 0, 595, 78, fill=t.accent)
    d.T(38, 34, name, 19, "B", WHITE, bg=t.accent)
    d.T(38, 52, "Electricity bill for shops and small works", 9.5, "", (228, 230, 236), bg=t.accent)
    d.marker(557, 68, "R", 7.5, WHITE, bg=t.accent)
    d.block("who", 30, 88, 330)
    d.pairs(38, 108, 285, [("Consumer", d.name("who")), ("Consumer no.", d.id("cons", f"{r.randint(1000, 9999)} {r.randint(100000, 999999)}")),
                           ("Bill date", d.date("bill", d.day(), "%d-%b-%Y")), ("Supply", d.word("sup", [("Active", "Disconnected"), ("Regular", "Suspended")])),
                           ("Sanctioned load", d.num("load", r.uniform(5, 90), lambda v: f"{v:.1f} kW", (" kW", " MW")))], 9.5, 18)
    d.endblock(190)
    d.block("due", 340, 88, 565)
    d.rect(346, 94, 213, 92, fill=t.tint)
    d.T(358, 112, "Pay this amount", 10, "", GREY, bg=t.tint)
    d.T(358, 140, d.rupees("pay", r.randint(1200, 96000)), 19, "B", t.accent, bg=t.tint, cw=190)
    d.T(358, 160, "on or before", 9, "", GREY, bg=t.tint)
    d.T(418, 160, d.date("last", d.day(2026, 2026), "%d %B %Y"), 10, "B", bg=t.tint, cw=135)
    d.T(358, 177, "Late fee applies after this day", 8, "I", GREY, bg=t.tint)
    d.endblock(191)
    a = r.randint(12000, 80000)
    rows = []
    for i, m in enumerate(["Main meter", "Lift meter", "Pump meter"][:r.randint(2, 3)]):
        use = r.randint(120, 4800)
        rows.append([m, d.id(f"mt{i}", f"MX{r.randint(100000, 999999)}"), inr(a, 0), inr(a + use, 0), d.num(f"u{i}", use, lambda v: inr(max(9, v), 0) + " kWh", (" kWh", " MWh"))])
        a += r.randint(3000, 9000)
    d.block("meter", 30, 200, 565)
    y = d.table(36, 206, [("Meter", 105, "L"), ("Serial", 108, "L"), ("Previous", 95, "R"), ("Present", 95, "R"), ("Units used", 120, "R")], rows, 21, 9.5,
                r.choice(["dark", "light"]), True, r.random() < .5)
    d.endblock(y + 5)
    d.block("charges", 30, y + 14, 565)
    d.T(38, y + 32, "How we worked it out", 12, "B", t.accent)
    y += 44
    for i, lab in enumerate(["Energy charge", "Fixed charge", "Wheeling charge", "Fuel adjustment", "Electricity duty", "Rebate for early payment"]):
        d.T(44, y + 10, lab, 9.5)
        d.T(551, y + 10, d.rupees(f"c{i}", r.randint(90, 9000) + r.choice([0, .5, .25]), sign=False), 9.5, align="R", cw=110)
        d.line(38, y + 16, 557, y + 16, (205, 206, 212), .4)
        y += 20
    d.endblock(y + 4)
    d.block("note", 30, y + 10, 565)
    y = d.para(38, y + 28, 515, ["Your security deposit with us is", d.rupees("dep", r.randint(4000, 60000), 0), "and it is",
               d.word("depst", [("sufficient", "insufficient"), ("adequate", "inadequate")]), ". The next reading is planned for", d.date("next", d.day(2026, 2027)),
               ". Please keep the way to the meter free."], 9.5)
    d.endblock(y)
    if r.random() < .5:
        d.page()
        d.T(38, 52, "Your use over the year", 16, "B", t.accent)
        d.marker(557, 52, "R", 7.5)
        rows = [[m, d.num(f"h{i}", r.randint(180, 5200), lambda v: inr(max(9, v), 0) + " kWh", (" kWh", " MWh")), d.rupees(f"hr{i}", r.randint(1500, 60000), 0, False),
                 d.word(f"hp{i}", [("On time", "Late")])] for i, m in enumerate(["January", "February", "March", "April", "May", "June"])]
        d.block("year", 30, 66, 565)
        y = d.table(36, 74, [("Month", 130, "L"), ("Units", 130, "R"), ("Billed (Rs.)", 130, "R"), ("Paid", 133, "C")], rows, 22, 10, r.choice(["dark", "light"]), True)
        d.endblock(y + 6)
        d.block("tariff", 30, y + 14, 565)
        y = d.para(38, y + 36, 515, ["The tariff order of", d.date("tar", d.day(2025, 2025)), "sets the rate at", d.num("rate", r.uniform(4, 12), lambda v: f"Rs. {max(1, v):.2f}"),
                   "for each unit. Solar credit for this place is", d.word("sol", [("available", "not available")]), "and the meter was last tested by", d.name("tester"), "."], 10.5)
        d.endblock(y)
    d.y = y + 8


def lease(d):
    r = d.r
    begin(d, LETTER, ["times", "cambriax", "pala", "georgia", "timesttf"] if "cambriax" in FONTS else ["times", "pala", "georgia", "timesttf"])
    t = d.t
    d.T(306, 62, "LEASE DEED FOR OFFICE SPACE", 17, "B", align="C")
    d.line(190, 70, 422, 70, INK, 1)
    d.marker(306, 86)
    s = 11 * t.scale
    a, b = d.name("lessor"), d.name("lessee")
    d.block("intro", 54, 98, 558)
    y = d.para(62, 116, 488, ["This deed is made at", r.choice(PLACES), "on", d.date("made", d.day(), "%d %B %Y"), "between", a, "(the Lessor) and", b,
                              "(the Lessee). It covers the office marked", d.id("unit", f"Unit {r.randint(10, 99)}-{r.randint(100, 999)}"), "with a floor area of",
                              d.num("area", r.randint(420, 6800), lambda v: inr(max(90, v), 0) + " sq ft", (" sq ft", " sq m")), "."], s)
    d.endblock(y)
    cl = [["The lease runs for", d.num("term", r.choice([11, 24, 36, 60]), lambda v: f"{max(3, v):.0f} months", ("months", "weeks")), "from",
           d.date("from", d.day(2026, 2026), "%d %B %Y"), "and may be", d.word("ren", [("renewed", "terminated"), ("extended", "cancelled")]), "by a letter from the Lessee."],
          ["The monthly rent is", d.rupees("rent", r.randint(18, 260) * 1000, 0), ", payable in", d.word("adv", [("advance", "arrears")]), "by the fifth day of each month."],
          ["The Lessee has paid a deposit of", d.rupees("dep", r.randint(60, 900) * 1000, 0), "which is", d.word("dref", [("refundable", "forfeited"), ("returnable", "adjustable")]),
           "at the end of the lease, after unpaid dues are taken off."],
          ["The rent goes up by", d.num("inc", r.uniform(3, 12), lambda v: f"{min(40, max(1, v)):.1f}%"), "at the end of every twelve months."],
          ["Sub-letting the office is", d.word("sub", [("permitted", "prohibited"), ("permitted", "not permitted")]), ". Minor changes inside the office are at the cost of the",
           d.word("cost", [("Lessor", "Lessee")]), "."],
          ["Either side may end this lease with", d.num("not", r.choice([30, 60, 90]), lambda v: f"{max(5, v):.0f} days", ("days", "months")), "of notice in writing."]]
    r.shuffle(cl)
    d.block("one", 54, y + 4, 558)
    y += 22
    for i, c in enumerate(cl):
        if i == 3:
            d.endblock(y - 6)
            d.block("two", 54, y - 4, 558)
            y += 8
        d.T(62, y, f"{i + 1}.", s, "B")
        y = d.para(84, y, 466, c, s, 1.5) + 8
    d.endblock(y - 6)
    d.page()
    d.T(306, 60, "SCHEDULE TO THE LEASE", 14, "B", align="C")
    d.marker(306, 76)
    d.block("sched", 54, 86, 558)
    rows = [[f"Year {i + 1}", d.date(f"y{i}", d.day(2026 + i, 2026 + i), "%d/%m/%Y"), d.rupees(f"yr{i}", r.randint(18, 260) * 1000, 0, False), d.rupees(f"yt{i}", r.randint(220, 3200) * 1000, 0, False)]
            for i in range(r.randint(3, 5))]
    y = d.table(62, 94, [("Period", 90, "L"), ("Starts on", 118, "C"), ("Monthly rent", 135, "R"), ("Rent for the year", 145, "R")], rows, 22, 10.5, r.choice(["dark", "light"]), r.random() < .6)
    d.endblock(y + 6)
    d.block("bits", 54, y + 12, 558)
    y = d.para(62, y + 32, 488, ["Fixtures handed over are valued at", d.big("fix", r.uniform(1.2, 48), "Lakh"), ". The stamp duty of", d.rupees("duty", r.randint(1200, 48000), 0),
                                 "was paid under receipt", d.id("rcpt", f"SD/{r.randint(10000, 99999)}/{r.randint(10, 99)}"), ". Two car spaces are",
                                 d.word("car", [("included", "excluded")]), "."], s)
    d.endblock(y)
    d.block("sig", 54, y + 40, 558)
    d.sign(66, y + 88, d.name("sg1"), "Witness for the Lessor", 10)
    d.sign(546, y + 88, d.name("sg2"), "Witness for the Lessee", 10, "R")
    d.endblock(y + 120)
    d.y = y + 122


def stay_folio(d):
    r = d.r
    begin(d, LETTER, ["candara", "constan", "corbel", "leelawui", "calibri"])
    t, inn = d.t, f"{r.choice(HEAD)} {r.choice(['Garden Hotel', 'Lake Lodge', 'Residency', 'Hill House'])}"
    d.rect(44, 36, 6, 46, fill=t.accent)
    d.T(60, 58, inn, 21, "", t.accent)
    d.T(60, 76, f"Station Road, {r.choice(PLACES)}", 9.5, "I", GREY)
    d.T(568, 58, "Guest folio", 13, "B", align="R")
    d.marker(568, 74, "R", 7.5)
    d.block("guest", 38, 92, 574)
    d.rect(44, 98, 524, 74, fill=t.tint)
    d.pairs(56, 118, 250, [("Guest", d.name("guest")), ("Booking code", d.id("code", f"{r.choice('BHKRT')}{r.randint(1000000, 9999999)}")),
                           ("Rate plan", d.word("plan", [("With breakfast", "Room only"), ("Taxes included", "Taxes extra")]))], 10, 20, bg=t.tint)
    d.pairs(330, 118, 230, [("Arrival", d.date("in", d.day(2026, 2026))), ("Departure", d.date("out", d.day(2026, 2026))),
                            ("Room", d.id("room", f"R-{r.randint(101, 989)}"))], 10, 20, bg=t.tint)
    d.endblock(178)
    rows, tot, day = [], 0, d.day(2026, 2026).replace(day=3)
    for i in range(r.randint(7, 11)):
        what, lo, hi = r.choice([("Room charge", 2200, 9800), ("Restaurant", 180, 3900), ("Laundry", 60, 900), ("Airport car", 700, 2600), ("Meeting room", 1500, 14000), ("Telephone", 10, 300)])
        v = r.randint(lo, hi) + r.choice([0, 0, .5])
        tot += v
        rows.append([day.strftime("%d %b"), what, f"{r.randint(20000, 89999)}", d.rupees(f"f{i}", v, sign=False)])
        day += dt.timedelta(days=r.choice([0, 1, 1, 2]))
    cut = len(rows) // 2
    cols = [("Date", 80, "L"), ("Details", 214, "L"), ("Voucher", 100, "C"), ("Amount (Rs.)", 130, "R")]
    head = r.choice(["dark", "light"])
    d.block("f1", 38, 184, 574)
    y = d.table(44, 190, cols, rows[:cut], 20, 9.5 * t.scale, head, False, True)
    d.endblock(y + 3)
    d.block("f2", 38, y + 5, 574)
    y = d.table(44, y + 9, cols, rows[cut:], 20, 9.5 * t.scale, head, False, True)
    d.endblock(y + 3)
    d.block("sum", 300, y + 8, 574)
    d.T(310, y + 28, "Paid at booking", 10)
    d.T(560, y + 28, d.rupees("adv", r.randint(5, 80) * 100, 0), 10, align="R", cw=130)
    d.T(310, y + 50, "Balance to pay", 12, "B", t.accent)
    d.T(560, y + 50, d.rupees("bal", tot), 13, "B", t.accent, "R", cw=140)
    d.endblock(y + 60)
    d.block("rules", 38, y + 66, 574)
    y = d.para(46, y + 84, 520, ["Your booking is", d.word("bk", [("confirmed", "wait-listed"), ("guaranteed", "not guaranteed")]), ". If you cancel within",
               d.num("can", r.choice([24, 48, 72]), lambda v: f"{max(2, v):.0f} hours", ("hours", "days")), "of arrival, one night is charged. Pets are",
               d.word("pets", [("welcome", "not welcome")]), "in the garden wing. The free bag limit for the hotel car is",
               d.num("bag", r.randint(15, 45), lambda v: f"{max(4, v):.0f} kg", (" kg", " lb")), "a person."], 10)
    d.endblock(y)
    d.sign(560, y + 52, d.name("desk"), "Front office", 9.5, "R")
    d.y = y + 80


def minutes(d):
    r = d.r
    begin(d, A4, ["georgia", "ebrima", "verdana", "trebuc", "times"])
    t, co = d.t, d.company()
    d.T(50, 60, "Minutes of the meeting of directors", 16, "B", t.accent)
    d.T(50, 77, co, 11, "I", GREY)
    d.marker(50, 91, "L", 7.5)
    d.line(50, 97, 545, 97, t.accent, 2)
    s = 10.2 * t.scale
    d.block("meta", 44, 102, 551)
    d.pairs(50, 120, 480, [("Meeting no.", d.id("mno", f"BM-{r.randint(100, 999)}/{r.randint(2024, 2026)}")), ("Held on", d.date("held", d.day(), "%A, %d %B %Y")),
                           ("In the chair", d.name("chair")), ("Quorum", d.word("quo", [("Present", "Not present"), ("Complete", "Incomplete")]))], s, 17, .28)
    d.endblock(184)
    items = [("Accounts", ["The board looked at the accounts for the half year. Sales stood at", d.big("sales", r.uniform(6, 260), "Cr"), "against a plan of",
                           d.big("plan", r.uniform(6, 260), "Cr"), ". The accounts were", d.word("acc", [("adopted", "sent back"), ("accepted", "rejected")]), "."]),
             ("Borrowing", ["It was resolved to borrow up to", d.big("loan", r.uniform(2, 75), "crore"), "from the company's bankers. The guarantee of the promoters is",
                            d.word("gua", [("required", "not required")]), ". The papers will be signed by", d.name("signer"), "."]),
             ("New press line", ["The press line will cost", d.big("press", r.uniform(20, 900), "Lakh"), "and will be ready by", d.date("ready", d.day(2026, 2027), "%d %B %Y"),
                                 ". It can press", d.num("tonn", r.randint(12, 400), lambda v: f"{max(2, v):.0f} tonnes", ("tonnes", "kg")), "of steel in a shift."]),
             ("Staff", ["The board noted that", d.num("staff", r.randint(20, 460), n0(3)), "people work at the plant. The wage talks have",
                        d.word("wage", [("succeeded", "failed"), ("concluded", "broken down")]), "and the new wage bill is", d.rupees("wb", r.randint(12, 95) * 10000, 0), "a month."]),
             ("Land at the river", ["The offer of", d.name("buyer"), "for the land was", d.word("land", [("approved", "turned down"), ("accepted", "declined")]), ". The price offered was",
                                    d.big("price", r.uniform(1, 38), "Cr"), "and the offer is open until", d.date("open", d.day(2026, 2026), "%d %B %Y"), "."]),
             ("Insurance", ["The cover for the stores was raised to", d.big("ins", r.uniform(2, 60), "Cr"), "under policy", d.id("pol", f"{r.randint(1000, 9999)}-{r.randint(10000, 99999)}"),
                            ". The premium is", d.rupees("prem", r.randint(20, 400) * 500, 0), "."])]
    r.shuffle(items)
    y = 196
    for i, (h, parts) in enumerate(items):
        if i == 3 or (i == 5 and r.random() < .5):
            d.page()
            d.T(50, 52, f"{co}: minutes, page {d.n}", 9, "I", GREY)
            d.marker(545, 52, "R", 7.5)
            y = 66
        d.block(f"i{i}", 44, y, 551)
        d.T(50, y + 18, f"{i + 1}. {h}", 11.5 * t.scale, "B", t.accent)
        y = d.para(66, y + 36, 478, parts, s, 1.5)
        d.endblock(y)
        y += 6
    d.block("act", 44, y, 551)
    rows = [[w, d.name(f"by{i}"), d.date(f"due{i}", d.day(2026, 2026), "%d-%m-%Y")] for i, w in enumerate(["Send papers to the bank", "Get three offers", "File the return"])]
    y = d.table(50, y + 8, [("To do", 215, "L"), ("By whom", 165, "L"), ("Before", 115, "C")], rows, 20, 9.5, r.choice(["dark", "light"]), r.random() < .5)
    d.endblock(y + 6)
    d.sign(50, y + 60, d.name("sg"), "Chair of the meeting", 10)
    d.y = y + 88


def waybill(d):
    r = d.r
    begin(d, WIDE, ["arial", "tahoma", "helvetica", "taile", "courier"])
    t = d.t
    d.T(36, 46, f"{r.choice(HEAD)} Road Carriers", 18, "B", t.accent)
    d.T(806, 40, "GOODS WAYBILL", 14, "B", align="R")
    d.marker(806, 54, "R", 7.5)
    y = 66
    for i, (h, p) in enumerate([("From", "from"), ("To", "to")]):
        x = 36 + i * 258
        d.block(p, x - 5, y - 5, x + 252)
        d.rect(x, y, 247, 92, line=(120, 122, 130), lw=.8)
        d.rect(x, y, 247, 17, fill=t.accent)
        d.T(x + 7, y + 12, h, 9, "B", WHITE, bg=t.accent)
        d.pairs(x + 8, y + 33, 235, [("Firm", d.company()), ("Contact", d.name(p + "n")), ("Town", r.choice(PLACES)),
                                     ("Tax id", d.id(p + "g", d.gst()))], 8.8, 17, .28)
        d.endblock(y + 97)
    d.block("no", 547, 61, 811)
    d.rect(552, 66, 254, 92, fill=t.tint)
    d.pairs(562, 85, 240, [("Waybill no.", d.id("wno", f"{r.randint(100, 999)} {r.randint(100, 999)} {r.randint(100, 999)}")), ("Loaded on", d.date("ld", d.day(2026, 2026), "%d.%m.%Y")),
                           ("Vehicle", d.id("veh", f"ZZ {r.randint(10, 99)} QX {r.randint(1000, 9999)}")), ("Freight", d.word("fr", [("Prepaid", "To pay"), ("PAID", "TO COLLECT")]))],
            9.5, 20, .4, bg=t.tint)
    d.endblock(163)
    rows = []
    goods = r.sample(["Brass fittings", "Printed cartons", "Paint drums", "Seed bags", "Glass jars", "Wooden frames", "Cable reels", "Cotton bales", "Spare wheels"], r.randint(5, 7))
    for i, g in enumerate(goods):
        w = r.uniform(12, 2400)
        rows.append([str(i + 1), g, r.choice(["Box", "Drum", "Bag", "Crate"]), d.num(f"n{i}", r.randint(2, 190), n0(2)), d.num(f"w{i}", w, lambda v: f"{v:,.1f} kg", (" kg", " t")),
                     d.rupees(f"v{i}", r.randint(20, 9000) * 50, 0, False), d.word(f"fg{i}", [("Fragile", "Sturdy"), ("Dry", "Wet")])])
    d.block("goods", 30, 168, 812)
    y = d.table(36, 174, [("#", 30, "C"), ("Goods", 210, "L"), ("Packing", 90, "C"), ("Pieces", 80, "R"), ("Weight", 125, "R"), ("Value (Rs.)", 135, "R"), ("Kind", 100, "C")],
                rows, 22, 9.5 * t.scale, r.choice(["dark", "light"]), r.random() < .6)
    d.endblock(y + 6)
    d.block("cond", 30, y + 12, 530)
    yy = d.para(38, y + 32, 480, ["The goods are carried at the", d.word("risk", [("owner's", "carrier's")]), "risk. Transit cover is", d.big("cov", r.uniform(1, 45), "Lakh"),
                                  ". The load must reach before", d.date("rch", d.day(2026, 2026)), ". Open parcels are", d.word("opn", [("accepted", "refused")]), "."], 9.5)
    d.endblock(yy)
    d.block("tot", 545, y + 12, 812)
    d.rect(552, y + 18, 254, 26, fill=t.accent)
    d.T(562, y + 35, "Freight in all", 10.5, "B", WHITE, bg=t.accent)
    d.T(798, y + 35, d.rupees("tot", r.randint(900, 88000)), 12, "B", WHITE, "R", t.accent, 140)
    d.endblock(y + 49)
    d.sign(560, y + 96, d.name("drv"), "Driver", 9)
    d.y = max(yy, y + 122)


def deposit_advice(d):
    r = d.r
    paper = r.choice([WHITE, (250, 252, 247), (248, 250, 253)])
    begin(d, A4, ["pala", "constan", "corbel", "taile", "times"], paper)
    t = d.t
    d.rect(28, 28, 539, 786, line=t.accent, lw=2.2)
    d.rect(35, 35, 525, 772, line=(180, 160, 110), lw=.6)
    d.T(297, 78, f"{r.choice(HEAD)} Savings Bank", 23, "B", t.accent, "C", paper)
    d.T(297, 96, f"{r.choice(PLACES)} branch", 10.5, "", GREY, "C", paper)
    d.T(297, 130, "Term deposit advice", 16, "I", align="C", bg=paper)
    d.marker(297, 146, bg=paper)
    s = 11.5 * t.scale
    d.block("main", 50, 156, 545)
    y = 180
    for lab, v in [("Deposit no.", d.id("dno", f"TD {r.randint(10000, 99999)} {r.randint(100, 999)}")), ("Depositor", d.name("who")), ("Joint holder", d.name("joint")),
                   ("Amount of deposit", d.rupees("amt", r.randint(20, 990) * 1000, 0)), ("Placed on", d.date("on", d.day(), "%d %B %Y")),
                   ("Term", d.num("term", r.choice([12, 18, 24, 36, 48]), lambda v: f"{max(3, v):.0f} months", ("months", "days"))),
                   ("Matures on", d.date("mat", d.day(2027, 2029), "%d %B %Y")), ("Rate of interest", d.num("rate", r.uniform(5, 9), lambda v: f"{min(19, max(1, v)):.2f}% a year")),
                   ("Value at maturity", d.rupees("val", r.randint(22, 1400) * 1000 + r.randint(1, 999), 0)), ("Interest payout", d.word("pay", [("Monthly", "At maturity"), ("Quarterly", "At the end")]))]:
        d.T(70, y, lab, s, "", GREY, bg=paper)
        d.T(290, y, v, s, "B", bg=paper, cw=240)
        d.line(66, y + 7, 530, y + 7, (200, 200, 205), .5)
        y += 25
    d.endblock(y - 12)
    d.block("rules", 50, y - 8, 545)
    y = d.para(66, y + 14, 464, ["The deposit is", d.word("ren", [("renewed", "closed"), ("rolled over", "paid out")]), "by itself on the day it matures. Early withdrawal is",
               d.word("ear", [("allowed", "not allowed")]), ", with a cut of", d.num("cut", r.uniform(.5, 2.5), lambda v: f"{max(.1, v):.2f}%"),
               "in the rate. Tax at source is", d.word("tds", [("deducted", "not deducted")]), "on this deposit. Loans against it are open up to",
               d.big("lim", r.uniform(1, 30), "Lakh"), "."], s * .92, bg=paper)
    d.endblock(y)
    d.block("sig", 50, y + 20, 545)
    d.sign(530, y + 74, d.name("mgr"), "Branch manager", 10.5, "R")
    d.T(70, y + 74, "Printed on", 10, "", GREY, bg=paper)
    d.T(122, y + 74, d.date("prt", d.day(2026, 2026)), 10, bg=paper, cw=120)
    d.endblock(y + 104)
    d.y = y + 106


def claim_letter(d):
    r = d.r
    begin(d, LETTER, ["segoeui", "calibri", "arial", "gadugi", "georgia"])
    t, co = d.t, f"{r.choice(HEAD)} Insurance Company"
    d.rect(0, 0, 612, 8, fill=t.accent)
    d.T(552, 50, co, 15, "B", t.accent, "R")
    d.T(552, 65, "Claims department", 9.5, "", GREY, "R")
    d.marker(60, 50, "L", 7.5)
    d.block("to", 52, 78, 560)
    d.T(60, 98, d.name("who"), 11, "B", cw=250)
    d.T(60, 114, f"{r.randint(2, 90)} Market Lane, {r.choice(PLACES)}", 10)
    d.T(400, 98, "Claim no.", 10, "", GREY)
    d.T(452, 98, d.id("cl", f"CL{r.randint(1000000, 9999999)}"), 10, "B", cw=100)
    d.T(400, 114, "Date", 10, "", GREY)
    d.T(452, 114, d.date("date", d.day(2026, 2026)), 10, "B", cw=100)
    d.endblock(124)
    s = 10.8 * t.scale
    d.block("b1", 52, 128, 560)
    y = d.para(60, 148, 492, ["Dear customer, we have finished our check of the loss at your shop on", d.date("loss", d.day(2025, 2026), "%d %B %Y"), ". Your claim is",
               d.word("dec", [("admitted", "repudiated"), ("payable", "not payable"), ("admitted", "not admitted")]), "under section four of the policy. The sum we have agreed is",
               d.rupees("sum", r.randint(9, 900) * 1000 + r.choice([0, 500]), 0), "in full and final settlement."], s, 1.55)
    d.endblock(y - 2)
    d.block("b2", 52, y + 2, 560)
    y = d.para(60, y + 20, 492, ["The surveyor,", d.name("sur"), ", found that the fire alarm was", d.word("alarm", [("working", "not working"), ("switched on", "switched off")]),
               "at the time. Stock worth", d.big("stock", r.uniform(1, 70), "Lakh"), "was in the store and", d.num("lost", r.randint(40, 4000), lambda v: inr(max(5, v), 0) + " kg", (" kg", " tonnes")),
               "of it was damaged."], s, 1.55)
    d.endblock(y - 2)
    d.block("b3", 52, y + 2, 560)
    y = d.para(60, y + 20, 492, ["Please send back the signed form within", d.num("days", r.choice([10, 15, 21, 30]), lambda v: f"{max(2, v):.0f} days", ("days", "weeks")),
               ". The money reaches your account ending", d.id("acc", f"{r.randint(1000, 9999)}"), "soon after. If you do not agree, you may write to the review officer."], s, 1.55)
    d.endblock(y - 2)
    d.sign(60, y + 60, d.name("off"), "Claims officer", 10)
    d.page()
    d.T(60, 52, "How the claim was worked out", 15, "B", t.accent)
    d.marker(552, 52, "R", 7.5)
    d.block("calc", 52, 64, 560)
    rows = [[n, d.rupees(f"a{i}", v := r.randint(10, 700) * 100, 0, False), d.rupees(f"b{i}", v * r.uniform(.4, .95), 0, False), d.word(f"w{i}", [("Agreed", "Refused"), ("Allowed", "Disallowed")])]
            for i, n in enumerate(r.sample(["Shelves and racks", "Finished goods", "Raw goods", "Computer and printer", "Shutter and door", "Wiring", "Paint and plaster", "Loss of profit"], r.randint(5, 7)))]
    y = d.table(60, 72, [("Item", 180, "L"), ("Asked (Rs.)", 105, "R"), ("Agreed (Rs.)", 105, "R"), ("View", 102, "C")], rows, 23, 10, r.choice(["dark", "light"]), r.random() < .6)
    d.endblock(y + 6)
    d.block("less", 280, y + 10, 560)
    d.T(290, y + 30, "Less: your own share", 10.5)
    d.T(546, y + 30, d.rupees("own", r.randint(10, 250) * 100, 0), 10.5, align="R", cw=120)
    d.rect(284, y + 38, 268, 26, fill=t.tint)
    d.T(290, y + 55, "We pay", 12, "B", bg=t.tint)
    d.T(546, y + 55, d.rupees("net", r.randint(9, 900) * 1000, 0), 13, "B", align="R", bg=t.tint, cw=150)
    d.endblock(y + 70)
    d.block("bank", 52, y + 76, 560)
    y = d.para(60, y + 96, 492, ["Payment will be made on", d.date("payd", d.day(2026, 2026), "%d %B %Y"), "with reference", d.id("ref", f"{r.randint(100, 999)}-{r.randint(100, 999)}-{r.randint(1000, 9999)}"),
               ". The policy stays", d.word("pol", [("in force", "cancelled"), ("open", "closed")]), "for the rest of the year with a cover of", d.big("cov", r.uniform(2, 60), "Lakh"), "."], s)
    d.endblock(y)
    d.y = y + 8


def stock_sheet(d):
    r = d.r
    begin(d, WIDE, ["calibri", "consola", "verdana", "leelawui", "helvetica"])
    t = d.t
    pages = r.choice([1, 2, 2])
    n = 0
    for p in range(pages):
        if p:
            d.page()
        d.rect(30, 26, 782, 34, fill=t.tint)
        d.T(40, 48, f"Store count, {r.choice(['north', 'south', 'river', 'old'])} yard, sheet {p + 1}", 14, "B", t.accent, bg=t.tint)
        d.marker(802, 47, "R", 7.5, bg=t.tint)
        d.block(f"h{p}", 24, 64, 818)
        if not p:
            d.pairs(34, 82, 240, [("Counted on", d.date("cnt", d.day(2026, 2026))), ("Counted by", d.name("cby"))], 9.5, 16, .36)
            d.pairs(290, 82, 240, [("Sheet no.", d.id("sno", f"SC-{r.randint(10000, 99999)}")), ("Checked by", d.name("chk"))], 9.5, 16, .36)
            d.pairs(546, 82, 260, [("Status", d.word("st", [("Tallied", "Mismatch"), ("Agreed", "Disputed"), ("FROZEN", "OPEN")])), ("Value held", d.big("held", r.uniform(2, 90)))], 9.5, 16, .36)
            y = 110
        else:
            y = 72
        d.endblock(y - 6)
        rows = []
        for _ in range(r.randint(10, 14) if not p else r.randint(6, 12)):
            n += 1
            rows.append([d.id(f"c{n}", f"{r.choice('ABCDEF')}{r.randint(1000, 9999)}"), r.choice(["Angle iron", "Copper strip", "Rubber sheet", "Roof tile", "Wire mesh", "Pine plank", "Lime powder", "Zinc plate"]),
                         f"Bay {r.randint(1, 40)}", d.num(f"q{n}", r.uniform(8, 5200), lambda v: f"{v:,.1f} kg", (" kg", " t")), d.rupees(f"r{n}", r.randint(20, 900) + .5, sign=False),
                         d.rupees(f"v{n}", r.randint(900, 990000), 0, False), d.word(f"m{n}", [("Good", "Damaged"), ("Usable", "Scrap")])])
        cut = len(rows) // 2 if r.random() < .6 else len(rows)
        cols = [("Code", 85, "L"), ("Item", 180, "L"), ("Place", 75, "C"), ("Quantity", 125, "R"), ("Rate (Rs.)", 100, "R"), ("Value (Rs.)", 125, "R"), ("State", 92, "C")]
        head = r.choice(["dark", "light"])
        for i, part in enumerate([rows[:cut], rows[cut:]]):
            if part:
                d.block(f"t{p}{i}", 24, y - 4, 818)
                y = d.table(30, y, cols, part, 20, 9.2 * t.scale, head, r.random() < .7, r.random() < .6)
                d.endblock(y + 3)
                y += 9
    d.block("end", 24, y, 818)
    y = d.para(34, y + 20, 540, ["The last count was on", d.date("prev", d.day(2025, 2025)), ". The loss since then is", d.rupees("loss", r.randint(300, 90000)), "and the next count is",
               d.word("nx", [("due", "not due")]), "this year."], 9.5)
    d.endblock(y)
    d.sign(804, y + 10, d.name("kp"), "Store keeper", 9.5, "R")
    d.y = y + 40


def bid_summary(d):
    r = d.r
    begin(d, A4, ["arial", "segoeui", "tahoma", "ebrima", "timesttf"])
    t = d.t
    d.T(297, 52, f"{r.choice(PLACES).upper()} TOWN WATER WORKS", 15, "B", align="C")
    d.T(297, 69, "Summary of bids opened", 12, "", t.accent, "C")
    d.marker(297, 83, size=7.5)
    d.block("meta", 34, 92, 561)
    d.rect(40, 98, 515, 62, line=(130, 130, 138), lw=.7)
    d.pairs(50, 116, 240, [("Tender no.", d.id("tn", f"TWW/{r.randint(10, 99)}/{r.randint(1000, 9999)}")), ("Opened on", d.date("op", d.day(2026, 2026), "%d/%m/%Y")),
                           ("Opened by", d.name("by"))], 9.3, 17)
    d.pairs(306, 116, 240, [("Estimate", d.big("est", r.uniform(3, 88), "Cr")), ("Last day", d.date("ld", d.day(2026, 2026), "%d/%m/%Y")),
                            ("Pipe length", d.num("len", r.uniform(3, 60), lambda v: f"{v:.1f} km", (" km", " m")))], 9.3, 17)
    d.endblock(165)
    firms = [f"{h} {r.choice(LINE)}" for h in r.sample(HEAD, r.randint(4, 6))]
    rows = [[str(i + 1), f, d.big(f"b{i}", r.uniform(3, 88), "Cr"), d.rupees(f"e{i}", r.randint(2, 70) * 10000, 0, False), d.word(f"p{i}", [("Valid", "Invalid"), ("In order", "Defective")])]
            for i, f in enumerate(firms)]
    d.block("bids", 34, 172, 561)
    y = d.table(40, 178, [("No.", 32, "C"), ("Bidder", 165, "L"), ("Price", 122, "R"), ("Bid money (Rs.)", 106, "R"), ("Papers", 90, "C")], rows, 23, 9.5 * t.scale, r.choice(["dark", "light"]), r.random() < .6)
    d.endblock(y + 6)
    rows = [[f, d.big(f"t{i}", r.uniform(4, 240), "Cr"), d.num(f"y{i}", r.randint(2, 30), lambda v: f"{max(1, v):.0f} years", ("years", "months")), d.word(f"q{i}", [("Eligible", "Not eligible"), ("Qualified", "Disqualified")])]
            for i, f in enumerate(firms)]
    if y > 330 or r.random() < .6:
        d.page()
        d.T(40, 50, "Second part: standing of the bidders", 12.5, "B", t.accent)
        d.marker(555, 50, "R", 7.5)
        y = 58
    d.block("stand", 34, y + 10, 561)
    y = d.table(40, y + 16, [("Bidder", 180, "L"), ("Yearly turnover", 125, "R"), ("In the trade for", 105, "C"), ("Finding", 105, "C")], rows, 23, 9.5 * t.scale, r.choice(["dark", "light"]), r.random() < .6)
    d.endblock(y + 6)
    s = 10.4 * t.scale
    d.block("find", 34, y + 12, 561)
    y = d.para(44, y + 32, 505, ["The committee finds that the bid of", f"{firms[0]} is", d.word("low", [("the lowest", "not the lowest"), ("responsive", "non-responsive")]),
               ". The net worth shown is", d.big("nw", r.uniform(2, 120), "Cr"), "as certified by", d.name("aud"), "."], s)
    y = d.para(44, y + 8, 505, ["The work order should go out by", d.date("wo", d.day(2026, 2026), "%d %B %Y"), "and the work must end within",
               d.num("mon", r.choice([9, 12, 15, 18, 24]), lambda v: f"{max(2, v):.0f} months", ("months", "weeks")), ". Joint bids were", d.word("jv", [("admitted", "shut out"), ("permitted", "not permitted")]), "."], s)
    d.endblock(y)
    if r.random() < .4 and d.n < 3:
        d.page()
        d.T(40, 50, "Third part: marks given", 12.5, "B", t.accent)
        d.marker(555, 50, "R", 7.5)
        d.block("marks", 34, 62, 561)
        rows = [[f, d.num(f"k{i}", r.uniform(31, 94), lambda v: f"{min(99, max(11, v)):.1f}"), d.id(f"s{i}", f"B-{r.randint(1000, 9999)}"), d.date(f"z{i}", d.day(2025, 2026), "%d/%m/%Y")] for i, f in enumerate(firms)]
        y = d.table(40, 70, [("Bidder", 180, "L"), ("Marks of 100", 110, "R"), ("File", 110, "C"), ("Site seen on", 115, "C")], rows, 23, 9.8, r.choice(["dark", "light"]), True)
        d.endblock(y + 6)
        y += 10
    d.block("sig", 34, y + 30, 561)
    d.sign(50, y + 78, d.name("m1"), "Member, works", 9.5)
    d.sign(545, y + 78, d.name("m2"), "Member, accounts", 9.5, "R")
    d.endblock(y + 108)
    d.y = y + 108


def ward_bill(d):
    r = d.r
    begin(d, LETTER, ["verdana", "trebuc", "arial", "phagspa", "candara"])
    t = d.t
    d.rect(40, 34, 532, 44, fill=t.accent)
    d.T(52, 61, f"{r.choice(HEAD)} Clinic and Day Hospital", 15, "B", WHITE, bg=t.accent)
    d.T(560, 61, "Final bill", 12, "", WHITE, "R", t.accent)
    d.marker(306, 92, size=7.5)
    d.block("pat", 34, 98, 578)
    d.pairs(46, 118, 250, [("Patient", d.name("pat")), ("Patient no.", d.id("pno", f"P{r.randint(100000, 999999)}")), ("Doctor", d.name("doc")),
                           ("Body weight", d.num("bw", r.uniform(41, 96), lambda v: f"{v:.1f} kg", (" kg", " lb")))], 9, 17)
    d.pairs(320, 118, 245, [("Came in", d.date("in", d.day(2026, 2026), "%d %b %Y")), ("Went home", d.date("out", d.day(2026, 2026), "%d %b %Y")),
                            ("Allergy", d.word("al", [("None known", "Penicillin"), ("Nil", "Sulpha drugs")])), ("Insurer pays", d.word("ip", [("Yes", "No"), ("Approved", "Denied")]))], 9, 17)
    d.endblock(180)
    heads = [("Room and nursing", ["Bed charge", "Nursing", "Food"]), ("Tests", ["Blood test", "X-ray", "Heart trace"]), ("Medicines", ["Tablets", "Drip and tubes", "Dressing"])]
    y, k = 186, 0
    two = r.random() < .5
    for h, items in heads:
        if two and h == "Medicines":
            d.page()
            d.T(46, 52, "Final bill, continued", 12, "B", t.accent)
            d.marker(566, 52, "R", 7.5)
            y = 64
        d.block(h, 34, y, 578)
        d.rect(40, y + 5, 532, 17, fill=t.tint)
        d.T(48, y + 17, h, 9.5, "B", t.accent, bg=t.tint)
        y += 24
        for it in items:
            k += 1
            q, p = r.randint(1, 9), r.randint(8, 420) * 5
            d.T(56, y + 13, it, 9.2)
            d.T(330, y + 13, d.num(f"q{k}", q, n0(1)) if q > 3 else str(q), 9.2, align="R", cw=40)
            d.T(430, y + 13, inr(p), 9.2, align="R")
            d.T(562, y + 13, d.rupees(f"m{k}", p * q, sign=False), 9.2, align="R", cw=110)
            y += 18
        d.endblock(y + 3)
        y += 5
    d.block("sum", 290, y + 4, 578)
    for lab, key in [("Total", "tot"), ("Paid before", "bef")]:
        d.T(304, y + 22, lab, 10)
        d.T(562, y + 22, d.rupees(key, r.randint(20, 990) * 100, sign=False), 10, align="R", cw=130)
        y += 17
    d.rect(296, y + 13, 276, 24, fill=t.accent)
    d.T(304, y + 29, "Still to pay", 10.5, "B", WHITE, bg=t.accent)
    d.T(562, y + 29, d.rupees("due", r.randint(20, 990) * 100), 12, "B", WHITE, "R", t.accent, 140)
    d.endblock(y + 42)
    y += 48
    d.block("adv", 34, y, 578)
    y = d.para(46, y + 20, 515, ["Take one", d.num("mg", r.choice([25, 50, 100, 250, 500]), lambda v: f"{max(2, v):.0f} mg", (" mg", " g")), "tablet", d.word("food", [("before", "after")]),
               "food for five days. Heavy lifting is", d.word("lift", [("allowed", "not allowed"), ("safe", "unsafe")]), ". Come back on", d.date("back", d.day(2026, 2026)), "with this bill."], 9.8)
    d.endblock(y)
    d.sign(562, y + 52, d.name("cash"), "Billing desk", 9.5, "R")
    d.y = y + 80


def service_contract(d):
    r = d.r
    begin(d, A4, ["constan", "calibri", "georgia", "gadugi", "arial"])
    t = d.t
    d.T(42, 58, "Yearly service contract", 20, "B", t.accent)
    d.T(42, 74, f"{d.company()} for lifts, pumps and cooling plants", 10, "I", GREY)
    d.marker(42, 88, "L", 7.5)
    s, w = 9.6 * t.scale, 244
    cl = [("Term", ["This contract starts on", d.date("st", d.day(2026, 2026)), "and ends on", d.date("en", d.day(2027, 2028)), ". It is", d.word("auto", [("renewed", "ended")]), "by itself after that."]),
          ("Fee", ["The yearly fee is", d.rupees("fee", r.randint(8, 420) * 1000, 0), "before tax. It is paid in", d.num("inst", r.choice([2, 3, 4, 6]), n0(2, 24)), "equal parts."]),
          ("Visits", ["Our mechanic visits every", d.num("vis", r.choice([15, 30, 45, 60, 90]), lambda v: f"{max(3, v):.0f} days", ("days", "hours")), "and signs the log. Night calls are",
                      d.word("ngt", [("free", "charged"), ("covered", "not covered")]), "."]),
          ("Spare parts", ["Parts worth up to", d.rupees("part", r.randint(5, 300) * 100, 0), "are", d.word("pin", [("included", "extra")]), ". Costlier parts need your consent."]),
          ("Load limit", ["The lift must not carry more than", d.num("lft", r.choice([320, 480, 680, 1000]), lambda v: f"{max(50, v):.0f} kg", (" kg", " tonnes")), "at a time."]),
          ("Contact", ["Your contact is", d.name("cont"), "and the site is run by", d.name("site"), "."]),
          ("Damage", ["Our duty to pay for damage ends at", d.big("cap", r.uniform(1, 40), "Lakh"), ". Damage by water is", d.word("wat", [("covered", "excluded")]), "."]),
          ("Ending early", ["Either side may leave with", d.num("lv", r.choice([30, 45, 60, 90]), lambda v: f"{max(5, v):.0f} days", ("days", "weeks")), "of notice. Fees paid are then",
                            d.word("fr", [("returned", "kept"), ("refunded", "not refunded")]), "."])]
    r.shuffle(cl)
    ys = []
    for c in range(2):
        x, y = 42 + c * 267, 104
        for i, (h, p) in enumerate(cl[c * 4:c * 4 + 4]):
            d.block(f"c{c}{i}", x - 6, y, x + w + 6)
            d.T(x, y + 15, h, 10.5 * t.scale, "B", t.accent)
            y = d.para(x, y + 31, w, p, s, 1.48)
            d.endblock(y)
            y += 5
        ys.append(y)
    y = max(ys)
    if r.random() < .55:
        d.page()
        d.T(42, 54, "Machines under this contract", 14, "B", t.accent)
        d.marker(553, 54, "R", 7.5)
        y = 62
    d.block("list", 36, y + 6, 559)
    rows = [[n, d.id(f"id{i}", f"{r.choice('KLMNP')}{r.choice('XYZ')}-{r.randint(10000, 99999)}"), d.date(f"p{i}", d.day(2018, 2024), "%d-%m-%Y"), d.rupees(f"pr{i}", r.randint(10, 990) * 100, 0, False),
             d.word(f"ok{i}", [("Running", "Stopped"), ("Safe", "Unsafe")])] for i, n in enumerate(r.sample(["Goods lift", "Water pump", "Roof fan", "Cold room", "Air plant", "Fire pump"], r.randint(3, 5)))]
    y = d.table(42, y + 12, [("Machine", 120, "L"), ("Number", 105, "L"), ("Put in on", 95, "C"), ("Fee (Rs.)", 95, "R"), ("State", 96, "C")], rows, 21, 9.3 * t.scale, r.choice(["dark", "light"]), r.random() < .6)
    d.endblock(y + 6)
    d.block("sig", 36, y + 28, 559)
    d.sign(50, y + 76, d.name("c1"), "For the customer", 9.5)
    d.sign(545, y + 76, d.name("c2"), "For the service firm", 9.5, "R")
    d.endblock(y + 106)
    d.y = y + 106


def completion_note(d):
    r = d.r
    paper = r.choice([(252, 249, 240), (244, 249, 246), WHITE])
    begin(d, A4, ["timesttf", "pala", "ebrima", "trebuc", "helvetica"], paper)
    t = d.t
    d.T(60, 66, d.company(), 14, "B", bg=paper)
    d.T(60, 82, f"Civil works office, {r.choice(PLACES)}", 9.5, "", GREY, bg=paper)
    d.line(60, 92, 535, 92, t.accent, 3)
    d.marker(535, 66, "R", 7.5, bg=paper)
    d.T(60, 124, "Certificate that the work is complete", 16, "B", t.accent, bg=paper)
    s = 11.3 * t.scale
    d.block("one", 52, 134, 543)
    y = d.para(60, 156, 475, ["This is to state that the contractor,", d.name("con"), ", has carried out the work named", f"\"{r.choice(['Storm drain, east side', 'Foot bridge no. 4', 'School roof repair', 'Pump house and tank'])}\"",
               "under agreement", d.id("agr", f"CW/{r.randint(100, 999)}/{r.randint(2023, 2026)}"), ". The work was", d.word("done", [("finished", "abandoned"), ("completed", "suspended")]), "on",
               d.date("fin", d.day(2025, 2026), "%d %B %Y"), "."], s, 1.55, bg=paper)
    d.endblock(y)
    d.block("two", 52, y + 4, 543)
    y = d.para(60, y + 26, 475, ["The value of the work is", d.big("val", r.uniform(1, 85)), "and the quality was found", d.word("qual", [("satisfactory", "unsatisfactory"), ("good", "poor")]),
               ". In all,", d.num("con2", r.randint(30, 960), lambda v: f"{max(5, v):.0f} cu m", (" cu m", " cu ft")), "of concrete and", d.num("stl", r.uniform(3, 95), lambda v: f"{v:.1f} tonnes", ("tonnes", "kg")),
               "of steel were used."], s, 1.55, bg=paper)
    d.endblock(y)
    d.block("tab", 52, y + 6, 543)
    rows = [[n, d.date(f"d{i}", d.day(2024, 2025), "%d %b %Y"), d.rupees(f"a{i}", r.randint(20, 4000) * 1000, 0, False)] for i, n in enumerate(["First running bill", "Second running bill", "Third running bill", "Final bill"])]
    y = d.table(60, y + 14, [("Bill", 190, "L"), ("Paid on", 130, "C"), ("Amount (Rs.)", 155, "R")], rows, 22, 10.5, r.choice(["dark", "light"]), True)
    d.endblock(y + 6)
    d.block("three", 52, y + 10, 543)
    y = d.para(60, y + 32, 475, ["The security of", d.rupees("sec", r.randint(20, 900) * 1000, 0), "may be", d.word("secw", [("released", "withheld")]), "after the repair period of",
               d.num("rep", r.choice([6, 12, 18, 24, 36]), lambda v: f"{max(2, v):.0f} months", ("months", "days")), ". The delay was", d.word("del", [("excused", "penalised"), ("condoned", "not condoned")]), "."],
               s, 1.55, bg=paper)
    d.endblock(y)
    d.block("sig", 52, y + 24, 543)
    d.sign(60, y + 78, d.name("eng"), "Site engineer", 10.5)
    d.T(380, y + 78, "Given on", 10.5, "", GREY, bg=paper)
    d.T(428, y + 78, d.date("giv", d.day(2026, 2026)), 10.5, "B", bg=paper, cw=105)
    d.endblock(y + 108)
    d.y = y + 108


def fee_notice(d):
    r = d.r
    begin(d, LETTER, ["corbel", "tahoma", "trebuc", "leelawui", "georgia"])
    t = d.t
    d.rect(0, 0, 150, 792, fill=t.tint)
    d.T(20, 60, r.choice(HEAD), 17, "B", t.accent, bg=t.tint)
    d.T(20, 77, "Day School", 12, "", t.accent, bg=t.tint)
    d.block("side", 10, 100, 146)
    y = 122
    for lab, v in [("Pupil", d.name("pup")), ("Roll no.", d.id("roll", f"{r.randint(10, 99)}/{r.randint(1000, 9999)}")), ("Bill no.", d.id("bno", f"F{r.randint(10000, 99999)}")),
                   ("Bill date", d.date("bd", d.day(2026, 2026))), ("Pay by", d.date("pb", d.day(2026, 2026))), ("School bus", d.word("bus", [("Opted in", "Opted out"), ("Yes", "No")])),
                   ("Concession", d.word("cons", [("Granted", "Refused"), ("Granted", "Not granted")]))]:
        d.T(20, y, lab, 8, "", GREY, bg=t.tint)
        d.T(20, y + 14, v, 10, "B", bg=t.tint, cw=122)
        y += 38
    d.endblock(y - 10)
    d.T(172, 60, "Fee notice for the term", 17, "B")
    d.marker(172, 76, "L", 7.5)
    d.block("fees", 164, 88, 594)
    rows = [[n, d.rupees(f"f{i}", r.randint(4, 420) * 50, 0, False), d.word(f"o{i}", [("Must pay", "Optional"), ("Due", "Waived")])]
            for i, n in enumerate(r.sample(["Tuition", "Library", "Science room", "Sports", "Music", "Lunch", "Books", "Computer room", "Uniform"], r.randint(6, 8)))]
    y = d.table(172, 96, [("Fee", 190, "L"), ("Amount (Rs.)", 115, "R"), ("Kind", 105, "C")], rows, 23, 10.3 * t.scale, r.choice(["dark", "light"]), r.random() < .6)
    d.endblock(y + 6)
    d.block("tot", 164, y + 10, 594)
    d.rect(172, y + 16, 410, 32, fill=t.accent)
    d.T(184, y + 37, "Total for the term", 12, "B", WHITE, bg=t.accent)
    d.T(572, y + 37, d.rupees("tot", r.randint(40, 900) * 100, 0), 14, "B", WHITE, "R", t.accent, 170)
    d.endblock(y + 54)
    s = 10.5 * t.scale
    d.block("t1", 164, y + 60, 594)
    y = d.para(172, y + 80, 408, ["A late fee of", d.rupees("late", r.randint(2, 40) * 25, 0), "is added for each week. The school fund for poor pupils now holds", d.big("fund", r.uniform(1, 60), "Lakh"),
               "and gifts to it are", d.word("gift", [("tax free", "taxable")]), "."], s)
    d.endblock(y)
    d.block("t2", 164, y + 4, 594)
    y = d.para(172, y + 24, 408, ["The school bag should weigh less than", d.num("bagw", r.uniform(2, 6), lambda v: f"{v:.1f} kg", (" kg", " lb")), ". The class teacher is", d.name("tea"),
               "and the term begins on", d.date("beg", d.day(2026, 2026), "%d %B %Y"), "."], s)
    d.endblock(y)
    d.sign(576, y + 56, d.name("hd"), "Head of the school", 10, "R")
    y += 84
    if r.random() < .3:
        d.page()
        d.rect(0, 0, 150, 792, fill=t.tint)
        d.T(172, 60, "Fee dates for the year", 15, "B")
        d.marker(172, 76, "L", 7.5)
        d.block("dates", 164, 88, 594)
        rows = [[n, d.date(f"x{i}", d.day(2026, 2027)), d.rupees(f"xa{i}", r.randint(40, 900) * 100, 0, False)] for i, n in enumerate(["First term", "Second term", "Third term", "Summer camp"])]
        y = d.table(172, 96, [("Term", 170, "L"), ("Pay by", 120, "C"), ("Amount (Rs.)", 120, "R")], rows, 25, 10.8, r.choice(["dark", "light"]), True)
        d.endblock(y + 6)
        y = d.para(172, y + 30, 408, ["Parents who pay for the full year get", d.num("disc", r.uniform(2, 14), lambda v: f"{min(45, max(1, v)):.1f}%"), "off. This offer is", d.word("offr", [("open", "closed")]), "for new pupils."], s)
    d.y = y


def vendor_form(d):
    r = d.r
    begin(d, A4, ["helvetica", "arial", "tahoma", "calibri", "phagspa"])
    t = d.t
    d.T(40, 54, "Supplier registration form", 18, "B", t.accent)
    d.T(40, 70, f"Purchase office, {d.company()}", 9.5, "", GREY)
    d.marker(555, 54, "R", 7.5)
    y = 84
    parts = [("1. The firm", [("Name of the firm", d.company()), ("Owner or partner", d.name("own")), ("Registration no.", d.id("reg", d.gst())), ("Started on", d.date("std", d.day(2001, 2020), "%d/%m/%Y")),
                              ("Workers", d.num("wk", r.randint(4, 480), n0(2)))]),
             ("2. Money matters", [("Turnover last year", d.big("tov", r.uniform(1, 95))), ("Bank limit", d.big("lim", r.uniform(1, 60), "Lakh")), ("Account no.", d.id("acc", f"{r.randint(10 ** 10, 10 ** 11 - 1)}")),
                                   ("Usual order value", d.rupees("ord", r.randint(10, 900) * 1000, 0)), ("Credit period", d.num("cr", r.choice([15, 30, 45, 60]), lambda v: f"{max(3, v):.0f} days", ("days", "months")))]),
             ("3. What you supply", [("Goods", r.choice(["Nuts and bolts", "Packing boxes", "Oils and grease", "Work clothes"])), ("Monthly output", d.num("out", r.uniform(2, 90), lambda v: f"{v:.1f} tonnes", ("tonnes", "kg"))),
                                     ("Quality papers", d.word("iso", [("Held", "Not held"), ("Valid", "Expired")])), ("Listed before", d.word("blk", [("Never barred", "Once barred"), ("Yes", "No")])),
                                     ("Contact person", d.name("cp"))])]
    for h, items in parts:
        d.block(h, 34, y, 561)
        d.rect(40, y + 6, 515, 18, fill=t.accent)
        d.T(48, y + 19, h, 10, "B", WHITE, bg=t.accent)
        y += 28
        for lab, v in items:
            d.T(48, y + 14, lab, 9.5)
            d.rect(200, y, 350, 20, line=(150, 152, 160), lw=.6)
            d.T(207, y + 14, v, 10.5, bg=WHITE, cw=335)
            y += 24
        d.endblock(y + 1)
        y += 3
    d.block("office", 34, y + 4, 561)
    d.rect(40, y + 10, 515, 78, fill=t.tint)
    d.T(48, y + 25, "For the office", 10, "B", t.accent, bg=t.tint)
    d.pairs(48, y + 44, 245, [("Vendor code", d.id("vc", f"VN{r.randint(10000, 99999)}")), ("Decision", d.word("dec", [("Enlisted", "Turned down"), ("ACCEPTED", "NOT ACCEPTED")])),
                              ("Yearly cap", d.rupees("cap", r.randint(5, 95) * 100000, 0))], 9.5, 17, bg=t.tint)
    d.pairs(305, y + 44, 245, [("Seen on", d.date("seen", d.day(2026, 2026))), ("Good until", d.date("til", d.day(2027, 2029))), ("Seen by", d.name("sb"))], 9.5, 17, bg=t.tint)
    d.endblock(y + 93)
    y += 98
    d.sign(545, y + 50, d.name("app"), "Signed for the firm", 9.5, "R")
    if r.random() < .35:
        d.page()
        d.T(40, 54, "Terms for suppliers", 15, "B", t.accent)
        d.marker(555, 54, "R", 7.5)
        d.block("terms", 34, 66, 561)
        y = d.para(44, 88, 505, ["Goods that fail our check are sent back at the cost of the", d.word("cst", [("supplier", "buyer")]), ". A trial order of", d.rupees("tri", r.randint(5, 90) * 1000, 0),
                                 "comes first. Prices hold until", d.date("hold", d.day(2026, 2027), "%d %B %Y"), "."], 10.5)
        y = d.para(44, y + 8, 505, ["Tools worth", d.big("tool", r.uniform(1, 40), "Lakh"), "may be lent to the supplier. They remain the property of the", d.word("prop", [("company", "vendor")]), "."], 10.5)
        d.endblock(y)
    d.y = y + 80 if d.n == 1 else y


LAYOUTS = [power_bill, lease, stay_folio, minutes, waybill, deposit_advice, claim_letter, stock_sheet, bid_summary, ward_bill, service_contract, completion_note, fee_notice, vendor_form]
TITLES = dict(power_bill="electricity bill", lease="lease deed", stay_folio="hotel folio", minutes="minutes of a meeting", waybill="goods waybill", deposit_advice="term deposit advice",
              claim_letter="insurance claim letter", stock_sheet="store count sheet", bid_summary="summary of bids", ward_bill="hospital bill", service_contract="service contract",
              completion_note="work completion certificate", fee_notice="school fee notice", vendor_form="supplier registration form")
